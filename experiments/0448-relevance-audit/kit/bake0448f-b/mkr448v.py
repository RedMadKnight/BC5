#!/usr/bin/env python3
# bake 0448f kitRv (the next swap candidate), the unit part (tag nb448v), on kitRu's unit 1dc205f8: nb448's bounds come
# back as the default, and each bound can be taken away on its own.
# Why: kitRu's re-acceptance broke the second title on normal (records 20261203-204612, -210014: a cross-queue label that
# an acb zeroed reads a 64-bit stamp again before the GFX buffer that waits for 0 reads it; the box down). The A/B on
# kitRu's binary: every word old (arm K) 2 of 3, BC5_0448_NO_BOUNDS=0 alone (arm 1) 3 of 3. With the bounds the buffer
# goes on after 8 ms; without them it stands until a stamp from the next frame is there. The bounds mask a race that
# "no timed give-up" needs fixed at its source first: a later, separate step.
# BC5_0448_NO_BOUNDS (std::getenv: lean too) now names the bounds to take away:
#   unset or "0"  none: every bound as in (k) (the new default)
#   "1"           all of them (nb448 as in kitRd-kitRu)
#   letters       those bounds only:
#     w  w428's two-ring GFX wait: the 8-ms poll for its writer, and the 8-ms wait after its head split (exp 0428 SPLIT_LATE=3)
#     c  the 2-ms cycle break of a game-thread GFX wait whose writer's queue waits on this buffer (run 123)
#     s  a CPU-served wait's own limit (8 ms on the game's thread, 2 s elsewhere), and the same after its head split
#     e  a marked flip's hold (ew2439, 100 ms)
#     l  a piece's flip-label wait (fl439, 100 ms)
#     f  F10: a label's writer registration and its writers in flight (2 ms each)
#     p  an acb's compute-ring placement (pl448, 2 s)
#     i  waitIdle's wait for the completion queues (2 s)
# Normal: nb448's 1-s line, unchanged, for a bound taken away that holds 1 s.
#   mkr448v.py <bc5LleAgc.cpp 1dc205f8> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '1dc205f8', 'not the kitRu unit 1dc205f8'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''// exp 0448 (tag nb448): see mkr448e.py. BC5_0448_NO_BOUNDS (std::getenv: lean too; on unless "0").
static bool nb448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_NO_BOUNDS");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
''', '''// exp 0448 (tag nb448): see mkr448e.py; tag nb448v (mkr448v.py): BC5_0448_NO_BOUNDS (std::getenv: lean too) names the bounds
// taken away: unset or "0" none (the bounds as in (k)), "1" all, else the letters w c s e l f p i.
static bool nb448_at(char which) {
	static const std::string v = [] {
		const char* e = std::getenv("BC5_0448_NO_BOUNDS");
		const std::string r = e == nullptr || (e[0] == '0' && e[1] == 0) ? std::string() : ((e[0] == '1' && e[1] == 0) ? std::string("wcselfpi") : std::string(e));
		std::fprintf(stderr, "[bc5] exp 0448 (tag nb448v): bounds taken away: %s\\n", r.empty() ? "none" : r.c_str());
		return r;
	}();
	return v.find(which) != std::string::npos;
}
''')
rep('''(!pl448_noshare() && !(nb448_on() && nb448_hold(th, "an acb's compute-ring placement (pl448)"''',
    '''(!pl448_noshare() && !(nb448_at('p') && nb448_hold(th, "an acb's compute-ring placement (pl448)"''')
rep('''if (!list_busy || (!(nb448_on() && !g_pl_exit.load() && nb448_hold(t0, "a label's writer registration (F10)"''',
    '''if (!list_busy || (!(nb448_at('f') && !g_pl_exit.load() && nb448_hold(t0, "a label's writer registration (F10)"''')
rep('''if (!(nb448_on() && !g_pl_exit.load() && nb448_hold(t0, "a label's writers in flight (F10)"''',
    '''if (!(nb448_at('f') && !g_pl_exit.load() && nb448_hold(t0, "a label's writers in flight (F10)"''')
rep('''|| (nb448_on() && !g_pl_exit.load() && nb448_hold(tw, "a marked flip's hold (ew2439), buffer"''',
    '''|| (nb448_at('e') && !g_pl_exit.load() && nb448_hold(tw, "a marked flip's hold (ew2439), buffer"''')
rep('''if (!nb448_on() && on_game_thread() && !wait_satisfied(p, op == 0x93)) { // exp 0448 (tag nb448): no cycle break''',
    '''if (!nb448_at('c') && on_game_thread() && !wait_satisfied(p, op == 0x93)) { // exp 0448 (tag nb448): no cycle break''')
rep('''&& !(nb448_on() && dry_here && on_game_thread() && i > start && !wait_satisfied(p, op == 0x93))) { // exp 0448 (tag nb448)''',
    '''&& !(nb448_at('s') && dry_here && on_game_thread() && i > start && !wait_satisfied(p, op == 0x93))) { // exp 0448 (tag nb448)''')
rep('''((nb448_on() && !g_pl_exit.load() && nb448_hold(tw, "a flip-label wait in a piece (fl439), label"''',
    '''((nb448_at('l') && !g_pl_exit.load() && nb448_hold(tw, "a flip-label wait in a piece (fl439), label"''')
rep('''if (!(Direct::nb448_on() && Direct::nb448_hold(t0, "waitIdle: the completion queues", 0))''',
    '''if (!(Direct::nb448_at('i') && Direct::nb448_hold(t0, "waitIdle: the completion queues", 0))''')
# the four identical "if (nb448_on()) {" lines, in file order: w428's poll, w428 after the split, the CPU-served wait, the same after its head split
same = '''if (nb448_on()) { // exp 0448 (tag nb448)'''
assert s.count(same) == 4, s.count(same)
for want, hold in (('w', 'a GFX buffer\'s wait polled for its writer (w428)'), ('w', 'a GFX buffer\'s wait after its head split (w428)'),
                   ('s', 'a CPU-served wait"'), ('s', 'a CPU-served wait after its head split')):
    k = s.index(same)
    assert hold in s[k:k + 400], (want, hold)
    s = s[:k] + same.replace('nb448_on()', "nb448_at('%s')" % want) + s[k + len(same):]
assert 'nb448_on()' not in s
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
