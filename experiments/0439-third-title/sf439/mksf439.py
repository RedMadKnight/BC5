#!/usr/bin/env python3
# BC5 exp 0439 (tag sf439, 11-28, second form after exp 0448's review of e99f42e8): fixes to the SHARED tree's soft-CP
# marks, for the builds the maintainer plays from (no kit path), plus a census in the normal build.
# Sources: bake/EMPTY-MARKS-PATHS.md (exp 0448's claims 2 and 4, read against the live unit b479b513); the decisions in
# include/bc5/sf439.hpp (unit-tested, sf439_test.cpp).
#   claim 4 (BC5_0439_SF_GUARD, on unless "0"): the slot records that the owner's push of the buffer just submitted is
#     pending (ChainSlot::sf439_push_pending, set by the guard at the end of Direct::submit when submit_ib_packet or
#     submit_raw push next, cleared by chain_soft_push, both under the slot's mutex). chain_post_soft_locked does not
#     clear the slot's marks while it is set, whoever calls it (the owner's guard, a foreign thread's submit of the open
#     chain, an end-of-submit flush); the push's own post clears them.
#   claim 2 (BC5_0439_SF_FENCE, on unless "0"): a fence that fails without a timeout ends the game with the fault record
#     (fr412_record_and_exit, as a refused submission), not a silent CPU stand-in.
#   claim 3 is not changed (with claim 2's fix its branch no longer runs; the first form's "sticky" failed is dropped).
#   census (normal build only): every 10 s, the dcb replays; those whose marks do not cover their own buffer, by cause
#     (behind a failed job; a chain post not behind a failed job = a GPU-run buffer, claim 4's population, the target 0;
#     a direct replay); among them those whose vector was non-empty (another buffer's entry, e.g. the flip's decompress
#     job's: exp 0448's kit audit); Direct::submit's early returns; the main 3D pass size (exp 0047's tracker).
# Usage: python3 mksf439.py <bc5LleAgc.cpp>      (edits in place; refuses an anchor that is not found exactly once)
import sys

U = sys.argv[1]
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag sf439)' not in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:90], s.count(a))
    s = s.replace(a, b)


rep('#include "bc5/env_rule.hpp" // exp 0419 (build W): BC5_DIAG_ENV, BC5_FIXED_ENV, BC5_LEAN_OR',
    '#include "bc5/env_rule.hpp" // exp 0419 (build W): BC5_DIAG_ENV, BC5_FIXED_ENV, BC5_LEAN_OR\n'
    '#include "bc5/sf439.hpp" // exp 0439 (tag sf439): the marks fixes\' decisions')
rep('static void init_once();\n} // namespace Direct',
    'static void init_once();\n'
    'bool GetMainPass(uint32_t* w, uint32_t* h); // exp 0439 (tag sf439): the census\'s render size (exp 0047\'s tracker)\n'
    '} // namespace Direct')
# ---- the census (SoftCp, normal build only) ----
rep('static void submit(const uint32_t* buf, uint32_t num_dwords, const char* kind) {\n\tconst uint64_t n = g_submits.fetch_add(1);',
    '''#ifndef BC5_LEAN
// ---- exp 0439 (tag sf439): the census of dcb replays whose marks do not cover them, by cause (normal build only) ----
static thread_local uint8_t  t_sf439_why = 0; // bc5::sf439::Why of the replay about to run (0: direct), set by the posting site
static std::atomic<uint64_t> g_sf439_early {0}; // Direct::submit returned before the device
static std::atomic<uint64_t> g_sf439_dcb {0}, g_sf439_t0 {0}, g_sf439_stale {0};
static std::atomic<uint64_t> g_sf439_empty[4] {};
static void sf439_census(const char* kind, const uint32_t* buf) {
	const uint8_t why = t_sf439_why;
	t_sf439_why       = 0;
	if (kind == nullptr || std::strcmp(kind, "dcb") != 0) return;
	g_sf439_dcb++;
	bool covered = false; // marks that cover THIS buffer (a vector can hold only another buffer's entry)
	for (const auto& g: t_gpu_done) {
		if (buf >= g.buf && buf < g.buf + g.done.size()) {
			covered = true;
			break;
		}
	}
	if (!covered) {
		g_sf439_empty[(why == 1 || why == 2) ? why : 3]++;
		if (!t_gpu_done.empty()) g_sf439_stale++;
	}
	const uint64_t now = now_ns();
	uint64_t       t0  = g_sf439_t0.load();
	if (t0 == 0) {
		g_sf439_t0.compare_exchange_strong(t0, now);
		return;
	}
	if (now - t0 < 10'000'000'000ull || !g_sf439_t0.compare_exchange_strong(t0, now)) return;
	uint32_t   w = 0, h = 0;
	const bool known = Direct::GetMainPass(&w, &h);
	Direct::journal("sf439 (exp 0439): 10 s: dcb replays %" PRIu64 "; marks not covering the buffer: behind a failed job %" PRIu64 ", chain posts of GPU-run buffers %" PRIu64
	                ", direct %" PRIu64 " (of these with another buffer's entry only %" PRIu64 "); submit early returns %" PRIu64 "; main pass %s%ux%u\\n",
	                g_sf439_dcb.exchange(0), g_sf439_empty[1].exchange(0), g_sf439_empty[2].exchange(0), g_sf439_empty[3].exchange(0), g_sf439_stale.exchange(0),
	                g_sf439_early.exchange(0), known ? "" : "not seen ", w, h);
}
#endif

static void submit(const uint32_t* buf, uint32_t num_dwords, const char* kind) {
	const uint64_t n = g_submits.fetch_add(1);''')
rep('\tt_cur_kind = kind;\n\texecute(buf, num_dwords, 0);',
    '\tt_cur_kind = kind;\n#ifndef BC5_LEAN\n\tsf439_census(kind, buf); // exp 0439 (tag sf439)\n#endif\n\texecute(buf, num_dwords, 0);')
rep('\tif (g_stage == Stage::Off || !g_dev || ib == nullptr || num_dwords == 0) return;\n\tconst ChainInSubmit in_submit(chain_cross()); // ADR 0010 section B',
    '#ifndef BC5_LEAN\n'
    '\tif (g_stage == Stage::Off || !g_dev || ib == nullptr || num_dwords == 0) { SoftCp::g_sf439_early++; return; } // exp 0439 (tag sf439): counted\n'
    '#else\n'
    '\tif (g_stage == Stage::Off || !g_dev || ib == nullptr || num_dwords == 0) return;\n'
    '#endif\n'
    '\tconst ChainInSubmit in_submit(chain_cross()); // ADR 0010 section B')
# ---- claim 4: the slot's field and the clear ----
rep('\tbool                         ng_marked = false; // exp 0438 (ngcount): counted in g_ng_live (under mu)',
    '\tbool                         ng_marked = false; // exp 0438 (ngcount): counted in g_ng_live (under mu)\n'
    '\tbool                         sf439_push_pending = false; // exp 0439 (tag sf439): the owner\'s push of the buffer just submitted is to come (under mu)')
rep('static void chain_post_soft_locked(ChainSlot& s) {', '''// exp 0439 (tag sf439): the two fixes' words (on unless "0", one round) and the owner's note that its push follows
static bool sf439_word(const char* name) {
	const char* e = std::getenv(name);
	return !(e != nullptr && e[0] == '0' && e[1] == 0);
}
static bool sf439_guard_on() { static const bool v = sf439_word("BC5_0439_SF_GUARD"); return v; }
static bool sf439_fence_ends() { static const bool v = sf439_word("BC5_0439_SF_FENCE"); return v; }
static thread_local bool t_sf439_push_follows = false; // set by submit_ib_packet / submit_raw around Direct::submit
static void chain_post_soft_locked(ChainSlot& s) {''')
rep('\ts.soft.clear();\n\tif (!s.in_submit) s.marks.clear();',
    '\ts.soft.clear();\n'
    '\tif (bc5::sf439::clears_marks(s.in_submit, s.sf439_push_pending, sf439_guard_on())) s.marks.clear(); // exp 0439 (tag sf439): claim 4')
rep('\t\t\ts->in_submit = false;\n\t\t\ts->marks.insert(s->marks.end(), SoftCp::t_gpu_done.begin(), SoftCp::t_gpu_done.end());',
    '\t\t\ts->in_submit = false;\n'
    '\t\t\tif (t_sf439_push_follows) s->sf439_push_pending = true; // exp 0439 (tag sf439): claim 4, before any post can clear\n'
    '\t\t\ts->marks.insert(s->marks.end(), SoftCp::t_gpu_done.begin(), SoftCp::t_gpu_done.end());')
rep('\ts.soft.push_back({dwords, n, kind});\n\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s); // nothing of the buffer is held back (flushed at a wait, or never appended)',
    '\ts.soft.push_back({dwords, n, kind});\n'
    '\ts.sf439_push_pending = false; // exp 0439 (tag sf439): claim 4, the pending push is this one\n'
    '\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s); // nothing of the buffer is held back (flushed at a wait, or never appended)')
rep("\tDirect::submit(dcb, size, kind);\n\tif (use_soft_cp() && Direct::chain_cross()) { // ADR 0010 section B: posted behind the chain's fence, once it is submitted",
    "\tDirect::t_sf439_push_follows = use_soft_cp() && Direct::chain_cross(); // exp 0439 (tag sf439): claim 4\n"
    "\tDirect::submit(dcb, size, kind);\n"
    "\tDirect::t_sf439_push_follows = false;\n"
    "\tif (use_soft_cp() && Direct::chain_cross()) { // ADR 0010 section B: posted behind the chain's fence, once it is submitted")
rep('\tDirect::submit(dwords, num, kind);\n\tif (use_soft_cp() && Direct::chain_cross()) { // ADR 0010 section B\n',
    '\tDirect::t_sf439_push_follows = use_soft_cp() && Direct::chain_cross(); // exp 0439 (tag sf439): claim 4\n'
    '\tDirect::submit(dwords, num, kind);\n'
    '\tDirect::t_sf439_push_follows = false;\n'
    '\tif (use_soft_cp() && Direct::chain_cross()) { // ADR 0010 section B\n')
# ---- the census's causes, at the posting sites (normal build only) ----
rep('\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;\n\t\t\tif (e.pub != 0) eop_stat_callback(e.pub); // exp 0417',
    '\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;\n'
    '#ifndef BC5_LEAN\n\t\t\tSoftCp::t_sf439_why = failed ? 1 : 2; // exp 0439 (tag sf439): the census\n#endif\n'
    '\t\t\tif (e.pub != 0) eop_stat_callback(e.pub); // exp 0417')
rep('\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : std::move(marks);\n\t\t\tSoftCp::submit(dwords, num, kind);',
    '\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : std::move(marks);\n'
    '#ifndef BC5_LEAN\n\t\t\tSoftCp::t_sf439_why = failed ? 1 : 3; // exp 0439 (tag sf439): the census\n#endif\n'
    '\t\t\tSoftCp::submit(dwords, num, kind);')
rep('\t\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;\n\t\t\t\tSoftCp::submit(s.dwords, s.n, s.kind);',
    '\t\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;\n'
    '#ifndef BC5_LEAN\n\t\t\t\tSoftCp::t_sf439_why = failed ? 1 : 3; // exp 0439 (tag sf439): the census\n#endif\n'
    '\t\t\t\tSoftCp::submit(s.dwords, s.n, s.kind);')
# ---- claim 2: the completion thread ----
rep('\t\t\tif (!r.ok) {\n\t\t\t\tfailed = true;\n\t\t\t\tif (FILE* f = journal_min_file(true); f != nullptr) fsync(fileno(f));\n\t\t\t}',
    '''			if (bc5::sf439::fence_action(r.ok, r.timed_out, sf439_fence_ends()) == bc5::sf439::FenceAction::record_exit) { // exp 0439 (tag sf439): claim 2
				journal("exp 0439 (tag sf439): submit #%" PRIu64 " %s: its fence failed without a timeout (rc %d): the game ends here with a record\\n", j.n, j.kind, r.rc);
				std::fprintf(stderr, "[bc5] exp 0439 (tag sf439): submit #%" PRIu64 " %s: its fence failed without a timeout (rc %d): the game ends here with a record\\n", j.n, j.kind,
				             r.rc);
				fr412_record_and_exit(0, 0, false, r.rc);
			}
			if (!r.ok) {
				failed = true;
				if (FILE* f = journal_min_file(true); f != nullptr) fsync(fileno(f));
			}''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mksf439: patched', U)
