# BC5 exp 0451 (u92, tag qh451): what each guest queue holds and why, every 10 s and at the stop; unit bc5LleAgc.cpp
# (after mkup451h.py).
# usage: python3 -I mkqh451h.py <bc5LleAgc.cpp> <out>
#
# Why (the coordinator's u92 order, point 2): u91 run 2 stopped with queue 24 holding 56 dwords and "reserved: queue 24 ->
# ring 2, carries a wait, not yet recorded"; the records did not say what those acbs wait on, what they release, or what
# bc5-ring was doing. This catcher prints it, so the 0xbef writer is shown held (or not, and where it is).
#
# BC5_0451_QUEUE_HOLDS=1 (std::getenv; a catcher, normal only, compiled out under BC5_LEAN; off in code):
#  - bc5-ring mirrors each guest queue's doorbell (w), its read pointer (r), its ring and its two hold clocks
#    (cross-queue deferral, placement hold) on every pass, and the time of the last doorbell move;
#  - a thread "bc5-qh451" prints every 10 s, and sw451's stall and wg451's record print at once:
#    per guest queue with dwords pending (at the stop: all; every 10 s: only those pending for 100 ms or more, or held):
#      w, r, pending, the last doorbell move, both holds, the reserved ring (pl439) and when it was placed;
#      each pending INDIRECT_BUFFER (up to 4): its target and size, the first memory wait at its top level (address,
#      function, reference, mask, the value now), the releases it carries (RELEASE_MEM / WRITE_DATA / EVENT_WRITE_EOP:
#      address and value, the first 4 and the count);
#    per guest queue, its jobs in flight (pl439's record: id, ring, kernel seq, age, first wait with the value now,
#      releases), and the gfx jobs in flight;
#    every thread standing in a named wait (gw448's slots: bc5-ring's submit_now among them) with how long;
#    the anon walk in progress (up451): since when, its read-only attempts so far.
#  Values are read only where the address is GPU-mapped (Direct::ib451_gpu_mapped, fail-closed); else "unread".
#  The acbs are scanned at their top level only (chained pieces are not followed).
import sys

src, dst = sys.argv[1], sys.argv[2]
b = open(src, 'rb').read().decode()
if '\r' in b:
    sys.exit('CR in the unit')
if 'tag qh451' in b:
    sys.exit('qh451 already in')
if 'tag up451' not in b or 'tag ib451' not in b:
    sys.exit('mkib451h.py and mkup451h.py first')

# A. the mirror, in SoftCp before bc5-ring's loop
A = r'''// exp 0451 (u92, tag qh451): see mkqh451h.py. The queues' mirror (bc5-ring writes it; the printer in Direct reads it)
namespace qh451 {
#ifndef BC5_LEAN
static bool on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_QUEUE_HOLDS");
		const bool  r = e != nullptr && e[0] == '1' && e[1] == 0;
		if (r) std::fprintf(stderr, "[bc5] exp 0451 (u92, tag qh451): BC5_0451_QUEUE_HOLDS=1 (every 10 s and at the stop: each guest queue's pending acbs with their first wait and releases, its jobs in flight, bc5-ring's named wait, the anon walk)\n");
		return r;
	}();
	return v;
}
struct Q {
	std::atomic<uint64_t> base {0}, move_ns {0}, def_since {0}, pl_since {0};
	std::atomic<uint32_t> n {0}, w {0}, r {0};
};
static Q                  g_q[64];
static void (*g_start)() = nullptr; // set by Direct's printer at static init
static void mirror(int q, uint64_t base, uint32_t n, uint32_t w, uint32_t r, uint64_t def_since, uint64_t pl_since) {
	if (!on() || q < 0 || q >= 64) return;
	static std::once_flag once;
	std::call_once(once, [] { if (g_start != nullptr) g_start(); });
	Q& x = g_q[q];
	if (x.w.load(std::memory_order_relaxed) != w || x.n.load(std::memory_order_relaxed) == 0) x.move_ns.store(now_ns(), std::memory_order_relaxed);
	x.base.store(base, std::memory_order_relaxed), x.n.store(n, std::memory_order_relaxed), x.w.store(w, std::memory_order_relaxed), x.r.store(r, std::memory_order_relaxed);
	x.def_since.store(def_since, std::memory_order_relaxed), x.pl_since.store(pl_since, std::memory_order_relaxed);
}
#else
static inline void mirror(int, uint64_t, uint32_t, uint32_t, uint32_t, uint64_t, uint64_t) {}
#endif
} // namespace qh451
'''

# B. the printer, in Direct after pl439's records
B = r'''// exp 0451 (u92, tag qh451): see mkqh451h.py. The printer.
#ifndef BC5_LEAN
namespace qh451p {
static uint64_t a64(const uint32_t* p, int lo) { return (static_cast<uint64_t>(p[lo]) & ~3ull) | (static_cast<uint64_t>(p[lo + 1] & 0xffffu) << 32u); }
static bool rd32(uint64_t a, uint32_t* v) {
	if (a == 0 || (a & 3u) != 0 || !ib451_gpu_mapped(a & ~7ull, 8)) return false;
	*v = *reinterpret_cast<const volatile uint32_t*>(a);
	return true;
}
// the first memory wait and the releases at a buffer's top level
static void scan(FILE* f, const uint32_t* ib, uint32_t n) {
	bool     wait = false;
	uint32_t rel = 0;
	char     rs[400];
	int      ro = 0;
	rs[0]       = 0;
	for (uint32_t i = 0; i < n;) {
		const uint32_t h = ib[i], type = h >> 30u;
		uint32_t       l = 1;
		if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
		if (i + l > n) break;
		const uint32_t* p = ib + i;
		if (type == 3) {
			const uint32_t op = (h >> 8u) & 0xffu;
			if (!wait && ((op == 0x3c && l >= 6) || (op == 0x93 && l >= 9)) && ((p[1] >> 4u) & 1u) != 0) {
				wait                   = true;
				const uint64_t a       = a64(p, 2);
				uint32_t       now     = 0;
				const bool     ok      = rd32(a, &now);
				const uint32_t ref     = p[4], mask = op == 0x3c ? p[5] : p[6];
				std::fprintf(f, "first wait +%u: %s 0x%llx fn %u ref 0x%x mask 0x%x, now %s0x%x;", i, op == 0x3c ? "WAIT_REG_MEM" : "WAIT_REG_MEM64 (low words)", static_cast<unsigned long long>(a),
				             p[1] & 7u, ref, mask, ok ? "" : "(unread) ", now);
			}
			uint64_t ra = 0;
			uint32_t rv = 0;
			bool     is = false;
			if (op == 0x49 && l >= 7) ra = a64(p, 3), rv = p[5], is = true;
			else if (op == 0x37 && l >= 5 && (((p[1] >> 8u) & 0xfu) == 5 || ((p[1] >> 8u) & 0xfu) == 2 || ((p[1] >> 8u) & 0xfu) == 1)) ra = a64(p, 2), rv = p[4], is = true;
			else if (op == 0x47 && l >= 5) ra = a64(p, 2), rv = p[4], is = true;
			if (is) {
				if (rel < 4 && ro < 360) ro += std::snprintf(rs + ro, sizeof rs - static_cast<size_t>(ro), " +%u op 0x%02x 0x%llx <- 0x%x;", i, op, static_cast<unsigned long long>(ra), rv);
				rel++;
			}
		}
		i += l;
	}
	if (!wait) std::fprintf(f, "no memory wait at its top level;");
	std::fprintf(f, " releases %u:%s\n", rel, rel == 0 ? " none" : rs);
}
static void job_line(FILE* f, const Pl439Job& j, uint64_t now) {
	std::fprintf(f, "[bc5] exp 0451 (u92, tag qh451):     in flight: job #%llu %s ring %d kseq %llu, %zu dwords, age %.1f ms%s: ", static_cast<unsigned long long>(j.id), j.kind, j.ring,
	             static_cast<unsigned long long>(j.kseq), j.ibc.size(), j.t_sub != 0 && now > j.t_sub ? static_cast<double>(now - j.t_sub) / 1e6 : -1.0, j.xqw ? ", carries a wait" : "");
	scan(f, j.ibc.data(), static_cast<uint32_t>(j.ibc.size()));
}
static void dump(FILE* f, const char* why, bool all) {
	namespace m = SoftCp::qh451;
	const uint64_t now = SoftCp::now_ns();
	std::fprintf(f, "[bc5] exp 0451 (u92, tag qh451): %s: the guest queues (w doorbell, r BC5's read pointer, dwords):\n", why);
	std::unique_lock lk(g_pl_mu, std::defer_lock);
	for (int i = 0; i < 100 && !lk.try_lock(); i++) std::this_thread::sleep_for(std::chrono::milliseconds(1));
	if (!lk.owns_lock()) std::fprintf(f, "[bc5] exp 0451 (u92, tag qh451):   pl439's lock not free: reservations and jobs in flight not read\n");
	bool printed[64] = {};
	for (int q = 0; q < 64; q++) {
		const m::Q&    x = m::g_q[q];
		const uint32_t n = x.n.load();
		if (n == 0) continue;
		const uint32_t w = x.w.load(), r = x.r.load(), pend = (w + n - r) % n;
		const uint64_t mv = x.move_ns.load(), ds = x.def_since.load(), ps = x.pl_since.load();
		const double   mv_ms = mv != 0 && now > mv ? static_cast<double>(now - mv) / 1e6 : -1.0;
		int            rring = -1;
		bool           rw    = false;
		double         r_ms  = -1.0;
		if (lk.owns_lock()) {
			if (auto it = g_pl_reserved.find(q); it != g_pl_reserved.end()) rring = it->second.first, rw = it->second.second;
			if (auto it = g_pl_res_ns.find(q); it != g_pl_res_ns.end() && now > it->second) r_ms = static_cast<double>(now - it->second) / 1e6;
		}
		bool flight = false;
		if (lk.owns_lock())
			for (const Pl439Job& j: g_pl_jobs) flight = flight || (j.id != 0 && !j.done && j.queue == q);
		const bool show = all ? (pend != 0 || ds != 0 || ps != 0 || flight || rring >= 0) : ((pend != 0 && mv_ms >= 100.0) || ds != 0 || ps != 0 || rring >= 0);
		if (!show) continue;
		printed[q] = true;
		std::fprintf(f, "[bc5] exp 0451 (u92, tag qh451):   queue %d: w %u r %u, %u dwords pending, the last doorbell move %.1f ms ago; held for a cross-queue wait %s%.1f ms, by placement %s%.1f ms; reserved ring %d%s%s",
		             q, w, r, pend, mv_ms, ds != 0 ? "" : "(not) ", ds != 0 && now > ds ? static_cast<double>(now - ds) / 1e6 : 0.0, ps != 0 ? "" : "(not) ",
		             ps != 0 && now > ps ? static_cast<double>(now - ps) / 1e6 : 0.0, rring, rring >= 0 && rw ? " (carries a wait)" : "", rring >= 0 ? "" : " (none)");
		if (r_ms >= 0) std::fprintf(f, ", placed %.1f ms ago", r_ms);
		std::fprintf(f, "\n");
		const auto* ring = reinterpret_cast<const uint32_t*>(x.base.load());
		int         shown = 0;
		for (uint32_t k = 0; ring != nullptr && k < pend && shown < 4;) {
			const uint32_t off = (r + k) % n, h = ring[off];
			uint32_t       l   = 1;
			if ((h >> 30u) == 3) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
			const uint32_t op = (h >> 8u) & 0xffu;
			if ((h >> 30u) == 3 && (op == 0x3f || op == 0x33) && l >= 4 && off + l <= n) {
				const uint64_t ta = (ring[off + 1] & ~3u) | (static_cast<uint64_t>(ring[off + 2] & 0xffu) << 32u);
				const uint32_t tn = ring[off + 3] & 0xfffffu;
				std::fprintf(f, "[bc5] exp 0451 (u92, tag qh451):     pending at r+%u: acb 0x%llx, %u dwords: ", k, static_cast<unsigned long long>(ta), tn);
				if (ta != 0 && tn != 0 && tn <= 65536 && ib451_gpu_mapped(ta, static_cast<uint64_t>(tn) * 4u)) scan(f, reinterpret_cast<const uint32_t*>(ta), tn);
				else std::fprintf(f, "unread (not mapped, or over 64 Ki dwords)\n");
				shown++;
			}
			k += l;
		}
		if (lk.owns_lock())
			for (const Pl439Job& j: g_pl_jobs)
				if (j.id != 0 && !j.done && j.queue == q) job_line(f, j, now);
	}
	if (lk.owns_lock()) {
		std::fprintf(f, "[bc5] exp 0451 (u92, tag qh451):   jobs in flight of the queues not shown above (queue -1: gfx):\n");
		for (const Pl439Job& j: g_pl_jobs)
			if (j.id != 0 && !j.done && (j.queue < 0 || j.queue >= 64 || !printed[j.queue]) && (all || j.t_sub == 0 || now - j.t_sub >= 100'000'000ull)) {
				std::fprintf(f, "[bc5] exp 0451 (u92, tag qh451):   queue %d:\n", j.queue);
				job_line(f, j, now);
			}
	}
	for (const Gw448Slot& s: g_gw448) {
		const char* w = s.where.load();
		const long  t = s.tid.load();
		if (w == nullptr || t == 0) continue;
		const uint64_t t0 = s.since.load();
		std::fprintf(f, "[bc5] exp 0451 (u92, tag qh451):   thread %ld stands in %s (%d) for %.1f ms\n", t, w, s.arg.load(), t0 != 0 && gw448_now() > t0 ? static_cast<double>(gw448_now() - t0) / 1e6 : 0.0);
	}
	const uint64_t ws = up451::g_walk_since.load();
	if (ws != 0) std::fprintf(f, "[bc5] exp 0451 (u92, tag qh451):   an anon walk runs for %.1f ms (thread %ld): %llu read-only attempts so far, %.1f ms in them, %llu skipped\n",
	                          now > ws ? static_cast<double>(now - ws) / 1e6 : 0.0, up451::g_walk_tid.load(), static_cast<unsigned long long>(up451::g_walk_ro.load()),
	                          static_cast<double>(up451::g_walk_ro_ns.load()) / 1e6, static_cast<unsigned long long>(up451::g_walk_skip.load()));
	else std::fprintf(f, "[bc5] exp 0451 (u92, tag qh451):   no anon walk runs now (run totals: %llu read-only attempts, %.1f ms, %llu skipped)\n", static_cast<unsigned long long>(up451::g_ro.load()),
	                  static_cast<double>(up451::g_ro_ns.load()) / 1e6, static_cast<unsigned long long>(up451::g_skip.load()));
	std::fflush(f);
}
static void loop() {
	pthread_setname_np(pthread_self(), "bc5-qh451");
	for (;;) {
		std::this_thread::sleep_for(std::chrono::seconds(10));
		dump(stderr, "every 10 s", false);
	}
}
static void start() { std::thread(loop).detach(); }
[[maybe_unused]] static const bool g_set = (SoftCp::qh451::g_start = &start, true);
} // namespace qh451p
static void qh451_dump(FILE* f, const char* why) {
	if (SoftCp::qh451::on()) qh451p::dump(f, why, true);
}
#else
static inline void qh451_dump(FILE*, const char*) {}
#endif
'''
reps = []
reps.append(('} // namespace pd451\nstatic void queue_consumer_thread() {\n', '} // namespace pd451\n' + A + 'static void queue_consumer_thread() {\n'))
reps.append(('\t\t\tpd451::mirror(t_queue_idx, w, r, n, s.deferred_since, s.pl_since); // exp 0451 (tag pd451)\n',
             '\t\t\tpd451::mirror(t_queue_idx, w, r, n, s.deferred_since, s.pl_since); // exp 0451 (tag pd451)\n'
             '\t\t\tqh451::mirror(t_queue_idx, q.ring_base, n, w, r, s.deferred_since, s.pl_since); // exp 0451 (u92, tag qh451)\n'))
reps.append(("// xw439's F4 gate, lean: the writer job (ring, kernel seq) waits on the GPU in its root or pieces\n",
             B + "// xw439's F4 gate, lean: the writer job (ring, kernel seq) waits on the GPU in its root or pieces\n"))
for k, (o, n) in enumerate(reps, 1):
    c = b.count(o)
    if c != 1:
        sys.exit(f'R{k}: {c} matches')
    b = b.replace(o, n, 1)
# C. at the stop: beside both pd451 dumps
o = '\t::Libs::Bc5Gc::SoftCp::pd451::dump(stderr); // exp 0451 (tag pd451): first, once\n'
c = b.count(o)
if c != 2:
    sys.exit(f'C: {c} matches (2 expected)')
b = b.replace(o, o + '\t::Libs::Bc5Gc::Direct::qh451_dump(stderr, "at the stop"); // exp 0451 (u92, tag qh451)\n')
open(dst, 'wb').write(b.encode())
print('qh451: 5 replacements')
