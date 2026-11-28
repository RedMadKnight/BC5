#!/usr/bin/env python3
# BC5 exp 0439 (tag xq439, 11-25 evening, the top session's GO): the GFX dcb waits for the compute queues on the GPU,
# as the console's CP does. Applied after mkfo439.py (unit) and to the backend's direct.cpp (the piece filter).
# Three switches, each off unless "1", each testable alone:
#   BC5_0439_XQ_GFX=1  a GFX buffer's memory WAIT_REG_MEM stays in its GPU stream (root and chained pieces), with no
#                      CPU split, hold, replay bound or F4 dependency, when its label lies in GPU-mapped memory. A flip
#                      label (host memory) or an unmapped label keeps today's handling.
#   BC5_0439_XQ_ACB=1  the same for a compute buffer (acb) on a compute ring; the host's acb gate (acb_wait_unready,
#                      the ring thread's hold of an acb tail) and the arm-c / arm-d holds (BC5_0439_SERIAL=c/d) let it go.
#   BC5_0439_XQ_RING=1 (v2, wait-aware; the top session's order of 11-25 ~17:40) head-of-line blocking matters only behind
#                      a job that can wait: a job that carries a memory wait (root or chained pieces, a GPU-mapped label not
#                      written earlier in its own stream) goes to a ring with no other queue's job in flight, and while it
#                      is in flight no other queue's job is placed behind it; jobs without waits share the other rings. A
#                      queue keeps the ring of its own jobs in flight (its order). With no ring free the submit holds on the
#                      host until one frees (counted, journaled: a hold that can hold a writer a GPU-side wait needs). A
#                      job placed behind another queue's wait-carrying job is the stop. Needs BC5_0439_RR_RECORD=1; normal
#                      build only. (v1, one ring per queue in flight, stopped at 8 s on the title's 16 queues: QT1.)
#   BC5_0439_XQ_CENSUS=1 (measurement, no change of behaviour; normal build) the same scan at each compute submit:
#                      per guest queue the jobs and the jobs that carry a wait, the largest number of wait-carrying jobs
#                      in flight at once, and the scan's time; a journal line every 10 s.
# The test safety (normal build, any XQ switch on; not part of the fix): a watchdog thread looks every 100 ms at the job
# record. A job in flight for 2 s is logged (kind, ring, queue, age, every memory wait of its root and pieces with
# its label, reference and value), with each ring's oldest job in flight (the queue's head) and the queue -> ring
# binding. Each unmet wait is then released by a CPU write of a value that meets it (so the GPU job ends before the
# kernel's 10-s timeout), and the run is stopped (exit 89) 300 ms later.
# Usage: python3 mkxq439.py <d2/new> <d2/be>
import os
import sys

BS = chr(92)
T = chr(9)


def ed(p, pairs):
    s = open(p, 'rb').read().decode('utf-8', 'surrogateescape')
    crlf = '\r\n' in s
    s = s.replace('\r\n', '\n')
    for a, b in pairs:
        assert s.count(a) == 1, (p, a[:80], s.count(a))
        s = s.replace(a, b)
    if crlf:
        s = s.replace('\n', '\r\n')
    open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))


U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
BE = os.path.join(sys.argv[2], 'src', 'direct.cpp')
assert '(tag xq439)' not in open(U, encoding='utf-8', errors='replace').read()

HELPERS = r'''// ---- exp 0439 (tag xq439): the GFX dcb waits for the compute queues on the GPU (see mkxq439.py) ----
static bool xq439_env(const char* name) {
	const char* e = std::getenv(name);
	return e != nullptr && e[0] == '1' && e[1] == 0;
}
static bool xq_gfx_on() {
	static const bool v = [] {
		const bool b = xq439_env("BC5_0439_XQ_GFX");
		std::fprintf(stderr, "[bc5] exp 0439 (tag xq439): BC5_0439_XQ_GFX=%d (GFX buffers' memory waits kept on the GPU)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
static bool xq_acb_on() {
	static const bool v = [] {
		const bool b = xq439_env("BC5_0439_XQ_ACB");
		std::fprintf(stderr, "[bc5] exp 0439 (tag xq439): BC5_0439_XQ_ACB=%d (acbs' memory waits kept on the GPU, no host acb hold)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
[[maybe_unused]] static bool xq_ring_on() {
	static const bool v = [] {
		const bool b = xq439_env("BC5_0439_XQ_RING");
		std::fprintf(stderr, "[bc5] exp 0439 (tag xq439): BC5_0439_XQ_RING=%d (a ring per guest compute queue in flight; sharing stops the run)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
[[maybe_unused]] static bool xq_census_on() {
	static const bool v = [] {
		const bool b = xq439_env("BC5_0439_XQ_CENSUS");
		std::fprintf(stderr, "[bc5] exp 0439 (tag xq439): BC5_0439_XQ_CENSUS=%d (the wait census of compute submits)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
[[maybe_unused]] static int xq_proof_s() { // BC5_0439_XQ_PROOF=<s>: the watchdog's proof (one host job whose wait nothing meets, at the first flip after s seconds)
	static const int v = [] {
		const char* e = std::getenv("BC5_0439_XQ_PROOF");
		const int   s = e != nullptr && e[0] != 0 ? std::atoi(e) : 0;
		if (s > 0) std::fprintf(stderr, "[bc5] exp 0439 (tag xq439): BC5_0439_XQ_PROOF=%d (the watchdog's proof: an unmet wait at the first flip after %d s)\n", s, s);
		return s;
	}();
	return v;
}
[[maybe_unused]] static bool xq_proof_on() { return xq_proof_s() > 0; }
[[maybe_unused]] static thread_local bool t_xq_w = false; // the compute job this thread is choosing a ring for carries a memory wait
static std::atomic<uint64_t> g_xq_kept_root[2] = {}, g_xq_acb_let[1] = {}, g_xq_unmapped[1] = {};
// Whether a memory wait on `label` of a buffer of this kind stays on the GPU: its switch is on, and the label is in
// GPU-mapped memory and not a host flip label (those keep today's CPU handling).
static bool xq_label_ok(uint64_t label) {
	const uint64_t l0 = reinterpret_cast<uint64_t>(g_labels);
	if (label >= l0 && label < l0 + kLabelsBytes) return false;
	if (!g_dev) return false;
	const auto pm = g_dev->sorted_mappings();
	if (pm == nullptr || !covered_sorted(*pm, label & ~7ull, 8)) {
		g_xq_unmapped[0]++;
		return false;
	}
	return true;
}
static bool xq_keeps(const char* kind, uint64_t label, int ring) {
	const bool acb = kind != nullptr && std::strncmp(kind, "acb", 3) == 0 && ring != bc5::direct::kGfxRing; // an acb on a compute ring
	const bool dcb = kind != nullptr && std::strcmp(kind, "dcb") == 0;
	if (!((dcb && xq_gfx_on()) || (acb && xq_acb_on()))) return false;
	return xq_label_ok(label);
}
#ifndef BC5_LEAN
static int  xq_ring_for(int queue, int rings, const uint32_t* ib, uint32_t n); // after the job record
static void xq_reserved_done(int queue);                                       // after the job record
static void xq_gate();                                                         // after the job record
static void xq_watchdog_start();                 // after the job record
#endif
// ---- end of exp 0439 (tag xq439) helpers
'''

ed(U, [
    # helpers before w428_rings (after wait_satisfied and covered_sorted)
    ("static int w428_rings() {\n", HELPERS + "static int w428_rings() {\n"),
    # the acb gate: an acb whose waits stay on the GPU is not held back
    ("static bool acb_wait_unready(const uint32_t* p, bool is64, uint64_t label, int ring, const uint32_t* ib = nullptr, uint32_t n = 0, uint32_t off = 0) {\n",
     "static bool acb_wait_unready(const uint32_t* p, bool is64, uint64_t label, int ring, const uint32_t* ib = nullptr, uint32_t n = 0, uint32_t off = 0) {\n"
     + T + "if (xq_keeps(\"acb\", label, ring)) { // exp 0439 (tag xq439): the wait stays on the GPU; the acb is not held\n"
     + T * 2 + "g_xq_acb_let[0]++;\n" + T * 2 + "return false;\n" + T + "}\n"),
    # the ring: a queue's own ring while its jobs are in flight (XQ_RING)
    ("\tif (const int rb = w428_rings() > 1 ? rb439_ring(t_queue_idx, w428_rings()) : -1; rb >= 0) ring = rb; // exp 0439 (tag rb439)\n",
     "\tint xq_r = -1; // exp 0439 (tag xq439): the census scan, and the wait-aware ring with BC5_0439_XQ_RING=1\n"
     "\tif ((xq_ring_on() || xq_census_on()) && w428_rings() > 1) xq_r = xq_ring_for(t_queue_idx, w428_rings(), ib, num_dwords);\n"
     "\tif (xq_r >= 0) ring = xq_r;\n"
     "\telse if (const int rb = w428_rings() > 1 ? rb439_ring(t_queue_idx, w428_rings()) : -1; rb >= 0) ring = rb; // exp 0439 (tag rb439)\n"),
    # the root wait in submit_split: kept for the GPU before ho430, the split-late poll, the split and the CPU serve
    ("\t\t\t\t\tho430::at_wait(p, op == 0x93, label, kind, job_ring(kind), ib, num_dwords, i); // exp 0430 (tag ho430): F10, F2 + F4\n",
     "\t\t\t\t\tif (xq_keeps(kind, label, job_ring(kind))) { // exp 0439 (tag xq439): the console's CP waits here; so does the GPU\n"
     "\t\t\t\t\t\tg_xq_kept_root[std::strcmp(kind, \"dcb\") == 0 ? 0 : 1]++;\n"
     "#ifndef BC5_LEAN\n\t\t\t\t\t\txq_watchdog_start();\n#endif\n"
     "\t\t\t\t\t\tt_keep_waits.push_back(p);\n"
     "\t\t\t\t\t\tSoftCp::set_gpu_executed(p, len, {0});\n"
     "\t\t\t\t\t\ti += len;\n"
     "\t\t\t\t\t\tcontinue;\n"
     "\t\t\t\t\t}\n"
     "\t\t\t\t\tho430::at_wait(p, op == 0x93, label, kind, job_ring(kind), ib, num_dwords, i); // exp 0430 (tag ho430): F10, F2 + F4\n"),
    # arm d and arm c holds let an acb go when its waits stay on the GPU
    ("\t\tif (d_on) {\n", "\t\tif (d_on && !xq_acb_on()) { // exp 0439 (tag xq439): not with the acb's waits on the GPU\n"),
    ("\t\tif (mode != 0 && g_async && std::strncmp(kind, \"dc439\", 5) != 0 && std::strncmp(kind, \"sr439c\", 6) != 0) {\n",
     "\t\tif (xq_gfx_on() || xq_acb_on() || xq_ring_on() || xq_proof_on()) { xq_watchdog_start(); xq_gate(); } // exp 0439 (tag xq439): the test watchdog from the first submit; its gate\n"
     "\t\tif (mode != 0 && g_async && std::strncmp(kind, \"dc439\", 5) != 0 && std::strncmp(kind, \"sr439c\", 6) != 0 &&\n"
     "\t\t    !(xq_acb_on() && ring != bc5::direct::kGfxRing)) { // exp 0439 (tag xq439): no arm-c hold with the acb's waits on the GPU\n"),
])

# the ring rule and the watchdog after the job record (normal build)
AFTER = r'''// ---- exp 0439 (tag xq439): the ring per guest compute queue and the test watchdog (normal build) ----
#ifndef BC5_LEAN
// the memory waits of a compute job, root and chained pieces: a GPU-mapped label not written earlier in its own stream
static void xq_scan_waits(const uint32_t* ib, uint32_t n, std::vector<const uint32_t*>* out);
static bool xq_carries(const uint32_t* ib, uint32_t n, uint32_t* unsat) {
	if (!g_dev) return false;
	const auto pm = g_dev->sorted_mappings();
	if (pm == nullptr) return false;
	auto one = [&pm, unsat](const uint32_t* src, uint32_t len) {
		std::vector<uint64_t> written;
		bool                  any = false;
		for (uint32_t i = 0; i < len;) {
			const uint32_t h = src[i], type = h >> 30u;
			uint32_t       l = 1;
			if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
			if (i + l > len) break;
			const uint32_t  op = (h >> 8u) & 0xffu;
			const uint32_t* p  = src + i;
			if (type == 3) {
				const uint32_t dst_sel = l >= 2 ? (p[1] >> 8u) & 0xfu : 0;
				if (op == 0x37 && l >= 4 && (dst_sel == 1 || dst_sel == 2 || dst_sel == 5)) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
				else if (op == 0x49 && l >= 6) written.push_back((p[3] & ~3u) | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u));
				else if ((op == 0x47 || op == 0x1e) && l >= 4) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
				else if (((op == 0x3c && l >= 6) || (op == 0x93 && l >= 9)) && ((p[1] >> 4u) & 1u) != 0) {
					const uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
					if (std::find(written.begin(), written.end(), label) == written.end() && covered_sorted(*pm, label & ~7ull, 8)) {
						any = true;
						if (unsat != nullptr && !wait_satisfied(p, op == 0x93)) (*unsat)++;
					}
				}
			}
			i += l;
		}
		return any;
	};
	bool any = one(ib, n);
	const auto cr = bc5::ib_chain::collect(ib, n, [&pm](uint64_t a, uint64_t b) { return covered_sorted(*pm, a, b); }, true);
	for (const auto& q: cr.pieces)
		if (q.src != ib) any = one(q.src, q.n) || any;
	return any;
}
struct XqCensus {
	uint64_t jobs = 0, carrying = 0, unsat = 0;
};
static std::mutex                   g_xq_mu;
static std::map<int, XqCensus>      g_xq_census;   // under g_xq_mu
static std::map<int, std::pair<int, bool>> g_xq_reserved; // queue -> (ring, carries) chosen and not yet in the job record
static uint64_t                     g_xq_scan_n = 0, g_xq_scan_ns = 0, g_xq_scan_max = 0, g_xq_conc_max = 0;
static std::atomic<uint64_t>        g_xq_holds {0}, g_xq_hold_ns {0}, g_xq_hold_max {0}, g_xq_bind_n {0};
static std::atomic<uint64_t>        g_xq_share {0};
static std::atomic<bool>            g_xq_stop {false};
static char                         g_xq_stop_why[200] = {};
static void xq_request_stop(const char* why) {
	bool f = false;
	if (g_xq_stop.compare_exchange_strong(f, true)) std::snprintf(g_xq_stop_why, sizeof(g_xq_stop_why), "%s", why);
}
static void xq_reserved_done(int queue) {
	std::lock_guard lk(g_xq_mu);
	g_xq_reserved.erase(queue);
}
static int xq_ring_for(int queue, int rings, const uint32_t* ib, uint32_t n) {
	if (rings > bc5::direct::kComputeRings) rings = bc5::direct::kComputeRings;
	const uint64_t t0 = SoftCp::now_ns();
	uint32_t       unsat = 0;
	const bool     w  = xq_carries(ib, n, &unsat);
	const uint64_t dt = SoftCp::now_ns() - t0;
	t_xq_w            = w;
	{ // the census
		std::lock_guard lk(g_xq_mu);
		XqCensus& c = g_xq_census[queue];
		c.jobs++;
		c.carrying += w ? 1 : 0;
		c.unsat += unsat;
		g_xq_scan_n++;
		g_xq_scan_ns += dt;
		if (dt > g_xq_scan_max) g_xq_scan_max = dt;
	}
	uint32_t conc = 0;
	{
		std::lock_guard lk(g_rr_mu);
		for (const Rr439Job& j: g_rr_jobs)
			if (j.id != 0 && !j.done && j.xqw) conc++;
	}
	{
		std::lock_guard lk(g_xq_mu);
		if (conc > g_xq_conc_max) g_xq_conc_max = conc;
		static uint64_t last = 0;
		if (t0 - last >= 10'000'000'000ull) {
			last = t0;
			uint64_t jobs = 0, carr = 0, qw = 0;
			std::string list;
			for (const auto& [q, c]: g_xq_census) {
				jobs += c.jobs;
				carr += c.carrying;
				if (c.carrying != 0) {
					qw++;
					if (list.size() < 400) list += " " + std::to_string(q) + ":" + std::to_string(c.carrying) + "/" + std::to_string(c.jobs);
				}
			}
			journal("xq439 census: t %.0f s: %zu guest compute queues, %" PRIu64 " compute jobs, %" PRIu64 " carrying a memory wait, from %" PRIu64 " queues (queue:carrying/jobs%s); at most %" PRIu64 " wait-carrying jobs in flight at once; the scan %.1f us mean, %.1f us max over %" PRIu64 "; holds %" PRIu64 " (%.1f ms, max %.2f ms)\n",
			        timing_now(), g_xq_census.size(), jobs, carr, qw, list.c_str(), g_xq_conc_max, g_xq_scan_n ? static_cast<double>(g_xq_scan_ns) / 1e3 / static_cast<double>(g_xq_scan_n) : 0.0,
			        static_cast<double>(g_xq_scan_max) / 1e3, g_xq_scan_n, g_xq_holds.load(), static_cast<double>(g_xq_hold_ns.load()) / 1e6, static_cast<double>(g_xq_hold_max.load()) / 1e6);
		}
	}
	if (!xq_ring_on()) return -1; // the census alone
	const uint64_t th   = SoftCp::now_ns();
	bool           held = false;
	for (;;) {
		int  own = -1;
		int  other_jobs[bc5::direct::kComputeRings] = {}, other_wait[bc5::direct::kComputeRings] = {}, load[bc5::direct::kComputeRings] = {};
		int  wait_q[bc5::direct::kComputeRings];
		{
			std::lock_guard lk(g_rr_mu);
			for (const Rr439Job& j: g_rr_jobs) {
				if (j.id == 0 || j.done || j.ring < 0 || j.ring >= rings) continue;
				load[j.ring]++;
				if (j.queue == queue) own = j.ring;
				else {
					other_jobs[j.ring]++;
					if (j.xqw) { other_wait[j.ring]++; wait_q[j.ring] = j.queue; }
				}
			}
		}
		{
			std::lock_guard lk(g_xq_mu);
			for (const auto& [q, rw]: g_xq_reserved) {
				if (rw.first < 0 || rw.first >= rings) continue;
				load[rw.first]++;
				if (q == queue) { if (own < 0) own = rw.first; continue; }
				other_jobs[rw.first]++;
				if (rw.second) { other_wait[rw.first]++; wait_q[rw.first] = q; }
			}
		}
		int  pick = -1;
		bool hold = false;
		const char* why = "";
		if (own >= 0) {
			pick = own;
			if (other_wait[own] != 0) {
				char b[200];
				std::snprintf(b, sizeof(b), "queue %d placed on ring %d behind queue %d's wait-carrying job", queue, own, wait_q[own]);
				g_xq_share++;
				journal("xq439 ring: STOP: %s\n", b);
				xq_request_stop(b);
			} else if (w && other_jobs[own] != 0) {
				hold = true;
				why  = "a wait-carrying job of a queue whose ring also holds another queue's jobs";
			}
		} else {
			for (int r = 0; r < rings; r++) {
				const bool ok = w ? other_jobs[r] == 0 : other_wait[r] == 0;
				if (ok && (pick < 0 || load[r] < load[pick])) pick = r;
			}
			if (pick < 0) {
				hold = true;
				why  = w ? "no ring free for a wait-carrying job" : "every ring holds a wait-carrying job";
			}
		}
		if (!hold) {
			if (held) {
				const uint64_t d = SoftCp::now_ns() - th;
				g_xq_hold_ns += d;
				for (uint64_t m = g_xq_hold_max.load(); d > m && !g_xq_hold_max.compare_exchange_weak(m, d);) {
				}
			}
			{
				std::lock_guard lk(g_xq_mu);
				g_xq_reserved[queue] = {pick, w};
			}
			const uint64_t b = ++g_xq_bind_n;
			if (b <= 64 || (b & 0x3ffu) == 0) journal("xq439 ring: queue %d -> ring %d%s (%" PRIu64 " choices)\n", queue, pick, w ? ", carries a wait" : "", b);
			return pick;
		}
		if (!held) {
			held = true;
			const uint64_t h = ++g_xq_holds;
			if (h <= 64 || (h & 0x3ffu) == 0) journal("xq439 ring: HOLD: queue %d%s: %s (%" PRIu64 " holds)\n", queue, w ? " (carries a wait)" : "", why, h);
		}
		if (g_xq_stop.load()) return pick >= 0 ? pick : 0;
		std::this_thread::sleep_for(std::chrono::microseconds(20));
	}
}
// a value that meets a WAIT_REG_MEM's compare (function in bits 2:0: 1 <, 2 <=, 3 ==, 4 !=, 5 >=, 6 >)
static uint64_t xq_meeting_value(const uint32_t* p, bool is64, uint64_t cur) {
	const uint64_t ref  = is64 ? (p[4] | (static_cast<uint64_t>(p[5]) << 32u)) : p[4];
	const uint64_t mask = is64 ? (p[6] | (static_cast<uint64_t>(p[7]) << 32u)) : p[5];
	uint64_t       v    = ref;
	switch (p[1] & 7u) {
		case 1: v = ref - 1; break;
		case 4:
		case 6: v = ref + 1; break;
		default: break;
	}
	return (cur & ~mask) | (v & mask);
}
static void xq_scan_waits(const uint32_t* ib, uint32_t n, std::vector<const uint32_t*>* out) {
	for (uint32_t i = 0; i < n;) {
		const uint32_t h = ib[i], type = h >> 30u;
		uint32_t       len = 1;
		if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
		if (i + len > n) break;
		const uint32_t op = (h >> 8u) & 0xffu;
		if (type == 3 && (((op == 0x3c && len >= 6) || (op == 0x93 && len >= 9)) && ((ib[i + 1] >> 4u) & 1u) != 0)) out->push_back(ib + i);
		i += len;
	}
}
// v2 (11-25 evening, after QT2): on a job in flight for 2 s, or a stop asked by the ring rule, the watchdog drains before
// it stops: new submits are blocked at the gate (xq_gate), the ring rule's holds end, and every in-flight job's unmet
// memory waits (root and pieces, all rings) are released by CPU writes, again every 50 ms, until the job record has no
// job in flight; then exit 89. At most 6 s of draining (the oldest job is then 8 s old, under the kernel's 10 s).
static std::atomic<bool> g_xq_drain {false};
static void xq_gate() { // at a title submit (normal build): nothing new goes while the watchdog drains
	while (g_xq_drain.load()) std::this_thread::sleep_for(std::chrono::milliseconds(1));
}
static size_t xq_release_job(const Rr439Job& j, const bc5::direct::MappingIndex* pm, bool log) {
	std::vector<const uint32_t*> ws;
	if (!j.ibc.empty()) {
		xq_scan_waits(j.ibc.data(), static_cast<uint32_t>(j.ibc.size()), &ws);
		if (pm != nullptr) {
			const auto cr = bc5::ib_chain::collect(j.ibc.data(), static_cast<uint32_t>(j.ibc.size()), [pm](uint64_t a, uint64_t b) { return covered_sorted(*pm, a, b); }, true);
			for (const auto& q: cr.pieces)
				if (q.src != j.ibc.data()) xq_scan_waits(q.src, q.n, &ws);
		}
	}
	size_t released = 0;
	if (log) journal("xq439 watchdog: job #%" PRIu64 " %s ring %d queue %d, %u dwords, %.3f s in flight, %zu memory waits in its root and pieces\n", j.n, j.kind, j.ring, j.queue, j.dwords,
	                 static_cast<double>(SoftCp::now_ns() - j.t_sub) / 1e9, ws.size());
	for (const uint32_t* p: ws) {
		const bool     is64  = ((p[0] >> 8u) & 0xffu) == 0x93;
		const uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
		// the CPU's view of the label: guest memory at its own address, or the code area (the proof's word) through its CPU pointer
		uint64_t cpu = 0;
		if (pm != nullptr && covered_sorted(*pm, label & ~7ull, 8)) cpu = label;
		else if (g_dev && g_dev->code_area() != nullptr && label >= bc5::direct::Device::kCodeVa && label < bc5::direct::Device::kCodeVa + (8ull << 20))
			cpu = reinterpret_cast<uint64_t>(g_dev->code_area()) + (label - bc5::direct::Device::kCodeVa);
		if (cpu == 0) continue;
		const uint64_t cur  = is64 ? *reinterpret_cast<const volatile uint64_t*>(cpu) : *reinterpret_cast<const volatile uint32_t*>(cpu);
		const uint64_t ref  = is64 ? (p[4] | (static_cast<uint64_t>(p[5]) << 32u)) : p[4];
		const uint64_t mask = is64 ? (p[6] | (static_cast<uint64_t>(p[7]) << 32u)) : p[5];
		const uint64_t cv = cur & mask, rv = ref & mask;
		bool           met = false;
		switch (p[1] & 7u) {
			case 0: met = true; break;
			case 1: met = cv < rv; break;
			case 2: met = cv <= rv; break;
			case 3: met = cv == rv; break;
			case 4: met = cv != rv; break;
			case 5: met = cv >= rv; break;
			case 6: met = cv > rv; break;
			default: met = true; break;
		}
		if (log || !met)
			journal("xq439 watchdog:   job #%" PRIu64 " wait on 0x%" PRIx64 " fn %u ref 0x%" PRIx64 " value 0x%" PRIx64 " %s\n", j.n, label, p[1] & 7u, ref, cur,
			        met ? "met" : "NOT MET: released by a CPU write");
		if (!met) {
			const uint64_t v = xq_meeting_value(p, is64, cur);
			if (is64) *reinterpret_cast<volatile uint64_t*>(cpu) = v;
			else *reinterpret_cast<volatile uint32_t*>(cpu) = static_cast<uint32_t>(v);
			released++;
		}
	}
	return released;
}
static uint64_t lw439_wait_ns(); // exp 0439 (tag lw439): the host's completion bound, defined with the completion thread
static void xq_watchdog() {
	pthread_setname_np(pthread_self(), "bc5-xq-watch");
	for (;;) {
		std::this_thread::sleep_for(std::chrono::milliseconds(100));
		const uint64_t now = SoftCp::now_ns();
		std::vector<Rr439Job> live, heads(bc5::direct::kComputeRings + 1);
		std::vector<std::pair<int, int>> bind;
		bool stuck = false;
		{
			std::lock_guard lk(g_rr_mu);
			for (const Rr439Job& j: g_rr_jobs) {
				if (j.id == 0 || j.done) continue;
				live.push_back(j);
				if (now > j.t_sub && now - j.t_sub >= lw439_wait_ns() / 2) stuck = true; // half the host's completion bound (QP2: at 2 s the host's own fence timeout took the job first)
				const int slot = j.ring == bc5::direct::kGfxRing ? bc5::direct::kComputeRings : (j.ring >= 0 && j.ring < bc5::direct::kComputeRings ? j.ring : -1);
				if (slot >= 0 && (heads[slot].id == 0 || j.id < heads[slot].id)) heads[slot] = j;
				if (j.ring != bc5::direct::kGfxRing) bind.push_back({j.queue, j.ring});
			}
		}
		if (!stuck && !g_xq_stop.load()) continue;
		// the record
		g_xq_drain.store(true);
		xq_request_stop(stuck ? "a job in flight for 2 s" : g_xq_stop_why);
		journal("xq439 watchdog: %s; %zu job(s) in flight; new submits blocked, the ring rule's holds ended; the record, then the drain\n", g_xq_stop_why, live.size());
		std::sort(bind.begin(), bind.end());
		bind.erase(std::unique(bind.begin(), bind.end()), bind.end());
		for (const auto& [q, r]: bind) journal("xq439 watchdog: binding: queue %d on ring %d\n", q, r);
		for (size_t s = 0; s < heads.size(); s++) {
			const Rr439Job& h = heads[s];
			if (h.id == 0) continue;
			journal("xq439 watchdog: ring %s: head job #%" PRIu64 " %s queue %d, %u dwords, %.3f s in flight, first dwords %08x %08x %08x %08x\n", s == heads.size() - 1 ? "gfx" : std::to_string(s).c_str(),
			        h.n, h.kind, h.queue, h.dwords, now > h.t_sub ? static_cast<double>(now - h.t_sub) / 1e9 : 0.0, h.ibc.size() > 0 ? h.ibc[0] : 0u, h.ibc.size() > 1 ? h.ibc[1] : 0u, h.ibc.size() > 2 ? h.ibc[2] : 0u, h.ibc.size() > 3 ? h.ibc[3] : 0u);
		}
		// the drain
		const uint64_t t0 = SoftCp::now_ns();
		size_t         released = 0, passes = 0, left = live.size();
		bool           first = true;
		while (SoftCp::now_ns() - t0 < 6'000'000'000ull) {
			std::vector<Rr439Job> now_live;
			{
				std::lock_guard lk(g_rr_mu);
				for (const Rr439Job& j: g_rr_jobs)
					if (j.id != 0 && !j.done) now_live.push_back(j);
			}
			left = now_live.size();
			if (now_live.empty()) break;
			const auto pm = g_dev ? g_dev->sorted_mappings() : nullptr;
			for (const Rr439Job& j: now_live) released += xq_release_job(j, pm.get(), first);
			first = false;
			passes++;
			std::this_thread::sleep_for(std::chrono::milliseconds(50));
		}
		journal("xq439 watchdog: drain %s after %.2f s: %zu passes, %zu waits released, %zu job(s) still in flight; stop (exit 89)\n", left == 0 ? "complete" : "NOT complete",
		        static_cast<double>(SoftCp::now_ns() - t0) / 1e9, passes, released, left);
		std::fprintf(stderr, "[bc5] exp 0439 (tag xq439): the watchdog drained (%zu waits released, %zu jobs left); the run stops\n", released, left);
		std::fflush(nullptr);
		{ // exp 0439 (tag xq439 continue, 11-26 pin boot 3): BC5_0439_XW_CONTINUE=<n>: after a COMPLETE drain, up to n times,
		  // the stop and the submit block are cleared and the watchdog watches on (how often the waits must be released)
			static const int wc_max = [] { const char* e = std::getenv("BC5_0439_XW_CONTINUE"); return e != nullptr ? std::atoi(e) : 0; }();
			static int       wc_n   = 0;
			if (left == 0 && wc_n < wc_max) {
				wc_n++;
				journal("xq439 watchdog: CONTINUE %d of %d at %.3f s: %zu waits released; the stop and the submit block cleared\n", wc_n, wc_max, timing_now(), released);
				std::fprintf(stderr, "[bc5] exp 0439 (tag xq439): watchdog CONTINUE %d of %d at %.3f s (%zu waits released): the run goes on\n", wc_n, wc_max, timing_now(), released);
				g_xq_stop.store(false);
				g_xq_drain.store(false);
				continue;
			}
		}
		std::_Exit(89);
	}
}
static void xq_watchdog_start() {
	static std::once_flag once;
	std::call_once(once, [] {
		if (rr439_mode() == 0) std::fprintf(stderr, "[bc5] exp 0439 (tag xq439): NO job record (BC5_0439_RR_RECORD=1 missing): the watchdog sees nothing\n");
		std::thread(xq_watchdog).detach();
	});
}
#endif
// ---- end of exp 0439 (tag xq439) ring rule and watchdog
'''
ed(U, [("\tbool     done = true;\n\tuint32_t w[8][9] = {};\n", "\tbool     done = true;\n\tbool     xqw = false; // exp 0439 (tag xq439): carries a memory wait (compute jobs, census or XQ_RING)\n\tuint32_t w[8][9] = {};\n"),
       ("\tj.id = id; j.n = n; j.ring = ring; j.queue = queue; j.dwords = num_dwords; j.done = false; j.t_sub = SoftCp::now_ns(); j.kseq = kseq;\n",
        "\tj.id = id; j.n = n; j.ring = ring; j.queue = queue; j.dwords = num_dwords; j.done = false; j.t_sub = SoftCp::now_ns(); j.kseq = kseq;\n"
        "\tj.xqw = ring != bc5::direct::kGfxRing && t_xq_w; // exp 0439 (tag xq439)\n"
        "\tif (ring != bc5::direct::kGfxRing) { t_xq_w = false; xq_reserved_done(queue); }\n"),
       ("static bool rr439_open_wait(const Rr439Job& j, uint64_t* label);\n",
        "static bool rr439_open_wait(const Rr439Job& j, uint64_t* label);\n" + AFTER)])

# backend: a chained or called piece of a switched ring keeps its memory waits (an unmapped one is still dropped by
# the filter's mapping check further down its chain of rules)
ed(BE, [("        if (pw439 == 2) nested_opt.self_waits_only = false;\n",
         "        if (pw439 == 2) nested_opt.self_waits_only = false;\n"
         "        { // exp 0439 (tag xq439): BC5_0439_XQ_GFX / BC5_0439_XQ_ACB: a piece's memory waits stay on the GPU\n"
         "            auto on1 = [](const char *n) { const char *e = std::getenv(n); return e != nullptr && e[0] == '1' && e[1] == 0; };\n"
         "            static const bool xg = on1(\"BC5_0439_XQ_GFX\"), xa = on1(\"BC5_0439_XQ_ACB\");\n"
         "            if ((xg && ring == kGfxRing) || (xa && ring != kGfxRing)) {\n"
         "                nested_opt.drop_offsets.clear();\n"
         "                nested_opt.keep_wait_offsets.clear();\n"
         "                nested_opt.self_waits_only = false;\n"
         "            }\n"
         "        }\n")])
ed(U, [("static void dc439_flip(int index) {\n",
        "static void dc439_flip(int index) {\n"
        "#ifndef BC5_LEAN\n"
        "\tif (xq_proof_on() && g_dev) { // exp 0439 (tag xq439): the watchdog's proof, once\n"
        "\t\t// the label: a page of guest flexible memory (the CPU and the GPU see it at one address; QP2/QP3 used the code area,\n"
        "\t\t// whose GPU address the job record then read on the CPU: an access violation, F-record of 11-25)\n"
        "\t\tstatic void*  page    = nullptr;\n"
        "\t\tstatic double t_first = -1.0;\n"
        "\t\tstatic bool   done    = false;\n"
        "\t\tif (t_first < 0) {\n"
        "\t\t\tt_first = timing_now();\n"
        "\t\t\tconst int r = LibKernel::Memory::KernelMapNamedFlexibleMemory(&page, 0x4000, 0x33 /* cpu rw, gpu rw */, 0, \"bc5-xq-proof\");\n"
        "\t\t\tif (r != 0) page = nullptr;\n"
        "\t\t\telse std::memset(page, 0, 0x4000);\n"
        "\t\t\tjournal(\"xq439 proof: label page %p (KernelMapNamedFlexibleMemory %d)\\n\", page, r);\n"
        "\t\t}\n"
        "\t\tif (!done && page != nullptr && timing_now() - t_first >= xq_proof_s()) {\n"
        "\t\t\tdone = true;\n"
        "\t\t\tconst uint64_t va = reinterpret_cast<uint64_t>(page) + 0x100;\n"
        "\t\t\tconst auto     pm = g_dev->sorted_mappings();\n"
        "\t\t\tif (pm == nullptr || !covered_sorted(*pm, va, 8)) { // a GPU-unmapped label would be a VM fault: no proof then\n"
        "\t\t\t\tjournal(\"xq439 proof: the label 0x%\" PRIx64 \" is not GPU-mapped yet: no proof job\\n\", va);\n"
        "\t\t\t\tgoto xq_proof_end;\n"
        "\t\t\t}\n"
        "\t\t\tstatic uint32_t pj[8];\n"
        "\t\t\tpj[0] = (3u << 30) | (5u << 16) | (0x3cu << 8); // WAIT_REG_MEM, 6 body dwords\n"
        "\t\t\tpj[1] = 3u | (1u << 4);                          // function equal, memory space\n"
        "\t\t\tpj[2] = static_cast<uint32_t>(va);\n"
        "\t\t\tpj[3] = static_cast<uint32_t>(va >> 32);\n"
        "\t\t\tpj[4] = 0x5a5a1439u;                            // nothing writes this value\n"
        "\t\t\tpj[5] = 0xffffffffu;\n"
        "\t\t\tpj[6] = 0x10u;\n"
        "\t\t\tpj[7] = (3u << 30) | (0x3fffu << 16) | (0x10u << 8); // a one-dword NOP\n"
        "\t\t\tt_keep_waits.clear();\n"
        "\t\t\tt_keep_waits.push_back(pj);\n"
        "\t\t\tjournal(\"xq439 proof: t %.3f s: a host job on compute ring 0 waits on 0x%\" PRIx64 \" for 0x5a5a1439, which nothing writes\\n\", timing_now(), va);\n"
        "\t\t\tsubmit_now(pj, 8, \"xqproof\", 0, nullptr);\n"
        "\t\t\tt_keep_waits.clear();\n"
        "\t\t}\n"
        "\t}\n"
        "xq_proof_end:;\n"
        "#endif\n")])
# exp 0439 (tag rr439g, the top session's order of 11-25 18:30): the job record read every open wait's label on the CPU at its
# own address when it recorded a job; a label the CPU does not map there (QP2/QP3: the code area's GPU address) faulted on
# the title's thread. The record now reads only a label in GPU-mapped guest memory (identity-mapped on the CPU) and counts
# any other as open, unread.
ed(U, [("static bool rr439_open_wait(const Rr439Job& j, uint64_t* label) { // a recorded wait not met now\n"
        "\tfor (uint32_t k = 0; k < j.nwaits; k++) {\n"
        "\t\tconst bool is64 = ((j.w[k][0] >> 8u) & 0xffu) == 0x93;\n"
        "\t\tif (!wait_satisfied(j.w[k], is64)) {",
        "static bool rr439_label_readable(const uint32_t* p) { // exp 0439 (tag rr439g): a label in GPU-mapped guest memory\n"
        "\tconst uint64_t a = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);\n"
        "\tif (a == 0 || !g_dev) return false;\n"
        "\tconst auto pm = g_dev->sorted_mappings();\n"
        "\treturn pm != nullptr && covered_sorted(*pm, a & ~7ull, 8);\n"
        "}\n"
        "static bool rr439_open_wait(const Rr439Job& j, uint64_t* label) { // a recorded wait not met now\n"
        "\tfor (uint32_t k = 0; k < j.nwaits; k++) {\n"
        "\t\tconst bool is64 = ((j.w[k][0] >> 8u) & 0xffu) == 0x93;\n"
        "\t\tif (!rr439_label_readable(j.w[k]) || !wait_satisfied(j.w[k], is64)) {"),
       ("static uint64_t rr439_submit(uint64_t n, const char* kind, int ring, int queue, const uint32_t* ib, uint32_t num_dwords, uint64_t kseq) {\n",
        "static bool rr439_label_readable(const uint32_t* p); // exp 0439 (tag rr439g)\nstatic uint64_t rr439_submit(uint64_t n, const char* kind, int ring, int queue, const uint32_t* ib, uint32_t num_dwords, uint64_t kseq) {\n"),
       ("\t\tif (wait_satisfied(p, is64)) continue;\n",
        "\t\tif (rr439_label_readable(p) && wait_satisfied(p, is64)) continue; // exp 0439 (tag rr439g): an unreadable label counts as open\n")])
print('mkxq439: patched', U, BE)
