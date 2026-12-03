#!/usr/bin/env python3
# bake 0448f (b): gw448 widened (tag gw448b), after the first title's t-runner hang of 11:56 said "the game thread is in
# none of the named waits". The named list held four of our waits only. Now also: the title's wait for its GPU event
# queue (kevent on /dev/gc: the EOP events the host fires from its completion queues), sync_mappings, the import of the
# title's memory (direct_sync_one), the chain's flush, a soft-CP wait served on the CPU, and submit_now itself. The
# event-queue wait is recorded for ANY title thread (the render thread may not be the submitting one), in a slot of its
# own; the record prints both. Both builds; the record's line only.
#   mkf6k.py <unit after mkf6i.py (b2d352b5)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'b2d352b5', 'not the unit after mkf6i.py'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:100], s.count(a))
    s = s.replace(a, b)


# take the old block out (after g_pl_exit) and put the new one early in namespace Direct (after on_game_thread's decl)
a = s.index('// exp 0448 (tag gw448): where the game thread waits (one slot: the game thread\'s only), for the fault record\n')
b = s.index('static void gw448_line() {', a)
b = s.index('\n}\n', b) + 3
old = s[a:b]
assert 'struct Gw448' in old
s = s[:a] + s[b:]
rep('''static bool on_game_thread(); // the submitting thread is the game's, not the doorbell consumer's
''', '''static bool on_game_thread(); // the submitting thread is the game's, not the doorbell consumer's
// exp 0448 (tags gw448, gw448b): where the game thread waits (one slot: the game thread's only), and a title thread's
// wait for its GPU event queue (one slot: the last to enter), for the fault record
static uint64_t gw448_now() { return static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count()); }
static std::atomic<const char*> g_gw448_where {nullptr};
static std::atomic<int>         g_gw448_arg {-1};
static std::atomic<uint64_t>    g_gw448_since {0};
static std::atomic<uint64_t>    g_gw448_eq_since {0}; // 0: no title thread waits for its event queue now
static std::atomic<long>        g_gw448_eq_tid {0};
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
		prev_since = g_gw448_since.exchange(gw448_now());
	}
	~Gw448() {
		if (!mine) return;
		g_gw448_where = prev;
		g_gw448_arg   = prev_arg;
		g_gw448_since = prev_since;
	}
};
struct Gw448Eq { // tag gw448b: any thread
	Gw448Eq() {
		g_gw448_eq_tid   = static_cast<long>(syscall(SYS_gettid));
		g_gw448_eq_since = gw448_now();
	}
	~Gw448Eq() { g_gw448_eq_since = 0; }
};
static void gw448_line() { // the fault's line: where the game thread waits now, and whether a title thread waits for its events
	const char*    w  = g_gw448_where.load();
	const uint64_t t0 = g_gw448_since.load(), now = gw448_now(), e0 = g_gw448_eq_since.load();
	char           eq[160];
	if (e0 != 0) std::snprintf(eq, sizeof eq, "; title thread %ld waits for its GPU event queue (kevent) for %.3f s", g_gw448_eq_tid.load(), static_cast<double>(now - e0) / 1e9);
	else std::snprintf(eq, sizeof eq, "; no title thread waits for its GPU event queue");
	if (w == nullptr) std::fprintf(stderr, "[bc5] exp 0448 (tag gw448): at the fault the game thread is in none of the named waits%s\\n", eq);
	else std::fprintf(stderr, "[bc5] exp 0448 (tag gw448): at the fault the game thread waits in %s (%d) for %.3f s%s\\n", w, g_gw448_arg.load(), t0 != 0 ? static_cast<double>(now - t0) / 1e9 : 0.0, eq);
	std::fflush(stderr);
}
''')
# the new places
rep('static void wait_reg_mem(const uint32_t* p, bool is64) {\n',
    'static void wait_reg_mem(const uint32_t* p, bool is64) {\n\tconst Direct::Gw448 gw448("a soft-CP wait served on the CPU"); // exp 0448 (tag gw448b)\n')
rep('static void direct_sync_one(DState& S, bool force) {\n',
    'static void direct_sync_one(DState& S, bool force) {\n\tconst Gw448 gw448("the import of the title\'s memory (direct_sync_one)", force ? 1 : 0); // exp 0448 (tag gw448b)\n')
rep('static void sync_mappings(bool force = false, bool urgent = false, bool must = false) { // must (exp 0415, as415): after -EFAULT, never left out\n',
    'static void sync_mappings(bool force = false, bool urgent = false, bool must = false) { // must (exp 0415, as415): after -EFAULT, never left out\n\tconst Gw448 gw448("sync_mappings", force ? 1 : 0); // exp 0448 (tag gw448b)\n')
rep('static void chain_flush(int why) {\n', 'static void chain_flush(int why) {\n\tconst Gw448 gw448("the chain\'s flush", why); // exp 0448 (tag gw448b)\n')
rep('''static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {
	t_cq_class = 0;''', '''static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {
	const Gw448 gw448("submit_now (a submission to the kernel)", ring); // exp 0448 (tag gw448b)
	t_cq_class = 0;''')
rep('''		const uint64_t t_eq = Bc5Gc::SoftCp::now_ns();
		if (timeout != nullptr && (EQ::Bc5EqueueFixes0405() & BC5_EQ_FIX_G1_0405) != 0) {''',
    '''		const uint64_t t_eq = Bc5Gc::SoftCp::now_ns();
		const Bc5Gc::Direct::Gw448Eq gw448eq; // exp 0448 (tag gw448b): the title waits for its GPU events
		if (timeout != nullptr && (EQ::Bc5EqueueFixes0405() & BC5_EQ_FIX_G1_0405) != 0) {''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf6k: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
