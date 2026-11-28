#!/usr/bin/env python3
# BC5 exp 0439 (tag p109, 11-27, the top session's order after k14 and k16):
#   1. The host-replay census (normal build, always on): SoftCp::submit replays every submitted buffer after its job (the
#      soft CP, use_soft_cp(): direct submit, then the replay behind the job's fence or the chain's), executing every packet
#      the GPU's marks (t_gpu_done) do not cover. Per 10 s, by the replay's kind: replays, replays with NO marks (every packet
#      executed on the CPU), and the packets executed on the CPU by op (WAIT_REG_MEM, WRITE_DATA, RELEASE_MEM data,
#      COPY_DATA, ATOMIC_MEM, EVENT_WRITE_EOP), with up to 8 label-page addresses (0x2000008000-0x200000ffff) per period.
#   2. The soft CP's waits that timed out ("continuing"; lean prints nothing): a count and the time of the last, in the fault
#      record (fr412's record.txt), both builds.
#   3. BC5_0439_SOFT_HOLD=1 (default off): a soft-CP wait that reaches its deadline keeps waiting (the replay holds) instead
#      of going on; one stderr line the first time. A held replay is a different failure, not a fix (the top session).
#   4. The timeline (BC5_0439_TL, normal only): 12 an acb's kernel submit returned, 13 an acb's fence (arg: queue << 40 |
#      ring << 32 | kernel seq), 14 bc5-ring saw a guest compute queue's doorbell move (arg: queue << 32 | write pointer),
#      15 the title set its flip rate (videoOut.cpp VideoOutSetFlipRate; arg: the rate).
# Usage: python3 mkp109.py <d2/new>   (after mktl108.py)
import os
import sys

D = sys.argv[1]


def load(name):
    p = os.path.join(D, name)
    s = open(p, 'rb').read().decode('utf-8', 'surrogateescape')
    return p, s.replace('\r\n', '\n'), '\r\n' in s


def save(p, s, crlf):
    if crlf:
        s = s.replace('\n', '\r\n')
    open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))


def rep(s, a, b):
    assert s.count(a) == 1, (a[:100], s.count(a))
    return s.replace(a, b)


p, s, c = load('bc5LleAgc.cpp')
assert '(tag p109)' not in s and '(tag tl108)' in s
# 2. the timeout counter's time, and 3. the hold
s = rep(s, '''static std::atomic<uint64_t>        g_waits_timed_out {0};''', '''static std::atomic<uint64_t>        g_waits_timed_out {0};
static std::atomic<uint64_t>        g_wto_last_ns {0}; // exp 0439 (tag p109): the last soft-CP wait that timed out (now_ns)''')
s = rep(s, '''		if (now_ns() > deadline) {
			g_waits_timed_out++;''', '''		if (now_ns() > deadline) {
			{ // exp 0439 (tag p109): BC5_0439_SOFT_HOLD=1, the replay holds at its wait instead of going on
				static const bool hold = [] { const char* e = std::getenv("BC5_0439_SOFT_HOLD"); return e != nullptr && e[0] == '1' && e[1] == 0; }();
				if (hold) {
					static std::atomic<bool> said {false};
					if (!said.exchange(true)) std::fprintf(stderr, "[bc5] exp 0439 (tag p109): a soft-CP wait reached its deadline and HOLDS (BC5_0439_SOFT_HOLD=1)\\n");
					std::this_thread::yield();
					continue; // the deadline stays passed: the wait polls on, held
				}
			}
			g_waits_timed_out++;
			g_wto_last_ns.store(now_ns()); // exp 0439 (tag p109)''')
# 1. the census: packets executed on the CPU, and replays with no marks
s = rep(s, '''			g_packets++;
			if (r3gpu().drop) r3gpu_drop_note(buf, i, header, op);''', '''			g_packets++;
#ifndef BC5_LEAN
			if (!done) c109_note(op, p, len); // exp 0439 (tag p109): the census of packets executed on the CPU
#endif
			if (r3gpu().drop) r3gpu_drop_note(buf, i, header, op);''')
s = rep(s, '''static void execute(const uint32_t* buf, uint32_t num_dwords, int depth) {
	uint32_t i = 0;''', '''#ifndef BC5_LEAN
// exp 0439 (tag p109): the host-replay census (see mkp109.py)
struct C109Kind {
	std::string name;
	uint64_t    replays = 0, nomarks = 0, ops[8] = {};
};
static std::mutex             g_c109_mu;
static std::vector<C109Kind>  g_c109;
static std::vector<uint64_t>  g_c109_label;
static uint64_t               g_c109_t0 = 0;
static C109Kind& c109_kind_locked(const char* k) {
	const std::string n = k != nullptr ? k : "?";
	for (auto& e: g_c109)
		if (e.name == n) return e;
	g_c109.push_back({n});
	return g_c109.back();
}
static int c109_slot(uint32_t op) {
	switch (op) {
		case 0x3c: return 0; // WAIT_REG_MEM
		case 0x93: return 1; // WAIT_REG_MEM64
		case 0x37: return 2; // WRITE_DATA
		case 0x49: return 3; // RELEASE_MEM
		case 0x40: return 4; // COPY_DATA
		case 0x1e: return 5; // ATOMIC_MEM
		case 0x47: return 6; // EVENT_WRITE_EOP
		default: return -1;
	}
}
static void c109_note(uint32_t op, const uint32_t* p, uint32_t len) {
	const int k = c109_slot(op);
	if (k < 0) return;
	if (op == 0x49 && len >= 3 && ((p[2] >> 29u) & 7u) == 0) return; // a release with no data write
	uint64_t a = 0;
	if ((op == 0x3c || op == 0x93 || op == 0x37) && len >= 4) a = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
	else if (op == 0x49 && len >= 5) a = (p[3] & ~3u) | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u);
	std::lock_guard lk(g_c109_mu);
	c109_kind_locked(t_cur_kind).ops[k]++;
	if (a >= 0x2000008000ull && a < 0x2000010000ull && g_c109_label.size() < 8 && std::find(g_c109_label.begin(), g_c109_label.end(), a) == g_c109_label.end())
		g_c109_label.push_back(a);
}
static void c109_replay(const char* kind, bool nomarks) {
	std::lock_guard lk(g_c109_mu);
	C109Kind& e = c109_kind_locked(kind);
	e.replays++;
	if (nomarks) e.nomarks++;
	const uint64_t now = now_ns();
	if (g_c109_t0 == 0) g_c109_t0 = now;
	if (now - g_c109_t0 < 10'000'000'000ull) return;
	g_c109_t0 = now;
	std::string l;
	for (const auto& x: g_c109) {
		char b[256];
		std::snprintf(b, sizeof(b), " %s: %" PRIu64 " replays (%" PRIu64 " with no marks), on the CPU: wait %" PRIu64 " wait64 %" PRIu64 " write_data %" PRIu64 " release %" PRIu64 " copy %" PRIu64 " atomic %" PRIu64 " eop %" PRIu64 ";",
		              x.name.c_str(), x.replays, x.nomarks, x.ops[0], x.ops[1], x.ops[2], x.ops[3], x.ops[4], x.ops[5], x.ops[6]);
		l += b;
	}
	std::string la;
	for (const uint64_t v: g_c109_label) {
		char b[24];
		std::snprintf(b, sizeof(b), " 0x%" PRIx64, v);
		la += b;
	}
	Direct::journal("c109 (exp 0439): host replays in the last 10 s by kind:%s label-page addresses written or waited on by the CPU:%s\\n", l.c_str(), la.empty() ? " none" : la.c_str());
	std::fprintf(stderr, "[bc5] exp 0439 (tag p109): host replays (10 s):%s label page:%s\\n", l.c_str(), la.empty() ? " none" : la.c_str());
	g_c109.clear();
	g_c109_label.clear();
}
#endif
static void execute(const uint32_t* buf, uint32_t num_dwords, int depth) {
	uint32_t i = 0;''')
s = rep(s, '''	t_cur_kind = kind;
	execute(buf, num_dwords, 0);''', '''	t_cur_kind = kind;
#ifndef BC5_LEAN
	c109_replay(kind, t_gpu_done.empty()); // exp 0439 (tag p109)
#endif
	execute(buf, num_dwords, 0);''')
# 2. into the fault record
s = rep(s, '''		std::fprintf(f, "memory: pinned direct %.1f MiB in %zu buffers''', '''		{ // exp 0439 (tag p109): the soft CP's waits that timed out (both builds)
			const uint64_t n = SoftCp::g_waits_timed_out.load(), tl = SoftCp::g_wto_last_ns.load();
			std::fprintf(f, "soft-CP waits that timed out and went on: %" PRIu64 "%s", n, n != 0 ? ", the last " : "\\n");
			if (n != 0) std::fprintf(f, "%.3f s before this record\\n", static_cast<double>(SoftCp::now_ns() - tl) / 1e9);
		}
		std::fprintf(f, "memory: pinned direct %.1f MiB in %zu buffers''')
# 4. the timeline: acb submit and fence, the doorbell, the flip rate
s = rep(s, '''		if (kind != nullptr && std::strncmp(kind, "dcb", 3) == 0) bc5_tl439(1, r.seq_no); // exp 0439 (tag tl108)''',
        '''		if (kind != nullptr && std::strncmp(kind, "dcb", 3) == 0) bc5_tl439(1, r.seq_no); // exp 0439 (tag tl108)
		if (kind != nullptr && std::strncmp(kind, "acb", 3) == 0) // exp 0439 (tag p109)
			bc5_tl439(12, (static_cast<unsigned long long>(t_queue_idx & 0xff) << 40) | (static_cast<unsigned long long>(ring & 0xff) << 32) | (r.seq_no & 0xffffffffull));''')
s = rep(s, '''			if (j.kind != nullptr && std::strncmp(j.kind, "dcb", 3) == 0) bc5_tl439(2, j.seq); // exp 0439 (tag tl108)''',
        '''			if (j.kind != nullptr && std::strncmp(j.kind, "dcb", 3) == 0) bc5_tl439(2, j.seq); // exp 0439 (tag tl108)
			if (j.kind != nullptr && std::strncmp(j.kind, "acb", 3) == 0 && j.rr != 0) { // exp 0439 (tag p109)
				const Rr439Job& rj = g_rr_jobs[j.rr & 511u];
				if (rj.id == j.rr) bc5_tl439(13, (static_cast<unsigned long long>(rj.queue & 0xff) << 40) | (static_cast<unsigned long long>(rj.ring & 0xff) << 32) | (rj.kseq & 0xffffffffull));
			}''')
s = rep(s, '''			const uint32_t pending = (w + n - r) % n;''', '''			const uint32_t pending = (w + n - r) % n;
#ifndef BC5_LEAN
			{ // exp 0439 (tag p109): the title's hand-over of compute work, as bc5-ring first sees the doorbell move
				static uint32_t seen[256] = {};
				const int       qi = t_queue_idx & 0xff;
				if (seen[qi] != w + 1) {
					seen[qi] = w + 1;
					bc5_tl439(14, (static_cast<unsigned long long>(qi) << 32) | w);
				}
			}
#endif''')
save(p, s, c)

p, v, c = load('videoOut.cpp')
assert '(tag p109)' not in v and '(tag tl108)' in v
v = rep(v, '''	Common::LockGuard lock(ctx->mutex);
	ctx->flip_rate = rate;
''', '''	Common::LockGuard lock(ctx->mutex);
	ctx->flip_rate = rate;
#ifndef BC5_LEAN
	bc5_tl439(15, static_cast<unsigned long long>(rate)); // exp 0439 (tag p109): the title's flip rate, at every change
#endif
''')
save(p, v, c)
print('mkp109: patched', D)
