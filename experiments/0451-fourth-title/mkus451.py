# BC5 exp 0451 (tag us451): u29m's libAmpr part, after mkaf451.py and mkaa451.py (normal and lean).
# usage: python3 -I mkus451.py <src/libs/libAmpr.cpp after mkaa451.py> <out>
# BC5_0451_AMM_SIZES=uniform16 (a third value beside BC5's default and as451's "anyps5"): every AMM record (Map,
# MapDirect, Unmap, MapAsPrt, UnmapToPrt, Remap, MultiMap, RemapIntoPrt, ModifyProtect, ModifyMtypeProtect,
# AllocatePaForPrt) and every counter, counter-wait and address-wait record takes 0x10 bytes, and the measures
# return the same. Write-address records keep their sizes by value (8, 12 or 16), which are 0x10 at most already.
# One table for every title.
# Why 0x10: a title that runs on the console sizes its AMM command buffer at 16 bytes per command plus 0x100, and any
# record error is fatal to it. So every record the console writes into an AMM buffer is 0x10 bytes at most. Its APR
# buffer is sized at 24 bytes per command, which the counter and wait records still fit.
# Why it is safe: BC5 keeps the commands host-side. The guest bytes of a record are zeros. Nothing in BC5 reads a
# record back out of the guest buffer: only the header (data, size, offset, count, type) is read. The executor orders
# the commands by their record offsets and runs those below the write offset. So the size only moves the offsets,
# and the measure, the record and the executor agree.
# TODO(verify): the console's exact size of each record kind, from a written public source.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("static bool As451Anyps5() { // exp 0451 (tag as451)",
    "static bool As451Uniform16() { // exp 0451 (tag us451): BC5_0451_AMM_SIZES=uniform16, see mkus451.py\n"
    "\tstatic const bool b = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_AMM_SIZES\");\n"
    "\t\tconst bool  v = e != nullptr && std::strcmp(e, \"uniform16\") == 0;\n"
    "\t\tif (v) std::fprintf(stderr, \"[bc5] exp 0451 (tag us451): BC5_0451_AMM_SIZES=uniform16 (every AMM, counter and wait record and its measure 0x10 bytes)\\n\");\n"
    "\t\treturn v;\n"
    "\t}();\n"
    "\treturn b;\n"
    "}\n"
    "static bool As451Anyps5() { // exp 0451 (tag as451)")
# the six AMM sizes of as451
sub("(As451Anyps5() ? uint64_t {", "(As451Uniform16() ? uint64_t {0x10} : As451Anyps5() ? uint64_t {", 6)
# the counter and counter-wait records, and their measure
sub("constexpr uint64_t BC5_AMPR_COUNTER_RECORD_SIZE = 0x20; // the waits and the counter records, today's size\n",
    "constexpr uint64_t BC5_AMPR_COUNTER_RECORD_SIZE_BC5 = 0x20; // the waits and the counter records, today's size\n"
    "#define BC5_AMPR_COUNTER_RECORD_SIZE (As451Uniform16() ? uint64_t {0x10} : BC5_AMPR_COUNTER_RECORD_SIZE_BC5) // exp 0451 (tag us451)\n")
# the address-wait records (their callers take the default size)
sub("                                    uint8_t op, uint64_t record_size = 0x20) {\n",
    "                                    uint8_t op, uint64_t record_size = 0x20) {\n"
    "\tif (As451Uniform16()) record_size = 0x10; // exp 0451 (tag us451)\n")
# Not changed: the OnCompletion recorders' own 0x20 records (no-op and address-write fallbacks) and their measures,
# and MeasureCommandSizeFixed32. Their counter path now records 0x10 while the measure still says 0x20; a measure
# above the record only leaves room unused. The fourth title imports none of them.
# af451's refusal line names the table in use
sub("As451Anyps5() ? \"AnyPS5's\" : \"BC5's\"", "As451Uniform16() ? \"uniform 0x10\" : As451Anyps5() ? \"AnyPS5's\" : \"BC5's\"")
open(out, "wb").write(t.encode("utf-8"))
print("us451: every AMM, counter and wait record 0x10 bytes (BC5_0451_AMM_SIZES=uniform16)")
