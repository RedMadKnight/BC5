#!/usr/bin/env python3
# bake 0448f (b), parts 3 and 4 (kit/PLAN-0448F-FAITHFUL.md), after mkf12.py:
#   part 3 (tag ex448): the exit. The gate stays (no new submit once the exit has begun); then every submit already past
#     it ends, and every job in the job record completes, with no bound of ours. A job the GPU does not finish is the
#     completion thread's fence timeout and its fault record (exp 0412), as at any other time: the exit no longer turns
#     that off. No label is written by the host (no CPU ladder, no host-job ladder).
#     BC5_0448_EXIT_LADDER=1: the stand-in (priv113's drain with its ladders and bounds), for one A/B; leaves after acceptance.
#   part 4 (tag pr448): the present after the decompress. The present of a surface whose decompress is on the GPU waits
#     for that job's completion (its callback runs behind the job's fence on the completion queue), with no bound of ours;
#     a job the GPU does not finish is the completion thread's fault record. BC5_0448_PRESENT_POLL=1: the stand-in (the
#     2 s bound, then read as compressed), for one A/B; leaves after acceptance.
import sys

p = sys.argv[1]
s = open(p, encoding='utf-8', errors='surrogateescape').read()


def rep(a, b, n=1, what=''):
    global s
    assert s.count(a) == n, (what or a[:90], s.count(a))
    s = s.replace(a, b)


# ---- part 3
rep('''static std::atomic<bool> g_pl_exit {false};''', '''static std::atomic<bool> g_pl_exit {false};
static bool ex448_ladder() { // exp 0448 (tag ex448): BC5_0448_EXIT_LADDER=1, the stand-in exit (off unless "1")
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_EXIT_LADDER");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}''', what='the exit flag')
rep('''static void pl439_exit_drain() {
	static std::atomic<bool> once {false};
	if (once.exchange(true)) return;
	g_pl_exit.store(true);''', '''static void pl439_exit_drain_ladder();
// exp 0448 (tag ex448): the exit as the console's process ends: nothing new is submitted, every job the title submitted
// completes. A job the GPU does not finish is a fence timeout on the completion thread and its fault record.
static void pl439_exit_drain() {
	if (ex448_ladder()) {
		pl439_exit_drain_ladder();
		return;
	}
	static std::atomic<bool> once {false};
	if (once.exchange(true)) return;
	g_pl_exit.store(true); // the gate: no new submit from here
	const uint64_t t0   = SoftCp::now_ns();
	const int      sub0 = g_pl_inflight.load();
	while (g_pl_inflight.load() > 0) std::this_thread::sleep_for(std::chrono::microseconds(200)); // the submits past the gate end
	const uint64_t t_sub = SoftCp::now_ns() - t0;
	for (;;) { // every job in the record completes (the completion thread marks it done, or ends the run with a record)
		size_t in_flight = 0;
		{
			std::lock_guard lk(g_pl_mu);
			for (const Pl439Job& j: g_pl_jobs)
				if (j.id != 0 && !j.done) in_flight++;
		}
		if (in_flight == 0) break;
		std::this_thread::sleep_for(std::chrono::milliseconds(1));
	}
	std::fprintf(stderr, "[bc5] exp 0448 (tag ex448): exit: %d submit(s) in progress at the flag, done after %.3f s; every job completed after %.3f s; no label written by the host\\n", sub0,
	             static_cast<double>(t_sub) / 1e9, static_cast<double>(SoftCp::now_ns() - t0) / 1e9);
	std::fflush(stderr);
}
static void pl439_exit_drain_ladder() { // exp 0439 (tag pl439, pl439d, ex113): the stand-in, BC5_0448_EXIT_LADDER=1 only
	static std::atomic<bool> once {false};
	if (once.exchange(true)) return;
	g_pl_exit.store(true);''', what='the exit drain')
rep('''		if (g_pl_exit.load()) { // exp 0439 (tag pl439e): the exit drain owns the end; a timeout during it is not a fault record''',
    '''		if (g_pl_exit.load() && ex448_ladder()) { // exp 0439 (tag pl439e): the stand-in exit owns the end; exp 0448 (tag ex448): only the stand-in''',
    what='the fault path during the exit')

# ---- part 4
rep('''			if (!dc::g_cv.wait_for(lk, std::chrono::seconds(2), [&] { const dc::Surface* m = newest(); return m == nullptr || !m->pending; })) {''',
    '''			static const bool poll = [] { // exp 0448 (tag pr448): BC5_0448_PRESENT_POLL=1, the stand-in 2 s bound (off unless "1")
				const char* e = std::getenv("BC5_0448_PRESENT_POLL");
				return e != nullptr && e[0] == '1' && e[1] == 0;
			}();
			const auto done = [&] { const dc::Surface* m = newest(); return m == nullptr || !m->pending; };
			if (!poll) dc::g_cv.wait(lk, done); // exp 0448 (tag pr448): the decompress job's completion, behind its fence
			else if (!dc::g_cv.wait_for(lk, std::chrono::seconds(2), done)) {''', what='the present wait')
open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(s)
print('mkf34: parts 3 (ex448) and 4 (pr448)')
