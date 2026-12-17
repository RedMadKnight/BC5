# BC5 exp 0454 t4s, step 8 (tag us454): exp 0451's us451 ("uniform16") on the baked libAmpr.cpp, normal and lean.
# usage: python3 -I mkus454.py <baked libAmpr.cpp> <out>
# BC5_0454_AMM_RECORD16 (on unless "0"): every AMM, counter, counter-wait and address-wait record, and its measure,
# takes 0x10 bytes. Why: a title that runs on the console sizes its AMM command buffer at 16 bytes per command plus
# 0x100 and treats any record error as fatal, so no AMM record of the console is larger. BC5 keeps the commands
# host-side and reads only the buffer's header, so the size only moves the offsets. One rule for every title.
# TODO(verify): the console's exact size of each record kind, from a written public source.
# Normal builds also log a refused record (the first 8): the proof line for the on/off pair.
import sys

t = open(sys.argv[1], "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("constexpr uint64_t AMM_MAP_RECORD_SIZE           = 0x20;\n"
    "constexpr uint64_t AMM_MAP_DIRECT_RECORD_SIZE    = 0x30;\n"
    "constexpr uint64_t AMM_UNMAP_RECORD_SIZE         = 0x20;\n",
    "static bool Us454On() { // exp 0454 (tag us454): BC5_0454_AMM_RECORD16, on unless \"0\"; see t4s/mkus454.py\n"
    "\tstatic const bool b = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0454_AMM_RECORD16\");\n"
    "\t\tconst bool  v = e == nullptr || std::strcmp(e, \"0\") != 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0454 (tag us454): BC5_0454_AMM_RECORD16=%d (%s)\\n\", v ? 1 : 0,\n"
    "\t\t             v ? \"every AMM, counter and wait record and its measure 0x10 bytes\" : \"off: records of 0x20 and 0x30 bytes\");\n"
    "\t\treturn v;\n"
    "\t}();\n"
    "\treturn b;\n"
    "}\n"
    "static uint64_t Us454Size(uint64_t old_size) { return Us454On() ? 0x10 : old_size; }\n"
    "#define AMM_MAP_RECORD_SIZE        Us454Size(0x20)\n"
    "#define AMM_MAP_DIRECT_RECORD_SIZE Us454Size(0x30)\n"
    "#define AMM_UNMAP_RECORD_SIZE      Us454Size(0x20)\n")
for name, pad, size in (("BC5_AMM_PRT_RECORD_SIZE", "      ", "0x20"), ("BC5_AMM_REMAP_RECORD_SIZE", "    ", "0x30"),
                        ("BC5_AMM_PROTECT_RECORD_SIZE", "  ", "0x30"), ("BC5_AMPR_COUNTER_RECORD_SIZE", " ", "0x20")):
    sub("constexpr uint64_t %s%s= %s;" % (name, pad, size), "#define %s%sUs454Size(%s)" % (name, pad, size))
sub("                                    uint8_t op, uint64_t record_size = 0x20) {\n",
    "                                    uint8_t op, uint64_t record_size = 0x20) {\n"
    "\trecord_size = Us454Size(record_size); // exp 0454 (tag us454)\n")
sub("\t    record_size > state->size || state->write_offset > state->size - record_size) {\n\t\treturn false;\n",
    "\t    record_size > state->size || state->write_offset > state->size - record_size) {\n"
    "#ifndef BC5_LEAN // exp 0454 (tag us454): a refused record\n"
    "\t\tstatic std::atomic<uint32_t> refused {0};\n"
    "\t\tif (state != nullptr && refused.fetch_add(1) < 8)\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0454 (tag us454): record of 0x%llx bytes REFUSED in buffer 0x%llx: size 0x%llx, offset 0x%llx\\n\",\n"
    "\t\t\t             static_cast<unsigned long long>(record_size), static_cast<unsigned long long>(command_buffer),\n"
    "\t\t\t             static_cast<unsigned long long>(state->size), static_cast<unsigned long long>(state->write_offset));\n"
    "#endif\n"
    "\t\treturn false;\n")
open(sys.argv[2], "wb").write(t.encode("utf-8"))
print("us454 applied")
