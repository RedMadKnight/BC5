# BC5 exp 0451 (u81, tag rp451): src/libs/bc5LleAgc.cpp, after mkrs451i.py.
# usage: python3 -I mkrs451j.py <bc5LleAgc.cpp> <out>
#
# Catcher BC5_0451_RS_PERFORMED_LOG=1 (normal only, off in code): rs454's own catcher counts every packet the replay
# walks, also the ones the GPU performs itself (oa451: not taken off the GPU) and register writes the soft CP does not
# perform (write_data returns for DST_SEL 0). u80b's 512 differences were all such a register write (destination 0xc343).
# This one counts only packets the soft CP PERFORMS (done == false) whose words differ between the job's copy (rs454)
# and guest memory at the replay: per op, the first 32 then powers of two, with the op's destination (WRITE_DATA and
# COPY_DATA dst/src selects and address, RELEASE_MEM / EVENT_WRITE_EOP address) and the first two differing dwords,
# and which side the replay used. These are the only words where rs454 changes what BC5 writes.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")
T = "\t"


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


sub("// exp 0451 (u79, tag rs454): with rs454 on, an INDIRECT_BUFFER/CHAIN is followed only if it is a written link",
    "#ifndef BC5_LEAN\n"
    "// exp 0451 (u81, tag rp451): BC5_0451_RS_PERFORMED_LOG=1: a packet the soft CP performs whose copy and guest words differ\n"
    "static bool rp451_on() {\n"
    + T + "static const bool v = [] {\n"
    + T + T + "const char* e = std::getenv(\"BC5_0451_RS_PERFORMED_LOG\");\n"
    + T + T + "const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    + T + T + "std::fprintf(stderr, \"[bc5] exp 0451 (tag rp451): BC5_0451_RS_PERFORMED_LOG=%d (1: packets the soft CP performs whose job copy and guest words differ, per op)\\n\", b ? 1 : 0);\n"
    + T + T + "return b;\n"
    + T + "}();\n"
    + T + "return v;\n"
    "}\n"
    "static std::atomic<uint64_t> g_rp451[256] {};\n"
    "static void rp451_note(const uint32_t* used, const uint32_t* copy, const uint32_t* guest) {\n"
    + T + "if (!rp451_on() || copy == guest) return;\n"
    + T + "const uint32_t h = copy[0];\n"
    + T + "if ((h >> 30u) != 3) return;\n"
    + T + "const uint32_t c = (h >> 16u) & 0x3fffu, len = c == 0x3fffu ? 1 : c + 2, op = (h >> 8u) & 0xffu;\n"
    + T + "const volatile uint32_t* g = reinterpret_cast<const volatile uint32_t*>(guest);\n"
    + T + "uint32_t i0 = 0, i1 = 0, nd = 0;\n"
    + T + "for (uint32_t k = 0; k < len; k++) {\n"
    + T + T + "if (g[k] == copy[k]) continue;\n"
    + T + T + "if (nd == 0) i0 = k; else if (nd == 1) i1 = k;\n"
    + T + T + "nd++;\n"
    + T + "}\n"
    + T + "if (nd == 0) return;\n"
    + T + "const uint64_t n = g_rp451[op].fetch_add(1, std::memory_order_relaxed) + 1;\n"
    + T + "if (n > 32 && (n & (n - 1)) != 0) return;\n"
    + T + "uint64_t a = 0; uint32_t sel = 0;\n"
    + T + "if (op == 0x37u && len >= 4) a = copy[2] | (static_cast<uint64_t>(copy[3]) << 32u), sel = (copy[1] >> 8u) & 0xfu;\n"
    + T + "else if (op == 0x40u && len >= 6) a = copy[4] | (static_cast<uint64_t>(copy[5]) << 32u), sel = (copy[1] & 0xfu) | (((copy[1] >> 8u) & 0xfu) << 4u);\n"
    + T + "else if (op == 0x49u && len >= 5) a = copy[3] | (static_cast<uint64_t>(copy[4]) << 32u), sel = copy[2] >> 29u;\n"
    + T + "else if (op == 0x47u && len >= 4) a = copy[2] | (static_cast<uint64_t>(copy[3]) << 32u), sel = copy[3] >> 29u;\n"
    + T + "std::fprintf(stderr, \"[bc5] exp 0451 (tag rp451): op 0x%02x #%llu performed with differing words (%s, %s used): sel 0x%x address 0x%llx, %u of %u dwords differ: dw %u guest 0x%08x copy 0x%08x, dw %u guest 0x%08x copy 0x%08x\\n\",\n"
    + T + "             op, static_cast<unsigned long long>(n), t_cur_kind != nullptr ? t_cur_kind : \"?\", used == copy ? \"copy\" : \"guest\", sel,\n"
    + T + "             static_cast<unsigned long long>(a), nd, len, i0, g[i0], copy[i0], i1, nd > 1 ? g[i1] : 0u, nd > 1 ? copy[i1] : 0u);\n"
    "}\n"
    "#endif\n"
    "// exp 0451 (u79, tag rs454): with rs454 on, an INDIRECT_BUFFER/CHAIN is followed only if it is a written link")

AT = ("rs454_payload(rs454_live(rs454_words(buf + i), buf + i), buf + i); // exp 0454 (tag rs454): the job's words; "
      "u79: control-flow packets live, by the copied header\n")
sub(AT, AT + "#ifndef BC5_LEAN\n"
    + T + T + "if (!done && !rs_guest && at != t_rs454_live) rp451_note(at, at, buf + i); // exp 0451 (u81, tag rp451): `at` is the copy the replay used\n"
    "#endif\n")

open(out, "wb").write(t.encode("utf-8"))
print("rs451j: rp451 catcher (BC5_0451_RS_PERFORMED_LOG): performed packets whose copy and guest words differ")
