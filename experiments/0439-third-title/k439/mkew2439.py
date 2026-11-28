#!/usr/bin/env python3
# BC5 exp 0439 (tag ew2439, 11-25 night, the top session's GO after priv62's E): the served flip-label wait in stream
# order. priv62's rule (ew439) held a wait while buffer B's flip was pending from the call; the title's wait in the dcb
# after its flip of B is on the same B before B's new marker (it asks whether B's previous flip has finished), so the
# rule waited for its own frame's flip until the 100-ms bound, every frame (E: about 9 frames per s).
# The rule now: with BC5_0439_EOP_FLIP=1, B is busy for the served wait while B has a flip whose marker is already in the
# stream (matched by ef_scan, after or before the call) and whose completion has not cleared it yet; a request recorded
# at the call whose marker is still ahead does not count. A per-buffer count: +1 at the marker's match, -1 at flipdone's
# clear (after the copy).
# Counted apart (normal build): waits held for a matched flip not yet completed; waits that found only a request
# recorded at the call (not held); plus ew439's counts.
# Usage: python3 mkew2439.py <d2/new>   (after mkew439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag ew2439)' not in s and '(tag ew439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


# the per-buffer count, early in the first Direct block (the served wait comes before ef439's code)
rep("static void rr439_dump(const char* why);            // exp 0439 (tag ew439): rr439's job record, defined below\n",
    "static void rr439_dump(const char* why);            // exp 0439 (tag ew439): rr439's job record, defined below\n"
    "static std::atomic<int> g_ef_marked[64] = {};       // exp 0439 (tag ew2439): per buffer, flips whose marker is in the stream and not yet cleared\n"
    "static std::atomic<uint64_t> g_ew2_held {0}, g_ew2_req_only {0}; // exp 0439 (tag ew2439): held for a marked flip; found only a request recorded at the call\n")
# +1 at the marker's match (after the call, and before the call at the request)
rep("\t\tr->matched = true;\n", "\t\tr->matched = true;\n\t\tg_ef_marked[f.idx]++; // exp 0439 (tag ew2439): its marker is in the stream\n")
rep("\t\t\tr.before  = true;\n", "\t\t\tr.before  = true;\n\t\t\tg_ef_marked[i]++; // exp 0439 (tag ew2439): its marker was in the stream before the call\n")
# -1 at flipdone's clear
rep("\t\t\t\t\t\t\tBc5Gc::g_flip_pending[it.second]--;\n",
    "\t\t\t\t\t\t\tBc5Gc::g_flip_pending[it.second]--;\n"
    "\t\t\t\t\t\t\tif (Bc5Gc::Direct::g_ef_marked[it.second].load() > 0) Bc5Gc::Direct::g_ef_marked[it.second]--; // exp 0439 (tag ew2439)\n")
# the served wait: held for a marked flip only; a request whose marker is still ahead is counted, not held
rep("\t\t\t\t\t\t\tif (ef_on() && ew_sat && g_flip_pending[ew_idx].load() > 0) { // the label still reads free, the buffer's flip is pending: busy\n"
    "\t\t\t\t\t\t\t\tconst uint64_t tw = SoftCp::now_ns();\n"
    "\t\t\t\t\t\t\t\twhile (g_flip_pending[ew_idx].load() > 0 && SoftCp::now_ns() - tw < 100'000'000ull)\n",
    "#ifndef BC5_LEAN\n"
    "\t\t\t\t\t\t\tif (ef_on() && g_flip_pending[ew_idx].load() > 0 && g_ef_marked[ew_idx].load() == 0) g_ew2_req_only++; // exp 0439 (tag ew2439): only this frame's request: not held\n"
    "#endif\n"
    "\t\t\t\t\t\t\tif (ef_on() && ew_sat && g_ef_marked[ew_idx].load() > 0) { // exp 0439 (tag ew2439): a flip whose marker is in the stream, not yet completed: busy\n"
    "\t\t\t\t\t\t\t\tconst uint64_t tw = SoftCp::now_ns();\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\t\t\t\t\t\tg_ew2_held++;\n"
    "#endif\n"
    "\t\t\t\t\t\t\t\twhile (g_ef_marked[ew_idx].load() > 0 && SoftCp::now_ns() - tw < 100'000'000ull)\n")
rep("\t\t\t\t\t\t\t\tif (g_flip_pending[ew_idx].load() > 0) g_ew_bound++;\n",
    "\t\t\t\t\t\t\t\tif (g_ef_marked[ew_idx].load() > 0) g_ew_bound++; // exp 0439 (tag ew2439)\n")
# the existing loop (label reads busy): with the switch on, it waits while a marked flip is not completed
rep("(ef_on() || !wait_satisfied(p, op == 0x93)) && SoftCp::now_ns() - tw < 100'000'000ull) { // exp 0439 (tag ew439): ef_on: pending alone\n",
    "(ef_on() ? g_ef_marked[idx].load() > 0 : !wait_satisfied(p, op == 0x93)) && SoftCp::now_ns() - tw < 100'000'000ull) { // exp 0439 (tag ew2439): ef_on: a marked flip\n")
# the report line
rep('"; held by the rule %" PRIu64 "; ended by the 100-ms bound with the flip still pending %" PRIu64 "\\n",',
    '"; held by the rule %" PRIu64 " (ew2439: held for a marked flip %" PRIu64 ", found only a request recorded at the call %" PRIu64 ", not held); ended by the 100-ms bound with the flip still pending %" PRIu64 "\\n",')
rep("g_ew_free_none.load(), g_ew_held.load(),\n\t        g_ew_bound.load());",
    "g_ew_free_none.load(), g_ew_held.load(),\n\t        g_ew2_held.load(), g_ew2_req_only.load(), g_ew_bound.load());")
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkew2439: patched', U)
