# BC5 exp 0451 (u83, tag pw451): the backend part, direct.cpp after mkbv451b.py. BC5_0451_CP_WHERE=1 (catcher, off in code).
# usage: python3 -I mkpw451b.py <direct.cpp after mkbv451b.py> <out>
#
# Why (u82b, 2026-12-09): the gpu-watch quick dump at the kernel's first line held CP_IB1_BASE = a piece of the hung gfx
# job in the title's own memory (run in place), CP_IB1_BUFSZ 0. wg451's record walks an IB1 only when it is a BC5 slot or
# an rc451 pool buffer, so that case was named and not walked, and nothing showed the words the CP stood on.
#   - At each gfx submit, the words of every in-place piece as submitted (at most 4096 dwords a piece, 64 Ki dwords a job),
#     kept with wg451's slot layout.
#   - bc5_wg451_where: when CP_IB1 is the title's memory and starts a piece of a kept job, that piece walked (wg451's walk:
#     waits with their values now, IBs followed), then the 16 dwords around its first memory wait not met now (or its last
#     16 when every wait is met) as memory holds them now and as submitted (the snapshot; BC5's copy for a copied piece).
#   - ic451: a NOP-ed chain's target listed (its RELEASE_MEM, memory WAIT_REG_MEM, WRITE_DATA, IB and REWIND packets): in
#     u77a, u79d, u80b and u82b one chain that is not a REWIND tail was NOP-ed one to three gfx jobs before the hung one.
# Packet fields as gp451 reads them (Mesa src/amd/common/sid.h): WAIT_REG_MEM function 2:0 and MEM_SPACE bit 4 in dword 1,
# address 2-3, reference 4, mask 5; RELEASE_MEM DATA_SEL 31:29 of dword 2, address 3-4, data 5; WRITE_DATA DST_SEL 11:8,
# address 2-3; REWIND (0x59) VALID dword 1 bit 31 (HANDOFF F958). Functions 0-6: always, <, <=, ==, !=, >=, >.
# TODO(verify): whether the CP masks the reference as well as the value (the compare here masks both).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once (%d): %s" % (t.count(old), old[:90])
    t = t.replace(old, new)


# 1. the in-place pieces' words as submitted
sub("struct Pc { const std::uint32_t *src = nullptr; std::size_t n = 0, out_n = 0, off = 0; bool inplace = false; std::uint64_t sum = 0; }; // sum: exp 0451 (tag cs451)\n",
    "struct Pc { const std::uint32_t *src = nullptr; std::size_t n = 0, out_n = 0, off = 0; bool inplace = false; std::uint64_t sum = 0; std::vector<std::uint32_t> snap = {}; }; // sum: exp 0451 (tag cs451); snap: pw451 (u83)\n")

PW = r"""} // namespace wg451

// exp 0451 (u83, tag pw451): see mkpw451b.py
namespace pw451 {
inline bool on() {
    static const bool b = gp451::said("pw451", gp451::env1("BC5_0451_CP_WHERE"),
                                      "BC5_0451_CP_WHERE=1 (an IB1 in the title's memory walked, 16 dwords around its first unmet wait now and as submitted; a NOP-ed chain's target listed)");
    return b;
}
// a memory WAIT_REG_MEM at p: 1 met now, 0 not met (or its address unreadable), -1 not such a wait
inline int met_now(const std::uint32_t *p, std::size_t left, std::uint64_t *a, std::uint32_t *ref, std::uint32_t *fn, std::uint32_t *val) {
    const std::uint32_t h = p[0];
    if ((h >> 30) != 3u || ((h >> 8) & 0xffu) != 0x3cu || gp451::plen(h) < 7 || left < 7 || ((p[1] >> 4) & 1u) == 0) return -1;
    *a = gp451::a64(p[2], p[3]), *ref = p[4], *fn = p[1] & 7u, *val = 0;
    if (!gp451::read_safe(*a, val, 4)) return 0;
    const std::uint32_t m = p[5], v = *val & m, r = *ref & m;
    switch (*fn) {
    case 0: return 1;
    case 1: return v < r ? 1 : 0;
    case 2: return v <= r ? 1 : 0;
    case 3: return v == r ? 1 : 0;
    case 4: return v != r ? 1 : 0;
    case 5: return v >= r ? 1 : 0;
    case 6: return v > r ? 1 : 0;
    default: return 0;
    }
}
inline void words(FILE *f, const char *what, const std::uint32_t *w, std::size_t b, std::size_t e, const std::uint32_t *other) {
    std::fprintf(f, "  %-13s +%zu:", what, b);
    for (std::size_t i = b; i < e; ++i) std::fprintf(f, " %08x%s", w[i], other != nullptr && other[i] != w[i] ? "*" : "");
    std::fputc('\n', f);
}
// under wg451::g_mu: CP_IB1 in the title's memory
inline void guest_ib1(FILE *f, std::uint64_t ib1, std::uint32_t left, wg451::St &st) {
    const wg451::Slot *S = nullptr;
    int sl = -1;
    std::size_t k = 0;
    for (const auto &[i, s] : wg451::g_slot)
        for (std::size_t j = 0; j < s.pcs.size(); ++j)
            if (reinterpret_cast<std::uint64_t>(s.pcs[j].src) == ib1 && (S == nullptr || s.t_ns > S->t_ns)) S = &s, sl = i, k = j;
    if (S == nullptr) {
        std::fprintf(f, "=== pw451: CP_IB1 0x%llx starts no piece of a kept job: not walked\n", static_cast<unsigned long long>(ib1));
        return;
    }
    const wg451::Pc &P = S->pcs[k];
    std::fprintf(f, "=== pw451: CP_IB1 is piece %zu of %zu of slot %d's job gp #%llu (ring %d, kernel seq %llu, submitted %.1f ms ago): the title's memory, %zu dwords, %s; BUFSZ %u left to fetch\n", k,
                 S->pcs.size(), sl, static_cast<unsigned long long>(S->gp), S->ring, static_cast<unsigned long long>(S->seq), static_cast<double>(pi451::now_ns() - S->t_ns) / 1e6, P.n,
                 P.inplace ? "run in place" : "copied by BC5 (the CP should be in the copy)", left);
    if (P.n == 0 || P.n > 65536) return;
    wg451::walk(f, ib1, P.n, 0, st);
    std::vector<std::uint32_t> now(P.n);
    if (!gp451::read_safe(ib1, now.data(), P.n * 4)) {
        std::fprintf(f, "  pw451: the piece is not readable now\n");
        return;
    }
    std::size_t at = P.n;
    std::uint64_t a = 0;
    std::uint32_t ref = 0, fn = 0, val = 0;
    for (std::size_t i = 0; i < P.n; i += gp451::plen(now[i]))
        if (met_now(&now[i], P.n - i, &a, &ref, &fn, &val) == 0) {
            at = i;
            break;
        }
    const std::size_t c = at < P.n ? at : (P.n > 10 ? P.n - 10 : 0), b = c >= 6 ? c - 6 : 0, e = std::min(P.n, b + 16);
    if (at < P.n)
        std::fprintf(f, "  pw451: the piece's first memory wait not met now at +%zu: 0x%llx fn %u ref 0x%x, value now 0x%x; 16 dwords around it (* differs from the other line)\n", at,
                     static_cast<unsigned long long>(a), fn, ref, val);
    else
        std::fprintf(f, "  pw451: every memory wait of the piece is met now; its last 16 dwords (* differs from the other line)\n");
    const std::uint32_t *then = nullptr;
    const char *tw = "";
    if (P.inplace && P.snap.size() == P.n) then = P.snap.data(), tw = "as submitted:";
    else if (!P.inplace && S->cpu != nullptr) then = S->cpu + P.off, tw = "BC5's copy:";
    words(f, "now:", now.data(), b, e, then);
    if (then != nullptr) words(f, tw, then, b, e, now.data());
    else std::fprintf(f, "  %-13s (no snapshot: over the cap or not gfx)\n", "as submitted:");
}
// ic451: what a NOP-ed chain would have run
inline void list_target(std::uint64_t a, std::size_t n) {
    static std::atomic<int> budget{64};
    if (budget.fetch_sub(1) <= 0) return;
    n = std::min<std::size_t>(n, 4096);
    std::vector<std::uint32_t> v(n);
    if (n == 0 || !gp451::read_safe(a, v.data(), n * 4)) {
        std::fprintf(stderr, "[bc5] exp 0451 (u83, tag pw451): the NOP-ed chain's target 0x%llx (%zu dwords): not readable\n", static_cast<unsigned long long>(a), n);
        return;
    }
    std::string s;
    int lines = 0;
    for (std::size_t i = 0; i < n && lines < 24; i += gp451::plen(v[i])) {
        const std::uint32_t h = v[i], op = (h >> 8) & 0xffu;
        const std::size_t L = gp451::plen(h);
        if ((h >> 30) != 3u || i + L > n) continue;
        char b[200] = "";
        if (op == 0x49u && L >= 7)
            std::snprintf(b, sizeof b, "+%zu RELEASE_MEM 0x%llx = 0x%x (DATA_SEL %u)", i, static_cast<unsigned long long>(gp451::a64(v[i + 3], v[i + 4])), v[i + 5], v[i + 2] >> 29);
        else if (op == 0x3cu && L >= 7 && ((v[i + 1] >> 4) & 1u) != 0)
            std::snprintf(b, sizeof b, "+%zu WAIT_REG_MEM 0x%llx fn %u ref 0x%x", i, static_cast<unsigned long long>(gp451::a64(v[i + 2], v[i + 3])), v[i + 1] & 7u, v[i + 4]);
        else if (op == 0x37u && L >= 5)
            std::snprintf(b, sizeof b, "+%zu WRITE_DATA (DST_SEL %u) 0x%llx = 0x%x", i, (v[i + 1] >> 8) & 0xfu, static_cast<unsigned long long>(gp451::a64(v[i + 2], v[i + 3])), v[i + 4]);
        else if ((op == 0x3fu || op == 0x33u) && L >= 4)
            std::snprintf(b, sizeof b, "+%zu %s 0x%llx, %u dwords", i, op == 0x33u ? "INDIRECT_BUFFER_CNST" : "INDIRECT_BUFFER", static_cast<unsigned long long>(gp451::a64(v[i + 1], v[i + 2])), v[i + 3] & 0xfffffu);
        else if (op == 0x59u && L >= 2)
            std::snprintf(b, sizeof b, "+%zu REWIND VALID %u", i, v[i + 1] >> 31);
        else
            continue;
        s += "; ";
        s += b;
        ++lines;
    }
    std::fprintf(stderr, "[bc5] exp 0451 (u83, tag pw451): the NOP-ed chain's target 0x%llx (%zu dwords) holds: %s\n", static_cast<unsigned long long>(a), n,
                 s.empty() ? "no release, memory wait, write, IB or REWIND" : s.c_str() + 2);
}
} // namespace pw451
"""
sub("} // namespace wg451\n", PW)

# 2. the snapshot at the submit
sub("        wg451::at_submit(static_cast<int>(cur), ws);\n",
    "        if (pw451::on() && !comp) { // exp 0451 (u83, tag pw451): the in-place pieces as submitted (gfx; 4096 dwords a piece, 64 Ki a job)\n"
    "            std::size_t tot = 0;\n"
    "            for (auto &p : ws.pcs)\n"
    "                if (p.inplace && p.src != nullptr && p.n <= 4096 && tot + p.n <= 65536) p.snap.assign(p.src, p.src + p.n), tot += p.n;\n"
    "        }\n"
    "        wg451::at_submit(static_cast<int>(cur), ws);\n")

# 3. ic451: the NOP-ed chain's target
sub("                                     a == 0 || n == 0 ? \"a zero address or size\" : !gm ? \"the GPU-mapped ranges refuse it\" : \"mapped: a depth or cap limit, or not collected\");\n",
    "                                     a == 0 || n == 0 ? \"a zero address or size\" : !gm ? \"the GPU-mapped ranges refuse it\" : \"mapped: a depth or cap limit, or not collected\");\n"
    "                        if (pw451::on() && hr && ib_chain::is_chain(d[i + 3])) pw451::list_target(a, n); // exp 0451 (u83, tag pw451)\n")

# 4. wg451's record: an IB1 in the title's memory
sub("    if (n != 0) {\n        std::fprintf(f, \"=== the IB1 (%zu dwords) as BC5 sent it, IBs followed; waits with their values now\\n\", n);\n",
    "    if (n == 0 && s1 < 0 && b1 < 0 && bc5::direct::pw451::on()) bc5::direct::pw451::guest_ib1(f, ib1, ib1_dw, st); // exp 0451 (u83, tag pw451)\n"
    "    if (n != 0) {\n        std::fprintf(f, \"=== the IB1 (%zu dwords) as BC5 sent it, IBs followed; waits with their values now\\n\", n);\n")

open(out, "wb").write(t.encode("utf-8"))
print("pw451b: an IB1 in the title's memory walked, 16 dwords now and as submitted; a NOP-ed chain's target listed (BC5_0451_CP_WHERE)")
