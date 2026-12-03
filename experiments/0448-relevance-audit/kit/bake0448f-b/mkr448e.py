#!/usr/bin/env python3
# bake 0448f (r), on the eo448 v2 + fw448 unit 9ba10f63 (tag nb448): the maintainer's test of 2026-12-03, every timed
# bound on the wait and ordering path taken away, to see how the system behaves without them. A bound let the work go on
# as if a wait had been met (8 ms for a GFX buffer's CPU-served wait on the game's thread, 2 s for an acb's and for other
# threads', 8 ms for w428's poll and its split, the 2-ms cycle break, 100 ms for a marked flip's hold and a piece's
# flip-label wait, 2 ms for F10's writer registration, 2 s for an acb's ring placement, 2 s for waitIdle). With
# BC5_0448_NO_BOUNDS (std::getenv: lean too; on unless "0") each of those waits until its condition holds:
# - a CPU-served wait (any kind, any thread) until the label satisfies it, or its writer is on a ring (w428: then the
#   wait is kept for the GPU, as before); on the game's thread a GFX buffer that can be split sends its head first and
#   then waits (what the old path did only after its bound), so a buffer whose own earlier packets write what another
#   queue waits for does not hold them back; the cycle break (not waited for) is gone;
# - a marked flip's hold and a piece's flip-label wait until the flip is done (fw448 serves the top-level label wait);
# - F10: until the label's writers are registered and gone;
# - pl448: until a ring is free for the queue;
# - waitIdle: until the completion queues are empty.
# Only the exit drain (g_pl_exit) and a wedged device end a wait early. Kept as they are: the exit drain's own bounds
# (5 s, 3 s), the diagnostic arms (rr439, ser439, rb439: off by default), and the kernel's GPU timeout (10 s).
# A wait that never ends is the result this test looks for: in the normal build one line names it when it has held 1 s
# (where, the label or queue); lean shows it as a stall (the box stays up: the CPU waits, not the GPU).
# BC5_0448_NO_BOUNDS=0 gives kitRd's behaviour (every bound as before).
#   mkr448e.py <bc5LleAgc.cpp 9ba10f63> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '9ba10f63', 'not the (r)+eo448 v2+fw448 unit 9ba10f63'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


# the word and the 1-s line, after fw448's helper
rep('''// a flip label's wait, until the label satisfies it (VideoOut's clear after the flip); no bound, no forced clear
''', r'''// exp 0448 (tag nb448): see mkr448e.py. BC5_0448_NO_BOUNDS (std::getenv: lean too; on unless "0").
static bool nb448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_NO_BOUNDS");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
// called from inside a wait that had a bound: always true (go on waiting); normal: one line when it has held 1 s
static bool nb448_hold([[maybe_unused]] uint64_t t0, [[maybe_unused]] const char* where, [[maybe_unused]] uint64_t what) {
#ifndef BC5_LEAN // exp 0448 (tag nb448): a diagnostic line
	static thread_local uint64_t said_t0 = 0;
	if (said_t0 != t0 && SoftCp::now_ns() - t0 >= 1'000'000'000ull) {
		said_t0 = t0;
		std::fprintf(stderr, "[bc5] exp 0448 (tag nb448): a wait with no bound has held 1 s: %s (0x%" PRIx64 ")\n", where, what);
	}
#endif
	return true;
}
// a flip label's wait, until the label satisfies it (VideoOut's clear after the flip); no bound, no forced clear
''')
# pl448: a compute-ring placement held for a free ring
rep('''(!pl448_noshare() && SoftCp::now_ns() - th >= 2'000'000'000ull)''',
    '''(!pl448_noshare() && !(nb448_on() && nb448_hold(th, "an acb's compute-ring placement (pl448)", static_cast<uint64_t>(queue))) && SoftCp::now_ns() - th >= 2'000'000'000ull)''')
# F10: the label's writer registration and their pending writes
rep('''		if (!list_busy || SoftCp::now_ns() - t0 >= 2'000'000ull) break;''',
    '''		if (!list_busy || (!(nb448_on() && !g_pl_exit.load() && nb448_hold(t0, "a label's writer registration (F10)", label)) && SoftCp::now_ns() - t0 >= 2'000'000ull)) break;''')
rep('''			if (SoftCp::now_ns() - t0 >= 2'000'000ull) {
				bound = true;''', '''			if (!(nb448_on() && !g_pl_exit.load() && nb448_hold(t0, "a label's writers in flight (F10)", label)) && SoftCp::now_ns() - t0 >= 2'000'000ull) {
				bound = true;''')
# a marked flip's hold (ew2439)
rep('''|| SoftCp::now_ns() - tw < 100'000'000ull)) // exp 0448 (tags fl448, ep448)''',
    '''|| (nb448_on() && !g_pl_exit.load() && nb448_hold(tw, "a marked flip's hold (ew2439), buffer", ew_idx)) || SoftCp::now_ns() - tw < 100'000'000ull)) // exp 0448 (tags fl448, ep448, nb448)''')
# w428's poll and its wait after the split
rep('''								if (SoftCp::now_ns() - t2 >= 8'000'000ull) { res = 4; break; }''',
    '''								if (nb448_on()) { // exp 0448 (tag nb448)
									if (g_pl_exit.load() || (g_dev && g_dev->wedged())) { res = 4; break; }
									nb448_hold(t2, "a GFX buffer's wait polled for its writer (w428)", label);
								} else if (SoftCp::now_ns() - t2 >= 8'000'000ull) { res = 4; break; }''')
rep('''							if (SoftCp::now_ns() - t1 >= 8'000'000ull) break;''',
    '''							if (nb448_on()) { // exp 0448 (tag nb448)
								if (g_pl_exit.load() || (g_dev && g_dev->wedged())) break;
								nb448_hold(t1, "a GFX buffer's wait after its head split (w428)", label);
							} else if (SoftCp::now_ns() - t1 >= 8'000'000ull) break;''')
# the cycle break: gone with the bounds (a buffer that can be split sends its head first, below)
rep('''					if (on_game_thread() && !wait_satisfied(p, op == 0x93)) {
						for (int k = 0; k < 40''', '''					if (!nb448_on() && on_game_thread() && !wait_satisfied(p, op == 0x93)) { // exp 0448 (tag nb448): no cycle break
						for (int k = 0; k < 40''')
# the main CPU-served wait: with no bound, a GFX buffer that can be split goes straight to the split below (head first)
rep('''					if (!broken && (!g_dev || !g_dev->wedged())) {
						while (!(ok = wait_satisfied(p, op == 0x93))) {
							if (SoftCp::now_ns() - t0 >= limit) break;''', '''					if (!broken && (!g_dev || !g_dev->wedged()) && !(nb448_on() && dry_here && on_game_thread() && i > start && !wait_satisfied(p, op == 0x93))) { // exp 0448 (tag nb448)
						while (!(ok = wait_satisfied(p, op == 0x93))) {
							if (nb448_on()) { // exp 0448 (tag nb448)
								if (g_pl_exit.load() || (g_dev && g_dev->wedged())) break;
								nb448_hold(t0, "a CPU-served wait", label);
							} else if (SoftCp::now_ns() - t0 >= limit) break;''')
rep('''							if (SoftCp::now_ns() - t1 >= limit) break;''', '''							if (nb448_on()) { // exp 0448 (tag nb448)
								if (g_pl_exit.load() || (g_dev && g_dev->wedged())) break;
								nb448_hold(t1, "a CPU-served wait after its head split", label);
							} else if (SoftCp::now_ns() - t1 >= limit) break;''')
# a piece's flip-label wait (fl439)
rep('''&& SoftCp::now_ns() - tw < fl_bound)''',
    '''&& ((nb448_on() && !g_pl_exit.load() && nb448_hold(tw, "a flip-label wait in a piece (fl439), label", label)) || SoftCp::now_ns() - tw < fl_bound))''')
# waitIdle (R3)
rep('''						if (SoftCp::now_ns() - t0 >= 2'000'000'000ull) {
							gave_up = true;''', '''						if (!(Direct::nb448_on() && Direct::nb448_hold(t0, "waitIdle: the completion queues", 0)) && SoftCp::now_ns() - t0 >= 2'000'000'000ull) {
							gave_up = true;''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
