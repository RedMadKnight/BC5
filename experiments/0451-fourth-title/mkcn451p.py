# BC5 exp 0451 (tag cn451): three watch slots for the armed read, and the moved-watch self-test (u19, normal only).
# usage: python3 -I mkcn451p.py <src/kernel/pthread.cpp after mkhd451p.py> <out>
# See mkcn451.py. With BC5_0451_ARM_READ set, slots up to 2 start on placeholder words (1: the array field, 2: the
# count). The hit lines of moved watches (slots 1 and up) are printed up to the 1024th hit, not only the first 32.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8").replace("\r\n", "\n")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""		if (k == 1 && ar != nullptr && ar[0] != 0) {
			static uint64_t placeholder1 = 0;
			g_wp451_addr[1] = reinterpret_cast<uint64_t>(&placeholder1);
			k               = 2;
		}
""", """		if (ar != nullptr && ar[0] != 0 && k < 3) { // exp 0451 (tag cn451): slot 1 the array field, slot 2 the count
			static uint64_t placeholder3[3] = {0, 0, 0};
			for (; k < 3; k++) {
				g_wp451_addr[k] = reinterpret_cast<uint64_t>(&placeholder3[k]);
			}
		}
""")
sub("""				if (k < 32) {
""", """				if (k < 32 || (hit.widx >= 1 && k < 1024)) { // exp 0451 (tag cn451): moved watches up to the 1024th hit
""")
sub("""static void Wp451Arm(int tid) {
""", """extern "C" int bc5_wp451_selftest(int widx, const char* why); // exp 0451 (tag cn451), below
static void Wp451Arm(int tid) {
""")
sub("""// --- sy451: the per-thread ring
""", """// exp 0451 (tag cn451): move watch `widx` onto a scratch word, write it from this thread, look for the hit, move it
// back. Returns 1 on a hit, 0 on none, -1 when not run.
extern "C" int bc5_wp451_selftest(int widx, const char* why) {
	if (widx < 0 || widx >= Wp451Addrs()) {
		return -1;
	}
	alignas(64) static uint64_t scratch[4] {};
	static std::mutex           m;
	std::lock_guard             g(m);
	const int                   me   = static_cast<int>(syscall(SYS_gettid));
	int                         mine = 0;
	const int                   nb   = std::min(g_wp451_nbuf.load(std::memory_order_acquire), kWp451MaxBuf);
	for (int i = 0; i < nb; i++) {
		const Wp451Buf* b = g_wp451_buf[i].load(std::memory_order_acquire);
		if (b != nullptr && b->tid == me && b->widx == widx) {
			mine++;
		}
	}
	const uint64_t old = g_wp451_addr[widx];
	uint64_t*      w   = &scratch[widx];
	bc5_wp451_retarget1(widx, reinterpret_cast<uint64_t>(w));
	const uint64_t n0 = g_wp451_nhit.load(std::memory_order_acquire);
	__atomic_store_n(w, 0x4510000000000000ull + n0 + 1, __ATOMIC_SEQ_CST);
	bool hit = false;
	int  ms  = 0;
	for (; ms < 200 && !hit && mine > 0; ms += 2) {
		usleep(2000);
		const uint64_t n1 = g_wp451_nhit.load(std::memory_order_acquire);
		for (uint64_t j = n0; j < n1 && j < n0 + kWp451Hits; j++) {
			const Wp451Hit& h = g_wp451_hit[j % kWp451Hits];
			if (h.tid == me && h.widx == widx) {
				hit = true;
			}
		}
	}
	bc5_wp451_retarget1(widx, old);
	char name[32] = "?";
	pthread_getname_np(pthread_self(), name, sizeof(name));
	std::fprintf(stderr, "[bc5] exp 0451 (tag cn451): self-test of moved watch %d (%s) on '%s' tid %d (%d own breakpoint%s): %s\\n", widx, why, name, me,
	             mine, mine == 1 ? "" : "s",
	             mine == 0 ? "NOT RUN, this thread is not watched" : (hit ? "PASS, the write was caught" : "FAIL, no hit in 200 ms"));
	return mine == 0 ? -1 : (hit ? 1 : 0);
}

// --- sy451: the per-thread ring
""")
sub("""static void Sy451ThreadStart() {
	if (Sy451On()) {
		Sy451Self();
	}
""", """static void Sy451ThreadStart() {
	if (Sy451On()) {
		Sy451Self();
		static std::atomic<int> starts {0}; // exp 0451 (tag cn451): the self-test once, on the sixth guest thread
		const char*             st = std::getenv("BC5_0451_WP_SELFTEST");
		if (st != nullptr && st[0] == '1' && starts.fetch_add(1) == 5) {
			for (int w = 1; w < Wp451Addrs(); w++) {
				bc5_wp451_selftest(w, "thread start");
			}
		}
	}
""")
open(out, "wb").write(t.encode("utf-8"))
print("cn451p: three watch slots, the self-test")
