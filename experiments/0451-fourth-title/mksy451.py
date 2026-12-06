# BC5 exp 0451 (tags sy451, wp451, af451): the title's own synchronisation around the crashing object (u14).
# usage: python3 -I mksy451.py <src/kernel/pthread.cpp | src/kernel/semaphore.cpp | src/kernel/eventFlag.cpp> <out>
#
# sy451, normal only, BC5_0451_SYNC_WATCH=1 (off: one flag test per hooked call): every guest thread keeps a ring of its
# last 2048 libkernel sync calls (mutex lock, trylock, timedlock and unlock with the mutex type, rwlock, condition
# variable, kernel and POSIX semaphores, event flags, usleep, nanosleep, yield, setaffinity, setprio): start and end
# time, the object, an argument, the result, the return address and the host CPU it returned on (sched_getcpu). Every
# guest thread is registered at its start. At the crash (runtimeLinker, mksy451l.py) the log gets, for the last 2 s:
# a table of the threads (guest affinity mask and priority, host affinity, host CPUs used, calls per kind), the sync
# objects the crashing thread and the writers touched with every thread that touched them too, and the crashing and
# writing threads' calls one by one.
#
# wp451, normal only, with BC5_0451_SYNC_WATCH=1 and BC5_0451_SYNC_WADDR=<hex>[,<hex>...] (up to 4, 8-aligned): a
# hardware write breakpoint per guest thread on each address (perf_event_open, PERF_TYPE_BREAKPOINT, user space only,
# allowed at perf_event_paranoid 2 for the process's own threads), sampled into a ring each thread owns and drained by
# a host thread every 2 ms: the writer's thread id, the instruction after the write and the time. The value at drain
# time is read with process_vm_readv. The addresses come from the private note only; nothing of the title is here.
#
# af451, both builds, BC5_0451_AFFINITY (default 0, off): honour the guest affinity masks by pinning host threads.
# BC5 today stores the mask and never applies it: PthreadAttrSetaffinity (pthread.cpp:2660-2671) and PthreadSetaffinity
# (pthread.cpp:4914-4924) only write attr->affinity; no sched_setaffinity or pthread_setaffinity_np anywhere in src
# (grep, tree priv451u13). AnyPS5 f145139 does the same (libkernel/Pthread/src/Thread.cpp:487-489 stores the mask),
# with a default of 0x1FFF (libkernel/Pthread/include/Pthread.hpp:63) where BC5's is 0x7f (pthread.cpp:2447).
# 1: masks other than BC5's default 0x7f pin the thread, at its start and at scePthreadSetaffinity; 2: every mask.
# Guest CPU i -> host CPU i, bits 0-15. The host numbers SMT siblings next to each other (lscpu -e on the box: CPUs
# 2k and 2k+1 are core k). TODO(verify): that the PS5 numbers its CPUs the same way.
import os
import re
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8").replace("\r\n", "\n")  # these files mix CRLF and LF
base = os.path.basename(src)


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


GUARD = "#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag sy451)"


def wrap(sig, name, args, kind, addr, arg, void=False):
    """Wraps the libkernel function whose definition starts with `sig` (up to and including its opening brace)."""
    assert sig.endswith(" {"), sig
    head = sig[:-2]
    m = re.match(r"(int|void) KYTY_SYSV_ABI " + name + r"\((.*)\)$", head, re.S)
    assert m, head
    params = m.group(2)
    impl = "sy451_" + name
    decl = "static inline __attribute__((always_inline)) %s %s(%s)" % (m.group(1), impl, params)
    if void:
        body = ("\tconst unsigned long long sy451_t0 = bc5_sy451_t0();\n"
                "\t%s(%s);\n"
                "\tif (sy451_t0 != 0) {\n"
                "\t\tbc5_sy451_rec(%d, %s, %s, 0, sy451_t0, reinterpret_cast<unsigned long long>(__builtin_return_address(0)));\n"
                "\t}\n") % (impl, args, kind, addr, arg)
    else:
        body = ("\tconst unsigned long long sy451_t0 = bc5_sy451_t0();\n"
                "\tconst int sy451_r = %s(%s);\n"
                "\tif (sy451_t0 != 0) {\n"
                "\t\tbc5_sy451_rec(%d, %s, %s, sy451_r, sy451_t0, reinterpret_cast<unsigned long long>(__builtin_return_address(0)));\n"
                "\t}\n"
                "\treturn sy451_r;\n") % (impl, args, kind, addr, arg)
    new = "%s\n%s;\n%s {\n%s}\n%s {\n#else\n%s\n#endif" % (GUARD, decl, head, body, decl, sig)
    sub(sig, new)


A = "reinterpret_cast<unsigned long long>(%s)"
U = "static_cast<unsigned long long>(%s)"
DECL = """
#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag sy451): the recorder, in pthread.cpp
extern "C" unsigned long long bc5_sy451_t0();
extern "C" void bc5_sy451_rec(int kind, unsigned long long addr, unsigned long long arg, int res, unsigned long long t0,
                              unsigned long long ra);
#endif
"""

if base == "pthread.cpp":
    sub('#include "bc5/env_rule.hpp" // exp 0419 (build W): BC5_DIAG_ENV, BC5_FIXED_ENV, BC5_LEAN_OR\n',
        '#include "bc5/env_rule.hpp" // exp 0419 (build W): BC5_DIAG_ENV, BC5_FIXED_ENV, BC5_LEAN_OR\n'
        '#if defined(__linux__) // exp 0451 (tags af451, sy451, wp451)\n'
        '#include <sched.h>\n'
        '#include <sys/mman.h>\n'
        '#include <sys/uio.h>\n'
        '#include <linux/hw_breakpoint.h>\n'
        '#include <linux/perf_event.h>\n'
        '#endif\n' + DECL)
    core = r'''
#if defined(__linux__) // exp 0451 (tag af451): guest affinity masks pin host threads, see mksy451.py
static int Af451Mode() {
	static const int mode = [] {
		const char* e = std::getenv("BC5_0451_AFFINITY");
		const int   m = (e != nullptr ? std::atoi(e) : 0);
		if (m != 0) {
			std::fprintf(stderr, "[bc5] exp 0451 (tag af451): BC5_0451_AFFINITY=%d (guest affinity masks pin host threads; 1: masks "
			                     "other than BC5's default 0x7f, 2: every mask; guest CPU i = host CPU i)\n", m);
		}
		return m;
	}();
	return mode;
}

static void Af451Apply(pthread_t handle, uint64_t mask, const char* why) {
	const int mode = Af451Mode();
	if (mode == 0) {
		return;
	}
	const uint64_t m16 = mask & 0xffffu;
	if (m16 == 0 || (mode == 1 && mask == 0x7f)) {
		return;
	}
	cpu_set_t set;
	CPU_ZERO(&set);
	for (int i = 0; i < 16; i++) {
		if (((m16 >> i) & 1u) != 0) {
			CPU_SET(i, &set);
		}
	}
	const int rc = pthread_setaffinity_np(handle, sizeof(set), &set);
#ifndef BC5_LEAN
	static std::atomic<int> af451_lines {0};
	if (af451_lines.fetch_add(1, std::memory_order_relaxed) < 256) {
		char name[16] = {};
		pthread_getname_np(handle, name, sizeof(name));
		std::fprintf(stderr, "[bc5] af451: %s %s guest mask 0x%llx -> host CPUs 0x%llx rc %d\n", why, name,
		             static_cast<unsigned long long>(mask), static_cast<unsigned long long>(m16), rc);
	}
#else
	(void)why;
	(void)rc;
#endif
}
#endif

#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tags sy451, wp451): see mksy451.py
static const char* const kSy451Kind[] = {"mx_lock",    "mx_try",     "mx_timed",  "mx_unlock",  "rw_rd",      "rw_wr",
                                         "rw_tryrd",   "rw_trywr",   "rw_timedrd", "rw_timedwr", "rw_unlock",  "cv_wait",
                                         "cv_timed",   "cv_timedabs", "cv_signal", "cv_bcast",   "sem_wait",   "sem_poll",
                                         "sem_signal", "psem_wait",  "psem_try",  "psem_timed", "psem_post",  "ef_wait",
                                         "ef_poll",    "ef_set",     "ef_clear",  "usleep",     "nanosleep",  "yield",
                                         "setaff",     "setprio"};
constexpr int kSy451Kinds = 32;
static_assert(sizeof(kSy451Kind) / sizeof(kSy451Kind[0]) == kSy451Kinds);

struct Sy451Ent {
	uint64_t t0;
	uint64_t t1;
	uint64_t addr;
	uint64_t arg;
	uint64_t ra;
	int32_t  res;
	uint16_t kind;
	int16_t  cpu;
};
constexpr uint32_t kSy451Ring = 2048;
struct Sy451Thr {
	int                   tid  = 0;
	Pthread               self = nullptr;
	char                  name[16] {};
	std::atomic<uint64_t> n {0};
	Sy451Ent              e[kSy451Ring] {};
};
constexpr int                 kSy451MaxThr = 1024;
static std::atomic<Sy451Thr*> g_sy451_thr[kSy451MaxThr];
static std::atomic<int>       g_sy451_nthr {0};
static thread_local Sy451Thr* t_sy451 = nullptr;

static bool Sy451On() {
	static const bool on = [] {
		const char* e = std::getenv("BC5_0451_SYNC_WATCH");
		const bool  b = (e != nullptr && e[0] == '1');
		if (b) {
			std::fprintf(stderr, "[bc5] exp 0451 (tag sy451): BC5_0451_SYNC_WATCH=1 (each guest thread's last %u sync calls, "
			                     "dumped for the last 2 s at a crash)\n", kSy451Ring);
		}
		return b;
	}();
	return on;
}

static uint64_t Sy451Ns() {
	timespec ts {};
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return static_cast<uint64_t>(ts.tv_sec) * 1000000000ull + static_cast<uint64_t>(ts.tv_nsec);
}

static bool Sy451Read8(uint64_t va, uint64_t* out) {
	iovec local {out, 8};
	iovec remote {reinterpret_cast<void*>(va), 8};
	return process_vm_readv(getpid(), &local, 1, &remote, 1, 0) == 8;
}

// --- wp451: hardware write breakpoints on the addresses of BC5_0451_SYNC_WADDR, one set per guest thread
struct Wp451Buf {
	int      fd;
	int      tid;
	int      widx;
	uint8_t* base;
	uint64_t data_offset;
	uint64_t data_size;
};
struct Wp451Hit {
	uint64_t ns;
	uint64_t ip;
	uint64_t val;
	int      tid;
	int      widx;
};
constexpr int                 kWp451MaxBuf = 4096;
constexpr uint32_t            kWp451Hits   = 65536;
static uint64_t               g_wp451_addr[4] {};
static std::atomic<Wp451Buf*> g_wp451_buf[kWp451MaxBuf];
static std::atomic<int>       g_wp451_nbuf {0};
static Wp451Hit               g_wp451_hit[kWp451Hits];
static std::atomic<uint64_t>  g_wp451_nhit {0};
static std::atomic<uint64_t>  g_wp451_lost {0};
static std::mutex             g_wp451_drain_m;

static int Wp451Addrs() {
	static const int n = [] {
		const char* e = std::getenv("BC5_0451_SYNC_WADDR");
		int         k = 0;
		while (e != nullptr && *e != 0 && k < 4) {
			char*                    end = nullptr;
			const unsigned long long v   = std::strtoull(e, &end, 16);
			if (end == e) {
				break;
			}
			if (v != 0 && (v & 7u) == 0) {
				g_wp451_addr[k++] = v;
			} else {
				std::fprintf(stderr, "[bc5] wp451: address 0x%llx skipped (zero or not 8-aligned)\n", v);
			}
			e = (*end == ',' ? end + 1 : end);
		}
		for (int i = 0; i < k; i++) {
			std::fprintf(stderr, "[bc5] exp 0451 (tag wp451): write watch %d on 0x%llx (8 bytes), every guest thread\n", i,
			             static_cast<unsigned long long>(g_wp451_addr[i]));
		}
		return k;
	}();
	return n;
}

static void Wp451CopyWrap(void* dst, const uint8_t* data, uint64_t size, uint64_t pos, uint64_t len) {
	auto* d = static_cast<uint8_t*>(dst);
	for (uint64_t i = 0; i < len; i++) {
		d[i] = data[(pos + i) % size];
	}
}

static void Wp451Drain() {
	const int nb = std::min(g_wp451_nbuf.load(std::memory_order_acquire), kWp451MaxBuf);
	for (int i = 0; i < nb; i++) {
		Wp451Buf* b = g_wp451_buf[i].load(std::memory_order_acquire);
		if (b == nullptr) {
			continue;
		}
		auto*          mp   = reinterpret_cast<perf_event_mmap_page*>(b->base);
		const uint64_t head = __atomic_load_n(&mp->data_head, __ATOMIC_ACQUIRE);
		uint64_t       tail = mp->data_tail;
		const uint8_t* data = b->base + b->data_offset;
		while (tail + sizeof(perf_event_header) <= head) {
			perf_event_header h {};
			Wp451CopyWrap(&h, data, b->data_size, tail, sizeof(h));
			if (h.size == 0) {
				tail = head;
				break;
			}
			if (h.type == PERF_RECORD_SAMPLE && h.size >= sizeof(h) + 24) {
				struct {
					uint64_t ip;
					uint32_t pid;
					uint32_t tid;
					uint64_t time;
				} s {};
				Wp451CopyWrap(&s, data, b->data_size, tail + sizeof(h), 24);
				const uint64_t k   = g_wp451_nhit.load(std::memory_order_relaxed);
				Wp451Hit&      hit = g_wp451_hit[k % kWp451Hits];
				hit.ns             = s.time;
				hit.ip             = s.ip;
				hit.tid            = static_cast<int>(s.tid);
				hit.widx           = b->widx;
				hit.val            = 0;
				Sy451Read8(g_wp451_addr[b->widx], &hit.val);
				g_wp451_nhit.store(k + 1, std::memory_order_release);
				if (k < 32) {
					std::fprintf(stderr, "[bc5] wp451: hit %llu watch %d tid %d ip 0x%llx t %llu value@drain 0x%llx\n",
					             static_cast<unsigned long long>(k), hit.widx, hit.tid, static_cast<unsigned long long>(hit.ip),
					             static_cast<unsigned long long>(hit.ns), static_cast<unsigned long long>(hit.val));
				}
			} else if (h.type == PERF_RECORD_LOST) {
				g_wp451_lost.fetch_add(1, std::memory_order_relaxed);
			}
			tail += h.size;
		}
		__atomic_store_n(&mp->data_tail, tail, __ATOMIC_RELEASE);
	}
}

static void Wp451Poller() {
	pthread_setname_np(pthread_self(), "bc5-wp451");
	for (;;) {
		{
			std::lock_guard g(g_wp451_drain_m);
			Wp451Drain();
		}
		usleep(2000);
	}
}

static void Wp451Arm(int tid) {
	const int na = Wp451Addrs();
	if (na <= 0) {
		return;
	}
	static std::once_flag    poller_once;
	static std::atomic<int>  errors {0};
	static std::atomic<int>  armed {0};
	const long               pg  = sysconf(_SC_PAGESIZE);
	const uint64_t           dsz = static_cast<uint64_t>(pg) * 16;
	for (int w = 0; w < na; w++) {
		perf_event_attr a {};
		a.type          = PERF_TYPE_BREAKPOINT;
		a.size          = sizeof(a);
		a.bp_type       = HW_BREAKPOINT_W;
		a.bp_addr       = g_wp451_addr[w];
		a.bp_len        = HW_BREAKPOINT_LEN_8;
		a.sample_period = 1;
		a.sample_type   = PERF_SAMPLE_IP | PERF_SAMPLE_TID | PERF_SAMPLE_TIME;
		a.exclude_kernel = 1;
		a.exclude_hv     = 1;
		a.use_clockid    = 1;
		a.clockid        = CLOCK_MONOTONIC;
		const int fd     = static_cast<int>(syscall(SYS_perf_event_open, &a, 0, -1, -1, PERF_FLAG_FD_CLOEXEC));
		if (fd < 0) {
			const int err = errno;
			if (errors.fetch_add(1, std::memory_order_relaxed) < 8) {
				std::fprintf(stderr, "[bc5] wp451: perf_event_open tid %d watch %d failed: errno %d\n", tid, w, err);
			}
			continue;
		}
		void* m = mmap(nullptr, static_cast<size_t>(pg) + dsz, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
		if (m == MAP_FAILED) {
			const int err = errno;
			close(fd);
			if (errors.fetch_add(1, std::memory_order_relaxed) < 8) {
				std::fprintf(stderr, "[bc5] wp451: mmap tid %d watch %d failed: errno %d\n", tid, w, err);
			}
			continue;
		}
		auto* b        = new Wp451Buf {fd, tid, w, static_cast<uint8_t*>(m), static_cast<uint64_t>(pg), dsz};
		auto* mp       = reinterpret_cast<perf_event_mmap_page*>(m);
		if (mp->data_offset != 0 && mp->data_size != 0) {
			b->data_offset = mp->data_offset;
			b->data_size   = mp->data_size;
		}
		const int i = g_wp451_nbuf.fetch_add(1, std::memory_order_acq_rel);
		if (i < kWp451MaxBuf) {
			g_wp451_buf[i].store(b, std::memory_order_release);
		}
		const int k = armed.fetch_add(1, std::memory_order_relaxed);
		if (k < 4 || (k % 64) == 0) {
			std::fprintf(stderr, "[bc5] wp451: armed %d (tid %d watch %d)\n", k + 1, tid, w);
		}
	}
	std::call_once(poller_once, [] { std::thread(Wp451Poller).detach(); });
}

// --- sy451: the per-thread ring
static Sy451Thr* Sy451Self() {
	if (t_sy451 != nullptr) {
		return t_sy451;
	}
	auto* s = new (std::nothrow) Sy451Thr;
	if (s == nullptr) {
		return nullptr;
	}
	s->tid  = static_cast<int>(syscall(SYS_gettid));
	s->self = g_pthread_self;
	pthread_getname_np(pthread_self(), s->name, sizeof(s->name));
	t_sy451     = s;
	const int i = g_sy451_nthr.fetch_add(1, std::memory_order_acq_rel);
	if (i < kSy451MaxThr) {
		g_sy451_thr[i].store(s, std::memory_order_release);
	}
	Wp451Arm(s->tid);
	return s;
}

extern "C" unsigned long long bc5_sy451_t0() {
	return Sy451On() ? Sy451Ns() : 0;
}

extern "C" void bc5_sy451_rec(int kind, unsigned long long addr, unsigned long long arg, int res, unsigned long long t0,
                              unsigned long long ra) {
	Sy451Thr* s = Sy451Self();
	if (s == nullptr) {
		return;
	}
	const uint64_t n = s->n.load(std::memory_order_relaxed);
	Sy451Ent&      e = s->e[n % kSy451Ring];
	e.t0             = t0;
	e.t1             = Sy451Ns();
	e.addr           = addr;
	e.arg            = arg;
	e.ra             = ra;
	e.res            = res;
	e.kind           = static_cast<uint16_t>(kind);
	e.cpu            = static_cast<int16_t>(sched_getcpu());
	s->n.store(n + 1, std::memory_order_release);
}

static void Sy451ThreadStart() {
	if (Sy451On()) {
		Sy451Self();
	}
}

// the entries of `s` that ended at or after `from`, newest first, at most `cap`
template <typename F>
static void Sy451Window(const Sy451Thr* s, uint64_t from, uint32_t cap, F f) {
	const uint64_t n    = s->n.load(std::memory_order_acquire);
	const uint64_t keep = std::min<uint64_t>(n, kSy451Ring);
	for (uint64_t k = 0; k < keep && k < cap; k++) {
		const Sy451Ent& e = s->e[(n - 1 - k) % kSy451Ring];
		if (e.t1 < from) {
			break;
		}
		f(e);
	}
}

static bool Sy451IsMutexKind(int kind) {
	return kind <= 3;
}

static void Sy451DumpThread(const Sy451Thr* s, uint64_t from, uint32_t cap, const char* why) {
	std::vector<Sy451Ent> v;
	Sy451Window(s, from, cap, [&](const Sy451Ent& e) { v.push_back(e); });
	std::fprintf(stderr, "[bc5] sy451: calls of tid %d (%s, %s), last 2 s: %zu%s, oldest first\n", s->tid, s->name, why, v.size(),
	             v.size() >= cap ? " (capped)" : "");
	for (auto it = v.rbegin(); it != v.rend(); ++it) {
		const Sy451Ent& e = *it;
		std::fprintf(stderr, "[bc5] sy451:   tid %d t %llu +%lluus %s obj 0x%llx arg 0x%llx res %d cpu %d ra 0x%llx\n", s->tid,
		             static_cast<unsigned long long>(e.t0), static_cast<unsigned long long>((e.t1 - e.t0) / 1000),
		             e.kind < kSy451Kinds ? kSy451Kind[e.kind] : "?", static_cast<unsigned long long>(e.addr),
		             static_cast<unsigned long long>(e.arg), e.res, e.cpu, static_cast<unsigned long long>(e.ra));
	}
}

extern "C" void bc5_sy451_crash(unsigned long fault) {
	if (!Sy451On()) {
		return;
	}
	static std::atomic<int> calls {0};
	const int               call = calls.fetch_add(1);
	const uint64_t          now  = Sy451Ns();
	const uint64_t          from = now - 2000000000ull;
	Sy451Thr*               me   = Sy451Self();
	std::fprintf(stderr, "[bc5] sy451: crash %d on tid %d (%s) fault 0x%lx at t %llu\n", call, me != nullptr ? me->tid : -1,
	             me != nullptr ? me->name : "?", fault, static_cast<unsigned long long>(now));
	if (me != nullptr) {
		Sy451DumpThread(me, from, 1500, "crashing");
	}
	if (call != 0) {
		return;
	}
	// write hits first, so the writers are known
	for (int i = 0; i < 50; i++) {
		if (g_wp451_drain_m.try_lock()) {
			Wp451Drain();
			g_wp451_drain_m.unlock();
			break;
		}
		usleep(1000);
	}
	const uint64_t nh   = g_wp451_nhit.load(std::memory_order_acquire);
	const uint64_t keep = std::min<uint64_t>(nh, kWp451Hits);
	std::fprintf(stderr, "[bc5] wp451: %llu write hits in all, %llu kept, %llu lost records, %d buffers\n",
	             static_cast<unsigned long long>(nh), static_cast<unsigned long long>(keep),
	             static_cast<unsigned long long>(g_wp451_lost.load()), g_wp451_nbuf.load());
	struct Site {
		int      tid;
		int      widx;
		uint64_t ip;
		uint64_t count;
		uint64_t last;
	};
	std::vector<Site> sites;
	std::vector<int>  writers;
	uint32_t          printed = 0;
	for (uint64_t k = 0; k < keep; k++) {
		const Wp451Hit& h = g_wp451_hit[(nh - keep + k) % kWp451Hits];
		bool            found = false;
		for (auto& st : sites) {
			if (st.tid == h.tid && st.widx == h.widx && st.ip == h.ip) {
				st.count++;
				st.last = h.ns;
				found   = true;
				break;
			}
		}
		if (!found && sites.size() < 256) {
			sites.push_back({h.tid, h.widx, h.ip, 1, h.ns});
		}
		if (h.ns >= from && std::find(writers.begin(), writers.end(), h.tid) == writers.end()) {
			writers.push_back(h.tid);
		}
	}
	for (const auto& st : sites) {
		std::fprintf(stderr, "[bc5] wp451: site tid %d watch %d ip 0x%llx writes %llu last t %llu\n", st.tid, st.widx,
		             static_cast<unsigned long long>(st.ip), static_cast<unsigned long long>(st.count),
		             static_cast<unsigned long long>(st.last));
	}
	for (uint64_t k = 0; k < keep; k++) {
		const Wp451Hit& h = g_wp451_hit[(nh - keep + k) % kWp451Hits];
		if (h.ns >= from && keep - k <= 512) {
			std::fprintf(stderr, "[bc5] wp451: hit t %llu tid %d watch %d ip 0x%llx value@drain 0x%llx\n",
			             static_cast<unsigned long long>(h.ns), h.tid, h.widx, static_cast<unsigned long long>(h.ip),
			             static_cast<unsigned long long>(h.val));
			printed++;
		}
	}
	if (writers.empty()) {
		for (const auto& st : sites) {
			if (std::find(writers.begin(), writers.end(), st.tid) == writers.end()) {
				writers.push_back(st.tid);
			}
		}
	}
	// the thread table
	const int nt = std::min(g_sy451_nthr.load(std::memory_order_acquire), kSy451MaxThr);
	std::fprintf(stderr, "[bc5] sy451: %d guest threads registered; table of the last 2 s (guest mask, guest prio, host affinity, "
	                     "host CPUs used, calls per kind)\n", nt);
	int quiet = 0;
	for (int i = 0; i < nt; i++) {
		const Sy451Thr* s = g_sy451_thr[i].load(std::memory_order_acquire);
		if (s == nullptr) {
			continue;
		}
		uint64_t cnt[kSy451Kinds] {};
		uint32_t cpus  = 0;
		int      lastc = -1;
		int      n     = 0;
		Sy451Window(s, from, kSy451Ring, [&](const Sy451Ent& e) {
			if (e.kind < kSy451Kinds) {
				cnt[e.kind]++;
			}
			if (e.cpu >= 0 && e.cpu < 32) {
				cpus |= 1u << e.cpu;
			}
			if (lastc < 0) {
				lastc = e.cpu;
			}
			n++;
		});
		const bool special = (me != nullptr && s == me) || std::find(writers.begin(), writers.end(), s->tid) != writers.end();
		if (n == 0 && !special) {
			quiet++;
			continue;
		}
		cpu_set_t ha;
		CPU_ZERO(&ha);
		uint32_t hmask = 0;
		if (sched_getaffinity(s->tid, sizeof(ha), &ha) == 0) {
			for (int c = 0; c < 32; c++) {
				if (CPU_ISSET(c, &ha)) {
					hmask |= 1u << c;
				}
			}
		}
		unsigned long long gmask = ~0ull;
		int                gprio = -1;
		if (s->self != nullptr && s->self->attr != nullptr) {
			gmask = static_cast<unsigned long long>(s->self->attr->affinity);
			gprio = s->self->attr->guest_priority;
		}
		char kinds[512] = {};
		size_t off = 0;
		for (int k = 0; k < kSy451Kinds && off + 32 < sizeof(kinds); k++) {
			if (cnt[k] != 0) {
				off += static_cast<size_t>(std::snprintf(kinds + off, sizeof(kinds) - off, " %s=%llu", kSy451Kind[k], cnt[k]));
			}
		}
		std::fprintf(stderr, "[bc5] sy451: thr tid %d %-15s%s gmask 0x%llx gprio %d hmask 0x%x cpus 0x%x last %d calls %d total %llu:%s\n",
		             s->tid, s->name, special ? (s == me ? " [crash]" : " [writer]") : "", gmask, gprio, hmask, cpus, lastc, n,
		             static_cast<unsigned long long>(s->n.load()), kinds);
	}
	std::fprintf(stderr, "[bc5] sy451: %d more threads made no sync call in the last 2 s\n", quiet);
	// the sync objects of the crashing thread and the writers, and every thread that touched them
	std::vector<uint64_t> objs;
	auto                  add_obj = [&](uint64_t a) {
        if (a != 0 && objs.size() < 256 && std::find(objs.begin(), objs.end(), a) == objs.end()) {
            objs.push_back(a);
        }
	};
	for (int i = 0; i < nt; i++) {
		const Sy451Thr* s = g_sy451_thr[i].load(std::memory_order_acquire);
		if (s == nullptr) {
			continue;
		}
		const bool special = (me != nullptr && s == me) || std::find(writers.begin(), writers.end(), s->tid) != writers.end();
		if (!special) {
			continue;
		}
		Sy451Window(s, from, kSy451Ring, [&](const Sy451Ent& e) {
			if (e.kind <= 26) {
				add_obj(e.addr);
			}
			if (e.kind >= 11 && e.kind <= 13) {
				add_obj(e.arg); // a condition variable wait releases and takes its mutex
			}
		});
	}
	std::fprintf(stderr, "[bc5] sy451: %zu sync objects touched by the crashing thread and the writers in the last 2 s\n", objs.size());
	for (uint64_t a : objs) {
		std::string users;
		for (int i = 0; i < nt; i++) {
			const Sy451Thr* s = g_sy451_thr[i].load(std::memory_order_acquire);
			if (s == nullptr) {
				continue;
			}
			uint64_t c     = 0;
			int      kind  = -1;
			uint64_t mtype = 0;
			Sy451Window(s, from, kSy451Ring, [&](const Sy451Ent& e) {
				if (e.addr == a || (e.kind >= 11 && e.kind <= 13 && e.arg == a)) {
					c++;
					if (kind < 0) {
						kind  = e.kind;
						mtype = e.arg;
					}
				}
			});
			if (c != 0) {
				char buf[96];
				std::snprintf(buf, sizeof(buf), " %d:%llu(%s%s)", s->tid, static_cast<unsigned long long>(c), kSy451Kind[kind],
				              Sy451IsMutexKind(kind) ? (std::to_string(mtype & 0xff).insert(0, ",type ").c_str()) : "");
				users += buf;
			}
		}
		std::fprintf(stderr, "[bc5] sy451: obj 0x%llx users%s\n", static_cast<unsigned long long>(a), users.c_str());
	}
	int wd = 0;
	for (int i = 0; i < nt && wd < 4; i++) {
		const Sy451Thr* s = g_sy451_thr[i].load(std::memory_order_acquire);
		if (s == nullptr || s == me || std::find(writers.begin(), writers.end(), s->tid) == writers.end()) {
			continue;
		}
		Sy451DumpThread(s, from, 400, "writer");
		wd++;
	}
	std::fprintf(stderr, "[bc5] sy451: dump done (%u hits printed)\n", printed);
}
#endif
'''
    sub("static std::atomic<int32_t> g_pthread_thread_id      = 0;\n",
        "static std::atomic<int32_t> g_pthread_thread_id      = 0;\n" + core)
    # the mutex type (and recursion count) for the record
    MT = r'''#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag sy451): a mutex's type (low byte) and count (high word)
static unsigned long long Sy451MutexType(PthreadMutex* mutex) {
	if (mutex == nullptr || g_pthread_context == nullptr) {
		return ~0ull;
	}
	auto* m = static_cast<PthreadMutex*>(
	    g_pthread_context->GetPthreadStaticObjects()->CreateObject(mutex, PthreadStaticObject::Type::Mutex));
	if (m == nullptr || *m == nullptr) {
		return ~0ull;
	}
	return static_cast<unsigned long long>(static_cast<uint32_t>((*m)->type)) |
	       (static_cast<unsigned long long>((*m)->count) << 32);
}
#endif

'''
    sub("int KYTY_SYSV_ABI PthreadMutexLock(PthreadMutex* mutex) {\n",
        MT + "int KYTY_SYSV_ABI PthreadMutexLock(PthreadMutex* mutex) {\n")
    MX = "Sy451MutexType(mutex)"
    wrap("int KYTY_SYSV_ABI PthreadMutexLock(PthreadMutex* mutex) {", "PthreadMutexLock", "mutex", 0, A % "mutex", MX)
    wrap("int KYTY_SYSV_ABI PthreadMutexTrylock(PthreadMutex* mutex) {", "PthreadMutexTrylock", "mutex", 1, A % "mutex", MX)
    wrap("int KYTY_SYSV_ABI PthreadMutexTimedlock(PthreadMutex* mutex, KernelUseconds usec) {", "PthreadMutexTimedlock",
         "mutex, usec", 2, A % "mutex", MX)
    wrap("int KYTY_SYSV_ABI PthreadMutexUnlock(PthreadMutex* mutex) {", "PthreadMutexUnlock", "mutex", 3, A % "mutex", MX)
    wrap("int KYTY_SYSV_ABI PthreadRwlockRdlock(PthreadRwlock* rwlock) {", "PthreadRwlockRdlock", "rwlock", 4, A % "rwlock", "0ull")
    wrap("int KYTY_SYSV_ABI PthreadRwlockWrlock(PthreadRwlock* rwlock) {", "PthreadRwlockWrlock", "rwlock", 5, A % "rwlock", "0ull")
    wrap("int KYTY_SYSV_ABI PthreadRwlockTryrdlock(PthreadRwlock* rwlock) {", "PthreadRwlockTryrdlock", "rwlock", 6, A % "rwlock", "0ull")
    wrap("int KYTY_SYSV_ABI PthreadRwlockTrywrlock(PthreadRwlock* rwlock) {", "PthreadRwlockTrywrlock", "rwlock", 7, A % "rwlock", "0ull")
    wrap("int KYTY_SYSV_ABI PthreadRwlockTimedrdlock(PthreadRwlock* rwlock, KernelUseconds usec) {", "PthreadRwlockTimedrdlock",
         "rwlock, usec", 8, A % "rwlock", U % "usec")
    wrap("int KYTY_SYSV_ABI PthreadRwlockTimedwrlock(PthreadRwlock* rwlock, KernelUseconds usec) {", "PthreadRwlockTimedwrlock",
         "rwlock, usec", 9, A % "rwlock", U % "usec")
    wrap("int KYTY_SYSV_ABI PthreadRwlockUnlock(PthreadRwlock* rwlock) {", "PthreadRwlockUnlock", "rwlock", 10, A % "rwlock", "0ull")
    wrap("int KYTY_SYSV_ABI PthreadCondWait(PthreadCond* cond, PthreadMutex* mutex) {", "PthreadCondWait", "cond, mutex", 11,
         A % "cond", A % "mutex")
    wrap("int KYTY_SYSV_ABI PthreadCondTimedwait(PthreadCond* cond, PthreadMutex* mutex,\n                                       KernelUseconds usec) {",
         "PthreadCondTimedwait", "cond, mutex, usec", 12, A % "cond", A % "mutex")
    wrap("int KYTY_SYSV_ABI PthreadCondTimedwaitAbs(PthreadCond* cond, PthreadMutex* mutex,\n                                          const KernelTimespec* abstime) {",
         "PthreadCondTimedwaitAbs", "cond, mutex, abstime", 13, A % "cond", A % "mutex")
    wrap("int KYTY_SYSV_ABI PthreadCondSignal(PthreadCond* cond) {", "PthreadCondSignal", "cond", 14, A % "cond", "0ull")
    wrap("int KYTY_SYSV_ABI PthreadCondBroadcast(PthreadCond* cond) {", "PthreadCondBroadcast", "cond", 15, A % "cond", "0ull")
    wrap("int KYTY_SYSV_ABI KernelUsleep(KernelUseconds microseconds) {", "KernelUsleep", "microseconds", 27, "0ull",
         U % "microseconds")
    wrap("int KYTY_SYSV_ABI KernelNanosleep(const KernelTimespec* rqtp, KernelTimespec* rmtp) {", "KernelNanosleep", "rqtp, rmtp",
         28, "0ull", "(rqtp != nullptr ? static_cast<unsigned long long>(rqtp->tv_sec) * 1000000000ull + static_cast<unsigned long long>(rqtp->tv_nsec) : 0ull)")
    wrap("void KYTY_SYSV_ABI PthreadYield() {", "PthreadYield", "", 29, "0ull", "0ull", void=True)
    wrap("int KYTY_SYSV_ABI PthreadSetaffinity(Pthread thread, KernelCpumask mask) {", "PthreadSetaffinity", "thread, mask", 30,
         A % "thread", U % "mask")
    wrap("int KYTY_SYSV_ABI PthreadSetprio(Pthread thread, int prio) {", "PthreadSetprio", "thread, prio", 31, A % "thread",
         U % "static_cast<unsigned int>(prio)")
    # af451: scePthreadSetaffinity on a started thread pins it now
    sub("\tauto result = PthreadAttrSetaffinity(&thread->attr, mask);\n",
        "\tauto result = PthreadAttrSetaffinity(&thread->attr, mask);\n"
        "#if defined(__linux__) // exp 0451 (tag af451)\n"
        "\tif (result == OK && thread->host_thread_id != 0 && !thread->free && !thread->almost_done) {\n"
        "\t\tAf451Apply(thread->p, static_cast<uint64_t>(mask), \"setaffinity\");\n"
        "\t}\n"
        "#endif\n")
    # a guest thread's start: af451 pins it, sy451 registers it (and arms the write watch)
    sub('\tBc5ApplyGuestPriority(thread, "start");\n#endif\n\n\tLOGF("\\tPthread run begin',
        '\tBc5ApplyGuestPriority(thread, "start");\n'
        '\tAf451Apply(pthread_self(), static_cast<uint64_t>(thread->attr->affinity), "start"); // exp 0451 (tag af451)\n'
        '#ifndef BC5_LEAN\n'
        '\tSy451ThreadStart(); // exp 0451 (tag sy451)\n'
        '#endif\n'
        '#endif\n\n\tLOGF("\\tPthread run begin')
elif base == "semaphore.cpp":
    sub('#include "bc5/load_stat.hpp" // experiment 0415 (ls415)\n',
        '#include "bc5/load_stat.hpp" // experiment 0415 (ls415)\n' + DECL)
    wrap("int KYTY_SYSV_ABI KernelWaitSema(KernelSema sem, int need, KernelUseconds* time) {", "KernelWaitSema", "sem, need, time", 16,
         A % "sem", U % "static_cast<unsigned int>(need)")
    wrap("int KYTY_SYSV_ABI KernelPollSema(KernelSema sem, int need) {", "KernelPollSema", "sem, need", 17, A % "sem",
         U % "static_cast<unsigned int>(need)")
    wrap("int KYTY_SYSV_ABI KernelSignalSema(KernelSema sem, int count) {", "KernelSignalSema", "sem, count", 18, A % "sem",
         U % "static_cast<unsigned int>(count)")
    wrap("int KYTY_SYSV_ABI PthreadSemWait(void* sem) {", "PthreadSemWait", "sem", 19, A % "sem", "0ull")
    wrap("int KYTY_SYSV_ABI PthreadSemTrywait(void* sem) {", "PthreadSemTrywait", "sem", 20, A % "sem", "0ull")
    wrap("int KYTY_SYSV_ABI PthreadSemTimedwait(void* sem, KernelUseconds usec) {", "PthreadSemTimedwait", "sem, usec", 21, A % "sem",
         U % "usec")
    wrap("int KYTY_SYSV_ABI PthreadSemPost(void* sem) {", "PthreadSemPost", "sem", 22, A % "sem", "0ull")
elif base == "eventFlag.cpp":
    sub('#include "kernel/eventFlag.h"\n', '#include "kernel/eventFlag.h"\n' + DECL)
    wrap("int KYTY_SYSV_ABI KernelWaitEventFlag(KernelEventFlag ef, uint64_t bit_pattern, uint32_t wait_mode,\n                                      uint64_t* result_pat, KernelUseconds* timeout) {",
         "KernelWaitEventFlag", "ef, bit_pattern, wait_mode, result_pat, timeout", 23, A % "ef", U % "bit_pattern")
    wrap("int KYTY_SYSV_ABI KernelPollEventFlag(KernelEventFlag ef, uint64_t bit_pattern, uint32_t wait_mode,\n                                      uint64_t* result_pat) {",
         "KernelPollEventFlag", "ef, bit_pattern, wait_mode, result_pat", 24, A % "ef", U % "bit_pattern")
    wrap("int KYTY_SYSV_ABI KernelSetEventFlag(KernelEventFlag ef, uint64_t bit_pattern) {", "KernelSetEventFlag", "ef, bit_pattern", 25,
         A % "ef", U % "bit_pattern")
    wrap("int KYTY_SYSV_ABI KernelClearEventFlag(KernelEventFlag ef, uint64_t bit_pattern) {", "KernelClearEventFlag", "ef, bit_pattern",
         26, A % "ef", U % "bit_pattern")
else:
    sys.exit("mksy451: unknown file " + src)

open(out, "wb").write(t.encode("utf-8"))
print("sy451/af451: %s hooked" % base)
