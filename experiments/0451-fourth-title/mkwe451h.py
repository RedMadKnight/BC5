# BC5 exp 0451 (tag we451): u29e's host part, bc5LleAgc.cpp after mkwf451h.py. Normal only.
# usage: python3 -I mkwe451h.py <src/libs/bc5LleAgc.cpp after mkwf451h.py> <out>
# Why: in u29d the wave dump (first in sw451's 4-s hook) was refused by the spawner (rc -7): BC5's own record dump,
# begun at its 2-s timeout, held it until the kernel's reset.
#   - wf451_waves(why): umr's halted wave dump of gfx_0.0.0 and cx451/qm451 after it, once per process, with
#     BC5_0451_WAVES=1. Called first in fr412_record_and_exit (BC5's record at its submission timeout, before the
#     helper's quick dump) and first in qk439_quick (the watchdog record at a stall); sw451's own copy runs only if
#     neither has.
#   - cx451: over every wave (not only the top PCs), how many stand at code whose 5 KiB around the PC still holds exp
#     0190's console literal 0x70000000 (one number: is F956 still the aperture class).
#   - ft451 reach: fp439's count line every 256 submits instead of every 4,096 (submits, dispatches seen, dispatches
#     with no program in their buffer, after an unreadable table).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# forward declaration before the quick dump, and the call in it
sub("// (b) the quick dump at a stall\nstatic void qk439_quick(int stall) {\n\tconst char* dir = sh439_dir();\n\tif (dir == nullptr) return;\n",
    "#ifndef BC5_LEAN\nstatic void wf451_waves(const char* why); // exp 0451 (tag we451): after cx451_after_waves\nstatic std::atomic<bool> g_we451_done {false};\n#endif\n"
    "// (b) the quick dump at a stall\nstatic void qk439_quick(int stall) {\n#ifndef BC5_LEAN\n\twf451_waves(\"the watchdog record (qk439_quick)\"); // exp 0451 (tag we451): first\n#endif\n"
    "\tconst char* dir = sh439_dir();\n\tif (dir == nullptr) return;\n")
sub("\t// exp 0439 (tag rp107): the hang helper's quick dump before anything is released or ended (both builds)\n\tstd::string qk107_tmp;\n",
    "\twf451_waves(\"BC5's record at its submission timeout (fr412)\"); // exp 0451 (tag we451): before the helper's dump\n"
    "\t// exp 0439 (tag rp107): the hang helper's quick dump before anything is released or ended (both builds)\n\tstd::string qk107_tmp;\n")
# sw451's copy only if not done yet
sub("\t\tif (wv && home != nullptr) {\n", "\t\tif (wv && home != nullptr && !g_we451_done.exchange(true)) { // exp 0451 (tag we451): once\n")
# every wave: console literal at its code
sub(r"""	std::fprintf(f, "cx451 stall #%d: %d waves, %zu distinct PCs, %zu distinct SGPR pointers into 0x10..0x1f'xxxxxxxx\n", k, waves, pv.size(), qv.size());
""", r"""	std::fprintf(f, "cx451 stall #%d: %d waves, %zu distinct PCs, %zu distinct SGPR pointers into 0x10..0x1f'xxxxxxxx\n", k, waves, pv.size(), qv.size());
	int we_con = 0, we_host = 0, we_read = 0; // exp 0451 (tag we451): every wave, by its PC
	for (const auto& [pc, nw]: pcs) {
		std::vector<uint32_t> cw(0x1400 / 4);
		const uint64_t        c0 = (pc & ~0xfull) - 0x1000;
		iovec                 li {cw.data(), cw.size() * 4}, ri {reinterpret_cast<void*>(c0), cw.size() * 4};
		if (process_vm_readv(getpid(), &li, 1, &ri, 1, 0) != static_cast<ssize_t>(cw.size() * 4)) continue;
		we_read += nw;
		bool con = false, host = false;
		for (size_t q = 0; q + 2 < cw.size(); q++)
			if ((cw[q] & 0xffffff00u) == 0xD5590000u && ((cw[q + 1] >> 9u) & 0x1ffu) == 0xffu) {
				con  = con || cw[q + 2] == 0x70000000u;
				host = host || cw[q + 2] == 0x10000000u;
			}
		if (con) we_con += nw;
		if (host) we_host += nw;
	}
	std::fprintf(f, "we451: of %d waves (%d with readable code), %d stand at code that still holds the console's 0x70000000, %d at code with the rewritten 0x10000000\n", waves, we_read, we_con, we_host);
	std::fprintf(stderr, "[bc5] exp 0451 (tag we451): stall #%d: of %d waves (%d with readable code), %d stand at code that still holds the console's 0x70000000 (NOT REWRITTEN), %d at rewritten code\n", k, waves,
	             we_read, we_con, we_host);
""")
# wf451_waves after cx451_after_waves
WF = r"""
static void wf451_waves(const char* why) { // exp 0451 (tag we451): see mkwe451h.py
	static const bool wv = [] {
		const char* e = std::getenv("BC5_0451_WAVES");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	const char* home = std::getenv("HOME");
	if (!wv || home == nullptr || g_we451_done.exchange(true)) return;
	char              path[256];
	const std::time_t tt = std::time(nullptr);
	std::tm           tmv {};
	localtime_r(&tt, &tmv);
	std::snprintf(path, sizeof path, "%s/bc5-data/captures/faults/wv451-%04d%02d%02d-%02d%02d%02d-%d-0.txt", home, tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday, tmv.tm_hour, tmv.tm_min,
	              tmv.tm_sec, static_cast<int>(getpid()));
	const std::string f   = path;
	const std::string cmd = "date +%H:%M:%S.%N > " + f + "; sudo -n /usr/bin/umr -O halt_waves bits -wa gfx_0.0.0 >> " + f + " 2>&1; date +%H:%M:%S.%N >> " + f;
	const double t0 = timing_now();
	const int    rc = qk439_run(cmd.c_str(), 15.0);
	std::fprintf(stderr, "[bc5] exp 0451 (tag we451): at %s: waves to %s (spawner rc %d, %.1f s)\n", why, path, rc, timing_now() - t0);
	std::fflush(stderr);
	cx451_after_waves(path, 0);
}
"""
sub("sum.c_str(), path);\n\tstd::fflush(stderr);\n}\n", "sum.c_str(), path);\n\tstd::fflush(stderr);\n}\n" + WF)
# fp439's count line every 256 submits
sub("\t\t\tif ((n_sub++ & 0xfffu) == 0)\n\t\t\t\tjournal(\"flat aperture (fp439):", "\t\t\tif ((n_sub++ & 0xffu) == 0) // exp 0451 (tag ft451): every 256 submits (was 4,096)\n\t\t\t\tjournal(\"flat aperture (fp439):")
open(out, "wb").write(t.encode("utf-8"))
print("we451h: the wave dump at BC5's first record; every wave's console-literal check; fp439's reach every 256 submits")
