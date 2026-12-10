# BC5 exp 0451 (tags fl451, lk451): u31's host part, src/libs/bc5LleAgc.cpp after mkpd451h.py. Normal and lean.
# usage: python3 -I mkfl451h.py <src/libs/bc5LleAgc.cpp after mkpd451h.py> <out>
# Why (u30b): a cycle inside BC5. bc5-chainwd submitted the render thread's chain; submit_now took the device lock
# (g_dev_mutex), then served a dcb piece's flip-label wait on the CPU (vl439 b, fl448's "until the queued flip is done"),
# polling every 50 us for 4.4 s. The flip retires only when the gfx job runs; the gfx job waits for the frame's compute
# labels; the compute IBs of guest queues 0, 8 and 32 stood in bc5-ring, which waited for the device lock. The chain
# watchdog also held the chain-list lock (g_chains_mu) and the slot's flush lock the whole time. F957's class.
# The console's CP waits for the label on the GPU and holds nothing the other queues need. Here the flip labels are
# written by BC5's soft CP on the CPU (write_timestamp_or_data's flip markers, fs448/fm448), so a GPU-side wait would
# race those writes: the wait stays on the CPU, without the locks.
# BC5_0451_FLIP_WAIT_UNLOCKED=1 (fl451; off by default, normal and lean):
#   - submit_now serves the pieces' flip-label waits before it takes the ring and device locks (the same code as
#     vl439 b, on a fresh mapping snapshot), and skips the in-lock copy;
#   - bc5-chainwd submits due chains without g_chains_mu: it copies the list under it and holds a lock of its own
#     (g_fl451_wd_mu) while it submits, which a slot's destructor takes before it leaves the list, so no slot is freed
#     under the watchdog.
#   The slot's flush lock stays held: it keeps a slot's chains in order, and only the slot's own thread waits on it.
# BC5_0451_LOCK_SLEEP=1 (lk451; normal only, a catcher): a thread samples every 10 ms who holds g_dev_mutex,
#   g_chains_mu and each slot's flush lock; a holder that has kept one for 100 ms or more and is asleep gets a line
#   (the lock, the holder, how long, its wchan, every lock of these it holds) and its stack, taken in the thread itself
#   (SIGRTMIN+13, backtrace(), module+offset: eu-addr2line names them). mo451's stall record also takes the stack of
#   the device lock's holder this way (u30b: eu-stack did not reach bc5-chainwd in 5 s).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("#include <signal.h>       // exp 0439 (tag xw439): SIGRTMIN+7\n",
    "#include <signal.h>       // exp 0439 (tag xw439): SIGRTMIN+7\n"
    "#include <execinfo.h>     // exp 0451 (tag lk451): backtrace\n"
    "#include <dlfcn.h>        // exp 0451 (tag lk451): dladdr\n")

# --- the switch and the watchdog's own lock, before chainwd ---
sub("static void chainwd_thread() {\n",
    r"""static bool fl451_on() { // exp 0451 (tag fl451): see mkfl451h.py
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_FLIP_WAIT_UNLOCKED");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		std::fprintf(stderr, "[bc5] exp 0451 (tag fl451): BC5_0451_FLIP_WAIT_UNLOCKED=%d (a piece's flip-label wait served before the device lock; the chain watchdog submits without the chain-list lock)\n", v ? 1 : 0);
#endif
		return v;
	}();
	return b;
}
static std::mutex g_fl451_wd_mu; // exp 0451 (tag fl451): held by the chain watchdog while it submits; a slot's destructor takes it first
static void chainwd_thread() {
""")
sub("""		std::lock_guard lk(g_chains_mu);
		for (ChainSlot* s: g_chains) {
			bool due = false;
""", """		std::unique_lock        fl451_wd(g_fl451_wd_mu, std::defer_lock); // exp 0451 (tag fl451)
		std::unique_lock        lk(g_chains_mu, std::defer_lock);
		std::vector<ChainSlot*> fl451_list;
		if (fl451_on()) {
			fl451_wd.lock();
			std::lock_guard cl(g_chains_mu);
			fl451_list = g_chains;
		} else {
			lk.lock();
			fl451_list = g_chains;
		}
		for (ChainSlot* s: fl451_list) {
			bool due = false;
""")
sub("""	std::lock_guard lk(g_chains_mu);
	std::erase(g_chains, this);
""", """	std::lock_guard fl451_wd(g_fl451_wd_mu); // exp 0451 (tag fl451): not while the watchdog submits (lock order: it, then g_chains_mu)
	std::lock_guard lk(g_chains_mu);
	std::erase(g_chains, this);
""")

# --- the catcher, after mo451_owner_of ---
LK = r"""#ifndef BC5_LEAN // exp 0451 (tag lk451): see mkfl451h.py
namespace lk451 {
static bool on() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_LOCK_SLEEP");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
		if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag lk451): BC5_0451_LOCK_SLEEP=1 (a holder of g_dev_mutex, g_chains_mu or a slot's flush lock asleep 100 ms or more: the line and its stack)\n");
		return v;
	}();
	return b;
}
static std::atomic<int> g_req {-1}, g_n {-1};
static void*            g_bt[48];
static void handler(int) {
	if (static_cast<int>(syscall(SYS_gettid)) != g_req.load()) return;
	const int n = backtrace(g_bt, 48);
	g_n.store(n);
}
static void comm_of(int tid, char* cm, size_t n, char* wchan, size_t wn, char* st) {
	char p[64];
	std::snprintf(cm, n, "?"), std::snprintf(wchan, wn, "?"), *st = '?';
	std::snprintf(p, sizeof p, "/proc/self/task/%d/comm", tid);
	if (FILE* c = std::fopen(p, "r")) {
		if (std::fgets(cm, static_cast<int>(n), c) != nullptr) cm[std::strcspn(cm, "\n")] = 0;
		std::fclose(c);
	}
	std::snprintf(p, sizeof p, "/proc/self/task/%d/wchan", tid);
	if (FILE* c = std::fopen(p, "r")) {
		if (std::fgets(wchan, static_cast<int>(wn), c) == nullptr) std::snprintf(wchan, wn, "?");
		std::fclose(c);
	}
	std::snprintf(p, sizeof p, "/proc/self/task/%d/stat", tid);
	if (FILE* c = std::fopen(p, "r")) {
		char b[512];
		if (std::fgets(b, sizeof b, c) != nullptr) {
			const char* q = std::strrchr(b, ')');
			if (q != nullptr && q[1] == ' ') *st = q[2];
		}
		std::fclose(c);
	}
}
static void stack_of(int tid, const char* why) { // the thread's own backtrace, taken in it by a signal
	if (tid <= 0) return;
	static std::mutex m;
	std::lock_guard   l(m);
	static const bool inst = [] {
		void* d[2];
		backtrace(d, 2); // loads the unwinder here, not in the handler
		struct sigaction sa {};
		sa.sa_handler = handler;
		sa.sa_flags   = SA_RESTART;
		sigemptyset(&sa.sa_mask);
		return sigaction(SIGRTMIN + 13, &sa, nullptr) == 0;
	}();
	char cm[32], wc[96], st;
	comm_of(tid, cm, sizeof cm, wc, sizeof wc, &st);
	if (!inst) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag lk451): %s: tid %d (%s): no handler, no stack\n", why, tid, cm);
		return;
	}
	g_n.store(-1);
	g_req.store(tid);
	if (syscall(SYS_tgkill, getpid(), tid, SIGRTMIN + 13) != 0) {
		g_req.store(-1);
		std::fprintf(stderr, "[bc5] exp 0451 (tag lk451): %s: tid %d (%s): tgkill failed (errno %d)\n", why, tid, cm, errno);
		return;
	}
	for (int w = 0; w < 250 && g_n.load() < 0; w++) std::this_thread::sleep_for(std::chrono::microseconds(200));
	const int n = g_n.load();
	g_req.store(-1);
	if (n < 0) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag lk451): %s: tid %d (%s): no answer in 50 ms\n", why, tid, cm);
		return;
	}
	std::string s;
	for (int i = 0; i < n; i++) {
		Dl_info d {};
		char    b[200];
		if (dladdr(g_bt[i], &d) != 0 && d.dli_fname != nullptr) {
			const char* base = std::strrchr(d.dli_fname, '/');
			std::snprintf(b, sizeof b, " #%d %s+0x%llx%s%s", i, base != nullptr ? base + 1 : d.dli_fname,
			              static_cast<unsigned long long>(reinterpret_cast<uintptr_t>(g_bt[i]) - reinterpret_cast<uintptr_t>(d.dli_fbase)), d.dli_sname != nullptr ? " " : "",
			              d.dli_sname != nullptr ? d.dli_sname : "");
		} else {
			std::snprintf(b, sizeof b, " #%d 0x%llx", i, static_cast<unsigned long long>(reinterpret_cast<uintptr_t>(g_bt[i])));
		}
		s += b;
	}
	std::fprintf(stderr, "[bc5] exp 0451 (tag lk451): %s: stack of tid %d (%s, state %c, wchan %s):%s\n", why, tid, cm, st, wc, s.c_str());
	std::fflush(stderr);
}
struct Hold {
	int      owner = 0;
	uint64_t since = 0;
	bool     said  = false;
};
static void loop() {
	pthread_setname_np(pthread_self(), "bc5-lk451");
	std::map<const void*, Hold> h;
	uint64_t                    lines = 0;
	for (;;) {
		std::this_thread::sleep_for(std::chrono::milliseconds(10));
		struct Cur {
			const void* key;
			std::string name;
			int         owner;
		};
		std::vector<Cur> cur;
		cur.push_back({&g_dev_mutex, "g_dev_mutex", mo451_owner_of(g_dev_mutex)});
		cur.push_back({&g_chains_mu, "g_chains_mu", mo451_owner_of(g_chains_mu)});
		{
			std::unique_lock cl(g_chains_mu, std::try_to_lock); // the slots only while none can leave the list
			if (cl.owns_lock())
				for (ChainSlot* s: g_chains) cur.push_back({&s->flush_mu, "the flush lock of tid " + std::to_string(static_cast<int>(s->xw_tid)), mo451_owner_of(s->flush_mu)});
		}
		const uint64_t now = SoftCp::now_ns();
		for (const Cur& c: cur) {
			Hold& x = h[c.key];
			if (c.owner == 0) {
				x = Hold {};
				continue;
			}
			if (c.owner != x.owner) {
				x.owner = c.owner, x.since = now, x.said = false;
				continue;
			}
			if (x.said || now - x.since < 100'000'000ull || lines >= 32) continue;
			char cm[32], wc[96], st;
			comm_of(c.owner, cm, sizeof cm, wc, sizeof wc, &st);
			if (st != 'S' && st != 'D') continue; // running: not a sleep
			x.said = true;
			lines++;
			std::string held;
			for (const Cur& o: cur)
				if (o.owner == c.owner) held += (held.empty() ? "" : ", ") + o.name;
			std::fprintf(stderr, "[bc5] exp 0451 (tag lk451): %s held %.1f ms by tid %d (%s), asleep (state %c, wchan %s); it holds: %s\n", c.name.c_str(), static_cast<double>(now - x.since) / 1e6,
			             c.owner, cm, st, wc, held.c_str());
			stack_of(c.owner, "a lock holder asleep");
		}
	}
}
static void start() {
	if (!on()) return;
	static std::once_flag once;
	std::call_once(once, [] { std::thread(loop).detach(); });
}
} // namespace lk451
#endif
static void u26_stall(uint64_t label) {
"""
sub("static void u26_stall(uint64_t label) {\n", LK)
# mo451's record: the device lock's holder, from inside it
sub("""		std::fflush(stderr);
		const char* home = std::getenv("HOME");
		if (home != nullptr) {
			char              path[256];
			const std::time_t tt = std::time(nullptr);
			std::tm           tmv {};
			localtime_r(&tt, &tmv);
			std::snprintf(path, sizeof path, "%s/bc5-data/captures/faults/mo451-""",
    """		std::fflush(stderr);
		if (lk451::on()) { // exp 0451 (tag lk451): the stacks of the holders, from inside them (eu-stack below may not reach them)
			lk451::stack_of(mo451_owner_of(g_dev_mutex), "mo451's stall, the holder of g_dev_mutex");
			if (mo451_owner_of(g_chains_mu) != mo451_owner_of(g_dev_mutex)) lk451::stack_of(mo451_owner_of(g_chains_mu), "mo451's stall, the holder of g_chains_mu");
		}
		const char* home = std::getenv("HOME");
		if (home != nullptr) {
			char              path[256];
			const std::time_t tt = std::time(nullptr);
			std::tm           tmv {};
			localtime_r(&tt, &tmv);
			std::snprintf(path, sizeof path, "%s/bc5-data/captures/faults/mo451-""")

# --- the pieces' flip-label waits before the locks ---
a = t.index("{ // exp 0439 (tag vl439 b, BC5_0439_FLIP_LABEL_PIECES=1)")
a = t.rindex("\n", 0, a) + 1
end_mark = "\t\t\tfor (size_t k = 0; k < cr.pieces.size(); k++)\n\t\t\t\tbc5::fp439::walk("
b = t.index(end_mark, a)
block = t[a:b]
assert block.count("for (size_t k = 1; vlb && k < cr.pieces.size(); k++) {") == 1
sub(block, block.replace("for (size_t k = 1; vlb && k < cr.pieces.size(); k++) {",
                         "for (size_t k = 1; vlb && !fl451_pre && k < cr.pieces.size(); k++) { // exp 0451 (tag fl451): served before the locks"))
PRE = ("\tbool fl451_pre = false; // exp 0451 (tag fl451): the pieces' flip-label waits, before the ring and device locks\n"
       "\tif (fl451_on() && g_dev != nullptr) {\n"
       "\t\tconst auto fl451_maps = g_dev->sorted_mappings(); // not under g_dev_mutex: it is not taken yet\n"
       "\t\tif (fl451_maps) {\n"
       "\t\t\tconst auto cr = c105_collect(ib, num_dwords, *fl451_maps);\n"
       + block +
       "\t\t\tfl451_pre = true;\n"
       "\t\t}\n"
       "\t}\n"
       "#ifndef BC5_LEAN\n"
       "\tlk451::start(); // exp 0451 (tag lk451)\n"
       "#endif\n")
sub("	xw_mark(\"the ring mutex (su436)\"); // exp 0439 (tag xw439)\n",
    PRE + "	xw_mark(\"the ring mutex (su436)\"); // exp 0439 (tag xw439)\n")
open(out, "wb").write(t.encode("utf-8"))
print("fl451h: the pieces' flip-label waits before the device lock, the watchdog without the chain-list lock (BC5_0451_FLIP_WAIT_UNLOCKED); lk451's catcher (BC5_0451_LOCK_SLEEP)")
