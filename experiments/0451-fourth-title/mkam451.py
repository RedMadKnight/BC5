# BC5 exp 0451 (tags am451, ar451): the AMM queue fix, and the catcher's counter line.
# usage: python3 -I mkam451.py <src/libs/libAmpr.cpp after mkap451.py> <out>
# Found in run u6a (RUNS.md): the fourth title got into its loading, and at about 300 s APR queue 0 held buffer
# 0x1005570680, an AMM-only buffer of 2 commands, at its command 0 (kind 5, a counter wait of exp 0401's e4), with 5
# buffers queued behind it. It never went on. At about 340 s the gfx ring hung (the box went down).
#
# am451, BC5_0451_AMM_QUEUE (std::getenv: lean too; on unless "0"). An AMM-only buffer runs on the submitting thread
# at once (as before). When it stops at a wait, the rest of it no longer goes into the APR queue of its priority. It
# goes to a queue of its own, the AMM queue (the last of g_apr_parked, never chosen by a priority), with its own worker
# and no readers. The APR queues behind it go on. Before, the buffer sat at the front of an APR queue: any later
# buffer of that queue waited behind it, and if one of those wrote the counter it waited for, the queue never moved
# again. Source: AnyPS5 (github.com/boykopovar/AnyPS5 f145139, core/libs/prx/libkernel/Apr/src/Apr.cpp, GPL-2.0)
# runs AmmSubmit on its caller's own thread (line 642) and a counter wait spins there (line 588), apart from every APR
# submit. TODO(verify): the PS5's own engine layout (an AMM queue beside the APR priorities). Buffers in the AMM queue
# keep their order among themselves. A new AMM-only buffer still runs at once on its submitter, as before: this fix
# changes only where a waiting one goes. "0": as before.
#
# The order of AMM against APR in AnyPS5 (the top's item 3; f145139, the same file): every submit, APR
# (sceKernelAprSubmitCommandBuffer, line 705, priority ignored) and AMM (AmmSubmit, line 642), runs _execute on its
# caller's thread, at once and to its end. A wait (WaitOnAddress, WaitOnCounter, line 579-589) spins on that thread
# with no lock held. g_counterWrites (line 167) is held only around a counter write (line 210). So an APR buffer
# submitted from another thread writes the counter while an AMM buffer waits on it. Between the two kinds AnyPS5 keeps
# only each thread's own submit order; there is no queue of the AMM's priority. am451 keeps that: the AMM queue's
# worker runs its front with g_apr_queue_mutex released (AprWorkerThread unlocks around RunOrderedAprCommands), a
# counter wait not met returns at once (Bc5RunCounterCommand0401 run == 1), and the worker's 500-us wait_for releases
# the mutex, so no APR queue waits on it. Not as AnyPS5: BC5 still runs one priority's APR buffers in submit order
# across all threads (exp 0156); a waiting APR buffer holds its priority's queue. Not changed here.
#
# ar451, counter line (normal only, BC5_0451_AR_CATCH=1): the worker's 2-s line for a front held at a counter wait
# also gives the counter, the reference, the mask, the compare code and the counter's value now, and every queued
# buffer that writes that counter (queue:position, the first 8).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""static std::array<std::deque<ParkedAprBuffer>, APR_PRIORITIES> g_apr_parked;
""", """// exp 0451 (tag am451): one queue more than the priorities, the AMM queue (see AprAmmQueueOn); no priority maps to it
constexpr size_t                                   APR_AMM_QUEUE = APR_PRIORITIES;
constexpr size_t                                   APR_QUEUES    = APR_PRIORITIES + 1;
static std::array<std::deque<ParkedAprBuffer>, APR_QUEUES> g_apr_parked;
""")
sub("static std::array<std::atomic<bool>, APR_PRIORITIES> g_apr_worker_live {};",
    "static std::array<std::atomic<bool>, APR_QUEUES> g_apr_worker_live {};")
sub("static std::array<std::once_flag, APR_PRIORITIES> g_apr_worker_once;",
    "static std::array<std::once_flag, APR_QUEUES> g_apr_worker_once;")
sub("""					static std::array<uint64_t, APR_PRIORITIES> cb0s {}; // per queue, under g_apr_queue_mutex
					static std::array<size_t, APR_PRIORITIES>   at0s {};
					static std::array<std::chrono::steady_clock::time_point, APR_PRIORITIES> t0s {};
					static std::array<bool, APR_PRIORITIES>     saids {};
""", """					static std::array<uint64_t, APR_QUEUES> cb0s {}; // per queue, under g_apr_queue_mutex
					static std::array<size_t, APR_QUEUES>   at0s {};
					static std::array<std::chrono::steady_clock::time_point, APR_QUEUES> t0s {};
					static std::array<bool, APR_QUEUES>     saids {};
""")

# the switch, beside AprOneOwner
sub("""static std::array<std::atomic<bool>, APR_QUEUES> g_apr_worker_live {}; // exp 0451 (tag ow451): set as a queue's worker starts""",
    """static std::array<std::atomic<bool>, APR_QUEUES> g_apr_worker_live {}; // exp 0451 (tag ow451): set as a queue's worker starts
// exp 0451 (tag am451): BC5_0451_AMM_QUEUE, on unless "0" (std::getenv: lean too). See mkam451.py.
static bool AprAmmQueueOn() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_AMM_QUEUE");
		const bool  v = !(e != nullptr && e[0] == '0' && e[1] == 0);
#ifndef BC5_LEAN
		std::fprintf(stderr, "[bc5] exp 0451 (tag am451): BC5_0451_AMM_QUEUE=%d (%s)\\n", v ? 1 : 0,
		             v ? "a waiting AMM-only buffer goes to the AMM queue, apart from the APR priority queues" : "off: it waits at the front of its priority's APR queue");
#endif
		return v;
	}();
	return b;
}""")

# the hand-off
sub("""	if (!RunOrderedAprCommands(command_buffer, state, ordered, &next, execution_result, error_offset)) {
		queue.push_back({command_buffer, state, ordered, next, submission_id, result_ptr});
		bc5::load_stat::apr_enter(); // experiment 0415 (ls415)
		if (AprOneOwner() && AprAsync()) { // exp 0451 (tag ow451)
			std::call_once(g_apr_worker_once[qi], [qi] {
				g_apr_worker_live[qi] = true;
				std::thread(AprWorkerThread, qi).detach();
				for (size_t k = 0; k < AprReadahead(); k++) {
					std::thread(AprReaderThread, qi, k).detach();
				}
			});
""", """	if (!RunOrderedAprCommands(command_buffer, state, ordered, &next, execution_result, error_offset)) {
		// exp 0451 (tag am451): a waiting AMM-only buffer goes to the AMM queue, not to its priority's APR queue
		const size_t wq = amm_only && AprAmmQueueOn() && AprAsync() ? APR_AMM_QUEUE : qi;
		g_apr_parked[wq].push_back({command_buffer, state, ordered, next, submission_id, result_ptr});
		bc5::load_stat::apr_enter(); // experiment 0415 (ls415)
		if (AprOneOwner() && AprAsync()) { // exp 0451 (tag ow451)
			std::call_once(g_apr_worker_once[wq], [wq] {
				g_apr_worker_live[wq] = true;
				std::thread(AprWorkerThread, wq).detach();
				for (size_t k = 0; wq != APR_AMM_QUEUE && k < AprReadahead(); k++) { // the AMM queue has no reads
					std::thread(AprReaderThread, wq, k).detach();
				}
			});
""")

# the catcher's counter line, after the worker's 2-s line
sub("""					std::fprintf(stderr, "[bc5] exp 0451 (tag ar451): APR queue %zu: buffer 0x%016" PRIx64 " has waited 2 s at command %zu of %zu (kind %u; wait addr 0x%016" PRIx64
					             " value 0x%" PRIx64 " op %u, reads 0x%" PRIx64 "); %zu buffers in the queue\\n",
					             qi, front.command_buffer, front.next, front.ordered.size(), kind, a, v, op, now, queue.size());
""", """					std::fprintf(stderr, "[bc5] exp 0451 (tag ar451): APR queue %zu: buffer 0x%016" PRIx64 " has waited 2 s at command %zu of %zu (kind %u; wait addr 0x%016" PRIx64
					             " value 0x%" PRIx64 " op %u, reads 0x%" PRIx64 "); %zu buffers in the queue\\n",
					             qi, front.command_buffer, front.next, front.ordered.size(), kind, a, v, op, now, queue.size());
					if (front.next < front.ordered.size() && front.ordered[front.next].kind == CommandKind::Bc5Counter) { // exp 0451 (tag ar451)
						const auto& c = front.state.bc5_counter_commands[front.ordered[front.next].index];
						std::string where;
						size_t      n_w = 0;
						for (size_t q = 0; q < g_apr_parked.size(); q++) { // under g_apr_queue_mutex; the state vectors are not changed by a run
							for (size_t p = 0; p < g_apr_parked[q].size(); p++) {
								for (const auto& cc: g_apr_parked[q][p].state.bc5_counter_commands) {
									if (cc.kind == 0 && cc.counter == c.counter) {
										if (++n_w <= 8) where += " " + std::to_string(q) + ":" + std::to_string(p);
										break;
									}
								}
							}
						}
						std::fprintf(stderr, "[bc5] exp 0451 (tag ar451): APR queue %zu: the held command is a counter %s: counter %u access %u compare %u reference 0x%" PRIx64 " mask 0x%" PRIx64
						             ", the counter reads 0x%" PRIx64 " now; the buffer has %zu maps, %zu reads, %zu address writes, %zu counter commands; %zu queued buffers write the counter (queue:position)%s\\n",
						             qi, c.kind == 1 ? "wait" : "command", static_cast<unsigned>(c.counter), static_cast<unsigned>(c.access), static_cast<unsigned>(c.compare), c.value,
						             c.mask, Bc5ReadCounter(c.counter, c.access), front.state.amm_map_commands.size(), front.state.read_file_commands.size(),
						             front.state.write_address_commands.size(), front.state.bc5_counter_commands.size(), n_w, where.c_str());
					}
""")
sub("""static int Bc5RunCounterCommand0401(const CommandBufferState::Bc5CounterCommand& command);
""", """static int Bc5RunCounterCommand0401(const CommandBufferState::Bc5CounterCommand& command);
static uint64_t Bc5ReadCounter(uint32_t index, uint8_t access); // exp 0451 (tag ar451): defined below
""")

# sw451 (mkr451w.py in bc5LleAgc.cpp, normal only): the queued APR/AMM buffers that write an address. An address
# write, or a counter-to-address write (counter kinds 2 and 3), whose 8-byte word holds the address. Each as
# " q:p cb 0x.. at a/n write 0x..", the first that fit; returns how many. Under g_apr_queue_mutex; reads only.
sub("""static void StartAprWaitThread() {""", """#ifndef BC5_LEAN // exp 0451 (tag sw451)
extern "C" size_t bc5_apr_writers0451(uint64_t address, char* out, size_t out_size) {
	size_t n = 0, used = 0;
	if (out != nullptr && out_size != 0) out[0] = 0;
	std::scoped_lock lock(g_apr_queue_mutex);
	for (size_t q = 0; q < g_apr_parked.size(); q++) {
		for (size_t p = 0; p < g_apr_parked[q].size(); p++) {
			const auto& b = g_apr_parked[q][p];
			for (const auto& e: b.ordered) {
				uint64_t a = 0, v = 0;
				if (e.kind == CommandKind::WriteAddress) {
					a = b.state.write_address_commands[e.index].address, v = b.state.write_address_commands[e.index].value;
				} else if (e.kind == CommandKind::Bc5Counter) {
					const auto& c = b.state.bc5_counter_commands[e.index];
					if (c.kind == 2 || c.kind == 3) a = c.address, v = c.counter;
				}
				if (a == 0 || (a & ~7ull) != (address & ~7ull)) continue;
				n++;
				if (out != nullptr && used + 96 < out_size)
					used += static_cast<size_t>(std::snprintf(out + used, out_size - used, " %zu:%zu cb 0x%" PRIx64 " at %zu/%zu %s 0x%" PRIx64, q, p, b.command_buffer, b.next,
					                                          b.ordered.size(), e.kind == CommandKind::WriteAddress ? "write" : "counter", v));
				break;
			}
		}
	}
	return n;
}
#endif
static void StartAprWaitThread() {""")
open(out, "wb").write(t.encode("utf-8"))
print("am451: the AMM queue; ar451: the counter line")
