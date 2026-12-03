#!/usr/bin/env python3
# bake 0448f kitRr (tag fo448), on kitRo's unit 5879c9fe (rule 2, pr448/pw448, parked: not in this kit): the first
# title's hang as pf448 caught it (record 20261203-181116, BC5_0448_PF=1).
#   dcb #4775 (GFX) writes 0x400201a40 at +3881 and later waits at +12964 on 0x400201840;
#   acb #4776 (ring 1, queue 40) waits at +147 on 0x400201a40 and writes 0x400201840 at +478.
# On the console the two queues run side by side and both go through. Here the acb's fence never signalled; none of
# its label writes landed (its first dispatch's end-of-pipe label still reads 0), although its only wait reads met:
# the acb never started. The filter passed its four RELEASE_MEMs at +478..+502 unchanged (pf448: "pass"). rr439 shows
# the acb with no open wait at submit: its wait read met then (last frame's value), with the dcb's write pending, so
# ho430's F4 made the acb's kernel submit depend on the whole dcb job. F4's cycle guard (F2) looks for the writer's
# kept waits on a label the waiter writes in ho430's job_waits; the dcb's wait on 0x400201840 is one. It was not
# there yet: after the kernel call the submit path publishes the job's label writes with their real seq
# (register_label_writes, then cw439's pieces), and records its kept waits (ho430::job_submitted) only after that. An
# acb submitted from another thread inside that window sees the writer and not its waits: F4 without the guard, the
# kernel holds the acb behind the dcb, the dcb waits for the acb: a deadlock, the 2-s timeout, the box down.
# The fix: the job's kept waits are recorded before its label writes are published (job_submitted first). g_plw's
# mutex then orders them: a waiter that sees the write finds the waits. Word BC5_0448_F4_ORDER (std::getenv: lean
# too): on unless "0"; "0" is today's order. Normal only: one journal line per F4 dependency added (the first 64, then
# at powers of two) with whether the writer's waits were recorded, so a run shows that the guard now sees them.
#   mkr448r.py <bc5LleAgc.cpp 5879c9fe> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '5879c9fe', 'not the kitRo unit 5879c9fe'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''static void register_label_writes(const uint32_t* ib, uint32_t num_dwords, const std::vector<uint32_t>& executed, uint64_t seq, int ring) {
''', '''// exp 0448 (tag fo448): see mkr448r.py. BC5_0448_F4_ORDER (std::getenv: lean too; on unless "0").
static bool fo448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_F4_ORDER");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0448 (tag fo448): BC5_0448_F4_ORDER=%d (1: a job's kept waits are recorded before its label writes are published, so F4's cycle guard sees them)\\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
static void register_label_writes(const uint32_t* ib, uint32_t num_dwords, const std::vector<uint32_t>& executed, uint64_t seq, int ring) {
''')
rep('''		register_label_writes(ib, num_dwords, r.executed_offsets, r.seq_no, r.ring); // experiment 0055
''', '''		if (fo448_on()) ho430::job_submitted(ib, num_dwords, r.executed_offsets, r.seq_no, r.ring, kind); // exp 0448 (tag fo448): the waits before the writes
		register_label_writes(ib, num_dwords, r.executed_offsets, r.seq_no, r.ring); // experiment 0055
''')
rep('''		ho430::job_submitted(ib, num_dwords, r.executed_offsets, r.seq_no, r.ring, kind); // exp 0430 (tag ho430)
''', '''		if (!fo448_on()) ho430::job_submitted(ib, num_dwords, r.executed_offsets, r.seq_no, r.ring, kind); // exp 0430 (tag ho430); exp 0448 (tag fo448): before the writes when on
''')
rep('''	for (const auto& o: others) bc5::direct::Device::add_next_submit_dependency(o.first, o.second); // F4: the kernel orders it
''', '''#ifndef BC5_LEAN
	{ // exp 0448 (tag fo448): each F4 dependency, and whether the writer's kept waits were recorded when the guard looked
		static std::atomic<uint64_t> n_fo {0}, n_none {0};
		for (const auto& o: others) {
			size_t nw = 0;
			bool   rec = false;
			{
				std::lock_guard l2(s.m);
				const auto it = s.job_waits.find(o);
				rec = it != s.job_waits.end();
				if (rec) nw = it->second.size();
			}
			if (!rec) n_none++;
			const uint64_t kf = ++n_fo;
			if (kf <= 64 || (kf & (kf - 1)) == 0)
				journal("fo448: F4 dependency %" PRIu64 ": %s wait at %u on 0x%" PRIx64 " (met at submit) on writer job %" PRIu64 " ring %d; its kept waits %s (%zu); F4 dependencies on a writer with no waits recorded so far %" PRIu64 " (order fix %s)\\n", kf, kind, off, label,
				        o.second, o.first, rec ? "recorded" : "NOT recorded", nw, n_none.load(), fo448_on() ? "on" : "off");
		}
	}
#endif
	for (const auto& o: others) bc5::direct::Device::add_next_submit_dependency(o.first, o.second); // F4: the kernel orders it
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
