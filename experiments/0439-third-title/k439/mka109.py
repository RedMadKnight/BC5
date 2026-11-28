#!/usr/bin/env python3
# BC5 exp 0439 (tag a109, 11-27, the top session's order): at a fault, per guest compute queue, the last 8 acbs: the title's
# hand-over (bc5-ring first saw the doorbell move past it), the kernel submit's return, the kernel seq and ring, the fence,
# and whether the soft CP replayed it on the host and how many of its packets ran on the CPU. Both builds, no switch; the
# fault record (fr412) writes it as acbs.txt. Made for LUu11's question: frame D's serving acb was missing (never handed
# over, never submitted, submitted and fenced, or replayed on the host).
# Usage: python3 mka109.py <d2/new>   (after mkp109.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag a109)' not in s and '(tag p109)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


MOD = r'''// exp 0439 (tag a109): the last 8 acbs per guest compute queue, for the fault record (see mka109.py)
struct A109 {
	uint64_t        id = 0, t_door = 0, t_sub = 0, t_fence = 0, kseq = 0;
	const uint32_t* ib = nullptr;
	uint32_t        n = 0, cpu_ops = 0, replays = 0;
	int             ring = -1;
};
static std::mutex                 g_a109_mu;
static A109                       g_a109[64][8];
static uint64_t                   g_a109_next = 1;
static uint64_t                   g_a109_door[64] = {}; // the last doorbell move seen per queue (its time)
static thread_local uint32_t      t_a109_cpu = 0;       // packets the soft CP ran on the CPU in this replay
static uint64_t a109_now() { return static_cast<uint64_t>(std::chrono::steady_clock::now().time_since_epoch().count()); }
static void a109_door(int q) {
	if (q < 0 || q >= 64) return;
	std::lock_guard lk(g_a109_mu);
	g_a109_door[q] = a109_now();
}
static uint64_t a109_submit(int q, int ring, const uint32_t* ib, uint32_t n, uint64_t kseq) {
	if (q < 0 || q >= 64) return 0;
	std::lock_guard lk(g_a109_mu);
	const uint64_t id = g_a109_next++;
	A109&          e  = g_a109[q][id & 7u];
	e                 = A109 {};
	e.id = id; e.t_door = g_a109_door[q]; e.t_sub = a109_now(); e.kseq = kseq; e.ib = ib; e.n = n; e.ring = ring;
	return (static_cast<uint64_t>(q) << 56) | id;
}
static void a109_fence(uint64_t key) {
	if (key == 0) return;
	const int      q  = static_cast<int>(key >> 56);
	const uint64_t id = key & ((1ull << 56) - 1);
	std::lock_guard lk(g_a109_mu);
	A109& e = g_a109[q & 63][id & 7u];
	if (e.id == id) e.t_fence = a109_now();
}
static void a109_replayed(const uint32_t* buf, uint32_t cpu_ops) {
	std::lock_guard lk(g_a109_mu);
	for (auto& row: g_a109)
		for (auto& e: row)
			if (e.id != 0 && e.ib == buf) { e.replays++; e.cpu_ops += cpu_ops; }
}
static void a109_write(const std::string& path) {
	FILE* f = std::fopen(path.c_str(), "w");
	if (f == nullptr) return;
	const uint64_t now = a109_now();
	std::lock_guard lk(g_a109_mu);
	std::fprintf(f, "BC5 exp 0439 (tag a109): the last 8 acbs per guest compute queue (ms before this record; - = not yet)\n");
	for (int q = 0; q < 64; q++) {
		std::vector<const A109*> v;
		for (const auto& e: g_a109[q])
			if (e.id != 0) v.push_back(&e);
		if (v.empty()) continue;
		std::sort(v.begin(), v.end(), [](const A109* a, const A109* b) { return a->id < b->id; });
		std::fprintf(f, "queue %d:\n", q);
		for (const A109* e: v) {
			auto ms = [now](uint64_t t) { return t == 0 ? -1.0 : static_cast<double>(now - t) / 1e6; };
			std::fprintf(f, "  #%" PRIu64 " ring %d kseq %" PRIu64 " %u dwords: hand-over %.3f, kernel submit %.3f, fence %s, replayed on the host %u time(s), %u packet(s) on the CPU\n",
			             e->id, e->ring, e->kseq, e->n, ms(e->t_door), ms(e->t_sub), e->t_fence == 0 ? "-" : std::to_string(ms(e->t_fence)).c_str(), e->replays, e->cpu_ops);
		}
	}
	std::fclose(f);
}
'''
# the module before the job struct's first use: right after the timeline's recorder (global scope)
rep('''extern char** environ; // exp 0439 (tag qk439): the spawner's environment
''', '''extern char** environ; // exp 0439 (tag qk439): the spawner's environment
''' + MOD)
# the job carries its key
rep('''#ifndef BC5_LEAN
	uint8_t                  x439 = 0;    // exp 0439 (tag dir439): 0 other, 1 GFX, 2 compute''', '''	uint64_t                 a109 = 0;    // exp 0439 (tag a109): its key in the per-queue acb record (acbs only)
#ifndef BC5_LEAN
	uint8_t                  x439 = 0;    // exp 0439 (tag dir439): 0 other, 1 GFX, 2 compute''')
# submit
rep('''		it.job.pl = pl439_submit(kind, ring, t_queue_idx, ib, num_dwords, r.seq_no); // exp 0439 (tag pl439; pl439c: the kind)
#endif
''', '''		it.job.pl = pl439_submit(kind, ring, t_queue_idx, ib, num_dwords, r.seq_no); // exp 0439 (tag pl439; pl439c: the kind)
#endif
		if (kind != nullptr && std::strncmp(kind, "acb", 3) == 0) it.job.a109 = a109_submit(t_queue_idx, ring, ib, num_dwords, r.seq_no); // exp 0439 (tag a109)
''')
# fence
rep('''			pl439_done(j.pl); // exp 0439 (tag pl439)
#endif
''', '''			pl439_done(j.pl); // exp 0439 (tag pl439)
#endif
			a109_fence(j.a109); // exp 0439 (tag a109)
''')
# the doorbell (both builds; beside p109's normal-only timeline event)
rep('''			const uint32_t pending = (w + n - r) % n;
''', '''			const uint32_t pending = (w + n - r) % n;
			{ // exp 0439 (tag a109): the title's hand-over, as bc5-ring sees the doorbell move
				static uint32_t a109_seen[64] = {};
				const int       qi = t_queue_idx & 63;
				if (a109_seen[qi] != w + 1) { a109_seen[qi] = w + 1; a109_door(qi); }
			}
''')
# the replay: count the packets run on the CPU, and mark the acb replayed
rep('''			if (!done) c109_note(op, p, len); // exp 0439 (tag p109): the census of packets executed on the CPU
#endif''', '''			if (!done) c109_note(op, p, len); // exp 0439 (tag p109): the census of packets executed on the CPU
#endif
			if (!done && (op == 0x3c || op == 0x93 || op == 0x37 || op == 0x49 || op == 0x40 || op == 0x1e || op == 0x47)) t_a109_cpu++; // exp 0439 (tag a109)''')
rep('''	t_cur_kind = kind;
#ifndef BC5_LEAN
	c109_replay(kind, t_gpu_done.empty()); // exp 0439 (tag p109)
#endif
	execute(buf, num_dwords, 0);''', '''	t_cur_kind = kind;
#ifndef BC5_LEAN
	c109_replay(kind, t_gpu_done.empty()); // exp 0439 (tag p109)
#endif
	t_a109_cpu = 0; // exp 0439 (tag a109)
	execute(buf, num_dwords, 0);
	if (kind != nullptr && std::strncmp(kind, "acb", 3) == 0) a109_replayed(buf, t_a109_cpu); // exp 0439 (tag a109)''')
# the fault record writes it
rep('''	if (FILE* f = std::fopen((dir + "/cpuwrites.txt").c_str(), "w")) { // exp 0439 (tag cw107)''',
    '''	a109_write(dir + "/acbs.txt"); // exp 0439 (tag a109)
	if (FILE* f = std::fopen((dir + "/cpuwrites.txt").c_str(), "w")) { // exp 0439 (tag cw107)''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mka109: patched', U)
