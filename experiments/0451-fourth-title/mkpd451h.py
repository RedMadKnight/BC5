# BC5 exp 0451 (tag pd451): u30's host part, src/libs/bc5LleAgc.cpp after mkfx452h.py. Normal only.
# usage: python3 -I mkpd451h.py <src/libs/bc5LleAgc.cpp after mkfx452h.py> <out>
# Why (u29y, u29u): the gfx job of a frame waits for a compute value (0x1004278bc0 = 0x805) that no compute job was
# ever submitted to write, and no guest queue was held by BC5 for 1 s or more (no "[bc5-q] deferred" line). Compute work
# reaches BC5 only as PM4 in a guest queue ring and a doorbell word the title writes; bc5-ring polls it at 1 kHz. So
# who writes the doorbell, and what woke that thread, decides whether the title or BC5 is late.
# BC5_0451_PRODUCER=1 (off by default):
#   - every poll mirrors each guest queue's doorbell (w), BC5's read pointer (r), the ring size, how long its next IB
#     has been held for a cross-queue wait or a placement;
#   - each doorbell move (bc5-ring sees w change) is kept with the guest threads that woke from a sync call or entered
#     one within 3 ms before it (bc5_pd451_who in pthread.cpp, ls451's data: the call, its object, how long, the guest
#     thread that signalled it), and the title's dcb submits and EOP flip calls go into the same timeline;
#   - at sw451's stall (the 2.5-s mark of a job in flight): every queue's w, r, pending dwords, its last move and its
#     hold, then the timeline of the last 8 s (doorbell moves with their candidates, D and F calls), and for each queue
#     the times of its last 8 moves.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


NS = r"""extern "C" __attribute__((weak)) size_t bc5_pd451_who(unsigned long long now, unsigned long long win, char* out, size_t cap); // pthread.cpp
namespace pd451 { // exp 0451 (tag pd451): see mkpd451h.py
static bool on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_PRODUCER");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag pd451): BC5_0451_PRODUCER=1 (each guest queue's doorbell move with the guest threads that woke just before it; the title's D and F calls in one timeline; all at sw451's stall)\n");
		return b;
	}();
	return v;
}
static uint64_t mono() {
	timespec ts {};
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return static_cast<uint64_t>(ts.tv_sec) * 1000000000ull + static_cast<uint64_t>(ts.tv_nsec);
}
struct Q {
	std::atomic<uint32_t> w {0}, r {0}, n {0};
	std::atomic<uint64_t> moves {0}, def_since {0}, pl_since {0};
	std::atomic<uint64_t> last[8] {};
};
static Q g_q[64];
struct E {
	uint64_t t = 0;
	char     k = 0; // 'M' doorbell move, 'D' dcb submit, 'F' EOP flip call
	int      q = 0;
	uint32_t w = 0, pending = 0;
	uint64_t a = 0;
	char     who[640] {};
};
constexpr uint64_t           kE = 16384; // u30b: 8 s (sw451 fires 4 s after the submit)
static E*                    g_e = nullptr;
static std::atomic<uint64_t> g_n {0};
static std::mutex            g_m;
static void mirror(int q, uint32_t w, uint32_t r, uint32_t n, uint64_t def_since, uint64_t pl_since) {
	if (!on() || q < 0 || q >= 64) return;
	g_q[q].w.store(w, std::memory_order_relaxed), g_q[q].r.store(r, std::memory_order_relaxed), g_q[q].n.store(n, std::memory_order_relaxed);
	g_q[q].def_since.store(def_since, std::memory_order_relaxed), g_q[q].pl_since.store(pl_since, std::memory_order_relaxed);
}
static void ev(char k, int q, uint32_t w, uint32_t pending, uint64_t a) {
	if (!on()) return;
	const uint64_t  now = mono();
	std::lock_guard lk(g_m);
	if (g_e == nullptr) g_e = new (std::nothrow) E[kE];
	if (g_e == nullptr) return;
	E& e = g_e[g_n.load(std::memory_order_relaxed) % kE];
	e.t = now, e.k = k, e.q = q, e.w = w, e.pending = pending, e.a = a, e.who[0] = 0;
	if (k == 'M') {
		if (bc5_pd451_who != nullptr) bc5_pd451_who(now, 3000000ull, e.who, sizeof e.who);
		if (q >= 0 && q < 64) {
			const uint64_t m = g_q[q].moves.fetch_add(1, std::memory_order_relaxed);
			g_q[q].last[m % 8].store(now, std::memory_order_relaxed);
		}
	}
	g_n.fetch_add(1, std::memory_order_release);
}
static void dump(FILE* f) {
	static std::atomic<bool> done {false}; // once: the first of the two records (u30b)
	if (!on() || done.exchange(true)) return;
	const uint64_t now = mono();
	std::fprintf(f, "[bc5] exp 0451 (tag pd451): stall: each guest queue (w doorbell, r BC5's read pointer, in dwords; held: its next IB's hold):\n");
	for (int q = 0; q < 64; q++) {
		const uint32_t n = g_q[q].n.load();
		if (n == 0) continue;
		const uint32_t w = g_q[q].w.load(), r = g_q[q].r.load();
		const uint64_t ds = g_q[q].def_since.load(), ps = g_q[q].pl_since.load(), mv = g_q[q].moves.load();
		char last[200];
		int  o = 0;
		for (uint64_t i = 0; i < 8 && i < mv && o < 180; i++) {
			const uint64_t tt = g_q[q].last[(mv - 1 - i) % 8].load();
			o += std::snprintf(last + o, sizeof last - static_cast<size_t>(o), " -%.1f", tt != 0 && tt <= now ? static_cast<double>(now - tt) / 1e6 : -1.0);
		}
		if (o == 0) std::snprintf(last, sizeof last, " none");
		std::fprintf(f, "[bc5] exp 0451 (tag pd451):   queue %d: w %u r %u, %u dwords pending; %llu moves, the last (ms):%s; held for a cross-queue wait %s%.1f ms, by placement %s%.1f ms\n", q, w, r,
		             (w + n - r) % n, static_cast<unsigned long long>(mv), last, ds != 0 ? "" : "(not) ", ds != 0 ? static_cast<double>(now - ds) / 1e6 : 0.0, ps != 0 ? "" : "(not) ",
		             ps != 0 ? static_cast<double>(now - ps) / 1e6 : 0.0);
	}
	std::lock_guard lk(g_m);
	if (g_e == nullptr) return;
	const uint64_t c = g_n.load();
	std::fprintf(f, "[bc5] exp 0451 (tag pd451): the last 8 s (M doorbell move: queue, w, pending; the guest threads that woke or entered a call within 3 ms before it; D dcb submit; F EOP flip call):\n");
	for (uint64_t i = c > kE ? c - kE : 0; i < c; i++) {
		const E& e = g_e[i % kE];
		if (e.t == 0 || e.t > now || now - e.t > 8000000000ull) continue;
		if (e.k == 'M')
			std::fprintf(f, "[bc5] exp 0451 (tag pd451):   -%.3f ms M q%d w %u (%u pending):%s\n", static_cast<double>(now - e.t) / 1e6, e.q, e.w, e.pending, e.who[0] != 0 ? e.who : " (no guest thread in the window)");
		else
			std::fprintf(f, "[bc5] exp 0451 (tag pd451):   -%.3f ms %c 0x%llx %u\n", static_cast<double>(now - e.t) / 1e6, e.k, static_cast<unsigned long long>(e.a), e.w);
	}
	std::fflush(f);
}
} // namespace pd451
"""
sub("static void queue_consumer_thread() {\n", NS + "static void queue_consumer_thread() {\n")
sub("			const uint32_t r = static_cast<uint32_t>(s.rptr % n);\n			if (w == r) {\n",
    "			const uint32_t r = static_cast<uint32_t>(s.rptr % n);\n"
    "			pd451::mirror(t_queue_idx, w, r, n, s.deferred_since, s.pl_since); // exp 0451 (tag pd451)\n"
    "			if (w == r) {\n")
sub("				if (a109_seen[qi] != w + 1) { a109_seen[qi] = w + 1; a109_door(qi); }\n",
    "				if (a109_seen[qi] != w + 1) { a109_seen[qi] = w + 1; a109_door(qi); pd451::ev('M', qi, w, pending, 0); } // exp 0451 (tag pd451)\n")
sub("	if (bc5_wg451_note != nullptr && std::strstr(kind, \"-state\") == nullptr) bc5_wg451_note(kind[0] == 'a' ? 'A' : 'D', reinterpret_cast<uint64_t>(ib), num_dwords); // exp 0451 (tag wh451)\n",
    "	if (bc5_wg451_note != nullptr && std::strstr(kind, \"-state\") == nullptr) bc5_wg451_note(kind[0] == 'a' ? 'A' : 'D', reinterpret_cast<uint64_t>(ib), num_dwords); // exp 0451 (tag wh451)\n"
    "	if (kind[0] != 'a' && std::strstr(kind, \"-state\") == nullptr) ::Libs::Bc5Gc::SoftCp::pd451::ev('D', -1, num_dwords, 0, reinterpret_cast<uint64_t>(ib)); // exp 0451 (tag pd451)\n")
sub("	if (bc5_wg451_note != nullptr) bc5_wg451_note('F', static_cast<uint64_t>(index), static_cast<uint32_t>(flip_mode)); // exp 0451 (tag wh451)\n",
    "	if (bc5_wg451_note != nullptr) bc5_wg451_note('F', static_cast<uint64_t>(index), static_cast<uint32_t>(flip_mode)); // exp 0451 (tag wh451)\n"
    "	::Libs::Bc5Gc::SoftCp::pd451::ev('F', -1, static_cast<uint32_t>(flip_mode), 0, static_cast<uint64_t>(index)); // exp 0451 (tag pd451)\n")
# u30 (void): the dump sat at the end of u26_stall, after mo451's stack spawn; the fault record ended the game first.
# u30b: first thing in both records, sw451's stall (u26_stall) and the submission timeout's (fr412), once per run.
sub("static void u26_stall(uint64_t label) {\n	static std::atomic<int> n_st {0};\n	const int k = ++n_st;\n	if (k > 4) return;\n",
    "static void u26_stall(uint64_t label) {\n	::Libs::Bc5Gc::SoftCp::pd451::dump(stderr); // exp 0451 (tag pd451): first, once\n"
    "	static std::atomic<int> n_st {0};\n	const int k = ++n_st;\n	if (k > 4) return;\n")
sub("	wf451_waves(\"BC5's record at its submission timeout (fr412)\"); // exp 0451 (tag we451): before the helper's dump\n",
    "	::Libs::Bc5Gc::SoftCp::pd451::dump(stderr); // exp 0451 (tag pd451): first, once\n"
    "	wf451_waves(\"BC5's record at its submission timeout (fr412)\"); // exp 0451 (tag we451): before the helper's dump\n")
open(out, "wb").write(t.encode("utf-8"))
print("pd451h: guest queue doorbells, their producers and the title's D/F calls in one timeline, at sw451's stall")
