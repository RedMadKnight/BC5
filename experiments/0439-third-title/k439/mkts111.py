#!/usr/bin/env python3
# BC5 exp 0439 (tag ts111, 11-27): priv111 on top of priv110's kit (after mkts110.py).
# priv110's proof (stock, Performance and Quality): in each frame's no-marks dcb replay the GPU's own six DATA_SEL 3
# timestamps span ~27 ms (Performance) / ~29 ms (Quality); the replay overwrites them with the host clock spanning ~5-7 ms
# (ts110). BC5_0439_REPLAY_OBSERVE=1 (every data write and wait of that replay skipped) ended the title in ~35 s, both
# builds (exit 65: TextureCache "compressed video-out read requires clean native GPU contents"): too broad.
#   1. BC5_0439_TS_KEEP=1 (default off, both builds): in a dcb replay with no GPU marks, a RELEASE_MEM / EVENT_WRITE_EOP
#      with DATA_SEL 3 (the GPU clock) writes nothing on the CPU: the GPU's value stays. Everything else as before. This
#      is the narrow test of the dynamic-resolution question.
#   2. sc111 (normal only) replaces sc110's viewport scissor (always 16384x16384 in the proof): per dcb, the largest colour
#      target 0 and depth size set (Mesa 0866ae7 src/amd/registers/gfx10.json: CB_COLOR0_ATTRIB2 0x28ec0, MIP0_HEIGHT
#      bits 13:0, MIP0_WIDTH 27:14; DB_DEPTH_SIZE_XY 0x2801c, X_MAX 13:0, Y_MAX 29:16; printed as field + 1,
#      TODO(verify): that the fields hold size - 1). Per 10 s the three most frequent colour sizes with counts, and depth.
#   3. ts110's line printed a literal "\n": fixed.
# Usage: python3 mkts111.py <d2/new>
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag ts111)' not in s and '(tag ts110)' in s and '(tag sc110)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:100], s.count(a))
    s = s.replace(a, b)


# 3. the literal \n
rep('''(100-MHz units; the replay's clock: %s)\\\\n",''', '''(100-MHz units; the replay's clock: %s)\\n",''')
# 1. TS_KEEP
rep('''static std::atomic<uint64_t> g_ro110_replays {0}; // exp 0439 (tag ro110)''', '''static std::atomic<uint64_t> g_ro110_replays {0}; // exp 0439 (tag ro110)
static thread_local bool     t_ts111_keep = false; // exp 0439 (tag ts111): this replay keeps the GPU's DATA_SEL 3 values
static std::atomic<uint64_t> g_ts111_kept {0};
static bool ts111_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_TS_KEEP");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0439 (tag ts111): BC5_0439_TS_KEEP=1: a dcb replay with no GPU marks keeps the GPU's timestamps (DATA_SEL 3 not written by the CPU)\\n");
		return b;
	}();
	return v;
}''')
rep('''		case 3:
			if (r3gpu().ts100) { // experiment 0405 G14''', '''		case 3:
			if (t_ts111_keep) { // exp 0439 (tag ts111)
				g_ts111_kept++;
				break;
			}
			if (r3gpu().ts100) { // experiment 0405 G14''')
rep('''	if (t_ro110) g_ro110_replays++;''', '''	if (t_ro110) g_ro110_replays++;
	t_ts111_keep = ts111_on() && t_gpu_done.empty() && kind != nullptr && std::strcmp(kind, "dcb") == 0; // exp 0439 (tag ts111)''')
rep('''	t_ro110 = false;
#ifndef BC5_LEAN
	ts110_end(); // exp 0439 (tag ts110)''', '''	t_ro110 = false;
	t_ts111_keep = false; // exp 0439 (tag ts111)
#ifndef BC5_LEAN
	ts110_end(); // exp 0439 (tag ts110)''')
rep('''; ro110: %" PRIu64 " replays observed only (all so far)\\n", l.c_str(), la.empty() ? " none" : la.c_str(), g_ro110_replays.load());''',
    '''; ro110: %" PRIu64 " replays observed only (all so far); ts111: %" PRIu64 " GPU timestamps kept (all so far)\\n", l.c_str(), la.empty() ? " none" : la.c_str(), g_ro110_replays.load(), g_ts111_kept.load());''')
# 2. sc111: colour / depth sizes instead of the viewport scissor
rep('''	if (kind != nullptr && std::strncmp(kind, "dcb", 3) == 0 && maps_p != nullptr) { // exp 0439 (tag sc110): the frame's largest viewport scissor''',
    '''	if (kind != nullptr && std::strncmp(kind, "dcb", 3) == 0 && maps_p != nullptr) { // exp 0439 (tag sc110, sc111): the frame's largest colour and depth sizes''')
rep('''						if (r == 0x94u) tl = v;
						if (r == 0x95u) {
							br = v;
							const uint32_t w = (br & 0x7fffu) > (tl & 0x7fffu) ? (br & 0x7fffu) - (tl & 0x7fffu) : 0;
							const uint32_t hh = ((br >> 16u) & 0x7fffu) > ((tl >> 16u) & 0x7fffu) ? ((br >> 16u) & 0x7fffu) - ((tl >> 16u) & 0x7fffu) : 0;
							if (static_cast<uint64_t>(w) * hh > static_cast<uint64_t>(best_w) * best_h) { best_w = w; best_h = hh; }
						}''', '''						(void)tl;
						(void)br;
						if (r == 0x3b0u) { // tag sc111: CB_COLOR0_ATTRIB2 (0x28ec0)
							const uint32_t w = ((v >> 14u) & 0x3fffu) + 1, hh = (v & 0x3fffu) + 1;
							if (static_cast<uint64_t>(w) * hh > static_cast<uint64_t>(best_w) * best_h) { best_w = w; best_h = hh; }
						}
						if (r == 0x7u) { // tag sc111: DB_DEPTH_SIZE_XY (0x2801c)
							const uint32_t w = (v & 0x3fffu) + 1, hh = ((v >> 16u) & 0x3fffu) + 1;
							if (static_cast<uint64_t>(w) * hh > static_cast<uint64_t>(t_sc111_dw) * t_sc111_dh) { t_sc111_dw = w; t_sc111_dh = hh; }
						}''')
rep('''		uint32_t best_w = 0, best_h = 0;
		auto scan = [&](const uint32_t* b, size_t n) {''', '''		uint32_t best_w = 0, best_h = 0;
		static thread_local uint32_t t_sc111_dw, t_sc111_dh;
		t_sc111_dw = 0;
		t_sc111_dh = 0;
		static std::map<uint64_t, uint32_t> sc_cnt, sc_dcnt; // tag sc111: (w << 32 | h) -> dcbs
		auto scan = [&](const uint32_t* b, size_t n) {''')
rep('''			sc_area_w.push_back(best_w);
			sc_area_h.push_back(best_h);''', '''			sc_area_w.push_back(best_w);
			sc_area_h.push_back(best_h);
			sc_cnt[(static_cast<uint64_t>(best_w) << 32u) | best_h]++;
			if (t_sc111_dw != 0) sc_dcnt[(static_cast<uint64_t>(t_sc111_dw) << 32u) | t_sc111_dh]++;''')
rep('''				journal("sc110 (exp 0439): 10 s, %zu dcbs: the largest viewport scissor per dcb: min %ux%u, median %ux%u, max %ux%u\\n", a.size(), sc_area_w[lo], sc_area_h[lo],
				        sc_area_w[md], sc_area_h[md], sc_area_w[hi], sc_area_h[hi]);
				std::fprintf(stderr, "[bc5] exp 0439 (tag sc110): 10 s, %zu dcbs: largest viewport scissor min %ux%u median %ux%u max %ux%u\\n", a.size(), sc_area_w[lo], sc_area_h[lo], sc_area_w[md], sc_area_h[md], sc_area_w[hi], sc_area_h[hi]);''',
    '''				auto top3 = [](const std::map<uint64_t, uint32_t>& m) {
					std::vector<std::pair<uint32_t, uint64_t>> v;
					for (const auto& [k, c]: m) v.push_back({c, k});
					std::sort(v.rbegin(), v.rend());
					std::string o;
					char t[64];
					for (size_t k = 0; k < v.size() && k < 3; k++) {
						std::snprintf(t, sizeof t, " %ux%u (%u)", static_cast<uint32_t>(v[k].second >> 32u), static_cast<uint32_t>(v[k].second), v[k].first);
						o += t;
					}
					return o.empty() ? std::string(" none") : o;
				};
				const std::string cs = top3(sc_cnt), ds = top3(sc_dcnt);
				journal("sc111 (exp 0439): 10 s, %zu dcbs: the largest colour target 0 per dcb: min %ux%u, median %ux%u, max %ux%u; most frequent:%s; depth:%s\\n", a.size(), sc_area_w[lo], sc_area_h[lo],
				        sc_area_w[md], sc_area_h[md], sc_area_w[hi], sc_area_h[hi], cs.c_str(), ds.c_str());
				std::fprintf(stderr, "[bc5] exp 0439 (tag sc111): 10 s, %zu dcbs: colour target 0 median %ux%u; most frequent:%s; depth:%s\\n", a.size(), sc_area_w[md], sc_area_h[md], cs.c_str(), ds.c_str());
				sc_cnt.clear();
				sc_dcnt.clear();''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkts111: patched', U)
