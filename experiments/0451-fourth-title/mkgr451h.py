# BC5 exp 0451 (tag gr451): u29n's bc5LleAgc part, after mkaf451h.py (normal and lean).
# usage: python3 -I mkgr451h.py <src/libs/bc5LleAgc.cpp after mkaf451h.py> <out>
# BC5_0451_GATE_REWIND=1 (default off): fg451's flip gate (an EOP flip call waits while 16 flips are in flight) lets
# the call through while the GPU stands at a REWIND whose VALID the title has not set yet (rc451 holds the record,
# 1 ms or more; bc5_gr451_waiting_ms from mkgr451b.py).
# Why: u29m, and every F956 hang since u26a, stopped with the gfx head job at such a REWIND and nothing else in
# flight. In u29m the title's render thread stood in the gate when the GPU stopped; in u29g the title made no flip
# call for 2.4 s before the hang. The GPU waits for the title's next command words, and the gate makes the title wait
# for the GPU's flips: neither can go on. The gate is BC5's own stand-in for the flip queue's depth (TODO(verify) the
# PS5's); a PS5 flip call does not wait for the GPU to reach a REWIND. The release is a situation handler on run-time
# state, for every title.
# Diagnostic (normal only): a line for the first 16 releases and every power of two.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("static bool ef_request(int h, int i, int m, int64_t a, void (*complete)(int, int, int, int64_t)) {\n",
    "extern \"C\" __attribute__((weak)) unsigned long long bc5_gr451_waiting_ms(); // exp 0451 (tag gr451): the backend's\n"
    "static bool gr451_release() { // exp 0451 (tag gr451): BC5_0451_GATE_REWIND, see mkgr451h.py (off unless \"1\")\n"
    "\tstatic const bool on = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_GATE_REWIND\");\n"
    "\t\tconst bool  v = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tif (v) std::fprintf(stderr, \"[bc5] exp 0451 (tag gr451): BC5_0451_GATE_REWIND=1 (the flip gate lets the title through while the GPU waits at a REWIND for its VALID)\\n\");\n"
    "\t\treturn v;\n"
    "\t}();\n"
    "\tif (!on || bc5_gr451_waiting_ms == nullptr) return false;\n"
    "\tconst unsigned long long ms = bc5_gr451_waiting_ms();\n"
    "\tif (ms < 1) return false;\n"
    "#ifndef BC5_LEAN\n"
    "\tstatic std::atomic<uint64_t> n {0};\n"
    "\tconst uint64_t               k = ++n;\n"
    "\tif (k <= 16 || (k & (k - 1)) == 0)\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag gr451): the flip gate let a call through (#%\" PRIu64 \"): the GPU has waited %llu ms at a REWIND for the title's VALID\\n\", k, ms);\n"
    "#endif\n"
    "\treturn true;\n"
    "}\n"
    "static bool ef_request(int h, int i, int m, int64_t a, void (*complete)(int, int, int, int64_t)) {\n")
sub("while (in_flight() >= kDepth && !g_pl_exit.load()) {",
    "while (in_flight() >= kDepth && !g_pl_exit.load() && !gr451_release()) { // exp 0451 (tag gr451)")
open(out, "wb").write(t.encode("utf-8"))
print("gr451h: the flip gate lets the title through while the GPU waits at a REWIND (BC5_0451_GATE_REWIND=1)")
