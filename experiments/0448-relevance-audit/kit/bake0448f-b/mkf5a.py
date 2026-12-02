#!/usr/bin/env python3
# bake 0448f (b), part 5a (tag fl448), after mkf7a.py. The flip-label wait served on the CPU (top level and in pieces)
# no longer ends at 100 ms for a flip whose MARKER IS IN THE STREAM (g_ef_marked > 0): that flip's completion runs on the
# completion queue and the copy thread behind the marker's fence (part 6's reading: with the module's defaults the EOP
# flip's completion leaves the title's thread already: VideoOutSubmitFlip is posted, the copy wait is its own thread), so
# the wait ends when VideoOut has finished with the buffer, as the console's display side ends it. The run of 07:16
# (FL_CATCH) found every forced clear after a 100-ms bound with the buffer's flip pending (25 of 8,038 waits in 240 s):
# those waits now go on. A flip requested but whose marker is NOT yet in the stream keeps today's bounded wait (counted in
# the normal build), and so does the stock module (no EOP flip). BC5_0448_FLIP_LABEL_BOUND=1: the stand-in everywhere,
# for one A/B; leaves after acceptance.
import sys

p = sys.argv[1]
s = open(p, encoding='utf-8', errors='surrogateescape').read()


def rep(a, b, n=1, what=''):
    global s
    assert s.count(a) == n, (what or a[:90], s.count(a))
    s = s.replace(a, b)


rep('''static std::atomic<int> g_ef_marked[64] = {};       // exp 0439 (tag ew2439): per buffer, flips whose marker is in the stream and not yet cleared''',
    '''static std::atomic<int> g_ef_marked[64] = {};       // exp 0439 (tag ew2439): per buffer, flips whose marker is in the stream and not yet cleared
// exp 0448 (tag fl448): a served flip-label wait for a flip whose marker is in the stream waits until the flip is done
// (no 100 ms bound); BC5_0448_FLIP_LABEL_BOUND=1 is the stand-in (the bound everywhere), off unless "1"
static bool fl448_unbounded() {
	static const bool bound = [] {
		const char* e = std::getenv("BC5_0448_FLIP_LABEL_BOUND");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return !bound && ef_on();
}''', what='g_ef_marked')
# top level, the busy wait while the marked flip completes
rep('''								while (g_ef_marked[ew_idx].load() > 0 && SoftCp::now_ns() - tw < 100'000'000ull)''',
    '''								while (g_ef_marked[ew_idx].load() > 0 && (fl448_unbounded() || SoftCp::now_ns() - tw < 100'000'000ull)) // exp 0448 (tag fl448)''',
    what='the top-level busy wait')
# top level, the label still set: first the marked flip with no bound, then today's bounded wait
rep('''							if (g_flip_pending[idx].load() > 0) {
								const uint64_t tw = SoftCp::now_ns();
								while (g_flip_pending[idx].load() > 0 && (ef_on() ? g_ef_marked[idx].load() > 0 : !wait_satisfied(p, op == 0x93)) && SoftCp::now_ns() - tw < 100'000'000ull) {''',
    '''							if (g_flip_pending[idx].load() > 0) {
								const uint64_t tw = SoftCp::now_ns();
								if (fl448_unbounded()) // exp 0448 (tag fl448): a flip whose marker is in the stream: until it is done
									while (g_flip_pending[idx].load() > 0 && g_ef_marked[idx].load() > 0 && !wait_satisfied(p, op == 0x93)) std::this_thread::sleep_for(std::chrono::microseconds(50));
								while (g_flip_pending[idx].load() > 0 && (ef_on() ? g_ef_marked[idx].load() > 0 : !wait_satisfied(p, op == 0x93)) && SoftCp::now_ns() - tw < 100'000'000ull) {''',
    what='the top-level label wait')
# in pieces
rep('''						while (g_flip_pending[idx].load() > 0 && (fwfix || !wait_satisfied(p, is64)) && SoftCp::now_ns() - tw < fl_bound)''',
    '''						if (fl448_unbounded()) // exp 0448 (tag fl448): a flip whose marker is in the stream: until it is done
							while (g_flip_pending[idx].load() > 0 && g_ef_marked[idx].load() > 0 && !wait_satisfied(p, is64)) std::this_thread::sleep_for(std::chrono::microseconds(50));
						while (g_flip_pending[idx].load() > 0 && (fwfix || !wait_satisfied(p, is64)) && SoftCp::now_ns() - tw < fl_bound)''',
    what='the piece wait')
open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(s)
print('mkf5a: part 5a (fl448)')
