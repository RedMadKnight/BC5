#!/usr/bin/env python3
# bake 0448f kitRx (tag ex448f), on kitRw's unit ddff9b6c: the second title's exit fault (record 20261203-225037, kitRv
# with REL_L2=0; the same exit code as in (k)).
# What happened: at SIGTERM the title had just handed over a dcb (#120876, 237.762 s) that waits on the GPU at +21970 for
# 0x12004b6038 == 0 (64 bits), and the acb that zeroes it (its guest queue's next entries) 2 ms later. The exit drain
# set the gate (g_pl_exit) between the two: every submit_now after it blocks for good (pl439_gate), so bc5-ring never
# handed the acb to the kernel and the dcb stood. The teardown (ex448c) then released one "ring head" with a 5-dword
# job, a 32-bit WRITE_DATA: not the dcb's 64-bit wait. Its heads come from pl439's job table, whose done marks lag
# (the completion queues mark in submission order; pl448r1 reaps only compute rings, only when a placement would hold),
# so the oldest "live" job of a ring can be one the GPU has finished, and its first wait that reads unmet now (its
# label armed again by the title) is not where any queue stands. That job never reached the hardware either (every
# compute ring signalled == emitted), and the dcb's fence timed out: the fault record.
# On the console the process's end stops its queues where they are; what the title had handed over before runs on.
# Two changes, each with its own word (std::getenv, lean too; on unless "0"):
# - BC5_0448_EXIT_QUEUED: what each guest compute queue held when bc5-ring first sees the flag (its doorbell value then)
#   is still taken and passes the gate; nothing written into a queue after that is taken. The dcbs the game thread hands
#   over after the flag stay at the gate, as before.
# - BC5_0448_EXIT_REAP: before the teardown looks for ring heads, every job whose kernel fence has signalled is marked
#   done (every ring, the GFX ring too), so a head is a job the GPU really holds.
# Normal only: one line at the end of the drain with the submissions that passed the gate by EXIT_QUEUED and the jobs
# EXIT_REAP marked done.
#   mkr448x.py <bc5LleAgc.cpp ddff9b6c> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'ddff9b6c', 'not the kitRw unit ddff9b6c'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


# declarations, before bc5-ring's code
rep('''static bool pl448_one_ib();                                             // exp 0448 (tag pl448f): bc5-ring decides the placement
''', '''static bool pl448_one_ib();                                             // exp 0448 (tag pl448f): bc5-ring decides the placement
static bool ex448f_queued_on();                                         // exp 0448 (tag ex448f): BC5_0448_EXIT_QUEUED
static bool ex448f_exit_now();                                          // exp 0448 (tag ex448f): the exit drain's flag is set
static thread_local bool t_ex448f_pass = false;                         // exp 0448 (tag ex448f): bc5-ring takes what was queued before the flag
''')
# bc5-ring: each queue's doorbell frozen at the flag
rep('''		uint64_t pl_since        = 0; // exp 0448 (tag pl448e): since when this queue's next acb is held by its placement
	};
''', '''		uint64_t pl_since        = 0; // exp 0448 (tag pl448e): since when this queue's next acb is held by its placement
		bool     ex_frozen       = false; // exp 0448 (tag ex448f): the doorbell value taken when bc5-ring first saw the exit flag
		uint64_t ex_w            = 0;
	};
''')
rep('''			const uint64_t wraw = page[q.d == 0 ? 0 : q.d - 1];
''', '''			uint64_t wraw = page[q.d == 0 ? 0 : q.d - 1];
			if (Direct::ex448f_queued_on() && Direct::ex448f_exit_now()) { // exp 0448 (tag ex448f): what was queued before the flag still goes
				if (!s.ex_frozen) { s.ex_frozen = true; s.ex_w = wraw; }
				wraw                   = s.ex_w;
				Direct::t_ex448f_pass  = true;
			}
''')
# the words, the flag's reader, the reap; after g_pl_exit's definition
rep('''static std::atomic<bool> g_pl_exit {false};
''', '''static std::atomic<bool> g_pl_exit {false};
// exp 0448 (tag ex448f): see mkr448x.py. BC5_0448_EXIT_QUEUED, BC5_0448_EXIT_REAP (std::getenv: lean too; on unless "0").
static bool ex448f_word(const char* word) {
	const char* e = std::getenv(word);
	return !(e != nullptr && e[0] == '0' && e[1] == 0);
}
static bool ex448f_queued_on() {
	static const bool v = ex448f_word("BC5_0448_EXIT_QUEUED");
	return v;
}
static bool ex448f_reap_on() {
	static const bool v = ex448f_word("BC5_0448_EXIT_REAP");
	return v;
}
static bool ex448f_exit_now() { return g_pl_exit.load(); }
static std::atomic<uint64_t> g_ex448f_passed {0}, g_ex448f_reaped {0};
''')
# the gate
rep('''	if (t_ex113_bypass) return; // tag ex113
''', '''	if (t_ex113_bypass) return; // tag ex113
	if (t_ex448f_pass) { // exp 0448 (tag ex448f): bc5-ring's work, queued by the title before the flag
		g_ex448f_passed++;
		return;
	}
''')
# the teardown: reap by the kernel's fences before the heads are picked
rep('''	for (;;) {
		std::vector<Pl439Job> live;
		{
			std::lock_guard lk(g_pl_mu);
			for (const Pl439Job& j: g_pl_jobs)
				if (j.id != 0 && !j.done) live.push_back(j);
		}
		if (live.empty()) break;
		bool                                        blocked = !ex448c_host_work();
''', '''	for (;;) {
		std::vector<Pl439Job> live;
		{
			std::lock_guard lk(g_pl_mu);
			if (ex448f_reap_on() && g_dev) // exp 0448 (tag ex448f): a job the kernel has finished is done, on every ring
				for (Pl439Job& j: g_pl_jobs)
					if (j.id != 0 && !j.done && j.kseq != 0 && g_dev->fence_signaled(j.ring, j.kseq)) {
						j.done = true;
						std::vector<uint32_t>().swap(j.ibc);
						g_ex448f_reaped++;
					}
			for (const Pl439Job& j: g_pl_jobs)
				if (j.id != 0 && !j.done) live.push_back(j);
		}
		if (live.empty()) break;
		bool                                        blocked = !ex448c_host_work();
''')
rep('''	             "teardown (tag ex448c: the stand-in for the OS ending the process's queues)\\n", sub0, static_cast<double>(t_sub) / 1e9, static_cast<double>(SoftCp::now_ns() - t0) / 1e9,
	             g_ex448c_released.load());
''', '''	             "teardown (tag ex448c: the stand-in for the OS ending the process's queues)\\n", sub0, static_cast<double>(t_sub) / 1e9, static_cast<double>(SoftCp::now_ns() - t0) / 1e9,
	             g_ex448c_released.load());
	std::fprintf(stderr, "[bc5] exp 0448 (tag ex448f): exit: %" PRIu64 " submission(s) queued before the flag passed the gate (EXIT_QUEUED %d); %" PRIu64 " job(s) marked done by their kernel fence (EXIT_REAP %d)\\n",
	             g_ex448f_passed.load(), ex448f_queued_on() ? 1 : 0, g_ex448f_reaped.load(), ex448f_reap_on() ? 1 : 0);
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
