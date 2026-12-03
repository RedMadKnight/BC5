#!/usr/bin/env python3
# bake 0448f (b): gw448 per thread (tag gw448c), after the first title's 13:20 stop: the hung gfx job came from the
# bc5-ring thread (the doorbell consumer: the title's ring path on /dev/gc), which gw448 never recorded: it kept ONE slot
# for "the game thread", taken as on_game_thread() (t_cq == 0), which also holds for the completion threads, whose soft-CP
# waits would overwrite it. Now each thread that enters a named wait gets a slot of its own (32 slots; the thread id and
# its name in the record), and the fault's lines list every thread standing in a named wait, the bc5-ring thread
# included. The event-queue slot (gw448b) stays. Both builds; the record's lines only.
#   mkf6l.py <unit after mkf6k.py (ee3dbaa5)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'ee3dbaa5', 'not the unit after mkf6k.py'
s = raw.decode('utf-8', 'surrogateescape')
a = s.index('static std::atomic<const char*> g_gw448_where {nullptr};\n')
b = s.index('struct Gw448Eq { // tag gw448b: any thread\n', a)
s = s[:a] + '''static std::atomic<uint64_t>    g_gw448_eq_since {0}; // 0: no title thread waits for its event queue now
static std::atomic<long>        g_gw448_eq_tid {0};
struct Gw448Slot { // exp 0448 (tag gw448c): one thread's named wait
	std::atomic<long>        tid {0};
	std::atomic<const char*> where {nullptr};
	std::atomic<int>         arg {-1};
	std::atomic<uint64_t>    since {0};
};
static Gw448Slot g_gw448[32];
static Gw448Slot* gw448_slot() {
	static thread_local Gw448Slot* mine = [] {
		const long t = static_cast<long>(syscall(SYS_gettid));
		for (Gw448Slot& x: g_gw448) {
			long z = 0;
			if (x.tid.compare_exchange_strong(z, t)) return &x;
		}
		return static_cast<Gw448Slot*>(nullptr); // more than 32 threads: this one is not recorded
	}();
	return mine;
}
struct Gw448 {
	Gw448Slot*  s = nullptr;
	const char* prev = nullptr;
	int         prev_arg = -1;
	uint64_t    prev_since = 0;
	explicit Gw448(const char* where, int arg = -1) : s(gw448_slot()) {
		if (s == nullptr) return;
		prev       = s->where.exchange(where);
		prev_arg   = s->arg.exchange(arg);
		prev_since = s->since.exchange(gw448_now());
	}
	~Gw448() {
		if (s == nullptr) return;
		s->where = prev;
		s->arg   = prev_arg;
		s->since = prev_since;
	}
};
''' + s[b:]
a = s.index('static void gw448_line() {')
b = s.index('\n}\n', a) + 3
s = s[:a] + '''static void gw448_line() { // the fault's lines: every thread standing in a named wait, and the title's event-queue wait
	const uint64_t now = gw448_now(), e0 = g_gw448_eq_since.load();
	int            n   = 0;
	for (const Gw448Slot& x: g_gw448) {
		const char* w = x.where.load();
		const long  t = x.tid.load();
		if (w == nullptr || t == 0) continue;
		char comm[32] = "?";
		if (FILE* f = std::fopen(("/proc/self/task/" + std::to_string(t) + "/comm").c_str(), "r"); f != nullptr) {
			if (std::fgets(comm, sizeof comm, f) == nullptr) std::snprintf(comm, sizeof comm, "?");
			std::fclose(f);
		}
		for (char& c: comm) if (c == '\\n') c = 0;
		const uint64_t t0 = x.since.load();
		std::fprintf(stderr, "[bc5] exp 0448 (tag gw448): at the fault thread %ld (%s) waits in %s (%d) for %.3f s\\n", t, comm, w, x.arg.load(), t0 != 0 && now > t0 ? static_cast<double>(now - t0) / 1e9 : 0.0);
		n++;
	}
	if (n == 0) std::fprintf(stderr, "[bc5] exp 0448 (tag gw448): at the fault no thread stands in a named wait\\n");
	if (e0 != 0) std::fprintf(stderr, "[bc5] exp 0448 (tag gw448): title thread %ld waits for its GPU event queue (kevent) for %.3f s\\n", g_gw448_eq_tid.load(), static_cast<double>(now - e0) / 1e9);
	else std::fprintf(stderr, "[bc5] exp 0448 (tag gw448): no title thread waits for its GPU event queue\\n");
	std::fflush(stderr);
}
''' + s[b:]
assert 'g_gw448_where' not in s and 'g_gw448_since' not in s, 'old slot names left'
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf6l: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
