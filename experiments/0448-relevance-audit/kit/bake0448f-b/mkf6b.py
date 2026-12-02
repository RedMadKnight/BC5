#!/usr/bin/env python3
# bake 0448f (b), after B2's first F run (the top's decisions of 12-02 08:05), on the unit after mkf7c.py (d4aef734):
# part 6 for real (tag cs448), 5a on top of it (tag ep448), part 3's ends (tag ex448b), the exit line in lean.
#
# cs448: the cycle of B2. The title thread waited for its flip; the flip's post sat in the title thread's completion queue
#   behind a compute job; that compute job waited on the GPU for a label a LATER dcb of the title writes. The dcb's own
#   host replay (which writes the flip label of a no-marks dcb) sat in the same queue. On the console the display side
#   completes a flip when the GPU's graphics pipe has reached its end-of-pipe marker, whatever the compute queues are
#   doing. So: with the ten-ring layout (p443_pinned and XQ_ACB: compute jobs keep their waits on the GPU, they need no
#   host order), a thread's completion queue is split in two, graphics and compute. A fence goes to the queue of its
#   job's ring; a post to the queue of the thread's last fence (a replay follows its own job); the EOP flip's post always
#   to the graphics queue (post_on(0)), behind the marker dcb, its replay and the decompress job only.
#   BC5_0448_CQ_ONE=1 is the stand-in (one queue) for the A/B; the stock path keeps one queue.
# ep448: 5a's unbounded wait is for a flip whose post is queued (g_ep448_queued: from the post to the presenter's copy),
#   and it ends at the exit flag. A flip requested whose post is not queued yet keeps 5a's bounded wait (as written).
# ex448b: part 3. (1) at the exit flag the served CPU waits end (above); (2) a submit that does not return within the
#   kernel's own lockup timeout after the flag (/sys/module/amdgpu/parameters/lockup_timeout, its first value; 10 s
#   default) is named (thread id and name) in a fault record (exit 86); (3) a job whose fence comes back with an error
#   (the kernel reset its ring: -ECANCELED, -ETIME, -ENODEV, -EIO) ends the run through the fault record, as a fence
#   timeout already did; (4) the exit line is printed in lean too (one line at the end of a run).
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'd4aef734', 'not the unit after mkf7c.py'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:100], s.count(a))
    s = s.replace(a, b)


# --- ep448: the queued count, beside g_ef_marked (namespace Direct, every build) ---
rep('''static std::atomic<int> g_ef_marked[64] = {};       // exp 0439 (tag ew2439): per buffer, flips whose marker is in the stream and not yet cleared
''', '''static std::atomic<int> g_ef_marked[64] = {};       // exp 0439 (tag ew2439): per buffer, flips whose marker is in the stream and not yet cleared
static std::atomic<int> g_ep448_queued[64] = {};    // exp 0448 (tag ep448): per buffer, deferred flips whose post is queued, until the presenter's copy
''')
rep('static void post(std::function<void(bool failed)> fn);\n',
    'static void post(std::function<void(bool failed)> fn);\nstatic void post_on(int cls, std::function<void(bool failed)> fn); // exp 0448 (tag cs448): 0 the graphics queue\n')
# --- cs448: the job's ring, the four queues, the routing ---
rep('	uint32_t                 slot = 0;\n', '	uint32_t                 slot = 0;\n	int                      cs448_ring = -1; // exp 0448 (tag cs448): the ring it went to\n')
rep('		it.job.ib         = ib;\n', '		it.job.ib         = ib;\n		it.job.cs448_ring = r.ring; // exp 0448 (tag cs448)\n')
rep('static Cq                    g_cqs[2];\n', '''static Cq                    g_cqs[4]; // exp 0448 (tag cs448): [source + 2 * class], class 0 graphics, 1 compute
static thread_local int      t_cq_class = 0; // exp 0448 (tag cs448): the class of this thread's last fence
// exp 0448 (tag cs448): the split completion queues: the ten-ring layout only (its compute jobs keep their waits on the GPU);
// BC5_0448_CQ_ONE=1, the stand-in one queue (off unless "1")
static bool cs448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_CQ_ONE");
		return !(e != nullptr && e[0] == '1' && e[1] == 0) && p443_pinned() && xq_acb_on();
	}();
	return v;
}
''')
rep('''			SoftCp::t_wait_bound_ns = index == 0 ? soft_wait_ns() : 0ull; // experiment 0343''',
    '''			SoftCp::t_wait_bound_ns = (index & 1) == 0 ? soft_wait_ns() : 0ull; // experiment 0343; exp 0448 (tag cs448): the game thread's queues''')
rep('''static void cq_push(CqItem&& it) {
	const int index = t_cq;
''', '''static void cq_push(CqItem&& it, int cls = -1) {
	int index = t_cq;
	if (cs448_on()) { // exp 0448 (tag cs448): a fence by its job's ring, a post by the class asked or this thread's last fence
		if (it.fence) t_cq_class = it.job.cs448_ring >= 0 && it.job.cs448_ring != bc5::direct::kGfxRing ? 1 : 0;
		index += 2 * (it.fence || cls < 0 ? t_cq_class : (cls != 0 ? 1 : 0));
	}
''')
rep('''static void post(std::function<void(bool failed)> fn) {
	if (!g_async) { // the job has been waited for at submission
		fn(false);
		return;
	}
	CqItem it;
	it.post = std::move(fn);
	cq_push(std::move(it));
}
''', '''static void post(std::function<void(bool failed)> fn) {
	if (!g_async) { // the job has been waited for at submission
		fn(false);
		return;
	}
	CqItem it;
	it.post = std::move(fn);
	cq_push(std::move(it));
}
static void post_on(int cls, std::function<void(bool failed)> fn) { // exp 0448 (tag cs448)
	if (!g_async) {
		fn(false);
		return;
	}
	CqItem it;
	it.post = std::move(fn);
	cq_push(std::move(it), cls);
}
''')
rep('static void post(std::function<void(bool failed)> fn) { fn(false); }\n',
    'static void post(std::function<void(bool failed)> fn) { fn(false); }\nstatic void post_on(int, std::function<void(bool failed)> fn) { fn(false); } // exp 0448 (tag cs448)\n')
# the EOP flip's post: the graphics queue; counted from the post to the presenter's copy
rep('''		Bc5Gc::Direct::post([handle, index, flip_mode, flip_arg](bool) {''',
    '''		if (index >= 0 && index < 64) Bc5Gc::Direct::g_ep448_queued[index]++; // exp 0448 (tag ep448)
		Bc5Gc::Direct::post_on(0, [handle, index, flip_mode, flip_arg](bool) { // exp 0448 (tag cs448): behind the graphics pipe only''')
rep('''							if (Bc5Gc::Direct::g_ef_marked[it.second].load() > 0) Bc5Gc::Direct::g_ef_marked[it.second]--; // exp 0439 (tag ew2439)''',
    '''							if (Bc5Gc::Direct::g_ef_marked[it.second].load() > 0) Bc5Gc::Direct::g_ef_marked[it.second]--; // exp 0439 (tag ew2439)
							if (Bc5Gc::Direct::g_ep448_queued[it.second].load() > 0) Bc5Gc::Direct::g_ep448_queued[it.second]--; // exp 0448 (tag ep448)''')
# --- ep448: 5a's three waits ---
rep('''								while (g_ef_marked[ew_idx].load() > 0 && (fl448_unbounded() || SoftCp::now_ns() - tw < 100'000'000ull)) // exp 0448 (tag fl448)''',
    '''								while (g_ef_marked[ew_idx].load() > 0 && ((fl448_unbounded() && g_ep448_queued[ew_idx].load() > 0 && !g_pl_exit.load()) || SoftCp::now_ns() - tw < 100'000'000ull)) // exp 0448 (tags fl448, ep448)''')
rep('''									while (g_flip_pending[idx].load() > 0 && g_ef_marked[idx].load() > 0 && !wait_satisfied(p, op == 0x93)) std::this_thread::sleep_for(std::chrono::microseconds(50));''',
    '''									while (g_flip_pending[idx].load() > 0 && g_ep448_queued[idx].load() > 0 && !g_pl_exit.load() && !wait_satisfied(p, op == 0x93)) std::this_thread::sleep_for(std::chrono::microseconds(50)); // tag ep448''')
rep('''							while (g_flip_pending[idx].load() > 0 && g_ef_marked[idx].load() > 0 && !wait_satisfied(p, is64)) std::this_thread::sleep_for(std::chrono::microseconds(50));''',
    '''							while (g_flip_pending[idx].load() > 0 && g_ep448_queued[idx].load() > 0 && !g_pl_exit.load() && !wait_satisfied(p, is64)) std::this_thread::sleep_for(std::chrono::microseconds(50)); // tag ep448''')
rep('// exp 0448 (tag fl448): a served flip-label wait for a flip whose marker is in the stream waits until the flip is done',
    '// exp 0448 (tag fl448): a served flip-label wait for a flip whose post is queued (tag ep448) waits until the flip is done')
# --- ex448b: who is inside a submit; the exit's bound is the kernel's own ---
rep('''struct Pl439Inflight { // tag pl439b
	~Pl439Inflight() { g_pl_inflight.fetch_sub(1); }
};
''', '''struct Pl439Inflight { // tag pl439b
	~Pl439Inflight() { g_pl_inflight.fetch_sub(1); }
};
[[noreturn]] static void fr412_record_and_exit(uint64_t fault, uint32_t status, bool timed_out, int rc); // exp 0412 (tag fr412), below
// exp 0448 (tag ex448b): the kernel's own bound on a GPU job (amdgpu's lockup_timeout, its first value; 10 s if unread)
static uint64_t ex448_lockup_ns() {
	uint64_t ms = 10000;
	if (FILE* f = std::fopen("/sys/module/amdgpu/parameters/lockup_timeout", "r"); f != nullptr) {
		char b[64] = {};
		if (std::fgets(b, sizeof b, f) != nullptr) {
			const unsigned long long v = std::strtoull(b, nullptr, 10);
			if (v >= 100 && v <= 600000) ms = v;
		}
		std::fclose(f);
	}
	return ms * 1'000'000ull;
}
''')
rep('static std::atomic<int> g_pl_inflight {0}; // exp 0439 (tag pl439b): submit_now calls between the gate and their return\n',
    'static std::atomic<int> g_pl_inflight {0}; // exp 0439 (tag pl439b): submit_now calls between the gate and their return\n'
    'static std::atomic<long> g_ex448_tid {0}; // exp 0448 (tag ex448b): the thread that entered a submit last\n')
rep('''	g_pl_inflight.fetch_add(1); // tag pl439b: counted before the flag is read (the guard below takes it off at the return)
''','''	g_pl_inflight.fetch_add(1); // tag pl439b: counted before the flag is read (the guard below takes it off at the return)
	g_ex448_tid.store(static_cast<long>(syscall(SYS_gettid))); // exp 0448 (tag ex448b)
''')
rep('''	while (g_pl_inflight.load() > 0) std::this_thread::sleep_for(std::chrono::microseconds(200)); // the submits past the gate end
''', '''	const uint64_t lockup = ex448_lockup_ns(); // exp 0448 (tag ex448b): served CPU waits end at the flag; a submit past the kernel's own bound is stuck
	while (g_pl_inflight.load() > 0) {
		if (SoftCp::now_ns() - t0 > lockup) {
			const long tid = g_ex448_tid.load();
			char       comm[32] = "?";
			if (FILE* f = std::fopen(("/proc/self/task/" + std::to_string(tid) + "/comm").c_str(), "r"); f != nullptr) {
				if (std::fgets(comm, sizeof comm, f) == nullptr) std::snprintf(comm, sizeof comm, "?");
				std::fclose(f);
			}
			for (char& c: comm) if (c == '\\n') c = 0;
			std::fprintf(stderr, "[bc5] exp 0448 (tag ex448b): exit: %d submit(s) did not return within %.1f s of the flag (the kernel's lockup timeout); the last to enter: thread %ld (%s): a stuck CPU thread, the fault record follows\\n",
			             g_pl_inflight.load(), static_cast<double>(lockup) / 1e9, tid, comm);
			std::fflush(stderr);
			fr412_record_and_exit(0, 0, true, -EDEADLK);
		}
		std::this_thread::sleep_for(std::chrono::microseconds(200)); // the submits past the gate end
	}
''')
# the exit line in lean (one line at the end of a run)
rep('''#ifndef BC5_LEAN // exp 0448 (tag ln448): a diagnostic, not in lean
	std::fprintf(stderr, "[bc5] exp 0448 (tag ex448): exit: %d submit(s) in progress at the flag''', '''	{ // exp 0448 (tag ex448b): in lean too
	std::fprintf(stderr, "[bc5] exp 0448 (tag ex448): exit: %d submit(s) in progress at the flag''')
a = s.index('	std::fprintf(stderr, "[bc5] exp 0448 (tag ex448): exit: %d submit(s) in progress at the flag')
b = s.index('#endif\n', a)
assert s[a:b].count('\n') == 3, s[a:b]
s = s[:b] + '}\n' + s[b + len('#endif\n'):]
# --- ex448b (3): a fence back with an error ends the run through the fault record ---
rep('''				if (g_dev) bc5_ranges_complete(j.ib, j.n, g_dev->sorted_mappings()); // experiment 0157
''', '''				if (g_dev && !r.ok && !r.timed_out && (r.rc == -ECANCELED || r.rc == -ETIME || r.rc == -ENODEV || r.rc == -EIO)) { // exp 0448 (tag ex448b)
					std::fprintf(stderr, "[bc5] exp 0448 (tag ex448b): %s job #%" PRIu64 " came back from the kernel with error %d (its ring was reset): the fault record follows\\n", j.kind, j.n, r.rc);
					std::fflush(stderr);
					fr412_record_and_exit(0, 0, false, r.rc);
				}
				if (g_dev) bc5_ranges_complete(j.ib, j.n, g_dev->sorted_mappings()); // experiment 0157
''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf6b:', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
