# BC5 exp 0451 (u87, tag sd451): the stuck draw, unit side, src/libs/bc5LleAgc.cpp (after mkwg451s.py).
# usage: python3 -I mksd451u.py <bc5LleAgc.cpp after mkwg451s.py> <out>
#
# With BC5_0451_STUCK_DRAW=1 (and wg451's BC5_0451_ME_WHERE=1), wg451's record at BC5's stall gets:
#  - the backend's sd451 line for the CP's place: the piece of the IB1 with pm451's mark counted to it, BUFSZ left and
#    CP_IB1_OFFSET (mksd451b.py, bc5_sd451_cp);
#  - from the helper's quick dump, decoded with the fields of umr's gc_10_1_0.reg (the box's
#    /usr/share/umr/database/ip/gc_10_1_0.reg): SQ_DEBUG_STS_GLOBAL (BUSY, INTERRUPT_MSG_BUSY, WAVE_LEVEL_SA0 4-15,
#    WAVE_LEVEL_SA1 16-27), SQ_DEBUG_STS_GLOBAL2 (FIFO_LEVEL_GFX0 0-7, GFX1 8-15, COMPUTE 16-23), GRBM_STATUS3,
#    PA_CL_CNTL_STATUS, PA_SU_CNTL_STATUS, VGT_CNTL_STATUS; raw: SPI_CSQ_WF_ACTIVE_STATUS, GE_INDX_OFFSET,
#    CP_ME_HEADER_DUMP and CP_PFP_HEADER_DUMP (with the type-3 opcode of the header).
#    The names are added to the helper's extra list for the run (gpu-hang-quick-extra.u87).
#    VGT_CNTL_STATUS read 0x5cd in every wg451 record of 2026-12-09, idle or not: probably not live on gfx10
#    (TODO(verify)); it is printed with that note.
# Normal only (wg451's record is under the unit's BC5_LEAN guard).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once (%d): %s" % (t.count(old), old[:90])
    t = t.replace(old, new)


sub("static void wg451_at_record(const std::string& quick) {",
    "extern \"C\" __attribute__((weak)) void bc5_sd451_cp(uint64_t ib1, uint32_t left, uint32_t off_reg, bool off_ok, FILE* f); // exp 0451 (u87, tag sd451): the backend's\n"
    "static void wg451_at_record(const std::string& quick) {")

SD = r"""	if (const char* sd = std::getenv("BC5_0451_STUCK_DRAW"); sd != nullptr && sd[0] == '1' && sd[1] == 0) { // exp 0451 (u87, tag sd451): see mksd451u.py
		static const Wg451Bit g3[] = {{5, "GRBM_RLC_INTR_CREDIT_PENDING"}, {6, "GRBM_UTCL2_INTR_CREDIT_PENDING"}, {7, "GRBM_CPF_INTR_CREDIT_PENDING"}, {8, "MESPIPE0_RQ_PENDING"},
		                              {9, "MESPIPE1_RQ_PENDING"}, {10, "MESPIPE2_RQ_PENDING"}, {11, "MESPIPE3_RQ_PENDING"}, {13, "PH_BUSY"}, {14, "CH_BUSY"}, {15, "GL2CC_BUSY"},
		                              {16, "GL1CC_BUSY"}, {28, "GUS_LINK_BUSY"}, {29, "GUS_BUSY"}, {30, "UTCL1_BUSY"}, {31, "PMM_BUSY"}};
		static const Wg451Bit cl[] = {{0, "UTC_FAULT_DETECTED"}, {1, "UTC_RETRY_DETECTED"}, {2, "UTC_PRT_DETECTED"}, {31, "CL_BUSY"}};
		static const Wg451Bit su[] = {{31, "SU_BUSY"}};
		static const Wg451Bit vgt[] = {{0, "VGT_BUSY"}, {1, "VGT_OUT_INDX_BUSY"}, {2, "VGT_OUT_BUSY"}, {3, "VGT_PT_BUSY"}, {4, "VGT_TE_BUSY"}, {5, "VGT_VR_BUSY"},
		                               {6, "VGT_PI_BUSY"}, {7, "VGT_GS_BUSY"}, {8, "VGT_HS_BUSY"}, {9, "VGT_TE11_BUSY"}, {10, "VGT_PRIMGEN_BUSY"}};
		bool     sok = false;
		uint64_t sv  = 0;
		std::fprintf(f, "=== sd451: the pipeline at the stall (fields from umr's gc_10_1_0.reg)\n");
		sv = reg("SQ_DEBUG_STS_GLOBAL", &sok);
		if (sok) std::fprintf(f, "SQ_DEBUG_STS_GLOBAL 0x%08llx: BUSY %llu INTERRUPT_MSG_BUSY %llu WAVE_LEVEL_SA0 %llu WAVE_LEVEL_SA1 %llu\n", static_cast<unsigned long long>(sv),
		                      static_cast<unsigned long long>(sv & 1), static_cast<unsigned long long>((sv >> 1) & 1), static_cast<unsigned long long>((sv >> 4) & 0xfff),
		                      static_cast<unsigned long long>((sv >> 16) & 0xfff));
		else std::fprintf(f, "SQ_DEBUG_STS_GLOBAL (not in the quick dump)\n");
		sv = reg("SQ_DEBUG_STS_GLOBAL2", &sok);
		if (sok) std::fprintf(f, "SQ_DEBUG_STS_GLOBAL2 0x%08llx: FIFO_LEVEL_GFX0 %llu FIFO_LEVEL_GFX1 %llu FIFO_LEVEL_COMPUTE %llu\n", static_cast<unsigned long long>(sv),
		                      static_cast<unsigned long long>(sv & 0xff), static_cast<unsigned long long>((sv >> 8) & 0xff), static_cast<unsigned long long>((sv >> 16) & 0xff));
		else std::fprintf(f, "SQ_DEBUG_STS_GLOBAL2 (not in the quick dump)\n");
		sv = reg("GRBM_STATUS3", &sok);
		if (sok) wg451_bits(f, "GRBM_STATUS3", sv, g3, sizeof g3 / sizeof g3[0]);
		sv = reg("PA_CL_CNTL_STATUS", &sok);
		if (sok) wg451_bits(f, "PA_CL_CNTL_STATUS", sv, cl, sizeof cl / sizeof cl[0]);
		sv = reg("PA_SU_CNTL_STATUS", &sok);
		if (sok) wg451_bits(f, "PA_SU_CNTL_STATUS", sv, su, sizeof su / sizeof su[0]);
		sv = reg("VGT_CNTL_STATUS", &sok);
		if (sok) {
			wg451_bits(f, "VGT_CNTL_STATUS", sv, vgt, sizeof vgt / sizeof vgt[0]);
			std::fprintf(f, "  (0x5cd in every record of 2026-12-09, idle or not: probably not live on gfx10, TODO(verify))\n");
		}
		static const char* const kRaw[] = {"SPI_CSQ_WF_ACTIVE_STATUS", "GE_INDX_OFFSET", "CP_ME_HEADER_DUMP", "CP_PFP_HEADER_DUMP"};
		for (const char* rn : kRaw) {
			sv = reg(rn, &sok);
			if (!sok) std::fprintf(f, "%s (not in the quick dump)\n", rn);
			else if ((sv >> 30) == 3) std::fprintf(f, "%s 0x%08llx (type 3, opcode 0x%02llx, %llu dwords)\n", rn, static_cast<unsigned long long>(sv), static_cast<unsigned long long>((sv >> 8) & 0xff),
			                                       static_cast<unsigned long long>(((sv >> 16) & 0x3fff) + 2));
			else std::fprintf(f, "%s 0x%08llx\n", rn, static_cast<unsigned long long>(sv));
		}
		bool           sook  = false;
		const uint64_t soff1 = reg("CP_IB1_OFFSET", &sook);
		if (bc5_sd451_cp != nullptr) bc5_sd451_cp(ib1, static_cast<uint32_t>(sz1), static_cast<uint32_t>(soff1), sook, f);
		else std::fprintf(f, "sd451: no backend part\n");
	}
"""
sub("\tif (bc5_wg451_hooks != nullptr) bc5_wg451_hooks(f);\n",
    "\tif (bc5_wg451_hooks != nullptr) bc5_wg451_hooks(f);\n" + SD)

open(out, "wb").write(t.encode("utf-8"))
