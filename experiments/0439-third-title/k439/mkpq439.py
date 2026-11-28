#!/usr/bin/env python3
# BC5 exp 0439 (tag pq439, 11-26, for pin boot 4; the top session's order after PQ1/PQ2): three switches for the frame-0x11
# stall on pinned queues, all off by default, normal build only:
#   BC5_0439_XQ_RING_SKIP=<mask>  the wait-aware ring pick (XQ_RING) never picks a compute ring whose bit is set (bit 0 =
#                                 ring 0): "q16 on another ring" without changing the title's queues;
#   BC5_0439_XQ_HOLD_Q=<queue>    that guest compute queue's acbs keep today's host acb gate (acb_wait_unready: the acb is
#                                 held on the host until its memory wait is met); every other queue keeps XQ_ACB's GPU-side
#                                 waits. PQ4: q16's 54-dword acb held until 0x20104fa8e0 lands;
#   BC5_0439_ACB_KEEP_Q=<queue> with DCB_KEEP: that guest queue's last four acbs kept and written too (acb-<seq>.*);
#   BC5_0439_DCB_KEEP=<dir>       the last three dcbs (root and every piece bc5::ib_chain::collect finds) copied at submit;
#                                 at the watchdog's record they are written to <dir> (dcb-<seq>.txt with the pieces' addresses
#                                 and sizes, dcb-<seq>-p<k>.bin each piece's dwords as submitted): the stalled frame's dcb and
#                                 the frame before it.
# Usage: python3 mkpq439.py <d2/new>   (after mkxq439.py, mkxw439.py and mklp439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag pq439)' not in s and '(tag xq439)' in s and '(tag lp439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


HELP = r'''#ifndef BC5_LEAN
// exp 0439 (tag pq439): XQ_RING_SKIP, XQ_HOLD_Q, DCB_KEEP (see mkpq439.py)
static uint32_t pq439_ring_skip() {
	static const uint32_t m = [] { const char* e = std::getenv("BC5_0439_XQ_RING_SKIP"); const uint32_t v = e != nullptr ? static_cast<uint32_t>(std::strtoul(e, nullptr, 0)) : 0u;
		if (v != 0) std::fprintf(stderr, "[bc5] exp 0439 (tag pq439): BC5_0439_XQ_RING_SKIP=0x%x (the ring pick skips these compute rings)\n", v);
		return v; }();
	return m;
}
static int pq439_hold_q() {
	static const int q = [] { const char* e = std::getenv("BC5_0439_XQ_HOLD_Q"); const int v = e != nullptr && *e != 0 ? std::atoi(e) : -1;
		if (v >= 0) std::fprintf(stderr, "[bc5] exp 0439 (tag pq439): BC5_0439_XQ_HOLD_Q=%d (that queue's acbs held on the host until their wait is met)\n", v);
		return v; }();
	return q;
}
struct Pq439Dcb {
	uint64_t seq = 0;
	double   t   = 0;
	bool     acb = false;
	std::vector<std::pair<uint64_t, std::vector<uint32_t>>> pieces; // (address, dwords); piece 0 the root
};
static std::mutex          g_pq_mu;
static std::deque<Pq439Dcb> g_pq_dcbs;
static uint64_t            g_pq_seq = 0;
static const char* pq439_dir() {
	static const char* d = std::getenv("BC5_0439_DCB_KEEP");
	return d != nullptr && *d != 0 ? d : nullptr;
}
static void pq439_note(const uint32_t* ib, uint32_t n, const char* kind) {
	static const int acb_q = [] { const char* e = std::getenv("BC5_0439_ACB_KEEP_Q"); return e != nullptr && *e != 0 ? std::atoi(e) : -1; }();
	const bool is_dcb = kind != nullptr && std::strcmp(kind, "dcb") == 0;
	const bool is_acb = kind != nullptr && std::strncmp(kind, "acb", 3) == 0 && acb_q >= 0 && t_queue_idx == acb_q; // BC5_0439_ACB_KEEP_Q: that queue's acbs too
	if (pq439_dir() == nullptr || ib == nullptr || n == 0 || !(is_dcb || is_acb) || !g_dev) return;
	Pq439Dcb d;
	d.acb = is_acb;
	d.t = timing_now();
	d.pieces.push_back({reinterpret_cast<uint64_t>(ib), std::vector<uint32_t>(ib, ib + n)});
	const auto pm = g_dev->sorted_mappings();
	if (pm != nullptr) {
		const auto cr = bc5::ib_chain::collect(ib, n, [&pm](uint64_t a, uint64_t b) { return covered_sorted(*pm, a, b); }, true);
		for (const auto& p: cr.pieces)
			if (p.src != ib && p.n != 0 && p.n <= (1u << 20)) d.pieces.push_back({reinterpret_cast<uint64_t>(p.src), std::vector<uint32_t>(p.src, p.src + p.n)});
	}
	std::lock_guard lk(g_pq_mu);
	d.seq = ++g_pq_seq;
	g_pq_dcbs.push_back(std::move(d));
	for (int want_acb = 0; want_acb < 2; want_acb++) { // the last 3 dcbs and the last 4 kept acbs
		size_t cnt = 0;
		for (const auto& x: g_pq_dcbs) cnt += x.acb == (want_acb != 0) ? 1u : 0u;
		for (auto it = g_pq_dcbs.begin(); cnt > (want_acb != 0 ? 4u : 3u) && it != g_pq_dcbs.end();)
			if (it->acb == (want_acb != 0)) { it = g_pq_dcbs.erase(it); cnt--; } else ++it;
	}
}
static void pq439_dump() {
	const char* dir = pq439_dir();
	if (dir == nullptr) return;
	std::lock_guard lk(g_pq_mu);
	for (const Pq439Dcb& d: g_pq_dcbs) {
		const std::string base = std::string(dir) + (d.acb ? "/acb-" : "/dcb-") + std::to_string(d.seq);
		if (FILE* f = std::fopen((base + ".txt").c_str(), "w")) {
			std::fprintf(f, "# exp 0439 pq439: %s #%" PRIu64 " (of %zu kept), submitted at %.6f s; pieces: k address dwords (piece 0 the root)\n", d.acb ? "acb" : "dcb", d.seq, g_pq_dcbs.size(), d.t);
			for (size_t k = 0; k < d.pieces.size(); k++) std::fprintf(f, "%zu 0x%" PRIx64 " %zu\n", k, d.pieces[k].first, d.pieces[k].second.size());
			std::fclose(f);
		}
		for (size_t k = 0; k < d.pieces.size(); k++)
			if (FILE* f = std::fopen((base + "-p" + std::to_string(k) + ".bin").c_str(), "wb")) {
				std::fwrite(d.pieces[k].second.data(), 4, d.pieces[k].second.size(), f);
				std::fflush(f);
				fsync(fileno(f));
				std::fclose(f);
			}
		journal("pq439: dcb #%" PRIu64 " (submitted at %.6f s, %zu pieces) written to %s.*\n", d.seq, d.t, d.pieces.size(), base.c_str());
	}
}
#endif
'''
rep("static int w428_rings() {\n", HELP + "static int w428_rings() {\n")
# forward declarations ahead of xq439's helpers (xq_keeps comes before this block)
rep("static bool xq_keeps(const char* kind, uint64_t label, int ring) {\n",
    "#ifndef BC5_LEAN\nstatic int      pq439_hold_q();    // exp 0439 (tag pq439)\nstatic uint32_t pq439_ring_skip(); // exp 0439 (tag pq439)\n#endif\n"
    "static bool xq_keeps(const char* kind, uint64_t label, int ring) {\n")
# XQ_HOLD_Q: that queue's acbs are not kept for the GPU (today's host gate holds them)
rep("\tif (!((dcb && xq_gfx_on()) || (acb && xq_acb_on()))) return false;\n\treturn xq_label_ok(label);\n",
    "\tif (!((dcb && xq_gfx_on()) || (acb && xq_acb_on()))) return false;\n"
    "#ifndef BC5_LEAN\n"
    "\tif (acb && pq439_hold_q() >= 0 && t_queue_idx == pq439_hold_q()) return false; // exp 0439 (tag pq439): XQ_HOLD_Q\n"
    "#endif\n"
    "\treturn xq_label_ok(label);\n")
# XQ_RING_SKIP
rep("\t\t\tfor (int r = 0; r < rings; r++) {\n\t\t\t\tconst bool ok = w ? other_jobs[r] == 0 : other_wait[r] == 0;\n",
    "\t\t\tfor (int r = 0; r < rings; r++) {\n"
    "\t\t\t\tif (r < 32 && ((pq439_ring_skip() >> r) & 1u) != 0) continue; // exp 0439 (tag pq439): XQ_RING_SKIP\n"
    "\t\t\t\tconst bool ok = w ? other_jobs[r] == 0 : other_wait[r] == 0;\n")
# DCB_KEEP: the note at submit, the dump at the watchdog's record
rep("#ifndef BC5_LEAN\n\tlp439_scan(ib, num_dwords, ring, kind); // exp 0439 (tag lp439)\n#endif\n",
    "#ifndef BC5_LEAN\n\tlp439_scan(ib, num_dwords, ring, kind); // exp 0439 (tag lp439)\n"
    "\tpq439_note(ib, num_dwords, kind); // exp 0439 (tag pq439): DCB_KEEP\n#endif\n")
A = "the record, then the drain\\n\", g_xq_stop_why, live.size());\n"
rep(A, A + "\t\tpq439_dump(); // exp 0439 (tag pq439): DCB_KEEP\n")
# the watchdog's / timeout's dump (11-26, the top session's word): only the root-owned helper, called directly on the host
# (distrobox-host-exec fails since the host-native move: PQ1/PQ2 lost the waves at the stall); no raw umr fallback; the
# call's duration journalled (on a pinned boot it runs inside the watchdog's drain)
rep('"(distrobox-host-exec sudo -n /usr/local/bin/bc5-gpu-hang-dump || distrobox-host-exec sudo -n /usr/bin/umr -O halt_waves -wa gfx_0.0.0) > %s/umr-waves-%d.txt 2>&1; "',
    '"sudo -n /usr/local/bin/bc5-gpu-hang-dump > %s/umr-waves-%d.txt 2>&1; " // exp 0439 (tag pq439): the helper only, on the host')
rep('\tconst int rc = std::system(cmd);\n\tif (FILE* f = journal_min_file(true); f != nullptr) {\n\t\tstd::fprintf(f, "umr: waves dumped to %s/umr-waves-%d.txt (rc %d)\\n", dir.c_str(), k, rc);',
    '\tconst double t_umr0 = timing_now(); // exp 0439 (tag pq439): how long the helper took\n\tconst int rc = std::system(cmd);\n\tconst double t_umr = timing_now() - t_umr0;\n\tif (FILE* f = journal_min_file(true); f != nullptr) {\n\t\tstd::fprintf(f, "umr: waves dumped to %s/umr-waves-%d.txt (rc %d, the helper took %.3f s)\\n", dir.c_str(), k, rc, t_umr);')
if '#include <deque>' not in s:
    rep('#include <sys/uio.h>      // exp 0439 (tag dt439 gw): process_vm_readv\n',
        '#include <sys/uio.h>      // exp 0439 (tag dt439 gw): process_vm_readv\n#include <deque> // exp 0439 (tag pq439)\n')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkpq439: patched', U)
