#!/usr/bin/env python3
# BC5 exp 0439 (tag ts114, 11-27): priv114 = priv113 + two normal-only census lines (after mkex113.py).
#   (a) cw114: the CPU writes of replays WITH marks (the packets the filter took off the GPU, so the CPU is their only
#       executor): per 10 s every written word with its count, the opcode, the replay kind (null = a compute queue's ring
#       slice: c109's "?" row; mw113's six waited labels come from there, on bc5-cq1) and the thread; and for each the wait
#       (mw113's label) the same replay passed last before the write. The question: can these be left on the GPU (its own
#       wait, as XQ_GFX / XQ_ACB do for the others), so that no CPU path over the frame labels is left.
#   (b) eo114: eo113's early-event line names whether the firing replay had GPU marks and the event's packet offset.
# Usage: python3 mkts114.py <d2/new>
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag ts114)' not in s and '(tag ts113, mw113)' in s and '(tag ts113, eo113)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:100], s.count(a))
    s = s.replace(a, b)


rep('''static thread_local const char* t_kind113 = nullptr; // exp 0439 (tag ts113): the kind of the buffer this thread replays''',
    '''static thread_local const char* t_kind113 = nullptr; // exp 0439 (tag ts113): the kind of the buffer this thread replays
static thread_local uint64_t    t_cw114_wait = 0; // exp 0439 (tag ts114): the last label a replay with marks waited on (0: none yet)
#ifndef BC5_LEAN
static std::mutex                      g_cw114_mu;
static std::map<std::string, uint64_t> g_cw114; // "address op kind thread after-wait" -> CPU writes in the window
static uint64_t                        g_cw114_t0 = 0;
static void cw114_note(uint64_t a, const char* op) { // a CPU write by a replay with marks
	char tn[16] = {};
	pthread_getname_np(pthread_self(), tn, sizeof tn);
	char key[128];
	std::snprintf(key, sizeof key, "0x%" PRIx64 " %s %s %s after 0x%" PRIx64, a, op, t_kind113 != nullptr ? t_kind113 : "?", tn, t_cw114_wait);
	std::lock_guard lk(g_cw114_mu);
	g_cw114[key]++;
	const uint64_t now = now_ns();
	if (g_cw114_t0 == 0) g_cw114_t0 = now;
	if (now - g_cw114_t0 < 10'000'000'000ull) return;
	g_cw114_t0 = now;
	std::vector<std::pair<uint64_t, std::string>> v;
	uint64_t                                      tot = 0;
	for (const auto& [k, c]: g_cw114) { v.push_back({c, k}); tot += c; }
	std::sort(v.rbegin(), v.rend());
	std::string o;
	for (size_t k = 0; k < v.size() && k < 16; k++) o += " [" + v[k].second + ": " + std::to_string(v[k].first) + "]";
	Direct::journal("cw114 (exp 0439): 10 s: %" PRIu64 " CPU writes in replays with marks to %zu words (address, op, kind, thread, the last wait before):%s\\n", tot, v.size(), o.c_str());
	g_cw114.clear();
}
#endif''')
# the wait: remember the label (in mw113's block, a replay with marks)
rep('''			g_mw113[key]++;''', '''			g_mw113[key]++;
			t_cw114_wait = a; // exp 0439 (tag ts114)''')
# the writes: write_data, release/eop data, copy, atomic of a replay with marks
rep('''	if (ro112_skip(a)) return; // exp 0439 (tag ro112)
	const uint32_t n = payload - 3;''', '''	if (ro112_skip(a)) return; // exp 0439 (tag ro112)
#ifndef BC5_LEAN
	if (t_marks114) cw114_note(a, "write_data"); // exp 0439 (tag ts114)
#endif
	const uint32_t n = payload - 3;''')
rep('''	if (data_sel != 0 && ro112_skip(address)) return; // exp 0439 (tag ro112)''', '''	if (data_sel != 0 && ro112_skip(address)) return; // exp 0439 (tag ro112)
#ifndef BC5_LEAN
	if (data_sel != 0 && t_marks114) cw114_note(address, "release"); // exp 0439 (tag ts114)
#endif''')
# whether this thread's replay has GPU marks (t_gpu_done is declared after write_timestamp_or_data in this file)
rep('''static thread_local uint64_t    t_cw114_wait = 0;''', '''static thread_local bool        t_marks114 = false; // exp 0439 (tag ts114): this replay has GPU marks
static thread_local uint64_t    t_cw114_wait = 0;''')
rep('''	t_kind113 = kind; // exp 0439 (tag ts113)''', '''	t_kind113 = kind; // exp 0439 (tag ts113)
	t_marks114 = !t_gpu_done.empty(); // exp 0439 (tag ts114)
	t_cw114_wait = 0; // exp 0439 (tag ts114)''')
# (b) the early event: marks and offset
rep('''	const char*        kind = nullptr; // exp 0439 (tag ts113, eo113)
	bool               game = false;''', '''	const char*        kind = nullptr; // exp 0439 (tag ts113, eo113)
	bool               game = false;
	bool               nomarks = false; // exp 0439 (tag ts114)''')
rep('''	g_eo110.push_back({id, a, want, now_v, now_ns(), data_sel, t_kind113, game}); // tag ts113: + kind, thread''',
    '''	g_eo110.push_back({id, a, want, now_v, now_ns(), data_sel, t_kind113, game, !t_marks114}); // tag ts113: + kind, thread; ts114: marks''')
rep('''"eo113 (exp 0439): EOP event %llu fired %.1f ms before its release data landed: 0x%" PRIx64 " DATA_SEL %u, replay kind %s on %s\\n", e.id,
					                static_cast<double>(now - e.t) / 1e6, e.a, e.sel, e.kind != nullptr ? e.kind : "?", e.game ? "game-main" : "bc5-cq/other");''',
    '''"eo113 (exp 0439): EOP event %llu fired %.1f ms before its release data landed: 0x%" PRIx64 " DATA_SEL %u, replay kind %s on %s, %s\\n", e.id,
					                static_cast<double>(now - e.t) / 1e6, e.a, e.sel, e.kind != nullptr ? e.kind : "?", e.game ? "game-main" : "bc5-cq/other",
					                e.nomarks ? "a replay with NO GPU marks (tag ts114)" : "a replay with GPU marks (tag ts114)");''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkts114: patched', U)
