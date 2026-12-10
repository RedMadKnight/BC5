# BC5 exp 0451 (tag dl451, c26): at a ring head's 4-s stall, who should have written the label it waits on: the
# replays' last write to it, and a dry scan of the replays the skip, the chain stop and the trim left out.
# Unit (src/libs/bc5LleAgc.cpp) after mkjw451p.py.
# usage: python3 -I mkdl451r.py <unit after mkjw451p.py> <out>
#
# Title 2 (c24t2rb, arm b) stalled with the dcb head at a ref-1 wait on a label only that job writes (xc451), beside the
# F946 slot stand-off; the routed baseline c24t2rn stalled the same way without arm b's words. Open: is the label's
# writer an off-GPU packet of an earlier replay that SKIP_EMPTY_REPLAY, CHAIN_JOB or MARKS_TRIM left out?
#
# Word BC5_0451_REPLAY_LEDGER=1 (normal only; off in code; compiled out of lean):
# (a) every write packet a replay performs (WRITE_DATA, RELEASE_MEM and EVENT_WRITE_EOP with data, COPY_DATA to memory,
#     ATOMIC_MEM) goes into a fixed table of 65536 slots keyed by its 8-byte destination (the last write per slot:
#     time, value, opcode, buffer, kind, count; a slot taken by another address is overwritten, counted).
# (b) a fixed ring of the last 65536 entries left out: a replay not posted by SKIP_EMPTY_REPLAY (se451_decide == 1),
#     a link stopped by CHAIN_JOB (not run 2, walked already 3), a post whose marks MARKS_TRIM shortened (4): buffer,
#     dwords, word, time. No allocation per entry.
# At xc451's 4-s line of a head with a standing wait (step 2), for its label: (a)'s last write, and a dry scan of (b)
# newest first: each left-out buffer is walked in the guest's memory now (GPU-mapped only; IB/CHAIN links followed to
# depth 4; 20M packets at most) for a write packet to the label (its 8 bytes), each hit with the word that left it out,
# its age, place and opcode, and the backend's rk451 verdict for the packet (the GPU runs it / filtered off / unknown).
# The guest's memory may have been reused since: a hit is a lead, its absence over the ring's span is the result.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r" % (n, old[:120])
    t = t.replace(old, new)


old = "static thread_local std::vector<const uint32_t*> t_jf451_seen; // the replay's top buffer and the targets it followed\n"
sub(old, old + r'''// exp 0451 (tag dl451, c26): see mkdl451r.py
#ifndef BC5_LEAN
static bool dl451_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_REPLAY_LEDGER");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		std::fprintf(stderr, "[bc5] exp 0451 (tag dl451): BC5_0451_REPLAY_LEDGER=%d (replay writes by address; replays left out by skip, chain stop or trim; both read for a stalled head's label)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
static uint64_t dl451_now() { return static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count()); }
constexpr size_t kDl451W = 1u << 16u, kDl451R = 1u << 16u;
static std::atomic<uint64_t>        g_dl451_wa[kDl451W] {}, g_dl451_wt[kDl451W] {}, g_dl451_wv[kDl451W] {}, g_dl451_wn[kDl451W] {};
static std::atomic<const uint32_t*> g_dl451_wb[kDl451W] {};
static std::atomic<const char*>     g_dl451_wk[kDl451W] {};
static std::atomic<uint64_t>        g_dl451_over {0}, g_dl451_writes {0};
static std::atomic<const uint32_t*> g_dl451_rb[kDl451R] {};
static std::atomic<uint64_t>        g_dl451_rn[kDl451R] {}, g_dl451_rt[kDl451R] {};
static std::atomic<uint64_t>        g_dl451_ri {0}, g_dl451_by[5] {};
static const char* const            kDl451Word[5] = {"?", "SKIP_EMPTY_REPLAY (not posted)", "CHAIN_JOB (not run by the job)", "CHAIN_JOB (walked already)", "MARKS_TRIM (marks shortened)"};
static size_t dl451_slot(uint64_t key) { return static_cast<size_t>(((key >> 3u) * 0x9E3779B97F4A7C15ull) >> 48u); }
// the destination of a write packet (its 8-byte line), false if it writes no memory
static bool dl451_dest(uint32_t op, const uint32_t* p, uint32_t len, uint64_t& a, uint32_t& v) {
	switch (op) {
		case IT_WRITE_DATA:
			if (len < 5 || ((p[1] >> 8u) & 0xfu) == 0u) return false;
			a = p[2] | (static_cast<uint64_t>(p[3]) << 32u), v = p[4];
			break;
		case IT_RELEASE_MEM:
			if (len < 7 || ((p[2] >> 29u) & 7u) == 0u) return false;
			a = p[3] | (static_cast<uint64_t>(p[4]) << 32u), v = p[5];
			break;
		case IT_EVENT_WRITE_EOP:
			if (len < 6 || ((p[3] >> 29u) & 7u) == 0u) return false;
			a = p[2] | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u), v = p[4];
			break;
		case IT_COPY_DATA: {
			const uint32_t d = (p[1] >> 8u) & 0xfu;
			if (len < 6 || (d != 2u && d != 5u)) return false;
			a = p[4] | (static_cast<uint64_t>(p[5]) << 32u), v = 0xffffffffu;
			break;
		}
		case IT_ATOMIC_MEM:
			if (len < 5) return false;
			a = p[2] | (static_cast<uint64_t>(p[3]) << 32u), v = p[4];
			break;
		default: return false;
	}
	a &= 0xfffffffffffcull;
	return a != 0;
}
// (a): a write the replay performs
static void dl451_write(uint32_t op, const uint32_t* p, uint32_t len) {
	if (op != IT_WRITE_DATA && op != IT_RELEASE_MEM && op != IT_EVENT_WRITE_EOP && op != IT_COPY_DATA && op != IT_ATOMIC_MEM) return;
	if (!dl451_on()) return;
	uint64_t a = 0;
	uint32_t v = 0;
	if (!dl451_dest(op, p, len, a, v)) return;
	const uint64_t key = a & ~7ull;
	const size_t   s   = dl451_slot(key);
	const uint64_t was = g_dl451_wa[s].exchange(key, std::memory_order_relaxed);
	if (was != key) {
		if (was != 0) g_dl451_over.fetch_add(1, std::memory_order_relaxed);
		g_dl451_wn[s].store(1, std::memory_order_relaxed);
	} else {
		g_dl451_wn[s].fetch_add(1, std::memory_order_relaxed);
	}
	g_dl451_wt[s].store(dl451_now(), std::memory_order_relaxed);
	g_dl451_wv[s].store((static_cast<uint64_t>(v) << 32u) | (a & 7u) << 8u | op, std::memory_order_relaxed);
	g_dl451_wb[s].store(p, std::memory_order_relaxed);
	g_dl451_wk[s].store(t_cur_kind, std::memory_order_relaxed);
	g_dl451_writes.fetch_add(1, std::memory_order_relaxed);
}
// (b): an entry left out
static void dl451_drop(const uint32_t* buf, uint32_t n, int word) {
	if (buf == nullptr || n == 0 || !dl451_on()) return;
	const size_t i = static_cast<size_t>(g_dl451_ri.fetch_add(1, std::memory_order_relaxed) & (kDl451R - 1u));
	g_dl451_rb[i].store(buf, std::memory_order_relaxed);
	g_dl451_rn[i].store((static_cast<uint64_t>(n) << 8u) | static_cast<uint64_t>(word & 0xff), std::memory_order_relaxed);
	g_dl451_rt[i].store(dl451_now(), std::memory_order_relaxed);
	g_dl451_by[word % 5].fetch_add(1, std::memory_order_relaxed);
}
struct Dl451Hit {
	const uint32_t* pkt = nullptr;
	uint32_t        op = 0, val = 0, depth = 0;
};
// a dry walk of one buffer in the guest's memory for a write to `key`'s 8 bytes; false when the budget is spent
static bool dl451_scan(const uint32_t* buf, uint32_t n, uint64_t key, int depth, uint64_t& budget, Dl451Hit& hit) {
	if (buf == nullptr || n == 0 || n > 0xfffffu || !Direct::ib451_gpu_mapped(reinterpret_cast<uint64_t>(buf), static_cast<uint64_t>(n) * 4u)) return true;
	for (uint32_t i = 0; i < n;) {
		if (budget == 0) return false;
		budget--;
		const uint32_t h = buf[i], ty = h >> 30u;
		uint32_t       len = 1;
		if (ty == 3u) {
			const uint32_t c = (h >> 16u) & 0x3fffu, op = (h >> 8u) & 0xffu;
			len = c == 0x3fffu ? 1 : c + 2;
			if (i + len > n) break;
			const uint32_t* p = buf + i;
			uint64_t        a = 0;
			uint32_t        v = 0;
			if (dl451_dest(op, p, len, a, v) && (a & ~7ull) == key) {
				hit.pkt = p, hit.op = op, hit.val = v, hit.depth = static_cast<uint32_t>(depth);
				return true;
			}
			if ((op == IT_INDIRECT_BUFFER || op == IT_INDIRECT_BUFFER_CNST) && len >= 4 && depth < 4) {
				const uint64_t ta = addr64(p[1], p[2], 0xffu);
				const uint32_t ts = p[3] & 0xfffffu;
				const bool     ch = bc5::ib_chain::enabled() && bc5::ib_chain::is_chain(p[3]);
				if (ta >= 0x10000u && ts != 0) {
					if (!dl451_scan(reinterpret_cast<const uint32_t*>(ta), ts, key, depth + 1, budget, hit)) return false;
					if (hit.pkt != nullptr) return true;
					if (ch) return true; // a chain ends this buffer
				}
			}
		} else if (ty == 0u) {
			len = ((h >> 16u) & 0x3fffu) + 2u;
		} else if (ty != 2u) {
			break;
		}
		i += len;
	}
	return true;
}
static std::atomic<uint64_t> g_dl451_reports {0};
static void dl451_report(uint64_t label) {
	if (!dl451_on() || label == 0) return;
	if (g_dl451_reports.fetch_add(1) >= 64) return;
	const uint64_t key = label & ~7ull, now = dl451_now();
	{ // (a)
		const size_t s = dl451_slot(key);
		if (g_dl451_wa[s].load() == key) {
			const uint64_t v = g_dl451_wv[s].load();
			const char*    k = g_dl451_wk[s].load();
			std::fprintf(stderr, "[bc5] exp 0451 (tag dl451): label 0x%" PRIx64 ": the replays' last write to its 8 bytes %.1f ms ago: op 0x%02x value 0x%x (+%u) from buffer %p in a %s replay; %" PRIu64 " writes to it (since the slot was last taken)\n",
			             label, static_cast<double>(now - g_dl451_wt[s].load()) / 1e6, static_cast<unsigned>(v & 0xffu), static_cast<unsigned>(v >> 32u), static_cast<unsigned>((v >> 8u) & 7u),
			             static_cast<const void*>(g_dl451_wb[s].load()), k != nullptr ? k : "?", g_dl451_wn[s].load());
		} else {
			std::fprintf(stderr, "[bc5] exp 0451 (tag dl451): label 0x%" PRIx64 ": no replay write to it in the table (%" PRIu64 " replay writes recorded, %" PRIu64 " slots overwritten by another address)\n", label,
			             g_dl451_writes.load(), g_dl451_over.load());
		}
	}
	// (b)
	const uint64_t top = g_dl451_ri.load(), cnt = std::min<uint64_t>(top, kDl451R);
	uint64_t       budget = 20000000ull, hits = 0, scanned = 0, oldest = 0, by[5] {};
	bool           cut = false;
	for (uint64_t k = 0; k < cnt; k++) {
		const size_t     i  = static_cast<size_t>((top - 1u - k) & (kDl451R - 1u));
		const uint32_t*  b  = g_dl451_rb[i].load();
		const uint64_t   nw = g_dl451_rn[i].load(), tt = g_dl451_rt[i].load();
		const uint32_t   n  = static_cast<uint32_t>(nw >> 8u);
		const int        w  = static_cast<int>(nw & 0xffu) % 5;
		Dl451Hit         h;
		scanned++, oldest = tt;
		if (!dl451_scan(b, n, key, 0, budget, h)) { cut = true; break; }
		if (h.pkt == nullptr) continue;
		hits++, by[w]++;
		if (hits <= 8) {
			const int wh = bc5_rk451_where != nullptr ? bc5_rk451_where(h.pkt) : -2;
			std::fprintf(stderr, "[bc5] exp 0451 (tag dl451): label 0x%" PRIx64 ": a write to it (op 0x%02x value 0x%x, IB depth %u, at %p) in a buffer left out by %s %.1f ms ago (%p, %u dwords); rk451: %s\n", label, h.op,
			             h.val, h.depth, static_cast<const void*>(h.pkt), kDl451Word[w], static_cast<double>(now - tt) / 1e6, static_cast<const void*>(b), n,
			             wh == 1 ? "the GPU runs it" : wh == 0 ? "FILTERED OFF the GPU (the replay's to perform)" : "unknown");
		}
	}
	std::fprintf(stderr, "[bc5] exp 0451 (tag dl451): label 0x%" PRIx64 ": dry scan of %" PRIu64 " left-out entries (%s, the oldest %.1f s ago) found %" PRIu64 " writes to it: skip %" PRIu64 ", chain not run %" PRIu64 ", chain walked %" PRIu64 ", trim %" PRIu64 "; left out in all: skip %" PRIu64 ", chain not run %" PRIu64 ", chain walked %" PRIu64 ", trim %" PRIu64 "\n",
	             label, scanned, cut ? "budget spent" : "all of the ring", oldest != 0 ? static_cast<double>(now - oldest) / 1e9 : 0.0, hits, by[1], by[2], by[3], by[4], g_dl451_by[1].load(), g_dl451_by[2].load(),
	             g_dl451_by[3].load(), g_dl451_by[4].load());
}
#endif
''')
# (a) the replay's writes
old = "\t\t\tWt451 wt451(op, done, p); // exp 0451 (tag wt451)\n"
sub(old, old + "\t\t\tif (!done) dl451_write(op, p, len); // exp 0451 (tag dl451)\n")
# (b) the left-out entries: CHAIN_JOB
old = "\tjw451_stop(why, a, size, eop); // exp 0451 (tag jw451)\n"
sub(old, old + "\tdl451_drop(a, size, why == 1 ? 2 : 3); // exp 0451 (tag dl451)\n")
# SKIP_EMPTY_REPLAY: every caller goes through se451_decide
old = "static int se451_decide(const uint32_t* buf, uint32_t n, const std::vector<SoftCp::GpuDone>& m, bool host, const std::vector<const uint32_t*>* own = nullptr) {\n"
sub(old,
    "static int se451_decide0(const uint32_t* buf, uint32_t n, const std::vector<SoftCp::GpuDone>& m, bool host, const std::vector<const uint32_t*>* own);\n"
    "static int se451_decide(const uint32_t* buf, uint32_t n, const std::vector<SoftCp::GpuDone>& m, bool host, const std::vector<const uint32_t*>* own = nullptr) { // exp 0451 (tag dl451)\n"
    "\tconst int d = se451_decide0(buf, n, m, host, own);\n"
    "#ifndef BC5_LEAN\n"
    "\tif (d == 1) SoftCp::dl451_drop(buf, n, 1);\n"
    "#endif\n"
    "\treturn d;\n"
    "}\n"
    "static int se451_decide0(const uint32_t* buf, uint32_t n, const std::vector<SoftCp::GpuDone>& m, bool host, const std::vector<const uint32_t*>* own) {\n")
# MARKS_TRIM
old = "\t\t\t\tm = std::move(v);\n\t\t\t}\n\t\t}\n\t\tif (m) keep.push_back"
sub(old, "\t\t\t\tm = std::move(v);\n#ifndef BC5_LEAN\n\t\t\t\tSoftCp::dl451_drop(e.dwords, e.n, 4); // exp 0451 (tag dl451)\n#endif\n\t\t\t}\n\t\t}\n\t\tif (m) keep.push_back")
# the report at xc451's 4-s line
old = "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag xc451): %s\\n\", o.c_str());\n\t\tif (step == 2) gf_list("
sub(old, "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag xc451): %s\\n\", o.c_str());\n#ifndef BC5_LEAN\n\t\tif (step == 2 && w0.r == 1) SoftCp::dl451_report(w0.w.label); // exp 0451 (tag dl451)\n#endif\n\t\tif (step == 2) gf_list(")

open(out, "wb").write(t.encode("utf-8"))
print("mkdl451r: ok")
