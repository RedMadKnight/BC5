#!/usr/bin/env python3
# BC5 exp 0439 (tag ex113, 11-27): the exit drain's label writes also go through the GPU (both builds), and a drain that
# leaves jobs behind writes heads.txt (lean).
# Pinned series of 11-27, run h12 (priv112 lean, Performance, HOST_ONLY=1): the kit ended the run at its bound (SIGTERM);
# the exit drain (pl439) ran its full 5 s, made 391 ladder writes and left 4 jobs in flight ("[bc5] exp 0439 (tag pl439):
# exit drain: 2 submit(s) in progress at the flag, 0 after 0.003 s; 391 label writes (ladder, tag pl439d), 4 job(s) still
# in flight, 5.014 s"; a 2-s fence timeout during the drain, so no fault record, tag pl439e); the process exited with GPU
# jobs standing, the kernel's 10-s timeout reset comp_1.2.0 and comp_1.1.0, gfx_0.0.0's reset failed, the box rebooted.
# The ladder (pl439d) writes each waited label from the CPU. A CPU write under a GL2 line the GPU still holds is not seen
# by the GPU's pollers (rp107, LUpol1: a release landed in memory under a GL2 line holding the old value and every GPU
# poller read the cached value). Here the ladder's writes go to memory and the waits do not move.
# Fix: every ladder pass also submits its writes as one host job of WRITE_DATA packets (DST_SEL memory, WR_CONFIRM,
# ENGINE_SEL ME: the encoding of fl_write in this file, kFlWriteCtl) on a compute ring with no job in flight; the GPU's own
# write goes through GL2, which its pollers read. The job passes the exit gate (thread-local bypass), it is BC5's own.
# BC5_0439_EXIT_GPU_LADDER=0 turns the GPU writes off for one round. Lean: a drain that leaves jobs writes heads.txt into
# ~/bc5-data/captures/faults/exit-<time>-<pid>/ (pl439_heads, the fault record's reading).
# Usage: python3 mkex113.py <d2/new>
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag ex113)' not in s and 'tag pl439d' in s and 'tag pl439e' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:100], s.count(a))
    s = s.replace(a, b)


# the gate's bypass for BC5's own exit job
rep('''static void pl439_gate() { // at submit_now: nothing new goes once the exit drain has begun
	pl439_exit_arm();
	g_pl_inflight.fetch_add(1); // tag pl439b: counted before the flag is read (the guard below takes it off at the return)''',
    '''static thread_local bool t_ex113_bypass = false; // exp 0439 (tag ex113): the exit drain's own GPU ladder job passes the gate
static void pl439_gate() { // at submit_now: nothing new goes once the exit drain has begun
	pl439_exit_arm();
	g_pl_inflight.fetch_add(1); // tag pl439b: counted before the flag is read (the guard below takes it off at the return)
	if (t_ex113_bypass) return; // tag ex113''')
# the GPU ladder
rep('''// one pass over the jobs' buffers; returns the label writes made; *labels: labels with a value still needed
static size_t pl439d_ladder(''', '''// exp 0439 (tag ex113): the ladder's writes through the GPU (see mkex113.py)
struct Chain;
static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain);
static int  ex113_free_ring();
static bool ex113_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_EXIT_GPU_LADDER");
		const bool  o = !(e != nullptr && e[0] == '0' && e[1] == 0);
		if (!o) std::fprintf(stderr, "[bc5] exp 0439 (tag ex113): BC5_0439_EXIT_GPU_LADDER=0: the exit drain's label writes from the CPU only\\n");
		return o;
	}();
	return v;
}
static std::atomic<uint64_t> g_ex113_jobs {0}, g_ex113_writes {0};
// one pass over the jobs' buffers; returns the label writes made; *labels: labels with a value still needed
static size_t pl439d_ladder(''')
rep('''		const uint64_t cpu = e.first.cpu, mask = e.first.mask;
		if (e.first.is64) {
			volatile uint64_t* a = reinterpret_cast<volatile uint64_t*>(cpu);
			*a                   = (*a & ~mask) | (v & mask);
		} else {
			volatile uint32_t* a = reinterpret_cast<volatile uint32_t*>(cpu);
			*a                   = static_cast<uint32_t>((*a & ~mask) | (v & mask));
		}''', '''		const uint64_t cpu = e.first.cpu, mask = e.first.mask;
		if (e.first.is64) {
			volatile uint64_t* a = reinterpret_cast<volatile uint64_t*>(cpu);
			*a                   = (*a & ~mask) | (v & mask);
			gw.insert(gw.end(), {0xC0043700u, (5u << 8u) | (1u << 20u), static_cast<uint32_t>(label) & ~3u, static_cast<uint32_t>(label >> 32u) & 0xffffu,
			                     static_cast<uint32_t>(*a), static_cast<uint32_t>(*a >> 32u)}); // tag ex113: PKT3(WRITE_DATA, 4), memory, confirmed, ME
		} else {
			volatile uint32_t* a = reinterpret_cast<volatile uint32_t*>(cpu);
			*a                   = static_cast<uint32_t>((*a & ~mask) | (v & mask));
			gw.insert(gw.end(), {0xC0033700u, (5u << 8u) | (1u << 20u), static_cast<uint32_t>(label) & ~3u, static_cast<uint32_t>(label >> 32u) & 0xffffu,
			                     static_cast<uint32_t>(*a)}); // tag ex113: PKT3(WRITE_DATA, 3)
		}''')
rep('''	*labels = need.size();
	const uint64_t now = SoftCp::now_ns();
	size_t         w   = 0;''', '''	*labels = need.size();
	const uint64_t now = SoftCp::now_ns();
	size_t         w   = 0;
	static std::vector<uint32_t> gw; // tag ex113: this pass's writes as a GPU job (kept until the next pass: the job may still read it)
	gw.clear();''')
rep('''		L.last    = v;
		L.t_last  = now;
		L.written = true;
		w++;
	}
	return w;
}''', '''		L.last    = v;
		L.t_last  = now;
		L.written = true;
		w++;
	}
	if (!gw.empty() && ex113_on() && g_dev) { // tag ex113
		const int r = ex113_free_ring();
		if (r >= 0) {
			t_ex113_bypass = true;
			submit_now(gw.data(), static_cast<uint32_t>(gw.size()), "ex113", r, nullptr);
			t_ex113_bypass = false;
			g_ex113_jobs++;
			g_ex113_writes += w;
		}
	}
	return w;
}''')
# the free ring: lean from the job record; normal the last ring
rep('''	return id;
}
static bool pl439e_placed(int queue) { // tag pl439e''', '''	return id;
}
static int ex113_free_ring() { // exp 0439 (tag ex113): a compute ring with no job in flight, from the last
	const int n = p443_pinned() ? bc5::direct::kComputeRings : bc5::direct::kStockComputeRings;
	std::lock_guard lk(g_pl_mu);
	for (int r = n - 1; r >= 0; r--) {
		bool busy = false;
		for (const Pl439Job& j: g_pl_jobs)
			if (j.id != 0 && !j.done && j.ring == r) { busy = true; break; }
		if (!busy) return r;
	}
	return -1;
}
static bool pl439e_placed(int queue) { // tag pl439e''')
rep('''static void pl439_drain_rr(size_t* released, size_t* left); // normal: on rr439's job record, defined after xw_release
#endif''', '''static void pl439_drain_rr(size_t* released, size_t* left); // normal: on rr439's job record, defined after xw_release
static int ex113_free_ring() { return p443_pinned() ? bc5::direct::kComputeRings - 1 : bc5::direct::kStockComputeRings - 1; } // exp 0439 (tag ex113): normal: the last ring
#endif''')
# the drain's line names the GPU writes; lean: heads.txt when jobs are left
rep('''	pl439_drain_jobs(&released, &left);
#else''', '''	pl439_drain_jobs(&released, &left);
	if (left != 0) { // exp 0439 (tag ex113): the jobs the drain could not release, read as the fault record reads them
		const char* home = std::getenv("HOME");
		if (home != nullptr) {
			char d[256];
			const std::time_t tt = std::time(nullptr);
			std::tm           tmv {};
			localtime_r(&tt, &tmv);
			std::snprintf(d, sizeof d, "%s/bc5-data/captures/faults/exit-%04d%02d%02d-%02d%02d%02d-%d", home, tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday, tmv.tm_hour, tmv.tm_min, tmv.tm_sec, static_cast<int>(getpid()));
			if (mkdir(d, 0700) == 0) {
				pl439_heads(std::string(d) + "/heads.txt");
				std::fprintf(stderr, "[bc5] exp 0439 (tag ex113): the exit drain left %zu job(s): %s/heads.txt\\n", left, d);
			}
		}
	}
#else''')
rep('''%zu job(s) still in flight, %.3f s\\n"''', '''%zu job(s) still in flight, %.3f s; GPU ladder (tag ex113): %" PRIu64 " job(s), %" PRIu64 " writes\\n"''')
rep('''static_cast<double>(SoftCp::now_ns() - t0) / 1e9); // tag pl439b: the submits counted first''',
    '''static_cast<double>(SoftCp::now_ns() - t0) / 1e9, g_ex113_jobs.load(), g_ex113_writes.load()); // tag pl439b: the submits counted first''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkex113: patched', U)
