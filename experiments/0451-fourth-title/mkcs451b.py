# BC5 exp 0451 (tag cs451): u66's catcher, backend src/bc5/direct.cpp (after the u65 list; needs wg451, BC5_0451_ME_WHERE=1).
# usage: python3 -I mkcs451b.py <direct.cpp> <out>
#
# Why (the 0x11 alias lead, 2026-12-08): co451's in-place decode at the record read the title's words as they are
# NOW. An in-place piece runs from the title's own memory, so if the title rewrote that memory while the GPU still had
# the job in flight, the CP ran (or will run) other words than BC5 checked at submit. Whether that happens is the
# question behind u66 (2) and (3).
#
# cs451, BC5_0451_INPLACE_SUM=1 (off unless set): at wg451's at_submit every in-place piece gets an FNV-1a sum of its
#   dwords. At the record (bc5_wg451_where, under wg451's lock) every kept slot's in-place pieces are summed again;
#   each changed piece gets one line: the slot, the job (gp #, kernel seq, ring, gfx or compute, age), the piece
#   (index, dwords; its address stays in the log on the box), and the job's fence state at that moment (passed, in
#   flight, not sent, no fence). A summary line counts the pieces changed in flight, changed after their fence (the
#   title's normal reuse) and unchanged.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("struct Pc { const std::uint32_t *src = nullptr; std::size_t n = 0, out_n = 0, off = 0; bool inplace = false; };\n",
    "struct Pc { const std::uint32_t *src = nullptr; std::size_t n = 0, out_n = 0, off = 0; bool inplace = false; std::uint64_t sum = 0; }; // sum: exp 0451 (tag cs451)\n")

sub("inline std::atomic<bool> g_fired {false};\ninline void fire(const char *why) {\n",
    "// exp 0451 (tag cs451): see mkcs451b.py\n"
    "inline bool cs451_on() {\n"
    "    static const bool b = gp451::said(\"cs451\", gp451::env1(\"BC5_0451_INPLACE_SUM\"),\n"
    "                                      \"BC5_0451_INPLACE_SUM=1 (each in-place piece summed at submit; at the record, the pieces whose words changed, with the job and its fence state)\");\n"
    "    return b;\n"
    "}\n"
    "inline std::uint64_t cs451_sum(const std::uint32_t *p, std::size_t n) {\n"
    "    std::uint64_t h = 1469598103934665603ull;\n"
    "    for (std::size_t i = 0; i < n; ++i) h = (h ^ p[i]) * 1099511628211ull;\n"
    "    return h;\n"
    "}\n"
    "inline void cs451_report(FILE *f) { // under g_mu\n"
    "    const std::uint64_t now = pi451::now_ns();\n"
    "    std::size_t slots = 0, in_flight = 0, after = 0, same = 0, unknown = 0;\n"
    "    for (const auto &[k, s] : g_slot) {\n"
    "        bool any = false;\n"
    "        for (const Pc &p : s.pcs) any = any || (p.inplace && p.src != nullptr);\n"
    "        if (!any) continue;\n"
    "        slots++;\n"
    "        const char *fs = \"no fence kept\";\n"
    "        int state = 0; // 0 unknown, 1 passed, 2 in flight\n"
    "        if (!s.sent) fs = \"not sent\";\n"
    "        else if (s.fence.context != nullptr) {\n"
    "            std::uint32_t expired = 0;\n"
    "            amdgpu_cs_fence fe = s.fence;\n"
    "            const int rc = amdgpu_cs_query_fence_status(&fe, 0, 0, &expired);\n"
    "            if (rc != 0) fs = \"fence query failed\";\n"
    "            else if (expired != 0) fs = \"passed\", state = 1;\n"
    "            else fs = \"IN FLIGHT\", state = 2;\n"
    "        }\n"
    "        for (std::size_t i = 0; i < s.pcs.size(); ++i) {\n"
    "            const Pc &p = s.pcs[i];\n"
    "            if (!p.inplace || p.src == nullptr) continue;\n"
    "            const std::uint64_t h = cs451_sum(p.src, p.n);\n"
    "            if (h == p.sum) { same++; continue; }\n"
    "            if (state == 2) in_flight++;\n"
    "            else if (state == 1) after++;\n"
    "            else unknown++;\n"
    "            std::fprintf(f, \"cs451: slot %d, %s job gp #%llu (kernel seq %llu, ring %d, submitted %.1f ms ago), fence %s: in-place piece %zu (%zu dwords at 0x%llx) CHANGED since submit (sum %016llx, now %016llx)\\n\", k,\n"
    "                         s.comp ? \"compute\" : \"gfx\", static_cast<unsigned long long>(s.gp), static_cast<unsigned long long>(s.seq), s.ring, static_cast<double>(now - s.t_ns) / 1e6, fs, i, p.n,\n"
    "                         static_cast<unsigned long long>(reinterpret_cast<std::uint64_t>(p.src)), static_cast<unsigned long long>(p.sum), static_cast<unsigned long long>(h));\n"
    "        }\n"
    "    }\n"
    "    std::fprintf(f, \"cs451: %zu kept slots with in-place pieces; pieces changed while their job was IN FLIGHT %zu, changed after the fence passed (reuse) %zu, changed with the fence state unknown %zu, unchanged %zu\\n\",\n"
    "                 slots, in_flight, after, unknown, same);\n"
    "}\n"
    "inline std::atomic<bool> g_fired {false};\ninline void fire(const char *why) {\n")

sub("        wg451::at_submit(static_cast<int>(cur), ws);\n",
    "        if (wg451::cs451_on()) // exp 0451 (tag cs451): the in-place pieces' sums, before the job goes to the kernel\n"
    "            for (auto &p : ws.pcs)\n"
    "                if (p.inplace && p.src != nullptr) p.sum = wg451::cs451_sum(p.src, p.n);\n"
    "        wg451::at_submit(static_cast<int>(cur), ws);\n")

sub("    std::fprintf(f, \"CP_IB1_BASE 0x%llx (BUFSZ %u dwords left to fetch): %s\\nCP_IB2_BASE 0x%llx (BUFSZ %u): %s\\n\", static_cast<unsigned long long>(ib1), ib1_dw, n1,\n"
    "                 static_cast<unsigned long long>(ib2), ib2_dw, n2);\n",
    "    std::fprintf(f, \"CP_IB1_BASE 0x%llx (BUFSZ %u dwords left to fetch): %s\\nCP_IB2_BASE 0x%llx (BUFSZ %u): %s\\n\", static_cast<unsigned long long>(ib1), ib1_dw, n1,\n"
    "                 static_cast<unsigned long long>(ib2), ib2_dw, n2);\n"
    "    if (w::cs451_on()) w::cs451_report(f); // exp 0451 (tag cs451)\n")

open(out, "wb").write(t.encode("utf-8"))
print("cs451b: in-place pieces summed at submit, compared at the record (BC5_0451_INPLACE_SUM)")
