# BC5 exp 0451 (tag cf451m): u66's unit part, src/libs/bc5LleAgc.cpp (after mkcf451h.py); needs mkcf451v.py.
# usage: python3 -I mkcf451m.py <bc5LleAgc.cpp> <out>
#
# cf451's mode, one word, BC5_0451_CLEAR_AT_FLIP (lean too):
#   unset or 0: copy-recorded, exp 0070 (bc5-flipdone clears after WaitFlipCopied: the copy recorded, not yet run);
#   1: queue-time, cf451 as in u61-u65 (cleared once VideoOutSubmitFlip has queued the flip);
#   2: done-time, new (cleared once the presenter's copy of the flip has completed on the GPU: FlipQueue::Complete,
#      through Bc5VideoOutWaitFlipCompleted, mkcf451v.py).
# The console (docs/console-vs-host.md section 1, from shadPS4's and KytyPlus's VideoOut): the flip label returns to
# 0 when the flip is done, and only then may the title render into that buffer again. BC5 has no display flip of the
# guest buffer: the presenter's copy is the last reader of it, so the copy's completion is the earliest point that
# keeps the console's guarantee. The later point, the shown flip (BC5_0451_FLIP_SHOWN, run q4, F955), hung the gfx
# ring; mode 2 can meet the u58-u60 cycle too if the copy's GPU work queues behind a job that waits on the label.
# The 10-s line counts the done-time clears.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("void Bc5VideoOutWaitFlipRoom(); // exp 0451 (tag fr451): defined in videoOut.cpp (mkvo451b.py)\n",
    "void Bc5VideoOutWaitFlipRoom(); // exp 0451 (tag fr451): defined in videoOut.cpp (mkvo451b.py)\n"
    "void Bc5VideoOutWaitFlipCompleted(int handle, int index); // exp 0451 (tag cf451m): defined in videoOut.cpp (mkcf451v.py)\n")

sub("static bool cf451_on() { // exp 0451 (tag cf451): BC5_0451_CLEAR_AT_FLIP, see mkcf451h.py\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_CLEAR_AT_FLIP\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag cf451): BC5_0451_CLEAR_AT_FLIP=%d (an EOP flip's label is cleared once its flip is queued, not after the presenter's copy)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "static std::atomic<uint64_t> g_cf451_n {0};\n",
    "static int cf451_mode() { // exp 0451 (tags cf451, cf451m): BC5_0451_CLEAR_AT_FLIP, see mkcf451h.py and mkcf451m.py\n"
    "\tstatic const int v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_CLEAR_AT_FLIP\");\n"
    "\t\tconst int   m = e != nullptr && (e[0] == '1' || e[0] == '2') && e[1] == 0 ? e[0] - '0' : 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag cf451m): BC5_0451_CLEAR_AT_FLIP=%d (an EOP flip's label is cleared %s)\\n\", m,\n"
    "\t\t             m == 1 ? \"once its flip is queued (queue-time)\" : m == 2 ? \"once the presenter's copy of it has completed on the GPU (done-time)\" : \"once the presenter's copy is recorded (exp 0070)\");\n"
    "\t\treturn m;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "static bool cf451_on() { return cf451_mode() == 1; }   // queue-time\n"
    "static bool cf451_done() { return cf451_mode() == 2; } // done-time\n"
    "static std::atomic<uint64_t> g_cf451_n {0}, g_cf451_done_n {0};\n")

sub("\t\t\t\t\t\t\tif (!Bc5Gc::Direct::cf451_on()) VideoOut::Bc5VideoOutWaitFlipCopied(it.first, it.second);\n"
    "\t\t\t\t\t\t\telse Bc5Gc::Direct::g_cf451_n++; // exp 0451 (tag cf451): cleared at the flip, not at copy-done\n",
    "\t\t\t\t\t\t\tif (Bc5Gc::Direct::cf451_done()) { // exp 0451 (tag cf451m): cleared once the copy's GPU work is done\n"
    "\t\t\t\t\t\t\t\tVideoOut::Bc5VideoOutWaitFlipCompleted(it.first, it.second);\n"
    "\t\t\t\t\t\t\t\tBc5Gc::Direct::g_cf451_done_n++;\n"
    "\t\t\t\t\t\t\t} else if (!Bc5Gc::Direct::cf451_on()) VideoOut::Bc5VideoOutWaitFlipCopied(it.first, it.second);\n"
    "\t\t\t\t\t\t\telse Bc5Gc::Direct::g_cf451_n++; // exp 0451 (tag cf451): cleared at the flip, not at copy-done\n")

sub("\t\t\tif (cf451_on()) std::fprintf(stderr, \"[bc5] exp 0451 (tag cf451): labels cleared at the flip, not at copy-done: %\" PRIu64 \"\\n\", g_cf451_n.load());\n",
    "\t\t\tif (cf451_on()) std::fprintf(stderr, \"[bc5] exp 0451 (tag cf451): labels cleared at the flip, not at copy-done: %\" PRIu64 \"\\n\", g_cf451_n.load());\n"
    "\t\t\tif (cf451_done()) std::fprintf(stderr, \"[bc5] exp 0451 (tag cf451m): labels cleared once the presenter's copy completed (done-time): %\" PRIu64 \"\\n\", g_cf451_done_n.load());\n")

open(out, "wb").write(t.encode("utf-8"))
print("cf451m: BC5_0451_CLEAR_AT_FLIP 0 copy-recorded, 1 queue-time, 2 done-time")
