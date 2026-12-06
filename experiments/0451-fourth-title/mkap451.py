# BC5 exp 0451 (tags ar451, ow451): a catcher for an APR command buffer that stops or is held before its end (normal
# only, off unless BC5_0451_AR_CATCH=1, as the cg448 catchers are), and the fix ow451 (BC5_0451_APR_ONE_OWNER, at the
# end of this file): one owner per APR queue.
# usage: python3 -I mkap451.py <src/libs/libAmpr.cpp of kit u1> <out>
# Found in the maintainer's run of 2026-12-05 11:58 (u4 normal, his test shortcut). After the menu the title stood on
# the loading screen. The top's live read: thread guest-8 at 99 % CPU in KernelUsleep, called from eboot W2 (private);
# package reads about 0.6 MB/s.
# The loop at W2 (private), read from the title's own code (diagnosis only, nothing of it is ported):
#   Ampr CommandBufferSetBuffer (N-FSPA4S3nI) and CommandBufferReset (baQO9ez2gL4) on a static command buffer;
#   a label at the staging buffer +0x10100 set to 0;
#   AprCommandBufferReadFile (mQ16-QdKv7k) of up to 0x10000 bytes;
#   CommandBufferWriteAddress (j0+3uJMxYJY) of 4 to that label;
#   Apr SubmitCommandBuffer (eE4Szl8sil8, priority 1);
#   then sceKernelUsleep(10) until the label reads 4, and a copy out.
# The PLT entries were named from the eboot's own relocations (selfnid.py).
# Our APR runner (RunOrderedAprCommands) ends a buffer at its first failing command: an unknown file id, a failed or
# short read, a failed event, a failed write, a failed AMM command. The commands after it, here the write of 4, never
# run. The title then waits on the label forever.
# This catcher logs every such stop: the command buffer, the failing command's kind, its file id, offset and size (for
# a read), the result, the host path, and how many commands were left unrun, with how many of those were address
# writes. Lines for the first 32 stops, then at every power of two.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


HELPER = """#ifndef BC5_LEAN // exp 0451 (tag ar451): see mkap451.py
static bool Ar451On() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_AR_CATCH");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag ar451): BC5_0451_AR_CATCH=1 (an APR buffer that stops before its end is logged)\\n");
		return b;
	}();
	return v;
}
// The three arguments are the failing command's own (what names them): a read's file id, offset and size; an event's
// queue handle and id; a write's address and value; an AMM command's kind, va and size. A parallel run of reads
// fails somewhere in [pos, its end): pos is where the run starts.
template <class Ordered>
static void Ar451Stop(uint64_t cb, const Ordered& ordered, size_t pos, size_t write_kind_count, const char* what, uint64_t a0, uint64_t a1, uint64_t a2, int result,
                      const char* path) {
	static std::atomic<uint64_t> n {0};
	const uint64_t               k = ++n;
	if (k > 32 && (k & (k - 1)) != 0) return;
	std::fprintf(stderr, "[bc5] exp 0451 (tag ar451): APR buffer 0x%016" PRIx64 " stopped at command %zu of %zu (%s): args 0x%" PRIx64 " 0x%" PRIx64 " 0x%" PRIx64
	             " -> 0x%08x; %zu commands after it not run, %zu of them address writes; path %s (stop #%" PRIu64 ")\\n",
	             cb, pos, ordered.size(), what, a0, a1, a2, static_cast<unsigned>(result), ordered.size() - pos - 1, write_kind_count, path != nullptr ? path : "-", k);
}
#define AR451_STOP(w_, f_, o_, s_, r_, p_)                                                                                         \\
	do {                                                                                                                              \\
		if (Ar451On()) { /* the review of 2026-12-05: nothing is counted with the catcher off */                                 \\
			size_t ar451_w = 0;                                                                                                       \\
			for (size_t q = pos + 1; q < ordered.size(); q++)                                                                         \\
				if (ordered[q].kind == CommandKind::WriteAddress) ar451_w++;                                                          \\
			Ar451Stop(command_buffer, ordered, pos, ar451_w, w_, static_cast<uint64_t>(f_), static_cast<uint64_t>(o_),               \\
			          static_cast<uint64_t>(s_), r_, p_);                                                                             \\
		}                                                                                                                             \\
	} while (0)
#else
#define AR451_STOP(w_, f_, o_, s_, r_, p_) \\
	do {                                                \\
	} while (0)
#endif
static bool RunOrderedAprCommands("""
sub("static bool RunOrderedAprCommands(", HELPER)
sub("""	(void)command_buffer;
	// BC5 (experiment 0203): with ra_data""", """	(void)command_buffer;
	// exp 0451 (tag ar451): AR451_STOP below logs where a buffer stops
	// BC5 (experiment 0203): with ra_data""")
sub("""					if (!RunAprReadsInParallel(state, ordered, pos, run_end, execution_result, error_offset)) {
""", """					if (!RunAprReadsInParallel(state, ordered, pos, run_end, execution_result, error_offset)) {
						AR451_STOP("a parallel run of reads from here; args: none", 0, 0, 0, *execution_result, nullptr);
""")
sub("""					LOGF("\\tAPR submit failed for unknown file id: 0x%08" PRIx32 "\\n",
""", """					AR451_STOP("unknown file id; args: file, offset, size", command.file_id, command.file_offset, command.size, LibKernel::KERNEL_ERROR_ENOENT, nullptr);
					LOGF("\\tAPR submit failed for unknown file id: 0x%08" PRIx32 "\\n",
""")
sub("""					LOGF("\\tAPR submit read failed: id=0x%08" PRIx32 ", result=0x%08" PRIx32
""", """					AR451_STOP("read failed; args: file, offset, size", command.file_id, command.file_offset, command.size, result, host_path.c_str());
					LOGF("\\tAPR submit read failed: id=0x%08" PRIx32 ", result=0x%08" PRIx32
""")
sub("""					LOGF("\\tAPR submit event failed: eq=0x%016" PRIx64 ", id=%" PRId32
""", """					AR451_STOP("event failed; args: queue, id, 0", command.eq, static_cast<uint64_t>(command.id), 0, result, nullptr);
					LOGF("\\tAPR submit event failed: eq=0x%016" PRIx64 ", id=%" PRId32
""")
sub("""					LOGF("\\tAMPR submit write-address failed: address=0x%016" PRIx64
""", """					AR451_STOP("write-address failed; args: address, value, 0", command.address, command.value, 0, LibKernel::KERNEL_ERROR_EFAULT, nullptr);
					LOGF("\\tAMPR submit write-address failed: address=0x%016" PRIx64
""")
sub("""					LOGF("\\tAMM submit command failed: kind=%u va=0x%016" PRIx64
""", """					AR451_STOP("AMM command failed; args: kind, va, size", static_cast<uint32_t>(command.kind), command.va, command.size, result, nullptr);
					LOGF("\\tAMM submit command failed: kind=%u va=0x%016" PRIx64
""")
# A buffer that waits at a command (WaitAddress or a counter) holds every buffer behind it in its priority's queue.
# The worker's waiting branch logs a front that has waited 2 s: the queue, the buffer, the command it waits at (for
# a WaitAddress its address, value, op and the value it reads now) and the queue's length. Once per (buffer, command).
sub("""		if (!done) {
			g_apr_queue_cv.wait_for(lock, std::chrono::microseconds(500));
			continue;
		}
		FinishAprSubmission(front, result, offset);
""", """		if (!done) {
#ifndef BC5_LEAN // exp 0451 (tag ar451): a front that has waited 2 s
			if (Ar451On()) {
				static thread_local uint64_t cb0 = 0;
				static thread_local size_t   at0 = SIZE_MAX;
				static thread_local auto     t0  = std::chrono::steady_clock::now();
				static thread_local bool     said = false;
				if (cb0 != front.command_buffer || at0 != front.next) {
					cb0 = front.command_buffer, at0 = front.next, t0 = std::chrono::steady_clock::now(), said = false;
				} else if (!said && std::chrono::steady_clock::now() - t0 >= std::chrono::seconds(2)) {
					said = true;
					uint64_t a = 0, v = 0, now = 0;
					unsigned op = 0, kind = 99;
					if (front.next < front.ordered.size()) {
						const auto& e = front.ordered[front.next];
						kind          = static_cast<unsigned>(e.kind);
						if (e.kind == CommandKind::WaitAddress) {
							const auto& w = front.state.wait_address_commands[e.index];
							a = w.address, v = w.value, op = static_cast<unsigned>(w.op);
							if (a != 0 && !AprShared::ReadGuest(a, &now)) now = ~0ull; // the review of 2026-12-05: a checked read
						}
					}
					std::fprintf(stderr, "[bc5] exp 0451 (tag ar451): APR queue %zu: buffer 0x%016" PRIx64 " has waited 2 s at command %zu of %zu (kind %u; wait addr 0x%016" PRIx64
					             " value 0x%" PRIx64 " op %u, reads 0x%" PRIx64 "); %zu buffers in the queue\\n",
					             qi, front.command_buffer, front.next, front.ordered.size(), kind, a, v, op, now, queue.size());
				}
			}
#endif
			g_apr_queue_cv.wait_for(lock, std::chrono::microseconds(500));
			continue;
		}
		FinishAprSubmission(front, result, offset);
""")
# ---- fix ow451, BC5_0451_APR_ONE_OWNER (std::getenv: lean too; on unless "0") ----
# Live evidence from the maintainer's run (the top's stack samples, dump-120540/all-stacks.txt): both APR workers
# were in a timed wait, and a thread bc5-apr-wait had been started late. The code shows a race between two owners of
# one queue. With the asynchronous engine (exp 0156) one worker per priority owns g_apr_parked[qi]. Its comment
# says only it pops the queue, and it runs the front with the queue unlocked. But a buffer of AMM maps only
# (amm_only) still runs on the submitting thread. When it stops at a wait, it is pushed into that same queue, and
# StartAprWaitThread starts bc5-apr-wait. That thread pumps every queue under the lock
# (PumpParkedAprBuffersLocked): it runs fronts and pops them. So it can run and pop the very front the worker is
# running unlocked. The worker then finishes a destroyed element and pops the NEXT buffer without running it. That
# buffer's commands, here the title's read and its write of 4, are lost, and the title waits on its label forever.
# With the word on, a waiting amm_only buffer goes to the queue's worker (started if it is not yet) and is woken
# there. The wait thread is never started while the engine is asynchronous, so each queue has one owner. "0": as
# before.
sub("""		StartAprWaitThread();
		if (AmmTrace()) {
			AmmTraceStamp(), std::fprintf(stderr, "amm trace: submission 0x%016" PRIx64 " waits at command %zu of %zu\\n", command_buffer, next,
""", """		if (AprOneOwner() && AprAsync()) { // exp 0451 (tag ow451)
			std::call_once(g_apr_worker_once[qi], [qi] {
				g_apr_worker_live[qi] = true;
				std::thread(AprWorkerThread, qi).detach();
				for (size_t k = 0; k < AprReadahead(); k++) {
					std::thread(AprReaderThread, qi, k).detach();
				}
			});
			g_apr_queue_cv.notify_all();
		} else {
			StartAprWaitThread();
		}
		if (AmmTrace()) {
			AmmTraceStamp(), std::fprintf(stderr, "amm trace: submission 0x%016" PRIx64 " waits at command %zu of %zu\\n", command_buffer, next,
""")
# The review of 2026-12-05 (the top's, from a second model; items checked in the source):
# - ow451's switch is one function, AprOneOwner(), and g_apr_worker_live[qi] is set when a queue's worker starts (in
#   both places that start one). With the word on, PumpParkedAprBuffersLocked skips a queue whose worker runs, so no
#   path left (the synchronous ones included, should AprAsync() ever return false again) pumps a worker's queue.
#   With "0" the pump is as before (the control arm keeps the race).
# - The readers' 1-s limit: its comment named the wait thread's pump as the reason; with ow451 that thread does not
#   start. The limit stays as a safety net for "0".
# - The worker's wait on an empty queue is already a predicate loop (while (queue.empty()) wait). Every push_back
#   into a queue while the engine is asynchronous notifies after it, under the lock: the async submit, and ow451's
#   hand-off. The third push (a buffer queued behind a waiting one) is reached only with AprAsync() false, and pumps
#   at once.
# - The pump's 2-s catcher state is per queue (it runs only under g_apr_queue_mutex).
# - load_stat: a waiting AMM-only buffer counts apr_enter at its push and apr_leave in FinishAprSubmission, on
#   whichever thread finishes it; one that runs to its end on the submitting thread counts neither. Balanced.
sub("""static void PumpParkedAprBuffersLocked() {
	for (auto& queue: g_apr_parked) {
		while (!queue.empty()) {
""", """// exp 0451 (tag ow451): BC5_0451_APR_ONE_OWNER, on unless "0" (std::getenv: lean too). See mkap451.py.
static bool AprOneOwner() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_APR_ONE_OWNER");
		const bool  v = !(e != nullptr && e[0] == '0' && e[1] == 0);
#ifndef BC5_LEAN
		std::fprintf(stderr, "[bc5] exp 0451 (tag ow451): BC5_0451_APR_ONE_OWNER=%d (%s)\\n", v ? 1 : 0,
		             v ? "one owner per APR queue: a waiting AMM-only buffer goes to its queue's worker, and no pump runs a worker's queue" : "off: bc5-apr-wait pumps the queues beside the workers");
#endif
		return v;
	}();
	return b;
}
static std::array<std::atomic<bool>, APR_PRIORITIES> g_apr_worker_live {}; // exp 0451 (tag ow451): set as a queue's worker starts

static void PumpParkedAprBuffersLocked() {
	for (size_t pq = 0; pq < g_apr_parked.size(); pq++) {
		auto& queue = g_apr_parked[pq];
		if (AprOneOwner() && g_apr_worker_live[pq].load()) continue; // exp 0451 (tag ow451): the worker owns it
		while (!queue.empty()) {
""")
# the async submit's start of a worker marks it live
sub("""		std::call_once(g_apr_worker_once[qi], [qi] {
			std::thread(AprWorkerThread, qi).detach();
			for (size_t k = 0; k < AprReadahead(); k++) { // BC5 (experiment 0203): KYTY_BC5_APR_READAHEAD
""", """		std::call_once(g_apr_worker_once[qi], [qi] {
			g_apr_worker_live[qi] = true; // exp 0451 (tag ow451)
			std::thread(AprWorkerThread, qi).detach();
			for (size_t k = 0; k < AprReadahead(); k++) { // BC5 (experiment 0203): KYTY_BC5_APR_READAHEAD
""")
sub("""			// The 1-s limit is a safety net: the wait thread's pump (StartAprWaitThread) pops without a notify.
""", """			// The 1-s limit is a safety net: the wait thread's pump (StartAprWaitThread) pops without a notify. Since
			// exp 0451 (tag ow451) that thread starts only with BC5_0451_APR_ONE_OWNER=0; the limit stays for that.
""")
# catcher: the worker checks that the front it ran is still the front after it locks again
sub("""		lock.unlock();
		const bool done = RunOrderedAprCommands(front.command_buffer, front.state, front.ordered, &front.next, &result, &offset,
		                                        prefetched ? &front.ra_data : nullptr, prefetched ? &front.ra_rc : nullptr);
		lock.lock();
""", """#ifndef BC5_LEAN // exp 0451 (tag ar451): the front this worker runs, to check it after the lock is taken again
		const ParkedAprBuffer* ar451_front = &front;
		const uint64_t         ar451_cb    = front.command_buffer;
#endif
		lock.unlock();
		const bool done = RunOrderedAprCommands(front.command_buffer, front.state, front.ordered, &front.next, &result, &offset,
		                                        prefetched ? &front.ra_data : nullptr, prefetched ? &front.ra_rc : nullptr);
		lock.lock();
#ifndef BC5_LEAN // exp 0451 (tag ar451)
		if (Ar451On() && (queue.empty() || &queue.front() != ar451_front || queue.front().command_buffer != ar451_cb)) {
			static std::atomic<uint64_t> n_moved {0};
			const uint64_t               k = ++n_moved;
			if (k <= 32 || (k & (k - 1)) == 0)
				std::fprintf(stderr, "[bc5] exp 0451 (tag ar451): APR queue %zu: the front this worker ran (buffer 0x%016" PRIx64 ") was popped by another thread meanwhile (#%" PRIu64 ")\\n", qi,
				             ar451_cb, k);
		}
#endif
""")
# catcher: the wait thread's pump, a front that has waited 2 s
sub("""			if (!RunOrderedAprCommands(front.command_buffer, front.state, front.ordered, &front.next, &result,
			                           &offset)) {
				break;
			}
""", """			if (!RunOrderedAprCommands(front.command_buffer, front.state, front.ordered, &front.next, &result,
			                           &offset)) {
#ifndef BC5_LEAN // exp 0451 (tag ar451): a front the pump holds 2 s
				if (Ar451On()) {
					static std::array<uint64_t, APR_PRIORITIES> cb0s {}; // per queue, under g_apr_queue_mutex
					static std::array<size_t, APR_PRIORITIES>   at0s {};
					static std::array<std::chrono::steady_clock::time_point, APR_PRIORITIES> t0s {};
					static std::array<bool, APR_PRIORITIES>     saids {};
					auto& cb0 = cb0s[pq]; auto& at0 = at0s[pq]; auto& t0 = t0s[pq]; auto& said = saids[pq];
					if (cb0 != front.command_buffer || at0 != front.next) {
						cb0 = front.command_buffer, at0 = front.next, t0 = std::chrono::steady_clock::now(), said = false;
					} else if (!said && std::chrono::steady_clock::now() - t0 >= std::chrono::seconds(2)) {
						said = true;
						std::fprintf(stderr, "[bc5] exp 0451 (tag ar451): the pump (bc5-apr-wait or a submit) holds buffer 0x%016" PRIx64 " at command %zu of %zu for 2 s; %zu buffers in its queue\\n",
						             front.command_buffer, front.next, front.ordered.size(), queue.size());
					}
				}
#endif
				break;
			}
""")
open(out, "wb").write(t.encode("utf-8"))
print("ar451: a catcher for an APR buffer that stops before its end")
