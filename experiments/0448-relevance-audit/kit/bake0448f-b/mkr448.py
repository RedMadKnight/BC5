#!/usr/bin/env python3
# bake 0448f (r), on (l): three changes, each with its own word.
#  r1 (tag pl448r1, the unit): pl439's done marks taken from the kernel's fences at every held placement, not only with
#     BC5_0448_PL_QUEUE=1. The done marks come from the completion-queue thread, which waits for its jobs in submission
#     order; with one completion queue for every ring (CQ_ONE, the default since (d)) a job standing on the GPU freezes the
#     marks of every later job. p448b (the first title, 08:23): the kernel had finished every compute job but one while
#     pl439's table still held the 57-dword acbs of rings 1-6 in flight, and queue 40's acb, which carries a wait and is
#     placed only on a ring with no other queue's job, stayed "reserved, not yet recorded". pl448r's reap marks done the
#     oldest unfinished job of a ring whose kernel fence has signalled, ring by ring, and only when a placement would hold.
#     It ran before only inside bake (f) together with pl448f2's queue hold (the third title broke there; (g) took both
#     out): this is the reap alone, the hold form stays out. BC5_0448_PL_REAP=0 (std::getenv: lean too) gives the old marks.
#  r3 (tag sr448, libAmpr.cpp): an APR file read that comes back short is read again up to 3 times; a read still short and
#     not at the end of the file returns KERNEL_ERROR_EIO instead of OK with stale bytes (AnyPS5 Apr.cpp _readFile treats a
#     short read as an error). za-SW1-082138: "SHORT read ... size 0xc0000 got 0x20000", then the title's own code faulted
#     on a null pointer. A short read that ends at the end of the file stays OK (the file holds no more). BC5_0448_SHORT_READ=0
#     (std::getenv: lean too) gives the old OK.
#  catcher (normal only): (a) the fault record's hang-helper call also dumps every emulator thread's name, wchan and kernel
#     stack (sudo -n, as the helper itself) at the end of quick.txt; (b) heads.txt prints for each reserved queue how long
#     ago it was placed (both builds keep the time; lean writes no heads).
# fz448 and mg448 ((l)) keep their own words (BC5_0448_FORCE_COVERED=1, BC5_0448_MERGE_BUSY=1 restore the old behaviour).
#   mkr448.py unit <bc5LleAgc.cpp 39fb0597> <out>
#   mkr448.py ampr <libAmpr.cpp, the tree's> <out>     (anchored; prints the md5 in and out)
import hashlib, sys

what, src, dst = sys.argv[1], sys.argv[2], sys.argv[3]
raw = open(src, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


if what == 'unit':
    assert hashlib.md5(raw).hexdigest()[:8] == '39fb0597', 'not the (l) unit 39fb0597'
    # r1
    rep('''static bool pl448_queue_on(); // tag pl448g
static bool pl439_pick_locked(int queue, int rings, bool w, int* pick_out) {
	const bool hold = pl439_pick_calc_locked(queue, rings, w, pick_out);
	if (!pl448_queue_on()) return hold; // tag pl448g: the kernel's view only with the queue hold
''', '''static bool pl448_queue_on(); // tag pl448g
static bool pl448_reap_on() { // exp 0448 (tag pl448r1): BC5_0448_PL_REAP (std::getenv: lean too; on unless "0")
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_PL_REAP");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
static bool pl439_pick_locked(int queue, int rings, bool w, int* pick_out) {
	const bool hold = pl439_pick_calc_locked(queue, rings, w, pick_out);
	if (!pl448_queue_on() && !pl448_reap_on()) return hold; // tag pl448g; pl448r1: the kernel's view whenever a placement would hold
''')
    # the catcher (b): the time a queue was placed
    rep('''static std::map<int, std::pair<int, bool>> g_pl_reserved;   // under g_pl_mu: queue -> (ring, carries) chosen, not yet recorded
''', '''static std::map<int, std::pair<int, bool>> g_pl_reserved;   // under g_pl_mu: queue -> (ring, carries) chosen, not yet recorded
static std::map<int, uint64_t>             g_pl_res_ns;     // under g_pl_mu: queue -> when it was placed (exp 0448, tag rs448)
''')
    rep('''	if (ring != bc5::direct::kGfxRing) { t_pl_w = false; g_pl_reserved.erase(queue); }
''', '''	if (ring != bc5::direct::kGfxRing) { t_pl_w = false; g_pl_reserved.erase(queue); g_pl_res_ns.erase(queue); }
''')
    rep('''			if (!g_pl_exit.load()) g_pl_reserved[queue] = {pick, wp}; // tag pl439e: none after the exit flag
''', '''			if (!g_pl_exit.load()) { g_pl_reserved[queue] = {pick, wp}; g_pl_res_ns[queue] = SoftCp::now_ns(); } // tag pl439e; rs448
''')
    rep('''		for (const auto& r: g_pl_reserved) res.push_back(r);
''', '''		for (const auto& r: g_pl_reserved) res.push_back(r);
		for (const auto& [q, t]: g_pl_res_ns) res_ns[q] = t; // exp 0448 (tag rs448)
''')
    rep('''	for (const auto& [q, rw]: res) std::fprintf(f, "reserved: queue %d -> ring %d%s (placed, not yet recorded)\\n", q, rw.first, rw.second ? ", carries a wait" : "");''',
        '''	for (const auto& [q, rw]: res) {
		const auto it = res_ns.find(q); // exp 0448 (tag rs448): how long ago it was placed
		std::fprintf(f, "reserved: queue %d -> ring %d%s (placed %.1f ms ago, not yet recorded)\\n", q, rw.first, rw.second ? ", carries a wait" : "",
		             it != res_ns.end() ? static_cast<double>(SoftCp::now_ns() - it->second) / 1e6 : -1.0);
	}''')
    # the heads writer's local copy needs a map beside res: insert its declaration after the first use's declaration
    i = s.index('		for (const auto& [q, t]: g_pl_res_ns) res_ns[q] = t; // exp 0448 (tag rs448)')
    j = s.rfind('std::vector<std::pair<int, std::pair<int, bool>>> res', 0, i)
    assert j > 0 and i - j < 600, 'the heads writer\'s res vector was not found just before its fill'
    k = s.index(';', j) + 1
    s = s[:k] + ' std::map<int, uint64_t> res_ns; // exp 0448 (tag rs448)' + s[k:]
    # the catcher (a): user-space stacks FIRST (eu-stack, 3 s), then the hang helper, then the kernel stacks, one file
    rep('''		const std::string cmd = "sudo -n /usr/local/bin/bc5-gpu-hang-quick > " + qk107_tmp + " 2>&1";
''', '''		// exp 0448 (tag th448b): first every thread's user-space stack, while the threads still stand where they waited
		// (sudo -n eu-stack, at most 3 s), then the hang helper, then the kernel side of every thread
		const std::string pid = std::to_string(getpid());
		std::string cmd = "echo '=== user stacks (exp 0448, tag th448b)' > " + qk107_tmp + "; sudo -n /usr/bin/timeout 3 /usr/bin/eu-stack -p " + pid + " >> " +
		                  qk107_tmp + " 2>&1; sudo -n /usr/local/bin/bc5-gpu-hang-quick >> " + qk107_tmp + " 2>&1";
		// exp 0448 (tag th448): then every thread of this process: its name, wchan and kernel stack (root reads the stack)
		cmd += "; echo '=== threads (exp 0448, tag th448)' >> " + qk107_tmp + "; sudo -n /usr/bin/sh -c 'for t in /proc/" + pid +
		       "/task/*; do echo \\"== tid ${t##*/} $(cat $t/comm) wchan $(cat $t/wchan)\\"; cat $t/stack; done' >> " + qk107_tmp + " 2>&1";
''')
    rep('''		if (qk439_run(cmd.c_str(), 4.0) < 0) qk107_tmp.clear();
''', '''		if (qk439_run(cmd.c_str(), 8.0) < 0) qk107_tmp.clear(); // exp 0448 (tag th448b): eu-stack's 3 s on top of the helper's
''')
    # (s) the in-flight cap (tag ic448): us-20261203-092429's user stacks: the title's DrawThread stood in submit_now's
    # unbounded wait at exp 0045's cap of 24 fences ("24 fences pending" in the record) while the jobs in flight waited on
    # the GPU for labels of work that thread would submit next. Submission slots grow on demand since exp 0432 (s432), so
    # the cap guards no fixed resource: 256 by default, and the wait at it is bounded (50 ms) so it can never hold the
    # submitting thread for good. BC5_0448_INFLIGHT_CAP=<n> (1-4096) sets the cap, BC5_0448_INFLIGHT_BOUND=0 makes the wait
    # unbounded again (with CAP=24: the old behaviour). std::getenv: lean too. Normal prints a line at powers of two of
    # the bound being reached.
    rep('''		static constexpr uint32_t max_in_flight = 24;
		const uint64_t t_cap = SoftCp::now_ns();
		if (g_cq_fences.load() >= max_in_flight) xw_mark("the 24-fence cap"); // exp 0439 (tag xw439)
		while (g_cq_fences.load() >= max_in_flight) std::this_thread::sleep_for(std::chrono::microseconds(50));
		xw_mark(nullptr);
''', '''		static const uint32_t max_in_flight = [] { // exp 0448 (tag ic448): was a constant 24
			const char* e = std::getenv("BC5_0448_INFLIGHT_CAP");
			const long  v = e != nullptr ? std::strtol(e, nullptr, 10) : 0;
			return static_cast<uint32_t>(v >= 1 && v <= 4096 ? v : 256);
		}();
		static const bool ic448_bounded = [] {
			const char* e = std::getenv("BC5_0448_INFLIGHT_BOUND");
			return !(e != nullptr && e[0] == '0' && e[1] == 0);
		}();
		const uint64_t t_cap = SoftCp::now_ns();
		if (g_cq_fences.load() >= max_in_flight) xw_mark("the in-flight cap"); // exp 0439 (tag xw439)
		while (g_cq_fences.load() >= max_in_flight && (!ic448_bounded || SoftCp::now_ns() - t_cap < 50'000'000ull))
			std::this_thread::sleep_for(std::chrono::microseconds(50));
		// exp 0448 (tag ic448): the backend's own limit, per ring: a ring's next slot must be free (else the submit gets
		// -EBUSY: "the host lets fewer jobs fly than there are slots"); the old global 24 kept every ring below its pool
		if (ic448_bounded) {
			if (g_ic_ring[ic448_idx(ring)].load() >= ic448_pool(ring)) xw_mark("a ring's slots");
			while (g_ic_ring[ic448_idx(ring)].load() >= ic448_pool(ring)) std::this_thread::sleep_for(std::chrono::microseconds(50));
		}
#ifndef BC5_LEAN // exp 0448 (tag ic448): a diagnostic line
		if (g_cq_fences.load() >= max_in_flight) {
			static std::atomic<uint64_t> n_ic {0};
			const uint64_t               k = ++n_ic;
			if ((k & (k - 1)) == 0) std::fprintf(stderr, "[bc5] exp 0448 (tag ic448): %" PRIu64 " submits went on after 50 ms at the in-flight cap of %u\\n", k, max_in_flight);
		}
#endif
		xw_mark(nullptr);
''')
    # (s) the per-ring counters of fences queued and not yet retired (both builds), the backend's pool sizes
    rep('''static std::atomic<uint32_t> g_cq_fences {0}, g_cq_items {0};
''', '''static std::atomic<uint32_t> g_cq_fences {0}, g_cq_items {0};
// exp 0448 (tag ic448): fences queued and not yet retired, per ring (0 the GFX ring, 1 + n compute ring n), and the
// backend's slot pool of each (direct.cpp Impl::kGfxSlots 32, kCompSlots 24: "24 slots for each of 8 compute rings")
static std::atomic<uint32_t> g_ic_ring[1 + bc5::direct::kComputeRings] = {};
static int      ic448_idx(int ring) { return ring >= 0 && ring < bc5::direct::kComputeRings ? 1 + ring : 0; }
static uint32_t ic448_pool(int ring) { return ring >= 0 && ring < bc5::direct::kComputeRings ? 24u : 32u; }
''')
    rep('''		if (it.fence) g_cq_fences++;
''', '''		if (it.fence) { g_cq_fences++; g_ic_ring[ic448_idx(it.job.cs448_ring)]++; } // exp 0448 (tag ic448)
''')
    rep('''			pl439_done(j.pl); // exp 0439 (tag pl439); exp 0448 (tag uf448): both builds
#ifndef BC5_LEAN // exp 0448 (tag ln448): a diagnostic, not in lean
			a109_fence(j.a109); // exp 0439 (tag a109)
#endif
			g_cq_fences--;
''', '''			pl439_done(j.pl); // exp 0439 (tag pl439); exp 0448 (tag uf448): both builds
#ifndef BC5_LEAN // exp 0448 (tag ln448): a diagnostic, not in lean
			a109_fence(j.a109); // exp 0439 (tag a109)
#endif
			g_cq_fences--;
			g_ic_ring[ic448_idx(j.cs448_ring)]--; // exp 0448 (tag ic448)
''')
elif what == 'ampr':
    print('in ', hashlib.md5(raw).hexdigest()[:8])
    rep('''		if (posix_mode == 2 && staged_bytes != 0) bc5::load_stat::count(bc5::load_stat::kAprFallback, staged_bytes); // the kernel refused the destination
		return OK;
	}
#endif
''', '''		if (posix_mode == 2 && staged_bytes != 0) bc5::load_stat::count(bc5::load_stat::kAprFallback, staged_bytes); // the kernel refused the destination
		// exp 0448 (tag sr448): BC5_0448_SHORT_READ (std::getenv: lean too; on unless "0"). read_to stops at the end of the file
		// or at a pread error; a short read is read again (3 times), and one still short and not at the end of the file is
		// an error (AnyPS5 Apr.cpp _readFile), never OK with stale bytes in the guest's buffer.
		static const bool sr448 = [] {
			const char* e = std::getenv("BC5_0448_SHORT_READ");
			return !(e != nullptr && e[0] == '0' && e[1] == 0);
		}();
		if (sr448 && *bytes_read != size) {
			for (int k = 0; k < 3 && *bytes_read != size; k++)
				if (bc5::apr_posix::read_to(host_path.c_str(), file_offset, size, reinterpret_cast<uint8_t*>(destination), posix_mode == 2, APR_HOST_READ_CHUNK_SIZE,
				                            bytes_read, &staged_bytes) != 0)
					break;
			struct stat sb {};
			const bool at_end = ::stat(host_path.c_str(), &sb) == 0 && static_cast<uint64_t>(sb.st_size) <= file_offset + *bytes_read;
			if (*bytes_read != size && !at_end) {
				std::fprintf(stderr, "[bc5] exp 0448 (tag sr448): APR read of %s +0x%llx: 0x%llx of 0x%llx bytes after 3 more tries, not at the end of the file: EIO\\n",
				             host_path.c_str(), static_cast<unsigned long long>(file_offset), static_cast<unsigned long long>(*bytes_read),
				             static_cast<unsigned long long>(size));
				return LibKernel::KERNEL_ERROR_EIO;
			}
		}
		return OK;
	}
#endif
''')
else:
    sys.exit('usage: mkr448.py unit|ampr <in> <out>')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
