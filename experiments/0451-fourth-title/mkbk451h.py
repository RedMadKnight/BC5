# BC5 exp 0451 (tag bk451): u84's block watch, host part, src/libs/bc5LleAgc.cpp (after mkeo451h.py).
# usage: python3 -I mkbk451h.py <bc5LleAgc.cpp> <out>
#
# Why (u82b): #1809 ran with 0x6bd in its submitted copy (cr451) and finished, yet its label read 0x6bc at the stop.
# Either the release never reached memory, or a later write took the label back. Neither mg451 nor the ledger sees
# GPU-side or in-place writers.
# bk451 (BC5_0451_BLOCK_WATCH=1, catcher, normal only, compiled out of lean; off in code). The tag is bk451 because
# bw451 is taken (mkbw451b.py).
#   - Watched pages, taken at run time, once a second: first the pages a job waits on that a RELEASE_MEM also writes
#     (the backend's gp451 page map), then the soft CP's busiest data-release pages; 16 at most. No address in code.
#   - A poller thread (bc5-bk451) reads the watched pages every 100 us or so and keeps every change of a 32-bit word
#     (time, address, old, new) in a ring of the last 65536 changes. It also keeps the changes of the backend's sm451
#     marks (which job's prologue began on which ring). The backend reports job finishes (slot, kernel seq, ok).
#   - The soft CP's memory writes (cw107's hook: release/EOP data, WRITE_DATA, COPY_DATA, COND_WRITE) to a watched
#     page are kept with time, value, site and thread.
#   - Every step back (new < old by less than 2^16, not a clear to 0) is printed at once, with the jobs that began or finished in the
#     5 ms before it and the soft CP writes to that address in that window (or "none").
#   - At sw451's stall and at the kernel's first line, the ring is written to a file under captures/faults. The
#     backend's wg451 record asks for the last 16 changes of its first unmet wait's label.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


BK = r'''#ifndef BC5_LEAN
// exp 0451 (u84, tag bk451): see mkbk451h.py
extern "C" __attribute__((weak)) int bc5_bk451_marks(uint64_t* id, int* ring, uint64_t* seq, int max); // the backend's
extern "C" __attribute__((weak)) int bc5_bk451_pages(uint64_t* pg, int max);                         // the backend's: waited on and released
namespace bk451 {
static bool on() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_BLOCK_WATCH");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
		std::fprintf(stderr, "[bc5] exp 0451 (u84, tag bk451): BC5_0451_BLOCK_WATCH=%d (1: the label pages the releases hit are polled; every change kept, every step back printed with its jobs and CPU writers)\n", v ? 1 : 0);
		return v;
	}();
	return b;
}
static inline uint64_t now() {
	return static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());
}
constexpr int    kPages = 16, kMarks = 16;
constexpr size_t kCh = 65536, kCw = 8192, kEv = 8192;
struct Ch {
	uint64_t t = 0, a = 0;
	uint32_t o = 0, n = 0;
};
struct Cw {
	uint64_t t = 0, a = 0, v = 0;
	uint32_t site = 0;
	char     thr[16] = {};
};
struct Ev { // 0: a prologue began (ring, id, seq); 1: a job finished (slot in ring, kernel seq in seq, ok in id)
	uint64_t t = 0, id = 0, seq = 0;
	int      kind = 0, ring = 0;
};
static std::mutex                             g_cmu;  // the candidate pages
static std::unordered_map<uint64_t, uint64_t> g_cand; // page -> data releases seen
static std::unordered_set<uint64_t>            g_dropped; // pages that could not be read: never watched again
static std::atomic<uint64_t>                  g_page[kPages];
static Ch                                     g_ch[kCh];
static Cw                                     g_cw[kCw];
static Ev                                     g_ev[kEv];
static std::atomic<uint64_t>                  g_nch {0}, g_ncw {0}, g_nev {0}, g_back {0};
static std::mutex                             g_dmu; // dumps and step-back prints
static std::atomic<bool>                      g_started {false};
static bool watched(uint64_t a) {
	const uint64_t pg = a & ~0xfffull;
	for (int i = 0; i < kPages; i++)
		if (g_page[i].load(std::memory_order_relaxed) == pg) return true;
	return false;
}
static void poller();
// a data release the soft CP saw (run by the GPU or not): its page is a candidate
static void release(uint64_t a, uint32_t data_sel) {
	if (a == 0 || (data_sel != 1 && data_sel != 2) || !on()) return;
	{
		std::lock_guard lk(g_cmu);
		if (g_cand.size() < 4096 && g_dropped.count(a & ~0xfffull) == 0) g_cand[a & ~0xfffull]++;
	}
	bool f = false;
	if (g_started.compare_exchange_strong(f, true)) std::thread(poller).detach();
}
// cw107's hook: a soft CP write
static void cpu(uint64_t a, uint64_t v, uint32_t site) {
	if (!on() || !watched(a)) return;
	const uint64_t k = g_ncw.fetch_add(1);
	Cw&            e = g_cw[k % kCw];
	e.t = now(), e.a = a, e.v = v, e.site = site;
	pthread_getname_np(pthread_self(), e.thr, sizeof(e.thr));
}
static void ev(int kind, int ring, uint64_t id, uint64_t seq) {
	const uint64_t k = g_nev.fetch_add(1);
	Ev&            e = g_ev[k % kEv];
	e.t = now(), e.kind = kind, e.ring = ring, e.id = id, e.seq = seq;
}
static void step_back(uint64_t t, uint64_t a, uint32_t o, uint32_t n) {
	const uint64_t b = ++g_back;
	if (b > 256 && (b & (b - 1)) != 0) return;
	std::lock_guard lk(g_dmu);
	std::string s;
	char        x[160];
	const uint64_t ne = g_nev.load();
	for (uint64_t i = ne > kEv ? ne - kEv : 0; i < ne; i++) {
		const Ev& e = g_ev[i % kEv];
		if (e.t > t || t - e.t > 5000000ull) continue;
		if (e.kind == 0)
			std::snprintf(x, sizeof x, "; began ring %d #%" PRIu64 " (seq %" PRIu64 ") %.3f ms before", e.ring, e.id, e.seq, static_cast<double>(t - e.t) / 1e6);
		else
			std::snprintf(x, sizeof x, "; finished slot %d seq %" PRIu64 "%s %.3f ms before", e.ring, e.seq, e.id != 0 ? "" : " (not ok)", static_cast<double>(t - e.t) / 1e6);
		if (s.size() < 1500) s += x;
	}
	std::string c;
	const uint64_t nc = g_ncw.load();
	for (uint64_t i = nc > kCw ? nc - kCw : 0; i < nc; i++) {
		const Cw& e = g_cw[i % kCw];
		if (e.a != a || e.t > t + 1000000ull || t - e.t > 5000000ull) continue; // the poller sees a CPU write up to ~1 ms late
		std::snprintf(x, sizeof x, "; site %u value 0x%" PRIx64 " by %.16s %.3f ms before", e.site, e.v, e.thr, (static_cast<double>(t) - static_cast<double>(e.t)) / 1e6);
		if (c.size() < 800) c += x;
	}
	std::fprintf(stderr, "[bc5] exp 0451 (u84, tag bk451): STEP BACK #%" PRIu64 " at 0x%" PRIx64 ": 0x%x -> 0x%x; jobs in the 5 ms before: %s; soft CP writes to it: %s\n", b, a, o, n,
	             s.empty() ? "none" : s.c_str() + 2, c.empty() ? "none" : c.c_str() + 2);
}
static void poller() {
	pthread_setname_np(pthread_self(), "bc5-bk451");
	static uint32_t shadow[kPages][1024];
	bool            primed[kPages] = {};
	uint64_t        last_pick = 0, mk_id[kMarks] = {}, mk_seq[kMarks] = {};
	int             mk_ring[kMarks] = {};
	uint64_t        mk_last[kMarks] = {};
	const pid_t     self = getpid();
	std::fprintf(stderr, "[bc5] exp 0451 (u84, tag bk451): the poller runs (pages read through process_vm_readv)\n");
	for (;;) {
		const uint64_t t = now();
		if (t - last_pick > 1000000000ull) { // the 4 pages with the most data releases
			last_pick = t;
			std::vector<std::pair<uint64_t, uint64_t>> v;
			{
				std::lock_guard lk(g_cmu);
				v.assign(g_cand.begin(), g_cand.end());
			}
			std::sort(v.begin(), v.end(), [](const auto& x, const auto& y) { return x.second > y.second; });
			if (bc5_bk451_pages != nullptr) { // first the pages a job waits on that a RELEASE_MEM writes (the backend's map); the soft CP's count after
				uint64_t bp[64];
				const int m = bc5_bk451_pages(bp, 64);
				if (m >= 0) {
					std::vector<std::pair<uint64_t, uint64_t>> w2;
					{
						std::lock_guard lk(g_cmu);
						for (int q = 0; q < m; q++)
							if (g_dropped.count(bp[q]) == 0) w2.emplace_back(bp[q], ~0ull);
					}
					for (const auto& e : v)
						if (std::find_if(w2.begin(), w2.end(), [&](const auto& x) { return x.first == e.first; }) == w2.end()) w2.push_back(e);
					v.swap(w2);
				}
			}
			for (int i = 0; i < kPages; i++) {
				const uint64_t pg = i < static_cast<int>(v.size()) ? v[static_cast<size_t>(i)].first : 0;
				if (g_page[i].load() != pg) {
					g_page[i].store(pg);
					primed[i] = false;
					if (pg != 0) std::fprintf(stderr, "[bc5] exp 0451 (u84, tag bk451): page %d now 0x%" PRIx64 " (%" PRIu64 " data releases seen)\n", i, pg, v[static_cast<size_t>(i)].second);
				}
			}
		}
		for (int i = 0; i < kPages; i++) {
			const uint64_t pg = g_page[i].load(std::memory_order_relaxed);
			if (pg == 0) continue;
			static uint32_t w[1024]; // the page read through process_vm_readv on our own pid: an unmapped page fails soft
			struct iovec    lv {w, sizeof w}, rv {reinterpret_cast<void*>(pg), sizeof w};
			if (process_vm_readv(self, &lv, 1, &rv, 1, 0) != static_cast<ssize_t>(sizeof w)) {
				std::fprintf(stderr, "[bc5] exp 0451 (u84, tag bk451): page 0x%" PRIx64 " is no longer readable (errno %d): dropped\n", pg, errno);
				g_page[i].store(0);
				std::lock_guard lk(g_cmu);
				g_cand.erase(pg);
				g_dropped.insert(pg);
				continue;
			}
			if (!primed[i]) {
				for (int k = 0; k < 1024; k++) shadow[i][k] = w[k];
				primed[i] = true;
				continue;
			}
			for (int k = 0; k < 1024; k++) {
				const uint32_t n = w[k];
				if (n == shadow[i][k]) continue;
				const uint32_t o = shadow[i][k];
				shadow[i][k]     = n;
				const uint64_t a = pg + 4ull * static_cast<uint64_t>(k);
				const uint64_t c = g_nch.fetch_add(1);
				g_ch[c % kCh]    = Ch {t, a, o, n};
				if (n != 0 && n < o && o - n < 0x10000u) step_back(t, a, o, n); // a counter going back by less than 2^16; a clear to 0 or a jump is kept, not printed
			}
		}
		if (bc5_bk451_marks != nullptr) { // the sm451 marks: which prologue began on which ring
			const int m = bc5_bk451_marks(mk_id, mk_ring, mk_seq, kMarks);
			for (int r = 0; r < m && r < kMarks; r++)
				if (mk_id[r] != 0 && mk_id[r] != mk_last[r]) {
					mk_last[r] = mk_id[r];
					ev(0, mk_ring[r], mk_id[r], mk_seq[r]);
				}
		}
		std::this_thread::sleep_for(std::chrono::microseconds(100));
	}
}
static void hist(FILE* f, uint64_t a, int n) {
	const uint64_t nc = g_nch.load();
	std::vector<Ch> v;
	for (uint64_t i = nc; i > (nc > kCh ? nc - kCh : 0) && static_cast<int>(v.size()) < n; i--) {
		const Ch& e = g_ch[(i - 1) % kCh];
		if (e.a == a) v.push_back(e);
	}
	const uint64_t t = now();
	std::fprintf(f, "bk451: the last %zu changes of 0x%" PRIx64 " seen by the block watch (newest first)%s\n", v.size(), a, watched(a) ? "" : "; NOT a watched page now");
	for (const Ch& e : v) std::fprintf(f, "  %.3f ms ago: 0x%x -> 0x%x%s\n", static_cast<double>(t - e.t) / 1e6, e.o, e.n, e.n != 0 && e.n < e.o && e.o - e.n < 0x10000u ? "  STEP BACK" : "");
}
static void dump(const char* why) {
	if (!on() || !g_started.load()) return;
	std::lock_guard lk(g_dmu);
	const char* home = std::getenv("HOME");
	char        path[512];
	std::snprintf(path, sizeof path, "%s/bc5-data/captures/faults/bk451-%d-%" PRIu64 ".txt", home != nullptr ? home : ".", static_cast<int>(getpid()), now() / 1000000ull);
	FILE*          f  = std::fopen(path, "w");
	const uint64_t nc = g_nch.load(), nw = g_ncw.load(), ne = g_nev.load(), t = now();
	std::fprintf(stderr, "[bc5] exp 0451 (u84, tag bk451): %s: %" PRIu64 " changes, %" PRIu64 " step backs, %" PRIu64 " soft CP writes to watched pages, %" PRIu64 " job events; the ring in %s\n", why, nc, g_back.load(), nw, ne,
	             f != nullptr ? path : "(no file)");
	if (f == nullptr) return;
	std::fprintf(f, "bk451 at %s\npages:", why);
	for (int i = 0; i < kPages; i++) std::fprintf(f, " 0x%" PRIx64, g_page[i].load());
	std::fprintf(f, "\n=== changes (oldest first): ms ago, address, old -> new\n");
	for (uint64_t i = nc > kCh ? nc - kCh : 0; i < nc; i++) {
		const Ch& e = g_ch[i % kCh];
		std::fprintf(f, "%.3f 0x%" PRIx64 " 0x%x -> 0x%x%s\n", static_cast<double>(t - e.t) / 1e6, e.a, e.o, e.n, e.n != 0 && e.n < e.o && e.o - e.n < 0x10000u ? " BACK" : "");
	}
	std::fprintf(f, "=== soft CP writes to watched pages (oldest first): ms ago, address, value, site, thread\n");
	for (uint64_t i = nw > kCw ? nw - kCw : 0; i < nw; i++) {
		const Cw& e = g_cw[i % kCw];
		std::fprintf(f, "%.3f 0x%" PRIx64 " 0x%" PRIx64 " %u %.16s\n", (static_cast<double>(t) - static_cast<double>(e.t)) / 1e6, e.a, e.v, e.site, e.thr);
	}
	std::fprintf(f, "=== job events (oldest first): ms ago, began ring #id seq | finished slot seq ok\n");
	for (uint64_t i = ne > kEv ? ne - kEv : 0; i < ne; i++) {
		const Ev& e = g_ev[i % kEv];
		if (e.kind == 0)
			std::fprintf(f, "%.3f began ring %d #%" PRIu64 " seq %" PRIu64 "\n", static_cast<double>(t - e.t) / 1e6, e.ring, e.id, e.seq);
		else
			std::fprintf(f, "%.3f finished slot %d seq %" PRIu64 " %s\n", static_cast<double>(t - e.t) / 1e6, e.ring, e.seq, e.id != 0 ? "ok" : "not ok");
	}
	std::fclose(f);
}
} // namespace bk451
extern "C" void bc5_bk451_job_end(uint32_t slot, uint64_t seq, int ok) { // the backend's job finishes
	if (bk451::on() && bk451::g_started.load()) bk451::ev(1, static_cast<int>(slot), ok != 0 ? 1 : 0, seq);
}
extern "C" void bc5_bk451_label(FILE* f, uint64_t a) { // wg451's record: the first unmet wait's label
	if (!bk451::on() || !bk451::g_started.load()) return;
	if (f != nullptr) bk451::hist(f, a, 16);
	bk451::hist(stderr, a, 16);
}
#else
namespace bk451 {
static inline void release(uint64_t, uint32_t) {}
static inline void dump(const char*) {}
} // namespace bk451
#endif
'''

sub("#include <linux/udmabuf.h> // exp 0452 (tag wl452)\n",
    "#include <linux/udmabuf.h> // exp 0452 (tag wl452)\n"
    "#include <thread> // exp 0451 (u84, tag bk451)\n#include <unordered_map>\n#include <algorithm>\n#include <atomic>\n#include <mutex>\n#include <string>\n#include <chrono>\n#include <unistd.h>\n#include <unordered_set>\n#include <cerrno>\n#include <sys/types.h>\n#include <sys/uio.h>\n")
A = "#ifndef BC5_LEAN // exp 0448 (tag ln448): a diagnostic, not in lean\n// exp 0439 (tag cw107): the soft CP's writes into guest memory, the last 1,024 (see mkcw107.py)\n"
sub(A, BK + A)
sub("\tbc5_ct451_cpu_write(addr, value, site); // exp 0451 (tag ct451)\n",
    "\tbc5_ct451_cpu_write(addr, value, site); // exp 0451 (tag ct451)\n"
    "\tbk451::cpu(addr, value, site); // exp 0451 (u84, tag bk451)\n")
sub("\tconst uint32_t lo = p[5], hi = p[6];\n",
    "\tconst uint32_t lo = p[5], hi = p[6];\n"
    "\tbk451::release(a, data_sel); // exp 0451 (u84, tag bk451): its page is a candidate\n")
sub("\t\t\t\tbc5_gp451_stall(); // exp 0451 (tag gp451)\n",
    "\t\t\t\tbc5_gp451_stall(); // exp 0451 (tag gp451)\n"
    "\t\t\t\tLibs::Bc5Gc::SoftCp::bk451::dump(\"sw451's stall\"); // exp 0451 (u84, tag bk451): the namespace is SoftCp's\n")
sub("\tpw451_at(\"the kernel's first line\", 'k'); // exp 0451 (u83, tag pw451): the CP's position, after the waves\n",
    "\tpw451_at(\"the kernel's first line\", 'k'); // exp 0451 (u83, tag pw451): the CP's position, after the waves\n"
    "\tLibs::Bc5Gc::SoftCp::bk451::dump(\"the kernel's first line\"); // exp 0451 (u84, tag bk451): the namespace is SoftCp's\n")

open(out, "wb").write(t.encode("utf-8"))
print("bk451h: the label pages polled, every change kept, step backs printed with jobs and CPU writers (BC5_0451_BLOCK_WATCH)")
