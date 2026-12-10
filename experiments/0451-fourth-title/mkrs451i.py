# BC5 exp 0451 (u80, tag rs454 value 2): src/libs/bc5LleAgc.cpp, after mkrs451h.py.
# usage: python3 -I mkrs451i.py <bc5LleAgc.cpp> <out>
#
# BC5_0454_REPLAY_SUBMITTED_WORDS=2 (value 1 unchanged: the second title's fix). With 2 the replay reads packet
# boundaries and headers from the job's submitted words as with 1, and RELEASE_MEM / EOP / label writes are performed
# from the copy as with 1. A WRITE_DATA (0x37) or COPY_DATA (0x40) payload is read LIVE from guest memory when the
# guest's header and destination words at that place still equal the copied ones (the same packet, patched late by the
# title, which the console's CP reads at execute time), and from the copy otherwise (the buffer was reused).
# Why: u79b (value 1) passed u77a's/u79d's compute stop and died on shader page faults at garbage bases
# (0x...95/75/55 high words); about 14 % of replayed packets differ from the copy, so payloads the title patches
# after the submit are replayed stale.
# Catcher (normal; counts in lean too): per kind (dcb/acb) and op, live/copy choices; the first 16 (then powers of two)
# packets whose live payload differs from the copy, with the destination and the first two differing dwords.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")
T = "\t"


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


# 1. the word takes 1 or 2; rs454_on() stays "any value"
sub("static bool rs454_on() {\n"
    + T + "static const bool v = [] {\n"
    + T + T + "const char* e = std::getenv(\"BC5_0454_REPLAY_SUBMITTED_WORDS\");\n"
    + T + T + "const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n",
    "static int rs454_mode() { // exp 0451 (u80): 0 off, 1 exp 0454's rule, 2 WRITE_DATA/COPY_DATA payloads live when the packet is unchanged\n"
    + T + "static const int v = [] {\n"
    + T + T + "const char* e = std::getenv(\"BC5_0454_REPLAY_SUBMITTED_WORDS\");\n"
    + T + T + "const int   m = e != nullptr && (e[0] == '1' || e[0] == '2') && e[1] == 0 ? e[0] - '0' : 0;\n"
    + T + T + "std::fprintf(stderr, \"[bc5] exp 0451 (tag rs454): BC5_0454_REPLAY_SUBMITTED_WORDS mode %d (2: WRITE_DATA and COPY_DATA payloads read live when the guest's header and destination still equal the job's words)\\n\", m);\n"
    + T + T + "return m;\n"
    + T + "}();\n"
    + T + "return v;\n"
    "}\n"
    "static bool rs454_on() {\n"
    + T + "static const bool v = [] {\n"
    + T + T + "const bool  b = rs454_mode() != 0;\n")

# 2. the payload choice, after rs454_live
sub("// exp 0451 (u79, tag rs454): with rs454 on, an INDIRECT_BUFFER/CHAIN is followed only if it is a written link",
    "// exp 0451 (u80, tag rs454 mode 2): `w` is the copy's packet (from rs454_words/rs454_live), `pkt` the guest's.\n"
    "static std::atomic<uint64_t> g_rs454_pl[2][2][2] {}; // [dcb 0 / acb 1][WRITE_DATA 0 / COPY_DATA 1][copy 0 / live 1]\n"
    "static std::atomic<uint64_t> g_rs454_pl_diff {0};\n"
    "static const uint32_t* rs454_payload(const uint32_t* w, const uint32_t* pkt) {\n"
    + T + "if (rs454_mode() != 2 || w == pkt || w == t_rs454_live) return w;\n"
    + T + "const uint32_t h = w[0];\n"
    + T + "if ((h >> 30u) != 3) return w;\n"
    + T + "const uint32_t op = (h >> 8u) & 0xffu;\n"
    + T + "if (op != 0x37u && op != 0x40u) return w;\n"
    + T + "const uint32_t c = (h >> 16u) & 0x3fffu, len = c == 0x3fffu ? 1 : c + 2;\n"
    + T + "const uint32_t d = op == 0x37u ? 2u : 4u; // destination words: WRITE_DATA dw 2-3, COPY_DATA dw 4-5\n"
    + T + "if (len < d + 2) return w;\n"
    + T + "const volatile uint32_t* g = reinterpret_cast<const volatile uint32_t*>(pkt);\n"
    + T + "const bool same = g[0] == h && g[d] == w[d] && g[d + 1] == w[d + 1];\n"
    + T + "const int  ki   = t_cur_kind != nullptr && t_cur_kind[0] == 'a' ? 1 : 0;\n"
    + T + "g_rs454_pl[ki][op == 0x40u ? 1 : 0][same ? 1 : 0].fetch_add(1, std::memory_order_relaxed);\n"
    + T + "if (!same) return w;\n"
    + T + "uint32_t i0 = 0, i1 = 0, nd = 0;\n"
    + T + "for (uint32_t k = 1; k < len; k++) {\n"
    + T + T + "if (k == d || k == d + 1 || g[k] == w[k]) continue;\n"
    + T + T + "if (nd == 0) i0 = k; else if (nd == 1) i1 = k;\n"
    + T + T + "nd++;\n"
    + T + "}\n"
    + T + "if (nd != 0) {\n"
    + T + T + "const uint64_t n = g_rs454_pl_diff.fetch_add(1, std::memory_order_relaxed) + 1;\n"
    "#ifndef BC5_LEAN\n"
    + T + T + "if (n <= 16 || (n & (n - 1)) == 0)\n"
    + T + T + T + "std::fprintf(stderr, \"[bc5] exp 0451 (tag rs454): %llu live payloads differ from the job's words; this one %s %s, destination 0x%08x%08x, %u dwords differ: dw %u live 0x%08x copy 0x%08x, dw %u live 0x%08x copy 0x%08x (dcb write live/copy %llu/%llu, acb write %llu/%llu, dcb copy %llu/%llu, acb copy %llu/%llu)\\n\",\n"
    + T + T + T + "             static_cast<unsigned long long>(n), t_cur_kind != nullptr ? t_cur_kind : \"?\", op == 0x37u ? \"WRITE_DATA\" : \"COPY_DATA\", w[d + 1], w[d], nd,\n"
    + T + T + T + "             i0, g[i0], w[i0], i1, nd > 1 ? g[i1] : 0u, nd > 1 ? w[i1] : 0u,\n"
    + T + T + T + "             static_cast<unsigned long long>(g_rs454_pl[0][0][1].load()), static_cast<unsigned long long>(g_rs454_pl[0][0][0].load()),\n"
    + T + T + T + "             static_cast<unsigned long long>(g_rs454_pl[1][0][1].load()), static_cast<unsigned long long>(g_rs454_pl[1][0][0].load()),\n"
    + T + T + T + "             static_cast<unsigned long long>(g_rs454_pl[0][1][1].load()), static_cast<unsigned long long>(g_rs454_pl[0][1][0].load()),\n"
    + T + T + T + "             static_cast<unsigned long long>(g_rs454_pl[1][1][1].load()), static_cast<unsigned long long>(g_rs454_pl[1][1][0].load()));\n"
    "#else\n"
    + T + T + "(void)n; (void)i0; (void)i1;\n"
    "#endif\n"
    + T + "}\n"
    + T + "return pkt;\n"
    "}\n"
    "// exp 0451 (u79, tag rs454): with rs454 on, an INDIRECT_BUFFER/CHAIN is followed only if it is a written link")

# 3. execute(): the payload choice after the control-flow choice
sub("rs454_live(rs454_words(buf + i), buf + i); // exp 0454 (tag rs454)",
    "rs454_payload(rs454_live(rs454_words(buf + i), buf + i), buf + i); // exp 0454 (tag rs454)")

open(out, "wb").write(t.encode("utf-8"))
print("rs451i: rs454 mode 2 (WRITE_DATA/COPY_DATA payloads live when the packet is unchanged)")
