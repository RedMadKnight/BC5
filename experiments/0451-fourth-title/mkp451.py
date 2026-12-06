# BC5 exp 0451 (tag p451): AnyPS5's APR model, a submitted buffer runs on its submitter until its first unmet wait.
# usage: python3 -I mkp451.py <src/libs/libAmpr.cpp after mkap451.py, mkam451.py and mkcw451.py> <out>
#
# BC5_0451_SUBMITTER_RUNS=1 (std::getenv: lean too; off unless "1"; its own control arm is the word off).
# Provenance: AnyPS5 commit 32a3047b5d (github.com/boykopovar/AnyPS5, 2026-10-11, "fix(libkernel): run APR buffers
# past an unsatisfied wait on their own queue", GPL-2.0, core/libs/prx/libkernel/Apr/src/Apr.cpp: _submit, _queue,
# Deferred). Its diff is the emulator's own queueing: a submit lock, one pending deque and one worker thread, the
# Deferred cursor of _execute, and completion ids for the waits. It holds no firmware-derived part: no constants,
# tables, layouts or names from a console module (its compare codes came in the earlier commit 5018b69fba, which this
# port does not touch). The model, not the code, is ported: BC5's own queue, worker and runner are used.
# The model: when nothing submitted earlier is pending or running, a submitted APR or AMM buffer runs at once on the
# submitting thread, until its end or its first wait that is not met. The rest of it, and every APR or AMM buffer
# submitted while anything is pending, goes in submit order into one queue (BC5's extra queue, APR_AMM_QUEUE, from
# mkam451.py) that one worker runs. Priorities are not used, as in AnyPS5. So a buffer's maps and reads are done
# before its Submit returns, unless it waited or something earlier was pending.
# Why: runs u7b and u8a ended early with the title touching AMM memory before its time. Before, BC5 queued every
# buffer with reads for its priority's worker (exp 0156) and ran only AMM-only buffers at once.
# Cost to expect: file reads on the title's submitting thread again, as before exp 0156, where the second title's
# start-up logo ran at 1-3 fps. The read-ahead readers serve the one queue. The submitter holds g_apr_queue_mutex while
# its buffer runs, as AnyPS5's submit lock serialises submits.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""static bool AprAsync() {""", """// exp 0451 (tag p451): BC5_0451_SUBMITTER_RUNS=1, see mkp451.py (off unless "1")
static bool AprSubmitterRuns() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_SUBMITTER_RUNS");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag p451): BC5_0451_SUBMITTER_RUNS=1 (a buffer runs on its submitter until an unmet wait; the rest and all later ones in one ordered queue)\\n");
#endif
		return v;
	}();
	return b;
}
static bool AprAsync() {""")

sub("""	if (AprAsync() && !amm_only) {
		// Experiment 0156: queued for the priority's worker; the submit returns at once.""", """	if (AprSubmitterRuns()) { // exp 0451 (tag p451): AnyPS5 32a3047b5d's model
		auto&      serial       = g_apr_parked[APR_AMM_QUEUE]; // one queue for every priority and for AMM
		const auto start_worker = [] {
			std::call_once(g_apr_worker_once[APR_AMM_QUEUE], [] {
				g_apr_worker_live[APR_AMM_QUEUE] = true;
				std::thread(AprWorkerThread, APR_AMM_QUEUE).detach();
				for (size_t k = 0; k < AprReadahead(); k++) {
					std::thread(AprReaderThread, APR_AMM_QUEUE, k).detach();
				}
			});
			g_apr_queue_cv.notify_all();
		};
		if (!serial.empty()) { // an earlier buffer is pending or running (the worker pops its front only when done)
			serial.push_back({command_buffer, state, ordered, 0, submission_id, result_ptr});
			bc5::load_stat::apr_enter();
			start_worker();
			return OK;
		}
		size_t next = 0;
		if (!RunOrderedAprCommands(command_buffer, state, ordered, &next, execution_result, error_offset)) {
			serial.push_back({command_buffer, state, ordered, next, submission_id, result_ptr});
			bc5::load_stat::apr_enter();
			start_worker();
			return OK;
		}
		if (submission_id != 0) {
			AprShared::SetSubmissionResult(submission_id, *execution_result, *error_offset);
		}
		g_apr_queue_cv.notify_all(); // its maps or writes may meet a worker's wait
		return OK;
	}
	if (AprAsync() && !amm_only) {
		// Experiment 0156: queued for the priority's worker; the submit returns at once.""")
open(out, "wb").write(t.encode("utf-8"))
print("p451: a buffer runs on its submitter until its first unmet wait (off unless BC5_0451_SUBMITTER_RUNS=1)")
