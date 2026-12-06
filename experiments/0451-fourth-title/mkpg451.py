# BC5 exp 0451 (tag pg451): the crash object's page (u17, normal only, BC5_0451_PAGE_WATCH=1).
# usage: python3 -I mkpg451.py <src/libs/libAmpr.cpp after mkgw451.py> <out>
#
# The question (the top's u17 GO): is the VA under the crash object remapped (Remap, Unmap, MapAsPrt,
# AllocatePaForPrt) while the title's threads read it? rw451 watched only the file VAs, never the object's page. u16a's
# gv451 submit log shows the object's 64-KiB block also receiving file reads before the crash, so reads are recorded too.
#
# The catcher keeps a ring of 8192 events over BC5_0451_PAGE_RANGE (default 8400000000-8700000000): every AMM command
# as it runs (kind, VA, size, dmem, source, result, thread) and every file read as it runs (file id, offset, size,
# destination). With each event, for up to 8 64-KiB blocks the event covers, the CPU-side backing (dmem) of the block's
# object page and the object's field read through the current mapping right after the event. The object's place in its
# block is BC5_0451_OBJ_OFF and the field is BC5_0451_CHAIN's second value (both from the private note; without them no
# field is read). At the crash (runtimeLinker, mkpg451l.py) the object is rsi minus the chain's third value; the events
# over its block are dumped with their time before the crash, its backing and field now, and those within 100 ms are
# flagged.
#
# The follow watch: BC5_0451_SYNC_WFOLLOW=1 (with mkpg451p.py in pthread.cpp). Every 64-KiB block an AMM command of at
# most 256 KiB maps in the range is a candidate. A poller reads each candidate's field every 2 ms; the first time it
# holds a pointer into BC5_0451_FOLLOW_RANGE (default 860b000000-860b880000, the archive range of u10c), the guest
# threads' write breakpoints move to that object's field and count (bc5_wp451_retarget). A read done by an APR worker is
# not a guest thread and is caught by the ring instead.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""static void Rw451Amm(const CommandBufferState::AmmMapCommand& c, int result);
extern "C" void bc5_rw451_crash(unsigned long r8, unsigned long fault);
""", """static void Rw451Amm(const CommandBufferState::AmmMapCommand& c, int result);
extern "C" void bc5_rw451_crash(unsigned long r8, unsigned long fault);
static void Pg451Amm(const CommandBufferState::AmmMapCommand& c, int result); // exp 0451 (tag pg451)
static void Pg451Read(uint32_t file_id, uint64_t file_offset, uint64_t size, uint64_t destination);
""")
sub("""static void Rw451Read(uint32_t file_id, uint64_t file_offset, uint64_t size, uint64_t destination, const char* how) {
	if (!AprShared::Rw451On()) return;""", """static void Rw451Read(uint32_t file_id, uint64_t file_offset, uint64_t size, uint64_t destination, const char* how) {
	Pg451Read(file_id, file_offset, size, destination); // exp 0451 (tag pg451): off unless BC5_0451_PAGE_WATCH=1
	if (!AprShared::Rw451On()) return;""")
sub("""static void Rw451Amm(const CommandBufferState::AmmMapCommand& c, int result) {
	if (!AprShared::Rw451On()) return;""", """static void Rw451Amm(const CommandBufferState::AmmMapCommand& c, int result) {
	Pg451Amm(c, result); // exp 0451 (tag pg451): off unless BC5_0451_PAGE_WATCH=1
	if (!AprShared::Rw451On()) return;""")

CORE = r'''// exp 0451 (tag pg451): see mkpg451.py
extern "C" void bc5_wp451_retarget(unsigned long long a0, unsigned long long a1); // pthread.cpp (mkpg451p.py)
struct Pg451Cfg {
	bool     on = false, follow = false;
	uint64_t lo = 0x8400000000ull, hi = 0x8700000000ull;
	uint64_t flo = 0x860b000000ull, fhi = 0x860b880000ull;
	uint64_t obj_off = 0, cb = 0, cc = 0; // the object's place in its 64-KiB block, the field and the count (private)
};
static const Pg451Cfg& Pg451() {
	static const Pg451Cfg c = [] {
		Pg451Cfg    k;
		const char* e = std::getenv("BC5_0451_PAGE_WATCH");
		k.on          = e != nullptr && e[0] == '1';
		const char* f = std::getenv("BC5_0451_SYNC_WFOLLOW");
		k.follow      = k.on && f != nullptr && f[0] == '1';
		if (const char* r = std::getenv("BC5_0451_PAGE_RANGE")) std::sscanf(r, "%" SCNx64 "-%" SCNx64, &k.lo, &k.hi);
		if (const char* r = std::getenv("BC5_0451_FOLLOW_RANGE")) std::sscanf(r, "%" SCNx64 "-%" SCNx64, &k.flo, &k.fhi);
		if (const char* o = std::getenv("BC5_0451_OBJ_OFF")) k.obj_off = std::strtoull(o, nullptr, 16);
		uint64_t    ca = 0;
		const char* ce = std::getenv("BC5_0451_CHAIN");
		if (ce == nullptr || std::sscanf(ce, "%" SCNx64 ",%" SCNx64 ",%" SCNx64, &ca, &k.cb, &k.cc) != 3) k.cb = k.cc = 0;
		if (k.on) {
			std::fprintf(stderr, "[bc5] exp 0451 (tag pg451): BC5_0451_PAGE_WATCH=1 (AMM commands and reads over 0x%" PRIx64 "-0x%" PRIx64
			             ", the object's field after each%s; follow watch %s, trigger range 0x%" PRIx64 "-0x%" PRIx64 ")\n",
			             k.lo, k.hi, (k.obj_off != 0 && k.cb != 0) ? "" : " (no BC5_0451_OBJ_OFF or BC5_0451_CHAIN: not read)", k.follow ? "on" : "off", k.flo, k.fhi);
		}
		return k;
	}();
	return c;
}
constexpr uint64_t kPg451Block = 0x10000;
constexpr int      kPg451Per   = 8;
struct Pg451Ev {
	double   t;
	uint32_t kind; // AMM kind, or 100 for a read
	int32_t  result;
	uint64_t va, size, dmem, source;
	uint32_t file_id;
	uint64_t file_off;
	char     thr[16];
	uint64_t block[kPg451Per], back[kPg451Per], field[kPg451Per];
	int      nblock;
};
constexpr uint32_t                 kPg451Ring = 8192;
static Pg451Ev                     g_pg451_ev[kPg451Ring];
static uint64_t                    g_pg451_n = 0;
static std::mutex                  g_pg451_mu;
static std::vector<uint64_t>       g_pg451_cand; // candidate blocks for the follow watch, under g_pg451_mu
static uint64_t                    g_pg451_target = 0;
static int                         g_pg451_retargets = 0;
static void Pg451Fill(Pg451Ev& e) {
	const Pg451Cfg& k = Pg451();
	e.nblock          = 0;
	const uint64_t b0 = e.va & ~(kPg451Block - 1u);
	for (uint64_t b = b0; b < e.va + e.size && e.nblock < kPg451Per; b += kPg451Block) {
		const int i = e.nblock++;
		e.block[i]  = b;
		uint64_t dmem = 0;
		e.back[i]     = (bc5_exp0401_amm_page(b + k.obj_off, &dmem, nullptr, nullptr) & 1) ? dmem : ~0ull;
		e.field[i]    = (k.obj_off != 0 && k.cb != 0) ? Gv451Q(b + k.obj_off + k.cb) : ~3ull;
	}
}
static void Pg451PollerStart();
static void Pg451Amm(const CommandBufferState::AmmMapCommand& c, int result) {
	const Pg451Cfg& k = Pg451();
	if (!k.on || c.va + c.size <= k.lo || c.va >= k.hi) return;
	std::lock_guard g(g_pg451_mu);
	Pg451Ev&        e = g_pg451_ev[g_pg451_n++ % kPg451Ring];
	e.t               = Gv451T();
	e.kind            = static_cast<uint32_t>(c.kind);
	e.result          = result;
	e.va              = c.va;
	e.size            = c.size;
	e.dmem            = c.dmem_offset;
	e.source          = c.source;
	e.file_id         = 0;
	e.file_off        = 0;
	pthread_getname_np(pthread_self(), e.thr, sizeof e.thr);
	Pg451Fill(e);
	if (k.follow && c.size <= 0x40000 && c.kind != AmmCommandKind::Unmap && c.kind != AmmCommandKind::UnmapToPrt) {
		for (uint64_t b = c.va & ~(kPg451Block - 1u); b < c.va + c.size; b += kPg451Block) {
			if (std::find(g_pg451_cand.begin(), g_pg451_cand.end(), b) == g_pg451_cand.end()) {
				if (g_pg451_cand.size() >= 4096) g_pg451_cand.erase(g_pg451_cand.begin());
				g_pg451_cand.push_back(b);
			}
		}
		Pg451PollerStart();
	}
}
static void Pg451Read(uint32_t file_id, uint64_t file_offset, uint64_t size, uint64_t destination) {
	const Pg451Cfg& k = Pg451();
	if (!k.on || destination + size <= k.lo || destination >= k.hi) return;
	std::lock_guard g(g_pg451_mu);
	Pg451Ev&        e = g_pg451_ev[g_pg451_n++ % kPg451Ring];
	e.t               = Gv451T();
	e.kind            = 100;
	e.result          = 0;
	e.va              = destination;
	e.size            = size;
	e.dmem            = 0;
	e.source          = 0;
	e.file_id         = file_id;
	e.file_off        = file_offset;
	pthread_getname_np(pthread_self(), e.thr, sizeof e.thr);
	Pg451Fill(e); // called as the read is done: the field shows the read's bytes
}
static void Pg451Poller() {
	pthread_setname_np(pthread_self(), "bc5-pg451");
	const Pg451Cfg& k = Pg451();
	for (;;) {
		std::this_thread::sleep_for(std::chrono::milliseconds(2));
		std::vector<uint64_t> cand;
		{
			std::lock_guard g(g_pg451_mu);
			cand = g_pg451_cand;
		}
		for (auto it = cand.rbegin(); it != cand.rend(); ++it) { // newest first
			const uint64_t b = *it;
			if (b == g_pg451_target) break; // the current target is newer than every other match
			const uint64_t v = Gv451Q(b + k.obj_off + k.cb);
			if (v < k.flo || v >= k.fhi) continue;
			g_pg451_target = b;
			bc5_wp451_retarget(b + k.obj_off + k.cb, b + k.obj_off + k.cc);
			if (g_pg451_retargets++ < 64) {
				std::fprintf(stderr, "[bc5] exp 0451 (tag pg451): t %.6f follow: the field of block 0x%016" PRIx64 " holds 0x%016" PRIx64 "; write watch moved there\n",
				             Gv451T(), b, v);
			}
			break;
		}
	}
}
static void Pg451PollerStart() { // under g_pg451_mu
	static bool started = false;
	if (started || Pg451().obj_off == 0 || Pg451().cb == 0) return;
	started = true;
	std::thread(Pg451Poller).detach();
}
extern "C" void bc5_pg451_crash(unsigned long rsi) {
	const Pg451Cfg& k = Pg451();
	if (!k.on) return;
	static std::atomic<int> calls {0};
	if (calls.fetch_add(1) != 0) return;
	const double   now   = Gv451T();
	const uint64_t obj   = (k.cc != 0 && rsi >= k.cc) ? rsi - k.cc : 0;
	const uint64_t block = (obj >= k.obj_off) ? ((obj - k.obj_off) & ~(kPg451Block - 1u)) : 0;
	char           b[160];
	Rw451Backing(obj, b, sizeof b);
	std::fprintf(stderr, "[bc5] exp 0451 (tag pg451): crash t %.6f: object 0x%016" PRIx64 " (rsi 0x%lx), block 0x%016" PRIx64 "; field now 0x%016" PRIx64 "; %s; follow target 0x%016" PRIx64
	             " (%d moves)\n", now, obj, rsi, block, obj != 0 ? Gv451Q(obj + k.cb) : 0, b, g_pg451_target, g_pg451_retargets);
	std::unique_lock lk(g_pg451_mu, std::defer_lock);
	for (int i = 0; i < 100 && !lk.try_lock(); i++) std::this_thread::sleep_for(std::chrono::milliseconds(5));
	if (!lk.owns_lock()) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag pg451): the ring's lock stayed busy\n");
		return;
	}
	const uint64_t keep = std::min<uint64_t>(g_pg451_n, kPg451Ring);
	int            shown = 0, recent = 0;
	for (uint64_t i = g_pg451_n - keep; i < g_pg451_n; i++) {
		const Pg451Ev& e = g_pg451_ev[i % kPg451Ring];
		if (block == 0 || e.va + e.size <= block || e.va >= block + kPg451Block) continue;
		int j = -1;
		for (int q = 0; q < e.nblock; q++)
			if (e.block[q] == block) j = q;
		const bool near = now - e.t <= 0.1;
		recent += near ? 1 : 0;
		shown++;
		if (e.kind == 100)
			std::fprintf(stderr, "[bc5] exp 0451 (tag pg451):   t %.6f (%.3f s before)%s read file 0x%08x +0x%" PRIx64 " size 0x%" PRIx64 " -> 0x%016" PRIx64 " on '%s'",
			             e.t, now - e.t, near ? " [<100 ms]" : "", e.file_id, e.file_off, e.size, e.va, e.thr);
		else
			std::fprintf(stderr, "[bc5] exp 0451 (tag pg451):   t %.6f (%.3f s before)%s AMM kind %u va 0x%016" PRIx64 " size 0x%" PRIx64 " dmem 0x%" PRIx64 " source 0x%" PRIx64 " -> 0x%08x on '%s'",
			             e.t, now - e.t, near ? " [<100 ms]" : "", e.kind, e.va, e.size, e.dmem, e.source, static_cast<unsigned>(e.result), e.thr);
		if (j >= 0)
			std::fprintf(stderr, "; after: object page dmem 0x%" PRIx64 ", field 0x%016" PRIx64 "\n", e.back[j], e.field[j]);
		else
			std::fprintf(stderr, "; after: (block beyond the first %d of the event)\n", kPg451Per);
	}
	std::fprintf(stderr, "[bc5] exp 0451 (tag pg451): %d events over the block in the ring (%" PRIu64 " kept of %" PRIu64 "), %d within 100 ms of the crash\n", shown, keep, g_pg451_n,
	             recent);
}
'''
sub("""extern "C" void bc5_gv451_crash(unsigned long rdx, unsigned long rsi, unsigned long r8, unsigned long fault) {
	if (!AprShared::Gv451On()) return;""", CORE + """extern "C" void bc5_gv451_crash(unsigned long rdx, unsigned long rsi, unsigned long r8, unsigned long fault) {
	if (!AprShared::Gv451On()) return;""")
open(out, "wb").write(t.encode("utf-8"))
print("pg451: the crash object's page and the follow watch (BC5_0451_PAGE_WATCH=1, normal only)")
