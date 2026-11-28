#!/usr/bin/env python3
# BC5 exp 0439 (tag ts113, 11-27): priv113 on top of priv112's kit (after mkts112.py); three normal-only census lines.
#   (a) mw113: the CPU waits of host replays WITH GPU marks (the packets the filter took off the GPU; zp112: ~4,500-5,000
#       per run, ~30 a second): per 10 s every waited label word with its count, the buffer kind and the thread.
#   (b) eo113: an EOP event whose release data landed more than 20 ms after the event fired (zp112: 2-3 per run, ~200 ms,
#       TS_KEEP on): one line each with its address, DATA_SEL, the replay's kind and thread.
#   (c) sc113: per 10 s, how many dcbs set each colour target size (CB_COLOR0-7_ATTRIB2, context 0x3b0-0x3b7: Mesa
#       0866ae7 gfx10.json CB_COLOR0_ATTRIB2 0x28ec0 + 4 * n; MIP0_WIDTH 27:14, MIP0_HEIGHT 13:0, printed + 1,
#       TODO(verify) size - 1), the eight most frequent: the internal resolution, against sc112's largest (the output).
# Usage: python3 mkts113.py <d2/new>
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag ts113)' not in s and '(tag ts112)' in s and '(tag sc112)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:100], s.count(a))
    s = s.replace(a, b)


# the replay's kind, for (a) and (b)
rep('''static std::atomic<uint64_t> g_ro112_mwaits {0}; // CPU waits in replays with marks (all so far)''',
    '''static std::atomic<uint64_t> g_ro112_mwaits {0}; // CPU waits in replays with marks (all so far)
static thread_local const char* t_kind113 = nullptr; // exp 0439 (tag ts113): the kind of the buffer this thread replays
#ifndef BC5_LEAN
static std::map<std::string, uint64_t> g_mw113; // "label kind thread" -> waits in the window
static uint64_t                        g_mw113_t0 = 0;
#endif''')
rep('''	t_ro112 = ro112_on() && t_gpu_done.empty() && kind != nullptr && std::strcmp(kind, "dcb") == 0; // exp 0439 (tag ro112)''',
    '''	t_ro112 = ro112_on() && t_gpu_done.empty() && kind != nullptr && std::strcmp(kind, "dcb") == 0; // exp 0439 (tag ro112)
	t_kind113 = kind; // exp 0439 (tag ts113)''')
# (a)
rep('''		if (g_ro112_mwait_addrs.size() < 8 && std::find(g_ro112_mwait_addrs.begin(), g_ro112_mwait_addrs.end(), a) == g_ro112_mwait_addrs.end()) g_ro112_mwait_addrs.push_back(a);
	}''', '''		if (g_ro112_mwait_addrs.size() < 8 && std::find(g_ro112_mwait_addrs.begin(), g_ro112_mwait_addrs.end(), a) == g_ro112_mwait_addrs.end()) g_ro112_mwait_addrs.push_back(a);
#ifndef BC5_LEAN
		{ // exp 0439 (tag ts113, mw113)
			char tn[16] = {};
			pthread_getname_np(pthread_self(), tn, sizeof tn);
			char key[96];
			std::snprintf(key, sizeof key, "0x%" PRIx64 " %s %s fn %u", a, t_kind113 != nullptr ? t_kind113 : "?", tn, p[1] & 7u);
			g_mw113[key]++;
			const uint64_t now = now_ns();
			if (g_mw113_t0 == 0) g_mw113_t0 = now;
			if (now - g_mw113_t0 >= 10'000'000'000ull) {
				g_mw113_t0 = now;
				std::vector<std::pair<uint64_t, std::string>> v;
				uint64_t                                      tot = 0;
				for (const auto& [k, c]: g_mw113) { v.push_back({c, k}); tot += c; }
				std::sort(v.rbegin(), v.rend());
				std::string o;
				for (size_t k = 0; k < v.size() && k < 12; k++) o += " [" + v[k].second + ": " + std::to_string(v[k].first) + "]";
				Direct::journal("mw113 (exp 0439): 10 s: %" PRIu64 " CPU waits in replays with marks on %zu (label, kind, thread, fn):%s\\n", tot, v.size(), o.c_str());
				g_mw113.clear();
			}
		}
#endif
	}''')
# (b)
rep('''struct Eo110 {
	unsigned long long id;
	uint64_t           a, want, before, t;
	uint32_t           sel;
};''', '''struct Eo110 {
	unsigned long long id;
	uint64_t           a, want, before, t;
	uint32_t           sel;
	const char*        kind = nullptr; // exp 0439 (tag ts113, eo113)
	bool               game = false;
};''')
rep('''			if (landed || now - e.t > 500'000'000ull) {
				bc5_tl439(landed ? 17 : 18, e.id);''', '''			if (landed || now - e.t > 500'000'000ull) {
				bc5_tl439(landed ? 17 : 18, e.id);
				if (landed && now - e.t > 20'000'000ull) // exp 0439 (tag ts113, eo113): an event fired well before its data landed
					Direct::journal("eo113 (exp 0439): EOP event %llu fired %.1f ms before its release data landed: 0x%" PRIx64 " DATA_SEL %u, replay kind %s on %s\\n", e.id,
					                static_cast<double>(now - e.t) / 1e6, e.a, e.sel, e.kind != nullptr ? e.kind : "?", e.game ? "game-main" : "bc5-cq/other");''')
rep('''	g_eo110.push_back({id, a, want, now_v, now_ns(), data_sel});''',
    '''	g_eo110.push_back({id, a, want, now_v, now_ns(), data_sel, t_kind113, game}); // tag ts113: + kind, thread''')
# (c)
rep('''						if (r == 0x3b0u) { // tag sc111: CB_COLOR0_ATTRIB2 (0x28ec0)''', '''						if (r >= 0x3b0u && r <= 0x3b7u && v != 0) // tag sc113: CB_COLOR0-7_ATTRIB2
							t_sc113.insert((static_cast<uint64_t>(((v >> 14u) & 0x3fffu) + 1) << 32u) | ((v & 0x3fffu) + 1));
						if (r == 0x3b0u) { // tag sc111: CB_COLOR0_ATTRIB2 (0x28ec0)''')
rep('''		static std::map<uint64_t, uint32_t> sc_cnt, sc_dcnt; // tag sc111: (w << 32 | h) -> dcbs''',
    '''		static std::map<uint64_t, uint32_t> sc_cnt, sc_dcnt; // tag sc111: (w << 32 | h) -> dcbs
		static thread_local std::set<uint64_t> t_sc113; // tag sc113: the colour target sizes this dcb sets
		static std::map<uint64_t, uint32_t>    sc113_cnt; // tag sc113: size -> dcbs that set it
		t_sc113.clear();''')
rep('''			sc_cnt[(static_cast<uint64_t>(best_w) << 32u) | best_h]++;''', '''			sc_cnt[(static_cast<uint64_t>(best_w) << 32u) | best_h]++;
			for (const uint64_t z: t_sc113) sc113_cnt[z]++; // tag sc113''')
rep('''				sc_cnt.clear();''', '''				{ // tag sc113
					std::vector<std::pair<uint32_t, uint64_t>> v;
					for (const auto& [k, c]: sc113_cnt) v.push_back({c, k});
					std::sort(v.rbegin(), v.rend());
					std::string o;
					char        t[48];
					for (size_t k = 0; k < v.size() && k < 8; k++) {
						std::snprintf(t, sizeof t, " %ux%u (%u)", static_cast<uint32_t>(v[k].second >> 32u), static_cast<uint32_t>(v[k].second), v[k].first);
						o += t;
					}
					journal("sc113 (exp 0439): 10 s, %zu dcbs: colour target sizes by the number of dcbs that set them:%s\\n", a.size(), o.empty() ? " none" : o.c_str());
					sc113_cnt.clear();
				}
				sc_cnt.clear();''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkts113: patched', U)
