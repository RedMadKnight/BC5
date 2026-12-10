# BC5 exp 0451 (tag lp451): u56's catcher, backend/direct.cpp (after mknr451c.py). BC5_0451_LAST_PIECE_DUMP=1.
# usage: python3 -I mklp451b.py <direct.cpp> <out>
# u55's stop: gfx job #2041 (the title's REWIND-fed chain) stopped inside continuation 36 piece 357, 44 dwords of
# the title's own memory run in place. Its mark ran, the next piece's did not, and pm451 lists no wait in it. The
# umr read of the CP: IB1 at the pool image, fully fetched; CE busy, "CE waiting on CE buffer flag"; 0 waves. The
# kernel's sched_hw_submission (2) slots were held by #2041 and the presenter's job, so #2049 never left the
# scheduler (no kernel dependency: ftrace has no add_dep for it).
# This catcher, where pm451 walks a stalled gfx job, prints the raw words of the last piece whose mark ran and of
# the target of its last INDIRECT_BUFFER (the piece the CP enters next), each packet with its opcode. It reads the
# title's memory with process_vm_readv on this process, so an unmapped address gives a line, not a crash.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def first(old, new):
    global t
    assert old in t, "missing: " + old[:90]
    t = t.replace(old, new, 1)


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


t = "#include <sys/uio.h> // exp 0451 (tag lp451)\n#include <unistd.h> // exp 0451 (tag lp451)\n" + t

first("namespace pm451 {",
    "namespace lp451 { // exp 0451 (tag lp451): see mklp451b.py\n"
    "inline bool on() {\n"
    "    static const bool v = [] {\n"
    "        const char *e = std::getenv(\"BC5_0451_LAST_PIECE_DUMP\");\n"
    "        const bool b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag lp451): BC5_0451_LAST_PIECE_DUMP=%d (at a stalled gfx job: the words of the last piece that ran and of its chain target)\\n\", b ? 1 : 0);\n"
    "        return b;\n"
    "    }();\n"
    "    return v;\n"
    "}\n"
    "inline bool rd(std::uint64_t a, std::uint32_t *out, std::size_t n) {\n"
    "    iovec l{out, n * 4}, r{reinterpret_cast<void *>(a), n * 4};\n"
    "    return process_vm_readv(getpid(), &l, 1, &r, 1, 0) == static_cast<ssize_t>(n * 4);\n"
    "}\n"
    "// prints the packets of [a, a + n dwords); returns the target of the last INDIRECT_BUFFER (0 if none) and its size\n"
    "inline std::uint64_t dump(const char *what, std::uint64_t a, std::uint32_t n, std::uint32_t *tn) {\n"
    "    *tn = 0;\n"
    "    if (n == 0) return 0;\n"
    "    if (n > 512) n = 512;\n"
    "    std::vector<std::uint32_t> w(n);\n"
    "    if (!rd(a, w.data(), n)) {\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag lp451):   %s at 0x%llx (%u dwords): not readable\\n\", what, static_cast<unsigned long long>(a), n);\n"
    "        return 0;\n"
    "    }\n"
    "    std::fprintf(stderr, \"[bc5] exp 0451 (tag lp451):   %s at 0x%llx, %u dwords:\\n\", what, static_cast<unsigned long long>(a), n);\n"
    "    std::uint64_t tgt = 0;\n"
    "    std::uint32_t i = 0;\n"
    "    while (i < n) {\n"
    "        const std::uint32_t h = w[i];\n"
    "        std::uint32_t len = 1;\n"
    "        char head[64];\n"
    "        if ((h >> 30) == 3) {\n"
    "            const std::uint32_t c = (h >> 16) & 0x3fffu;\n"
    "            len = c == 0x3fffu ? 1 : c + 2;\n"
    "            const std::uint32_t op = (h >> 8) & 0xffu;\n"
    "            std::snprintf(head, sizeof head, \"op 0x%02x%s\", op, (h & 2u) != 0 ? \" (shader type 1)\" : \"\");\n"
    "            if (op == 0x3f && i + 3 < n) {\n"
    "                tgt = (static_cast<std::uint64_t>(w[i + 2] & 0xffffu) << 32) | (w[i + 1] & ~3u);\n"
    "                *tn = w[i + 3] & 0xfffffu;\n"
    "            }\n"
    "        } else if ((h >> 30) == 2) {\n"
    "            std::snprintf(head, sizeof head, \"type 2\");\n"
    "        } else {\n"
    "            std::snprintf(head, sizeof head, \"type %u\", h >> 30);\n"
    "        }\n"
    "        std::string s;\n"
    "        for (std::uint32_t j = 0; j < len && i + j < n && j < 24; ++j) {\n"
    "            char b[12];\n"
    "            std::snprintf(b, sizeof b, \" %08x\", w[i + j]);\n"
    "            s += b;\n"
    "        }\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag lp451):     +%u %s, %u dwords:%s%s\\n\", i, head, len, s.c_str(), len > 24 ? \" ...\" : \"\");\n"
    "        i += len;\n"
    "    }\n"
    "    return tgt;\n"
    "}\n"
    "} // namespace lp451\n"
    "namespace pm451 {")
sub("        std::fprintf(stderr, \"[bc5] exp 0451 (tag pm451): gfx job %llu: its waits not met now, and the writes to their addresses in this job (title order):\\n\", static_cast<unsigned long long>(r.jid));\n",
    "        { // exp 0451 (tag lp451): the words of the last piece whose mark ran, and of its chain target\n"
    "            std::size_t last = ~std::size_t{0};\n"
    "            for (const std::size_t i : mine)\n"
    "                if (tv[i] != 0) last = i;\n"
    "            if (lp451::on() && last != ~std::size_t{0}) {\n"
    "                std::uint32_t tn = 0;\n"
    "                const std::uint64_t tgt = lp451::dump(\"the last piece whose mark ran\", reinterpret_cast<std::uint64_t>(ms[last].src), ms[last].n, &tn);\n"
    "                std::uint32_t tn2 = 0;\n"
    "                if (tgt != 0) lp451::dump(\"its last INDIRECT_BUFFER's target\", tgt, tn, &tn2);\n"
    "            }\n"
    "        }\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag pm451): gfx job %llu: its waits not met now, and the writes to their addresses in this job (title order):\\n\", static_cast<unsigned long long>(r.jid));\n")

open(out, "wb").write(t.encode("utf-8"))
print("lp451b: the last piece that ran and its chain target, dumped at a stalled gfx job")
