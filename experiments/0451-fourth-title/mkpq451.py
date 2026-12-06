# BC5 exp 0451 (tag pq451): APR buffers keep their priority's queue under q451, and a counter wait never blocks a
# queue whose own later entry writes that counter.
# usage: python -I mkpq451.py <src/libs/libAmpr.cpp after mkq451.py and mkls451.py> <out>
#
# BC5_0451_APR_PRIO=1 (std::getenv: lean too; off unless "1"). Its control arm is the same build with the word off.
#
# Why (RUNS.md, run u23a): with q451 every APR buffer went to queue 0 whatever its priority. The loading stalled with
# queue 0's head waiting on counter 23 (compare ">" 0) while the buffer right behind it in the same queue writes 1 to
# counter 23. The same ordering deadlock as u9a (p451).
#
# What it does when on:
#  - q451's submit puts an APR buffer in AprQueueIndex(priority), as the non-q451 path always did; the AMM queue stays
#    apart. Each queue keeps its submit order and its own worker (and read-ahead readers).
#  - A worker whose front is held at a counter wait (exp 0401's e4 kind 1), where a later buffer of the same queue has
#    a counter write (kind 0) to the same counter still ahead of it, moves the front to a held list of that queue and
#    goes on with the next buffer. Held buffers are retried, oldest first, before the queue's front at every turn of
#    the worker, and finish (FinishAprSubmission) when they reach their end. A submit to a queue with held buffers
#    goes to the back of the queue instead of running on its submitter.
#  - A front at any other unmet wait holds its queue as before.
# TODO(verify): the PS5's APR layout. AnyPS5 32a3047b5d (core/libs/prx/libkernel/Apr) keeps one pending deque and runs
# a buffer on its caller until a wait; no public source names per-priority engines or how a counter wait whose
# writer is queued behind it is resolved. The per-priority queues are BC5's own non-q451 layout (exp 0156). The lift
# is inferred from u23a: the title submits the waiter before the writer at the same priority, which can only finish
# if the waiter does not hold the writer.
# Logs (normal only, capped): each lift with queue, buffers and counter.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""static std::array<std::deque<ParkedAprBuffer>, APR_QUEUES> g_apr_parked;
""", """static std::array<std::deque<ParkedAprBuffer>, APR_QUEUES> g_apr_parked;
static std::array<std::deque<ParkedAprBuffer>, APR_QUEUES> g_pq451_held; // exp 0451 (tag pq451): lifted fronts, per queue, oldest first
""")

sub("""static std::array<std::once_flag, APR_QUEUES> g_apr_worker_once;
""", """static std::array<std::once_flag, APR_QUEUES> g_apr_worker_once;
// exp 0451 (tag pq451): BC5_0451_APR_PRIO=1, see mkpq451.py (off unless "1")
static bool Pq451On() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_APR_PRIO");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag pq451): BC5_0451_APR_PRIO=1 (APR buffers in their priority's queue under q451; a counter wait whose writer is queued behind it in the same queue is lifted out)\\n");
#endif
		return v;
	}();
	return b;
}
// exp 0451 (tag pq451): caller holds g_apr_queue_mutex and is queue qi's worker; the front is at an unmet command.
// Moves the front to g_pq451_held[qi] when it waits on a counter that a later buffer of the same queue writes.
static bool Pq451Lift(std::deque<ParkedAprBuffer>& queue, size_t qi) {
	ParkedAprBuffer& front = queue.front();
	if (front.ra_state == 1 || front.next >= front.ordered.size() || front.ordered[front.next].kind != CommandKind::Bc5Counter) return false;
	const auto& c = front.state.bc5_counter_commands[front.ordered[front.next].index];
	if (c.kind != 1) return false;
	size_t writer = 0;
	for (size_t p = 1; p < queue.size() && writer == 0; p++) {
		const auto& b = queue[p];
		for (size_t e = b.next; e < b.ordered.size(); e++) {
			const auto& oe = b.ordered[e];
			if (oe.kind == CommandKind::Bc5Counter && b.state.bc5_counter_commands[oe.index].kind == 0 && b.state.bc5_counter_commands[oe.index].counter == c.counter) {
				writer = p;
				break;
			}
		}
	}
	if (writer == 0) return false;
#ifndef BC5_LEAN
	static std::atomic<uint64_t> n_lift {0};
	const uint64_t               k = ++n_lift;
	if (k <= 32 || (k & (k - 1)) == 0)
		std::fprintf(stderr, "[bc5] exp 0451 (tag pq451): APR queue %zu: buffer 0x%016" PRIx64 " waits at command %zu of %zu on counter %u (compare %u, reference 0x%" PRIx64
		             "), written by the buffer at position %zu (0x%016" PRIx64 "): lifted out of the queue's order (#%" PRIu64 ", %zu held now)\\n",
		             qi, front.command_buffer, front.next, front.ordered.size(), static_cast<unsigned>(c.counter), static_cast<unsigned>(c.compare), c.value, writer,
		             queue[writer].command_buffer, k, g_pq451_held[qi].size() + 1);
#endif
	g_pq451_held[qi].push_back(std::move(front));
	queue.pop_front();
	g_apr_queue_cv.notify_all();
	return true;
}
// exp 0451 (tag pq451): caller holds `lock` (g_apr_queue_mutex) and is queue qi's worker. Runs each held buffer once,
// oldest first, with the lock released; a buffer that reaches its end is finished and leaves the list. Only this
// worker adds to or removes from g_pq451_held[qi], so its references stay valid while the lock is released.
static void Pq451RunHeld(std::unique_lock<std::recursive_mutex>& lock, size_t qi);
""")

sub("""	auto&                                  queue = g_apr_parked[qi];
	for (;;) {
		while (queue.empty()) {
			g_apr_queue_cv.wait(lock);
		}
		// Only this thread pops this queue,""", """	auto&                                  queue = g_apr_parked[qi];
	for (;;) {
		if (Pq451On() && !g_pq451_held[qi].empty()) Pq451RunHeld(lock, qi); // exp 0451 (tag pq451)
		while (queue.empty()) {
			if (Pq451On() && !g_pq451_held[qi].empty()) break; // exp 0451 (tag pq451)
			g_apr_queue_cv.wait(lock);
		}
		if (queue.empty()) { // exp 0451 (tag pq451): only held buffers; a counter write wakes the worker
			g_apr_queue_cv.wait_for(lock, std::chrono::milliseconds(2));
			continue;
		}
		// Only this thread pops this queue,""")

sub("""		if (!done) {
#ifndef BC5_LEAN // exp 0451 (tag ar451): a front that has waited 2 s""", """		if (!done) {
			if (Pq451On() && Pq451Lift(queue, qi)) continue; // exp 0451 (tag pq451)
#ifndef BC5_LEAN // exp 0451 (tag ar451): a front that has waited 2 s""")

# the held runner, after the worker (it uses RunOrderedAprCommands and FinishAprSubmission, both defined before it)
sub("""
#ifndef BC5_LEAN // exp 0451 (tag sw451)
extern "C" size_t bc5_apr_writers0451(""", """
static void Pq451RunHeld(std::unique_lock<std::recursive_mutex>& lock, size_t qi) { // exp 0451 (tag pq451)
	auto& held = g_pq451_held[qi];
	for (size_t h = 0; h < held.size();) {
		ParkedAprBuffer& b          = held[h];
		int32_t          result     = OK;
		uint32_t         offset     = 0;
		const bool       prefetched = b.ra_state == 2;
		lock.unlock();
		const bool done = RunOrderedAprCommands(b.command_buffer, b.state, b.ordered, &b.next, &result, &offset, prefetched ? &b.ra_data : nullptr,
		                                        prefetched ? &b.ra_rc : nullptr);
		lock.lock();
		if (!done) {
			h++;
			continue;
		}
		FinishAprSubmission(b, result, offset);
		if (prefetched) {
			g_apr_ra_bytes -= std::min(g_apr_ra_bytes, AprReadBytes(b));
		}
#ifndef BC5_LEAN
		std::fprintf(stderr, "[bc5] exp 0451 (tag pq451): APR queue %zu: held buffer 0x%016" PRIx64 " finished (result 0x%08x); %zu held left\\n", qi, b.command_buffer,
		             static_cast<unsigned>(result), held.size() - 1);
#endif
		held.erase(held.begin() + static_cast<std::ptrdiff_t>(h));
		g_apr_queue_cv.notify_all();
	}
}

#ifndef BC5_LEAN // exp 0451 (tag sw451)
extern "C" size_t bc5_apr_writers0451(""")

sub("""		const size_t own = amm_only ? APR_AMM_QUEUE : Q451_APR_QUEUE;""",
    """		const size_t own = amm_only ? APR_AMM_QUEUE : (Pq451On() ? qi : Q451_APR_QUEUE); // exp 0451 (tag pq451): its priority's queue""")

sub("""		if (!oq.empty()) { // its engine has a buffer pending or running: submit order per engine""",
    """		if (!oq.empty() || (Pq451On() && !g_pq451_held[own].empty())) { // its engine has a buffer pending or running: submit order per engine (pq451: or held)""")

sub("""		put("[bc5] ls451   queue %zu%s: %zu buffers\\n", q, q + 1 == g_apr_parked.size() ? " (AMM)" : "", d.size());""",
    """		put("[bc5] ls451   queue %zu%s: %zu buffers, %zu held (pq451)\\n", q, q + 1 == g_apr_parked.size() ? " (AMM)" : "", d.size(), g_pq451_held[q].size());
		for (size_t p = 0; p < g_pq451_held[q].size() && p < 3; p++) { // exp 0451 (tag pq451)
			const auto& b = g_pq451_held[q][p];
			put("[bc5] ls451     held [%zu] cb 0x%" PRIx64 " submission %u at command %zu of %zu\\n", p, b.command_buffer, b.submission_id, b.next, b.ordered.size());
		}""")

open(out, "wb").write(t.encode("utf-8"))
print("pq451: APR buffers in their priority's queue under q451; a counter wait never holds its own writer (off unless BC5_0451_APR_PRIO=1)")
