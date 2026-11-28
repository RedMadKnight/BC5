#!/usr/bin/env python3
# BC5 exp 0439 (tag wl439, 11-25 evening, the top session's order after 5f8b2a5c, for exp 0443): the writer-per-label table.
# With BC5_0439_WL_TABLE=1 (and BC5_0439_XQ_CENSUS=1, whose scan of each compute submit it rides on), every compute submit
# (guest queue N) and every dcb (queue -1) is walked with its IB chain, as xq_carries walks it; for each GPU-mapped label
# it notes who writes it (WRITE_DATA to memory, RELEASE_MEM, EVENT_WRITE_EOP, ATOMIC_MEM) and who waits on it in memory
# (WAIT_REG_MEM, WAIT_REG_MEM64), per queue. Every 30 s the journal gets the 40 most-waited labels, each with its
# writers and waiters as queue:count. Diagnostics only: nothing is changed, no submit is held. Normal build only (the
# lean build has no census).
# Usage: python3 mkwl439.py <d2/new>   (after mkxq439.py and mkxh439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag wl439)' not in s and '(tag xq439)' in s and '(tag xh439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


CODE = r'''// ---- exp 0439 (tag wl439): the writer-per-label table (see mkwl439.py) ----
static bool wl_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_WL_TABLE");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		std::fprintf(stderr, "[bc5] exp 0439 (tag wl439): BC5_0439_WL_TABLE=%d (the writer-per-label table)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
struct WlLabel {
	std::map<int, uint64_t> wr, wt; // queue (-1 = dcb) -> writes, memory waits
	uint64_t                waits = 0;
};
static std::mutex                   g_wl_mu;
static std::map<uint64_t, WlLabel>  g_wl;      // under g_wl_mu; at most 8192 labels
static uint64_t                     g_wl_full = 0, g_wl_scans = 0;
static void wl_note(int queue, const uint32_t* ib, uint32_t n) {
	if (!wl_on() || !g_dev) return;
	const auto pm = g_dev->sorted_mappings();
	if (pm == nullptr) return;
	std::vector<std::pair<uint64_t, bool>> seen; // label, is a wait
	auto one = [&pm, &seen](const uint32_t* src, uint32_t len) {
		for (uint32_t i = 0; i < len;) {
			const uint32_t h = src[i], type = h >> 30u;
			uint32_t       l = 1;
			if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
			if (i + l > len) break;
			const uint32_t  op = (h >> 8u) & 0xffu;
			const uint32_t* p  = src + i;
			if (type == 3) {
				const uint32_t dst_sel = l >= 2 ? (p[1] >> 8u) & 0xfu : 0;
				uint64_t       a = 0;
				bool           w = false;
				if (op == 0x37 && l >= 4 && (dst_sel == 1 || dst_sel == 2 || dst_sel == 5)) a = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
				else if (op == 0x49 && l >= 6) a = (p[3] & ~3u) | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u);
				else if ((op == 0x47 || op == 0x1e) && l >= 4) a = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
				else if (((op == 0x3c && l >= 6) || (op == 0x93 && l >= 9)) && ((p[1] >> 4u) & 1u) != 0) {
					a = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
					w = true;
				}
				if (a != 0 && covered_sorted(*pm, a & ~7ull, 8)) seen.emplace_back(a, w);
			}
			i += l;
		}
	};
	one(ib, n);
	const auto cr = bc5::ib_chain::collect(ib, n, [&pm](uint64_t a, uint64_t b) { return covered_sorted(*pm, a, b); }, true);
	for (const auto& q: cr.pieces)
		if (q.src != ib) one(q.src, q.n);
	std::lock_guard lk(g_wl_mu);
	g_wl_scans++;
	for (const auto& [a, w]: seen) {
		auto it = g_wl.find(a);
		if (it == g_wl.end()) {
			if (g_wl.size() >= 8192) { g_wl_full++; continue; }
			it = g_wl.emplace(a, WlLabel {}).first;
		}
		if (w) { it->second.wt[queue]++; it->second.waits++; }
		else it->second.wr[queue]++;
	}
	static uint64_t last = 0;
	const uint64_t  now  = SoftCp::now_ns();
	if (now - last < 30'000'000'000ull) return;
	last = now;
	std::vector<std::pair<uint64_t, uint64_t>> top; // waits, label
	for (const auto& [a, l]: g_wl)
		if (l.waits != 0) top.emplace_back(l.waits, a);
	std::sort(top.begin(), top.end(), [](const auto& x, const auto& y) { return x.first > y.first; });
	journal("wl439: t %.0f s: %zu labels (%zu waited on), %" PRIu64 " scans, %" PRIu64 " notes dropped (table full); the 40 most waited (writers / waiters as queue:count, -1 = dcb):\n",
	        timing_now(), g_wl.size(), top.size(), g_wl_scans, g_wl_full);
	for (size_t k = 0; k < top.size() && k < 40; k++) {
		const WlLabel& l = g_wl[top[k].second];
		std::string    w, t;
		for (const auto& [q, c]: l.wr) if (w.size() < 200) w += " " + std::to_string(q) + ":" + std::to_string(c);
		for (const auto& [q, c]: l.wt) if (t.size() < 200) t += " " + std::to_string(q) + ":" + std::to_string(c);
		journal("wl439:   0x%010" PRIx64 " waits %" PRIu64 ": writers%s / waiters%s\n", top[k].second, l.waits, w.empty() ? " none" : w.c_str(), t.c_str());
	}
}
'''

# the code and its forward declaration (normal build only, as the census)
rep("static int  xq_ring_for(int queue, int rings, const uint32_t* ib, uint32_t n); // after the job record\n",
    "static int  xq_ring_for(int queue, int rings, const uint32_t* ib, uint32_t n); // after the job record\n"
    "static void wl_note(int queue, const uint32_t* ib, uint32_t n);               // exp 0439 (tag wl439), after the job record\n")
rep("static int xq_ring_for(int queue, int rings, const uint32_t* ib, uint32_t n) {\n",
    CODE + "static int xq_ring_for(int queue, int rings, const uint32_t* ib, uint32_t n) {\n")
# compute submits: in the census scan
rep("\tt_xq_w            = w;\n", "\tt_xq_w            = w;\n\twl_note(queue, ib, n); // exp 0439 (tag wl439)\n")
# dcbs: at the title's submit entry, before xh439
rep("\tif (xh_on() && std::strcmp(kind, \"dcb\") == 0 && on_game_thread()) { // exp 0439 (tag xh439)\n",
    "#ifndef BC5_LEAN\n"
    "\tif (std::strcmp(kind, \"dcb\") == 0) wl_note(-1, ib, num_dwords); // exp 0439 (tag wl439)\n"
    "#endif\n"
    "\tif (xh_on() && std::strcmp(kind, \"dcb\") == 0 && on_game_thread()) { // exp 0439 (tag xh439)\n")
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkwl439: patched', U)
