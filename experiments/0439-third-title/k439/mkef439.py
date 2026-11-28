#!/usr/bin/env python3
# BC5 exp 0439 (tag ef439, 11-25 night, the top session's GO after bf48d215): an EOP flip completes at its marker.
# The sources (README, "(c) What completes an EOP flip"): the flip is done when the GPU stream reaches the frame's
# end-of-pipe marker (RPCSX Pipe.cpp:1395-1422, AnyPS5 PacketExecution.cpp:188-214); the marker here is a RELEASE_MEM
# with INT_SEL 2 that writes 1 to VideoOut's label of the flipped buffer. the first title submits it in the dcb after the
# flip call; BC5 did the flip's work (dc439's decompress, the post, the presenter's copy and the label clear) at the
# call, one dcb early.
# With BC5_0439_EOP_FLIP=1 (default off; only with BC5_DIRECT_FLIP_DEFER on, as today's deferred flip):
#   - the title's SubmitEopFlip registers the request (handle, buffer, mode, arg), marks the buffer's flip pending at
#     once (as today) and returns;
#   - every dcb submitted (and, with xh439, every part) is scanned, its IB targets included, for that marker; a marker
#     for buffer B matches the oldest open request for B; requests complete in call order;
#   - at the end of the submit that carried the marker (Direct::submit, after its ChainInSubmit has posted the parts'
#     soft-CP replays), on that title thread, the flip's work runs as today: dc439's decompress (its drain now covers
#     the marker's job), FLIP_DEFER's post (VideoOutSubmitFlip on the completion thread behind every job submitted so
#     far, the marker's included), the presenter's copy and then the label clear. The pending mark is not set again.
#     The flip status and event (VideoOutSubmitFlip) change at the same point relative to the post as before;
#   - a marker submitted before its request (since that buffer's previous flip) is kept and taken by the request at
#     the call (the "before the call" order): the request then completes at once, as today;
#   - with xh439: no xh_flush(true) at the completion (every part before the marker is submitted already: the queue is
#     in the title's order; what is held then is the next frame's); at the call nothing is flushed or drained;
#   - no marker for 1 s (checked at each title submit and flip): the request completes as today. A detection fallback,
#     not the fix; the normal build records it; its count must be 0 in every test run.
# Counted (normal build): EOP requests; completed by a marker after the call / before the call / with no marker;
# markers kept with no request; a second marker for a buffer before its request; markers whose value is not 1; matches
# completed behind an older open request; the delay from the call to the completion (< 4, < 16, < 64, < 256, >= 256
# ms); the first 16 matches journalled (buffer, value, the part's address and dwords, after/before).
# Usage: python3 mkef439.py <d2/new>   (after mkxh439, mkwl439, mkxc439 and mkxi439; without mkxo439)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag ef439)' not in s and '(tag xi439)' in s and '(tag xc439)' in s and '(tag xo439)' not in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


CODE = r'''// ---- exp 0439 (tag ef439): an EOP flip completes at its marker (see mkef439.py) ----
static bool ef_on() {
	static const bool v = [] {
		const char* e  = std::getenv("BC5_0439_EOP_FLIP");
		const char* fd = std::getenv("BC5_DIRECT_FLIP_DEFER");
		const bool  b  = e != nullptr && e[0] == '1' && e[1] == 0 && bc5::env_on(fd) && async_on();
		std::fprintf(stderr, "[bc5] exp 0439 (tag ef439): BC5_0439_EOP_FLIP=%d (an EOP flip completes at its marker)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
struct EfReq {
	int      h = 0, i = 0, m = 0;
	int64_t  a = 0;
	uint64_t t_call = 0;
	bool     matched = false, before = false;
};
static std::mutex          g_ef_mu;
static std::deque<EfReq>   g_ef_reqs;      // open requests in call order (under g_ef_mu)
static int                 g_ef_early[64] = {}; // markers seen with no open request (under g_ef_mu)
static void (*g_ef_complete)(int h, int i, int m, int64_t a) = nullptr; // today's flip work, set at the first request
static thread_local bool     t_ef_completing = false; // the flip's work runs for a request (no pending mark, no flush)
static thread_local std::vector<EfReq> t_ef_due;
#ifndef BC5_LEAN
static uint64_t g_ef_n = 0, g_ef_after = 0, g_ef_before = 0, g_ef_none = 0, g_ef_early_n = 0, g_ef_two = 0, g_ef_val = 0, g_ef_behind = 0, g_ef_hist[5] = {}, g_ef_said = 0;
static void ef_report() { // under g_ef_mu
	static double last = -1;
	const double  t    = timing_now();
	if (last >= 0 && t - last < 10.0) return;
	last = t;
	journal("ef439: t %.0f s: EOP flip requests %" PRIu64 "; completed by a marker after the call %" PRIu64 ", before the call %" PRIu64 ", with no marker after 1 s %" PRIu64
	        " (must be 0); markers with no request %" PRIu64 ", a second one before its request %" PRIu64 "; value not 1 %" PRIu64 "; matched behind an older open request %" PRIu64
	        "; call to completion: <4 ms %" PRIu64 ", <16 %" PRIu64 ", <64 %" PRIu64 ", <256 %" PRIu64 ", >=256 %" PRIu64 "; open now %zu\n",
	        t, g_ef_n, g_ef_after, g_ef_before, g_ef_none, g_ef_early_n, g_ef_two, g_ef_val, g_ef_behind, g_ef_hist[0], g_ef_hist[1], g_ef_hist[2], g_ef_hist[3], g_ef_hist[4], g_ef_reqs.size());
}
static void ef_hist(uint64_t t_call) {
	const double ms = static_cast<double>(SoftCp::now_ns() - t_call) / 1e6;
	g_ef_hist[ms < 4 ? 0 : ms < 16 ? 1 : ms < 64 ? 2 : ms < 256 ? 3 : 4]++;
}
#endif
// under g_ef_mu: the matched requests at the front go to this thread's due list, in call order
static void ef_take_front() {
	while (!g_ef_reqs.empty() && g_ef_reqs.front().matched) {
		t_ef_due.push_back(g_ef_reqs.front());
		g_ef_reqs.pop_front();
	}
}
// under g_ef_mu: an unmatched front request older than 1 s completes as today (the fallback)
static void ef_timeouts() {
	while (!g_ef_reqs.empty() && !g_ef_reqs.front().matched && SoftCp::now_ns() - g_ef_reqs.front().t_call >= 1'000'000'000ull) {
		const EfReq r = g_ef_reqs.front();
#ifndef BC5_LEAN
		g_ef_none++;
		if (g_ef_none <= 16) journal("ef439: no marker for the EOP flip of buffer %d within 1 s: completed as before the switch (%" PRIu64 " such; the detection fallback)\n", r.i, g_ef_none);
#endif
		t_ef_due.push_back(r);
		g_ef_reqs.pop_front();
		ef_take_front();
	}
}
// the markers a buffer (a dcb or an xh439 part) carries, its IB targets included
static void ef_scan(const uint32_t* ib, uint32_t n) {
	if (!ef_on() || !g_dev) return;
	const auto     pm = g_dev->sorted_mappings();
	const uint64_t l0 = reinterpret_cast<uint64_t>(g_labels);
	struct M { int idx; uint64_t v; };
	std::vector<M> found;
	auto one = [&](const uint32_t* src, uint32_t len) {
		for (uint32_t i = 0; i < len;) {
			const uint32_t h = src[i], type = h >> 30u;
			uint32_t       l = 1;
			if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
			if (i + l > len) break;
			if (type == 3 && ((h >> 8u) & 0xffu) == 0x49 && l >= 7 && ((src[i + 2] >> 24u) & 7u) == 2) {
				const uint64_t a = (src[i + 3] & ~3u) | (static_cast<uint64_t>(src[i + 4]) << 32u);
				if (a >= l0 && a < l0 + kLabelsBytes) found.push_back({static_cast<int>((a - l0) / sizeof(uint64_t)), src[i + 5] | (static_cast<uint64_t>(src[i + 6]) << 32u)});
			}
			i += l;
		}
	};
	one(ib, n);
	if (pm != nullptr) {
		const auto cr = bc5::ib_chain::collect(ib, n, [&pm](uint64_t a, uint64_t b) { return covered_sorted(*pm, a, b); }, true);
		for (const auto& q: cr.pieces)
			if (q.src != ib) one(q.src, static_cast<uint32_t>(q.n));
	}
	if (found.empty()) return;
	std::lock_guard lk(g_ef_mu);
	for (const M& f: found) {
#ifndef BC5_LEAN
		if (f.v != 1) g_ef_val++;
#endif
		EfReq* r = nullptr;
		for (EfReq& q: g_ef_reqs)
			if (!q.matched && q.i == f.idx) { r = &q; break; }
		if (r == nullptr) { // before its request: kept
			g_ef_early[f.idx]++;
#ifndef BC5_LEAN
			g_ef_early_n++;
			if (g_ef_early[f.idx] >= 2) g_ef_two++;
#endif
			continue;
		}
		r->matched = true;
#ifndef BC5_LEAN
		if (&g_ef_reqs.front() != r) g_ef_behind++; // an older request of another buffer is still open
		g_ef_after++;
		if (g_ef_said < 16) {
			g_ef_said++;
			journal("ef439: the EOP flip of buffer %d matched by its marker after the call: value 0x%" PRIx64 ", in a buffer of %u dwords at %p, %.2f ms after the call\n", f.idx, f.v, n,
			        static_cast<const void*>(ib), static_cast<double>(SoftCp::now_ns() - r->t_call) / 1e6);
		}
#endif
	}
	ef_take_front();
}
// at the end of a title thread's submit (after its ChainInSubmit): the due flips' work, in call order
static void ef_run_due() {
	if (!ef_on() || t_ef_completing || !on_game_thread()) return;
	{
		std::lock_guard lk(g_ef_mu);
		ef_timeouts();
#ifndef BC5_LEAN
		ef_report();
#endif
	}
	while (!t_ef_due.empty()) {
		const EfReq r = t_ef_due.front();
		t_ef_due.erase(t_ef_due.begin());
		chain_flush(1); // the marker's job reaches the kernel before the flip's drain and post
#ifndef BC5_LEAN
		{
			std::lock_guard lk(g_ef_mu);
			ef_hist(r.t_call);
		}
#endif
		t_ef_completing = true;
		if (g_ef_complete != nullptr) g_ef_complete(r.h, r.i, r.m, r.a);
		t_ef_completing = false;
	}
}
struct EfAtEnd { // Direct::submit: runs ef_run_due when the submit returns (declared first: destroyed last)
	EfAtEnd()  = default;
	~EfAtEnd() { ef_run_due(); }
};
// the title's EOP flip with the switch on: true = registered (the caller returns 0)
static bool ef_request(int h, int i, int m, int64_t a, void (*complete)(int, int, int, int64_t)) {
	if (!ef_on() || t_ef_completing || i < 0 || i >= 64) return false;
	g_ef_complete = complete;
	g_flip_pending[i]++; // experiment 0069: the buffer's flip is pending from the call, as today
	fl439_note('F', i, g_flip_pending[i].load(), false, 0.0f, false, false); // exp 0439 (tag fl439)
	{
		std::lock_guard lk(g_ef_mu);
		EfReq r;
		r.h = h, r.i = i, r.m = m, r.a = a, r.t_call = SoftCp::now_ns();
#ifndef BC5_LEAN
		g_ef_n++;
#endif
		if (g_ef_early[i] > 0) { // its marker was submitted before the call: the flip as today
			g_ef_early[i]--;
			r.matched = true;
			r.before  = true;
#ifndef BC5_LEAN
			g_ef_before++;
			g_ef_early_n--; // it was taken
#endif
		}
		g_ef_reqs.push_back(r);
		ef_take_front();
		ef_timeouts();
	}
	ef_run_due(); // a request matched before the call (and anything due behind it) completes now
	return true;
}
'''

rep("// ---- exp 0439 (tag xc439): xh439's copy with calls laid out in place (see mkxc439.py) ----\n",
    CODE + "// ---- exp 0439 (tag xc439): xh439's copy with calls laid out in place (see mkxc439.py) ----\n")
# ef_scan is used by xh_submit_part, above the code
rep("// ---- exp 0439 (tag xh439): the dcb's order against the compute queues kept on the host (see mkxh439.py) ----\n",
    "static void ef_scan(const uint32_t* ib, uint32_t n); // exp 0439 (tag ef439), below\n"
    "// ---- exp 0439 (tag xh439): the dcb's order against the compute queues kept on the host (see mkxh439.py) ----\n")
# Direct::submit: the due flips at its end, the scan of a dcb on the usual path
rep("static void submit(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n\tmem_line_start(); // experiment 0401 series e3\n",
    "static void submit(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n\tconst EfAtEnd ef_end; // exp 0439 (tag ef439): the flips whose marker this submit carried\n\tmem_line_start(); // experiment 0401 series e3\n")
rep("\tpiece_check(ib, num_dwords, kind);\n\tif (std::strcmp(kind, \"ring\") == 0) {\n",
    "\tif (std::strcmp(kind, \"dcb\") == 0) ef_scan(ib, num_dwords); // exp 0439 (tag ef439)\n\tpiece_check(ib, num_dwords, kind);\n\tif (std::strcmp(kind, \"ring\") == 0) {\n")
# xh439's parts: scanned as they go
rep("\tpiece_check(b, n, \"dcb\");\n\tsubmit_split(b, n, \"dcb\");",
    "\tef_scan(b, n); // exp 0439 (tag ef439): the marker is where its part goes\n\tpiece_check(b, n, \"dcb\");\n\tsubmit_split(b, n, \"dcb\");")
# dc439_flip: no held flush at a marker-completed flip (every part before the marker is submitted)
rep("\tif (xh_on() && !g_xh_held.empty()) { // exp 0439 (tag xh439): the held dcb parts before the flip, in order\n",
    "\tif (xh_on() && !g_xh_held.empty() && !t_ef_completing) { // exp 0439 (tag xh439): the held dcb parts before the flip, in order (ef439: not at a marker-completed flip)\n")
# SubmitEopFlip: the request with the switch on; the pending mark not set twice at its completion
rep("\t\treturn 0;\n\tstatic int flip_logged = 0;\n\tif (Bc5Gc::gc_log_few(&flip_logged)) {\n\t\tLOGF(\"[bc5-gc] VideoOutSubmitEopFlip(",
    "\t\treturn 0;\n"
    "\tif (Bc5Gc::Direct::ef_request(handle, index, flip_mode, flip_arg, [](int h, int i, int m, int64_t a) { SubmitEopFlip(h, i, m, a, nullptr); })) // exp 0439 (tag ef439)\n"
    "\t\treturn 0;\n"
    "\tstatic int flip_logged = 0;\n\tif (Bc5Gc::gc_log_few(&flip_logged)) {\n\t\tLOGF(\"[bc5-gc] VideoOutSubmitEopFlip(")
rep("\t\tif (index >= 0 && index < 64) {\n\t\t\tBc5Gc::g_flip_pending[index]++; // experiment 0069\n",
    "\t\tif (index >= 0 && index < 64 && !Bc5Gc::Direct::t_ef_completing) { // exp 0439 (tag ef439): set at the request\n\t\t\tBc5Gc::g_flip_pending[index]++; // experiment 0069\n")
# the non-direct build's stubs
rep("static bool xh_defer_flip(int, int, int, int64_t, void (*)(int, int, int, int64_t)) { return false; } // exp 0439 (tag xh439)\n",
    "static bool xh_defer_flip(int, int, int, int64_t, void (*)(int, int, int, int64_t)) { return false; } // exp 0439 (tag xh439)\n"
    "static bool ef_request(int, int, int, int64_t, void (*)(int, int, int, int64_t)) { return false; } // exp 0439 (tag ef439)\n"
    "static thread_local bool t_ef_completing = false; // exp 0439 (tag ef439)\n")
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkef439: patched', U)
