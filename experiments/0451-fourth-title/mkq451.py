# BC5 exp 0451 (tag q451): AMM and APR each run on their submitter while their own engine has nothing pending; the
# rest goes to an ordered queue per engine, so an AMM wait never holds an APR buffer.
# usage: python3 -I mkq451.py <src/libs/libAmpr.cpp after mkap451.py, mkam451.py, mkcw451.py, mkp451.py, mkex451.py> <out>
#
# BC5_0451_AMM_SPLIT_RUN=1 (std::getenv: lean too; off unless "1"). Its control arm is the same build with the word off.
# When it is on, it takes the place of p451 (BC5_0451_SUBMITTER_RUNS) and of the old paths for every submit.
#
# Why. Two candidates each failed one way (RUNS.md):
#  - am451 (run u7b): AMM-only buffers went to a queue of their own, and the title touched an AMM range before its map
#    had run (the control u6b failed the same way on that boot, so this is not certain).
#  - p451 (run u9a): every buffer ran on its submitter until its first unmet wait, and AMM and APR shared one queue in
#    submit order. The early exits were gone, but the title submits an AMM buffer that waits on a counter BEFORE the
#    APR buffer that writes that counter. In one ordered queue that writer can never run, and the loading never ended.
# q451 keeps what each got right. Maps are done before Submit returns, unless the buffer waits, as in p451. AMM and
# APR have separate queues, as in am451, so an AMM buffer that waits holds only later AMM buffers.
#
# The model when on, for each submit (an AMM buffer = maps and no reads, the amm_only test BC5 already uses; any
# other buffer is an APR buffer):
#  - Its own engine's queue (AMM: APR_AMM_QUEUE; APR: queue 0, which no other path uses while q451 is on) is empty:
#    the buffer runs at once on the submitting thread, up to its end or its first wait that is not met. The rest goes
#    to the back of its engine's queue.
#  - Its own engine's queue is not empty: the whole buffer goes to the back of that queue (submit order per engine).
#  - Each queue has one worker (the APR queue also has the read-ahead readers). The worker waits with the lock
#    released (condition_variable_any::wait_for), so a held AMM wait never holds the APR engine.
#  - A counter write (exp 0401's e4, kind 0) wakes the workers (notify_all), so an AMM wait on a counter is checked
#    again when a counter changes, not by polling. A worker held at a counter wait sleeps up to 50 ms between checks,
#    as a backstop for a wake-up sent while it was not yet waiting. Address waits keep today's 500 us re-check, because
#    the title's CPU and the GPU write those addresses with no signal to BC5.
#
# Not AnyPS5's model. AnyPS5 32a3047b5d runs a buffer on its caller until a wait, and keeps one pending deque for APR
# and AMM together (p451 ported that, and it hung here). AnyPS5's caller can spin on its wait outside any lock. BC5's
# submitter holds g_apr_queue_mutex while a buffer runs, so it cannot wait in place; the rest must go to a worker.
# TODO(verify): how the PS5's own engines split APR (file reads) from AMM (page-table commands). No public source
# found; the split here is inferred from run u9a (the title's AMM buffer waits on a later APR buffer, which can only
# work if the two engines run apart).
# Known risk: an APR read whose destination is an AMM range with a map still pending in the AMM queue would copy into
# unmapped memory (the F206 exit). In one queue (p451) that cannot happen. ex451 (BC5_0451_EXIT_CATCH=1) names the
# thread and the pending map if it does.
# Cost: as p451, file reads on the title's submitting thread while the APR queue is empty (as before exp 0156).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""// exp 0451 (tag p451): BC5_0451_SUBMITTER_RUNS=1, see mkp451.py (off unless "1")
static bool AprSubmitterRuns() {""", """// exp 0451 (tag q451): BC5_0451_AMM_SPLIT_RUN=1, see mkq451.py (off unless "1")
static bool AmmSplitRun() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_AMM_SPLIT_RUN");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag q451): BC5_0451_AMM_SPLIT_RUN=1 (a buffer runs on its submitter while its engine has nothing pending; the rest in an ordered queue per engine, AMM apart from APR)\\n");
#endif
		return v;
	}();
	return b;
}
constexpr size_t Q451_APR_QUEUE = 0; // exp 0451 (tag q451): the one APR queue while q451 is on
// exp 0451 (tag p451): BC5_0451_SUBMITTER_RUNS=1, see mkp451.py (off unless "1")
static bool AprSubmitterRuns() {""")

sub("""	if (AprSubmitterRuns()) { // exp 0451 (tag p451): AnyPS5 32a3047b5d's model""", """	if (AmmSplitRun()) { // exp 0451 (tag q451): see mkq451.py
		const size_t own = amm_only ? APR_AMM_QUEUE : Q451_APR_QUEUE;
		auto&        oq  = g_apr_parked[own];
		const auto   start_worker = [own] {
			std::call_once(g_apr_worker_once[own], [own] {
				g_apr_worker_live[own] = true;
				std::thread(AprWorkerThread, own).detach();
				for (size_t k = 0; own != APR_AMM_QUEUE && k < AprReadahead(); k++) { // the AMM queue has no reads
					std::thread(AprReaderThread, own, k).detach();
				}
			});
			g_apr_queue_cv.notify_all();
		};
		if (!oq.empty()) { // its engine has a buffer pending or running: submit order per engine
			oq.push_back({command_buffer, state, ordered, 0, submission_id, result_ptr});
			bc5::load_stat::apr_enter();
			start_worker();
			return OK;
		}
		size_t next = 0;
		if (!RunOrderedAprCommands(command_buffer, state, ordered, &next, execution_result, error_offset)) {
			oq.push_back({command_buffer, state, ordered, next, submission_id, result_ptr});
			bc5::load_stat::apr_enter();
			start_worker();
			return OK;
		}
#ifndef BC5_LEAN
		AprShared::Ex451DoneCb(command_buffer); // exp 0451 (tag ex451)
#endif
		if (submission_id != 0) {
			AprShared::SetSubmissionResult(submission_id, *execution_result, *error_offset);
		}
		g_apr_queue_cv.notify_all(); // its maps or writes may meet a worker's wait
		return OK;
	}
	if (AprSubmitterRuns()) { // exp 0451 (tag p451): AnyPS5 32a3047b5d's model""")

# the worker's re-check: a counter wait sleeps until a counter write wakes it (50 ms backstop) while q451 is on
sub("""#endif
			g_apr_queue_cv.wait_for(lock, std::chrono::microseconds(500));
			continue;""", """#endif
			if (AmmSplitRun() && front.next < front.ordered.size() && front.ordered[front.next].kind == CommandKind::Bc5Counter) { // exp 0451 (tag q451)
				g_apr_queue_cv.wait_for(lock, std::chrono::milliseconds(50)); // a counter write wakes it
			} else {
				g_apr_queue_cv.wait_for(lock, std::chrono::microseconds(500));
			}
			continue;""")

sub("""		case 0: Bc5WriteCounterValue(command.counter, command.access, command.operation, command.value); return 0;""",
    """		case 0:
			Bc5WriteCounterValue(command.counter, command.access, command.operation, command.value);
			if (AmmSplitRun()) g_apr_queue_cv.notify_all(); // exp 0451 (tag q451): a counter wait may be met now
			return 0;""")
open(out, "wb").write(t.encode("utf-8"))
print("q451: AMM and APR run on their submitter while their engine has nothing pending; an ordered queue per engine (off unless BC5_0451_AMM_SPLIT_RUN=1)")
