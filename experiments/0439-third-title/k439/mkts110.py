#!/usr/bin/env python3
# BC5 exp 0439 (tag ts110 / sc110, 11-27, the top session's dynamic-resolution question): two normal-only census lines.
#   ts110: the title writes its GPU timestamps with RELEASE_MEM DATA_SEL 3 (k10's kept dcb #8868: six per frame into its
#     timing block 0x20160140xx / 0x201601c0xx). The soft CP's replay of a buffer executes such a release again on the CPU
#     (write_timestamp_or_data: r3gpu_clock() = the host's steady clock / 10 when BC5_R3_TS_100MHZ, else ns). At every such
#     CPU write the value already there (the GPU's, if it ran first) and the value written are kept per replay; at the
#     replay's end the first-to-last difference of each is taken. Per 10 s: replays with >= 2 timestamp writes, the GPU's
#     difference and the replay's difference in ms at 100 MHz (min / median / max), and how many found the word still 0.
#   sc110: per dcb (root and pieces, c105's walk), the largest viewport scissor PA_SC_VPORT_SCISSOR_0 (SET_CONTEXT_REG
#     0x94 TL / 0x95 BR; TL_X bits 14:0, TL_Y 30:16; Mesa 0866ae7 src/amd/registers/gfx10.json: PA_SC_VPORT_SCISSOR_0_TL
#     0x28250, _BR 0x28254, type PA_SC_WINDOW_SCISSOR_TL) and the largest generic scissor (0x90 / 0x91, 0x28240 / 0x28244).
#     Per 10 s: the per-dcb largest viewport rectangle's width x height, min / median / max.
# Usage: python3 mkts110.py <d2/new>   (after mkeo110.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag ts110)' not in s and '(tag eo110)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


TS = r'''#ifndef BC5_LEAN
// exp 0439 (tag ts110): the replay's timestamp writes against the GPU's (see mkts110.py)
static thread_local std::vector<std::pair<uint64_t, uint64_t>> t_ts110; // (the value found, the value written)
static std::mutex             g_ts110_mu;
static std::vector<double>    g_ts110_gpu, g_ts110_cpu;
static uint64_t               g_ts110_zero = 0, g_ts110_t0 = 0;
static void ts110_end() {
	if (t_ts110.size() >= 2) {
		const auto& a = t_ts110.front();
		const auto& b = t_ts110.back();
		std::lock_guard lk(g_ts110_mu);
		if (a.first != 0 && b.first != 0) g_ts110_gpu.push_back(static_cast<double>(static_cast<int64_t>(b.first - a.first)) / 1e5);
		else g_ts110_zero++;
		g_ts110_cpu.push_back(static_cast<double>(static_cast<int64_t>(b.second - a.second)) / 1e5);
		const uint64_t now = now_ns();
		if (g_ts110_t0 == 0) g_ts110_t0 = now;
		if (now - g_ts110_t0 >= 10'000'000'000ull) {
			g_ts110_t0 = now;
			auto q = [](std::vector<double>& v, double p) { if (v.empty()) return 0.0; std::sort(v.begin(), v.end()); return v[std::min(v.size() - 1, static_cast<size_t>(v.size() * p))]; };
			Direct::journal("ts110 (exp 0439): 10 s: %zu replays with >= 2 GPU-timestamp writes; first-to-last as the GPU wrote them: min %.3f median %.3f max %.3f ms (%zu; %" PRIu64 " found 0); as the replay wrote them: min %.3f median %.3f max %.3f ms (100-MHz units; the replay's clock: %s)\\n",
			                g_ts110_cpu.size(), q(g_ts110_gpu, 0), q(g_ts110_gpu, .5), q(g_ts110_gpu, 1), g_ts110_gpu.size(), g_ts110_zero, q(g_ts110_cpu, 0), q(g_ts110_cpu, .5), q(g_ts110_cpu, 1), r3gpu().ts100 ? "r3gpu_clock" : "now_ns / 10");
			g_ts110_gpu.clear();
			g_ts110_cpu.clear();
			g_ts110_zero = 0;
		}
	}
	t_ts110.clear();
}
#endif
'''
rep('''static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {''',
    TS + '''static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {''')
rep('''			if (r3gpu().ts100) { // experiment 0405 G14 (BC5_R3_TS_100MHZ): the GPU clock as a 100-MHz count; off, today's ns
				*reinterpret_cast<volatile uint64_t*>(address) = r3gpu_clock();''',
    '''			if (r3gpu().ts100) { // experiment 0405 G14 (BC5_R3_TS_100MHZ): the GPU clock as a 100-MHz count; off, today's ns
#ifndef BC5_LEAN
				const uint64_t ts110_old = *reinterpret_cast<volatile uint64_t*>(address); // exp 0439 (tag ts110)
#endif
				*reinterpret_cast<volatile uint64_t*>(address) = r3gpu_clock();
#ifndef BC5_LEAN
				t_ts110.push_back({ts110_old, *reinterpret_cast<volatile uint64_t*>(address)}); // exp 0439 (tag ts110)
#endif''')
# the normal build's default (BC5_R3_TS_100MHZ off) writes host ns: kept too, divided by 10 so both read as 100-MHz units
rep('''		case 4: *reinterpret_cast<volatile uint64_t*>(address) = now_ns(); break;
		default:
			LOGF_COLOR(Log::Color::Yellow, "[bc5-cp] data_sel %u not handled\\n", data_sel);''',
    '''		case 4: {
#ifndef BC5_LEAN
			const uint64_t ts110_old = *reinterpret_cast<volatile uint64_t*>(address); // exp 0439 (tag ts110)
#endif
			*reinterpret_cast<volatile uint64_t*>(address) = now_ns();
#ifndef BC5_LEAN
			if (data_sel == 3) t_ts110.push_back({ts110_old, *reinterpret_cast<volatile uint64_t*>(address) / 10}); // exp 0439 (tag ts110): ns as 100-MHz units
#endif
			break;
		}
		default:
			LOGF_COLOR(Log::Color::Yellow, "[bc5-cp] data_sel %u not handled\\n", data_sel);''')
rep('''	execute(buf, num_dwords, 0);
	t_ro110 = false;''', '''#ifndef BC5_LEAN
	t_ts110.clear(); // exp 0439 (tag ts110)
#endif
	execute(buf, num_dwords, 0);
	t_ro110 = false;
#ifndef BC5_LEAN
	ts110_end(); // exp 0439 (tag ts110)
#endif''')
# sc110: at the dcb's submit (normal), beside rm439's walk
rep('''	{ // exp 0439 (tag rm439): label RELEASE_MEMs to memory (see mkrm106.py)''', '''#ifndef BC5_LEAN
	if (kind != nullptr && std::strncmp(kind, "dcb", 3) == 0 && maps_p != nullptr) { // exp 0439 (tag sc110): the frame's largest viewport scissor
		static std::mutex            sc_mu;
		static std::vector<uint32_t> sc_area_w, sc_area_h;
		static uint64_t              sc_t0 = 0;
		uint32_t best_w = 0, best_h = 0;
		auto scan = [&](const uint32_t* b, size_t n) {
			uint32_t tl = 0, br = 0;
			for (size_t i = 0; i < n;) {
				const uint32_t h = b[i], type = h >> 30u;
				size_t         len = 1;
				if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
				if (i + len > n) break;
				if (type == 3 && ((h >> 8u) & 0xffu) == 0x69u && len >= 3) { // SET_CONTEXT_REG
					const uint32_t reg = b[i + 1] & 0xffffu;
					for (size_t k = 2; k < len; k++) {
						const uint32_t r = reg + static_cast<uint32_t>(k - 2), v = b[i + k];
						if (r == 0x94u) tl = v;
						if (r == 0x95u) {
							br = v;
							const uint32_t w = (br & 0x7fffu) > (tl & 0x7fffu) ? (br & 0x7fffu) - (tl & 0x7fffu) : 0;
							const uint32_t hh = ((br >> 16u) & 0x7fffu) > ((tl >> 16u) & 0x7fffu) ? ((br >> 16u) & 0x7fffu) - ((tl >> 16u) & 0x7fffu) : 0;
							if (static_cast<uint64_t>(w) * hh > static_cast<uint64_t>(best_w) * best_h) { best_w = w; best_h = hh; }
						}
					}
				}
				i += len;
			}
		};
		const auto cr = c105_collect(ib, num_dwords, *maps_p);
		scan(ib, num_dwords);
		for (const auto& q: cr.pieces)
			if (q.src != ib) scan(q.src, q.n);
		if (best_w != 0) {
			std::lock_guard lk(sc_mu);
			sc_area_w.push_back(best_w);
			sc_area_h.push_back(best_h);
			const uint64_t now = SoftCp::now_ns();
			if (sc_t0 == 0) sc_t0 = now;
			if (now - sc_t0 >= 10'000'000'000ull) {
				sc_t0 = now;
				std::vector<std::pair<uint64_t, size_t>> a;
				for (size_t k = 0; k < sc_area_w.size(); k++) a.push_back({static_cast<uint64_t>(sc_area_w[k]) * sc_area_h[k], k});
				std::sort(a.begin(), a.end());
				const size_t lo = a.front().second, md = a[a.size() / 2].second, hi = a.back().second;
				journal("sc110 (exp 0439): 10 s, %zu dcbs: the largest viewport scissor per dcb: min %ux%u, median %ux%u, max %ux%u\\n", a.size(), sc_area_w[lo], sc_area_h[lo],
				        sc_area_w[md], sc_area_h[md], sc_area_w[hi], sc_area_h[hi]);
				std::fprintf(stderr, "[bc5] exp 0439 (tag sc110): 10 s, %zu dcbs: largest viewport scissor min %ux%u median %ux%u max %ux%u\\n", a.size(), sc_area_w[lo], sc_area_h[lo], sc_area_w[md], sc_area_h[md], sc_area_w[hi], sc_area_h[hi]);
				sc_area_w.clear();
				sc_area_h.clear();
			}
		}
	}
#endif
	{ // exp 0439 (tag rm439): label RELEASE_MEMs to memory (see mkrm106.py)''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkts110: patched', U)
