# BC5 exp 0451 (tag cf451): u61's host part, src/libs/bc5LleAgc.cpp (after mkev451h.py).
# usage: python3 -I mkcf451h.py <bc5LleAgc.cpp> <out>
#
# Why (u60a, 2026-12-07 18:15): every EOP flip completed at its marker and was posted at once (3,100 of 3,102),
# yet the frames stopped at about 90 s. Flip label 0 stayed set, the gfx job held at the title's WAIT_REG_MEM64 on
# it, and bc5-flipdone sat in a futex wait. bc5-flipdone clears a label only after VideoOut's WaitFlipCopied, i.e.
# once the presenter has recorded the frame's copy. The presenter is Vulkan and shares the gfx ring with BC5's
# direct jobs, so a copy (or a frame slot's fence) behind the waiting job can never finish: the job waits for the
# clear, the clear waits for the copy, the copy waits for the job. A cycle that BC5 made; on the console the label
# is the display's, not a copy's behind the title's own ring.
#
# cf451, BC5_0451_CLEAR_AT_FLIP=1 (the candidate fix; lean too; off in code): bc5-flipdone clears the label at the
#   flip (once VideoOutSubmitFlip has queued it), not at copy-done. Cost to watch: the title may draw into the buffer
#   before the presenter has read it (a torn or later frame on screen); the maintainer's eyes or the frame dumps
#   decide. The other way named by the top (the copy off the gfx ring) is a larger change, not in this build.
# lj451 also dumps at bc5-ef451's 1-s fallback completion (normal build, BC5_0451_LABEL_WRITES=1): u60a's last two
#   completions were fallbacks, at the stall.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("static std::atomic<uint64_t> g_dq451_inline {0}, g_dq451_ordered {0};\n",
    "static std::atomic<uint64_t> g_dq451_inline {0}, g_dq451_ordered {0};\n"
    "static bool cf451_on() { // exp 0451 (tag cf451): BC5_0451_CLEAR_AT_FLIP, see mkcf451h.py\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_CLEAR_AT_FLIP\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag cf451): BC5_0451_CLEAR_AT_FLIP=%d (an EOP flip's label is cleared once its flip is queued, not after the presenter's copy)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "static std::atomic<uint64_t> g_cf451_n {0};\n")

sub("\t\t\t\t\t\t\tVideoOut::Bc5VideoOutWaitFlipCopied(it.first, it.second);\n",
    "\t\t\t\t\t\t\tif (!Bc5Gc::Direct::cf451_on()) VideoOut::Bc5VideoOutWaitFlipCopied(it.first, it.second);\n"
    "\t\t\t\t\t\t\telse Bc5Gc::Direct::g_cf451_n++; // exp 0451 (tag cf451): cleared at the flip, not at copy-done\n")

# the 10-s count line, next to ev451's
sub("\t\t\t             g_dq451_inline.load(), g_dq451_ordered.load());\n",
    "\t\t\t             g_dq451_inline.load(), g_dq451_ordered.load());\n"
    "\t\t\tif (cf451_on()) std::fprintf(stderr, \"[bc5] exp 0451 (tag cf451): labels cleared at the flip, not at copy-done: %\" PRIu64 \"\\n\", g_cf451_n.load());\n")

# lj451's dump at a fallback completion in bc5-ef451
sub("\t\t\t\tif (fb) g_ef451_fallback++;\n",
    "\t\t\t\tif (fb) g_ef451_fallback++;\n"
    "#ifndef BC5_LEAN // exp 0451 (tag cf451): the label writes at a fallback completion\n"
    "\t\t\t\tif (fb) lj451_dump(\"bc5-ef451's 1-s fallback: a request with no taken marker\");\n"
    "#endif\n")

open(out, "wb").write(t.encode("utf-8"))
print("cf451h: labels cleared at the flip (BC5_0451_CLEAR_AT_FLIP); lj451 dumps at a fallback completion")
