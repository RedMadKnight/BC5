# BC5 exp 0451 (tag wv451): u27's host part, bc5LleAgc.cpp after mkhp451h.py. Normal only.
# usage: python3 -I mkwv451h.py <src/libs/bc5LleAgc.cpp after mkhp451h.py> <out>
#   wv451, BC5_0451_WAVES=1: at the end of sw451's u26 stall hook (after mo451, hp451, rl451 and rs451, before
#     ct451/pi451/gp451), the qk439 spawner runs umr's wave dump of the gfx ring with waves halted, the one form in the
#     box's sudoers list for sessions: "sudo -n /usr/bin/umr -O halt_waves -wa gfx_0.0.0" (SQ_WAVE PC, STATUS,
#     HW_ID, EXEC per wave), into ~/bc5-data/captures/faults/wv451-<time>-<pid>-<n>.txt. A non-halting read is not
#     in that list, so none is taken. Halting may wedge the GPU further; gpu-watch reboots the box.
#     The CP and IB registers and the GRBM busy bits are already in BC5's fault record (bc5-gpu-hang-quick, which
#     runs at BC5's own timeout before this hook).
# Also: mo451's kernel-stack part ran "sudo -n /usr/bin/sh", which is not a session's sudo; it goes (the user stacks,
# names and wchans stay).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""; echo '=== kernel stacks' >> " + f + "; sudo -n /usr/bin/sh -c 'for t in /proc/" + pid + "/task/*; do echo \\"== tid ${t##*/}\\"; cat $t/stack; done' >> " + f + " 2>&1";""",
    """";""")
sub("	bc5_rc451_stall(labels, nl); // rl451/hp451 in the backend; its own words decide\n", r"""	bc5_rc451_stall(labels, nl); // rl451/hp451 in the backend; its own words decide
	{ // exp 0451 (tag wv451): u27, the gfx ring's waves (halted), last: it may wedge the GPU further
		static const bool wv = [] {
			const char* e = std::getenv("BC5_0451_WAVES");
			const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
			if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag wv451): BC5_0451_WAVES=1 (at a stall: umr's wave dump of gfx_0.0.0, waves halted)\n");
			return b;
		}();
		const char* home = std::getenv("HOME");
		if (wv && home != nullptr) {
			char              path[256];
			const std::time_t tt = std::time(nullptr);
			std::tm           tmv {};
			localtime_r(&tt, &tmv);
			std::snprintf(path, sizeof path, "%s/bc5-data/captures/faults/wv451-%04d%02d%02d-%02d%02d%02d-%d-%d.txt", home, tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday, tmv.tm_hour, tmv.tm_min,
			              tmv.tm_sec, static_cast<int>(getpid()), k);
			const std::string f   = path;
			const std::string cmd = "date +%H:%M:%S.%N > " + f + "; sudo -n /usr/bin/umr -O halt_waves -wa gfx_0.0.0 >> " + f + " 2>&1; date +%H:%M:%S.%N >> " + f;
			const double t0 = timing_now();
			const int    rc = qk439_run(cmd.c_str(), 15.0);
			std::fprintf(stderr, "[bc5] exp 0451 (tag wv451): stall #%d: waves to %s (spawner rc %d, %.1f s)\n", k, path, rc, timing_now() - t0);
			std::fflush(stderr);
		}
	}
""")
open(out, "wb").write(t.encode("utf-8"))
print("wv451h: halted wave dump at the stall; mo451 without the kernel stacks")
