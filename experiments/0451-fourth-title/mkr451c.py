# BC5 exp 0451 (tag ap451): the AMM PRT commands for every title, the page table from a title's first PRT command on.
# usage: python3 -I mkr451c.py <src/libs/libAmpr.cpp in> <out>
# The fourth title records sceAmprAmmCommandBufferMapAsPrt and sceAmprAmmCommandBufferAllocatePaForPrt into its AMM
# command buffers. Exp 0401 ported them from AnyPS5 (libAmpr.cpp's own header says from where) behind
# KYTY_BC5_AMM_PRT_CMDS; exp 0419 candidate G (audit row A6) made them dead code because no title then called them,
# so the loader's stub answered, nothing was mapped, and the title read its AMM window at 0x8400000000 and ended in the
# host's "AMM virtual-memory unmap is unsupported" at 12 s (exp 0451, run 00:36 of 2026-12-05).
# BC5_0451_AMM_PRT: on unless "0" (lean too, a fix):
#   - the six PRT NIDs are registered again (MapAsPrt, AllocatePaForPrt, RemapIntoPrt, UnmapToPrt, two measures);
#   - exp 0401's AMM page table (every map and unmap through Bc5ExecuteAmm0401) runs only once a PRT command has been
#     recorded (a run-time situation: before it every AMM map and unmap is today's path, so a title that never records
#     one runs as before); exp 0401's unmap with the table forgets the pages and releases the automatic pool as
#     today's unmap does (Bc5ForgetPages -> AmmAutoReleaseVa), so maps made before the table started stay correct;
#   - MapAsPrt asks the direct path for GPU PRT pages over its range (bc5_0451_prt_gpu, bc5LleAgc.cpp, mkr451d.py):
#     the GPU reads 0 there and its writes are dropped until pages are imported over them (REPLACE inside a PRT
#     window, exp 0102), as the CPU reads the zero page there.
# The extra commands (Remap, MultiMap, ModifyProtect...) stay off: the fourth title does not import them.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""static bool Bc5AmmPrtCmdsOn() {
	return false; /* exp 0419 (candidate G): KYTY_BC5_AMM_PRT_CMDS is gone (audit row A6); its commands are dead code */
}""", """static bool Bc5AmmPrtCmdsOn() { // exp 0451 (tag ap451): see mkr451c.py; BC5_0451_AMM_PRT on unless "0"
	static const bool on = [] {
		const char* e = std::getenv("BC5_0451_AMM_PRT");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0451 (tag ap451): BC5_0451_AMM_PRT=%d (%s)\\n", b ? 1 : 0,
		             b ? "the AMM PRT commands are registered; the AMM page table from the first PRT command on"
		               : "off: the PRT commands stay unregistered (the loader's stub answers)");
		return b;
	}();
	return on;
}
static std::atomic<bool> g_ap451_seen {false}; // exp 0451 (tag ap451): a PRT command has been recorded""")

sub("""static bool Bc5AmmPagesOn() {
	return Bc5AmmPrtCmdsOn() || Bc5AmmExtraCmdsOn();
}""", """static bool Bc5AmmPagesOn() { // exp 0451 (tag ap451): PRT's table only once a PRT command has been recorded
	return (Bc5AmmPrtCmdsOn() && g_ap451_seen.load(std::memory_order_acquire)) || Bc5AmmExtraCmdsOn();
}""")

sub("""static int Bc5RecordAmm(void* command_buffer, AmmCommandKind kind, uint64_t va, uint64_t source, uint64_t size, int32_t type,
                        int32_t prot, int32_t mask, uint8_t gpu_mask_id, uint64_t record_size) {
	CommandBufferState::AmmMapCommand command {};""", """static int Bc5RecordAmm(void* command_buffer, AmmCommandKind kind, uint64_t va, uint64_t source, uint64_t size, int32_t type,
                        int32_t prot, int32_t mask, uint8_t gpu_mask_id, uint64_t record_size) {
	if ((kind == AmmCommandKind::MapAsPrt || kind == AmmCommandKind::AllocatePaForPrt || kind == AmmCommandKind::RemapIntoPrt ||
	     kind == AmmCommandKind::UnmapToPrt) &&
	    !g_ap451_seen.exchange(true)) { // exp 0451 (tag ap451): the AMM page table runs from here on
		std::fprintf(stderr, "[bc5] exp 0451 (tag ap451): the first PRT command (%d, va 0x%016" PRIx64 " size 0x%" PRIx64
		             "): the AMM page table runs from here on\\n", static_cast<int>(kind), va, size);
	}
	CommandBufferState::AmmMapCommand command {};""")

sub("""	Bc5PrtAdd(c.va, c.va + c.size);
	return OK;""", """	Bc5PrtAdd(c.va, c.va + c.size);
	bc5_0451_prt_gpu(c.va, c.size); // exp 0451 (tag ap451): the GPU's PRT pages over the range
	return OK;""")

sub("""// ---- the commands ----
static int Bc5MapAsPrt(""", """extern "C" void bc5_0451_prt_gpu(uint64_t va, uint64_t size); // bc5LleAgc.cpp, exp 0451 (tag ap451)
// ---- the commands ----
static int Bc5MapAsPrt(""")
open(out, "wb").write(t.encode("utf-8"))
print("ap451: libAmpr's PRT commands on, the page table from the first PRT command")
