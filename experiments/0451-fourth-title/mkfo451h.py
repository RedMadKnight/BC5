# BC5 exp 0451 (tags fo451, ws451): u33's host part, src/libs/bc5LleAgc.cpp after mkvu451h.py.
# usage: python3 -I mkfo451h.py <src/libs/bc5LleAgc.cpp after mkvu451h.py> <out>
#
# fo451, the fix (normal and lean; BC5_0451_FLIP_WAIT_NO_FLUSH_LOCK=1, off unless "1"): F957's sixth item. A chain's
# flip-label wait (fw448_wait, and the vl439 piece waits served on the CPU) ran with the slot's flush lock held, so any
# other submit of that slot (the title's own thread among them) blocked on a sleeping holder for 100-300 ms (u32's lk451).
# With the switch the waiting thread lets the flush lock go for the time of the wait and takes it back after. The
# chain order the lock kept is kept by an owner word per slot: the thread inside chain_submit owns its slot until its
# chain is submitted; another thread that takes the flush lock meanwhile sees the owner and lets the lock go again:
#   - the watchdog's submit (why 9) and the owner's end-of-call flush (why 0, 10) leave the chain open, in order, as
#     fw451's try_lock already does; the owner's end wakes the watchdog, which submits it after;
#   - every other flush (it needs its chain on the GPU before it goes on) waits on the slot's condition variable, not on
#     the lock, and tries again.
# The watchdog does not count a slot with an owner as due (no spin while it waits).
#
# ws451, a catcher (normal only; BC5_0451_THREAD_SWEEP=1): at the stall, before every other dump, each thread of the
# process twice 300 ms apart: its name, state and kernel wait channel (/proc/self/task/<tid>/stat and wchan, no root
# needed), and the CPU ticks it used between the two reads; the fo451 counts. After vu451's dump: sa451's AMM record
# (libAmpr.cpp, mksa451.py) and every guest thread's last and current sync call (pd451's who, 60-s window).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r (%d)" % (n, old[:100], t.count(old))
    t = t.replace(old, new)


# --- fo451: the switch and the release around the waits, before fw448_wait
FO = r"""// exp 0451 (tag fo451): see mkfo451h.py
static bool fo451_on() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_FLIP_WAIT_NO_FLUSH_LOCK");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		std::fprintf(stderr, "[bc5] exp 0451 (tag fo451): BC5_0451_FLIP_WAIT_NO_FLUSH_LOCK=%d (a chain's flip-label wait lets the slot's flush lock go; the order is kept by the slot's owner word)\n", v ? 1 : 0);
#endif
		return v;
	}();
	return b;
}
static int  fo451_release(void** slot);      // defined with the chain slots, below
static void fo451_reacquire(void* slot, int d);
struct Fo451Out { // the slot's flush lock let go for the time of a flip-label wait (only by the slot's owner)
	void* s = nullptr;
	int   d = 0;
	explicit Fo451Out(bool need) {
		if (need && fo451_on()) d = fo451_release(&s);
	}
	~Fo451Out() {
		if (s != nullptr) fo451_reacquire(s, d);
	}
	Fo451Out(const Fo451Out&)            = delete;
	Fo451Out& operator=(const Fo451Out&) = delete;
};
"""
a = "// a flip label's wait, until the label satisfies it (VideoOut's clear after the flip); no bound, no forced clear\nstatic void fw448_wait("
sub(a, FO + a)
sub("\tsg448_hold_point(); // exp 0448 (tag sg448)\n\tif (wait_satisfied(p, is64)) return;\n\tconst uint64_t tw = SoftCp::now_ns();\n",
    "\tsg448_hold_point(); // exp 0448 (tag sg448)\n\tif (wait_satisfied(p, is64)) return;\n\tconst Fo451Out fo451_out_(true); // exp 0451 (tag fo451)\n\tconst uint64_t tw = SoftCp::now_ns();\n")
# both vl439 piece waits (the pre-lock copy of fl451 and the in-lock one)
pw = "\t\t\t\t\t\tsg448_hold_point(); // exp 0448 (tag sg448)\n\t\t\t\t\t\tconst size_t   idx = static_cast<size_t>((label - l0) / sizeof(uint64_t));\n"
sub(pw, pw + "\t\t\t\t\t\tconst Fo451Out fo451_out_(g_flip_pending[idx].load() > 0 || !wait_satisfied(p, is64)); // exp 0451 (tag fo451)\n", 2)
# the slot's owner word
sub("\tint                          sg448_idx = -1; // exp 0448 (tag sg448): its word in g_sg448_gate\n",
    "\tint                          sg448_idx = -1; // exp 0448 (tag sg448): its word in g_sg448_gate\n"
    "\tstd::atomic<pid_t>           fo451_owner {0}; // exp 0451 (tag fo451): the thread inside chain_submit for this slot (0: none)\n"
    "\tstd::mutex                   fo451_mu;        // exp 0451 (tag fo451): with fo451_cv, a later flush waits for the owner's end\n"
    "\tstd::condition_variable      fo451_cv;\n")
FOD = r"""static void chainwd_wake(); // exp 0451 (tag fo451): defined below
static std::atomic<uint64_t> g_fo451_out {0}, g_fo451_defer {0}, g_fo451_wait {0}; // exp 0451 (tag fo451)
extern "C" unsigned long long bc5_fo451_counts(unsigned long long* defer, unsigned long long* wait) {
	if (defer != nullptr) *defer = g_fo451_defer.load();
	if (wait != nullptr) *wait = g_fo451_wait.load();
	return g_fo451_out.load();
}
static pid_t fo451_tid() {
	static thread_local const pid_t v = static_cast<pid_t>(syscall(SYS_gettid));
	return v;
}
static int fo451_release(void** slot) { // only the slot's owner, only while it holds the flush lock: let it go whole
	*slot              = nullptr;
	ChainSlot* const c = t_f16_slot;
	if (c == nullptr) return 0;
	const pid_t me = fo451_tid();
	if (c->fo451_owner.load() != me) return 0;
	auto* h = c->flush_mu.native_handle();
	if (h->__data.__owner != me) return 0;
	const int d = static_cast<int>(h->__data.__count);
	for (int i = 0; i < d; i++) c->flush_mu.unlock();
	*slot = c;
	g_fo451_out++;
	return d;
}
static void fo451_reacquire(void* slot, int d) {
	auto* c = static_cast<ChainSlot*>(slot);
	for (int i = 0; i < d; i++) c->flush_mu.lock();
}
struct Fo451Busy { // the owner word of chain_submit's slot, from after the flush lock to the end of the submission
	ChainSlot* s = nullptr;
	void take(ChainSlot& c, pid_t me) {
		pid_t z = 0;
		if (c.fo451_owner.compare_exchange_strong(z, me)) s = &c;
	}
	~Fo451Busy() {
		if (s == nullptr) return;
		s->fo451_owner.store(0);
		{
			std::lock_guard l(s->fo451_mu);
		}
		s->fo451_cv.notify_all();
		chainwd_wake(); // a chain left open meanwhile is due
	}
};
"""
a = "static thread_local ChainSlot*  t_f16_slot = nullptr; // exp 0430 F16: the slot whose chain this thread's submit_now carries\n"
sub(a, a + FOD)
# chain_submit: after the flush lock, the owner word
sub("\t} else {\n\t\torder.lock();\n\t}\n",
    "\t} else {\n\t\torder.lock();\n\t}\n"
    "\tFo451Busy fo451_busy_; // exp 0451 (tag fo451): made after `order`, so it ends before the flush lock is let go\n"
    "\tif (fo451_on()) {\n"
    "\t\tconst pid_t me = fo451_tid();\n"
    "\t\tfor (;;) {\n"
    "\t\t\tconst pid_t o = s.fo451_owner.load();\n"
    "\t\t\tif (o == 0 || o == me) break;\n"
    "\t\t\torder.unlock(); // an earlier chain of this slot is in its flip-label wait without the lock\n"
    "\t\t\tif (foreign || why == 0 || why == 10) { // the chain stays open in order; the owner's end wakes the watchdog\n"
    "\t\t\t\tg_fo451_defer++;\n"
    "\t\t\t\treturn;\n"
    "\t\t\t}\n"
    "\t\t\tg_fo451_wait++;\n"
    "\t\t\t{\n"
    "\t\t\t\tstd::unique_lock l(s.fo451_mu);\n"
    "\t\t\t\ts.fo451_cv.wait_for(l, std::chrono::milliseconds(1), [&] { return s.fo451_owner.load() == 0; });\n"
    "\t\t\t}\n"
    "\t\t\torder.lock();\n"
    "\t\t}\n"
    "\t\tfo451_busy_.take(s, me);\n"
    "\t}\n")
# chainwd: a slot with an owner is not due (it would spin)
sub("if (!s->c.segs.empty() && !s->in_submit && s->hold.empty() && s->open_ns + chain_hold_ns() < deadline)",
    "if (!s->c.segs.empty() && !s->in_submit && s->hold.empty() && s->fo451_owner.load() == 0 && s->open_ns + chain_hold_ns() < deadline)")
sub("due = !s->c.segs.empty() && !s->in_submit && s->hold.empty() && SoftCp::now_ns() >= s->open_ns + chain_hold_ns();",
    "due = !s->c.segs.empty() && !s->in_submit && s->hold.empty() && s->fo451_owner.load() == 0 && SoftCp::now_ns() >= s->open_ns + chain_hold_ns(); // exp 0451 (tag fo451)")

# --- ws451: the thread sweep, in SoftCp before pd451's namespace (normal only)
WS = r"""#ifndef BC5_LEAN // exp 0451 (tag ws451): see mkfo451h.py
extern "C" __attribute__((weak)) unsigned long long bc5_fo451_counts(unsigned long long* defer, unsigned long long* wait);
extern "C" __attribute__((weak)) void               bc5_sa451_dump(FILE* f); // libAmpr.cpp, mksa451.py
namespace ws451 {
static bool on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_THREAD_SWEEP");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag ws451): BC5_0451_THREAD_SWEEP=1 (at the stall: every thread's state, kernel wait channel and CPU ticks, twice 300 ms apart; sa451's AMM record; each guest thread's sync call)\n");
		return b;
	}();
	return v;
}
struct T {
	int                tid = 0;
	char               comm[32] {}, st = '?', wchan[64] {};
	unsigned long long ticks = 0;
};
static void read_all(std::vector<T>& v) {
	v.clear();
	DIR* d = opendir("/proc/self/task");
	if (d == nullptr) return;
	while (dirent* e = readdir(d)) {
		if (e->d_name[0] < '0' || e->d_name[0] > '9') continue;
		T    x;
		char p[96], b[1024];
		x.tid = std::atoi(e->d_name);
		std::snprintf(p, sizeof p, "/proc/self/task/%d/stat", x.tid);
		if (FILE* f = std::fopen(p, "r")) {
			const size_t n = std::fread(b, 1, sizeof b - 1, f);
			std::fclose(f);
			b[n]            = 0;
			const char* l   = std::strchr(b, '(');
			const char* r   = std::strrchr(b, ')');
			if (l != nullptr && r != nullptr && r > l) {
				std::snprintf(x.comm, sizeof x.comm, "%.*s", static_cast<int>(r - l - 1), l + 1);
				unsigned long long ut = 0, stt = 0;
				char               s = '?';
				// after ")": state(3) ppid pgrp session tty tpgid flags minflt cminflt majflt cmajflt utime(14) stime(15)
				if (std::sscanf(r + 2, "%c %*d %*d %*d %*d %*d %*u %*u %*u %*u %*u %llu %llu", &s, &ut, &stt) == 3) x.st = s, x.ticks = ut + stt;
			}
		}
		std::snprintf(p, sizeof p, "/proc/self/task/%d/wchan", x.tid);
		if (FILE* f = std::fopen(p, "r")) {
			const size_t n = std::fread(x.wchan, 1, sizeof x.wchan - 1, f);
			std::fclose(f);
			x.wchan[n] = 0;
		}
		v.push_back(x);
	}
	closedir(d);
}
static void sweep(FILE* f) {
	static std::atomic<bool> done {false};
	if (!on() || done.exchange(true)) return;
	std::vector<T> a, b;
	read_all(a);
	std::this_thread::sleep_for(std::chrono::milliseconds(300));
	read_all(b);
	unsigned long long dfr = 0, wt = 0, out = 0;
	if (bc5_fo451_counts != nullptr) out = bc5_fo451_counts(&dfr, &wt);
	std::fprintf(f, "[bc5] exp 0451 (tag ws451): stall: %zu threads, read twice 300 ms apart (state, kernel wait channel, CPU ticks used between); fo451: %llu waits let the flush lock go, %llu flushes left open, %llu waited for the owner\n",
	             b.size(), out, dfr, wt);
	for (const T& y: b) {
		const T* x = nullptr;
		for (const T& z: a)
			if (z.tid == y.tid) x = &z;
		std::fprintf(f, "[bc5] exp 0451 (tag ws451):   tid %d %s: %c %s -> %c %s, %lld ticks\n", y.tid, y.comm, x != nullptr ? x->st : '-', x != nullptr && x->wchan[0] != 0 ? x->wchan : "-", y.st,
		             y.wchan[0] != 0 ? y.wchan : "-", x != nullptr ? static_cast<long long>(y.ticks) - static_cast<long long>(x->ticks) : -1ll);
	}
	std::fflush(f);
}
} // namespace ws451
#endif
"""
sub("namespace pd451 { // exp 0451 (tag pd451): see mkpd451h.py\n", WS + "namespace pd451 { // exp 0451 (tag pd451): see mkpd451h.py\n")
assert "#include <dirent.h>" in t  # exp 0439's xw439 has it
d = "\t::Libs::Bc5Gc::SoftCp::pd451::dump(stderr); // exp 0451 (tag pd451): first, once\n"
sub(d, "#ifndef BC5_LEAN\n\t::Libs::Bc5Gc::SoftCp::ws451::sweep(stderr); // exp 0451 (tag ws451): before every other dump, once\n#endif\n" + d, 2)
v = "\tif (::Libs::Bc5Gc::SoftCp::bc5_vu451_dump != nullptr) ::Libs::Bc5Gc::SoftCp::bc5_vu451_dump(stderr); // exp 0451 (tag vu451)\n"
sub(v, v + "#ifndef BC5_LEAN\n\tif (::Libs::Bc5Gc::SoftCp::ws451::on() && ::Libs::Bc5Gc::SoftCp::bc5_sa451_dump != nullptr) ::Libs::Bc5Gc::SoftCp::bc5_sa451_dump(stderr); // exp 0451 (tag sa451)\n"
    "\tif (::Libs::Bc5Gc::SoftCp::ws451::on()) { // exp 0451 (tag ws451): each guest thread's last and current sync call, 60-s window, once\n"
    "\t\tstatic std::atomic<bool> ws451_who {false};\n"
    "\t\tstatic char              ws451_buf[262144];\n"
    "\t\tif (!ws451_who.exchange(true) && ::Libs::Bc5Gc::SoftCp::bc5_pd451_who != nullptr) {\n"
    "\t\t\ttimespec ts {};\n"
    "\t\t\tclock_gettime(CLOCK_MONOTONIC, &ts);\n"
    "\t\t\tconst unsigned long long now = static_cast<unsigned long long>(ts.tv_sec) * 1000000000ull + static_cast<unsigned long long>(ts.tv_nsec);\n"
    "\t\t\t::Libs::Bc5Gc::SoftCp::bc5_pd451_who(now, 60000000000ull, ws451_buf, sizeof ws451_buf);\n"
    "\t\t\tfor (char* p = ws451_buf; p != nullptr && *p != 0;) { // one guest thread per line\n"
    "\t\t\t\tchar* q = std::strstr(p + 1, \" [\");\n"
    "\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag ws451): who:%.*s\\n\", q != nullptr ? static_cast<int>(q - p) : static_cast<int>(std::strlen(p)), p);\n"
    "\t\t\t\tp = q;\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "\t}\n#endif\n", 2)
open(out, "wb").write(t.encode("utf-8"))
print("fo451h: flip-label waits without the slot's flush lock (switch); ws451's thread sweep, sa451's dump and the guest threads' calls at the stall")
