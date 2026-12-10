# BC5 exp 0451 (u94, tag vn451): at a stall, the title's in-place REWINDs and their chains in the CPU view; backend
# direct.cpp (after mknw451b.py). The unit part is mkvn451h.py. Catcher, normal only; it rides on sw451's stall line
# (BC5_0451_STALL_CATCH=1) and has no word of its own.
# usage: python3 -I mkvn451b.py <direct.cpp after mknw451b.py> <out>
#
# Why (RUNS.md, "u93"): at every gfx stop since u90 the CP's IB1 lies in the title's slot-ring piece (0x104b340100,
# 0x104c340100, ...), the pipeline is clean, and in several dumps the PFP waits on buffer data. pv451 showed REWINDs
# that rn451 chained in place with VALID clear, and behind one of them a CHAIN to 0x0, size 0, "still unwritten at
# VALID". A CP that reaches such a CHAIN before the title writes it fetches nothing and parks there.
#
# vn451: rn451::note keeps the last 64 REWINDs chained in place (address, dwords to the piece's end, time). At sw451's
# stall line, for the newest 16 of them, it prints: the REWIND's words in the CPU view (VALID), then a walk of the
# chain behind it as the CP would fetch it (process_vm_readv): each buffer's address and size, every REWIND (op 0x59)
# with its VALID, every INDIRECT_BUFFER with target and size and CHAIN bit, flagging a target 0 or size 0, and the
# first 8 dwords of each buffer. At most 32 buffers and 48 lines per REWIND.
# The page-identity check (pagemap PFN at map time vs now) is not done: an unprivileged read of /proc/self/pagemap gives
# PFN 0 on this kernel, and sub-sessions have no root on the box. TODO(verify) with the top session if still wanted.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in direct.cpp")
if "tag vn451" in t:
    sys.exit("vn451 already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


# 1. rn451::note keeps the last 64
sub("inline void note(const std::uint32_t *rw, std::size_t rest, bool nested) {\n"
    "    if (pv_on()) pv_watch(rw, rest, nested); // exp 0451 (tag pv451)\n",
    "struct Vn451 { const std::uint32_t *rw; std::size_t rest; bool nested; std::chrono::steady_clock::time_point t; }; // exp 0451 (u94, tag vn451)\n"
    "inline Vn451 g_vn451[64];\n"
    "inline std::uint64_t g_vn451_n = 0; // under g_mu\n"
    "inline void note(const std::uint32_t *rw, std::size_t rest, bool nested) {\n"
    "    if (pv_on()) pv_watch(rw, rest, nested); // exp 0451 (tag pv451)\n"
    "    {\n"
    "        std::lock_guard<std::mutex> lk(g_mu); // exp 0451 (u94, tag vn451)\n"
    "        g_vn451[g_vn451_n++ % 64] = Vn451{rw, rest, nested, std::chrono::steady_clock::now()};\n"
    "    }\n")
# 2. the dump, after the namespace
sub("} // namespace rn451\n",
    "} // namespace rn451\n"
    "// exp 0451 (u94, tag vn451): see mkvn451b.py. Called from sw451's stall line (unit, normal only).\n"
    "extern \"C\" void bc5_vn451_stall() {\n"
    "#ifndef BC5_LEAN\n"
    "    if (!rn451::on()) return;\n"
    "    std::vector<rn451::Vn451> v;\n"
    "    std::uint64_t total = 0;\n"
    "    {\n"
    "        std::lock_guard<std::mutex> lk(rn451::g_mu);\n"
    "        total = rn451::g_vn451_n;\n"
    "        const std::uint64_t k = total < 16 ? total : 16;\n"
    "        for (std::uint64_t i = 0; i < k; ++i) v.push_back(rn451::g_vn451[(total - 1 - i) % 64]);\n"
    "    }\n"
    "    const auto now = std::chrono::steady_clock::now();\n"
    "    auto rd = [](std::uint64_t a, std::uint32_t *d, std::size_t n) {\n"
    "        iovec l{d, n * 4}, r{reinterpret_cast<void *>(a), n * 4};\n"
    "        return process_vm_readv(getpid(), &l, 1, &r, 1, 0) == static_cast<ssize_t>(n * 4);\n"
    "    };\n"
    "    std::fprintf(stderr, \"[bc5] exp 0451 (u94, tag vn451): at the stall: the newest %zu of %llu REWINDs chained in place, CPU view:\\n\", v.size(), static_cast<unsigned long long>(total));\n"
    "    int id = 0;\n"
    "    for (const auto &e: v) {\n"
    "        ++id;\n"
    "        const std::uint64_t ra = reinterpret_cast<std::uint64_t>(e.rw);\n"
    "        std::uint32_t w[8] = {};\n"
    "        const bool ok = rd(ra, w, 8);\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (u94, tag vn451): R%d %sREWIND at 0x%llx, chained %.1f ms ago, %zu dwords to its piece's end: %s VALID %u; words [%08x %08x | %08x %08x %08x %08x | %08x %08x]\\n\",\n"
    "                     id, e.nested ? \"nested \" : \"\", static_cast<unsigned long long>(ra), std::chrono::duration<double, std::milli>(now - e.t).count(), e.rest,\n"
    "                     ok ? \"readable,\" : \"NOT readable,\", (w[1] >> 31) & 1u, w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7]);\n"
    "        if (!ok) continue;\n"
    "        struct Fr { std::uint64_t a; std::size_t n; };\n"
    "        std::vector<Fr> st{{ra, e.rest}};\n"
    "        int bufs = 0, lines = 0;\n"
    "        while (!st.empty() && bufs < 32 && lines < 48) {\n"
    "            const Fr f = st.back(); st.pop_back();\n"
    "            if (f.n == 0 || f.n > (1u << 20)) continue;\n"
    "            std::vector<std::uint32_t> d(f.n);\n"
    "            if (!rd(f.a, d.data(), f.n)) { std::fprintf(stderr, \"[bc5] exp 0451 (u94, tag vn451): R%d   buffer 0x%llx (%zu dwords) NOT readable\\n\", id, static_cast<unsigned long long>(f.a), f.n); ++lines; continue; }\n"
    "            ++bufs;\n"
    "            std::fprintf(stderr, \"[bc5] exp 0451 (u94, tag vn451): R%d   buffer 0x%llx (%zu dwords): [%08x %08x %08x %08x %08x %08x %08x %08x]\\n\", id, static_cast<unsigned long long>(f.a), f.n,\n"
    "                         d[0], f.n > 1 ? d[1] : 0, f.n > 2 ? d[2] : 0, f.n > 3 ? d[3] : 0, f.n > 4 ? d[4] : 0, f.n > 5 ? d[5] : 0, f.n > 6 ? d[6] : 0, f.n > 7 ? d[7] : 0);\n"
    "            ++lines;\n"
    "            for (std::size_t i = 0; i < f.n && lines < 48;) {\n"
    "                const std::uint32_t h = d[i], type = h >> 30;\n"
    "                std::size_t len = 1;\n"
    "                if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }\n"
    "                if (i + len > f.n) break;\n"
    "                const std::uint32_t op = type == 3 ? (h >> 8) & 0xff : 0x100u;\n"
    "                if (op == 0x59 && len >= 2) {\n"
    "                    std::fprintf(stderr, \"[bc5] exp 0451 (u94, tag vn451): R%d     +%zu REWIND VALID %u (0x%08x)\\n\", id, i, (d[i + 1] >> 31) & 1u, d[i + 1]);\n"
    "                    ++lines;\n"
    "                }\n"
    "                if (op == 0x3f && len >= 4) {\n"
    "                    const std::uint64_t ta = (static_cast<std::uint64_t>(d[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 2] & 0xffffu) << 32);\n"
    "                    const std::size_t tn = d[i + 3] & 0xfffffu;\n"
    "                    const bool chain = ((d[i + 3] >> 20) & 1u) != 0;\n"
    "                    std::fprintf(stderr, \"[bc5] exp 0451 (u94, tag vn451): R%d     +%zu INDIRECT_BUFFER%s to 0x%llx, %zu dwords%s\\n\", id, i, chain ? \" CHAIN\" : \"\",\n"
    "                                 static_cast<unsigned long long>(ta), tn, ta == 0 || tn == 0 ? \": TARGET OR SIZE 0 (the CP would park here)\" : \"\");\n"
    "                    ++lines;\n"
    "                    if (ta != 0 && tn != 0) st.push_back({ta, tn});\n"
    "                    if (chain) break;\n"
    "                }\n"
    "                i += len;\n"
    "            }\n"
    "        }\n"
    "    }\n"
    "#endif\n"
    "}\n")
open(out, "wb").write(t.encode())
print("vn451: 2 replacements")
