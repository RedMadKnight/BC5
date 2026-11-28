#!/usr/bin/env python3
# BC5 exp 0439 (tag ew439, 11-25 night, the top session's GO after the code check): the served flip-label wait with
# EOP_FLIP. The title's wait for its display buffer B (a WAIT_REG_MEM on VideoOut's label of B, == 0) is served on the CPU
# at submit, out of stream order (exp 0069). It consults "B's flip pending" only while the label already reads busy; a
# wait that finds the label still 0 (B's marker not yet run on the GPU) passed at once with B's flip pending. On the
# console the wait sits after the marker in the stream and holds until the flip completes.
#   - With BC5_0439_EOP_FLIP=1: B is busy while its flip is pending, whatever the label reads; the wait is served until
#     the completion's clear (pending back to 0). The 100-ms bound stays; its endings with the flip still pending are
#     counted apart (if any show, the 2-s pending form, FLIP_WAIT_PENDING, is the next arm).
#   - With the switch off: counted only (Z's figures tell how often today's builds pass that wait wrongly).
#   - Counted (normal build), at every served wait on a VideoOut label: label free with a flip pending (switch on:
#     held; off: passed), label busy with a flip pending (waits as before), label busy with nothing pending (the forced
#     clears, must be 0), label free with nothing pending; held by the new rule; bound endings with the flip pending.
#   - (a) With the switch on, the journal (BC5_DIRECT_JOURNAL=min) is flushed and fdatasync'ed once a second, so its
#     last seconds survive a crash.
#   - (b) At the first forced clear, and at the first cross-queue soft-CP timeout after t 10 s (not on a VideoOut
#     label), fl439's ring (FL_CATCH) is written to <capture>/ew439-<kind>-fl439.txt and rr439's job record dumped
#     (BC5_0439_RR_RECORD=1), once each.
# Usage: python3 mkew439.py <d2/new>   (after mkef439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag ew439)' not in s and '(tag ef439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


# forward declarations in the first Direct block (journal and the SoftCp code use them)
rep("static void journal(const char* fmt, ...) __attribute__((format(printf, 1, 2)));\nstatic double timing_now(); // experiment 0343",
    "static void journal(const char* fmt, ...) __attribute__((format(printf, 1, 2)));\n"
    "static bool ef_on();                                 // exp 0439 (tag ew439): the EOP-flip switch, defined with ef439\n"
    "static void ew_dump_once(int kind, uint64_t label); // exp 0439 (tag ew439): the dumps at the first forced clear (0) / cross-queue timeout (1)\n"
    "static void rr439_dump(const char* why);            // exp 0439 (tag ew439): rr439's job record, defined below\n"
    "static double timing_now(); // experiment 0343")

CODE = r'''
// ---- exp 0439 (tag ew439): the served flip-label wait with EOP_FLIP (see mkew439.py) ----
#ifndef BC5_LEAN
static std::atomic<uint64_t> g_ew_free_pend {0}, g_ew_busy_pend {0}, g_ew_busy_none {0}, g_ew_free_none {0}, g_ew_held {0}, g_ew_bound {0};
static void ew_count(bool sat, int pending) {
	if (sat && pending > 0) g_ew_free_pend++;
	else if (!sat && pending > 0) g_ew_busy_pend++;
	else if (!sat) g_ew_busy_none++;
	else g_ew_free_none++;
	static std::atomic<uint64_t> last {0};
	const uint64_t               now = SoftCp::now_ns();
	uint64_t                     l   = last.load();
	if (now - l < 10'000'000'000ull || !last.compare_exchange_strong(l, now)) return;
	journal("ew439: t %.0f s: served flip-label waits: label free with a flip pending %" PRIu64 " (switch %s: %s), busy with a flip pending %" PRIu64 ", busy with nothing pending %" PRIu64
	        " (forced clears, must be 0), free with nothing pending %" PRIu64 "; held by the rule %" PRIu64 "; ended by the 100-ms bound with the flip still pending %" PRIu64 "\n",
	        timing_now(), g_ew_free_pend.load(), ef_on() ? "on" : "off", ef_on() ? "held" : "passed", g_ew_busy_pend.load(), g_ew_busy_none.load(), g_ew_free_none.load(), g_ew_held.load(),
	        g_ew_bound.load());
}
static void ew_dump_once(int kind, uint64_t label) {
	const uint64_t l0 = reinterpret_cast<uint64_t>(g_labels);
	if (kind == 1 && label >= l0 && label < l0 + kLabelsBytes) return; // a flip label is not a cross-queue wait
	if (kind == 1 && timing_now() < 10.0) return;
	static std::atomic<bool> done[2] = {false, false};
	if (kind < 0 || kind > 1 || done[kind].exchange(true)) return;
	journal("ew439: the first %s at t %.3f s (label 0x%" PRIx64 "): fl439's ring and rr439's job record dumped\n", kind == 0 ? "forced flip-label clear" : "cross-queue soft-CP timeout after 10 s",
	        timing_now(), label);
	if (!g_dump_dir.empty()) fl439_dump((g_dump_dir + "/ew439-" + std::to_string(kind) + "-fl439.txt").c_str());
	rr439_dump(kind == 0 ? "ew439: the first forced flip-label clear" : "ew439: the first cross-queue soft-CP timeout after 10 s");
}
#else
static void ew_dump_once(int, uint64_t) {}
#endif
'''
rep("\tstd::vfprintf(f, fmt, ap);\n\tva_end(ap);\n\tstd::fflush(f);\n\tstd::fclose(f);\n}\n",
    "\tstd::vfprintf(f, fmt, ap);\n\tva_end(ap);\n\tstd::fflush(f);\n\tstd::fclose(f);\n}\n" + CODE)
# (a) the min journal synced once a second with the switch on
rep("\t\tif (FILE* f = journal_min_file(false); f != nullptr) {\n\t\t\tva_list ap;\n\t\t\tva_start(ap, fmt);\n\t\t\tstd::vfprintf(f, fmt, ap);\n\t\t\tva_end(ap);\n\t\t}\n",
    "\t\tif (FILE* f = journal_min_file(false); f != nullptr) {\n\t\t\tva_list ap;\n\t\t\tva_start(ap, fmt);\n\t\t\tstd::vfprintf(f, fmt, ap);\n\t\t\tva_end(ap);\n"
    "\t\t\tif (ef_on()) { // exp 0439 (tag ew439): the journal's last seconds survive a crash\n"
    "\t\t\t\tstatic std::atomic<uint64_t> synced {0};\n"
    "\t\t\t\tconst uint64_t               now = SoftCp::now_ns();\n"
    "\t\t\t\tuint64_t                     l   = synced.load();\n"
    "\t\t\t\tif (now - l >= 1'000'000'000ull && synced.compare_exchange_strong(l, now)) {\n"
    "\t\t\t\t\tstd::fflush(f);\n"
    "\t\t\t\t\tfdatasync(fileno(f));\n"
    "\t\t\t\t}\n"
    "\t\t\t}\n"
    "\t\t}\n")
# the served wait: the count, and the rule with the switch on
rep("\t\t\t\t\t\tif (label >= l0 && label < l0 + kLabelsBytes && !wait_satisfied(p, op == 0x93)) {\n\t\t\t\t\t\t\t// Experiment 0069: with the flip deferred",
    "\t\t\t\t\t\tif (label >= l0 && label < l0 + kLabelsBytes) { // exp 0439 (tag ew439)\n"
    "\t\t\t\t\t\t\tconst size_t ew_idx = static_cast<size_t>((label - l0) / sizeof(uint64_t));\n"
    "\t\t\t\t\t\t\tconst bool   ew_sat = wait_satisfied(p, op == 0x93);\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\t\t\t\t\tew_count(ew_sat, g_flip_pending[ew_idx].load());\n"
    "#endif\n"
    "\t\t\t\t\t\t\tif (ef_on() && ew_sat && g_flip_pending[ew_idx].load() > 0) { // the label still reads free, the buffer's flip is pending: busy\n"
    "\t\t\t\t\t\t\t\tconst uint64_t tw = SoftCp::now_ns();\n"
    "\t\t\t\t\t\t\t\twhile (g_flip_pending[ew_idx].load() > 0 && SoftCp::now_ns() - tw < 100'000'000ull)\n"
    "\t\t\t\t\t\t\t\t\tstd::this_thread::sleep_for(std::chrono::microseconds(50));\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\t\t\t\t\t\tg_ew_held++;\n"
    "\t\t\t\t\t\t\t\tif (g_flip_pending[ew_idx].load() > 0) g_ew_bound++;\n"
    "#endif\n"
    "\t\t\t\t\t\t\t\tframe_profile_wait(on_game_thread(), false, static_cast<double>(SoftCp::now_ns() - tw) / 1e6);\n"
    "\t\t\t\t\t\t\t}\n"
    "\t\t\t\t\t\t}\n"
    "\t\t\t\t\t\tif (label >= l0 && label < l0 + kLabelsBytes && !wait_satisfied(p, op == 0x93)) {\n\t\t\t\t\t\t\t// Experiment 0069: with the flip deferred")
# the existing loop: with the switch on, it waits on pending alone (the label's value no longer ends it)
rep("\t\t\t\t\t\t\t\twhile (g_flip_pending[idx].load() > 0 && !wait_satisfied(p, op == 0x93) && SoftCp::now_ns() - tw < 100'000'000ull) {\n",
    "\t\t\t\t\t\t\t\twhile (g_flip_pending[idx].load() > 0 && (ef_on() || !wait_satisfied(p, op == 0x93)) && SoftCp::now_ns() - tw < 100'000'000ull) { // exp 0439 (tag ew439): ef_on: pending alone\n")
# (b) the dumps
rep('journal("flip label 0x%" PRIx64 " still set at the wait: cleared\\n", label);\n',
    'journal("flip label 0x%" PRIx64 " still set at the wait: cleared\\n", label);\n'
    '#ifndef BC5_LEAN\n\t\t\t\t\t\t\tew_dump_once(0, label); // exp 0439 (tag ew439)\n#endif\n')
rep("\tif (timed_out) g_soft_timeouts++;\n",
    "\tif (timed_out) g_soft_timeouts++;\n#ifndef BC5_LEAN\n\tif (timed_out) Direct::ew_dump_once(1, a); // exp 0439 (tag ew439)\n#endif\n")
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkew439: patched', U)
