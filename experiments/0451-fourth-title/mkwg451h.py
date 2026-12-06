# BC5 exp 0451 (tag wg451): u29f's host part, bc5LleAgc.cpp after mkwe451h.py. Normal only. BC5_0451_ME_WHERE=1.
# usage: python3 -I mkwg451h.py <src/libs/bc5LleAgc.cpp after mkwe451h.py> <out>
# In fr412_record_and_exit (BC5's record at its 2-s submission timeout), right after the helper's quick dump:
#   - the CP registers from that dump, each set bit named (CP_STAT, CP_BUSY_STAT, CP_STALLED_STAT1/3,
#     CP_CPF_STALLED_STAT1, GRBM_STATUS; bit names from umr's register file /usr/share/umr/database/ip/gc_10_1_0.reg
#     on the box);
#   - the backend's bc5_wg451_where with CP_IB1_BASE/BUFSZ and CP_IB2_BASE/BUFSZ, and bc5_wg451_hooks (see
#     mkwg451b.py), into ~/bc5-data/captures/faults/wg451-<time>-<pid>.txt (private: it holds the title's words);
#   - wd451's waits dump of every guest thread (bc5_ls451_dump_now), so the thread that submitted a hook's job can be
#     read beside what it waits on.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


FN = r"""#ifndef BC5_LEAN
// exp 0451 (tag wg451): u29f, see mkwg451h.py
extern "C" __attribute__((weak)) void bc5_wg451_where(uint64_t ib1, uint32_t ib1_dw, uint64_t ib2, uint32_t ib2_dw, FILE* f, char* sum, size_t sumn);
extern "C" __attribute__((weak)) void bc5_wg451_hooks(FILE* f);
extern "C" void bc5_ls451_dump_now(const char* why); // kernel/pthread.cpp (mkwd451p.py)
struct Wg451Bit { int bit; const char* name; };
static void wg451_bits(FILE* f, const char* reg, uint64_t v, const Wg451Bit* b, size_t n) {
	std::fprintf(f, "%s 0x%08llx:", reg, static_cast<unsigned long long>(v));
	for (size_t i = 0; i < n; i++)
		if (((v >> b[i].bit) & 1u) != 0) std::fprintf(f, " %s", b[i].name);
	std::fputc('\n', f);
}
static void wg451_at_record(const std::string& quick) {
	static const bool on = [] {
		const char* e = std::getenv("BC5_0451_ME_WHERE");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	const char* home = std::getenv("HOME");
	if (!on || home == nullptr) return;
	std::string q;
	if (!quick.empty())
		if (FILE* qf = std::fopen(quick.c_str(), "r"); qf != nullptr) {
			char buf[4096];
			size_t n;
			while ((n = std::fread(buf, 1, sizeof buf, qf)) > 0) q.append(buf, n);
			std::fclose(qf);
		}
	auto reg = [&](const char* name, bool* ok) -> uint64_t { // the first line "gfx1013.mm<name> => 0x..."
		const std::string key = std::string("gfx1013.mm") + name + " => ";
		for (size_t at = 0; (at = q.find(key, at)) != std::string::npos; at += key.size())
			if (at == 0 || q[at - 1] == '\n') {
				*ok = true;
				return std::strtoull(q.c_str() + at + key.size(), nullptr, 16);
			}
		*ok = false;
		return 0;
	};
	char              path[256];
	const std::time_t tt = std::time(nullptr);
	std::tm           tmv {};
	localtime_r(&tt, &tmv);
	std::snprintf(path, sizeof path, "%s/bc5-data/captures/faults/wg451-%04d%02d%02d-%02d%02d%02d-%d.txt", home, tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday, tmv.tm_hour, tmv.tm_min, tmv.tm_sec,
	              static_cast<int>(getpid()));
	FILE* f = std::fopen(path, "w");
	if (f == nullptr) return;
	std::fprintf(f, "wg451 at BC5's record (fr412), the helper's quick dump %s (%zu bytes)\n", quick.empty() ? "(none)" : quick.c_str(), q.size());
	bool ok1 = false, ok2 = false, ok3 = false, ok4 = false, ok5 = false, ok6 = false, okx = false;
	// bit names: umr's /usr/share/umr/database/ip/gc_10_1_0.reg
	static const Wg451Bit cp_stat[] = {{5, "ROQ_DB_BUSY"}, {6, "ROQ_CE_DB_BUSY"}, {9, "ROQ_RING_BUSY"}, {10, "ROQ_INDIRECT1_BUSY"}, {11, "ROQ_INDIRECT2_BUSY"}, {12, "ROQ_STATE_BUSY"}, {13, "DC_BUSY"},
	                                   {14, "UTCL2IU_BUSY"}, {15, "PFP_BUSY"}, {16, "MEQ_BUSY"}, {17, "ME_BUSY"}, {18, "QUERY_BUSY"}, {19, "SEMAPHORE_BUSY"}, {20, "INTERRUPT_BUSY"},
	                                   {21, "SURFACE_SYNC_BUSY"}, {22, "DMA_BUSY"}, {23, "RCIU_BUSY"}, {24, "SCRATCH_RAM_BUSY"}, {25, "GCRIU_BUSY"}, {26, "CE_BUSY"}, {27, "TCIU_BUSY"},
	                                   {28, "ROQ_CE_RING_BUSY"}, {29, "ROQ_CE_INDIRECT1_BUSY"}, {30, "ROQ_CE_INDIRECT2_BUSY"}, {31, "CP_BUSY"}};
	static const Wg451Bit busy[] = {{0, "REG_BUS_FIFO_BUSY"}, {6, "COHER_CNT_NEQ_ZERO"}, {7, "PFP_PARSING_PACKETS"}, {8, "ME_PARSING_PACKETS"}, {9, "RCIU_PFP_BUSY"}, {10, "RCIU_ME_BUSY"},
	                                {12, "SEM_CMDFIFO_NOT_EMPTY"}, {13, "SEM_FAILED_AND_HOLDING"}, {14, "SEM_POLLING_FOR_PASS"}, {15, "GFX_CONTEXT_BUSY"}, {17, "ME_PARSER_BUSY"}, {18, "EOP_DONE_BUSY"},
	                                {19, "STRM_OUT_BUSY"}, {20, "PIPE_STATS_BUSY"}, {21, "RCIU_CE_BUSY"}, {22, "CE_PARSING_PACKETS"}};
	static const Wg451Bit st1[] = {{0, "RBIU_TO_DMA_NOT_RDY_TO_RCV"}, {2, "RBIU_TO_SEM_NOT_RDY_TO_RCV"}, {4, "RBIU_TO_MEMWR_NOT_RDY_TO_RCV"}, {10, "ME_HAS_ACTIVE_CE_BUFFER_FLAG"},
	                               {11, "ME_HAS_ACTIVE_DE_BUFFER_FLAG"}, {12, "ME_STALLED_ON_TC_WR_CONFIRM"}, {13, "ME_STALLED_ON_ATOMIC_RTN_DATA"}, {14, "ME_WAITING_ON_TC_READ_DATA"},
	                               {15, "ME_WAITING_ON_REG_READ_DATA"}, {23, "RCIU_WAITING_ON_GDS_FREE"}, {24, "RCIU_WAITING_ON_GRBM_FREE"}, {25, "RCIU_WAITING_ON_VGT_FREE"},
	                               {26, "RCIU_STALLED_ON_ME_READ"}, {27, "RCIU_STALLED_ON_DMA_READ"}, {28, "RCIU_STALLED_ON_APPEND_READ"}, {29, "RCIU_HALTED_BY_REG_VIOLATION"}};
	static const Wg451Bit st3[] = {{0, "CE_TO_CSF_NOT_RDY_TO_RCV"}, {1, "CE_TO_RAM_INIT_FETCHER_NOT_RDY_TO_RCV"}, {2, "CE_WAITING_ON_DATA_FROM_RAM_INIT_FETCHER"}, {3, "CE_TO_RAM_INIT_NOT_RDY"},
	                               {4, "CE_TO_RAM_DUMP_NOT_RDY"}, {5, "CE_TO_RAM_WRITE_NOT_RDY"}, {6, "CE_TO_INC_FIFO_NOT_RDY_TO_RCV"}, {7, "CE_TO_WR_FIFO_NOT_RDY_TO_RCV"},
	                               {10, "CE_WAITING_ON_BUFFER_DATA"}, {11, "CE_WAITING_ON_CE_BUFFER_FLAG"}, {12, "CE_WAITING_ON_DE_COUNTER"}, {13, "CE_WAITING_ON_DE_COUNTER_UNDERFLOW"},
	                               {14, "TCIU_WAITING_ON_FREE"}, {15, "TCIU_WAITING_ON_TAGS"}, {16, "CE_STALLED_ON_TC_WR_CONFIRM"}, {17, "CE_STALLED_ON_ATOMIC_RTN_DATA"},
	                               {18, "UTCL2IU_WAITING_ON_FREE"}, {19, "UTCL2IU_WAITING_ON_TAGS"}, {20, "UTCL1_WAITING_ON_TRANS"}, {21, "GCRIU_WAITING_ON_FREE"}};
	static const Wg451Bit cpf[] = {{0, "RING_FETCHING_DATA"}, {1, "INDR1_FETCHING_DATA"}, {2, "INDR2_FETCHING_DATA"}, {3, "STATE_FETCHING_DATA"}, {5, "TCIU_WAITING_ON_FREE"},
	                               {6, "TCIU_WAITING_ON_TAGS"}, {7, "UTCL2IU_WAITING_ON_FREE"}, {8, "UTCL2IU_WAITING_ON_TAGS"}, {9, "GFX_UTCL1_WAITING_ON_TRANS"},
	                               {10, "CMP_UTCL1_WAITING_ON_TRANS"}, {11, "RCIU_WAITING_ON_FREE"}, {12, "DATA_FETCHING_DATA"}, {13, "GCRIU_WAIT_ON_FREE"}};
	static const Wg451Bit grbm[] = {{5, "RSMU_RQ_PENDING"}, {7, "ME0PIPE0_CF_RQ_PENDING"}, {8, "ME0PIPE0_PF_RQ_PENDING"}, {9, "GDS_DMA_RQ_PENDING"}, {12, "DB_CLEAN"}, {13, "CB_CLEAN"},
	                                {14, "TA_BUSY"}, {15, "GDS_BUSY"}, {16, "GE_BUSY_NO_DMA"}, {20, "SX_BUSY"}, {21, "GE_BUSY"}, {22, "SPI_BUSY"}, {23, "BCI_BUSY"}, {24, "SC_BUSY"},
	                                {25, "PA_BUSY"}, {26, "DB_BUSY"}, {28, "CP_COHERENCY_BUSY"}, {29, "CP_BUSY"}, {30, "CB_BUSY"}, {31, "GUI_ACTIVE"}};
	uint64_t v = reg("CP_STAT", &okx);
	if (okx) wg451_bits(f, "CP_STAT", v, cp_stat, sizeof cp_stat / sizeof cp_stat[0]);
	v = reg("CP_BUSY_STAT", &okx);
	if (okx) wg451_bits(f, "CP_BUSY_STAT", v, busy, sizeof busy / sizeof busy[0]);
	v = reg("CP_STALLED_STAT1", &okx);
	if (okx) wg451_bits(f, "CP_STALLED_STAT1", v, st1, sizeof st1 / sizeof st1[0]);
	v = reg("CP_STALLED_STAT3", &okx);
	if (okx) wg451_bits(f, "CP_STALLED_STAT3", v, st3, sizeof st3 / sizeof st3[0]);
	v = reg("CP_CPF_STALLED_STAT1", &okx);
	if (okx) wg451_bits(f, "CP_CPF_STALLED_STAT1", v, cpf, sizeof cpf / sizeof cpf[0]);
	v = reg("GRBM_STATUS", &okx);
	if (okx) wg451_bits(f, "GRBM_STATUS", v, grbm, sizeof grbm / sizeof grbm[0]);
	const uint64_t lo1 = reg("CP_IB1_BASE_LO", &ok1), hi1 = reg("CP_IB1_BASE_HI", &ok2), sz1 = reg("CP_IB1_BUFSZ", &ok3);
	const uint64_t lo2 = reg("CP_IB2_BASE_LO", &ok4), hi2 = reg("CP_IB2_BASE_HI", &ok5), sz2 = reg("CP_IB2_BUFSZ", &ok6);
	const uint64_t ib1 = ok1 && ok2 ? ((hi1 & 0xffffu) << 32) | (lo1 & ~3ull) : 0, ib2 = ok4 && ok5 ? ((hi2 & 0xffffu) << 32) | (lo2 & ~3ull) : 0;
	char sum[512] = "(no backend part)";
	if (bc5_wg451_where != nullptr) bc5_wg451_where(ib1, static_cast<uint32_t>(sz1), ib2, static_cast<uint32_t>(sz2), f, sum, sizeof sum);
	if (bc5_wg451_hooks != nullptr) bc5_wg451_hooks(f);
	std::fclose(f);
	std::fprintf(stderr, "[bc5] exp 0451 (tag wg451): at BC5's record: CP_IB1 0x%llx (%s), CP_IB2 0x%llx; %s; the walk and every rc451 hook in %s\n", static_cast<unsigned long long>(ib1),
	             ok3 ? "read" : "not in the quick dump", static_cast<unsigned long long>(ib2), sum, path);
	std::fflush(stderr);
	bc5_ls451_dump_now("BC5's record at its submission timeout (wg451)");
}
#endif
"""
sub("[[noreturn]] static void fr412_record_and_exit(uint64_t fault, uint32_t status, bool timed_out, int rc) {\n",
    FN + "[[noreturn]] static void fr412_record_and_exit(uint64_t fault, uint32_t status, bool timed_out, int rc) {\n")
sub("#endif\n#ifndef BC5_LEAN\n\tif (rr439_mode() != 0) { // exp 0439 (tag rr439b): let the other probes reach the record\n",
    "#endif\n#ifndef BC5_LEAN\n\twg451_at_record(qk107_tmp); // exp 0451 (tag wg451): after the helper's quick dump\n\tif (rr439_mode() != 0) { // exp 0439 (tag rr439b): let the other probes reach the record\n")
open(out, "wb").write(t.encode("utf-8"))
print("wg451h: at BC5's record the CP's stall bits named, its IB1/IB2 walked by the backend, every rc451 hook and every guest thread's wait")
