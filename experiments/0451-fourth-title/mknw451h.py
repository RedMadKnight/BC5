# BC5 exp 0451 (u93, tag nw451): the unit's part of nw451, src/libs/bc5LleAgc.cpp (after mkqh451h.py). The backend
# part and the why: mknw451b.py. Switch BC5_0451_BOUND_NOWEDGE=1, off in code; normal and lean (a fix; its lines are
# normal only).
# usage: python3 -I mknw451h.py <bc5LleAgc.cpp> <out>
#
# With the word on, a job that passed BC5's bound is waited for again in 500-ms steps, up to 26 steps (13 s), until
# its fence signals or comes back with the kernel's error. The rest of the path (fp448, ex448b, the fault record)
# then sees the kernel's verdict, not BC5's timer.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in bc5LleAgc.cpp")
if "tag nw451" in t:
    sys.exit("nw451 already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


sub("\t\t\t\tif (r.timed_out || (!r.ok && r.rc != 0)) g_fp448_fault.store(true); // exp 0448 (tag fp448): the presenter waits from here\n",
    "\t\t\t\tstatic const bool nw451_on = [] { const char* e = std::getenv(\"BC5_0451_BOUND_NOWEDGE\"); return e != nullptr && e[0] == '1'; }(); // exp 0451 (u93, tag nw451)\n"
    "\t\t\t\tfor (int nwk = 0; g_dev && r.timed_out && nw451_on && nwk < 26; nwk++) {\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\t\t\tif (nwk == 0) std::fprintf(stderr, \"[bc5] exp 0451 (u93, tag nw451): %s job #%\" PRIu64 \" passed BC5's bound at %.3f s: no wedge, waiting for the GPU or the kernel's verdict\\n\", j.kind, j.n, timing_now());\n"
    "#endif\n"
    "\t\t\t\t\tr = g_dev->finish(j.seq, j.slot, 500'000'000ull);\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\t\t\tif (!r.timed_out) std::fprintf(stderr, \"[bc5] exp 0451 (u93, tag nw451): %s job #%\" PRIu64 \" came back %.1f s past the bound: ok %d rc %d\\n\", j.kind, j.n, 0.5 * (nwk + 1), r.ok ? 1 : 0, r.rc);\n"
    "#endif\n"
    "\t\t\t\t}\n"
    "\t\t\t\tif (r.timed_out || (!r.ok && r.rc != 0)) g_fp448_fault.store(true); // exp 0448 (tag fp448): the presenter waits from here\n")
open(out, "wb").write(t.encode())
print("nw451h: 1 replacement")
