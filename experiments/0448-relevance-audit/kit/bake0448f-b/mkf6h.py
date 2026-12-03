#!/usr/bin/env python3
# bake 0448f (b), after B4 of 12-02 11:40 (the third title's NORMAL run: two compute rings stuck from about 41 s, our
# fence timeout started the fault path at 11:36:01 (the hang helper's quick dump), the kernel reset the rings at 09, and
# at 10 the presenter, reading a surface whose decompress had failed with the reset, ended the run with the texture
# cache's exit 65 before the fault record was written). Tags fp448, gw448. Both builds.
#   mkf6h.py <unit after mkf6g.py (3ac8bbf4)> <videoOut.cpp (22494bfe)>
# fp448: a fault ends the run with its record. From the moment the completion thread sees a fence timeout or an error
#   fence, and from the start of the record, the presenter stops presenting (it waits), so no other end overtakes the
#   record (the normal build's probes and the hang helper's quick dump take seconds).
# gw448: the record says where the GAME thread waits, and since when: drain, wait_jobs, the compute-ring placement,
#   the flip-label waits of 5a (the buffer's index). A compute job waiting on a label no submitted job writes means the
#   game thread did not submit the writer: this names why (B2's and B4's hangs did not say it).
import hashlib, sys

p, v = sys.argv[1], sys.argv[2]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '3ac8bbf4', 'not the unit after mkf6g.py'
s = raw.decode('utf-8', 'surrogateescape')
rv = open(v, 'rb').read()
assert hashlib.md5(rv).hexdigest()[:8] == '22494bfe', 'not the videoOut.cpp of F'
t = rv.decode('utf-8', 'surrogateescape')


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:100], s.count(a))
    s = s.replace(a, b)


def repv(a, b):
    global t
    assert t.count(a) == 1, (a[:100], t.count(a))
    t = t.replace(a, b)


rep('static std::atomic<bool> g_pl_exit {false};\n', '''static std::atomic<bool> g_pl_exit {false};
// exp 0448 (tag fp448): a fault is ending the run (its record follows): the presenter waits
static std::atomic<bool> g_fp448_fault {false};
// exp 0448 (tag gw448): where the game thread waits (one slot: the game thread's only), for the fault record
static std::atomic<const char*> g_gw448_where {nullptr};
static std::atomic<int>         g_gw448_arg {-1};
static std::atomic<uint64_t>    g_gw448_since {0};
struct Gw448 {
	const char* prev = nullptr;
	int         prev_arg = -1;
	uint64_t    prev_since = 0;
	bool        mine = false;
	explicit Gw448(const char* where, int arg = -1) {
		if (!on_game_thread()) return;
		mine       = true;
		prev       = g_gw448_where.exchange(where);
		prev_arg   = g_gw448_arg.exchange(arg);
		prev_since = g_gw448_since.exchange(SoftCp::now_ns());
	}
	~Gw448() {
		if (!mine) return;
		g_gw448_where = prev;
		g_gw448_arg   = prev_arg;
		g_gw448_since = prev_since;
	}
};
static void gw448_line() { // the fault's line: where the game thread waits now
	const char*    w  = g_gw448_where.load();
	const uint64_t t0 = g_gw448_since.load();
	if (w == nullptr) std::fprintf(stderr, "[bc5] exp 0448 (tag gw448): at the fault the game thread is in none of the named waits (drain, wait_jobs, ring placement, flip-label wait)\\n");
	else std::fprintf(stderr, "[bc5] exp 0448 (tag gw448): at the fault the game thread waits in %s (%d) for %.3f s\\n", w, g_gw448_arg.load(), t0 != 0 ? static_cast<double>(SoftCp::now_ns() - t0) / 1e9 : 0.0);
	std::fflush(stderr);
}
''')
# the record: from its start the presenter waits; the line says where the game thread is
rep('''[[noreturn]] static void fr412_record_and_exit(uint64_t fault, uint32_t status, bool timed_out, int rc) {
''', '''[[noreturn]] static void fr412_record_and_exit(uint64_t fault, uint32_t status, bool timed_out, int rc) {
	g_fp448_fault.store(true); // exp 0448 (tag fp448)
	gw448_line();              // exp 0448 (tag gw448)
''')
# the completion thread: a fence timeout or an error fence stops the presenter at once (before the normal build's probes)
rep('''				if (g_dev && !r.ok && !r.timed_out && (r.rc == -ECANCELED || r.rc == -ETIME || r.rc == -ENODEV || r.rc == -EIO)) { // exp 0448 (tag ex448b)''',
    '''				if (r.timed_out || (!r.ok && r.rc != 0)) g_fp448_fault.store(true); // exp 0448 (tag fp448): the presenter waits from here
				if (g_dev && !r.ok && !r.timed_out && (r.rc == -ECANCELED || r.rc == -ETIME || r.rc == -ENODEV || r.rc == -EIO)) { // exp 0448 (tag ex448b)''')
# gw448's places
rep('''								while (g_ef_marked[ew_idx].load() > 0 && ((fl448_unbounded() && g_ep448_queued[ew_idx].load() > 0 && !g_pl_exit.load()) || SoftCp::now_ns() - tw < 100'000'000ull)) // exp 0448 (tags fl448, ep448)''',
    '''								const Gw448 gw448("the flip-label wait of a marked flip, buffer", static_cast<int>(ew_idx)); // exp 0448 (tag gw448)
								while (g_ef_marked[ew_idx].load() > 0 && ((fl448_unbounded() && g_ep448_queued[ew_idx].load() > 0 && !g_pl_exit.load()) || SoftCp::now_ns() - tw < 100'000'000ull)) // exp 0448 (tags fl448, ep448)''')
L = s.split('\n')
hits = [i for i, l in enumerate(L) if 'if (fl448_unbounded()) // exp 0448 (tag fl448): a flip whose marker is in the stream: until it is done' in l]
assert len(hits) == 2, hits
for i in reversed(hits):
    ind = L[i][:len(L[i]) - len(L[i].lstrip('\t'))]
    nxt = L[i + 1]
    assert nxt.lstrip('\t').startswith('while (g_flip_pending[idx].load() > 0 && g_ep448_queued[idx].load() > 0'), nxt[:120]
    L[i] = ind + 'if (fl448_unbounded()) { // exp 0448 (tag fl448): a flip whose post is queued: until it is done'
    L[i + 1:i + 2] = [ind + '\tconst Gw448 gw448("the flip-label wait of a queued flip, buffer", static_cast<int>(idx)); // exp 0448 (tag gw448)', nxt, ind + '}']
s = '\n'.join(L)
rep('''static int pl439_ring_for(int queue, int rings, const uint32_t* ib, uint32_t n) {
''', '''static int pl439_ring_for(int queue, int rings, const uint32_t* ib, uint32_t n) {
	const Gw448 gw448("the compute-ring placement of guest queue", queue); // exp 0448 (tag gw448)
''')
rep('''	xw_mark("drain(): every ring until g_cq_items is 0"); // exp 0439 (tag xw439)
''', '''	xw_mark("drain(): every ring until g_cq_items is 0"); // exp 0439 (tag xw439)
	const Gw448 gw448("drain (every completion queue empty)"); // exp 0448 (tag gw448)
''')
rep('''	xw_mark("wait_jobs(): wait_idle up to 2 s"); // exp 0439 (tag xw439)
''', '''	xw_mark("wait_jobs(): wait_idle up to 2 s"); // exp 0439 (tag xw439)
	const Gw448 gw448("wait_jobs (every ring idle, up to 2 s)"); // exp 0448 (tag gw448)
''')
# the presenter's question
rep('''extern "C" int bc5_dc439_index_plain(int index) {
''', '''extern "C" int bc5_fault_ending() { return Libs::Bc5Gc::Direct::g_fp448_fault.load() ? 1 : 0; } // exp 0448 (tag fp448)
extern "C" int bc5_dc439_index_plain(int index) {
''')
rep('''extern "C" int  bc5_dc439_index_plain(int) { return -1; } // exp 0448 (tag fm448)''',
    '''extern "C" int  bc5_dc439_index_plain(int) { return -1; } // exp 0448 (tag fm448)
extern "C" int  bc5_fault_ending() { return 0; }          // exp 0448 (tag fp448)''')
repv('''extern "C" int  bc5_dc439_plain(uint64_t data); // exp 0439 (tag dc439)''',
     '''extern "C" int  bc5_dc439_plain(uint64_t data); // exp 0439 (tag dc439)
extern "C" int  bc5_fault_ending();              // exp 0448 (tag fp448): a fault is ending the run with its record''')
repv('''		// exp 0439 (tag dc439): a compressed surface decompressed in place at its flip is read as plain bytes.''',
     '''		while (bc5_direct && bc5_fault_ending() != 0) std::this_thread::sleep_for(std::chrono::milliseconds(50)); // exp 0448 (tag fp448): the record ends the run
		// exp 0439 (tag dc439): a compressed surface decompressed in place at its flip is read as plain bytes.''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
open(v, 'wb').write(t.encode('utf-8', 'surrogateescape'))
print('mkf6h: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8], 'videoOut', hashlib.md5(t.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
