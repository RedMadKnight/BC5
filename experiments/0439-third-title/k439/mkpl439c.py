#!/usr/bin/env python3
# BC5 exp 0439 (tag pl439c, 11-27, the top session's ask after LUq1): the lean stall names itself in the fault record.
# LUq1 (priv102 lean, 0008 at 3): a stall at ~161 s; the host's 2-s fence timeout wrote the fault record (fr412) with no
# job state, and gfx + comp_1.1/1.2/1.3 timed out in the kernel. Lean now has pl439's job record, so the fault record
# (written once, at the end, with no switch: part of the record, not a diagnostic) gains heads.txt:
#   - every job in flight in the record: id, kind, ring, queue, kernel seq, age, carries-a-wait, dwords;
#   - per ring, the oldest (the head) and the memory wait it stands at (pl439_walk: label, function, reference, mask, the
#     value now, the buffer and dword), or "no standing wait found";
#   - for each such label, every job in flight whose buffer (root and chained pieces) writes it (RELEASE_MEM, WRITE_DATA,
#     EVENT_WRITE_EOP), with its own head status; "no job in flight writes it" names a writer that was never submitted
#     (or a CPU write);
#   - the placement's reserved queues.
# Lean only; normal builds have the xq439 watchdog's record. Usage: python3 mkpl439c.py <d2/new>   (after mkpl439b.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag pl439c)' not in s and '(tag pl439b)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


# the record keeps the kind and the submit time
rep('''struct Pl439Job {
	uint64_t              id = 0, kseq = 0;''', '''struct Pl439Job {
	uint64_t              id = 0, kseq = 0, t_sub = 0; // tag pl439c: t_sub
	char                  kind[12] = {};             // tag pl439c''')
rep('''static uint64_t pl439_submit(int ring, int queue, const uint32_t* ib, uint32_t n, uint64_t kseq) {''',
    '''static uint64_t pl439_submit(const char* kind, int ring, int queue, const uint32_t* ib, uint32_t n, uint64_t kseq) {''')
rep('''	j.id = id; j.kseq = kseq; j.ring = ring; j.queue = queue; j.done = false;
''', '''	j.id = id; j.kseq = kseq; j.ring = ring; j.queue = queue; j.done = false;
	j.t_sub = SoftCp::now_ns(); // tag pl439c
	std::snprintf(j.kind, sizeof(j.kind), "%s", kind != nullptr ? kind : "?");
''')
rep('''		it.job.pl = pl439_submit(ring, t_queue_idx, ib, num_dwords, r.seq_no); // exp 0439 (tag pl439)''',
    '''		it.job.pl = pl439_submit(kind, ring, t_queue_idx, ib, num_dwords, r.seq_no); // exp 0439 (tag pl439; pl439c: the kind)''')
# the wait keeps where it stands
rep('''struct Pl439Wait {
	uint64_t cpu = 0, cur = 0, ref = 0, mask = 0;''', '''struct Pl439Wait {
	uint64_t cpu = 0, cur = 0, ref = 0, mask = 0, label = 0; // tag pl439c: label
	const uint32_t* buf = nullptr;                            // tag pl439c
	uint32_t        off = 0;                                  // tag pl439c''')
rep('''					out.cpu = cpu; out.cur = cur; out.ref = ref; out.mask = mask; out.fn = fn; out.is64 = is64;''',
    '''					out.cpu = cpu; out.cur = cur; out.ref = ref; out.mask = mask; out.fn = fn; out.is64 = is64;
					out.label = label; out.buf = ib; out.off = i; // tag pl439c''')
# heads.txt, after the drain's code (it uses pl439_walk)
rep('''#else
static void pl439_drain_rr(size_t* released, size_t* left); // normal: on rr439's job record, defined after xw_release
#endif''', '''// tag pl439c: the fault record's heads.txt (lean): the jobs in flight, each ring's head and its standing wait, the writers
static bool pl439_writes(const uint32_t* b, uint32_t n, uint64_t label) {
	for (uint32_t i = 0; i < n;) {
		const uint32_t h = b[i], type = h >> 30u;
		uint32_t       len = 1;
		if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
		if (i + len > n) break;
		const uint32_t  op = (h >> 8u) & 0xffu;
		const uint32_t* p  = b + i;
		if (type == 3) {
			uint64_t a = 0;
			if (op == 0x49 && len >= 6) a = (p[3] & ~3u) | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u);
			else if ((op == 0x37 || op == 0x47 || op == 0x1e) && len >= 4) a = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
			if (a != 0 && (a & ~7ull) == (label & ~7ull)) return true;
		}
		i += len;
	}
	return false;
}
static void pl439_heads(const std::string& path) {
	FILE* f = std::fopen(path.c_str(), "w");
	if (f == nullptr) return;
	const uint64_t        now = SoftCp::now_ns();
	std::vector<Pl439Job> live;
	std::vector<std::pair<int, std::pair<int, bool>>> res;
	{
		std::unique_lock lk(g_pl_mu, std::try_to_lock); // the fault path may run while a submit holds it: then a snapshot without the lock
		for (const Pl439Job& j: g_pl_jobs)
			if (j.id != 0 && !j.done) live.push_back(j);
		for (const auto& r: g_pl_reserved) res.push_back(r);
		if (!lk.owns_lock()) std::fprintf(f, "(the job record's lock was held: this snapshot was taken without it)\\n");
	}
	std::sort(live.begin(), live.end(), [](const Pl439Job& a, const Pl439Job& b) { return a.id < b.id; });
	std::fprintf(f, "BC5 exp 0439 (tag pl439c): the lean job record at the fault, %zu job(s) in flight (ring %d = gfx)\\n", live.size(), bc5::direct::kGfxRing);
	for (const Pl439Job& j: live)
		std::fprintf(f, "job #%" PRIu64 " %s ring %d queue %d kseq %" PRIu64 " age %.3f s%s, %zu dwords\\n", j.id, j.kind, j.ring, j.queue, j.kseq,
		             now > j.t_sub ? static_cast<double>(now - j.t_sub) / 1e9 : 0.0, j.xqw ? ", carries a wait" : "", j.ibc.size());
	for (const auto& [q, rw]: res) std::fprintf(f, "reserved: queue %d -> ring %d%s (placed, not yet recorded)\\n", q, rw.first, rw.second ? ", carries a wait" : "");
	const auto pm = g_dev ? g_dev->sorted_mappings() : nullptr;
	std::vector<Pl439Job> hd(bc5::direct::kComputeRings + 1);
	for (const Pl439Job& j: live) {
		const int slot = j.ring == bc5::direct::kGfxRing ? bc5::direct::kComputeRings : (j.ring >= 0 && j.ring < bc5::direct::kComputeRings ? j.ring : -1);
		if (slot >= 0 && hd[slot].id == 0) hd[slot] = j; // live is sorted by id: the first is the oldest
	}
	for (const Pl439Job& h: hd) {
		if (h.id == 0) continue;
		Pl439Wait w;
		uint32_t  budget = 1u << 22;
		const int r = h.ibc.empty() ? 0 : pl439_walk(h.ibc.data(), static_cast<uint32_t>(h.ibc.size()), pm.get(), 0, budget, w);
		if (r != 1) {
			std::fprintf(f, "head of ring %d: job #%" PRIu64 " %s queue %d: no standing wait found (walk %d)\\n", h.ring, h.id, h.kind, h.queue, r);
			continue;
		}
		std::fprintf(f, "head of ring %d: job #%" PRIu64 " %s queue %d stands at a wait on 0x%" PRIx64 " fn %u ref 0x%" PRIx64 " mask 0x%" PRIx64 " value now 0x%" PRIx64 " (%s+%u, in %s)\\n", h.ring, h.id,
		             h.kind, h.queue, w.label, w.fn, w.ref, w.mask, w.cur, w.buf == h.ibc.data() ? "its root" : "a piece", w.off, w.is64 ? "64 bits" : "32 bits");
		size_t writers = 0;
		for (const Pl439Job& j: live) {
			bool wr = !j.ibc.empty() && pl439_writes(j.ibc.data(), static_cast<uint32_t>(j.ibc.size()), w.label);
			if (!wr && !j.ibc.empty() && pm != nullptr) {
				const auto cr = bc5::ib_chain::collect(j.ibc.data(), static_cast<uint32_t>(j.ibc.size()), [&pm](uint64_t a, uint64_t b) { return covered_sorted(*pm, a, b); }, true);
				for (const auto& q: cr.pieces)
					if (q.src != j.ibc.data() && pl439_writes(q.src, q.n, w.label)) { wr = true; break; }
			}
			if (!wr) continue;
			writers++;
			const int  slot    = j.ring == bc5::direct::kGfxRing ? bc5::direct::kComputeRings : (j.ring >= 0 && j.ring < bc5::direct::kComputeRings ? j.ring : -1);
			const bool is_head = slot >= 0 && hd[slot].id == j.id;
			std::fprintf(f, "   writer: job #%" PRIu64 " %s ring %d queue %d%s\\n", j.id, j.kind, j.ring, j.queue, is_head ? " (the head of its ring)" : " (behind its ring's head)");
		}
		if (writers == 0) std::fprintf(f, "   writer: no job in flight writes it (not yet submitted, held on the host, or a CPU write)\\n");
	}
	std::fclose(f);
}
#else
static void pl439_drain_rr(size_t* released, size_t* left); // normal: on rr439's job record, defined after xw_release
#endif''')
# the stock proof: with BC5_0439_PL_FORCE=1 the exit drain (lean) writes heads.txt first, to ~/bc5-work/exp0439/k439/raw/pl439c-heads-<pid>.txt
rep('''#ifdef BC5_LEAN
	pl439_drain_jobs(&released, &left);''', '''#ifdef BC5_LEAN
	if (pl439_force()) { // tag pl439c: the stock proof of heads.txt (the fault path cannot be provoked on stock)
		const char* home = std::getenv("HOME");
		if (home != nullptr) pl439_heads(std::string(home) + "/bc5-work/exp0439/k439/raw/pl439c-heads-" + std::to_string(getpid()) + ".txt");
	}
	pl439_drain_jobs(&released, &left);''')
# the fault record writes it
rep('''	if (FILE* f = std::fopen((dir + "/record.txt").c_str(), "w")) {
		std::fprintf(f, "BC5 GPU fault record (exp 0412, tag fr412).''', '''#ifdef BC5_LEAN
	pl439_heads(dir + "/heads.txt"); // exp 0439 (tag pl439c): the jobs in flight and each ring's standing wait
#endif
	if (FILE* f = std::fopen((dir + "/record.txt").c_str(), "w")) {
		std::fprintf(f, "BC5 GPU fault record (exp 0412, tag fr412).''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkpl439c: patched', U)
