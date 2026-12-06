# BC5 exp 0451 (tag hd451): the holder of the object pointer, and a watch armed by the object's read (u18, normal only).
# usage: python3 -I mkhd451.py <src/libs/libAmpr.cpp after mkpg451.py> <out>
#
# The top's u18 GO. The crash code takes the object from a holder slot ([rdx+a] of BC5_0451_CHAIN). At the crashes of
# u16a and u17a that slot held another object than the one the workers used (gv451's "[rdx+a]" line), so the holder
# was rewritten. Its address comes from the private note as the first word of BC5_0451_SYNC_WADDR; wp451 watches it
# from each guest thread's start (pthread.cpp, mksy451.py), and every hit keeps time, thread and value.
#
# BC5_0451_ARM_READ=<file id>,<file offset> (hex, private): when a read with exactly that file id and offset runs, the
# second write watch moves to that read's object field (destination + BC5_0451_OBJ_OFF + the chain's second value),
# so the thread that writes the object after its read is caught (bc5_wp451_retarget1, mkhd451p.py).
#
# At the crash: the holder's address from this crash's rdx, whether it is the watched one, and its value now. The
# per-incarnation timeline of the object's block comes from gv451's submit/run ring (BC5_0451_WATCH_RANGE widened to
# the 0x84-0x87 ranges in the run's words) and is read from the log after the run.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""static void Pg451Read(uint32_t file_id, uint64_t file_offset, uint64_t size, uint64_t destination) {
	const Pg451Cfg& k = Pg451();""", """extern "C" void bc5_wp451_retarget1(int widx, unsigned long long a); // pthread.cpp (mkhd451p.py), exp 0451 (tag hd451)
static void Hd451Read(uint32_t file_id, uint64_t file_offset, uint64_t size, uint64_t destination) {
	static const uint64_t arm[2] = {[] {
		                                uint64_t    f = ~0ull, o = ~0ull;
		                                const char* e = std::getenv("BC5_0451_ARM_READ");
		                                if (e == nullptr || std::sscanf(e, "%" SCNx64 ",%" SCNx64, &f, &o) != 2) f = ~0ull;
		                                g_hd451_arm_off = o;
		                                if (f != ~0ull) std::fprintf(stderr, "[bc5] exp 0451 (tag hd451): BC5_0451_ARM_READ set (the read of one file offset moves write watch 1 to its object)\\n");
		                                return f;
	                                }(),
	                                0};
	if (arm[0] == ~0ull || file_id != arm[0] || file_offset != g_hd451_arm_off) return;
	const Pg451Cfg& k = Pg451();
	if (k.obj_off == 0 || k.cb == 0 || k.obj_off + k.cb + 8 > size) return;
	static std::atomic<int> n {0};
	const uint64_t          field = destination + k.obj_off + k.cb;
	bc5_wp451_retarget1(1, field);
	if (n.fetch_add(1) < 64)
		std::fprintf(stderr, "[bc5] exp 0451 (tag hd451): t %.6f the armed read ran into 0x%016" PRIx64 " (block 0x%016" PRIx64 ") on '%s'; write watch 1 moved to its object's field; field now 0x%016" PRIx64 "\\n",
		             Gv451T(), destination, destination & ~0xffffull, Rw451Thread().c_str(), Gv451Q(field));
}
static void Pg451Read(uint32_t file_id, uint64_t file_offset, uint64_t size, uint64_t destination) {
	Hd451Read(file_id, file_offset, size, destination); // exp 0451 (tag hd451)
	const Pg451Cfg& k = Pg451();""")
sub("""constexpr uint64_t kPg451Block = 0x10000;
""", """constexpr uint64_t kPg451Block = 0x10000;
static uint64_t    g_hd451_arm_off = ~0ull; // exp 0451 (tag hd451)
""")
sub("""extern "C" void bc5_pg451_crash(unsigned long rsi) {""", """extern "C" void bc5_hd451_crash(unsigned long rdx, unsigned long rsi) { // exp 0451 (tag hd451)
	static std::atomic<int> calls {0};
	uint64_t                ca = 0, cb = 0, cc = 0;
	const char*             ce = std::getenv("BC5_0451_CHAIN");
	if (ce == nullptr || std::sscanf(ce, "%" SCNx64 ",%" SCNx64 ",%" SCNx64, &ca, &cb, &cc) != 3) return;
	uint64_t    watched = 0;
	const char* we      = std::getenv("BC5_0451_SYNC_WADDR");
	if (we != nullptr) watched = std::strtoull(we, nullptr, 16);
	const uint64_t holder = rdx + ca;
	const uint64_t now    = Gv451Q(holder);
	std::fprintf(stderr, "[bc5] exp 0451 (tag hd451): crash %d t %.6f: holder 0x%016" PRIx64 " (%s 0x%016" PRIx64 ") holds 0x%016" PRIx64 "; the object the crash used 0x%016" PRIx64 "%s\\n",
	             calls.fetch_add(1), Gv451T(), holder, holder == watched ? "the watched one," : "NOT the watched", watched, now, rsi >= cc ? rsi - cc : 0,
	             now == rsi - cc ? " (the same)" : " (another one)");
}
extern "C" void bc5_pg451_crash(unsigned long rsi) {""")
open(out, "wb").write(t.encode("utf-8"))
print("hd451: the holder at the crash, and the read-armed watch")
