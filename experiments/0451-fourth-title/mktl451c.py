# BC5 exp 0451 (u87, tag tl451c): tl451's end-of-image check without the root, and the CE/DE counter census, backend
# direct.cpp (after mktl451b.py).
# usage: python3 -I mktl451c.py <direct.cpp after mktl451b.py> <out>
#
# Why (RUNS.md, u86):
#  - tl451 counted 236 "images cut with the stream going on", every printed one piece 0: the root, a host buffer the
#    unit reuses from submit to submit, so its live words belong to a later submit. The root is left out now.
#  - The 141.7-s stop showed CE flags (CP_STALLED_STAT1 ME_HAS_ACTIVE_CE/DE_BUFFER_FLAG, STAT3 CE_WAITING_ON_CE_BUFFER_FLAG).
#    They stand in every earlier stop record of this title and of exp 0443 ("the constant engine waiting for the draw
#    engine as usual"), and CP_STALLED_STAT2's ME_WAIT_ON_CE_COUNTER (bit 9, umr gc_10_1_0.reg) was 0. Still, BC5's
#    policy drops every CE opcode in a copy (0x80-0x88 are not in backend/policy/pm4-policy.tsv: default-op drop) while
#    in-place pieces and TAIL_FOLLOW's kept chains run them as written. The census says whether the title writes any.
# Catcher (BC5_0451_TAIL_JOB=1, into tj451's record): per gfx job, the CE/DE packets the title wrote in the image's
# pieces against those the GPU got (in place: as written; copied: the copy holds the same header at that dword), and
# those in the stream past the image at the stop record's walk. Opcodes (Mesa 0866ae7 src/amd/common/sid.h):
# 0x80 LOAD_CONST_RAM, 0x81 WRITE_CONST_RAM, 0x83 DUMP_CONST_RAM, 0x84 INCREMENT_CE_COUNTER, 0x85 INCREMENT_DE_COUNTER,
# 0x86 WAIT_ON_CE_COUNTER, 0x88 WAIT_ON_DE_COUNTER_DIFF, 0x33 INDIRECT_BUFFER_CONST.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once (%d): %s" % (t.count(old), old[:90])
    t = t.replace(old, new)


# --- the census helpers, in tl451
sub("inline void why(int w) { t_why[w]++; g_why[w]++; }\n",
    "inline void why(int w) { t_why[w]++; g_why[w]++; }\n"
    "// exp 0451 (u87, tag tl451c): CE/DE counter packets (Mesa 0866ae7 src/amd/common/sid.h)\n"
    "constexpr int kCeN = 8;\n"
    "inline const char *kCeName[kCeN] = {\"LOAD_CONST_RAM\", \"WRITE_CONST_RAM\", \"DUMP_CONST_RAM\", \"INCREMENT_CE_COUNTER\", \"INCREMENT_DE_COUNTER\", \"WAIT_ON_CE_COUNTER\",\n"
    "                                    \"WAIT_ON_DE_COUNTER_DIFF\", \"INDIRECT_BUFFER_CONST\"};\n"
    "inline int ce_idx(std::uint32_t h) {\n"
    "    if ((h >> 30) != 3) return -1;\n"
    "    switch ((h >> 8) & 0xff) {\n"
    "    case 0x80: return 0;\n"
    "    case 0x81: return 1;\n"
    "    case 0x83: return 2;\n"
    "    case 0x84: return 3;\n"
    "    case 0x85: return 4;\n"
    "    case 0x86: return 5;\n"
    "    case 0x88: return 6;\n"
    "    case 0x33: return 7;\n"
    "    default: return -1;\n"
    "    }\n"
    "}\n"
    "inline std::atomic<std::uint64_t> g_ce_t[kCeN] = {}, g_ce_s[kCeN] = {};\n")

# --- tj451's job: the counts
sub("    std::uint32_t cut = 0;          // exp 0451 (u86, tag tl451): pieces cut with the stream going on, at the fence\n",
    "    std::uint32_t cut = 0;          // exp 0451 (u86, tag tl451): pieces cut with the stream going on, at the fence\n"
    "    std::uint32_t ce_t[tl451::kCeN] = {}, ce_s[tl451::kCeN] = {}; // exp 0451 (u87, tag tl451c): CE/DE packets the title wrote / the GPU got\n")
sub("        for (std::size_t i = 0; i < p.n;) {\n            const std::uint32_t h = w[i];\n            const std::size_t len = plen(h);\n            if (i + len > p.n) break;\n            if ((h >> 30) == 3 && ((h >> 8) & 0xff) == 0x59 && len >= 2 && j.rw.size() < kRw) {\n",
    "        for (std::size_t i = 0; i < p.n;) {\n            const std::uint32_t h = w[i];\n            const std::size_t len = plen(h);\n            if (i + len > p.n) break;\n"
    "            if (const int ce = tl451::ce_idx(h); ce >= 0) { // exp 0451 (u87, tag tl451c)\n"
    "                j.ce_t[ce]++, tl451::g_ce_t[ce]++;\n"
    "                if (p.inplace || (p.copy != nullptr && i < p.copy_n && p.copy[i] == h)) j.ce_s[ce]++, tl451::g_ce_s[ce]++;\n"
    "            }\n"
    "            if ((h >> 30) == 3 && ((h >> 8) & 0xff) == 0x59 && len >= 2 && j.rw.size() < kRw) {\n")

# --- the walk past the image: CE/DE packets there
sub("    std::size_t segs = 0, lines = 0, dw = 0, past_w = 0;\n",
    "    std::size_t segs = 0, lines = 0, dw = 0, past_w = 0;\n"
    "    std::uint32_t ce_past[tl451::kCeN] = {}; // exp 0451 (u87, tag tl451c)\n")
sub("            if (!in && label_write(d, i, len, a, v, wop) && c.lines < 256) {\n",
    "            if (const int ce = tl451::ce_idx(h); ce >= 0 && !in) c.ce_past[ce]++; // exp 0451 (u87, tag tl451c)\n"
    "            if (!in && label_write(d, i, len, a, v, wop) && c.lines < 256) {\n")
sub("        std::fprintf(f, \"  %zu segments walked, %zu label writes past the image%s\\n\", c.segs, c.past_w, c.cut_said ? \"\" : \"; the image holds the whole stream\");\n",
    "        std::fprintf(f, \"  %zu segments walked, %zu label writes past the image%s\\n\", c.segs, c.past_w, c.cut_said ? \"\" : \"; the image holds the whole stream\");\n"
    "        { // exp 0451 (u87, tag tl451c)\n"
    "            std::string ce;\n"
    "            char b[96];\n"
    "            for (int q = 0; q < tl451::kCeN; ++q)\n"
    "                if (j.ce_t[q] != 0 || c.ce_past[q] != 0) { std::snprintf(b, sizeof b, \" %s %u/%u/%u;\", tl451::kCeName[q], j.ce_t[q], j.ce_s[q], c.ce_past[q]); ce += b; }\n"
    "            std::fprintf(f, \"  CE/DE packets (title in the image / the GPU got / past the image):%s\\n\", ce.empty() ? \" none\" : ce.c_str());\n"
    "        }\n")
# the run's totals in the file and on stderr
sub("    std::fprintf(f, \"=== tl451: images cut with the stream going on:",
    "    { // exp 0451 (u87, tag tl451c)\n"
    "        std::string ce;\n"
    "        char b[96];\n"
    "        for (int q = 0; q < tl451::kCeN; ++q) { std::snprintf(b, sizeof b, \" %s %llu/%llu;\", tl451::kCeName[q], static_cast<unsigned long long>(tl451::g_ce_t[q].load()), static_cast<unsigned long long>(tl451::g_ce_s[q].load())); ce += b; }\n"
    "        std::fprintf(f, \"=== tl451c: CE/DE packets in gfx images over the run (title / the GPU got):%s\\n\", ce.c_str());\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (u87, tag tl451c): %s: CE/DE packets in gfx images over the run (title / the GPU got):%s\\n\", why, ce.c_str());\n"
    "    }\n"
    "    std::fprintf(f, \"=== tl451: images cut with the stream going on:")

# --- the end-of-image check leaves the root out (u86's false positive)
sub("        if (p.how != 'C' || p.n == 0 || p.n > 0xfffffu || p.cut != p.n) continue;\n",
    "        if (k == 0 || p.how != 'C' || p.n == 0 || p.n > 0xfffffu || p.cut != p.n) continue; // u87: k 0 is the root, a host buffer the unit reuses\n")

open(out, "wb").write(t.encode("utf-8"))
