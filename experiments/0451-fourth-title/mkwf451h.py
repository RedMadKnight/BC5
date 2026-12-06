# BC5 exp 0451 (tag wf451): u29d's host part, bc5LleAgc.cpp after mkfh451h.py. Normal only (the stall hook is).
# usage: python3 -I mkwf451h.py <src/libs/bc5LleAgc.cpp after mkfh451h.py> <out>
# Why: in u29b and u29c the kernel's 10-s timeout and ring reset came while sw451's stall hook was still in mo451,
# hp451 and rs451, so the wave dump (last in the hook) never ran and the second reset failed (the box went down).
#   - The wv451 block (umr's halted wave dump, then cx451/qm451) moves to the start of u26_stall, before mo451.
#   - cx451 adds, per top wave PC, the flat-aperture sites in the code from 4 KiB before the PC to 1 KiB after it
#     (v_med3_u32 with a literal, exp 0190's pattern): how many still hold the console's 0x70000000 and how many hold
#     the host's 0x10000000 (rewritten). And the waves' halt state from umr's decoded registers: how many have
#     SQ_WAVE_STATUS bit 23 (FATAL_HALT) and SQ_WAVE_TRAPSTS bit 8 (memory violation), as F249 read them.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


a = t.index("\t{ // exp 0451 (tag wv451): u27, the gfx ring's waves (halted), last: it may wedge the GPU further\n")
e = t.index("}\n#endif\n#ifndef BC5_LEAN // exp 0451 (tags cx451, qm451): u28, see mkcx451h.py\n", a)
blk = t[a:e]
assert blk.endswith("\t}\n") and blk.count("cx451_after_waves(path, k);") == 1
t = t[:a] + t[e:]
blk = blk.replace("u27, the gfx ring's waves (halted), last: it may wedge the GPU further", "u27, the gfx ring's waves (halted); first since u29d (tag wf451), before the kernel's timeout")
sub("static void u26_stall(uint64_t label) {\n\tstatic std::atomic<int> n_st {0};\n\tconst int k = ++n_st;\n\tif (k > 4) return;\n",
    "static void u26_stall(uint64_t label) {\n\tstatic std::atomic<int> n_st {0};\n\tconst int k = ++n_st;\n\tif (k > 4) return;\n" + blk)
# cx451: halt state and aperture sites
sub("""	int                     waves = 0;
	while (std::fgets(line, sizeof line, w) != nullptr) {
""", """	int                     waves = 0, wf_fatal = 0, wf_viol = 0; // exp 0451 (tag wf451)
	while (std::fgets(line, sizeof line, w) != nullptr) {
		if (const char* p = std::strstr(line, "ixSQ_WAVE_STATUS:"); p != nullptr && ((std::strtoull(p + 17, nullptr, 16) >> 23) & 1u) != 0) wf_fatal++;
		if (const char* p = std::strstr(line, "ixSQ_WAVE_TRAPSTS:"); p != nullptr && ((std::strtoull(p + 18, nullptr, 16) >> 8) & 1u) != 0) wf_viol++;
""")
sub("""		cx451_hex(f, (pv[i].second & ~0xfull) - 0x400, 0x600);
	}
""", r"""		cx451_hex(f, (pv[i].second & ~0xfull) - 0x400, 0x600);
		{ // exp 0451 (tag wf451): exp 0190's push sites around the PC, console literal or rewritten
			std::vector<uint32_t> cw(0x1400 / 4);
			const uint64_t        c0 = (pv[i].second & ~0xfull) - 0x1000;
			iovec                 li {cw.data(), cw.size() * 4}, ri {reinterpret_cast<void*>(c0), cw.size() * 4};
			int                   con = 0, host = 0;
			if (process_vm_readv(getpid(), &li, 1, &ri, 1, 0) == static_cast<ssize_t>(cw.size() * 4))
				for (size_t q = 0; q + 2 < cw.size(); q++)
					if ((cw[q] & 0xffffff00u) == 0xD5590000u && ((cw[q + 1] >> 9u) & 0x1ffu) == 0xffu) {
						if (cw[q + 2] == 0x70000000u) con++;
						if (cw[q + 2] == 0x10000000u) host++;
					}
			std::fprintf(f, "    wf451: push sites from PC-0x1000 to PC+0x400: %d with the console's 0x70000000%s, %d rewritten (0x10000000)\n", con, con != 0 ? " (NOT REWRITTEN)" : "", host);
			if (i < 4) {
				char s[96];
				std::snprintf(s, sizeof s, " [sites: %d console, %d rewritten]", con, host);
				sum += s;
			}
		}
	}
""")
sub(r"""	std::fprintf(stderr, "[bc5] exp 0451 (tag cx451): stall #%d: %d waves, top PCs%s; code, pointers and the queue map in %s\n", k, waves, sum.c_str(), path);""",
    r"""	std::fprintf(stderr, "[bc5] exp 0451 (tag cx451): stall #%d: %d waves (wf451: %d FATAL_HALT, %d memory violation), top PCs%s; code, pointers and the queue map in %s\n", k, waves, wf_fatal, wf_viol, sum.c_str(), path);""")
open(out, "wb").write(t.encode("utf-8"))
print("wf451h: the wave dump first in the stall hook; halt state and push sites per wave PC")
