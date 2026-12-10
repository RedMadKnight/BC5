# BC5 exp 0451 (u87, tag wg451s): wg451's record decodes the stall registers u86's stop left raw, unit
# src/libs/bc5LleAgc.cpp (after mktj451h.py).
# usage: python3 -I mkwg451s.py <bc5LleAgc.cpp> <out>
#
# u86's stop: CP_STALLED_STAT2 0x00230000, GRBM_STATUS2 0x50110008, GRBM_STATUS_SE0/SE1 0x6d400004 and CP_CPF_STATUS
# 0xbc008363 were in the quick dump only as numbers. Bit names from umr's /usr/share/umr/database/ip/gc_10_1_0.reg (the
# box's umr; the same source as wg451's other tables). No switch: part of wg451's record (normal only, as wg451).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once (%d): %s" % (t.count(old), old[:90])
    t = t.replace(old, new)


sub("\tif (okx) wg451_bits(f, \"GRBM_STATUS\", v, grbm, sizeof grbm / sizeof grbm[0]);\n",
    "\tif (okx) wg451_bits(f, \"GRBM_STATUS\", v, grbm, sizeof grbm / sizeof grbm[0]);\n"
    "\t{ // exp 0451 (u87, tag wg451s): see mkwg451s.py; bit names from umr's gc_10_1_0.reg\n"
    "\t\tstatic const Wg451Bit st2[] = {{0, \"PFP_TO_CSF_NOT_RDY_TO_RCV\"}, {1, \"PFP_TO_MEQ_NOT_RDY_TO_RCV\"}, {2, \"PFP_TO_RCIU_NOT_RDY_TO_RCV\"}, {4, \"PFP_TO_VGT_WRITES_PENDING\"},\n"
    "\t\t                               {5, \"PFP_RCIU_READ_PENDING\"}, {6, \"PFP_TO_MEQ_DDID_NOT_RDY_TO_RCV\"}, {8, \"PFP_WAITING_ON_BUFFER_DATA\"}, {9, \"ME_WAIT_ON_CE_COUNTER\"},\n"
    "\t\t                               {10, \"ME_WAIT_ON_AVAIL_BUFFER\"}, {11, \"GFX_CNTX_NOT_AVAIL_TO_ME\"}, {12, \"ME_RCIU_NOT_RDY_TO_RCV\"}, {13, \"ME_TO_CONST_NOT_RDY_TO_RCV\"},\n"
    "\t\t                               {14, \"ME_WAITING_DATA_FROM_PFP\"}, {15, \"ME_WAITING_ON_PARTIAL_FLUSH\"}, {16, \"MEQ_TO_ME_NOT_RDY_TO_RCV\"}, {17, \"STQ_TO_ME_NOT_RDY_TO_RCV\"},\n"
    "\t\t                               {18, \"ME_WAITING_DATA_FROM_STQ\"}, {19, \"PFP_STALLED_ON_TC_WR_CONFIRM\"}, {20, \"PFP_STALLED_ON_ATOMIC_RTN_DATA\"},\n"
    "\t\t                               {21, \"EOPD_FIFO_NEEDS_SC_EOP_DONE\"}, {22, \"EOPD_FIFO_NEEDS_WR_CONFIRM\"}, {23, \"STRMO_WR_OF_PRIM_DATA_PENDING\"},\n"
    "\t\t                               {24, \"PIPE_STATS_WR_DATA_PENDING\"}, {25, \"APPEND_RDY_WAIT_ON_CS_DONE\"}, {26, \"APPEND_RDY_WAIT_ON_PS_DONE\"}, {27, \"APPEND_WAIT_ON_WR_CONFIRM\"},\n"
    "\t\t                               {28, \"APPEND_ACTIVE_PARTITION\"}, {29, \"APPEND_WAITING_TO_SEND_MEMWRITE\"}, {30, \"SURF_SYNC_NEEDS_IDLE_CNTXS\"}, {31, \"SURF_SYNC_NEEDS_ALL_CLEAN\"}};\n"
    "\t\tstatic const Wg451Bit g2[] = {{4, \"ME0PIPE1_CF_RQ_PENDING\"}, {5, \"ME0PIPE1_PF_RQ_PENDING\"}, {6, \"ME1PIPE0_RQ_PENDING\"}, {7, \"ME1PIPE1_RQ_PENDING\"}, {8, \"ME1PIPE2_RQ_PENDING\"},\n"
    "\t\t                              {9, \"ME1PIPE3_RQ_PENDING\"}, {10, \"ME2PIPE0_RQ_PENDING\"}, {11, \"ME2PIPE1_RQ_PENDING\"}, {12, \"ME2PIPE2_RQ_PENDING\"}, {13, \"ME2PIPE3_RQ_PENDING\"},\n"
    "\t\t                              {14, \"RLC_RQ_PENDING\"}, {15, \"UTCL2_BUSY\"}, {16, \"EA_BUSY\"}, {17, \"RMI_BUSY\"}, {18, \"UTCL2_RQ_PENDING\"}, {19, \"CPF_RQ_PENDING\"},\n"
    "\t\t                              {20, \"EA_LINK_BUSY\"}, {21, \"SDMA_BUSY\"}, {22, \"SDMA0_RQ_PENDING\"}, {23, \"SDMA1_RQ_PENDING\"}, {24, \"RLC_BUSY\"}, {25, \"TCP_BUSY\"},\n"
    "\t\t                              {28, \"CPF_BUSY\"}, {29, \"CPC_BUSY\"}, {30, \"CPG_BUSY\"}, {31, \"CPAXI_BUSY\"}};\n"
    "\t\tstatic const Wg451Bit se[] = {{1, \"DB_CLEAN\"}, {2, \"CB_CLEAN\"}, {3, \"UTCL1_BUSY\"}, {4, \"TCP_BUSY\"}, {5, \"GL1CC_BUSY\"}, {21, \"RMI_BUSY\"}, {22, \"BCI_BUSY\"},\n"
    "\t\t                              {24, \"PA_BUSY\"}, {25, \"TA_BUSY\"}, {26, \"SX_BUSY\"}, {27, \"SPI_BUSY\"}, {29, \"SC_BUSY\"}, {30, \"DB_BUSY\"}, {31, \"CB_BUSY\"}};\n"
    "\t\tstatic const Wg451Bit cpf_st[] = {{0, \"POST_WPTR_GFX_BUSY\"}, {1, \"CSF_BUSY\"}, {4, \"ROQ_ALIGN_BUSY\"}, {5, \"ROQ_RING_BUSY\"}, {6, \"ROQ_INDIRECT1_BUSY\"}, {7, \"ROQ_INDIRECT2_BUSY\"},\n"
    "\t\t                                  {8, \"ROQ_STATE_BUSY\"}, {9, \"ROQ_CE_RING_BUSY\"}, {10, \"ROQ_CE_INDIRECT1_BUSY\"}, {11, \"ROQ_CE_INDIRECT2_BUSY\"}, {12, \"SEMAPHORE_BUSY\"},\n"
    "\t\t                                  {13, \"INTERRUPT_BUSY\"}, {14, \"TCIU_BUSY\"}, {15, \"HQD_BUSY\"}, {16, \"PRT_BUSY\"}, {17, \"UTCL2IU_BUSY\"}, {18, \"RCIU_BUSY\"},\n"
    "\t\t                                  {19, \"RCIU_GFX_BUSY\"}, {20, \"RCIU_CMP_BUSY\"}, {21, \"ROQ_DATA_BUSY\"}, {22, \"ROQ_CE_DATA_BUSY\"}, {23, \"GCRIU_BUSY\"}, {24, \"MES_HQD_BUSY\"},\n"
    "\t\t                                  {26, \"CPF_GFX_BUSY\"}, {27, \"CPF_CMP_BUSY\"}, {30, \"CPC_CPF_BUSY\"}, {31, \"CPF_BUSY\"}};\n"
    "\t\tv = reg(\"CP_STALLED_STAT2\", &okx);\n"
    "\t\tif (okx) wg451_bits(f, \"CP_STALLED_STAT2\", v, st2, sizeof st2 / sizeof st2[0]);\n"
    "\t\tv = reg(\"GRBM_STATUS2\", &okx);\n"
    "\t\tif (okx) wg451_bits(f, \"GRBM_STATUS2\", v, g2, sizeof g2 / sizeof g2[0]);\n"
    "\t\tv = reg(\"GRBM_STATUS_SE0\", &okx);\n"
    "\t\tif (okx) wg451_bits(f, \"GRBM_STATUS_SE0\", v, se, sizeof se / sizeof se[0]);\n"
    "\t\tv = reg(\"GRBM_STATUS_SE1\", &okx);\n"
    "\t\tif (okx) wg451_bits(f, \"GRBM_STATUS_SE1\", v, se, sizeof se / sizeof se[0]);\n"
    "\t\tv = reg(\"CP_CPF_STATUS\", &okx);\n"
    "\t\tif (okx) wg451_bits(f, \"CP_CPF_STATUS\", v, cpf_st, sizeof cpf_st / sizeof cpf_st[0]);\n"
    "\t}\n")

open(out, "wb").write(t.encode("utf-8"))
