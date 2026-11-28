#!/usr/bin/env python3
# BC5 exp 0439 (tag xo439, 11-25 night, the design accepted by the top session after 2a476e78): xh439's held queue
# in the title's submit order across every title thread, and the flip as a barrier in that order.
# The defect (xi439's reading): g_xh_held was one deque with no lock for every thread on_game_thread() admits
# (t_cq == 0); xh_dcb submitted a cut's head and only then pushed its tail, so a flip on another thread in between found
# the deque empty and was posted, and the tail (with the frame's flip-label write) reached the GPU after the flip.
# With BC5_0439_XH_ORDER (on unless "0", only with xh439 on):
#   - one recursive mutex M orders xh439: xh_dcb holds it for its whole body (the owner's ADR 0010 chain flushed first,
#     the flush of what is met, then the whole dcb queued behind a held item, or the cut's head submitted AND its tail
#     pushed: one critical section);
#   - SubmitEopFlip takes M before dc439_flip and keeps it to its end (FLIP_DEFER's post, or VideoOutSubmitFlip): the
#     flush inside dc439_flip submits everything queued before the flip by any thread, and its ChainInSubmit scope
#     ends (the parts' soft-CP replays posted) before the post;
#   - acbs (the doorbell consumer) never take M.
# No owner state is carried to a flushing thread (2a476e78: the tracker is one shared stream in check order; the chain
# and the soft-CP posts belong to the flusher's call and end before the flip's post; the rest is per-part scratch or the
# compute-ring thread's). Asserted (counted): a part flushed on a thread that is not a title thread.
# The cost, counted (normal build): while the flip waits for a held part under M, the other title threads' dcb submits
# wait for M, a stall the console does not have (its GFX queue lets them queue behind). Every wait for M: per thread
# (up to 8) the count, total and longest; one histogram (< 0.1, < 1, < 4, < 16, < 64, >= 64 ms); and how many of the
# waits found M held by a flip. It is the reason the flip-as-item step comes back once this order is proven.
# Usage: python3 mkxo439.py <d2/new>   (after mkxh439.py, mkwl439.py, mkxc439.py and mkxi439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag xo439)' not in s and '(tag xi439)' in s and '(tag xc439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


CODE = r'''// ---- exp 0439 (tag xo439): xh439's queue in the title's order across threads, the flip a barrier (see mkxo439.py) ----
static bool xo_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_XH_ORDER");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0439 (tag xo439): BC5_0439_XH_ORDER=%d (xh439's queue in the title's order, the flip a barrier)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
static std::recursive_mutex g_xo_mu;
static std::atomic<int>     g_xo_flip_holds {0}; // > 0 while a flip holds M
#ifndef BC5_LEAN
struct XoThr {
	uint64_t tid = 0, n = 0, ns = 0, max_ns = 0;
};
static std::mutex g_xo_st_mu;
static XoThr      g_xo_thr[8];
static uint64_t   g_xo_hist[6] = {}, g_xo_waits = 0, g_xo_by_flip = 0, g_xo_max_ns = 0, g_xo_takes = 0, g_xo_off_title = 0;
static void xo_note_wait(uint64_t ns, bool by_flip) {
	std::lock_guard lk(g_xo_st_mu);
	const double ms = static_cast<double>(ns) / 1e6;
	g_xo_hist[ms < 0.1 ? 0 : ms < 1 ? 1 : ms < 4 ? 2 : ms < 16 ? 3 : ms < 64 ? 4 : 5]++;
	g_xo_waits++;
	if (by_flip) g_xo_by_flip++;
	if (ns > g_xo_max_ns) g_xo_max_ns = ns;
	const uint64_t me = static_cast<uint64_t>(std::hash<std::thread::id> {}(std::this_thread::get_id())) | 1u;
	for (XoThr& t: g_xo_thr) {
		if (t.tid != me && t.tid != 0) continue;
		t.tid = me;
		t.n++;
		t.ns += ns;
		if (ns > t.max_ns) t.max_ns = ns;
		break;
	}
}
static void xo_off_title() {
	std::lock_guard lk(g_xo_st_mu);
	g_xo_off_title++;
}
static void xo_report() {
	if (!xo_on()) return;
	std::lock_guard lk(g_xo_st_mu);
	std::string per;
	for (const XoThr& t: g_xo_thr) {
		if (t.tid == 0) continue;
		char b[96];
		std::snprintf(b, sizeof(b), " %04x:%" PRIu64 "/%.1f ms/max %.2f", static_cast<unsigned>(t.tid & 0xffffu), t.n, static_cast<double>(t.ns) / 1e6, static_cast<double>(t.max_ns) / 1e6);
		per += b;
	}
	journal("xo439: M taken %" PRIu64 " times; waited %" PRIu64 " (%" PRIu64 " while a flip held it): <0.1 ms %" PRIu64 ", <1 %" PRIu64 ", <4 %" PRIu64 ", <16 %" PRIu64 ", <64 %" PRIu64 ", >=64 %" PRIu64
	        ", longest %.2f ms; per thread (waits/total/max):%s; parts flushed off a title thread %" PRIu64 " (must be 0)\n",
	        g_xo_takes, g_xo_waits, g_xo_by_flip, g_xo_hist[0], g_xo_hist[1], g_xo_hist[2], g_xo_hist[3], g_xo_hist[4], g_xo_hist[5], static_cast<double>(g_xo_max_ns) / 1e6, per.c_str(),
	        g_xo_off_title);
}
#endif
// M for xh_dcb (flip = false) or for the title's flip (flip = true), on a title thread, while xh439 and xo439 are on
struct XoGuard {
	bool held = false, flip = false;
	explicit XoGuard(bool is_flip) : flip(is_flip) {
		if (!xh_on() || !xo_on() || !on_game_thread()) return;
		if (!g_xo_mu.try_lock()) {
#ifndef BC5_LEAN
			const bool     by_flip = g_xo_flip_holds.load() > 0;
			const uint64_t t0      = SoftCp::now_ns();
#endif
			g_xo_mu.lock();
#ifndef BC5_LEAN
			xo_note_wait(SoftCp::now_ns() - t0, by_flip);
#endif
		}
		held = true;
		if (flip) g_xo_flip_holds++;
#ifndef BC5_LEAN
		{
			std::lock_guard lk(g_xo_st_mu);
			g_xo_takes++;
		}
#endif
	}
	~XoGuard() {
		if (!held) return;
		if (flip) g_xo_flip_holds--;
		g_xo_mu.unlock();
	}
	XoGuard(const XoGuard&)            = delete;
	XoGuard& operator=(const XoGuard&) = delete;
};
'''

rep("// ---- exp 0439 (tag xc439): xh439's copy with calls laid out in place (see mkxc439.py) ----\n",
    CODE + "// ---- exp 0439 (tag xc439): xh439's copy with calls laid out in place (see mkxc439.py) ----\n")
# xh_dcb: M for the whole body, the owner's chain flushed first (nothing of its own older than the part)
rep("static void xh_dcb(const uint32_t* ib, uint32_t num_dwords) {\n#ifndef BC5_LEAN\n\tg_xh.dcbs++;\n",
    "static void xh_dcb(const uint32_t* ib, uint32_t num_dwords) {\n"
    "\tconst XoGuard xo_g(false); // exp 0439 (tag xo439): one critical section with the flip's barrier\n"
    "\tif (xo_g.held) chain_flush(1); // exp 0439 (tag xo439): the owner's chain holds nothing older than its parts\n"
    "#ifndef BC5_LEAN\n\tg_xh.dcbs++;\n")
# the title's flip: M from before dc439_flip to the end of SubmitEopFlip (the post or VideoOutSubmitFlip)
rep("\tBc5Gc::Direct::dc439_flip(index); // exp 0439 (tag dc439): a compressed display buffer decompressed in place\n",
    "\tconst Bc5Gc::Direct::XoGuard xo_g(true); // exp 0439 (tag xo439): the flip takes its place in the title's order until its post\n"
    "\tBc5Gc::Direct::dc439_flip(index); // exp 0439 (tag dc439): a compressed display buffer decompressed in place\n")
# the non-direct build's stub
rep("static bool xh_defer_flip(int, int, int, int64_t, void (*)(int, int, int, int64_t)) { return false; } // exp 0439 (tag xh439)\n",
    "static bool xh_defer_flip(int, int, int, int64_t, void (*)(int, int, int, int64_t)) { return false; } // exp 0439 (tag xh439)\n"
    "struct XoGuard { // exp 0439 (tag xo439): nothing to order\n\tbool held = false;\n\texplicit XoGuard(bool) {}\n};\n")
# the assertion: a part is flushed on a title thread
rep("#ifndef BC5_LEAN\n\txi_part(b, n); // exp 0439 (tag xi439)\n#endif\n",
    "#ifndef BC5_LEAN\n\txi_part(b, n); // exp 0439 (tag xi439)\n"
    "\tif (!on_game_thread()) xo_off_title(); // exp 0439 (tag xo439)\n#endif\n")
# the report beside xi439's
rep("\txi_report(); // exp 0439 (tag xi439)\n", "\txi_report(); // exp 0439 (tag xi439)\n\txo_report(); // exp 0439 (tag xo439)\n")
rep("// ---- exp 0439 (tag xi439): xh439's invariant, counted (see mkxi439.py) ----\n",
    "static void xo_report();                                                     // exp 0439 (tag xo439), below\n"
    "static bool xo_on();\n"
    "static void xo_off_title(); // exp 0439 (tag xo439): a part flushed off a title thread, below\n"
    "// ---- exp 0439 (tag xi439): xh439's invariant, counted (see mkxi439.py) ----\n")
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkxo439: patched', U)
