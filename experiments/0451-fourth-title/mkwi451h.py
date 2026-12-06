# BC5 exp 0451 (tag wi451): u29h's host part, bc5LleAgc.cpp after mkwh451h.py. Normal only. BC5_0451_LOOP_WHY=1.
# usage: python3 -I mkwi451h.py <src/libs/bc5LleAgc.cpp after mkwh451h.py> <out>
# Why (u29g): the CP stood at rc451's hook on the title's REWIND; the title's render thread made no submit after it and
# slept in a guest-side loop. What does that loop wait for? At the record, after wg451's (bc5_wg451_fire):
#   - the ring's owner (the backend's bc5_wi451_owner: the title's last dcb submitter before the oldest unbuilt hook)
#     and the last EOP flip caller are sampled 20 times over about 200 ms: a real-time signal (SIGRTMIN+11, unused
#     by the host: libKernel takes +3, xw439 took +7) stops the thread for a moment; its handler copies the registers
#     and 4 KiB of stack (process_vm_readv, async-signal-safe). Each sample: RIP, the registers, the stack's return
#     addresses into executable maps (guest code: anonymous or memfd maps; host: file and offset), ls451's call state.
#     The interrupted sleep returns early (nanosleep's EINTR): the loop runs a few more rounds, nothing else.
#   - for each guest return address: 768 bytes of code around it to a private file (faults/wi451-code-*.bin, for the
#     disassembly kept private), the rip-relative loads and compares in that code with their targets read twice 50 ms
#     apart, and 32 bytes at each register value of the last sample that points into readable data; the last
#     sample's stack to faults/wi451-stack-*.bin.
#   - the flips: ef439's open requests and early markers, each buffer's flip label, pending, posted and marked
#     counts, and every completion queue's items (fences, posts, the item in hand): does a flip wait behind the
#     stalled gfx ring?
#   - video out (mkwi451v.py): the flip queue's requests, counters and the last event deliveries.
#   - sw451's "stands at" line marks an equal-wait whose counter is already past its reference (u29g: such a wait
#     was named while the CP had gone by it).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("#include <signal.h>       // exp 0439 (tag xw439): SIGRTMIN+7\n",
    "#include <signal.h>       // exp 0439 (tag xw439): SIGRTMIN+7\n"
    "#include <sys/uio.h>      // exp 0451 (tag wi451): process_vm_readv\n"
    "#include <ucontext.h>     // exp 0451 (tag wi451): the sampled registers\n")

# sw451: an equal-wait on a counter that has gone past it
sub(r'''" value now 0x%" PRIx64 " (CPU view); queued APR/AMM buffers that write it: %zu%s\n",''',
    r'''" value now 0x%" PRIx64 " (CPU view)%s; queued APR/AMM buffers that write it: %zu%s\n",''')
sub("w.label, w.fn, w.ref, w.mask, w.cur, na, apr);",
    "w.label, w.fn, w.ref, w.mask, w.cur,\n"
    "\t\t\t\t\t             w.fn == 3 && ((w.cur - w.ref) & w.mask) != 0 && ((w.cur - w.ref) & w.mask) < 0x10000 ? \": PASSED, an equal-wait on a counter now past its reference (the CP went by it when they were equal): not the standing wait (exp 0451, tag wi451)\" : \"\",\n"
    "\t\t\t\t\t             na, apr);")

FL = r"""#ifndef BC5_LEAN
// exp 0451 (tag wi451): the flips and the completion queues at the record (see mkwi451h.py)
static void wi451_flips(FILE* f) {
	const uint64_t now = SoftCp::now_ns();
	const char*    dfr = std::getenv("BC5_DIRECT_FLIP_DEFER");
	std::fprintf(f, "=== flips (ef439 %s) and completion queues; BC5_DIRECT_FLIP_DEFER=%s\n", ef_on() ? "on" : "off", dfr != nullptr ? dfr : "(unset)");
	{
		std::unique_lock lk(g_ef_mu, std::defer_lock);
		for (int i = 0; i < 1000 && !lk.try_lock(); i++) std::this_thread::sleep_for(std::chrono::milliseconds(1));
		if (!lk.owns_lock()) std::fprintf(f, "ef439's lock not free in 1 s\n");
		else {
			std::fprintf(f, "open flip requests %zu (call order):", g_ef_reqs.size());
			for (const EfReq& r: g_ef_reqs)
				std::fprintf(f, " [buffer %d %s%s, %.1f ms ago]", r.i, r.matched ? "matched" : "open", r.before ? " before-call" : "", static_cast<double>(now - r.t_call) / 1e6);
			std::fprintf(f, "\nearly markers (buffers 0-15):");
			for (int b = 0; b < 16; b++) std::fprintf(f, " %d", g_ef_early[b]);
			std::fputc('\n', f);
		}
	}
	const uint64_t l0 = reinterpret_cast<uint64_t>(&g_labels[0]);
	for (int b = 0; b < 16; b++) {
		const uint64_t lv = *reinterpret_cast<const volatile uint64_t*>(l0 + 8u * static_cast<uint64_t>(b));
		if (lv == 0 && g_flip_pending[b].load() == 0 && g_ep448_queued[b].load() == 0 && g_ef_marked[b].load() == 0 && g_fs448_set[b].load() == 0) continue;
		std::fprintf(f, "buffer %d: flip label at 0x%" PRIx64 " = 0x%" PRIx64 ", pending %d, queued posts %d, marked %d, marker writes %" PRIu64 ", clears %" PRIu64 "\n", b, l0 + 8u * static_cast<uint64_t>(b), lv,
		             g_flip_pending[b].load(), g_ep448_queued[b].load(), g_ef_marked[b].load(), g_fs448_set[b].load(), g_fs448_clr[b].load());
	}
	std::fprintf(f, "completion queue items in all: %" PRIu64 "\n", static_cast<uint64_t>(g_cq_items.load()));
	for (int c = 0; c < 2 * kCs448Classes; c++) {
		Cq&               q = g_cqs[c];
		std::unique_lock lk(q.mutex, std::defer_lock);
		for (int i = 0; i < 100 && !lk.try_lock(); i++) std::this_thread::sleep_for(std::chrono::milliseconds(1));
		if (!lk.owns_lock()) {
			std::fprintf(f, "queue %d (source %d, class %d): lock not free in 100 ms\n", c, c % 2, c / 2);
			continue;
		}
		if (q.items.empty() && q.work_ring == -2) continue;
		size_t fences = 0, posts = 0;
		for (const CqItem& it: q.items) fences += it.fence ? 1 : 0, posts += it.fence ? 0 : 1;
		std::fprintf(f, "queue %d (source %d, class %d%s): %zu items (%zu job fences, %zu posts); in hand: %s", c, c % 2, c / 2, c / 2 == 0 ? ", graphics" : "", q.items.size(), fences, posts,
		             q.work_ring == -2 ? "nothing" : q.work_ring == -3 ? "a post" : "a job");
		if (q.work_ring >= 0) std::fprintf(f, " (ring %d seq %" PRIu64 ")", q.work_ring, q.work_seq);
		if (!q.items.empty()) {
			const CqItem& h = q.items.front();
			if (h.fence) std::fprintf(f, "; the front: a job fence, ring %d seq %" PRIu64, h.job.cs448_ring, h.job.seq);
			else std::fprintf(f, "; the front: a post");
		}
		std::size_t i = 0;
		for (const CqItem& it: q.items) {
			if (!it.fence) {
				std::fprintf(f, "; the first post is item %zu, behind %zu job fences", i, i);
				break;
			}
			i++;
		}
		std::fputc('\n', f);
	}
	std::fflush(f);
}
#endif
static void drain() {
	chain_flush(5); // ADR 0010
"""
sub("static void drain() {\n\tchain_flush(5); // ADR 0010\n", FL)

SM = r"""// exp 0451 (tag wi451): the ring owner's loop at the record (see mkwi451h.py)
extern "C" __attribute__((weak)) int  bc5_wi451_owner(int* flip_tid);                                                  // the backend's
extern "C" __attribute__((weak)) int  bc5_wi451_ls(int tid, char* out, unsigned long n, unsigned long long* calls); // pthread.cpp
extern "C" __attribute__((weak)) void bc5_wi451_vo(FILE* f);                                                           // videoOut.cpp
static void wi451_flips(FILE* f); // below
namespace wi451 {
constexpr int kN = 20;
struct Smp {
	uint64_t      g[NGREG];
	unsigned char stk[4096];
	long          nstk;
};
static Smp              g_smp[kN];
static std::atomic<int> g_want {-1}, g_got {-1};
static void handler(int, siginfo_t*, void* ucv) {
	const int i = g_want.load();
	if (i < 0 || i >= kN) return;
	const ucontext_t* u = static_cast<const ucontext_t*>(ucv);
	for (int r = 0; r < NGREG; r++) g_smp[i].g[r] = static_cast<uint64_t>(u->uc_mcontext.gregs[r]);
	struct iovec lo {g_smp[i].stk, sizeof g_smp[i].stk}, re {reinterpret_cast<void*>(g_smp[i].g[REG_RSP]), sizeof g_smp[i].stk};
	g_smp[i].nstk = static_cast<long>(syscall(SYS_process_vm_readv, getpid(), &lo, 1, &re, 1, 0));
	g_got.store(i);
}
struct Map {
	uint64_t    s = 0, e = 0, off = 0;
	bool        r = false, w = false, x = false;
	std::string path;
};
static std::vector<Map> maps() {
	std::vector<Map> v;
	FILE*            m = std::fopen("/proc/self/maps", "r");
	if (m == nullptr) return v;
	char line[1024];
	while (std::fgets(line, sizeof line, m) != nullptr) {
		unsigned long long s = 0, e = 0, o = 0, in = 0;
		char               perms[8] = "";
		unsigned           dmaj = 0, dmin = 0;
		int                used = 0;
		if (std::sscanf(line, "%llx-%llx %7s %llx %x:%x %llu %n", &s, &e, perms, &o, &dmaj, &dmin, &in, &used) < 7) continue;
		Map x;
		x.s = s, x.e = e, x.off = o, x.r = perms[0] == 'r', x.w = perms[1] == 'w', x.x = perms[2] == 'x';
		x.path = std::string(line + used);
		while (!x.path.empty() && (x.path.back() == '\n' || x.path.back() == ' ')) x.path.pop_back();
		v.push_back(x);
	}
	std::fclose(m);
	return v;
}
static const Map* find(const std::vector<Map>& v, uint64_t a) {
	for (const Map& m: v)
		if (a >= m.s && a < m.e) return &m;
	return nullptr;
}
static bool guest_code(const Map* m) { return m != nullptr && m->x && (m->path.empty() || m->path.rfind("/memfd:", 0) == 0); }
static bool rdm(uint64_t a, void* o, size_t n) {
	struct iovec lo {o, n}, re {reinterpret_cast<void*>(a), n};
	return syscall(SYS_process_vm_readv, getpid(), &lo, 1, &re, 1, 0) == static_cast<long>(n);
}
static std::string where(const std::vector<Map>& v, uint64_t a) {
	const Map* m = find(v, a);
	char       s[512];
	if (m == nullptr) std::snprintf(s, sizeof s, "unmapped");
	else if (guest_code(m)) std::snprintf(s, sizeof s, "GUEST code (map 0x%llx-0x%llx +0x%llx%s%s)", static_cast<unsigned long long>(m->s), static_cast<unsigned long long>(m->e),
	                                      static_cast<unsigned long long>(a - m->s), m->path.empty() ? "" : " ", m->path.c_str());
	else std::snprintf(s, sizeof s, "%s %s+0x%llx", m->x ? "host code" : "data", m->path.empty() ? "(anonymous)" : m->path.c_str(), static_cast<unsigned long long>(a - m->s + m->off));
	return s;
}
static const char* const kReg[NGREG] = {"r8", "r9", "r10", "r11", "r12", "r13", "r14", "r15", "rdi", "rsi", "rbp", "rbx", "rdx", "rax", "rcx", "rsp", "rip", "efl", "csgsfs", "err", "trapno", "oldmask", "cr2"};
// the rip-relative loads and compares of a code window (a length-light scan: 66/REX prefix, mov/cmp/test/movzx forms)
static void riprel(FILE* f, uint64_t base, uint64_t ra, const unsigned char* c, size_t n, const std::vector<Map>& mp) {
	struct T {
		uint64_t      at, tgt;
		unsigned      op, mrm;
		unsigned char v1[16];
	};
	std::vector<T> ts;
	for (size_t p = 0; p + 7 < n && ts.size() < 48; p++) {
		size_t q = p;
		if (c[q] == 0x66) q++;
		if ((c[q] & 0xf0u) == 0x40u) q++;
		unsigned op = c[q];
		size_t   ol = 1;
		if (op == 0x0f && q + 1 < n) op = 0x100u | c[q + 1], ol = 2;
		size_t imm = 0;
		switch (op) {
		case 0x8b: case 0x3b: case 0x39: case 0x85: case 0x38: case 0x3a: case 0x8a: case 0x84: case 0x1b6: case 0x1b7: case 0x1be: case 0x1bf: imm = 0; break;
		case 0x83: case 0x80: case 0xf6: imm = 1; break;
		case 0x81: imm = 4; break;
		default: continue;
		}
		if (q + ol >= n) continue;
		const unsigned mrm = c[q + ol];
		if ((mrm & 0xc7u) != 0x05u) continue;
		if (op == 0xf6 && ((mrm >> 3) & 7u) != 0) continue;
		if ((op == 0x83 || op == 0x81 || op == 0x80) && ((mrm >> 3) & 7u) != 7) continue; // cmp
		const size_t d = q + ol + 1;
		if (d + 4 + imm > n) continue;
		int32_t disp = 0;
		std::memcpy(&disp, c + d, 4);
		T t {};
		t.at = base + p, t.tgt = base + d + 4 + imm + static_cast<int64_t>(disp), t.op = op, t.mrm = mrm;
		const Map* m = find(mp, t.tgt);
		if (m == nullptr || m->x || !rdm(t.tgt, t.v1, 16)) continue;
		ts.push_back(t);
	}
	std::this_thread::sleep_for(std::chrono::milliseconds(50));
	std::fprintf(f, "  rip-relative loads/compares near 0x%llx (%zu, a heuristic scan; targets read now and 50 ms later):\n", static_cast<unsigned long long>(ra), ts.size());
	for (const T& t: ts) {
		unsigned char v2[16] {};
		const bool    ok = rdm(t.tgt, v2, 16);
		std::fprintf(f, "    at 0x%llx (ra%+lld): op 0x%x modrm 0x%02x -> 0x%llx (%s):", static_cast<unsigned long long>(t.at), static_cast<long long>(t.at - ra), t.op, t.mrm,
		             static_cast<unsigned long long>(t.tgt), where(mp, t.tgt).c_str());
		for (int i = 0; i < 16; i++) std::fprintf(f, "%s%02x", i == 0 ? " " : (i % 4 == 0 ? " " : ""), t.v1[i]);
		std::fprintf(f, "%s", ok && std::memcmp(t.v1, v2, 16) == 0 ? " (unchanged)" : " -> ");
		if (ok && std::memcmp(t.v1, v2, 16) != 0)
			for (int i = 0; i < 16; i++) std::fprintf(f, "%s%02x", i % 4 == 0 && i != 0 ? " " : "", v2[i]);
		std::fputc('\n', f);
	}
}
static void sample(FILE* f, int tid, const char* role, const std::string& stem) {
	char cm[32] = "?";
	{
		char p[64];
		std::snprintf(p, sizeof p, "/proc/self/task/%d/comm", tid);
		if (FILE* c = std::fopen(p, "r")) {
			if (std::fgets(cm, sizeof cm, c) != nullptr) cm[std::strcspn(cm, "\n")] = 0;
			std::fclose(c);
		}
	}
	char               ls[320] = "(no ls451)";
	unsigned long long c0 = 0, c1 = 0;
	if (bc5_wi451_ls != nullptr) bc5_wi451_ls(tid, ls, sizeof ls, &c0);
	char wchan[96] = "?";
	{
		char p[64];
		std::snprintf(p, sizeof p, "/proc/self/task/%d/wchan", tid);
		if (FILE* c = std::fopen(p, "r")) {
			if (std::fgets(wchan, sizeof wchan, c) == nullptr) std::snprintf(wchan, sizeof wchan, "?");
			std::fclose(c);
		}
	}
	std::fprintf(f, "=== %s: tid %d %s, wchan %s; ls451: %s\n", role, tid, cm, wchan, ls);
	const std::vector<Map> mp  = maps();
	const int              sig = SIGRTMIN + 11;
	struct sigaction       sa {}, old {};
	sa.sa_sigaction = handler;
	sa.sa_flags     = SA_SIGINFO | SA_RESTART;
	sigemptyset(&sa.sa_mask);
	if (sigaction(sig, &sa, &old) != 0) {
		std::fprintf(f, "sigaction failed: no samples\n");
		return;
	}
	std::vector<uint64_t> gra;
	int                   last = -1;
	const double          t0   = timing_now();
	for (int i = 0; i < kN; i++) {
		g_got.store(-1);
		g_want.store(i);
		if (syscall(SYS_tgkill, getpid(), tid, sig) != 0) {
			std::fprintf(f, "sample %d: tgkill failed (errno %d)\n", i, errno);
			break;
		}
		for (int w = 0; w < 250 && g_got.load() != i; w++) std::this_thread::sleep_for(std::chrono::microseconds(200));
		if (g_got.load() != i) {
			std::fprintf(f, "sample %d: no answer in 50 ms\n", i);
			continue;
		}
		g_want.store(-1);
		const Smp& s = g_smp[i];
		last         = i;
		std::fprintf(f, "sample %d at +%.1f ms: rip 0x%llx = %s\n ", i, (timing_now() - t0) * 1e3, static_cast<unsigned long long>(s.g[REG_RIP]), where(mp, s.g[REG_RIP]).c_str());
		for (int r = 0; r < 18; r++) std::fprintf(f, " %s=0x%llx", kReg[r], static_cast<unsigned long long>(s.g[r]));
		char lsn[320] = "";
		if (bc5_wi451_ls != nullptr) bc5_wi451_ls(tid, lsn, sizeof lsn, nullptr);
		std::fprintf(f, "\n  ls451 now: %s\n", lsn);
		int shown = 0;
		bool first_guest = true;
		for (long o = 0; o + 8 <= s.nstk && shown < 16; o += 8) {
			uint64_t v = 0;
			std::memcpy(&v, s.stk + o, 8);
			const Map* m = find(mp, v);
			if (m == nullptr || !m->x) continue;
			shown++;
			std::fprintf(f, "  [rsp+0x%lx] 0x%llx %s\n", o, static_cast<unsigned long long>(v), where(mp, v).c_str());
			if (guest_code(m) && first_guest) {
				first_guest = false;
				if (std::find(gra.begin(), gra.end(), v) == gra.end()) gra.push_back(v);
			}
		}
		if (s.nstk <= 0) std::fprintf(f, "  (stack not read: %ld)\n", s.nstk);
		std::fflush(f);
		std::this_thread::sleep_for(std::chrono::milliseconds(10));
	}
	g_want.store(-1);
	sigaction(sig, &old, nullptr);
	if (bc5_wi451_ls != nullptr) bc5_wi451_ls(tid, ls, sizeof ls, &c1);
	std::fprintf(f, "ls451 calls during the %.1f ms of sampling: %llu (%s)\n", (timing_now() - t0) * 1e3, c1 - c0, ls);
	for (size_t k = 0; k < gra.size() && k < 4; k++) {
		const uint64_t ra = gra[k], base = ra - 512;
		unsigned char  code[768];
		if (!rdm(base, code, sizeof code)) {
			std::fprintf(f, "guest return address 0x%llx: code not readable\n", static_cast<unsigned long long>(ra));
			continue;
		}
		char p[512];
		std::snprintf(p, sizeof p, "%s-code-%llx.bin", stem.c_str(), static_cast<unsigned long long>(ra));
		if (FILE* b = std::fopen(p, "wb")) {
			std::fwrite(code, 1, sizeof code, b);
			std::fclose(b);
		}
		std::fprintf(f, "guest return address 0x%llx (%s): code 0x%llx..+768 in %s (private)\n", static_cast<unsigned long long>(ra), where(mp, ra).c_str(), static_cast<unsigned long long>(base), p);
		riprel(f, base, ra, code, sizeof code, mp);
	}
	if (last >= 0) {
		const Smp& s = g_smp[last];
		char       p[512];
		std::snprintf(p, sizeof p, "%s-stack-%d.bin", stem.c_str(), tid);
		if (s.nstk > 0)
			if (FILE* b = std::fopen(p, "wb")) {
				std::fwrite(s.stk, 1, static_cast<size_t>(s.nstk), b);
				std::fclose(b);
				std::fprintf(f, "sample %d's stack from rsp 0x%llx (%ld bytes) in %s (private)\n", last, static_cast<unsigned long long>(s.g[REG_RSP]), s.nstk, p);
			}
		std::fprintf(f, "sample %d's register values that point into readable data (32 bytes each):\n", last);
		for (int r = 0; r < 16; r++) {
			const uint64_t v = s.g[r];
			const Map*     m = find(mp, v);
			if (r == REG_RSP || m == nullptr || m->x || !m->r) continue;
			unsigned char d[32];
			if (!rdm(v, d, sizeof d)) continue;
			std::fprintf(f, "  %s=0x%llx (%s):", kReg[r], static_cast<unsigned long long>(v), where(mp, v).c_str());
			for (int i = 0; i < 32; i++) std::fprintf(f, "%s%02x", i % 4 == 0 ? " " : "", d[i]);
			std::fputc('\n', f);
		}
	}
	std::fflush(f);
}
} // namespace wi451
static void wi451_record() {
	const char* e    = std::getenv("BC5_0451_LOOP_WHY");
	const char* home = std::getenv("HOME");
	if (e == nullptr || e[0] != '1' || e[1] != 0 || home == nullptr) return;
	char              ts[32];
	const std::time_t tt = std::time(nullptr);
	std::tm           tmv {};
	localtime_r(&tt, &tmv);
	std::strftime(ts, sizeof ts, "%Y%m%d-%H%M%S", &tmv);
	const std::string stem = std::string(home) + "/bc5-data/captures/faults/wi451-" + ts + "-" + std::to_string(getpid());
	const std::string path = stem + ".txt";
	FILE*             f    = std::fopen(path.c_str(), "w");
	if (f == nullptr) return;
	int       ft = 0;
	const int ot = bc5_wi451_owner != nullptr ? bc5_wi451_owner(&ft) : 0;
	std::fprintf(f, "wi451 at the record: the ring's owner (the title's last dcb submitter before the oldest unbuilt hook) tid %d; the last EOP flip caller tid %d\n", ot, ft);
	std::fflush(f);
	if (ot != 0) wi451::sample(f, ot, "the ring's owner", stem);
	if (ft != 0 && ft != ot) wi451::sample(f, ft, "the last EOP flip caller", stem);
	wi451_flips(f);
	if (bc5_wi451_vo != nullptr) {
		std::fprintf(f, "=== video out\n");
		bc5_wi451_vo(f);
	}
	std::fclose(f);
	std::fprintf(stderr, "[bc5] exp 0451 (tag wi451): the ring owner's loop (tid %d) sampled, the flips and video out: %s\n", ot, path.c_str());
	std::fflush(stderr);
}
extern "C" void bc5_wg451_fire(const char* why) { // exp 0451 (tag wh451): the backend's watcher or a job timeout
"""
sub("extern \"C\" void bc5_wg451_fire(const char* why) { // exp 0451 (tag wh451): the backend's watcher or a job timeout\n", SM)
sub("\twg451_at_record(rc < 0 ? std::string() : q);\n\twf451_waves(\"the wh451 watcher, after wg451's record\");\n",
    "\twg451_at_record(rc < 0 ? std::string() : q);\n"
    "\twi451_record(); // exp 0451 (tag wi451): BC5_0451_LOOP_WHY=1\n"
    "\twf451_waves(\"the wh451 watcher, after wg451's record\");\n")
open(out, "wb").write(t.encode("utf-8"))
print("wi451h: the ring owner's loop sampled at the record; the flips, completion queues and video out; sw451's passed equal-waits")
