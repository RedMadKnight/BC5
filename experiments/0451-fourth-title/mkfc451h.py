# BC5 exp 0451 (c9, tags fo451o, fd451): two run-time fallbacks to the flip-label behaviour before xq451 and cf451, for
# a title whose flips never reach the state those words assume; unit src/libs/bc5LleAgc.cpp (after mkvb451h.py).
# Each has its own word, off in code; normal and lean (fixes; their lines are normal only).
# usage: python3 -I mkfc451h.py <bc5LleAgc.cpp> <out>
#
# Why (c8 on the first title, run za-SW1-141821, lean): the title presented about 60 frames, then nothing for 200 s,
# exit 0, no GPU line. The last lines were:
#   - "xq451: 1 owed markers not seen in 2 s, dropped (buffer 1, label 0x1, a request open 0)";
#   - "fb451: buffer 1's done-time clear waits 500 ms or more and no gfx job is seen held at its label".
# Buffer 1's flip label stayed set, and the title waits on it. In u94 (the fourth title, 482 s) neither state came
# before the stall: 0 owed markers were dropped (4 late clears took the ordinary path), and fb451's 500-ms line came
# once, after the GPU hang. So neither rule can change the fourth title's run up to its stall.
#
# fo451o, BC5_0451_OWED_TAKE=1: an owed marker (a flip completed without its marker) whose buffer's label is set, with
#   no request open and no post queued, but that xq451 has already taken since the last clear, is cleared after 100 ms as
#   the owed flip's clear (the late-clear branch, without the "taken" test). Before, it waited 2 s and was then dropped
#   with the label left set.
# fd451, BC5_0451_DONE_BOUND=1: cf451's done-time clear (CLEAR_AT_FLIP=2) waits for VideoOut's flip completion at most
#   500 ms when no gfx job is seen held at the label (fb451's answer is not 1), then clears as copy-done would. Before,
#   it waited without bound.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in bc5LleAgc.cpp")
if "tag fo451o" in t:
    sys.exit("fc451 already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


WORDS = (
    "static bool fc451_word(const char* name) { // exp 0451 (c9, tags fo451o, fd451): see mkfc451h.py\n"
    "\tconst char* e = std::getenv(name);\n"
    "\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "#ifndef BC5_LEAN\n"
    "\tstd::fprintf(stderr, \"[bc5] exp 0451 (c9, tag fc451): %s=%d\\n\", name, b ? 1 : 0);\n"
    "#endif\n"
    "\treturn b;\n"
    "}\n"
    "static bool fo451o_on() { static const bool v = fc451_word(\"BC5_0451_OWED_TAKE\"); return v; }\n"
    "static bool fd451_on() { static const bool v = fc451_word(\"BC5_0451_DONE_BOUND\"); return v; }\n"
)

# 1. the words, before fb451's wait
sub("static std::atomic<uint64_t> g_fb451_n {0}, g_fb451_long {0};\n",
    WORDS + "static std::atomic<uint64_t> g_fb451_n {0}, g_fb451_long {0};\n")
# 2. fd451: the bound in fb451_wait
sub("\t\tif (!told_long && ms >= 500) {\n"
    "\t\t\ttold_long        = true;\n",
    "\t\tif (fd451_on() && ms >= 500 && held != 1) { // exp 0451 (c9, tag fd451): clear as copy-done would\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\tstatic std::atomic<uint64_t> n_fd {0};\n"
    "\t\t\tconst uint64_t k = ++n_fd;\n"
    "\t\t\tif (k <= 16 || (k & (k - 1)) == 0)\n"
    "\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (c9, tag fd451): buffer %d's done-time clear waited %lld ms with no gfx job held at its label (answer %d): cleared now (#%\" PRIu64 \")\\n\", i, ms, held, k);\n"
    "#endif\n"
    "\t\t\treturn;\n"
    "\t\t}\n"
    "\t\tif (!told_long && ms >= 500) {\n"
    "\t\t\ttold_long        = true;\n")
# 3. fo451o: the owed marker's clear without the "taken" test, after 100 ms
sub("\t\t\t} else if (now - g_xq451_owed_t[b].load() >= 2'000'000'000ull) {\n"
    "\t\t\t\tg_xq451_owed[b]--;\n",
    "\t\t\t} else if (fo451o_on() && !open && lv != 0 && c0 == c1 && g_ep448_queued[b].load() <= 0 && now - g_xq451_owed_t[b].load() >= 100'000'000ull) {\n"
    "\t\t\t\t// exp 0451 (c9, tag fo451o): taken since the last clear, yet a flip still owes it: cleared as that flip's clear\n"
    "\t\t\t\tg_fs448_clr[b]++;\n"
    "\t\t\t\tlj451_note(b, 'L', 0);\n"
    "\t\t\t\t*reinterpret_cast<volatile uint64_t*>(reinterpret_cast<uint64_t>(g_labels) + 8u * static_cast<uint64_t>(b)) = 0;\n"
    "\t\t\t\tg_xq451_owed[b]--;\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\t\tstatic std::atomic<uint64_t> n_fo {0};\n"
    "\t\t\t\tconst uint64_t k = ++n_fo;\n"
    "\t\t\t\tif (k <= 16 || (k & (k - 1)) == 0)\n"
    "\t\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (c9, tag fo451o): buffer %d's owed marker cleared %.1f ms after its flip was owed, the label taken since the last clear (#%\" PRIu64 \")\\n\", b,\n"
    "\t\t\t\t\t             static_cast<double>(now - g_xq451_owed_t[b].load()) / 1e6, k);\n"
    "#endif\n"
    "\t\t\t} else if (now - g_xq451_owed_t[b].load() >= 2'000'000'000ull) {\n"
    "\t\t\t\tg_xq451_owed[b]--;\n")
open(out, "wb").write(t.encode())
print("fc451: 3 replacements")
