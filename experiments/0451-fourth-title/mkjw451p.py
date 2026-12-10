# BC5 exp 0451 (tags mxa451, wt451, jw451; c25): the marks index on every hand-over path, the replay's time per opcode
# with the labels it waits on, and why a chain link stopped by CHAIN_JOB was not covered by the job's marks.
# Unit (src/libs/bc5LleAgc.cpp) after mksh451o.py.
# usage: python3 -I mksh451o.py ... ; python3 -I mkjw451p.py <unit after mksh451o.py> <out>
#
# c24a: copy and clear of the marks were 0.1 ms, but the replay took up to 941 ms a second (22 ms in IB targets), with
# replays of few packets and few lookups at 30+ ms; and replays on lists without an index still scanned (18.26M compares
# in one replay of 202 ms). CHAIN_JOB stopped 565 links into targets the job's marks do not cover, 14 with an interrupt
# EOP, and 160 into targets already walked.
#
# (a) wt451, word BC5_0451_REPLAY_WAITS=1 (normal only): the replay's time per opcode (an IB op's time includes its
#     targets), a line a second with the top five; for WAIT_REG_MEM/WAIT_REG_MEM64 on memory performed on the CPU, the
#     three labels with the most wait time: address, waits, time, function, reference, mask, value now.
# (b) mxa451, word BC5_0451_MARKS_INDEX_ALL=1 (normal and lean): a list of 32 entries or more that has no index of its
#     own (a trimmed list, a soft-pending, ring-pass or submit-raw post's list, MARKS_SHARED off) gets one inside the
#     replay after its 16th scanned lookup; it is rebuilt when the replay, the list or its size changes. The lookup is
#     the same first match (gd_first); BC5_0451_MARKS_INDEX_COMPARE=1 covers it.
# (c) jw451, word BC5_0451_CHAIN_JOB_WHY=1 (normal only; with CHAIN_JOB): a registry of every buffer handed to the
#     kernel (the IB or its chain's segments, and the backend's nested pieces), by job number. Per stop "not run by the
#     job": was the target in a kernel job's list before the stop (an earlier job; the gap in jobs), in a later one
#     (seen when it is registered after the stop), or in none so far; where the link's words came from (the job's copy,
#     read live with the copy's target the same or rewritten, the guest's memory); whether the target is GPU-mapped;
#     its interrupt EOPs. Per stop "walked already": the place in the replay's walked list (0: the top buffer).
#     Lines at the first 16, each power of two and every stop with an EOP (64 at most), and a summary each power of two.
#     BC5_0451_CP_WHERE=1 (the backend's ck451) names, for links the backend did not collect, why (Z U D C S L).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r" % (n, old[:120])
    t = t.replace(old, new)


# (b) the lazy index, in gd_first
old = ("static const GpuDone* gd_first(const uint32_t* pkt) {\n"
       "\tif (t_gdi == nullptr || t_gd == nullptr || t_gdi->m != t_gd) return gd_scan(pkt);\n"
       "\tconst GpuDone* g = t_gdi->find(pkt);\n")
sub(old, r'''// exp 0451 (tag mxa451, c25): see mkjw451p.py
static bool mxa451_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_MARKS_INDEX_ALL");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		std::fprintf(stderr, "[bc5] exp 0451 (tag mxa451): BC5_0451_MARKS_INDEX_ALL=%d (a marks list of 32+ entries without an index gets one in the replay after 16 scanned lookups)\n", b ? 1 : 0);
#endif
		return b;
	}();
	return v;
}
static thread_local uint64_t t_mx_gen = 0; // the replay's number on this thread
struct Mxa451 {
	uint64_t                   gen = ~0ull;
	const std::vector<GpuDone>* v  = nullptr;
	size_t                     sz = 0, scans = 0;
	bool                       built = false;
	GdIndex                    ix;
};
static thread_local Mxa451 t_mxa451;
static std::atomic<uint64_t> g_mxa451_built {0};
static const GdIndex* mxa451_index() {
	const std::vector<GpuDone>& v = gd();
	if (v.size() < 32) return nullptr;
	Mxa451& s = t_mxa451;
	if (s.gen != t_mx_gen || s.v != &v || s.sz != v.size()) {
		s.gen = t_mx_gen, s.v = &v, s.sz = v.size(), s.scans = 0, s.built = false;
		s.ix = GdIndex {};
	}
	if (s.built) return &s.ix;
	if (++s.scans < 16) return nullptr;
	s.ix.build(v);
	s.built = true;
	g_mxa451_built.fetch_add(1, std::memory_order_relaxed);
	return &s.ix;
}
static const GpuDone* gd_first(const uint32_t* pkt) {
	const GdIndex* ix = t_gdi != nullptr && t_gd != nullptr && t_gdi->m == t_gd ? t_gdi : nullptr;
	if (ix == nullptr && mxa451_on()) ix = mxa451_index();
	if (ix == nullptr) return gd_scan(pkt);
	const GpuDone* g = ix->find(pkt);
''')
sub("\tt_cur_kind = kind;\n", "\tt_cur_kind = kind;\n\tt_mx_gen++; // exp 0451 (tag mxa451)\n")

# (a) wt451 and (c) jw451's replay side, after t_jf451_seen
old = "static thread_local std::vector<const uint32_t*> t_jf451_seen; // the replay's top buffer and the targets it followed\n"
sub(old, old + r'''// exp 0451 (tags wt451, jw451, c25): see mkjw451p.py
static thread_local const uint32_t* t_jw451_pkt = nullptr; // the link packet in the buffer being replayed
static thread_local const uint32_t* t_jw451_q   = nullptr; // the words the replay read it from
#ifndef BC5_LEAN
static uint64_t wt451_now() { return static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count()); }
static bool wt451_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_REPLAY_WAITS");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		std::fprintf(stderr, "[bc5] exp 0451 (tag wt451): BC5_0451_REPLAY_WAITS=%d (the replay's time per opcode, IB ops with their targets; the labels its CPU waits spend most on)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
static std::atomic<uint64_t> g_wt451_ns[256] {}, g_wt451_n[256] {}, g_wt451_t0 {0};
struct Wt451Label {
	uint64_t ns = 0, n = 0;
	uint32_t fn = 0, ref = 0, mask = 0;
};
static std::mutex                               g_wt451_mu;
static std::unordered_map<uint64_t, Wt451Label> g_wt451_lab;
static void wt451_print(uint64_t now) {
	uint64_t t0 = g_wt451_t0.load();
	if (t0 == 0) {
		g_wt451_t0.compare_exchange_strong(t0, now);
		return;
	}
	if (now - t0 < 1000000000ull || !g_wt451_t0.compare_exchange_strong(t0, now)) return;
	uint64_t ns[256], n[256], all = 0;
	for (int k = 0; k < 256; k++) ns[k] = g_wt451_ns[k].exchange(0), n[k] = g_wt451_n[k].exchange(0);
	int top[5] = {-1, -1, -1, -1, -1};
	for (int k = 0; k < 256; k++) {
		if (k != IT_INDIRECT_BUFFER && k != IT_INDIRECT_BUFFER_CNST) all += ns[k];
		for (int j = 0; j < 5; j++) {
			if (top[j] < 0 || ns[k] > ns[top[j]]) {
				for (int m = 4; m > j; m--) top[m] = top[m - 1];
				top[j] = k;
				break;
			}
		}
	}
	std::string o;
	for (const int k: top) {
		if (k < 0 || ns[k] == 0) continue;
		char b[96];
		std::snprintf(b, sizeof b, " op 0x%02x %" PRIu64 " packets %.1f ms;", k, n[k], static_cast<double>(ns[k]) / 1e6);
		o += b;
	}
	std::vector<std::pair<uint64_t, Wt451Label>> lab;
	{
		std::lock_guard lk(g_wt451_mu);
		lab.assign(g_wt451_lab.begin(), g_wt451_lab.end());
		g_wt451_lab.clear();
	}
	std::sort(lab.begin(), lab.end(), [](const auto& x, const auto& y) { return x.second.ns > y.second.ns; });
	std::string l;
	for (size_t k = 0; k < lab.size() && k < 3; k++) {
		const uint64_t a = lab[k].first;
		uint32_t       v = 0;
		const bool     rd = Direct::ib451_gpu_mapped(a, 4);
		if (rd) v = *reinterpret_cast<const volatile uint32_t*>(a);
		char b[200];
		std::snprintf(b, sizeof b, " 0x%" PRIx64 " %" PRIu64 " waits %.1f ms (function %u ref 0x%x mask 0x%x, now %s0x%x);", a, lab[k].second.n, static_cast<double>(lab[k].second.ns) / 1e6,
		              lab[k].second.fn, lab[k].second.ref, lab[k].second.mask, rd ? "" : "unreadable ", v);
		l += b;
	}
	std::fprintf(stderr, "[bc5] exp 0451 (tag wt451): %.2f s: replay time outside IB ops %.1f ms; top ops:%s labels waited on (CPU):%s\n", static_cast<double>(now - t0) / 1e9,
	             static_cast<double>(all) / 1e6, o.c_str(), l.empty() ? " none" : l.c_str());
}
struct Wt451 {
	uint64_t        t0 = 0;
	uint32_t        op = 0;
	bool            on = false, done = false;
	const uint32_t* p  = nullptr;
	Wt451(uint32_t o, bool d, const uint32_t* q) : op(o & 0xffu), on(wt451_on()), done(d), p(q) {
		if (on) t0 = wt451_now();
	}
	~Wt451() {
		if (!on) return;
		const uint64_t now = wt451_now(), dt = now - t0;
		g_wt451_ns[op].fetch_add(dt, std::memory_order_relaxed);
		g_wt451_n[op].fetch_add(1, std::memory_order_relaxed);
		if (!done && (op == IT_WAIT_REG_MEM || op == IT_WAIT_REG_MEM64) && ((p[1] >> 4u) & 3u) == 1u) {
			const uint64_t a = (static_cast<uint64_t>(p[2]) | (static_cast<uint64_t>(p[3]) << 32u)) & ~3ull;
			std::lock_guard lk(g_wt451_mu);
			Wt451Label& e = g_wt451_lab[a];
			e.ns += dt, e.n++, e.fn = p[1] & 7u, e.ref = p[4], e.mask = p[5];
		}
		wt451_print(now);
	}
};
static bool jw451_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_CHAIN_JOB_WHY");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		std::fprintf(stderr, "[bc5] exp 0451 (tag jw451): BC5_0451_CHAIN_JOB_WHY=%d (per CHAIN_JOB stop: was the target in a kernel job's list, earlier, later or none; where the link's words came from)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
static std::mutex                                       g_jw451_mu;
static std::unordered_map<const uint32_t*, uint64_t>    g_jw451_reg;  // a buffer handed to the kernel -> the last job number
static std::unordered_map<const uint32_t*, std::pair<uint64_t, uint64_t>> g_jw451_wait; // a stopped target in no list yet -> (jobs at the stop, its EOPs)
static uint64_t g_jw451_jobs = 0; // the last job registered
static uint64_t g_jw451_c[8] {}; // earlier, none yet, later, none-yet overflow, EOP earlier, EOP none yet, EOP later, walked already
static uint64_t g_jw451_src[5] {}; // copy, live same target, live rewritten, guest, unknown
static uint64_t g_jw451_unmapped = 0, g_jw451_lines = 0;
static void jw451_reg(const uint32_t* a, uint64_t n) { // under g_jw451_mu
	if (a == nullptr) return;
	g_jw451_reg[a] = n;
	if (g_jw451_reg.size() > (1u << 21u)) g_jw451_reg.clear();
	if (g_jw451_wait.empty()) return;
	const auto it = g_jw451_wait.find(a);
	if (it == g_jw451_wait.end()) return;
	const uint64_t gap = n - it->second.first, eop = it->second.second;
	g_jw451_wait.erase(it);
	g_jw451_c[2]++;
	if (eop != 0) g_jw451_c[6]++;
	const uint64_t k = g_jw451_c[2];
	if (k <= 16 || (k & (k - 1)) == 0 || eop != 0)
		std::fprintf(stderr, "[bc5] exp 0451 (tag jw451): a stopped target %p was handed to the kernel by a LATER job #%" PRIu64 ", %" PRIu64 " jobs after the stop (%" PRIu64 " EOPs; #%" PRIu64 " later)\n",
		             static_cast<const void*>(a), n, gap, eop, k);
}
static void jw451_job_begin(uint64_t n) { // under g_jw451_mu
	if (n > g_jw451_jobs) g_jw451_jobs = n;
}
static void jw451_stop(int why, const uint32_t* a, uint32_t size, uint64_t eop) {
	if (!jw451_on() || why == 0) return;
	// where the link's words came from
	int            src = 4;
	const uint32_t* q  = t_jw451_q;
	const uint32_t* pk = t_jw451_pkt;
	uint64_t        ca = 0;
	if (q != nullptr && pk != nullptr) {
		if (q == pk) src = 3;
		else if (q == t_rs454_live) {
			src = 2;
			if (const GpuDone* g = gd_first(pk); g != nullptr && g->words && g->words->size() == g->done.size()) {
				const size_t o = static_cast<size_t>(pk - g->buf);
				if (o + 4 <= g->words->size()) {
					const uint32_t* w = g->words->data() + o;
					ca = addr64(w[1], w[2], 0xffu);
					if (ca == reinterpret_cast<uint64_t>(a)) src = 1;
				}
			}
		} else src = 0;
	}
	const bool mapped = Direct::ib451_gpu_mapped(reinterpret_cast<uint64_t>(a), static_cast<uint64_t>(size) * 4u);
	static const char* kSrc[5] = {"the job's copy", "read live, the copy's target the same", "read live, REWRITTEN after the job (the copy's target differs)", "the guest's memory", "unknown"};
	std::lock_guard lk(g_jw451_mu);
	g_jw451_src[src]++;
	if (!mapped) g_jw451_unmapped++;
	const char* cls = "?";
	uint64_t    gap = 0;
	int         at  = -1;
	if (why == 1) {
		const auto it = g_jw451_reg.find(a);
		if (it != g_jw451_reg.end()) {
			g_jw451_c[0]++, cls = "in an EARLIER kernel job's list", gap = g_jw451_jobs - it->second;
			if (eop != 0) g_jw451_c[4]++;
		} else if (g_jw451_wait.size() < 65536) {
			g_jw451_c[1]++, cls = "in NO kernel job's list so far";
			if (eop != 0) g_jw451_c[5]++;
			g_jw451_wait[a] = {g_jw451_jobs, eop};
		} else {
			g_jw451_c[3]++, cls = "in no list so far (not kept: overflow)";
		}
	} else {
		g_jw451_c[7]++, cls = "walked already";
		for (size_t k = 0; k < t_jf451_seen.size(); k++)
			if (t_jf451_seen[k] == a) { at = static_cast<int>(k); break; }
	}
	const uint64_t k = ++g_jw451_lines;
	if (k <= 16 || (k & (k - 1)) == 0 || (eop != 0 && g_jw451_c[4] + g_jw451_c[5] <= 64))
		std::fprintf(stderr, "[bc5] exp 0451 (tag jw451): stop #%" PRIu64 " %p (%u dwords, %" PRIu64 " EOPs, %s): %s; link words from %s%s; gap %" PRIu64 " jobs; walked list place %d of %zu (0: the top buffer)\n",
		             k, static_cast<const void*>(a), size, eop, mapped ? "GPU-mapped" : "NOT GPU-mapped", cls, kSrc[src],
		             src == 2 ? (ca != 0 ? "" : " (no copy)") : "", gap, at, t_jf451_seen.size());
	if ((k & (k - 1)) == 0)
		std::fprintf(stderr, "[bc5] exp 0451 (tag jw451): %" PRIu64 " stops: not covered %" PRIu64 " = earlier job %" PRIu64 " + none so far %" PRIu64 " (of them later %" PRIu64 ", still none %zu) + overflow %" PRIu64 "; with EOPs: earlier %" PRIu64 " none so far %" PRIu64 " later %" PRIu64 "; walked already %" PRIu64 "; words: copy %" PRIu64 ", live same %" PRIu64 ", live rewritten %" PRIu64 ", guest %" PRIu64 ", unknown %" PRIu64 "; not GPU-mapped %" PRIu64 "\n",
		             k, g_jw451_c[0] + g_jw451_c[1] + g_jw451_c[3], g_jw451_c[0], g_jw451_c[1], g_jw451_c[2], g_jw451_wait.size(), g_jw451_c[3], g_jw451_c[4], g_jw451_c[5], g_jw451_c[6], g_jw451_c[7],
		             g_jw451_src[0], g_jw451_src[1], g_jw451_src[2], g_jw451_src[3], g_jw451_src[4], g_jw451_unmapped);
}
#else
static inline void jw451_stop(int, const uint32_t*, uint32_t, uint64_t) {}
#endif
''')
sub("\t\tg_jf451_eop += eop;\n\t}\n", "\t\tg_jf451_eop += eop;\n\t}\n\tjw451_stop(why, a, size, eop); // exp 0451 (tag jw451)\n")
sub("t_vb451_parent = buf, t_vb451_copy = q != buf + i; // exp 0451 (u94, tag vb451)\n",
    "t_vb451_parent = buf, t_vb451_copy = q != buf + i; // exp 0451 (u94, tag vb451)\n\t\t\t\t\tt_jw451_pkt = buf + i, t_jw451_q = q; // exp 0451 (tag jw451)\n")
old = "\t\t\tif (op == IT_WAIT_REG_MEM) mg451_wait(p, len); // exp 0451 (tag mg451): the GPU's waits too\n#endif\n"
sub(old, old + "#ifndef BC5_LEAN\n\t\t\tWt451 wt451(op, done, p); // exp 0451 (tag wt451)\n#endif\n")

# (c) the registry: every buffer of a kernel job, at the two places the marks are set
old = "\t\tSoftCp::set_gpu_executed(s.src, s.n, local);\n\t}\n}\n"
sub(old, old + r'''#ifndef BC5_LEAN
// exp 0451 (tag jw451): see mkjw451p.py; the buffers this job handed to the kernel
template <class N>
static void jw451_job(const Chain* chain, const uint32_t* ib, const N& nested, uint64_t n) {
	if (!SoftCp::jw451_on()) return;
	std::lock_guard lk(SoftCp::g_jw451_mu);
	SoftCp::jw451_job_begin(n);
	if (chain == nullptr) SoftCp::jw451_reg(ib, n);
	else
		for (const ChainSeg& s: chain->segs) SoftCp::jw451_reg(s.src, n);
	for (const auto& nb: nested) SoftCp::jw451_reg(reinterpret_cast<const uint32_t*>(nb.cpu_addr), n);
}
#endif
''')
old = ("\t\tchain_mark_executed(chain, ib, num_dwords, r.executed_offsets);\n\t\tfor (const auto& nb: r.nested) {\n"
       "\t\t\tSoftCp::set_gpu_executed(reinterpret_cast<const uint32_t*>(nb.cpu_addr), nb.num_dwords, nb.executed_offsets);\n\t\t}\n")
sub(old, old + "#ifndef BC5_LEAN\n\t\tjw451_job(chain, ib, r.nested, n); // exp 0451 (tag jw451)\n#endif\n", 2)

open(out, "wb").write(t.encode("utf-8"))
print("mkjw451p: ok")
