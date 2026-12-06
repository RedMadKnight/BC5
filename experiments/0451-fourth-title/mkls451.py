# BC5 exp 0451 (tag ls451): the loading-stall catcher (u23, normal only), and sw451's call into the backend's pi451.
# usage: python3 -I mkls451.py <file> <out>, for each of (after the u22 chain):
#   src/kernel/pthread.cpp (after mksy451.py, mkpg451p.py, mkhd451p.py, mkcn451p.py): the catcher itself
#   src/kernel/semaphore.cpp, src/kernel/eventFlag.cpp (after mksy451.py): their sync calls in flight
#   src/kernel/eventQueue.cpp: sceKernelWaitEqueue in flight, sceKernelTriggerEvent as a signal
#   src/kernel/fileSystem.cpp (the tree's): read and pread in flight, and counted as file reads
#   src/libs/libAmpr.cpp (after mkam451.py ... mkq451.py): APR read commands counted; bc5_apr_heads0451
#   src/graphics/presentation/videoOut.cpp: each flip's surface sampled for content changes
#   src/libs/bc5LleAgc.cpp (after mkct451.py): sw451's stall also calls bc5_pi451_stall (the backend, mkpi451b.py)
#
# Found in u22a (RUNS.md): the fourth title showed its loading artwork from about 120 s to the end at 600 s, GPU 2-4 %,
# presenting at 30 fps. Nothing said what it waited for.
# BC5_0451_LOAD_STALL=1 (off unless "1"; lean: compiled out). From the first presented frame with content (a sample of
# 1024 qwords of the surface, not all zero), a thread (bc5-ls451) looks once a second. When 60 s pass with no change of
# that sample and no file read (guest read/pread, APR read command), or 120 s with no file read while frames change, it
# writes once, then the run goes on:
#  - every guest thread that has made a libkernel sync call: its host state and wchan, the call in flight (mutex,
#    rwlock, condition variable, semaphore, event flag, sleep, event-queue wait, file read), its object, for how long,
#    how many threads wait on the same object, and the last thread that signalled that object (unlock, signal,
#    broadcast, post, set, trigger), with its call and how long ago;
#  - every other host thread of the process: name, state, wchan;
#  - every APR and AMM queue: its size and up to three buffers from its head, each with the command it stands at.
# Every 30 s after the first frame with content: one status line (frames, time since a frame change and a file read).
# The hooks use sy451's wrappers (mksy451.py): with this word on they take the time stamp even with BC5_0451_SYNC_WATCH
# off, and record into sy451's rings only when that word is on.
import os
import re
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8").replace("\r\n", "\n")
base = os.path.basename(src)


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


G = "#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag ls451)"
DECL = G + """
extern "C" int  bc5_ls451_on();
extern "C" void bc5_ls451_begin(int kind, unsigned long long addr);
extern "C" void bc5_ls451_end();
extern "C" void bc5_ls451_read();
#endif
"""
RAII = G + """: a call in flight for the loading-stall catcher (mkls451.py)
struct Ls451Scope {
	bool on;
	Ls451Scope(int kind, unsigned long long addr, bool read): on(bc5_ls451_on() != 0) {
		if (on) {
			if (read) bc5_ls451_read();
			bc5_ls451_begin(kind, addr);
		}
	}
	~Ls451Scope() {
		if (on) bc5_ls451_end();
	}
	Ls451Scope(const Ls451Scope&)            = delete;
	Ls451Scope& operator=(const Ls451Scope&) = delete;
};
#endif
"""


def wraps():
    """sy451's wrappers: the call goes in flight before it starts and out of flight when it returns."""
    global t
    pat = re.compile(r"(\tconst unsigned long long sy451_t0 = bc5_sy451_t0\(\);\n)(\t[^\n]*;\n)(\tif \(sy451_t0 != 0\) \{\n)"
                     r"(\t\tbc5_sy451_rec\((\d+), (reinterpret_cast<unsigned long long>\(\w+\)|0ull), )")
    n = len(pat.findall(t))
    t = pat.sub(lambda m: m.group(1) + "\tif (sy451_t0 != 0) bc5_ls451_begin(%s, %s); // exp 0451 (tag ls451)\n" % (m.group(5), m.group(6))
                + m.group(2) + m.group(3) + "\t\tbc5_ls451_end(); // exp 0451 (tag ls451)\n" + m.group(4), t)
    sub('extern "C" unsigned long long bc5_sy451_t0();\n', 'extern "C" unsigned long long bc5_sy451_t0();\n'
        'extern "C" void bc5_ls451_begin(int kind, unsigned long long addr); // exp 0451 (tag ls451)\n'
        'extern "C" void bc5_ls451_end();\n')
    return n


CORE = r'''#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag ls451): the loading-stall catcher, see mkls451.py
extern "C" size_t bc5_apr_heads0451(char* out, size_t out_size); // libAmpr.cpp
static void Ls451Monitor();
static bool Ls451On() {
	static const bool on = [] {
		const char* e = std::getenv("BC5_0451_LOAD_STALL");
		const bool  b = (e != nullptr && e[0] == '1' && e[1] == 0);
		if (b) {
			std::fprintf(stderr, "[bc5] exp 0451 (tag ls451): BC5_0451_LOAD_STALL=1 (after the first frame with content: 60 s with no frame change and "
			                     "no file read, or 120 s with no file read: every thread's wait and the APR and AMM queues' heads, once)\n");
			std::thread(Ls451Monitor).detach();
		}
		return b;
	}();
	return on;
}
struct Ls451Thr {
	int                   tid = 0;
	int                   idx = 0;
	char                  name[16] {};
	std::atomic<uint32_t> kind {0xffffu};
	std::atomic<uint64_t> addr {0};
	std::atomic<uint64_t> t0 {0};
	std::atomic<uint64_t> calls {0};
};
constexpr int                 kLs451MaxThr = 2048;
static std::atomic<Ls451Thr*> g_ls451_thr[kLs451MaxThr];
static std::atomic<int>       g_ls451_nthr {0};
static thread_local Ls451Thr* t_ls451 = nullptr;
struct Ls451Sig {
	std::atomic<uint64_t> addr {0};
	std::atomic<uint64_t> t {0};
	std::atomic<int>      thr {-1};
	std::atomic<uint32_t> kind {0};
};
constexpr uint32_t           kLs451Sigs = 16384;
static Ls451Sig              g_ls451_sig[kLs451Sigs];
static std::atomic<uint64_t> g_ls451_frames {0}, g_ls451_change_ns {0}, g_ls451_first_ns {0}, g_ls451_hash {0}, g_ls451_reads {0},
    g_ls451_read_ns {0};

static const char* Ls451Kind(uint32_t k) {
	if (k < static_cast<uint32_t>(kSy451Kinds)) {
		return kSy451Kind[k];
	}
	switch (k) {
		case 32: return "eq_wait";
		case 33: return "eq_trigger";
		case 34: return "file_read";
		case 35: return "file_pread";
		default: return "?";
	}
}
static bool Ls451Signals(uint32_t k) {
	return k == 3 || k == 10 || k == 14 || k == 15 || k == 18 || k == 22 || k == 25 || k == 33;
}
static Ls451Thr* Ls451Self() {
	if (t_ls451 != nullptr) {
		return t_ls451;
	}
	auto* s = new (std::nothrow) Ls451Thr;
	if (s == nullptr) {
		return nullptr;
	}
	s->tid = static_cast<int>(syscall(SYS_gettid));
	pthread_getname_np(pthread_self(), s->name, sizeof(s->name));
	const int i = g_ls451_nthr.fetch_add(1, std::memory_order_acq_rel);
	s->idx      = i;
	if (i < kLs451MaxThr) {
		g_ls451_thr[i].store(s, std::memory_order_release);
	}
	t_ls451 = s;
	return s;
}
static uint32_t Ls451Slot(uint64_t addr) {
	return static_cast<uint32_t>(((addr >> 3u) * 0x9E3779B97F4A7C15ull) >> 50u) % kLs451Sigs;
}
static Ls451Sig* Ls451Find(uint64_t addr) {
	const uint32_t h = Ls451Slot(addr);
	for (uint32_t p = 0; p < 16; p++) {
		Ls451Sig& g = g_ls451_sig[(h + p) % kLs451Sigs];
		if (g.addr.load(std::memory_order_acquire) == addr) {
			return &g;
		}
	}
	return nullptr;
}
extern "C" int bc5_ls451_on() {
	return Ls451On() ? 1 : 0;
}
extern "C" void bc5_ls451_begin(int kind, unsigned long long addr) {
	if (!Ls451On()) {
		return;
	}
	Ls451Thr* s = Ls451Self();
	if (s == nullptr) {
		return;
	}
	const uint64_t now = Sy451Ns();
	if (Ls451Signals(static_cast<uint32_t>(kind)) && addr != 0) {
		const uint32_t h   = Ls451Slot(addr);
		Ls451Sig*      hit = nullptr;
		for (uint32_t p = 0; p < 16 && hit == nullptr; p++) {
			Ls451Sig& g = g_ls451_sig[(h + p) % kLs451Sigs];
			uint64_t  a = g.addr.load(std::memory_order_acquire);
			if (a == addr || (a == 0 && g.addr.compare_exchange_strong(a, addr)) || a == addr) {
				hit = &g;
			}
		}
		if (hit == nullptr) {
			hit = &g_ls451_sig[h];
			hit->addr.store(addr, std::memory_order_release);
		}
		hit->t.store(now, std::memory_order_relaxed);
		hit->thr.store(s->idx, std::memory_order_relaxed);
		hit->kind.store(static_cast<uint32_t>(kind), std::memory_order_relaxed);
	}
	s->addr.store(addr, std::memory_order_relaxed);
	s->t0.store(now, std::memory_order_relaxed);
	s->calls.fetch_add(1, std::memory_order_relaxed);
	s->kind.store(static_cast<uint32_t>(kind), std::memory_order_release);
}
extern "C" void bc5_ls451_end() {
	if (t_ls451 != nullptr) {
		t_ls451->kind.store(0xffffu, std::memory_order_release);
	}
}
extern "C" void bc5_ls451_read() {
	if (!Ls451On()) {
		return;
	}
	g_ls451_reads.fetch_add(1, std::memory_order_relaxed);
	g_ls451_read_ns.store(Sy451Ns(), std::memory_order_relaxed);
}
extern "C" void bc5_ls451_frame(unsigned long long addr, unsigned long long size) {
	if (!Ls451On() || addr == 0 || size < 8192) {
		return;
	}
	const uint64_t step    = (size / 1024) & ~7ull;
	uint64_t       h       = 1469598103934665603ull;
	bool           content = false;
	for (uint64_t i = 0; i < 1024; i++) {
		const uint64_t v = *reinterpret_cast<const volatile uint64_t*>(addr + i * step);
		content          = content || v != 0;
		h                = (h ^ v) * 1099511628211ull;
	}
	g_ls451_frames.fetch_add(1, std::memory_order_relaxed);
	if (!content) {
		return;
	}
	const uint64_t now  = Sy451Ns();
	uint64_t       zero = 0;
	if (g_ls451_first_ns.compare_exchange_strong(zero, now)) {
		g_ls451_change_ns.store(now);
		std::fprintf(stderr, "[bc5] exp 0451 (tag ls451): the first presented frame with content (surface 0x%llx); the catcher is armed\n", addr);
	}
	if (g_ls451_hash.exchange(h) != h) {
		g_ls451_change_ns.store(now, std::memory_order_relaxed);
	}
}
static void Ls451HostState(int tid, char* state, char* wchan, size_t wn, char* comm, size_t cn) {
	*state = '?';
	wchan[0] = 0;
	comm[0]  = 0;
	char path[64];
	std::snprintf(path, sizeof path, "/proc/self/task/%d/stat", tid);
	if (std::FILE* f = std::fopen(path, "r")) {
		char line[512] {};
		if (std::fgets(line, sizeof line, f) != nullptr) {
			const char* l = std::strchr(line, '(');
			const char* r = std::strrchr(line, ')');
			if (l != nullptr && r != nullptr && r > l) {
				std::snprintf(comm, cn, "%.*s", static_cast<int>(r - l - 1), l + 1);
				if (r[1] == ' ' && r[2] != 0) {
					*state = r[2];
				}
			}
		}
		std::fclose(f);
	}
	std::snprintf(path, sizeof path, "/proc/self/task/%d/wchan", tid);
	if (std::FILE* f = std::fopen(path, "r")) {
		if (std::fgets(wchan, static_cast<int>(wn), f) == nullptr) {
			wchan[0] = 0;
		}
		std::fclose(f);
	}
}
static void Ls451Dump(const char* why, uint64_t now) {
	const uint64_t first = g_ls451_first_ns.load();
	std::fprintf(stderr, "[bc5] exp 0451 (tag ls451): LOAD STALL: %s; %.1f s after the first frame with content; frames %llu, last frame change %.1f s ago; file reads %llu, the last %.1f s ago\n",
	             why, static_cast<double>(now - first) / 1e9, static_cast<unsigned long long>(g_ls451_frames.load()),
	             static_cast<double>(now - g_ls451_change_ns.load()) / 1e9, static_cast<unsigned long long>(g_ls451_reads.load()),
	             g_ls451_read_ns.load() == 0 ? -1.0 : static_cast<double>(now - g_ls451_read_ns.load()) / 1e9);
	const int                n = std::min(g_ls451_nthr.load(), kLs451MaxThr);
	std::map<uint64_t, int>  waiters;
	std::set<int>            known;
	for (int i = 0; i < n; i++) {
		const Ls451Thr* s = g_ls451_thr[i].load(std::memory_order_acquire);
		if (s == nullptr) {
			continue;
		}
		known.insert(s->tid);
		const uint32_t k = s->kind.load(std::memory_order_acquire);
		if (k != 0xffffu) {
			waiters[s->addr.load()]++;
		}
	}
	std::fprintf(stderr, "[bc5] exp 0451 (tag ls451): %d guest threads with sync calls (host state, wchan; the call in flight, its object, how long, waiters on it, its last signaller):\n", n);
	for (int i = 0; i < n; i++) {
		const Ls451Thr* s = g_ls451_thr[i].load(std::memory_order_acquire);
		if (s == nullptr) {
			continue;
		}
		char st = '?', wchan[64], comm[32];
		Ls451HostState(s->tid, &st, wchan, sizeof wchan, comm, sizeof comm);
		const uint32_t k = s->kind.load(std::memory_order_acquire);
		if (k == 0xffffu) {
			std::fprintf(stderr, "[bc5] ls451   tid %d %-15s %c %-24s none in flight (%llu calls)\n", s->tid, s->name, st, wchan,
			             static_cast<unsigned long long>(s->calls.load()));
			continue;
		}
		const uint64_t a = s->addr.load();
		char           sig[160] {};
		if (const Ls451Sig* g = (a != 0 ? Ls451Find(a) : nullptr); g != nullptr) {
			const int       ti = g->thr.load();
			const Ls451Thr* w  = (ti >= 0 && ti < kLs451MaxThr) ? g_ls451_thr[ti].load() : nullptr;
			std::snprintf(sig, sizeof sig, "last signalled by tid %d %s (%s) %.1f s ago", w != nullptr ? w->tid : -1, w != nullptr ? w->name : "?",
			              Ls451Kind(g->kind.load()), static_cast<double>(now - g->t.load()) / 1e9);
		} else {
			std::snprintf(sig, sizeof sig, "no signal seen");
		}
		std::fprintf(stderr, "[bc5] ls451   tid %d %-15s %c %-24s %s 0x%llx for %.3f s, waiters %d, %s\n", s->tid, s->name, st, wchan, Ls451Kind(k),
		             static_cast<unsigned long long>(a), static_cast<double>(now - s->t0.load()) / 1e9, a != 0 ? waiters[a] : 0, sig);
	}
	std::fprintf(stderr, "[bc5] exp 0451 (tag ls451): the other host threads (name, state, wchan):\n");
	if (DIR* d = opendir("/proc/self/task")) {
		while (const dirent* e = readdir(d)) {
			const int tid = std::atoi(e->d_name);
			if (tid <= 0 || known.count(tid) != 0) {
				continue;
			}
			char st = '?', wchan[64], comm[32];
			Ls451HostState(tid, &st, wchan, sizeof wchan, comm, sizeof comm);
			std::fprintf(stderr, "[bc5] ls451   tid %d %-15s %c %s\n", tid, comm, st, wchan);
		}
		closedir(d);
	}
	static char heads[32768];
	bc5_apr_heads0451(heads, sizeof heads);
	std::fprintf(stderr, "[bc5] exp 0451 (tag ls451): the APR and AMM queues:\n%s[bc5] exp 0451 (tag ls451): end of the dump; the run goes on\n", heads);
}
static void Ls451Monitor() {
	pthread_setname_np(pthread_self(), "bc5-ls451");
	uint64_t last_status = 0;
	int      lines       = 0;
	for (;;) {
		std::this_thread::sleep_for(std::chrono::seconds(1));
		const uint64_t now = Sy451Ns(), first = g_ls451_first_ns.load();
		if (first == 0) {
			continue;
		}
		const uint64_t fc = g_ls451_change_ns.load(), rd = std::max(g_ls451_read_ns.load(), first);
		const double   s_fc = static_cast<double>(now - fc) / 1e9, s_rd = static_cast<double>(now - rd) / 1e9;
		if (now - last_status >= 30000000000ull && lines < 60) {
			last_status = now;
			lines++;
			std::fprintf(stderr, "[bc5] exp 0451 (tag ls451): %.0f s after the first frame with content: frames %llu, last frame change %.1f s ago, file reads %llu, the last %.1f s ago\n",
			             static_cast<double>(now - first) / 1e9, static_cast<unsigned long long>(g_ls451_frames.load()), s_fc,
			             static_cast<unsigned long long>(g_ls451_reads.load()), s_rd);
		}
		const char* why = nullptr;
		if (s_fc >= 60.0 && s_rd >= 60.0) {
			why = "60 s with no frame change and no file read";
		} else if (s_rd >= 120.0) {
			why = "120 s with no file read (frames still change)";
		}
		if (why != nullptr) {
			Ls451Dump(why, now);
			return;
		}
	}
}
#endif

'''

if base == "pthread.cpp":
    n = wraps()
    assert n == 21, n  # every sy451 wrapper of the file (32 in the three files)
    sub('#include <linux/perf_event.h>\n#endif\n', '#include <linux/perf_event.h>\n#include <dirent.h> // exp 0451 (tag ls451)\n#include <map>\n#include <set>\n#include <thread>\n#endif\n')
    sub('extern "C" unsigned long long bc5_sy451_t0() {\n\treturn Sy451On() ? Sy451Ns() : 0;\n}\n',
        CORE + 'extern "C" unsigned long long bc5_sy451_t0() {\n\treturn (Sy451On() || Ls451On()) ? Sy451Ns() : 0; // exp 0451 (tag ls451): also for the catcher\n}\n')
    sub("""                              unsigned long long ra) {
	Sy451Thr* s = Sy451Self();
""", """                              unsigned long long ra) {
	if (!Sy451On()) { // exp 0451 (tag ls451): the time stamp was the loading-stall catcher's
		return;
	}
	Sy451Thr* s = Sy451Self();
""")
elif base in ("semaphore.cpp", "eventFlag.cpp"):
    n = wraps()
    assert n == {"semaphore.cpp": 7, "eventFlag.cpp": 4}[base], n
elif base == "eventQueue.cpp":
    sub("int KYTY_SYSV_ABI KernelTriggerEvent(KernelEqueue eq, uintptr_t ident, int16_t filter,\n"
        "                                     void* trigger_data) {\n",
        DECL + RAII + "int KYTY_SYSV_ABI KernelTriggerEvent(KernelEqueue eq, uintptr_t ident, int16_t filter,\n"
        "                                     void* trigger_data) {\n" + G + "\n\tLs451Scope ls451_scope(33, (unsigned long long)eq, false);\n#endif\n")
    sub("int KYTY_SYSV_ABI KernelWaitEqueue(KernelEqueue eq, KernelEvent* ev, int num, int* out,\n"
        "                                   const KernelUseconds* timo) {\n\tPRINT_NAME();\n",
        "int KYTY_SYSV_ABI KernelWaitEqueue(KernelEqueue eq, KernelEvent* ev, int num, int* out,\n"
        "                                   const KernelUseconds* timo) {\n\tPRINT_NAME();\n" + G + "\n\tLs451Scope ls451_scope(32, (unsigned long long)eq, false);\n#endif\n")
elif base == "fileSystem.cpp":
    sub("int64_t KYTY_SYSV_ABI KernelRead(int d, void* buf, size_t nbytes) {\n",
        DECL + RAII + "int64_t KYTY_SYSV_ABI KernelRead(int d, void* buf, size_t nbytes) {\n" + G + "\n\tLs451Scope ls451_scope(34, static_cast<unsigned long long>(d), true);\n#endif\n")
    sub("int64_t KYTY_SYSV_ABI KernelPread(int d, void* buf, size_t nbytes, int64_t offset) {\n",
        "int64_t KYTY_SYSV_ABI KernelPread(int d, void* buf, size_t nbytes, int64_t offset) {\n" + G + "\n\tLs451Scope ls451_scope(35, static_cast<unsigned long long>(d), true);\n#endif\n")
elif base == "libAmpr.cpp":
    sub("""			case CommandKind::ReadFile: {
				// BC5 (experiment 0112): KYTY_BC5_APR_PARALLEL=<n> runs a run of consecutive reads on
""", """			case CommandKind::ReadFile: {
#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag ls451): a file read for the loading-stall catcher
				bc5_ls451_read();
#endif
				// BC5 (experiment 0112): KYTY_BC5_APR_PARALLEL=<n> runs a run of consecutive reads on
""")
    sub("""#ifndef BC5_LEAN // exp 0451 (tag sw451)
extern "C" size_t bc5_apr_writers0451(uint64_t address, char* out, size_t out_size) {
""", r"""#ifndef BC5_LEAN // exp 0451 (tag ls451): every APR and AMM queue's head for the loading-stall catcher (mkls451.py)
extern "C" size_t bc5_apr_heads0451(char* out, size_t out_size) {
	size_t used = 0;
	auto   put  = [&](const char* fmt, auto... a) {
        if (out_size != 0 && used + 1 < out_size) {
            const int k = std::snprintf(out + used, out_size - used, fmt, a...);
            if (k > 0) used = std::min(out_size - 1, used + static_cast<size_t>(k));
        }
	};
	if (out_size != 0) out[0] = 0;
	std::unique_lock<std::recursive_mutex> lk(g_apr_queue_mutex, std::defer_lock);
	for (int i = 0; i < 200 && !lk.try_lock(); i++) std::this_thread::sleep_for(std::chrono::milliseconds(10));
	if (!lk.owns_lock()) {
		put("[bc5] ls451   the APR queue mutex stayed held for 2 s: the queues are not read\n");
		return used;
	}
	for (size_t q = 0; q < g_apr_parked.size(); q++) {
		const auto& d = g_apr_parked[q];
		put("[bc5] ls451   queue %zu%s: %zu buffers\n", q, q + 1 == g_apr_parked.size() ? " (AMM)" : "", d.size());
		for (size_t p = 0; p < d.size() && p < 3; p++) {
			const auto& b = d[p];
			put("[bc5] ls451     [%zu] cb 0x%" PRIx64 " submission %u at command %zu of %zu, readahead %d", p, b.command_buffer, b.submission_id, b.next, b.ordered.size(), b.ra_state);
			if (b.next < b.ordered.size()) {
				const auto& e = b.ordered[b.next];
				const auto& s = b.state;
				switch (e.kind) {
					case CommandKind::ReadFile: {
						const auto& c = s.read_file_commands[e.index];
						put(": read file %u +0x%" PRIx64 " size 0x%" PRIx64 " to 0x%" PRIx64, c.file_id, c.file_offset, c.size, c.destination);
					} break;
					case CommandKind::KernelEvent: {
						const auto& c = s.kernel_event_commands[e.index];
						put(": kernel event eq 0x%" PRIx64 " id %d", c.eq, c.id);
					} break;
					case CommandKind::WriteAddress: {
						const auto& c = s.write_address_commands[e.index];
						put(": write 0x%" PRIx64 " to 0x%" PRIx64, c.value, c.address);
					} break;
					case CommandKind::AmmMap: {
						const auto& c = s.amm_map_commands[e.index];
						put(": AMM kind %d va 0x%" PRIx64 " size 0x%" PRIx64, static_cast<int>(c.kind), c.va, c.size);
					} break;
					case CommandKind::WaitAddress: {
						const auto& c   = s.wait_address_commands[e.index];
						uint64_t    now = 0;
						iovec       l {&now, 8}, r {reinterpret_cast<void*>(c.address), 8};
						const bool  ok  = process_vm_readv(getpid(), &l, 1, &r, 1, 0) == 8;
						put(": wait on 0x%" PRIx64 " op %u for 0x%" PRIx64 ", now %s0x%" PRIx64, c.address, static_cast<unsigned>(c.op), c.value, ok ? "" : "(unreadable) ", now);
					} break;
					case CommandKind::Bc5Counter: {
						const auto& c = s.bc5_counter_commands[e.index];
						put(": counter command kind %u counter %u compare %u value 0x%" PRIx64 " mask 0x%" PRIx64 " address 0x%" PRIx64, static_cast<unsigned>(c.kind),
						    static_cast<unsigned>(c.counter), static_cast<unsigned>(c.compare), c.value, c.mask, c.address);
					} break;
				}
			}
			put("\n");
		}
	}
	return used;
}
#endif
#ifndef BC5_LEAN // exp 0451 (tag sw451)
extern "C" size_t bc5_apr_writers0451(uint64_t address, char* out, size_t out_size) {
""")
    # the declaration, at the top of the file (outside every namespace)
    sub('#include <sys/uio.h> // exp 0451 (tag gv451): process_vm_readv\n',
        '#include <sys/uio.h> // exp 0451 (tag gv451): process_vm_readv\n#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag ls451)\nextern "C" void bc5_ls451_read();\n#endif\n')
elif base == "videoOut.cpp":
    sub("namespace vo439 { // exp 0439 (tag vo439)", '#ifndef BC5_LEAN\nextern "C" void bc5_ls451_frame(unsigned long long addr, unsigned long long size); // exp 0451 (tag ls451)\n#endif\nnamespace vo439 { // exp 0439 (tag vo439)')
    sub("""		if (bc5_direct && source_info.data.Valid()) {
			LibKernel::Memory::InvalidateMemory(source_info.data.address, source_info.data.size);
		}
""", """		if (bc5_direct && source_info.data.Valid()) {
			LibKernel::Memory::InvalidateMemory(source_info.data.address, source_info.data.size);
		}
#ifndef BC5_LEAN
		if (source_info.data.Valid()) bc5_ls451_frame(source_info.data.address, source_info.data.size); // exp 0451 (tag ls451)
#endif
""")
elif base == "bc5LleAgc.cpp":
    sub('extern "C" void bc5_ct451_stall(); // exp 0451 (tag ct451)\n',
        'extern "C" void bc5_ct451_stall(); // exp 0451 (tag ct451)\nextern "C" void bc5_pi451_stall(); // exp 0451 (tag pi451): the backend (mkpi451b.py)\n')
    sub("				bc5_ct451_stall(); // exp 0451 (tag ct451)\n",
        "				bc5_ct451_stall(); // exp 0451 (tag ct451)\n				bc5_pi451_stall(); // exp 0451 (tag pi451)\n")
else:
    sys.exit("mkls451: no rule for " + base)
open(out, "wb").write(t.encode("utf-8"))
print("ls451: " + base)
