#!/usr/bin/env python3
# BC5 exp 0439 (tag cl439, 11-26 night, the top session's three asks for priv99): normal build only.
#   (b) BC5_0439_XQ_WD=0: the xq439 watchdog thread is not started (one R run measures the watchdog's idle cost; a stall then
#       is a hang until the kernel's timeout).
#   (c) a merge census, every mode: merges of direct/private memory that moved mappings, how many happened while a ring was
#       busy (d432_busy, the rebuild's own test), and the largest number of mappings one merge moved; with the coalescer's
#       counts (ops taken in, ops issued, the largest run, failures). Printed at every watchdog record (beside the va439
#       line) and every 10 s (beside the VA log's marker), as "mg439:" journal lines.
# Usage: python3 mkcl439.py <d2/new>   (after mkqk439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag cl439)' not in s and '(tag qk439)' in s and '(tag va439l)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


# the counters, before the function that merges
rep('static LzrPass lzr_pass(', '''#ifndef BC5_LEAN
// exp 0439 (tag cl439): the merge census
static std::atomic<uint64_t> g_mg439_n {0}, g_mg439_busy {0}, g_mg439_max {0};
extern "C" unsigned long long bc5_va439_coal_in();
extern "C" unsigned long long bc5_va439_coal_out();
extern "C" unsigned long long bc5_va439_coal_fail();
extern "C" unsigned long long bc5_va439_coal_maxp();
extern "C" unsigned long long bc5_va439_res_n();
extern "C" unsigned long long bc5_va439_res_fail();
extern "C" unsigned long long bc5_va439_res_us();
extern "C" unsigned long long bc5_va439_map_busy();
static void mg439_journal(const char* where, double t) {
	journal("mg439: %s at %.1f s: %llu merges that moved mappings, %llu of them with a ring busy, at most %llu mappings in one; coalescer %llu ops in, %llu issued, longest run %llu, %llu failed; residency %llu BOs (%llu failed, %llu us); %llu shared maps with a job in flight\\n", where, t,
	        static_cast<unsigned long long>(g_mg439_n.load()), static_cast<unsigned long long>(g_mg439_busy.load()), static_cast<unsigned long long>(g_mg439_max.load()), bc5_va439_coal_in(),
	        bc5_va439_coal_out(), bc5_va439_coal_maxp(), bc5_va439_coal_fail(), bc5_va439_res_n(), bc5_va439_res_fail(), bc5_va439_res_us(), bc5_va439_map_busy());
}
#endif
static LzrPass lzr_pass(''')
rep('''	if (merged != 0 || deferred != 0) {
		journal("%s merge:''', '''#ifndef BC5_LEAN
	if (merged != 0 && remaps != 0) { // exp 0439 (tag cl439)
		g_mg439_n++;
		if (d432_busy) g_mg439_busy++;
		for (uint64_t m = g_mg439_max.load(); remaps > m && !g_mg439_max.compare_exchange_weak(m, static_cast<uint64_t>(remaps));) {}
	}
#endif
	if (merged != 0 || deferred != 0) {
		journal("%s merge:''')
# (c) at every watchdog record and every 10 s
rep('''		std::snprintf(mb, sizeof mb, "watchdog record stall %d", stall);
		bc5_va439_mark(mb, t0);''', '''		std::snprintf(mb, sizeof mb, "watchdog record stall %d", stall);
		bc5_va439_mark(mb, t0);
		mg439_journal("record", t0); // exp 0439 (tag cl439)''')
rep('''			bc5_va439_mark("every 10 s", tn);''', '''			bc5_va439_mark("every 10 s", tn);
			mg439_journal("every 10 s", tn); // exp 0439 (tag cl439)''')
# (b) the watchdog off
rep('''static void xq_watchdog_start() {
	if (!p443_pinned() && !xq_proof_on()) return; // exp 0439 (tag p443k): no GPU-side waits on the stock driver''', '''static void xq_watchdog_start() {
	if (!p443_pinned() && !xq_proof_on()) return; // exp 0439 (tag p443k): no GPU-side waits on the stock driver
	{ // exp 0439 (tag cl439): BC5_0439_XQ_WD=0, no watchdog (its idle cost; a stall is then a hang until the kernel's timeout)
		const char* e = std::getenv("BC5_0439_XQ_WD");
		if (e != nullptr && e[0] == '0' && e[1] == 0) {
			static std::atomic<bool> said {false};
			if (!said.exchange(true)) std::fprintf(stderr, "[bc5] exp 0439 (tag cl439): the xq439 watchdog is OFF (BC5_0439_XQ_WD=0)\\n");
			return;
		}
	}''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkcl439: patched', U)
