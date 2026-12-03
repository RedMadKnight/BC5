#!/usr/bin/env python3
# bake 0448f (b): part 3's exit as the console's queue teardown (tag ex448c; the top's decision of 12-02 after the lean
# series of 10:29-10:38: play clean twice, the second run's exit a GPU hang: at the gate the GPU still held a dcb waiting
# for a per-frame counter, 0x20000081c0, that the title's next, never-submitted job writes, and two acbs likewise).
#   mkf6f.py <unit after mkf6e.py (cb9f388a)>
# On the console the OS ends a dying process's queues (it preempts and unmaps them); amdgpu's kernel queues have no
# preemption of a waiting job without a ring reset. The stand-in, used only after the exit gate and never in play:
#   gate; wait for everything that can finish; ONLY when the structure says nothing more can (every ring's oldest live
#   job stands at an unmet memory wait, and the completion queues hold no host work that could still write one), each
#   such head's wait is released by writing the value it waits for (on the CPU, and through a host GPU job on a free
#   ring, as tag ex113 did), once per (job, label, value); repeat until no job is left. No time bound. One exit line
#   with the count; the fault record's heads.txt says when it was used. A wait whose writer is in flight and does not
#   finish still ends in the fence timeout's fault record, and a stuck CPU thread in its own (tag ex448b).
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'cb9f388a', 'not the unit after mkf6e.py'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:100], s.count(a))
    s = s.replace(a, b)


# the count, and its line in heads.txt
rep('''// tag pl439c: the fault record's heads.txt (lean): the jobs in flight, each ring's head and its standing wait, the writers
''', '''// exp 0448 (tag ex448c): heads released by the exit's teardown (the stand-in for the OS ending the process's queues)
static std::atomic<uint64_t> g_ex448c_released {0};
static bool ex448c_host_work(); // defined with the completion queues: host work queued or in hand (a post)
// tag pl439c: the fault record's heads.txt (lean): the jobs in flight, each ring's head and its standing wait, the writers
''')
rep('''	std::fprintf(f, "BC5 exp 0439 (tag pl439c): the lean job record at the fault, %zu job(s) in flight (ring %d = gfx)\\n", live.size(), bc5::direct::kGfxRing);
''', '''	std::fprintf(f, "BC5 exp 0439 (tag pl439c): the lean job record at the fault, %zu job(s) in flight (ring %d = gfx)\\n", live.size(), bc5::direct::kGfxRing);
	if (g_pl_exit.load()) // exp 0448 (tag ex448c)
		std::fprintf(f, "exit teardown (exp 0448, tag ex448c): %" PRIu64 " ring head(s) released by writing the value their wait expects: the stand-in for the OS "
		             "ending the process's queues (amdgpu cannot preempt a waiting job without a ring reset); used only after the exit gate, never in play\\n",
		             g_ex448c_released.load());
''')
# the exit: every job completes, or the teardown releases the structurally blocked heads
old_a = s.index('''	const uint64_t t_sub = SoftCp::now_ns() - t0;
	for (;;) { // every job in the record completes (the completion thread marks it done, or ends the run with a record)''')
old_b = s.index('''	{ // exp 0448 (tag ex448b): in lean too
	std::fprintf(stderr, "[bc5] exp 0448 (tag ex448): exit: %d submit(s) in progress at the flag, done after %.3f s; every job completed after %.3f s; no label written by the host\\n", sub0,
	             static_cast<double>(t_sub) / 1e9, static_cast<double>(SoftCp::now_ns() - t0) / 1e9);
	std::fflush(stderr);
}
''', old_a)
old_end = old_b + len('''	{ // exp 0448 (tag ex448b): in lean too
	std::fprintf(stderr, "[bc5] exp 0448 (tag ex448): exit: %d submit(s) in progress at the flag, done after %.3f s; every job completed after %.3f s; no label written by the host\\n", sub0,
	             static_cast<double>(t_sub) / 1e9, static_cast<double>(SoftCp::now_ns() - t0) / 1e9);
	std::fflush(stderr);
}
''')
new = '''	const uint64_t t_sub = SoftCp::now_ns() - t0;
	// exp 0448 (tag ex448c): every job completes; when nothing more can (each ring's oldest live job at an unmet wait, no
	// host work left that could write one), the teardown releases those heads, each (job, label, value) once
	std::vector<std::tuple<uint64_t, uint64_t, uint64_t>> rel;
	static std::deque<std::vector<uint32_t>>               keep; // the host GPU jobs' buffers, until the process ends
	for (;;) {
		std::vector<Pl439Job> live;
		{
			std::lock_guard lk(g_pl_mu);
			for (const Pl439Job& j: g_pl_jobs)
				if (j.id != 0 && !j.done) live.push_back(j);
		}
		if (live.empty()) break;
		bool                                        blocked = !ex448c_host_work();
		std::vector<std::pair<uint64_t, Pl439Wait>> heads;
		if (blocked) {
			std::sort(live.begin(), live.end(), [](const Pl439Job& a, const Pl439Job& b) { return a.id < b.id; });
			const auto       pm = g_dev ? g_dev->sorted_mappings() : nullptr;
			std::vector<int> seen;
			for (const Pl439Job& j: live) {
				if (std::find(seen.begin(), seen.end(), j.ring) != seen.end()) continue; // not its ring's head
				seen.push_back(j.ring);
				Pl439Wait w;
				uint32_t  budget = 1u << 22;
				if (j.ibc.empty() || pl439_walk(j.ibc.data(), static_cast<uint32_t>(j.ibc.size()), pm.get(), 0, budget, w) != 1) {
					blocked = false; // a head not standing at a wait (or not readable): it can still finish
					break;
				}
				heads.emplace_back(j.id, w);
			}
		}
		if (blocked) {
			std::vector<uint32_t> gw;
			for (const auto& [id, w]: heads) {
				const auto key = std::make_tuple(id, w.label, w.ref);
				if (std::find(rel.begin(), rel.end(), key) != rel.end()) continue;
				rel.push_back(key);
				if (!pl439_release(w)) continue; // a wait the value cannot meet (not ==, >= or >): the fence timeout's record then
				g_ex448c_released++;
				if (w.is64) {
					const uint64_t v = *reinterpret_cast<const volatile uint64_t*>(w.cpu);
					gw.insert(gw.end(), {0xC0043700u, (5u << 8u) | (1u << 20u), static_cast<uint32_t>(w.label) & ~3u, static_cast<uint32_t>(w.label >> 32u) & 0xffffu,
					                     static_cast<uint32_t>(v), static_cast<uint32_t>(v >> 32u)}); // PKT3(WRITE_DATA, 4), memory, confirmed, ME
				} else {
					gw.insert(gw.end(), {0xC0033700u, (5u << 8u) | (1u << 20u), static_cast<uint32_t>(w.label) & ~3u, static_cast<uint32_t>(w.label >> 32u) & 0xffffu,
					                     *reinterpret_cast<const volatile uint32_t*>(w.cpu)}); // PKT3(WRITE_DATA, 3)
				}
			}
			if (!gw.empty() && ex113_on() && g_dev) { // the GPU sees the write as the queue's own writer would (tag ex113's form)
				const int r = ex113_free_ring();
				if (r >= 0) {
					keep.push_back(std::move(gw));
					t_ex113_bypass = true;
					submit_now(keep.back().data(), static_cast<uint32_t>(keep.back().size()), "ex448c", r, nullptr);
					t_ex113_bypass = false;
				}
			}
		}
		std::this_thread::sleep_for(std::chrono::milliseconds(1));
	}
	{ // exp 0448 (tag ex448b): in lean too
	std::fprintf(stderr, "[bc5] exp 0448 (tag ex448): exit: %d submit(s) in progress at the flag, done after %.3f s; every job completed after %.3f s; %" PRIu64 " ring head(s) released by the "
	             "teardown (tag ex448c: the stand-in for the OS ending the process's queues)\\n", sub0, static_cast<double>(t_sub) / 1e9, static_cast<double>(SoftCp::now_ns() - t0) / 1e9,
	             g_ex448c_released.load());
	std::fflush(stderr);
}
'''
s = s[:old_a] + new + s[old_end:]
# the host-work test, with the completion queues
rep('''static bool cs448_on() {''', '''static bool cs448_on();
// exp 0448 (tag ex448c): host work that can still run on a completion queue (a post in hand, or a post at the head of an
// idle queue: a replay may still write a label); a post behind a job's fence runs only after that job
static bool ex448c_host_work() {
	for (Cq& q: g_cqs) {
		std::lock_guard lk(q.mutex);
		if (q.work_ring == -3) return true;
		if (q.work_ring == -2 && !q.items.empty() && !q.items.front().fence) return true;
	}
	return false;
}
static bool cs448_on() {''')
rep('''// exp 0448 (tag ex448): the exit as the console's process ends: nothing new is submitted, every job the title submitted
// completes. A job the GPU does not finish is a fence timeout on the completion thread and its fault record.''',
    '''// exp 0448 (tag ex448): the exit as the console's process ends: nothing new is submitted, every job the title submitted
// completes, and what cannot (tag ex448c) is released as the OS would end the queues. A job the GPU does not finish
// otherwise is a fence timeout on the completion thread and its fault record.''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf6f: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
