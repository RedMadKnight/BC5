#!/usr/bin/env python3
# BC5 exp 0439 (tag xw439, 11-26 night, the top session's order after the pin-boot runs ZT15/ZT16): the xq439 watchdog v3.
#   1. A defect in a safety, fixed first: v2 released EVERY unmet memory wait it parsed in a job's root and pieces, also
#      waits the GPU had not reached and "waits" whose word held data; in ZT16 it wrote 1 over words holding 0xc0017904,
#      0xefdf2478, 0x5c3b0000 and 0x870. v3 releases, per pass (every 50 ms), only the wait each ring's HEAD job (the
#      oldest job in flight on that ring) stands at: the first unmet wait in stream order (root, its INDIRECT_BUFFER
#      targets in place, a COND_EXEC with a zero word skipping its packets, a chain ending the buffer), and only by a
#      forward write: for ==, >= and > when the word is below the reference (difference under 2^31); a word above it is
#      taken as passed and the walk goes on; <, <= and != are never written (the record names them). v2's list of every
#      parsed wait stays in the record, written as "listed, not released".
#   2. Before anything is released the record writes (journal lines "xw439 ..."):
#      - each head's standing wait: its label, function, reference, value, the buffer and dword it sits at;
#      - every registered chain slot (ADR 0010 mode 2): owner thread, F16 phase, held segments and dwords, replays,
#        ADR 0013 hold conditions, and which of its pending writes (F10 write set, hold writes) are standing labels;
#      - g_cq_fences and g_cq_items against the cap of 24, and whether a flip's drain runs (dc439 before/after the
#        decompress, from which thread, since when);
#      - every thread of the process: name, state, wchan, the syscall line, the host wait site it marked (the fence
#        cap, drain(), wait_jobs(), the ring mutex, g_dev_mutex, the ring rule's HOLD, xq_gate) with its age, and a
#        backtrace taken in the thread by a signal (SIGRTMIN+7), each frame as object+offset (addr2line later);
#      - the kernel side: per job in flight its kernel fence (signalled or not) and per ring the last submitted seq.
#   Normal build only (the watchdog is not in lean); the marks are no-ops in lean.
# Usage: python3 mkxw439.py <d2/new> <d2/be>   (after mkp443.py)
import os
import sys

NEW, BE = sys.argv[1], sys.argv[2]


def load(p):
    s = open(p, 'rb').read().decode('utf-8', 'surrogateescape')
    return s.replace('\r\n', '\n'), '\r\n' in s


def save(p, s, crlf):
    if crlf:
        s = s.replace('\n', '\r\n')
    open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))


def rep(s, a, b):
    assert s.count(a) == 1, (a[:90], s.count(a))
    return s.replace(a, b)


# ---- backend: two read-only queries for the record
hp = os.path.join(BE, 'include/bc5/direct.hpp')
hs, hc = load(hp)
assert '(tag xw439)' not in hs and '(tag p443k' in hs
hs = rep(hs, "    bool wait_idle(std::uint64_t timeout_ns);\n",
         "    bool wait_idle(std::uint64_t timeout_ns);\n"
         "    // exp 0439 (tag xw439): the watchdog's record: has the kernel fence of job `seq_no` on `ring` signalled (no wait),\n"
         "    // and the last seq submitted on a ring (kGfxRing or a compute index; 0 = none)\n"
         "    bool fence_signaled(int ring, std::uint64_t seq_no);\n"
         "    std::uint64_t last_submitted(int ring) const;\n")
save(hp, hs, hc)
dp = os.path.join(BE, 'src/direct.cpp')
ds, dc = load(dp)
assert '(tag xw439)' not in ds
ds = rep(ds, "bool Device::wait_idle(std::uint64_t timeout_ns) {\n",
         "bool Device::fence_signaled(int ring, std::uint64_t seq_no) { // exp 0439 (tag xw439)\n"
         "    if (seq_no == 0) return true;\n"
         "    amdgpu_cs_fence fence = impl_->fence_of(ring, seq_no);\n"
         "    std::uint32_t expired = 0;\n"
         "    return amdgpu_cs_query_fence_status(&fence, 0, 0, &expired) == 0 && expired != 0;\n"
         "}\n"
         "std::uint64_t Device::last_submitted(int ring) const { // exp 0439 (tag xw439)\n"
         "    if (ring == kGfxRing) return impl_->last_seq.load();\n"
         "    return ring >= 0 && ring < kComputeRings ? impl_->last_seq_comp[ring].load() : 0;\n"
         "}\n\n"
         "bool Device::wait_idle(std::uint64_t timeout_ns) {\n")
save(dp, ds, dc)

# ---- host
p = os.path.join(NEW, 'bc5LleAgc.cpp')
s, c = load(p)
assert '(tag xw439)' not in s and '(tag p443k' in s and '(tag xq439)' in s

s = rep(s, "#include <sys/syscall.h>  // experiment 0379: SYS_gettid\n",
        "#include <sys/syscall.h>  // experiment 0379: SYS_gettid\n"
        "#include <dlfcn.h>        // exp 0439 (tag xw439): dladdr for the record's frames\n"
        "#include <execinfo.h>     // exp 0439 (tag xw439): backtrace in the signalled thread\n"
        "#include <signal.h>       // exp 0439 (tag xw439): SIGRTMIN+7\n"
        "#include <dirent.h>       // exp 0439 (tag xw439): /proc/self/task\n")

# the host wait sites, before ChainSlot
SITES = r'''// exp 0439 (tag xw439): the host wait site each thread stands in (a mark, set on entry and cleared on leaving), for the
// watchdog's record; a thread's entry is made at its first mark and never freed (a few dozen threads).
#ifndef BC5_LEAN
struct XwSite {
	pid_t                       tid = 0;
	std::atomic<const char*>    site {nullptr};
	std::atomic<uint64_t>       since {0};
};
static std::mutex             g_xw_sites_mu;
static std::vector<XwSite*>   g_xw_sites;
static std::atomic<const char*> g_xw_drain_from {nullptr}; // a flip's drain: which one
static std::atomic<uint64_t>    g_xw_drain_ns {0};
static std::atomic<pid_t>       g_xw_drain_tid {0};
static XwSite& xw_site() {
	thread_local XwSite* t = nullptr;
	if (t == nullptr) {
		t      = new XwSite;
		t->tid = static_cast<pid_t>(syscall(SYS_gettid));
		std::lock_guard lk(g_xw_sites_mu);
		g_xw_sites.push_back(t);
	}
	return *t;
}
static void xw_mark(const char* where) {
	XwSite& t = xw_site();
	t.since.store(where != nullptr ? SoftCp::now_ns() : 0);
	t.site.store(where);
}
static void xw_drain_from(const char* where) {
	g_xw_drain_ns.store(where != nullptr ? SoftCp::now_ns() : 0);
	g_xw_drain_tid.store(where != nullptr ? static_cast<pid_t>(syscall(SYS_gettid)) : 0);
	g_xw_drain_from.store(where);
}
static bool xw_f4_writer_waits_gpu(int ring, uint64_t seq); // exp 0439 (tag xw439): F4 gated on pinned rings
#else
static inline void xw_mark(const char*) {}
static inline void xw_drain_from(const char*) {}
static inline bool xw_f4_writer_waits_gpu(int, uint64_t) { return false; }
#endif
static std::atomic<uint64_t> g_xw_f4_added {0}, g_xw_f4_skipped {0}; // exp 0439 (tag xw439)
struct ChainSlot {
'''
s = rep(s, "struct ChainSlot {\n", SITES)
s = rep(s, "\tbool                         ng_marked = false; // exp 0438 (ngcount): counted in g_ng_live (under mu)\n",
        "\tbool                         ng_marked = false; // exp 0438 (ngcount): counted in g_ng_live (under mu)\n"
        "\tpid_t                        xw_tid    = 0;     // exp 0439 (tag xw439): the owner thread (at chain_register)\n")
s = rep(s, "\tg_chains.push_back(&s);\n\ts.registered = true;\n",
        "\tg_chains.push_back(&s);\n\ts.registered = true;\n"
        "\ts.xw_tid = static_cast<pid_t>(syscall(SYS_gettid)); // exp 0439 (tag xw439)\n")

# marks
s = rep(s, "\t\tconst uint64_t t_cap = SoftCp::now_ns();\n\t\twhile (g_cq_fences.load() >= max_in_flight || g_recovering.load()) std::this_thread::sleep_for(std::chrono::microseconds(50));\n",
        "\t\tconst uint64_t t_cap = SoftCp::now_ns();\n"
        "\t\tif (g_cq_fences.load() >= max_in_flight || g_recovering.load()) xw_mark(\"the 24-fence cap\"); // exp 0439 (tag xw439)\n"
        "\t\twhile (g_cq_fences.load() >= max_in_flight || g_recovering.load()) std::this_thread::sleep_for(std::chrono::microseconds(50));\n"
        "\t\txw_mark(nullptr);\n")
s = rep(s, "\tif (su) su_ring = std::unique_lock<std::mutex>(g_su436_ring_mu[qring == bc5::direct::kGfxRing ? bc5::direct::kComputeRings : qring]);\n\tstd::unique_lock<std::mutex> lock(g_dev_mutex);\n",
        "\txw_mark(\"the ring mutex (su436)\"); // exp 0439 (tag xw439)\n"
        "\tif (su) su_ring = std::unique_lock<std::mutex>(g_su436_ring_mu[qring == bc5::direct::kGfxRing ? bc5::direct::kComputeRings : qring]);\n"
        "\txw_mark(\"g_dev_mutex\");\n"
        "\tstd::unique_lock<std::mutex> lock(g_dev_mutex);\n"
        "\txw_mark(nullptr);\n")
s = rep(s, "\tbc5::load_stat::Scope ls_scope(bc5::load_stat::kDrain); // experiment 0415 (ls415)\n\twhile (g_cq_items.load() != 0) std::this_thread::sleep_for(std::chrono::microseconds(50));\n",
        "\tbc5::load_stat::Scope ls_scope(bc5::load_stat::kDrain); // experiment 0415 (ls415)\n"
        "\txw_mark(\"drain(): every ring until g_cq_items is 0\"); // exp 0439 (tag xw439)\n"
        "\twhile (g_cq_items.load() != 0) std::this_thread::sleep_for(std::chrono::microseconds(50));\n"
        "\txw_mark(nullptr);\n")
s = rep(s, "\tbc5::load_stat::Scope ls_scope(bc5::load_stat::kWaitJobs); // experiment 0415 (ls415)\n\tg_dev->wait_idle(2'000'000'000ull);\n",
        "\tbc5::load_stat::Scope ls_scope(bc5::load_stat::kWaitJobs); // experiment 0415 (ls415)\n"
        "\txw_mark(\"wait_jobs(): wait_idle up to 2 s\"); // exp 0439 (tag xw439)\n"
        "\tg_dev->wait_idle(2'000'000'000ull);\n"
        "\txw_mark(nullptr);\n")
s = rep(s, "\tdrain(); // the frame's jobs on every ring are done: the surface holds the title's last write\n",
        "\txw_drain_from(\"dc439: before the decompress\"); // exp 0439 (tag xw439)\n"
        "\tdrain(); // the frame's jobs on every ring are done: the surface holds the title's last write\n"
        "\txw_drain_from(nullptr);\n")
s = rep(s, "\tsubmit_now(ib.data(), static_cast<uint32_t>(ib.size()), \"dc439\", bc5::direct::kGfxRing, nullptr);\n\tdrain();\n",
        "\tsubmit_now(ib.data(), static_cast<uint32_t>(ib.size()), \"dc439\", bc5::direct::kGfxRing, nullptr);\n"
        "\txw_drain_from(\"dc439: after the decompress\"); // exp 0439 (tag xw439)\n"
        "\tdrain();\n"
        "\txw_drain_from(nullptr);\n")
s = rep(s, "static void xq_gate() { // at a title submit (normal build): nothing new goes while the watchdog drains\n\twhile (g_xq_drain.load()) std::this_thread::sleep_for(std::chrono::milliseconds(1));\n",
        "static void xq_gate() { // at a title submit (normal build): nothing new goes while the watchdog drains\n"
        "\tif (g_xq_drain.load()) xw_mark(\"xq_gate (the watchdog's block)\"); // exp 0439 (tag xw439)\n"
        "\twhile (g_xq_drain.load()) std::this_thread::sleep_for(std::chrono::milliseconds(1));\n")
s = rep(s, "\t\t\tconst uint64_t h = ++g_xq_holds;\n",
        "\t\t\tconst uint64_t h = ++g_xq_holds;\n\t\t\txw_mark(\"the xq439 ring rule's HOLD\"); // exp 0439 (tag xw439)\n")
s = rep(s, "\t\t\tif (b <= 64 || (b & 0x3ffu) == 0) journal(\"xq439 ring: queue %d -> ring %d%s (%\" PRIu64 \" choices)\\n\", queue, pick, w ? \", carries a wait\" : \"\", b);\n\t\t\treturn pick;\n",
        "\t\t\tif (b <= 64 || (b & 0x3ffu) == 0) journal(\"xq439 ring: queue %d -> ring %d%s (%\" PRIu64 \" choices)\\n\", queue, pick, w ? \", carries a wait\" : \"\", b);\n"
        "\t\t\tif (held) xw_mark(nullptr); // exp 0439 (tag xw439)\n"
        "\t\t\treturn pick;\n")

# v3 release: the head's standing wait only, forward writes only
OLD_REL_HEAD = "static size_t xq_release_job(const Rr439Job& j, const bc5::direct::MappingIndex* pm, bool log) {\n"
NEW_REL = r'''// exp 0439 (tag xw439): the wait a head job stands at: the first unmet memory wait in stream order. `at` gets the
// buffer and dword. A word above the reference of ==, >= or > is taken as passed (the walk goes on).
struct XwWait {
	const uint32_t* p     = nullptr;
	const uint32_t* buf   = nullptr;
	uint32_t        off   = 0;
	int             depth = 0;
	uint64_t        label = 0, cpu = 0, cur = 0, ref = 0, mask = 0;
	uint32_t        fn    = 0;
	bool            is64  = false;
	uint32_t        passed = 0; // waits taken as passed before it
};
static uint64_t xw_cpu_of(uint64_t label, const bc5::direct::MappingIndex* pm) {
	if (pm != nullptr && covered_sorted(*pm, label & ~7ull, 8)) return label;
	if (g_dev && g_dev->code_area() != nullptr && label >= bc5::direct::Device::kCodeVa && label < bc5::direct::Device::kCodeVa + (8ull << 20))
		return reinterpret_cast<uint64_t>(g_dev->code_area()) + (label - bc5::direct::Device::kCodeVa);
	return 0;
}
// 1 found (out set), 0 the buffer ended, 2 a chain ended it (the caller stops too), -1 the budget ran out
static int xw_walk(const uint32_t* ib, uint32_t n, const bc5::direct::MappingIndex* pm, int depth, uint32_t& budget, XwWait& out) {
	for (uint32_t i = 0; i < n;) {
		if (budget == 0) return -1;
		const uint32_t h = ib[i], type = h >> 30u;
		uint32_t       len = 1;
		if (type == 3 || type == 0) { const uint32_t cn = (h >> 16u) & 0x3fffu; len = cn == 0x3fffu ? 1 : cn + 2; }
		else if (type != 2) return 0;
		if (i + len > n) return 0;
		budget = budget > len ? budget - len : 0;
		const uint32_t  op = (h >> 8u) & 0xffu;
		const uint32_t* p  = ib + i;
		if (type == 3 && op == 0x22 && len >= 5) { // COND_EXEC: a zero word skips exec_count dwords
			const uint64_t a = (p[1] & ~3u) | (static_cast<uint64_t>(p[2] & 0xffffu) << 32u);
			const uint64_t ca = a != 0 ? xw_cpu_of(a, pm) : 0;
			if (ca != 0 && *reinterpret_cast<const volatile uint32_t*>(ca) == 0) len += p[4] & 0x3fffu;
		} else if (type == 3 && (op == 0x3f || op == 0x33) && len >= 4) { // INDIRECT_BUFFER: in place; the chain bit ends this buffer
			// 11-26 (QT40): as ib_chain.hpp's targets_of (address hi & 0xff, size 19:0, chain bit 20), and a CHAIN continues at
			// the same depth in a loop (the dcb's 70-piece chain was cut at depth 8 when each chain recursed one level)
			const uint64_t a     = (p[1] & ~3u) | (static_cast<uint64_t>(p[2] & 0xffu) << 32u);
			const uint32_t sz    = p[3] & 0xfffffu;
			const bool     chain = ((p[3] >> 20u) & 1u) != 0;
			const bool     ok    = sz != 0 && pm != nullptr && covered_sorted(*pm, a, static_cast<uint64_t>(sz) * 4u);
			if (chain) {
				if (!ok) return 2;
				ib = reinterpret_cast<const uint32_t*>(a);
				n  = sz;
				i  = 0;
				continue;
			}
			if (depth < 8 && ok) {
				const int r = xw_walk(reinterpret_cast<const uint32_t*>(a), sz, pm, depth + 1, budget, out);
				if (r == 1 || r == -1) return r;
			}
		} else if (type == 3 && ((op == 0x3c && len >= 6) || (op == 0x93 && len >= 9)) && ((p[1] >> 4u) & 1u) != 0) {
			const bool     is64  = op == 0x93;
			const uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
			const uint64_t cpu   = xw_cpu_of(label, pm);
			if (cpu != 0) {
				const uint64_t cur  = is64 ? *reinterpret_cast<const volatile uint64_t*>(cpu) : *reinterpret_cast<const volatile uint32_t*>(cpu);
				const uint64_t ref  = is64 ? (p[4] | (static_cast<uint64_t>(p[5]) << 32u)) : p[4];
				const uint64_t mask = is64 ? (p[6] | (static_cast<uint64_t>(p[7]) << 32u)) : p[5];
				const uint64_t cv = cur & mask, rv = ref & mask;
				const uint32_t fn = p[1] & 7u;
				bool met = false;
				switch (fn) {
					case 0: met = true; break;
					case 1: met = cv < rv; break;
					case 2: met = cv <= rv; break;
					case 3: met = cv == rv; break;
					case 4: met = cv != rv; break;
					case 5: met = cv >= rv; break;
					case 6: met = cv > rv; break;
					default: met = true; break;
				}
				const bool above = (fn == 3 || fn == 5 || fn == 6) && !met && static_cast<uint32_t>(cv - rv) < 0x80000000u; // the word is past the reference
				if (!met && above) out.passed++;
				else if (!met) {
					out.p = p; out.buf = ib; out.off = i; out.depth = depth; out.label = label; out.cpu = cpu; out.cur = cur; out.ref = ref; out.mask = mask; out.fn = fn; out.is64 = is64;
					return 1;
				}
			}
		}
		i += len;
	}
	return 0;
}
static bool xw_head_wait(const Rr439Job& j, const bc5::direct::MappingIndex* pm, XwWait& out) {
	if (j.ibc.empty()) return false;
	uint32_t budget = 1u << 22;
	return xw_walk(j.ibc.data(), static_cast<uint32_t>(j.ibc.size()), pm, 0, budget, out) == 1;
}
// a forward write that meets it: ==, >=: the reference; >: the reference + 1; never <, <=, !=
static bool xw_release(const XwWait& w) {
	if (w.cpu == 0 || !(w.fn == 3 || w.fn == 5 || w.fn == 6)) return false;
	const uint64_t v = (w.cur & ~w.mask) | ((w.fn == 6 ? w.ref + 1 : w.ref) & w.mask);
	if (w.is64) *reinterpret_cast<volatile uint64_t*>(w.cpu) = v;
	else *reinterpret_cast<volatile uint32_t*>(w.cpu) = static_cast<uint32_t>(v);
	return true;
}
// the record's backtrace: one thread at a time, taken in the thread by SIGRTMIN+7
static constexpr int kXwFrames = 24;
static std::atomic<pid_t> g_xw_bt_tid {0};
static std::atomic<int>   g_xw_bt_n {-1};
static void*              g_xw_bt_f[kXwFrames];
static void xw_bt_handler(int, siginfo_t*, void*) {
	if (static_cast<pid_t>(syscall(SYS_gettid)) != g_xw_bt_tid.load()) return;
	const int k = backtrace(g_xw_bt_f, kXwFrames);
	g_xw_bt_n.store(k);
}
static void xw_bt_install() {
	void* warm[4];
	(void)backtrace(warm, 4); // loads the unwinder outside a handler
	struct sigaction sa {};
	sa.sa_sigaction = xw_bt_handler;
	sa.sa_flags     = SA_SIGINFO | SA_RESTART;
	sigemptyset(&sa.sa_mask);
	sigaction(SIGRTMIN + 7, &sa, nullptr);
}
static std::string xw_read1(const std::string& path) {
	std::string r;
	if (FILE* f = std::fopen(path.c_str(), "r")) {
		char b[512];
		if (std::fgets(b, sizeof b, f) != nullptr) r = b;
		std::fclose(f);
	}
	while (!r.empty() && (r.back() == '\n' || r.back() == '\r')) r.pop_back();
	return r;
}
static void xw_record(const std::vector<Rr439Job>& heads_in, const bc5::direct::MappingIndex* pm) {
	const uint64_t now = SoftCp::now_ns();
	Dl_info        self {};
	dladdr(reinterpret_cast<void*>(&xw_bt_handler), &self);
	journal("xw439 record: the emulator's base %p (%s): frames are object+offset for addr2line\n", self.dli_fbase, self.dli_fname != nullptr ? self.dli_fname : "?");
	// 1. the heads' standing waits
	std::vector<uint64_t> standing;
	for (size_t sidx = 0; sidx < heads_in.size(); sidx++) {
		const Rr439Job& h = heads_in[sidx];
		if (h.id == 0) continue;
		XwWait w;
		const bool f = xw_head_wait(h, pm, w);
		const bool ks = g_dev && h.kseq != 0 ? g_dev->fence_signaled(h.ring, h.kseq) : false;
		if (f) {
			standing.push_back(w.label);
			journal("xw439 head: ring %s job #%" PRIu64 " %s queue %d kseq %" PRIu64 " (kernel fence %s): stands at the wait on 0x%" PRIx64 " fn %u ref 0x%" PRIx64 " value 0x%" PRIx64 " mask 0x%" PRIx64 ", buffer %p dword %u depth %d (%u waits before it taken as passed)\n",
			        sidx == heads_in.size() - 1 ? "gfx" : std::to_string(sidx).c_str(), h.n, h.kind, h.queue, h.kseq, ks ? "SIGNALLED" : "not signalled", w.label, w.fn, w.ref, w.cur, w.mask, static_cast<const void*>(w.buf), w.off, w.depth, w.passed);
		} else
			journal("xw439 head: ring %s job #%" PRIu64 " %s queue %d kseq %" PRIu64 " (kernel fence %s): NO unmet wait found in stream order (%u taken as passed): it stands elsewhere\n",
			        sidx == heads_in.size() - 1 ? "gfx" : std::to_string(sidx).c_str(), h.n, h.kind, h.queue, h.kseq, ks ? "SIGNALLED" : "not signalled", w.passed);
	}
	// 2. the kernel side: every job in flight
	{
		std::vector<Rr439Job> live;
		{
			std::lock_guard lk(g_rr_mu);
			for (const Rr439Job& j: g_rr_jobs)
				if (j.id != 0 && !j.done) live.push_back(j);
		}
		for (const Rr439Job& j: live)
			journal("xw439 job: #%" PRIu64 " %s ring %d queue %d kseq %" PRIu64 " %.3f s: kernel fence %s\n", j.n, j.kind, j.ring, j.queue, j.kseq, now > j.t_sub ? static_cast<double>(now - j.t_sub) / 1e9 : 0.0,
			        g_dev && j.kseq != 0 ? (g_dev->fence_signaled(j.ring, j.kseq) ? "SIGNALLED" : "not signalled") : "-");
		if (g_dev) {
			std::string l = "xw439 rings: last submitted gfx " + std::to_string(g_dev->last_submitted(bc5::direct::kGfxRing));
			for (int r = 0; r < bc5::direct::kComputeRings; r++) l += " c" + std::to_string(r) + " " + std::to_string(g_dev->last_submitted(r));
			journal("%s\n", l.c_str());
		}
	}
	// 3. the fence cap and the flip's drain
	{
		const char* d = g_xw_drain_from.load();
		const uint64_t dn = g_xw_drain_ns.load();
		journal("xw439 host: g_cq_fences %u (cap 24), g_cq_items %u; F4 kernel dependencies added %" PRIu64 ", skipped on pinned rings %" PRIu64 "; a flip's drain: %s (thread %d, %.3f s)\n", g_cq_fences.load(), g_cq_items.load(), g_xw_f4_added.load(), g_xw_f4_skipped.load(), d != nullptr ? d : "none",
		        static_cast<int>(g_xw_drain_tid.load()), d != nullptr && now > dn ? static_cast<double>(now - dn) / 1e9 : 0.0);
	}
	// 4. the chain slots
	{
		std::vector<ChainSlot*> sl;
		{
			std::lock_guard rk(g_f10_reg_mu);
			sl = g_f10_reg;
		}
		for (ChainSlot* cs: sl) {
			std::unique_lock lk(cs->mu, std::defer_lock);
			bool got = false;
			for (int k = 0; k < 50 && !(got = lk.try_lock()); k++) std::this_thread::sleep_for(std::chrono::microseconds(100));
			if (!got) {
				journal("xw439 chain: thread %d: slot busy (its mutex held 5 ms), F16 phase %d\n", static_cast<int>(cs->xw_tid), cs->f16_phase.load());
				continue;
			}
			size_t nw = 0, nh = 0;
			std::string hit;
			for (const uint64_t a: cs->f10_writes)
				if (std::find(standing.begin(), standing.end(), a & ~3ull) != standing.end()) { nw++; char b[40]; std::snprintf(b, sizeof b, " 0x%" PRIx64, a); hit += b; }
			for (const uint64_t a: cs->hold_writes)
				if (std::find(standing.begin(), standing.end(), a & ~3ull) != standing.end()) { nh++; char b[40]; std::snprintf(b, sizeof b, " h0x%" PRIx64, a); hit += b; }
			journal("xw439 chain: thread %d: F16 phase %d, cross %d, in_submit %d, %zu segments %zu dwords held for %.3f s, %zu replays, %zu ADR 0013 holds, %zu F10 writes (%zu flight), %zu of them standing labels, %zu hold writes standing:%s\n",
			        static_cast<int>(cs->xw_tid), cs->f16_phase.load(), cs->cross ? 1 : 0, cs->in_submit ? 1 : 0, cs->c.segs.size(), cs->c.buf.size(),
			        cs->open_ns != 0 && now > cs->open_ns ? static_cast<double>(now - cs->open_ns) / 1e9 : 0.0, cs->soft.size(), cs->hold.size(), cs->f10_writes.size(), cs->f10_flight.size(), nw, nh, hit.c_str());
		}
	}
	// 5. every thread: name, state, wchan, syscall, the marked host site, a backtrace
	{
		std::vector<std::pair<pid_t, std::pair<const char*, uint64_t>>> marks;
		{
			std::lock_guard lk(g_xw_sites_mu);
			for (const XwSite* t: g_xw_sites) marks.push_back({t->tid, {t->site.load(), t->since.load()}});
		}
		const pid_t me = static_cast<pid_t>(syscall(SYS_gettid)), pid = getpid();
		DIR* dd = opendir("/proc/self/task");
		std::vector<pid_t> tids;
		if (dd != nullptr) {
			while (const dirent* e = readdir(dd))
				if (e->d_name[0] >= '0' && e->d_name[0] <= '9') tids.push_back(static_cast<pid_t>(std::atoi(e->d_name)));
			closedir(dd);
		}
		std::sort(tids.begin(), tids.end());
		for (const pid_t t: tids) {
			const std::string base = "/proc/self/task/" + std::to_string(t) + "/";
			const std::string comm = xw_read1(base + "comm"), wchan = xw_read1(base + "wchan"), sc = xw_read1(base + "syscall"), st = xw_read1(base + "stat");
			char state = '?';
			if (const size_t q = st.rfind(')'); q != std::string::npos && q + 2 < st.size()) state = st[q + 2];
			const char* site = nullptr;
			uint64_t    since = 0;
			for (const auto& m: marks)
				if (m.first == t) { site = m.second.first; since = m.second.second; }
			std::string fr;
			if (t != me) {
				g_xw_bt_n.store(-1);
				g_xw_bt_tid.store(t);
				if (syscall(SYS_tgkill, pid, t, SIGRTMIN + 7) == 0)
					for (int k = 0; k < 200 && g_xw_bt_n.load() < 0; k++) std::this_thread::sleep_for(std::chrono::microseconds(100));
				const int n = g_xw_bt_n.load();
				g_xw_bt_tid.store(0);
				for (int k = 2; k < n; k++) { // 0, 1: the handler and the signal frame
					Dl_info di {};
					char    b[160];
					if (dladdr(g_xw_bt_f[k], &di) != 0 && di.dli_fname != nullptr) {
						const char* bn = std::strrchr(di.dli_fname, '/');
						std::snprintf(b, sizeof b, " %s+0x%zx", bn != nullptr ? bn + 1 : di.dli_fname, static_cast<size_t>(reinterpret_cast<uintptr_t>(g_xw_bt_f[k]) - reinterpret_cast<uintptr_t>(di.dli_fbase)));
					} else std::snprintf(b, sizeof b, " %p", g_xw_bt_f[k]);
					fr += b;
				}
				if (n < 0) fr = " (no backtrace in 20 ms)";
			} else fr = " (the watchdog itself)";
			journal("xw439 thread: %d %s state %c wchan %s syscall [%s] site %s%s: frames%s\n", static_cast<int>(t), comm.c_str(), state, wchan.c_str(), sc.c_str(), site != nullptr ? site : "-",
			        site != nullptr && now > since ? (" for " + std::to_string(static_cast<double>(now - since) / 1e9) + " s").c_str() : "", fr.c_str());
		}
	}
	journal("xw439 record: end (%.3f s)\n", static_cast<double>(SoftCp::now_ns() - now) / 1e9);
}
// exp 0439 (tag xw439, the top session's point 1): on pinned rings with a GPU-side cross-queue wait switch on, no F4
// kernel dependency of a job on a writer job that itself waits on the GPU (memory waits in its root or pieces): the
// dependency waits for the writer's FINISHED fence, a cycle when the writer waits for this side (ZT16: 3 such lines).
static bool xw_f4_writer_waits_gpu(int ring, uint64_t seq) {
	if (!p443_pinned() || !(xq_gfx_on() || xq_acb_on())) return false;
	Rr439Job w;
	{
		std::lock_guard lk(g_rr_mu);
		for (const Rr439Job& j: g_rr_jobs)
			if (j.id != 0 && !j.done && j.ring == ring && j.kseq == seq) { w = j; break; }
	}
	if (w.id == 0 || w.ibc.empty()) return false;
	std::vector<const uint32_t*> ws;
	xq_scan_waits(w.ibc.data(), static_cast<uint32_t>(w.ibc.size()), &ws);
	if (ws.empty() && g_dev) {
		const auto pm = g_dev->sorted_mappings();
		if (pm != nullptr) {
			const auto cr = bc5::ib_chain::collect(w.ibc.data(), static_cast<uint32_t>(w.ibc.size()), [&pm](uint64_t a, uint64_t b) { return covered_sorted(*pm, a, b); }, true);
			for (const auto& q: cr.pieces)
				if (q.src != w.ibc.data()) xq_scan_waits(q.src, q.n, &ws);
		}
	}
	return !ws.empty();
}
static size_t xq_release_job(const Rr439Job& j, const bc5::direct::MappingIndex* pm, bool log) {
'''
s = rep(s, OLD_REL_HEAD, NEW_REL)
# v2's per-wait release turned into a list only
s = rep(s, "\t\t\t        met ? \"met\" : \"NOT MET: released by a CPU write\");\n\t\tif (!met) {\n\t\t\tconst uint64_t v = xq_meeting_value(p, is64, cur);\n\t\t\tif (is64) *reinterpret_cast<volatile uint64_t*>(cpu) = v;\n\t\t\telse *reinterpret_cast<volatile uint32_t*>(cpu) = static_cast<uint32_t>(v);\n\t\t\treleased++;\n\t\t}\n",
        "\t\t\t        met ? \"met\" : \"NOT MET (listed, not released: xw439 releases only a head's standing wait)\");\n\t\t(void)xq_meeting_value; // exp 0439 (tag xw439): v2's write of every unmet wait removed (it wrote over data words, ZT16)\n")
# the watchdog: the record before the drain, then the heads' standing waits only
s = rep(s, "\t\t// the drain\n\t\tconst uint64_t t0 = SoftCp::now_ns();\n",
        "\t\t{ // exp 0439 (tag xw439): the record, before anything is released\n"
        "\t\t\tconst auto pm0 = g_dev ? g_dev->sorted_mappings() : nullptr;\n"
        "\t\t\tfor (const Rr439Job& j: live) (void)xq_release_job(j, pm0.get(), true); // v2's list (no writes now)\n"
        "\t\t\txw_record(heads, pm0.get());\n"
        "\t\t}\n"
        "\t\t// the drain\n\t\tconst uint64_t t0 = SoftCp::now_ns();\n")
s = rep(s, "\t\t\tconst auto pm = g_dev ? g_dev->sorted_mappings() : nullptr;\n\t\t\tfor (const Rr439Job& j: now_live) released += xq_release_job(j, pm.get(), first);\n\t\t\tfirst = false;\n",
        "\t\t\tconst auto pm = g_dev ? g_dev->sorted_mappings() : nullptr;\n"
        "\t\t\t// exp 0439 (tag xw439): only each ring's head, only the wait it stands at, only a forward write\n"
        "\t\t\tstd::vector<Rr439Job> hd(bc5::direct::kComputeRings + 1);\n"
        "\t\t\tfor (const Rr439Job& j: now_live) {\n"
        "\t\t\t\tconst int slot = j.ring == bc5::direct::kGfxRing ? bc5::direct::kComputeRings : (j.ring >= 0 && j.ring < bc5::direct::kComputeRings ? j.ring : -1);\n"
        "\t\t\t\tif (slot >= 0 && (hd[slot].id == 0 || j.id < hd[slot].id)) hd[slot] = j;\n"
        "\t\t\t}\n"
        "\t\t\tfor (size_t sidx = 0; sidx < hd.size(); sidx++) {\n"
        "\t\t\t\tif (hd[sidx].id == 0) continue;\n"
        "\t\t\t\tXwWait w;\n"
        "\t\t\t\tif (!xw_head_wait(hd[sidx], pm.get(), w)) continue;\n"
        "\t\t\t\tconst bool ok = xw_release(w);\n"
        "\t\t\t\tif (ok) released++;\n"
        "\t\t\t\tif (passes < 40 || !ok)\n"
        "\t\t\t\t\tjournal(\"xw439 drain: pass %zu ring %s job #%\" PRIu64 \": the wait on 0x%\" PRIx64 \" fn %u ref 0x%\" PRIx64 \" value 0x%\" PRIx64 \" at %p+%u: %s\\n\", passes,\n"
        "\t\t\t\t\t        sidx == hd.size() - 1 ? \"gfx\" : std::to_string(sidx).c_str(), hd[sidx].n, w.label, w.fn, w.ref, w.cur, static_cast<const void*>(w.buf), w.off,\n"
        "\t\t\t\t\t        ok ? \"released by a forward write\" : \"NOT released (function <, <= or !=)\");\n"
        "\t\t\t}\n"
        "\t\t\t(void)first;\n"
        "\t\t\tfirst = false;\n")
s = rep(s, "\t\tif (rr439_mode() == 0) std::fprintf(stderr, \"[bc5] exp 0439 (tag xq439): NO job record (BC5_0439_RR_RECORD=1 missing): the watchdog sees nothing\\n\");\n\t\tstd::thread(xq_watchdog).detach();\n",
        "\t\tif (rr439_mode() == 0) std::fprintf(stderr, \"[bc5] exp 0439 (tag xq439): NO job record (BC5_0439_RR_RECORD=1 missing): the watchdog sees nothing\\n\");\n"
        "\t\txw_bt_install(); // exp 0439 (tag xw439)\n"
        "\t\tstd::thread(xq_watchdog).detach();\n")

# 3. (tag dca439) the flip's decompress without the title thread's drains, on pinned rings only: dc439_flip drained
# every ring before and after its decompress job on the title's thread (dcc-present-design.md), so with GPU-side
# cross-queue waits a GFX job waiting for an acb the title submits after the flip returns holds the title's thread
# for ever. The console's flip does not block the title. With p443_pinned() (BC5_0439_DC_ASYNC=0 turns it off) the
# decompress goes on the GFX ring in ring order behind the title's dcb (which orders the compute writes to the surface
# by its own waits), and what followed the second drain (the surface's plain flag, the sr439 diagnostics) runs in a
# post() behind its fence, before SubmitEopFlip's post completes the flip (post runs in submission order). Eight
# buffers in turn; a buffer still in flight is waited for up to 2 s, then the old drain.
DCA = r'''	static std::vector<uint32_t> ib; // kept until the drain below
	if (dca439_on()) { // exp 0439 (tag dca439): no drain on the title's thread (pinned rings only)
		static std::vector<uint32_t>  bufs[8];
		static std::atomic<bool>      busy[8] = {};
		static std::atomic<uint32_t>  turn {0};
		static std::atomic<uint64_t>  n_async {0}, n_waited {0}, n_fallback {0};
		const uint32_t slot = turn.fetch_add(1) & 7u;
		if (busy[slot].load()) {
			n_waited++;
			xw_mark("dca439: a decompress buffer still in flight");
			for (int t = 0; busy[slot].load() && t < 40000; t++) std::this_thread::sleep_for(std::chrono::microseconds(50));
			xw_mark(nullptr);
		}
		if (!busy[slot].load()) {
			bufs[slot] = bc5::dc439::build(s.block, s.w, s.h, dc439::g_vs_va, dc439::g_ps_va);
			busy[slot].store(true);
			const uint64_t k = n_async++;
			if (k < 4 || (k & 0xfffu) == 0)
				journal("dca439: flip index %d: the decompress submitted on the GFX ring without a drain (%" PRIu64 " so far, %" PRIu64 " waited for a buffer, %" PRIu64 " fell back)\n", index, k + 1, n_waited.load(), n_fallback.load());
			submit_now(bufs[slot].data(), static_cast<uint32_t>(bufs[slot].size()), "dc439", bc5::direct::kGfxRing, nullptr);
			const uint64_t sd = s.data;
			const auto sw = s.w;
			const auto sh = s.h;
			post([slot, index, sd, sw, sh](bool failed) {
				const bool ok = !failed && g_dev && !g_dev->wedged();
				{
					std::lock_guard lk(dc439::g_mu);
					for (auto& x: dc439::g_surf)
						if (x.index == index) x.plain = ok;
				}
				if (ok) sr439b_dark(sd, sw, sh);
				if (ok) sr439c_display(sd, sw, sh);
				if (!ok) std::fprintf(stderr, "[bc5] exp 0439 (tag dca439): decompress of index %d (surface 0x%" PRIx64 ") FAILED; the present reads it compressed\n", index, sd);
				busy[slot].store(false);
			});
			return;
		}
		n_fallback++;
		journal("dca439: flip index %d: decompress buffer %u still in flight after 2 s: this flip drains as before\n", index, slot);
		std::fprintf(stderr, "[bc5] exp 0439 (tag dca439): FINDING: decompress buffer %u still in flight after 2 s at flip index %d: this flip drained as before (%" PRIu64 " fall-backs)\n", slot, index, n_fallback.load());
	}
'''
s = rep(s, "\tstatic std::vector<uint32_t> ib; // kept until the drain below\n", DCA)
s = rep(s, "static void dc439_flip(int index) {\n",
        "// exp 0439 (tag dca439): on unless BC5_0439_DC_ASYNC=0, and only with p443_pinned()\n"
        "static bool dca439_on() {\n"
        "\tstatic const bool v = [] {\n"
        "\t\tconst char* e  = std::getenv(\"BC5_0439_DC_ASYNC\");\n"
        "\t\tconst bool  on = p443_pinned() && !(e != nullptr && e[0] == '0' && e[1] == 0);\n"
        "\t\tstd::fprintf(stderr, \"[bc5] exp 0439 (tag dca439): the flip's decompress %s\\n\", on ? \"without the title thread's drains (pinned rings)\" : \"with its drains (as before)\");\n"
        "\t\treturn on;\n"
        "\t}();\n"
        "\treturn v;\n"
        "}\n"
        "static void dc439_flip(int index) {\n")
# 4. (the top session's point 1) F4 gated on pinned rings: the dependency on a writer that waits on the GPU is left out
F4OLD = "\tfor (const auto& o: others) bc5::direct::Device::add_next_submit_dependency(o.first, o.second); // F4: the kernel orders it\n"
F4NEW = r'''	others.erase(std::remove_if(others.begin(), others.end(), [&](const std::pair<int, uint64_t>& o) { // exp 0439 (tag xw439): F4 gated on pinned rings
		if (!xw_f4_writer_waits_gpu(o.first, o.second)) return false;
		const uint64_t ks = g_xw_f4_skipped++;
		if (ks < 64 || (ks & 0xfffu) == 0)
			journal("xw439 F4: %s wait at %u on 0x%" PRIx64 ": writer job %" PRIu64 " ring %d waits on the GPU: no kernel dependency (pinned rings; %" PRIu64 " skipped)\n", kind, off, label, o.second, o.first, ks + 1);
		return true;
	}), others.end());
	if (others.empty()) return;
	g_xw_f4_added += others.size();
'''
s = rep(s, F4OLD, F4NEW + F4OLD)
save(p, s, c)
print('mkxw439: patched', hp, dp, p)
