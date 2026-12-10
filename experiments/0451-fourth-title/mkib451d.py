# BC5 exp 0451 (u95, tag ib451d): co451 prints the title's words at CP_IB1_BASE even when the IB1 lies in no region
# BC5 knows the length of; backend direct.cpp (after mkkd451b.py). Catcher, rides on co451's word (normal only, as
# co451 is).
# usage: python3 -I mkib451d.py <direct.cpp after mkkd451b.py> <out>
#
# Why (RUNS.md, "u93 and u94"): at u94's 482-s stop the gfx CP stood with IB1 = 0x104bf26e44 (CMD_BUFSZ 0x2c,
# BUFSZ 0, CP_IB1_OFFSET 0), PFP_WAITING_ON_BUFFER_DATA, the CPF stalled on its ring fetch, and the pipeline clean.
# That IB1 is a target of the title's own chain in its slot-ring pieces, not a piece BC5 kept, so co451 said "not
# decoded" and the words were lost with the process. All 7 compute heads waited on gfx-written labels one short of
# their reference (downstream).
# ib451d: in that case it reads 64 dwords from 64 bytes before CP_IB1_BASE (process_vm_readv; an unreadable page says
# so) and prints them with each packet's op decoded from IB1 on: REWIND with VALID, INDIRECT_BUFFER with target, size and
# CHAIN bit. A REWIND with VALID clear is marked; set CMD_BUFSZ (0x2c at u94) beside the decode by hand from quick.txt.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in direct.cpp")
if "tag ib451d" in t:
    sys.exit("ib451d already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


sub("        std::fprintf(f, \"co451: the IB1 is in no region BC5 knows the length of (%s): not decoded\\n\", what[0] != 0 ? what : \"not the pool, not a kept slot IB\");\n"
    "        return;\n",
    "        std::fprintf(f, \"co451: the IB1 is in no region BC5 knows the length of (%s): not decoded\\n\", what[0] != 0 ? what : \"not the pool, not a kept slot IB\");\n"
    "        { // exp 0451 (u95, tag ib451d): the title's words around the IB1 as they are now\n"
    "            std::uint32_t d[64] = {};\n"
    "            const std::uint64_t a0 = ib1 >= 64 ? ib1 - 64 : ib1;\n"
    "            iovec l{d, sizeof d}, r{reinterpret_cast<void *>(a0), sizeof d};\n"
    "            if (process_vm_readv(getpid(), &l, 1, &r, 1, 0) != static_cast<ssize_t>(sizeof d)) {\n"
    "                std::fprintf(f, \"ib451d: 0x%llx +256 bytes not readable\\n\", static_cast<unsigned long long>(a0));\n"
    "            } else {\n"
    "                for (int i = 0; i < 64; i += 8)\n"
    "                    std::fprintf(f, \"ib451d: 0x%llx: %08x %08x %08x %08x %08x %08x %08x %08x%s\\n\", static_cast<unsigned long long>(a0 + i * 4), d[i], d[i + 1], d[i + 2], d[i + 3], d[i + 4], d[i + 5], d[i + 6], d[i + 7],\n"
    "                                 a0 + i * 4 <= ib1 && ib1 < a0 + i * 4 + 32 ? \"  <- IB1 in this row\" : \"\");\n"
    "                const int s0 = static_cast<int>((ib1 - a0) / 4);\n"
    "                for (int i = s0; i < 64;) {\n"
    "                    const std::uint32_t h = d[i], ty = h >> 30;\n"
    "                    int len = 1;\n"
    "                    if (ty == 3 || ty == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : static_cast<int>(c) + 2; }\n"
    "                    const std::uint32_t op = ty == 3 ? (h >> 8) & 0xff : 0x100u;\n"
    "                    const bool past = i + len > 64;\n"
    "                    std::fprintf(f, \"ib451d:   IB1+%d: header 0x%08x type %u op 0x%02x, %d dwords%s\", i - s0, h, ty, op & 0xff, len, past ? \" (runs past the 64 read)\" : \"\");\n"
    "                    if (op == 0x59 && i + 1 < 64) std::fprintf(f, \": REWIND VALID %u%s\", (d[i + 1] >> 31) & 1u, (d[i + 1] >> 31) == 0 ? \" (CLEAR: the CP waits here)\" : \"\");\n"
    "                    if (op == 0x3f && i + 3 < 64)\n"
    "                        std::fprintf(f, \": INDIRECT_BUFFER%s to 0x%llx, %u dwords\", ((d[i + 3] >> 20) & 1u) ? \" CHAIN\" : \"\",\n"
    "                                     static_cast<unsigned long long>((static_cast<std::uint64_t>(d[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 2] & 0xffffu) << 32)), d[i + 3] & 0xfffffu);\n"
    "                    std::fprintf(f, \"\\n\");\n"
    "                    if (past) break;\n"
    "                    i += len;\n"
    "                }\n"
    "            }\n"
    "        }\n"
    "        return;\n")
open(out, "wb").write(t.encode())
print("ib451d: 1 replacement")
