# BC5 exp 0451 (tags fb451, pc451): u67's unit part, src/libs/bc5LleAgc.cpp (after mkcf451m.py, mkps451h.py and
# dd451/apply_wl451.py); needs mkxg451v.py (videoOut.cpp) and mkfb451b.py (backend).
# usage: python3 -I mkfb451m.py <bc5LleAgc.cpp> <out>
#
# (b) fb451, BC5_0451_FLIP_CYCLE_BREAK=1 (lean too; off unless "1"): a run-time situation handler for the done-time
#     clear (BC5_0451_CLEAR_AT_FLIP=2). bc5-flipdone waits for the buffer's flip to be done in 10-ms slices. Once it has
#     waited 50 ms, it asks the backend (bc5_fb451_held, from pm451's GPU marks) whether a gfx job older than 50 ms is
#     held right now at a memory wait on this buffer's flip label. If so, the u66a cycle has formed (the job waits for
#     the label, the label for the flip's completion, the completion for work queued behind the job), and the label
#     is cleared at once, with a line (the first 16, then each power of two) naming the job, piece and wait. Triggered
#     by run-time state only, never by a title. Without pm451's marks the handler cannot see the CP: it says so once
#     and the wait goes on as in u66. Cost: a frame the title may draw into before the presenter has read it.
# (c) pc451, BC5_0451_COPY_LIST=1 (normal only; needs BC5_0451_ME_WHERE=1): in wg451's record, the presenter's flips not
#     yet complete (videoOut, bc5_pc451_vo) and BC5's last gfx jobs (backend, bc5_pc451_gfx) on one clock.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("void Bc5VideoOutWaitFlipCompleted(int handle, int index); // exp 0451 (tag cf451m): defined in videoOut.cpp (mkcf451v.py)\n",
    "void Bc5VideoOutWaitFlipCompleted(int handle, int index); // exp 0451 (tag cf451m): defined in videoOut.cpp (mkcf451v.py)\n"
    "bool Bc5VideoOutWaitFlipCompletedFor(int handle, int index, int64_t ns); // exp 0451 (tag fb451): defined in videoOut.cpp (mkxg451v.py)\n")

sub("static std::atomic<uint64_t> g_cf451_n {0}, g_cf451_done_n {0};\n",
    "static std::atomic<uint64_t> g_cf451_n {0}, g_cf451_done_n {0};\n"
    "extern \"C\" __attribute__((weak)) int bc5_fb451_held(uint64_t label, uint64_t min_age_ns, char* why, size_t whyn); // exp 0451 (tag fb451): direct.cpp (mkfb451b.py)\n"
    "static int fb451_ms() { // exp 0451 (tag fb451): BC5_0451_FLIP_CYCLE_BREAK, see mkfb451m.py; the bound in ms, 0 off\n"
    "\tstatic const int v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_FLIP_CYCLE_BREAK\");\n"
    "\t\tconst int   m = e != nullptr && e[0] == '1' && e[1] == 0 ? 50 : 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag fb451): BC5_0451_FLIP_CYCLE_BREAK=%d (a done-time clear that waits %d ms while a gfx job is held at that buffer's flip-label wait is done at once)\\n\", m != 0 ? 1 : 0, m);\n"
    "\t\treturn m;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "static std::atomic<uint64_t> g_fb451_n {0}, g_fb451_long {0};\n"
    "static void fb451_wait(int h, int i) { // exp 0451 (tag fb451)\n"
    "\tconst auto t0        = std::chrono::steady_clock::now();\n"
    "\tbool       told_long = false;\n"
    "\tfor (;;) {\n"
    "\t\tif (VideoOut::Bc5VideoOutWaitFlipCompletedFor(h, i, 10'000'000)) return;\n"
    "\t\tconst long long ms = static_cast<long long>(std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - t0).count());\n"
    "\t\tif (ms < fb451_ms()) continue;\n"
    "\t\tchar      why[640] = \"\";\n"
    "\t\tconst int held     = bc5_fb451_held != nullptr ? bc5_fb451_held(reinterpret_cast<uint64_t>(&g_labels[i]), static_cast<uint64_t>(fb451_ms()) * 1000000ull, why, sizeof why) : -2;\n"
    "\t\tif (held == 1) {\n"
    "\t\t\tconst uint64_t k = ++g_fb451_n;\n"
    "\t\t\tif (k <= 16 || (k & (k - 1)) == 0)\n"
    "\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag fb451): buffer %d's done-time clear waited %lld ms while %s: the label is cleared now (#%\" PRIu64 \")\\n\", i, ms, why, k);\n"
    "\t\t\treturn;\n"
    "\t\t}\n"
    "\t\tif (held == -1 || held == -2) {\n"
    "\t\t\tstatic std::atomic<bool> said {false};\n"
    "\t\t\tif (!said.exchange(true))\n"
    "\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag fb451): cannot see the CP (%s): done-time waits go on unbroken\\n\", held == -1 ? \"no pm451 marks: BC5_0451_PIECE_MARK=1 and BC5_0451_REWIND_CONT=1 needed\" : \"no backend part\");\n"
    "\t\t}\n"
    "\t\tif (!told_long && ms >= 500) {\n"
    "\t\t\ttold_long        = true;\n"
    "\t\t\tconst uint64_t k = ++g_fb451_long;\n"
    "\t\t\tif (k <= 16 || (k & (k - 1)) == 0)\n"
    "\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag fb451): buffer %d's done-time clear waits 500 ms or more and no gfx job is seen held at its label (last answer %d) (#%\" PRIu64 \")\\n\", i, held, k);\n"
    "\t\t}\n"
    "\t}\n"
    "}\n")

sub("\t\t\t\t\t\t\t\tVideoOut::Bc5VideoOutWaitFlipCompleted(it.first, it.second);\n"
    "\t\t\t\t\t\t\t\tBc5Gc::Direct::g_cf451_done_n++;\n",
    "\t\t\t\t\t\t\t\tif (Bc5Gc::Direct::fb451_ms() != 0) Bc5Gc::Direct::fb451_wait(it.first, it.second); // exp 0451 (tag fb451): the bounded wait with the cycle check\n"
    "\t\t\t\t\t\t\t\telse VideoOut::Bc5VideoOutWaitFlipCompleted(it.first, it.second);\n"
    "\t\t\t\t\t\t\t\tBc5Gc::Direct::g_cf451_done_n++;\n")

sub("\t\t\tif (cf451_done()) std::fprintf(stderr, \"[bc5] exp 0451 (tag cf451m): labels cleared once the presenter's copy completed (done-time): %\" PRIu64 \"\\n\", g_cf451_done_n.load());\n",
    "\t\t\tif (cf451_done()) std::fprintf(stderr, \"[bc5] exp 0451 (tag cf451m): labels cleared once the presenter's copy completed (done-time): %\" PRIu64 \"\\n\", g_cf451_done_n.load());\n"
    "\t\t\tif (cf451_done() && fb451_ms() != 0)\n"
    "\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag fb451): done-time clears broken at a held gfx job: %\" PRIu64 \"; waits of 500 ms or more with no held job seen: %\" PRIu64 \"\\n\", g_fb451_n.load(), g_fb451_long.load());\n")

sub("extern \"C\" __attribute__((weak)) void bc5_wg451_hooks(FILE* f);\n",
    "extern \"C\" __attribute__((weak)) void bc5_wg451_hooks(FILE* f);\n"
    "extern \"C\" __attribute__((weak)) void bc5_pc451_vo(FILE* f);  // exp 0451 (tag pc451): videoOut.cpp (mkxg451v.py)\n"
    "extern \"C\" __attribute__((weak)) void bc5_pc451_gfx(FILE* f); // exp 0451 (tag pc451): direct.cpp (mkfb451b.py)\n")

sub("\tif (bc5_wg451_hooks != nullptr) bc5_wg451_hooks(f);\n",
    "\tif (bc5_wg451_hooks != nullptr) bc5_wg451_hooks(f);\n"
    "\tif (const char* pe = std::getenv(\"BC5_0451_COPY_LIST\"); pe != nullptr && pe[0] == '1' && pe[1] == 0) { // exp 0451 (tag pc451): see mkfb451m.py\n"
    "\t\tif (bc5_pc451_vo != nullptr) bc5_pc451_vo(f);\n"
    "\t\telse std::fprintf(f, \"pc451: no videoOut part\\n\");\n"
    "\t\tif (bc5_pc451_gfx != nullptr) bc5_pc451_gfx(f);\n"
    "\t\telse std::fprintf(f, \"pc451: no backend part\\n\");\n"
    "\t}\n")

open(out, "wb").write(t.encode("utf-8"))
print("fb451m: BC5_0451_FLIP_CYCLE_BREAK (the done-time clear's cycle handler) and BC5_0451_COPY_LIST (pc451 at wg451's record)")
