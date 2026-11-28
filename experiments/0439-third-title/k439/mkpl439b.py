#!/usr/bin/env python3
# BC5 exp 0439 (tag pl439b, 11-27, the top session's priv102): the exit drain's hole.
# LUp2 (priv101 lean, 0008 at 3, boot 09:00:46): the bound's SIGTERM ran the drain, which found 0 jobs in flight at 0.000 s
# and ended the process (exit 143); the kernel then timed out comp_1.1.0 (seq 26133) 10 s later while the device closed.
# A compute job had passed the gate (pl439_gate at submit_now's start) before the exit flag was set and was submitted to
# the kernel, but not yet in the job record (pl439_submit runs after the kernel submit returns), when the drain looked.
# Fix: submit_now counts itself in flight from the gate to its return (an RAII guard; the count goes up BEFORE the exit
# flag is read, so a submit either sees the flag and blocks, or is counted); the drain sets the flag, waits (bounded 3 s)
# until no submit_now is in flight, and only then drains the record and waits for the fences. The line gains the count
# found in flight at the flag and the time waited for it.
# Usage: python3 mkpl439b.py <d2/new>   (after mkpl439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag pl439b)' not in s and '(tag pl439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


rep('''static void pl439_gate() { // at submit_now: nothing new goes once the exit drain has begun
	pl439_exit_arm();
	if (g_pl_exit.load())
		for (;;) std::this_thread::sleep_for(std::chrono::seconds(1));
}''', '''static std::atomic<int> g_pl_inflight {0}; // exp 0439 (tag pl439b): submit_now calls between the gate and their return
static void pl439_gate() { // at submit_now: nothing new goes once the exit drain has begun
	pl439_exit_arm();
	g_pl_inflight.fetch_add(1); // tag pl439b: counted before the flag is read (the guard below takes it off at the return)
	if (g_pl_exit.load()) {
		g_pl_inflight.fetch_sub(1);
		for (;;) std::this_thread::sleep_for(std::chrono::seconds(1));
	}
}
struct Pl439Inflight { // tag pl439b
	~Pl439Inflight() { g_pl_inflight.fetch_sub(1); }
};''')
rep('''	pl439_gate(); // exp 0439 (tag pl439): the exit drain's block, and its arming at the first pinned submit
''', '''	pl439_gate(); // exp 0439 (tag pl439): the exit drain's block, and its arming at the first pinned submit
	const Pl439Inflight pl439_inflight_; // exp 0439 (tag pl439b): in flight until this submit returns (its kernel submit and its record)
''')
rep('''	g_pl_exit.store(true);
	const uint64_t t0       = SoftCp::now_ns();
	size_t         released = 0, left = 0;''', '''	g_pl_exit.store(true);
	const uint64_t t0       = SoftCp::now_ns();
	size_t         released = 0, left = 0;
	const int      sub0     = g_pl_inflight.load(); // tag pl439b: submits past the gate when the flag went up
	while (g_pl_inflight.load() > 0 && SoftCp::now_ns() - t0 < 3'000'000'000ull) std::this_thread::sleep_for(std::chrono::microseconds(200));
	const uint64_t t_sub    = SoftCp::now_ns() - t0;
	const int      sub_left = g_pl_inflight.load();''')
rep('''	std::fprintf(stderr, "[bc5] exp 0439 (tag pl439): exit drain: %zu waits released, %zu job(s) still in flight, %.3f s\\n", released, left, static_cast<double>(SoftCp::now_ns() - t0) / 1e9);''',
    '''	std::fprintf(stderr, "[bc5] exp 0439 (tag pl439): exit drain: %d submit(s) in progress at the flag, %d after %.3f s; %zu waits released, %zu job(s) still in flight, %.3f s\\n", sub0, sub_left,
	             static_cast<double>(t_sub) / 1e9, released, left, static_cast<double>(SoftCp::now_ns() - t0) / 1e9); // tag pl439b: the submits counted first''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkpl439b: patched', U)
