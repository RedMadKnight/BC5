#!/usr/bin/env python3
# BC5 exp 0439 (tag pl439e, 11-27, the top session's priv104): the exit's three holes seen in LUr1 (priv103 lean, the
# ten-ring module, boot 10:09:34): at the bound's quit the flag was set; q24's acb had been placed (acb_ring, before
# submit_now's gate) and was then stopped at the gate ("reserved: queue 24 -> ring 1, placed, not yet recorded"); q16's acb
# and the dcb, in flight, waited for it; the ladder skipped the dcb's standing wait (== 1 on a word reading 0xdeadbeef: the
# "far above" rule); and 2 s after the flag the host's fence timeout took the fault path (record, _exit(86)) before the
# drain had finished: kernel timeouts on gfx and comp_1.1.
#   1. A submit whose guest queue holds a placement (g_pl_reserved in lean; g_xq_reserved in normal) passes the gate
#      after the flag (counted in flight): it was placed before the flag, its releases are what the jobs in flight wait for.
#   2. The ladder no longer skips an == wait far above its reference (the exit writes whatever is waited for).
#   3. Once the exit flag is set, a fence timeout does not take the fault path (the drain owns the end); it is counted and
#      one stderr line says so.
# Usage: python3 mkpl439e.py <d2/new>   (after mkpl439d.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag pl439e)' not in s and 'tag pl439d' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


# 1. the gate lets a placed queue's submit through (lean: pl439's reservations; normal: xq439's, declared later)
rep('''	g_pl_inflight.fetch_add(1); // tag pl439b: counted before the flag is read (the guard below takes it off at the return)
	if (g_pl_exit.load()) {''', '''	g_pl_inflight.fetch_add(1); // tag pl439b: counted before the flag is read (the guard below takes it off at the return)
	if (g_pl_exit.load() && pl439e_placed(t_queue_idx)) return; // tag pl439e: placed before the flag: its releases are waited for
	if (g_pl_exit.load()) {''')
rep('''static void pl439_gate() { // at submit_now: nothing new goes once the exit drain has begun''',
    '''static bool pl439e_placed(int queue); // tag pl439e: the queue holds a ring placement not yet recorded (defined with the record)
static void pl439_gate() { // at submit_now: nothing new goes once the exit drain has begun''')
# lean definition, with pl439's record
rep('''static void pl439_done(uint64_t id) {''', '''static bool pl439e_placed(int queue) { // tag pl439e
	std::lock_guard lk(g_pl_mu);
	return g_pl_reserved.count(queue) != 0;
}
static void pl439_done(uint64_t id) {''')
# normal definition, after xq439's reservations
rep('''static void xq_reserved_done(int queue) {''', '''static bool pl439e_placed(int queue) { // tag pl439e (normal: xq439's reservations)
	std::lock_guard lk(g_xq_mu);
	return g_xq_reserved.count(queue) != 0;
}
static void xq_reserved_done(int queue) {''')
# 2. the ladder writes far-above == waits too
rep('''		if (fn == 3 && cv > rv && cv - rv >= 0x1000u) continue; // far above: the word holds other data now (memory reused after the wait passed); never written
''', '''		// tag pl439e: no "far above" skip (LUr1: the dcb stood at == 1 on a word reading 0xdeadbeef)
''')
# 3. no fault path after the exit flag
rep('''		if (fr412::on()) fr412_record_and_exit(r.fault_addr, static_cast<uint32_t>(r.fault_status), r.timed_out, r.rc); // exp 0412 (tag fr412)''',
    '''		if (g_pl_exit.load()) { // exp 0439 (tag pl439e): the exit drain owns the end; a timeout during it is not a fault record
			static std::atomic<uint64_t> n_pe {0};
			if (n_pe++ == 0) std::fprintf(stderr, "[bc5] exp 0439 (tag pl439e): a fence timeout during the exit drain: no fault record (the drain ends the run)\\n");
		} else if (fr412::on()) fr412_record_and_exit(r.fault_addr, static_cast<uint32_t>(r.fault_status), r.timed_out, r.rc); // exp 0412 (tag fr412)''')
# 1b. a placement made after the flag reserves nothing (so only submits placed BEFORE the flag pass the gate)
rep('''		if (!hold) {
			g_pl_reserved[queue] = {pick, w};
			return pick;
		}''', '''		if (!hold) {
			if (!g_pl_exit.load()) g_pl_reserved[queue] = {pick, w}; // tag pl439e: none after the exit flag
			return pick;
		}''')
rep('''			{
				std::lock_guard lk(g_xq_mu);
				g_xq_reserved[queue] = {pick, w};
			}''', '''			if (!g_pl_exit.load()) { // tag pl439e: no reservation after the exit flag
				std::lock_guard lk(g_xq_mu);
				g_xq_reserved[queue] = {pick, w};
			}''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkpl439e: patched', U)
