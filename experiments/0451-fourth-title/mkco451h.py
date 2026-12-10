# BC5 exp 0451 (tag co451): u63's host part, bc5LleAgc.cpp after mkwg451h.py (any later script may come between).
# Normal only (inside wg451's record). BC5_0451_COHER_DECODE=1, needs BC5_0451_ME_WHERE=1.
# usage: python3 -I mkco451h.py <src/libs/bc5LleAgc.cpp> <out>
# In wg451_at_record, after the rc451 hook list: the coherence registers from the helper's quick dump, printed raw
# (CP_COHER_*, CP_ME_COHER_*, GCR_CMD_STATUS, GCR_GENERAL_CNTL, CPF_GCR_CNTL, GRBM_STATUS2, GRBM_STATUS_SE0/1,
# CP_IB1/IB2_OFFSET, GE_STATUS, VGT_CNTL_STATUS, CP_CPF_STATUS, CP_CPF_BUSY_STAT; names from umr's register file
# /usr/share/umr/database/ip/gc_10_1_0.reg on the box; the names not in the helper's fixed list come from
# ~/bc5-work/gpu-hang-quick-extra.txt, u63's form of it), then the backend's bc5_co451_decode (mkco451b.py) with the IB1
# base, BUFSZ and CP_IB1_OFFSET.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("extern \"C\" __attribute__((weak)) void bc5_wg451_hooks(FILE* f);\n",
    "extern \"C\" __attribute__((weak)) void bc5_wg451_hooks(FILE* f);\n"
    "extern \"C\" __attribute__((weak)) void bc5_co451_decode(uint64_t ib1, uint32_t left, uint32_t off_reg, bool off_ok, FILE* f); // exp 0451 (tag co451)\n")
sub("\tif (bc5_wg451_hooks != nullptr) bc5_wg451_hooks(f);\n\tstd::fclose(f);\n",
    "\tif (bc5_wg451_hooks != nullptr) bc5_wg451_hooks(f);\n"
    "\tif (const char* ce = std::getenv(\"BC5_0451_COHER_DECODE\"); ce != nullptr && ce[0] == '1' && ce[1] == 0) { // exp 0451 (tag co451): u63\n"
    "\t\tstatic const char* const kCo[] = {\"CP_COHER_CNTL\", \"CP_COHER_SIZE\", \"CP_COHER_SIZE_HI\", \"CP_COHER_BASE\", \"CP_COHER_BASE_HI\", \"CP_COHER_STATUS\", \"CP_COHER_START_DELAY\",\n"
    "\t\t                                   \"CP_ME_COHER_CNTL\", \"CP_ME_COHER_SIZE\", \"CP_ME_COHER_BASE\", \"CP_ME_COHER_STATUS\", \"GCR_CMD_STATUS\", \"GCR_GENERAL_CNTL\", \"CPF_GCR_CNTL\",\n"
    "\t\t                                   \"GRBM_STATUS2\", \"GRBM_STATUS_SE0\", \"GRBM_STATUS_SE1\", \"CP_IB1_OFFSET\", \"CP_IB2_OFFSET\", \"GE_STATUS\", \"VGT_CNTL_STATUS\", \"CP_CPF_STATUS\",\n"
    "\t\t                                   \"CP_CPF_BUSY_STAT\", \"CP_STALLED_STAT2\"};\n"
    "\t\tstd::fprintf(f, \"=== co451: coherence and pipeline registers from the quick dump (raw; fields in umr's gc_10_1_0.reg)\\n\");\n"
    "\t\tfor (const char* rn : kCo) {\n"
    "\t\t\tbool     rok = false;\n"
    "\t\t\tuint64_t rv  = reg(rn, &rok);\n"
    "\t\t\tif (rok) std::fprintf(f, \"%s 0x%08llx\\n\", rn, static_cast<unsigned long long>(rv));\n"
    "\t\t\telse std::fprintf(f, \"%s (not in the quick dump)\\n\", rn);\n"
    "\t\t}\n"
    "\t\tbool           ook  = false;\n"
    "\t\tconst uint64_t off1 = reg(\"CP_IB1_OFFSET\", &ook);\n"
    "\t\tif (bc5_co451_decode != nullptr) bc5_co451_decode(ib1, static_cast<uint32_t>(sz1), static_cast<uint32_t>(off1), ook, f);\n"
    "\t\telse std::fprintf(f, \"co451: no backend part\\n\");\n"
    "\t}\n"
    "\tstd::fclose(f);\n")
open(out, "wb").write(t.encode("utf-8"))
print("co451h: at BC5's record the coherence registers printed and the backend's fetch-point decode called (BC5_0451_COHER_DECODE=1)")
