# BC5 exp 0451 (tag ct451): the counter the hung dcb waits on: who writes it, with what, and whether the packets the GPU
# ran are the ones in guest memory now (u22, normal only; lean has none of it).
# usage: python3 -I mkct451.py <src/libs/bc5LleAgc.cpp after mkvf451.py> <out>
#
# u20b and u21a hung with the gfx ring's dcb at a WAIT_REG_MEM (function 3, equal) on a 32-bit counter. The title's
# own packets: a RELEASE_MEM (BOTTOM_OF_PIPE_TS, EOP, 32-bit data) writes value V to the counter, then the wait asks
# for counter == V: it waits for its own end-of-pipe write, which on the console lands in ring order, so equal is
# safe there. u21a's counter held an older value (V - 0x6a), u20b's a newer one (V + 0x3f).
# sw451 and the timeout probe read the dcb's called and chained pieces from guest memory as it is at the stall. The
# backend copies every called or chained IB at submit time and the GPU runs the copy. The dcb chains into a command
# ring the title keeps writing; if the title rewrites that ring after BC5's copy, the GPU runs other packets than the
# ones the walk shows.
# BC5_0451_CTR_WATCH=<hex address> (default off):
# - at each submit, the job's IB is walked as the backend copies it (calls to depth 8, chains, 256 Ki dwords): every
#   RELEASE_MEM, WRITE_DATA, EVENT_WRITE_EOP or ATOMIC_MEM aimed at the address, with its data, and every WAIT_REG_MEM
#   on it, with its function and reference; one line per job (the first 8 and the last 4 packets), kept for the last
#   256 such jobs;
# - a poller reads the value every 0.2 ms: every change that is not +1 (or goes back), and a line per second;
# - the soft CP's CPU writes to the address (cw107's hook);
# - at sw451's stall: the value, and for each kept job which of its packets differ in guest memory now (op, data or
#   reference) from what was there at its submit.
# The address is a run-time word: the counter's place in the title's command memory, read from u20b's and u21a's
# records; no title constant in the code.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# the soft CP's CPU writes (cw107 is defined near the top, before ct451)
sub("""static inline void cw107(uint64_t addr, uint64_t value, uint32_t site) {
	const uint64_t k = g_cw107_n.fetch_add(1, std::memory_order_relaxed);""", """extern "C" void bc5_ct451_cpu_write(uint64_t addr, uint64_t value, uint32_t site); // exp 0451 (tag ct451)
static inline void cw107(uint64_t addr, uint64_t value, uint32_t site) {
	bc5_ct451_cpu_write(addr, value, site); // exp 0451 (tag ct451)
	const uint64_t k = g_cw107_n.fetch_add(1, std::memory_order_relaxed);""")

# sw451's stall
sub("""// exp 0451 (tag sw451): BC5_0451_STALL_CATCH=1, a stalled GPU job's wait and its writers (see mkr451w.py)
""", """extern "C" void bc5_ct451_stall(); // exp 0451 (tag ct451)
// exp 0451 (tag sw451): BC5_0451_STALL_CATCH=1, a stalled GPU job's wait and its writers (see mkr451w.py)
""")
sub("""					             old.queue, static_cast<double>(now - old.t_sub) / 1e9, r);
""", """					             old.queue, static_cast<double>(now - old.t_sub) / 1e9, r);
				bc5_ct451_stall(); // exp 0451 (tag ct451)
""")

# the submit
sub("""	bc5_vf451_note_sub(kind, qring, ib, num_dwords, &r); // exp 0451 (tag vf451)
""", """	bc5_vf451_note_sub(kind, qring, ib, num_dwords, &r); // exp 0451 (tag vf451)
	bc5_ct451_submit(kind, ib, num_dwords, &r);          // exp 0451 (tag ct451)
""")

sub("""static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {
""", r"""// exp 0451 (tag ct451): BC5_0451_CTR_WATCH=<hex address>, see mkct451.py
extern "C" void bc5_ct451_submit(const char* kind, const uint32_t* ib, uint32_t n, const bc5::direct::SubmitResult* r);
#ifndef BC5_LEAN
namespace ct451 {
static uint64_t addr() {
	static const uint64_t a = [] {
		const char*    e = std::getenv("BC5_0451_CTR_WATCH");
		const uint64_t v = e != nullptr ? std::strtoull(e, nullptr, 16) & ~3ull : 0;
		if (v != 0)
			std::fprintf(stderr, "[bc5] exp 0451 (tag ct451): BC5_0451_CTR_WATCH=0x%" PRIx64 " (each submitted job's packets that write or wait on it, the value's changes, the soft CP's CPU writes to it; at a stall, the packets changed since their submit)\n", v);
		return v;
	}();
	return a;
}
static double mono_s() {
	struct timespec ts {};
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return static_cast<double>(ts.tv_sec) + static_cast<double>(ts.tv_nsec) / 1e9;
}
struct Ent {
	uint64_t pkt = 0; // the packet's address
	uint32_t op = 0, val = 0, fn = 0;
};
struct Rec {
	double           t    = 0;
	uint64_t         seq  = 0;
	int              ring = 0;
	const char*      kind = nullptr;
	std::vector<Ent> e;
};
static std::mutex            g_mu;
static std::deque<Rec>       g_recs;
static std::atomic<uint64_t> g_lines {0};
static bool                  line_ok() { return g_lines.fetch_add(1) < 8000; }
static bool                  is_wait(uint32_t op) { return op == 0x3c || op == 0x93; }
static bool read_ent(uint64_t pkt, uint64_t a, Ent* e) { // the packet at pkt, if it is one of ours
	const auto*    p  = reinterpret_cast<const volatile uint32_t*>(pkt);
	const uint32_t h  = p[0];
	const uint32_t op = (h >> 8u) & 0xffu;
	if ((h >> 30u) != 3) return false;
	const uint32_t len = ((h >> 16u) & 0x3fffu) + 2;
	uint64_t       d   = 0;
	if (op == 0x49 && len >= 7) d = (p[3] & ~3u) | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u), e->val = p[5], e->fn = (p[2] >> 29u) & 7u;
	else if ((op == 0x37 || op == 0x47 || op == 0x1e) && len >= 5) d = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u), e->val = p[4], e->fn = p[1] & 0xffu;
	else if (is_wait(op) && len >= 6) d = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u), e->val = p[4], e->fn = p[1] & 7u;
	else return false;
	e->pkt = pkt;
	e->op  = op;
	return (d & ~3ull) == a;
}
static void walk(const uint32_t* ib, uint32_t n, const bc5::direct::MappingIndex* pm, int depth, uint32_t& budget, uint64_t a, std::vector<Ent>& out) {
	for (uint32_t i = 0; i < n && out.size() < 512;) {
		if (budget == 0) return;
		const uint32_t h = ib[i], type = h >> 30u;
		uint32_t       len = 1;
		if (type == 3 || type == 0) {
			const uint32_t cn = (h >> 16u) & 0x3fffu;
			len               = cn == 0x3fffu ? 1 : cn + 2;
		} else if (type != 2) return;
		if (i + len > n) return;
		budget = budget > len ? budget - len : 0;
		const uint32_t  op = (h >> 8u) & 0xffu;
		const uint32_t* p  = ib + i;
		if (type == 3 && (op == 0x3f || op == 0x33) && len >= 4) {
			const uint64_t ta    = (p[1] & ~3u) | (static_cast<uint64_t>(p[2] & 0xffu) << 32u);
			const uint32_t sz    = p[3] & 0xfffffu;
			const bool     chain = ((p[3] >> 20u) & 1u) != 0;
			const bool     ok    = sz != 0 && pm != nullptr && covered_sorted(*pm, ta, static_cast<uint64_t>(sz) * 4u);
			if (chain) {
				if (!ok) return;
				ib = reinterpret_cast<const uint32_t*>(ta);
				n  = sz;
				i  = 0;
				continue;
			}
			if (depth < 8 && ok) walk(reinterpret_cast<const uint32_t*>(ta), sz, pm, depth + 1, budget, a, out);
		} else if (type == 3) {
			Ent e;
			if (read_ent(reinterpret_cast<uint64_t>(p), a, &e)) out.push_back(e);
		}
		i += len;
	}
}
static std::string name(const Ent& e) {
	char b[64];
	if (is_wait(e.op)) std::snprintf(b, sizeof b, "WAIT%s fn%u 0x%x", e.op == 0x93 ? "64" : "", e.fn, e.val);
	else std::snprintf(b, sizeof b, "%s 0x%x", e.op == 0x49 ? "REL" : (e.op == 0x37 ? "WD" : (e.op == 0x47 ? "EOP" : "ATOM")), e.val);
	return b;
}
static uint64_t cpu_of(uint64_t a) {
	const auto pm = g_dev ? g_dev->sorted_mappings() : nullptr;
	return pl439_cpu_of(a, pm.get());
}
static void poller() {
	pthread_setname_np(pthread_self(), "bc5-ct451");
	const uint64_t a   = addr();
	uint64_t       cpu = 0;
	uint32_t       last = 0;
	bool           have = false;
	uint64_t       changes = 0, odd = 0;
	double         sec = 0;
	for (;;) {
		std::this_thread::sleep_for(std::chrono::microseconds(200));
		if (cpu == 0) {
			cpu = cpu_of(a);
			if (cpu == 0) {
				std::this_thread::sleep_for(std::chrono::milliseconds(100));
				continue;
			}
		}
		const uint32_t v   = *reinterpret_cast<const volatile uint32_t*>(cpu);
		const double   now = mono_s();
		if (!have) {
			last = v, have = true, sec = now;
			if (line_ok()) std::fprintf(stderr, "[bc5] exp 0451 (tag ct451): mono %.4f the value is 0x%x at the first read\n", now, v);
			continue;
		}
		if (v != last) {
			changes++;
			if (v != last + 1) {
				odd++;
				if (line_ok()) std::fprintf(stderr, "[bc5] exp 0451 (tag ct451): mono %.4f the value 0x%x -> 0x%x (%s, between two reads 0.2 ms apart)\n", now, last, v, v < last ? "BACK" : "a step over 1");
			}
			last = v;
		}
		if (now - sec >= 1.0) {
			sec = now;
			if (line_ok()) std::fprintf(stderr, "[bc5] exp 0451 (tag ct451): mono %.4f the value 0x%x; %" PRIu64 " changes, %" PRIu64 " of them not +1, so far\n", now, v, changes, odd);
		}
	}
}
static void start_poller() {
	static std::once_flag f;
	std::call_once(f, [] { std::thread(poller).detach(); });
}
} // namespace ct451
extern "C" void bc5_ct451_submit(const char* kind, const uint32_t* ib, uint32_t n, const bc5::direct::SubmitResult* r) {
	const uint64_t a = ct451::addr();
	if (a == 0 || ib == nullptr || r == nullptr) return;
	ct451::start_poller();
	const auto            pm     = g_dev ? g_dev->sorted_mappings() : nullptr;
	uint32_t              budget = 1u << 18;
	std::vector<ct451::Ent> e;
	ct451::walk(ib, n, pm.get(), 0, budget, a, e);
	if (e.empty()) return;
	ct451::Rec rec;
	rec.t    = ct451::mono_s();
	rec.seq  = r->seq_no;
	rec.ring = r->ring;
	rec.kind = kind;
	if (ct451::line_ok()) {
		std::string s;
		for (size_t k = 0; k < e.size(); k++) {
			if (k == 8 && e.size() > 12) {
				s += " ...";
				k = e.size() - 4;
			}
			s += " [" + ct451::name(e[k]) + "]";
		}
		std::fprintf(stderr, "[bc5] exp 0451 (tag ct451): mono %.4f %s ring %d seq %" PRIu64 ": %zu packets on it:%s\n", rec.t, kind, rec.ring, rec.seq, e.size(), s.c_str());
	}
	rec.e = std::move(e);
	std::lock_guard lk(ct451::g_mu);
	ct451::g_recs.push_back(std::move(rec));
	if (ct451::g_recs.size() > 256) ct451::g_recs.pop_front();
}
extern "C" void bc5_ct451_cpu_write(uint64_t addr, uint64_t value, uint32_t site) {
	const uint64_t a = ct451::addr();
	if (a == 0 || (addr & ~3ull) != a) return;
	char thr[16] = "";
	pthread_getname_np(pthread_self(), thr, sizeof thr);
	if (ct451::line_ok()) std::fprintf(stderr, "[bc5] exp 0451 (tag ct451): mono %.4f the soft CP writes 0x%" PRIx64 " to it (site %u, thread %s)\n", ct451::mono_s(), value, site, thr);
}
extern "C" void bc5_ct451_stall() {
	const uint64_t a = ct451::addr();
	if (a == 0) return;
	const uint64_t cpu = ct451::cpu_of(a);
	const auto     pm  = g_dev ? g_dev->sorted_mappings() : nullptr;
	std::lock_guard lk(ct451::g_mu);
	std::fprintf(stderr, "[bc5] exp 0451 (tag ct451): at the stall (mono %.4f) the value is 0x%x; the last %zu jobs that touch it, against guest memory now:\n", ct451::mono_s(),
	             cpu != 0 ? *reinterpret_cast<const volatile uint32_t*>(cpu) : 0u, ct451::g_recs.size());
	const size_t from = ct451::g_recs.size() > 24 ? ct451::g_recs.size() - 24 : 0;
	for (size_t k = from; k < ct451::g_recs.size(); k++) {
		const ct451::Rec& r       = ct451::g_recs[k];
		size_t            changed = 0;
		std::string       s;
		for (const ct451::Ent& e: r.e) {
			ct451::Ent now;
			const bool mapped = pm != nullptr && covered_sorted(*pm, e.pkt, 32);
			const bool same   = mapped && ct451::read_ent(e.pkt, a, &now) && now.op == e.op && now.val == e.val && now.fn == e.fn;
			if (same) continue;
			changed++;
			if (changed <= 6) {
				char b[200];
				const auto* p = reinterpret_cast<const volatile uint32_t*>(e.pkt);
				if (mapped) std::snprintf(b, sizeof b, " [0x%" PRIx64 ": was %s, now %08x %08x %08x %08x %08x %08x]", e.pkt, ct451::name(e).c_str(), p[0], p[1], p[2], p[3], p[4], p[5]);
				else std::snprintf(b, sizeof b, " [0x%" PRIx64 ": was %s, now unmapped]", e.pkt, ct451::name(e).c_str());
				s += b;
			}
		}
		std::fprintf(stderr, "[bc5] exp 0451 (tag ct451):   mono %.4f %s ring %d seq %" PRIu64 ": %zu packets, %zu differ now%s; first %s, last %s\n", r.t, r.kind, r.ring, r.seq, r.e.size(), changed, s.c_str(),
		             ct451::name(r.e.front()).c_str(), ct451::name(r.e.back()).c_str());
	}
}
#else
extern "C" void bc5_ct451_submit(const char*, const uint32_t*, uint32_t, const bc5::direct::SubmitResult*) {}
extern "C" void bc5_ct451_cpu_write(uint64_t, uint64_t, uint32_t) {}
extern "C" void bc5_ct451_stall() {}
#endif
static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {
""")
if "#include <deque>" not in t:
    sub("#include <fcntl.h>\n", "#include <fcntl.h>\n#include <deque> // exp 0451 (tag ct451)\n")
open(out, "wb").write(t.encode("utf-8"))
print("ct451: the counter's writers, values and the packets changed since their submit")
