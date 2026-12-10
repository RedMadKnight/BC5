# BC5 exp 0451 (tag on451): oa451 and rn451 together, src/libs/bc5LleAgc.cpp (after mkoa451h.py and mkos451h.py).
# usage: python3 -I mkon451h.py <bc5LleAgc.cpp> <out>
#
# Why: in execute() rn451 marks every packet from a native REWIND on as done (t_rn451_nest > 0: the GPU runs it from
# the title's memory), and the oa451 line that follows overwrites done with "not on the allow-list". The allow-list is
# built from the job copy's filter, which also read the copy's dwords after the REWIND before rn451 replaced them with
# its CHAIN and NOPs. So a packet the filter dropped there (a 'T' or 'r' op) would be performed by the CPU while the GPU
# also runs it natively. That is the old TODO "nr451 must record the root's chained range", on the host side.
# on451 (BC5_0451_OA_NATIVE_SKIP=1, fix, off in code; normal and lean): inside a native range oa451 performs nothing.
# The count of allow-listed packets met inside a native range is printed either way (normal build), so a run with the
# word off still shows whether the case occurs.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


sub("static void oa451_count(const uint32_t* p, int oa) {\n",
    "static bool on451_on() { // exp 0451 (tag on451): see mkon451h.py\n"
    "\tstatic const bool b = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_OA_NATIVE_SKIP\");\n"
    "\t\tconst bool  v = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag on451): BC5_0451_OA_NATIVE_SKIP=%d (1: oa451 performs nothing inside a native REWIND range)\\n\", v ? 1 : 0);\n"
    "\t\treturn v;\n"
    "\t}();\n"
    "\treturn b;\n"
    "}\n"
    "static std::atomic<uint64_t> g_on451 {0};\n"
    "static void on451_hit(const uint32_t* p) {\n"
    "\tconst uint64_t k = ++g_on451;\n"
    "#ifndef BC5_LEAN\n"
    "\tif (k <= 16 || (k & (k - 1)) == 0)\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag on451): an allow-listed packet (header 0x%08x at %p) lies inside a native REWIND range: %s (#%\" PRIu64 \")\\n\",\n"
    "\t\t             p[0], static_cast<const void*>(p), on451_on() ? \"not performed\" : \"performed (word off)\", k);\n"
    "#else\n"
    "\t(void)p;\n"
    "#endif\n"
    "}\n"
    "static void oa451_count(const uint32_t* p, int oa) {\n")

sub("\t\t\tdone = oa == 0;\n",
    "\t\t\tdone = oa == 0;\n"
    "\t\t\tif (oa != 0 && t_rn451_nest > 0) { // exp 0451 (tag on451)\n"
    "\t\t\t\ton451_hit(buf + i);\n"
    "\t\t\t\tif (on451_on()) done = true, oa = 0;\n"
    "\t\t\t}\n")
# oa is const in mkoa451h.py's line: make it mutable for on451
sub("\t\t\tconst int oa = oa451_allowed(buf + i);\n", "\t\t\tint oa = oa451_allowed(buf + i);\n")

open(out, "wb").write(t.encode("utf-8"))
print("on451h: oa451 performs nothing inside a native REWIND range (BC5_0451_OA_NATIVE_SKIP)")
