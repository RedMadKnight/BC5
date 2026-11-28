#!/usr/bin/env python3
# BC5 exp 0439 (tag ts115, 11-27): priv115 = priv114 + the compute-queue ring path's replay flags (both builds; after
# mkdp114.py). zp114: cw114 printed no line and mw113's six waited labels carry the kind "?": those waits are not
# replayed through SoftCp::submit. SoftCp's compute-queue drain posts a callback (on bc5-cq1) that walks the ring slice
# and calls indirect_buffer() / execute() for each packet with the job's GPU marks set, so the flags submit() sets per
# replay (t_cur_kind, t_kind113, t_marks114, t_cw114_wait) are never set there. Here the callback sets them: kind
# "acb-ring", marks = the job's marks not empty, and resets them after the slice. The census (mw113, cw114) then names
# these replays' CPU waits and writes. Nothing else changes: TS_KEEP and HOST_ONLY stay dcb-only (a later decision).
# Usage: python3 mkts115.py <d2/new>
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag ts115)' not in s and '(tag ts114)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:100], s.count(a))
    s = s.replace(a, b)


rep('''					t_gpu_done = failed ? std::vector<GpuDone>() : std::move(marks);
					auto plen = [&](uint32_t off) -> uint32_t {''', '''					t_gpu_done = failed ? std::vector<GpuDone>() : std::move(marks);
					t_cur_kind   = "acb-ring"; // exp 0439 (tag ts115): this callback's replays, named as submit() names its own
					t_kind113    = "acb-ring";
					t_marks114   = !t_gpu_done.empty();
					t_cw114_wait = 0;
					auto plen = [&](uint32_t off) -> uint32_t {''')
rep('''						done += len;
						count++;
						g_packets++;
					}
					t_gpu_done.clear();''', '''						done += len;
						count++;
						g_packets++;
					}
					t_cur_kind   = "?"; // exp 0439 (tag ts115)
					t_kind113    = nullptr;
					t_marks114   = false;
					t_gpu_done.clear();''')
# (b) the early event's value trail: every value the word took between the event and the landing (the first 8, with ms)
rep('''	bool               nomarks = false; // exp 0439 (tag ts114)
};''', '''	bool               nomarks = false; // exp 0439 (tag ts114)
	uint64_t           last = 0;         // exp 0439 (tag ts115): the trail of values the word took after the event
	int                nt = 0;
	uint64_t           tv[8] = {}, tt[8] = {};
};''')
rep('''			const bool landed = (e.sel == 1 || e.sel == 2) ? v == e.want : v != e.before;''', '''			const bool landed = (e.sel == 1 || e.sel == 2) ? v == e.want : v != e.before;
			if (v != g_eo110[i].last) { // tag ts115
				Eo110& m = g_eo110[i];
				if (m.nt < 8) { m.tv[m.nt] = v; m.tt[m.nt] = now - m.t; m.nt++; }
				m.last = v;
			}''')
rep('''					                e.nomarks ? "a replay with NO GPU marks (tag ts114)" : "a replay with GPU marks (tag ts114)");''', '''					                e.nomarks ? "a replay with NO GPU marks (tag ts114)" : "a replay with GPU marks (tag ts114)");
				if (landed && now - e.t > 20'000'000ull) { // tag ts115: the trail
					std::string o;
					char        b[64];
					for (int k = 0; k < e.nt; k++) { std::snprintf(b, sizeof b, " 0x%" PRIx64 "@%.1fms", e.tv[k], static_cast<double>(e.tt[k]) / 1e6); o += b; }
					Direct::journal("eo115 (exp 0439): EOP event %llu: the word held 0x%" PRIx64 " at the event (the release's value 0x%" PRIx64 "), then:%s\\n", e.id, e.before, e.want, o.empty() ? " (no change seen)" : o.c_str());
				}''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkts115: patched', U)
