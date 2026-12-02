#!/usr/bin/env python3
# bake 0448f (b), part 7 slice c (tag ln448), after mkf7b.py (unit c347dfc1). Text-anchored (each anchor checked unique).
# 1. R switches out of BOTH builds: XQ_HOST (xh439, with xi439's counting and xc439's XH_CALLS; KIT-AUDIT: not ported),
#    PIECE_WAITS=3's host half (pw439's hook and ph439's dcb hold; the backend's mode 3 goes in part 8), K1R_FORCED
#    (k6439's split), PL_FORCE (pl439's stock proof, "removed at a bake").
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'c347dfc1', 'not the unit after mkf7b.py'
L = raw.decode('utf-8', 'surrogateescape').split('\n')


def find(text, start=0):
    for i in range(start, len(L)):
        if text in L[i]: return i
    raise AssertionError(('not found', text))


def one(text):
    hits = [i for i in range(len(L)) if text in L[i]]
    assert len(hits) == 1, (text, len(hits))
    return hits[0]


def balanced(a, b):
    d = 0
    for l in L[a:b]:
        l = l.lstrip()
        if l.startswith('#if'): d += 1
        elif l.startswith('#endif'): d -= 1
        assert d >= 0, ('preprocessor', a)
    assert d == 0, ('preprocessor', a, d)


def drop_until(first, before_text):
    a = one(first)
    b = find(before_text, a + 1)
    balanced(a, b)
    del L[a:b]


def drop_fn(first):
    a = one(first)
    b = a
    while L[b] != '}': b += 1
    balanced(a, b + 1)
    del L[a:b + 1]


def sub(text, old, new):
    i = one(text)
    assert L[i].count(old) == 1, (text, old)
    L[i] = L[i].replace(old, new)


def dropline(text):
    del L[one(text)]


def drop_fenced(text):
    """a line alone inside '#ifndef BC5_LEAN' ... '#endif': the three lines go"""
    i = one(text)
    assert L[i - 1].startswith('#ifndef BC5_LEAN') and L[i + 1] == '#endif', (text, L[i - 1], L[i + 1])
    del L[i - 1:i + 2]


# --- xh439 / xi439 / xc439 ---
drop_until('// ---- exp 0439 (tag xh439): the dcb\'s order against the compute queues kept on the host', '// ---- exp 0439 (tag ef439): an EOP flip completes at its marker')
drop_until('// ---- exp 0439 (tag xc439): xh439\'s copy with calls laid out in place', 'static void submit(const uint32_t* ib, uint32_t num_dwords, const char* kind) {')
a = one('	if (xh_on() && std::strcmp(kind, "dcb") == 0 && on_game_thread()) { // exp 0439 (tag xh439)')
assert L[a + 1] == '		xh_dcb(ib, num_dwords);' and L[a + 2] == '		return;' and L[a + 3] == '	}'
del L[a:a + 4]
dropline('static void xi_cleared(uint64_t label);                                       // exp 0439 (tag xi439)')
drop_fenced('							xi_cleared(label); // exp 0439 (tag xi439): a label set with no flip pending is counted')
drop_fenced("	xi_flip_event('p', index); // exp 0439 (tag xi439)")
drop_fenced("	xi_flip_event('d', index); // exp 0439 (tag xi439)")
a = one('	if (xh_on() && !g_xh_held.empty() && !t_ef_completing) { // exp 0439 (tag xh439)')
assert L[a + 6] == '	}' and L[a + 7].startswith('#ifndef BC5_LEAN') and 'xi_flip_queued' in L[a + 8] and L[a + 9] == '#endif'
del L[a:a + 10]
dropline('static bool xh_defer_flip(int, int, int, int64_t, void (*)(int, int, int, int64_t)) { return false; } // exp 0439 (tag xh439)')
a = one('	if (Bc5Gc::Direct::xh_defer_flip(handle, index, flip_mode, flip_arg,')
assert L[a + 1] == '		return 0;'
del L[a:a + 2]
sub('// the markers a buffer (a dcb or an xh439 part) carries, its IB targets included', ' (a dcb or an xh439 part)', ' (a dcb)')
# --- pw439 (the mode-3 hook) and ph439 ---
drop_until('// ---- exp 0439 (tag pw439, mode 3): the host\'s test for an open piece wait', '// ---- end of exp 0439 (tag ph439)')
dropline('// ---- end of exp 0439 (tag ph439)')
dropline('	if (std::strcmp(kind, "dcb") == 0) ph439_hold(ib, num_dwords); // exp 0439 (tag ph439): before the buffer goes')
dropline('	pw439_flip();  // exp 0439 (tag pw439, mode 3)')
dropline('	ph439_flip();  // exp 0439 (tag ph439)')
dropline('#include "bc5/pw0439.hpp" // exp 0439 (tag ph439): the open piece waits')
# --- k6439's K1R_FORCED split (R); its fault-time line stays a fault-record line (normal and lean alike, at a fault only)
a = one('		static const bool k6_forced = [] { // exp 0439 (tag k6439): BC5_0439_K1R_FORCED=1')
b = one('			if (k6_forced && !S.forced.empty()) { // split the piece around forced chunks')
assert b - a == 8 and L[a + 5] == '		}();' and L[a + 6] == '		static uint64_t k6_left = 0;'
e = b
while L[e] != '			}': e += 1
assert e - b == 16, e - b
del L[b:e + 1]
del L[a:a + 7]
# --- PL_FORCE ---
drop_fn('static bool pl439_force() { // BC5_0439_PL_FORCE=1')
sub('static bool pl439_on() { return (p443_pinned() && (xq_gfx_on() || xq_acb_on())) || pl439_force(); }', ' || pl439_force()', '')
a = one('	if (pl439_force()) { // tag pl439c: the stock proof of heads.txt')
assert L[a + 3] == '	}'
del L[a:a + 4]

# 2. Out of LEAN: the new tags' counters, catchers and start-up lines (each a one-line fence, or a block). Kept in lean:
#    error and fault lines (GPU FAULT, REFUSED, decompress FAILED, the exit's jobs left), tr448f's one start line naming
#    the module and its layout, the fault record's contents (run only at a fault), and the exit ladder's lines (EXIT_LADDER
#    is an A/B stand-in that leaves after acceptance).
FEN = '#ifndef BC5_LEAN // exp 0448 (tag ln448): a diagnostic, not in lean'


def fence(first, n=1):
    a = one(first)
    balanced(a, a + n)
    L[a + n:a + n] = ['#endif']
    L[a:a] = [FEN]


def fence_to(first, last_text):
    a = one(first)
    b = find(last_text, a)
    fence(first, b - a + 1)


# fl439's catcher (FL_CATCH: the ring, its counters and notes); its knobs FLIP_WAIT_MS / FLIP_WAIT_PENDING stay, silent
fence_to('// exp 0439 (tag fl439): the flip-label wait catcher and the candidate fix', '	return v;\n' if False else 'static uint64_t fl439_bound_ns() {')
a = one('static uint64_t fl439_bound_ns() {')  # the fence above took this line in: move the #endif before it
assert L[a + 1] == '#endif' and L[a - 1].startswith('}'), (L[a - 1], L[a + 1])
L[a], L[a + 1] = L[a + 1], L[a]
fence('		std::fprintf(stderr, "[bc5] exp 0439 (tag fl439): BC5_0439_FLIP_WAIT_MS=%llu')
fence('		std::fprintf(stderr, "[bc5] exp 0439 (tag fl439): BC5_0439_FLIP_WAIT_PENDING=%d')
a = one('static void fl439_note(char kind, int idx, int pending, bool sat, float waited, bool bounded, bool cleared) {')
b = a
while not L[b].startswith('static void fl439_dump(const char* path) {'): b += 1
while L[b] != '}': b += 1
fence('static void fl439_note(char kind, int idx, int pending, bool sat, float waited, bool bounded, bool cleared) {', b - a + 1)
fence("	fl439_note('F', i, g_flip_pending[i].load(), false, 0.0f, false, false); // exp 0439 (tag fl439)")
fence("			Bc5Gc::fl439_note('F', index, Bc5Gc::g_flip_pending[index].load(), false, 0.0f, false, false); // exp 0439 (tag fl439)")
fence("							Bc5Gc::fl439_note('D', it.second, Bc5Gc::g_flip_pending[it.second].load(), false, 0.0f, false, false); // exp 0439 (tag fl439)")
fence('						const int      pend0 = g_flip_pending[idx].load(); // exp 0439 (tag fl439)', 2)
fence('						g_fl439_waits++;', 4)
# ew439 / ew2439: declarations with no lean use
fence('static void ew_dump_once(int kind, uint64_t label); // exp 0439 (tag ew439)', 2)
fence('static std::atomic<uint64_t> g_ew2_held {0}, g_ew2_req_only {0}; // exp 0439 (tag ew2439)')
a = one('static void ew_dump_once(int, uint64_t) {}')
assert L[a - 1] == '#else' and L[a + 1] == '#endif'
del L[a - 1:a + 1]
# ro112 / ts111 / ts112: counters and start lines (ro112_skip's answers and every store stay)
fence('static std::atomic<uint64_t> g_ro112_waits {0}, g_ro112_writes {0}, g_ro112_host {0};', 4)
fence('static std::vector<uint64_t> g_ro112_mwait_addrs; // their first 8 distinct label words')
fence('		if (b) std::fprintf(stderr, "[bc5] exp 0439 (tag ro112): BC5_0439_REPLAY_HOST_ONLY=1')
fence('		g_ro112_writes++;')
fence('	g_ro112_host++;')
fence('		g_ro112_waits++;')
fence('		g_ro112_mwaits++;')
fence('static std::atomic<uint64_t> g_ts111_kept {0};')
fence('				g_ts111_kept++;')
fence('		if (!b) std::fprintf(stderr, "[bc5] exp 0439 (tag ts112): BC5_0439_TS_KEEP=0')
# xq439 / p443k
fence('		std::fprintf(stderr, "[bc5] exp 0439 (tag xq439): BC5_0439_XQ_GFX=%d')
fence('		std::fprintf(stderr, "[bc5] exp 0439 (tag xq439): BC5_0439_XQ_ACB=%d')
a = one('[[maybe_unused]] static bool xq_ring_on() {')
b = one('[[maybe_unused]] static thread_local bool t_xq_w = false;')
fence('[[maybe_unused]] static bool xq_ring_on() {', b - a + 2)  # the four unused helpers, t_xq_w and the counters
fence('						g_xq_kept_root[std::strcmp(kind, "dcb") == 0 ? 0 : 1]++;')
fence('		g_xq_unmapped[0]++;')  # B1 round 1: the counters' uses with their declaration
fence('		g_xq_acb_let[0]++;')
fence('		std::fprintf(stderr, "[bc5] exp 0439 (tag p443k): not pinned: BC5_0439_XQ_GFX/XQ_ACB taken out')
# pl439 / ex448 / xw439
fence('		std::fprintf(stderr, "[bc5] exp 0439 (tag pl439): exit drain armed (quit, exit, SIGTERM, SIGINT)\\n");')
fence('static std::atomic<uint64_t>               g_pl_bounds {0};')
fence('			const uint64_t b = ++g_pl_bounds;', 2)
fence('	std::fprintf(stderr, "[bc5] exp 0448 (tag ex448): exit: %d submit(s) in progress at the flag', 3)
fence('static std::atomic<uint64_t> g_xw_f4_added {0}, g_xw_f4_skipped {0}; // exp 0439 (tag xw439)')
fence('	pid_t                        xw_tid    = 0;     // exp 0439 (tag xw439)')
fence('	s.xw_tid = static_cast<pid_t>(syscall(SYS_gettid)); // exp 0439 (tag xw439)')
fence('		const uint64_t ks = g_xw_f4_skipped++;', 3)
fence('	g_xw_f4_added += others.size();')
# ef439 / dp113 / dca439
fence('		std::fprintf(stderr, "[bc5] exp 0439 (tag ef439): BC5_0439_EOP_FLIP=%d')
fence('		if (!o) std::fprintf(stderr, "[bc5] exp 0439 (tag dp113): BC5_0439_DCA_WAIT=0')
fence('		std::fprintf(stderr, "[bc5] exp 0439 (tag dca439): the flip\'s decompress %s\\n"')
fence('		static std::atomic<uint64_t>  n_async {0}, n_waited {0}, n_fallback {0};')
fence('			n_waited++;')
fence('			const uint64_t k = n_async++;', 3)
fence('		n_fallback++;', 3)
fence('			static std::atomic<uint64_t> n_wait {0}, n_bound {0};', 2)
fence('				if (n_bound++ == 0) std::fprintf(stderr, "[bc5] exp 0439 (tag dp113): FINDING')

open(p, 'wb').write('\n'.join(L).encode('utf-8', 'surrogateescape'))
print('mkf7c: slice c (tag ln448)')
