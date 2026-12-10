#!/usr/bin/env python3
# exp 0454 eo454 (2026-12-09, F950), version 3: the exit as the console's process ends, on bake 0454's unit
# src/libs/bc5LleAgc.cpp (9038a1ee), or on d6's (4c991cb5): the anchors are outside d6's places, so both apply. Exact
# replacements, each must match once, or nothing is written.
# Word BC5_0454_EXIT_ORDER: off unless "1" (lean too). With it, at the exit flag (SIGTERM, SIGINT, exit, quick_exit):
#   1. nothing more reaches the kernel from the title's side: new submits stop (the gate), and work still in our host
#      queues is dropped, not submitted (no tag ex448f pass of bc5-ring's queue, no tag pl439e pass of a placed acb), as
#      the kernel drops a context's jobs not yet on a ring when the context goes (drm_sched_entity_fini). Ja1 and N2
#      (records 20261209-101732, quick-35370): with those passes, bc5-ring put 3 compute jobs on comp_1.1/1.2/1.3 at the
#      flag whose waits nothing wrote any more, and the kernel reset the three rings 10 s later.
#   2. jobs already on a ring run to their end. A ring head standing at a wait nothing will write is released as the OS
#      would end the queue: tag ex448c's label write through a GPU job of its own (ex113's form, a free ring), because
#      amdgpu cannot take a job off a kernel compute ring that sits in WAIT_REG_MEM except by its timeout and a ring
#      reset (the drm scheduler's timeout handler; freeing the context does not cancel a job already on the ring), and a
#      CPU write alone is not seen by the poller (exp 0439, priv113, rp107).
#   3. the drain waits for every job's kernel fence, then every ring's last job, up to its bound (the kernel's lockup
#      timeout less 1 s from the flag); no wait for bc5-ring passes (it submits nothing after the flag). A job still out
#      at the bound is a fault: the normal build writes the drain's heads file first (heads-eo454-<pid>.txt beside the
#      fault records, the record's own heads.txt comes after the slow probe, which SIGKILL cut off in N2), then the record.
#   4. one timer after the flag: a completion wait whose 2-s fence wait ran out after the flag polls the job's kernel
#      fence (no wedge) up to the drain's bound; a job done by then is not a fault (J1, record 20261209-094204).
#   5. then _Exit: the kernel frees the contexts and the memory.
# Version 1 (89cadfc1): 1 + no release: J1 (a head with no writer). Version 2 (db7ede6a): passes kept, no release: Ja1,
# N2 (bc5-ring's passes after the flag stood). Version 3 (ceb4cf44): 1 of version 1 with the release of 2 kept: Nc1.
# Version 4: the release itself (Nc1, record 20261209-111756). ex448c's walker released 47 waits in ~35 ms, each pass's
# WRITE_DATA job on ring 7 (ex113_free_ring); their fences sit in the one completion queue (BC5_0448_CQ_ONE unset)
# behind the stuck heads' own fences, so ring 7's 24 host slots never came back, the 25th release blocked in submit_now's
# ic448 slot wait, the drain never reached its bound (no eo454 line, no heads file) and the kernel's 10 s came first; the
# waits released on the CPU after that were never written on the GPU. Version 4, with the word:
#   6. a release waits in a pending buffer for a compute ring with no job of the record in flight AND a free host slot
#      (never ring 7 only, never a blocking slot wait): the drain never blocks, so its bound always comes;
#   7. one release job at a time: the next walk only after its kernel fence and 5 ms, so the walker follows the head on
#      the GPU instead of running through all its waits on the CPU view;
#   8. a >= or > release never writes a label below a value this drain already wrote it to (no step-back by the drain);
#   9. no release once the device is wedged (a 2-s completion wait that ran out); the bound then gives the record;
#  10. normal build: the first 64 releases are printed (time after the flag, label, fn, ref, CPU view, value written).
# usage: mkeo454.py <bc5LleAgc.cpp of bake 0454 or d6> [--check]
import hashlib
import sys

path = sys.argv[1]
check = "--check" in sys.argv[2:]
src = open(path, "rb").read().decode("utf-8")
md5 = hashlib.md5(src.encode("utf-8")).hexdigest()[:8]
if md5 not in ("9038a1ee", "4c991cb5"):
    sys.exit("mkeo454: unit md5 %s, not 9038a1ee (bake 0454) or 4c991cb5 (d6)" % md5)

R = []

# 1. the word, the flag's time and the drain's bound, after ex448h's word
R.append(("""static bool ex448h_on() {
	static const bool v = ex448f_word("BC5_0448_EXIT_QUEUED_DRAIN");
	return v;
}
""", """static bool ex448h_on() {
	static const bool v = ex448f_word("BC5_0448_EXIT_QUEUED_DRAIN");
	return v;
}
// exp 0454 (tag eo454): see mkeo454.py (version 4). BC5_0454_EXIT_ORDER=1 (off unless "1", lean too): at the exit flag
// nothing more reaches the kernel (our host queues' work is dropped), the jobs on the rings finish or their standing
// heads are released (tag ex448c), all within the drain's bound; a job still out then is a fault
static bool eo454_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0454_EXIT_ORDER");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
static std::atomic<uint64_t> g_eo454_flag_ns {0}; // tag eo454: when the exit drain raised the flag (0: not yet)
static uint64_t              ex448_lockup_ns();    // exp 0448 (tag ex448b), below
static uint64_t eo454_bound_ns() { // tag eo454: the drain's bound from the flag: the kernel's lockup timeout less 1 s
	const uint64_t l = ex448_lockup_ns();
	return l > 1'000'000'000ull ? l - 1'000'000'000ull : l;
}
static bool eo454_ring_room(int ring); // tag eo454 (v4): with the completion queues' slot counts, below
"""))

# 1b. the gate: after the flag our host queues' work is dropped (no pass), as the kernel drops a context's unscheduled jobs
R.append(("""	if (t_ex448f_pass) { // exp 0448 (tag ex448f): bc5-ring's work, queued by the title before the flag
		g_ex448f_passed++;
		return;
	}
	if (g_pl_exit.load() && pl439e_placed(t_queue_idx)) return; // tag pl439e: placed before the flag: its releases are waited for
""", """	if (t_ex448f_pass && !(eo454_on() && g_pl_exit.load())) { // exp 0448 (tag ex448f): bc5-ring's work, queued by the title before the flag; tag eo454: dropped after the flag
		g_ex448f_passed++;
		return;
	}
	if (g_pl_exit.load() && !eo454_on() && pl439e_placed(t_queue_idx)) return; // tag pl439e: placed before the flag: its releases are waited for; tag eo454: dropped
"""))

# 1c. no wait for bc5-ring's passes: it submits nothing after the flag
R.append(("""			if (!ex448h_on() || h_pass0 == 0 || p - h_pass >= 2) break;
""", """			if (eo454_on() || !ex448h_on() || h_pass0 == 0 || p - h_pass >= 2) break; // tag eo454: bc5-ring submits nothing after the flag
"""))

# 2. the flag's time
R.append(("""	g_pl_exit.store(true); // the gate: no new submit from here
	const uint64_t t0   = SoftCp::now_ns();
""", """	g_pl_exit.store(true); // the gate: no new submit from here
	const uint64_t t0   = SoftCp::now_ns();
	g_eo454_flag_ns.store(t0); // exp 0454 (tag eo454)
"""))

# 3. the drain's bound, at the top of each pass: a job still out is a fault record
R.append(("""	static std::deque<std::vector<uint32_t>>               keep; // the host GPU jobs' buffers, until the process ends
	for (;;) {
		std::vector<Pl439Job> live;
""", """	static std::deque<std::vector<uint32_t>>               keep; // the host GPU jobs' buffers, until the process ends
	for (;;) {
		std::vector<Pl439Job> live;
		if (eo454_on() && SoftCp::now_ns() - t0 > eo454_bound_ns()) { // exp 0454 (tag eo454): issued work did not finish
#ifndef BC5_LEAN // exp 0454 (tag eo454): a diagnostic, not in lean
			size_t left = 0;
			{
				std::lock_guard lk(g_pl_mu);
				for (const Pl439Job& j: g_pl_jobs)
					if (j.id != 0 && !j.done) left++;
			}
			std::fprintf(stderr, "[bc5] exp 0454 (tag eo454): exit in order: %zu job(s) of the record still out %.3f s after the flag (the drain's bound): the fault record follows\\n", left,
			             static_cast<double>(SoftCp::now_ns() - t0) / 1e9);
			if (const char* home = std::getenv("HOME"); home != nullptr) { // tag eo454: the heads first, before the record's slow probe
				const std::string hp = std::string(home) + "/bc5-data/captures/faults/heads-eo454-" + std::to_string(static_cast<int>(getpid())) + ".txt";
				pl439_heads(hp);
				std::fprintf(stderr, "[bc5] exp 0454 (tag eo454): the heads at the bound: %s\\n", hp.c_str());
			}
#endif
			std::fflush(stderr);
			fr412_record_and_exit(0, 0, true, -ETIMEDOUT);
		}
"""))

# 5. after the jobs: every ring's last job, within the same bound; then a line (normal only)
R.append(("""		std::this_thread::sleep_for(std::chrono::milliseconds(1));
	}
#ifndef BC5_LEAN // exp 0448 (tag ln448b): a diagnostic, not in lean
	{ // exp 0448 (tag ex448b): in lean too
""", """		eo454_flush(t0, keep); // exp 0454 (tag eo454, v4): the pending release, when a ring has room
		std::this_thread::sleep_for(std::chrono::milliseconds(1));
	}
	if (eo454_on() && g_dev) { // exp 0454 (tag eo454): every ring's last job (also those the job record does not hold)
		bool idle = false;
		while (!(idle = g_dev->wait_idle(1'000'000ull)) && SoftCp::now_ns() - t0 <= eo454_bound_ns()) std::this_thread::sleep_for(std::chrono::milliseconds(1));
#ifndef BC5_LEAN // exp 0454 (tag eo454): a diagnostic, not in lean
		std::fprintf(stderr, "[bc5] exp 0454 (tag eo454): exit in order: %.3f s after the flag; rings idle: %s\\n", static_cast<double>(SoftCp::now_ns() - t0) / 1e9,
		             idle ? "yes" : "no: the fault record follows");
#endif
		if (!idle) {
			std::fflush(stderr);
			fr412_record_and_exit(0, 0, true, -ETIMEDOUT);
		}
	}
#ifndef BC5_LEAN // exp 0448 (tag ln448b): a diagnostic, not in lean
	{ // exp 0448 (tag ex448b): in lean too
"""))

# 6. one timer after the flag: the completion wait follows the drain's bound
R.append(("""				if (r.timed_out || (!r.ok && r.rc != 0)) g_fp448_fault.store(true); // exp 0448 (tag fp448): the presenter waits from here
""", """				if (g_dev && r.timed_out && eo454_on() && g_pl_exit.load()) { // exp 0454 (tag eo454): after the flag the drain's bound decides
					const uint64_t fl = g_eo454_flag_ns.load(); // until 1 s past the drain's bound: the drain's heads and record come first
					while (!g_dev->fence_signaled(r.ring, j.seq) && fl != 0 && SoftCp::now_ns() - fl < eo454_bound_ns() + 1'000'000'000ull) std::this_thread::sleep_for(std::chrono::milliseconds(1));
					if (g_dev->fence_signaled(r.ring, j.seq)) {
						r.timed_out = false;
						r.ok        = true;
						r.rc        = 0;
					}
				}
				if (r.timed_out || (!r.ok && r.rc != 0)) g_fp448_fault.store(true); // exp 0448 (tag fp448): the presenter waits from here
"""))

# 7. (v4) a compute ring's host slots: free when its unretired fences are fewer than its pool
R.append(("""static uint32_t ic448_pool(int ring) { return ring >= 0 && ring < bc5::direct::kComputeRings ? 24u : 32u; }
""", """static uint32_t ic448_pool(int ring) { return ring >= 0 && ring < bc5::direct::kComputeRings ? 24u : 32u; }
static bool     eo454_ring_room(int ring) { return g_ic_ring[ic448_idx(ring)].load() < ic448_pool(ring); } // exp 0454 (tag eo454, v4)
"""))

# 8. (v4) the release's ring, value and pacing, before the drain
R.append(("""static void pl439_exit_drain() {
""", """// exp 0454 (tag eo454, v4): the exit's releases (see mkeo454.py, version 4, points 6-10)
static int eo454_release_ring() { // a compute ring with no job of the record in flight and a free host slot, from the last; -1: none now
	const int n = p443_pinned() ? bc5::direct::kComputeRings : bc5::direct::kStockComputeRings;
	std::lock_guard lk(g_pl_mu);
	for (int r = n - 1; r >= 0; r--) {
		if (!eo454_ring_room(r)) continue;
		bool busy = false;
		for (const Pl439Job& j: g_pl_jobs)
			if (j.id != 0 && !j.done && j.ring == r) {
				busy = true;
				break;
			}
		if (!busy) return r;
	}
	return -1;
}
static uint64_t eo454_value(const Pl439Wait& w, uint64_t v) { // the value a release writes; >= and >: never below what this drain wrote
	if (!eo454_on()) return v;
	if (w.fn == 5 || w.fn == 6) {
		static std::map<uint64_t, uint64_t> top; // the drain's thread only
		uint64_t&                           t = top[w.label];
		if (t > v) {
			v = t;
			if (w.is64) *reinterpret_cast<volatile uint64_t*>(w.cpu) = v;
			else *reinterpret_cast<volatile uint32_t*>(w.cpu) = static_cast<uint32_t>(v);
		}
		t = v;
	}
#ifndef BC5_LEAN // exp 0454 (tag eo454): a diagnostic, not in lean
	static unsigned nl = 0;
	if (nl++ < 64) {
		const uint64_t fl = g_eo454_flag_ns.load();
		std::fprintf(stderr, "[bc5] exp 0454 (tag eo454): release %u at %.3f s after the flag: wait fn %u on 0x%" PRIx64 " ref 0x%" PRIx64 ", CPU view 0x%" PRIx64 ", written 0x%" PRIx64 "\\n", nl,
		             fl != 0 ? static_cast<double>(SoftCp::now_ns() - fl) / 1e9 : 0.0, w.fn, w.label, w.ref, w.cur, v);
	}
#endif
	return v;
}
static std::vector<uint32_t> g_eo454_pend; // tag eo454: release words waiting for a ring with room (the drain's thread only)
static void eo454_flush(uint64_t t0, std::deque<std::vector<uint32_t>>& keep) { // one release job; returns after its fence and 5 ms
	if (!eo454_on() || g_eo454_pend.empty() || !ex113_on() || !g_dev || g_dev->wedged()) return; // wedged: the drain's bound gives the record
	const int r = eo454_release_ring();
	if (r < 0) return; // no ring with room now: the next pass
	keep.push_back(std::move(g_eo454_pend));
	g_eo454_pend.clear();
	t_ex113_bypass = true;
	submit_now(keep.back().data(), static_cast<uint32_t>(keep.back().size()), "ex448c", r, nullptr);
	t_ex113_bypass = false;
	const uint64_t s = g_dev->last_submitted(r); // the drain is the only submitter after the flag
	while (s != 0 && !g_dev->fence_signaled(r, s) && SoftCp::now_ns() - t0 <= eo454_bound_ns()) std::this_thread::sleep_for(std::chrono::microseconds(100));
	std::this_thread::sleep_for(std::chrono::milliseconds(5)); // the head moves on to its next wait before the next walk
}
static void pl439_exit_drain() {
"""))

# 9. (v4) the release's value
R.append(("""					const uint64_t v = *reinterpret_cast<const volatile uint64_t*>(w.cpu);
""", """					const uint64_t v = eo454_value(w, *reinterpret_cast<const volatile uint64_t*>(w.cpu)); // tag eo454 (v4)
"""))
R.append(("""					                     *reinterpret_cast<const volatile uint32_t*>(w.cpu)}); // PKT3(WRITE_DATA, 3)
""", """					                     static_cast<uint32_t>(eo454_value(w, *reinterpret_cast<const volatile uint32_t*>(w.cpu)))}); // PKT3(WRITE_DATA, 3); tag eo454 (v4)
"""))

# 10. (v4) with the word the release goes to the pending buffer (eo454_flush), not to ring 7 with a blocking slot wait
R.append(("""			if (!gw.empty() && ex113_on() && g_dev) { // the GPU sees the write as the queue's own writer would (tag ex113's form)
""", """			if (eo454_on()) { // exp 0454 (tag eo454, v4): to the pending buffer; eo454_flush submits it where a ring has room
				g_eo454_pend.insert(g_eo454_pend.end(), gw.begin(), gw.end());
				gw.clear();
			}
			if (!gw.empty() && ex113_on() && g_dev) { // the GPU sees the write as the queue's own writer would (tag ex113's form)
"""))

for old, new in R:
    n = src.count(old)
    if n != 1:
        sys.exit("mkeo454: %d matches for: %s" % (n, old[:120]))
out = src
for old, new in R:
    out = out.replace(old, new, 1)
new_md5 = hashlib.md5(out.encode("utf-8")).hexdigest()[:8]
print("mkeo454: %s -> %s (%d replacements)" % (md5, new_md5, len(R)))
if not check:
    open(path, "wb").write(out.encode("utf-8"))
