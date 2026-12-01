#!/usr/bin/env python3
# BC5 exp 0448 (tag wp448): the write watch of waited labels: which host thread stores to a label a buffer waits on.
# The measurement kit/CUT-W.md asks for: the second title's dcbs wait on labels a compute buffer releases, and that
# buffer waits on a label nothing BC5 tracks releases; the two dumped buffers of the stock hang do not write it. If
# the title's CPU stores it, only a write watch sees the thread.
# Normal build only (every added line is under #ifndef BC5_LEAN), off unless BC5_0448_WATCH=1, nothing keyed to a
# title: the rule is "the page of every label a submitted buffer waits on and does not write itself", at most 64
# pages. Applied on top of mkde448.py and mkwt448.py (it uses the waits census's hook and file).
# Usage: python3 mkwp448.py <dir>      (<dir>/bc5LleAgc.cpp with mkwt448.py applied, <dir>/hostException.cpp)
#
# How it works (Linux only):
#   - arming: the label's 4-KiB page is made read-only for the CPU (mprotect). The GPU's writes do not pass through
#     these page tables and are not seen; they are what the pending-write table registers already.
#   - a CPU store to the page faults; the handler (first in the host's SIGSEGV handler) makes the page writable, sets
#     the single-step flag and returns; the trap after that one instruction records (time, address, the 8 bytes now
#     at the address, kernel thread id) in a ring of 8,192 entries and makes the page read-only again.
#   - nothing is written to a file from the handlers. The ring is written out (the last 512 stores not yet written,
#     with the name of each thread) when a wait of the submit path ends unserved or after 5 ms or more, and when a
#     fault record is about to be written. Lines start "[wp448]" and go where the waits census's lines go.
# What it cannot see, and its risks (said here, in the README and to whoever runs it):
#   - a store by another thread during the one instruction for which the page is writable passes unrecorded;
#   - a system call that writes into a watched page fails with EFAULT while the page is read-only (a title that
#     reads a file straight into its label table would break; none is known to);
#   - if the emulator itself keeps a write watch on the same page, this watch takes the fault first and that one
#     does not see the store;
#   - every CPU store to a watched page costs two signals: no fps is read from this build.
import os
import sys

assert len(sys.argv) == 2, 'usage: mkwp448.py <dir>'
D = sys.argv[1]


def load(name):
    raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
    assert 'wp448' not in raw, name + ': already applied'
    return raw.replace('\r\n', '\n'), '\r\n' in raw


def save(name, s, crlf, n0):
    assert s.count('\n#if') - n0[0] == s.count('\n#endif') - n0[1], name + ': the #if / #endif balance changed'
    open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))


def rep(s, a, b, name, count=1):
    assert s.count(a) == count, '%s: anchor %r found %d times, not %d' % (name, a[:70], s.count(a), count)
    return s.replace(a, b)


def lean(body):
    return '#ifndef BC5_LEAN\n' + body + '#endif\n'


CORE = r'''// exp 0448 (tag wp448): the write watch of waited labels (mkwp448.py). The handlers below record; the unit arms and
// writes the ring out. Async-signal-safe in the handlers: system calls, atomics and plain memory only.
namespace wp448 {
constexpr int      kPages = 64;
constexpr uint64_t kRing  = 8192;
static std::atomic<uint64_t> g_pages[kPages]; // the watched pages' addresses (0: free); filled in order, never emptied
static std::atomic<int>      g_n {0};
static std::atomic<uint64_t> g_r_t[kRing], g_r_addr[kRing], g_r_val[kRing], g_r_tid[kRing];
static std::atomic<uint64_t> g_head {0}, g_written {0};
static thread_local uint64_t t_addr = 0; // the store this thread is single-stepping over (0: none)
static struct sigaction      g_old_trap;
static uint64_t now_ns() {
	timespec ts {};
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return static_cast<uint64_t>(ts.tv_sec) * 1000000000ull + static_cast<uint64_t>(ts.tv_nsec);
}
static bool watched(uint64_t page) {
	const int n = g_n.load(std::memory_order_acquire);
	for (int i = 0; i < n; i++) {
		if (g_pages[i].load(std::memory_order_relaxed) == page) return true;
	}
	return false;
}
// SIGSEGV, first: a write to a watched page. true: handled (the instruction is retried, one step, then Trap).
static bool Fault(int sig, siginfo_t* si, void* uctx) {
	if (sig != SIGSEGV || si == nullptr || g_n.load(std::memory_order_acquire) == 0) return false;
	auto* uc = static_cast<ucontext_t*>(uctx);
	if ((static_cast<uint64_t>(uc->uc_mcontext.gregs[REG_ERR]) & 2u) == 0) return false; // not a write
	const uint64_t a = reinterpret_cast<uint64_t>(si->si_addr);
	if (!watched(a & ~0xfffull)) return false;
	if (mprotect(reinterpret_cast<void*>(a & ~0xfffull), 4096, PROT_READ | PROT_WRITE) != 0) return false;
	t_addr = a;
	uc->uc_mcontext.gregs[REG_EFL] |= 0x100; // the trap flag: one instruction, then SIGTRAP
	return true;
}
static void Trap(int sig, siginfo_t* si, void* uctx) {
	if (t_addr == 0) { // not this watch's step: what was there before
		if ((g_old_trap.sa_flags & SA_SIGINFO) != 0 && g_old_trap.sa_sigaction != nullptr) {
			g_old_trap.sa_sigaction(sig, si, uctx);
		} else if ((g_old_trap.sa_flags & SA_SIGINFO) == 0 && g_old_trap.sa_handler != SIG_DFL && g_old_trap.sa_handler != SIG_IGN && g_old_trap.sa_handler != nullptr) {
			g_old_trap.sa_handler(sig);
		} else if ((g_old_trap.sa_flags & SA_SIGINFO) == 0 && g_old_trap.sa_handler == SIG_DFL) {
			struct sigaction dfl {};
			dfl.sa_handler = SIG_DFL;
			sigemptyset(&dfl.sa_mask);
			::sigaction(sig, &dfl, nullptr);
			::raise(sig);
		}
		return;
	}
	auto* uc = static_cast<ucontext_t*>(uctx);
	uc->uc_mcontext.gregs[REG_EFL] &= ~0x100ll;
	const uint64_t a = t_addr;
	t_addr           = 0;
	uint64_t v       = 0;
	std::memcpy(&v, reinterpret_cast<const void*>(a & ~7ull), 8); // the page is readable; the 8 bytes after the store
	const uint64_t i = g_head.fetch_add(1, std::memory_order_acq_rel) % kRing;
	g_r_t[i].store(now_ns(), std::memory_order_relaxed);
	g_r_addr[i].store(a, std::memory_order_relaxed);
	g_r_val[i].store(v, std::memory_order_relaxed);
	g_r_tid[i].store(static_cast<uint64_t>(syscall(SYS_gettid)), std::memory_order_relaxed);
	mprotect(reinterpret_cast<void*>(a & ~0xfffull), 4096, PROT_READ);
}
} // namespace wp448
// Arms the page of addr. 0: armed now; 1: armed already; -1: no room (64 pages); -2: the trap handler or the
// protection could not be set. Not for a signal handler.
extern "C" int bc5_wp448_arm(uint64_t addr) {
	static std::atomic_flag busy = ATOMIC_FLAG_INIT;
	const uint64_t          page = addr & ~0xfffull;
	if (page == 0) return -2;
	if (wp448::watched(page)) return 1;
	while (busy.test_and_set(std::memory_order_acquire)) {
	}
	int rc = 0;
	if (wp448::watched(page)) {
		rc = 1;
	} else if (wp448::g_n.load() >= wp448::kPages) {
		rc = -1;
	} else {
		static bool installed = false;
		if (!installed) {
			struct sigaction sa {};
			sa.sa_sigaction = wp448::Trap;
			sigemptyset(&sa.sa_mask);
			sa.sa_flags = SA_SIGINFO | SA_RESTART;
			installed   = ::sigaction(SIGTRAP, &sa, &wp448::g_old_trap) == 0;
		}
		if (!installed) {
			rc = -2;
		} else {
			const int n = wp448::g_n.load();
			wp448::g_pages[n].store(page, std::memory_order_relaxed);
			wp448::g_n.store(n + 1, std::memory_order_release); // watched before it is protected: no fault is left unclaimed
			if (mprotect(reinterpret_cast<void*>(page), 4096, PROT_READ) != 0) rc = -2;
		}
	}
	busy.clear(std::memory_order_release);
	return rc;
}
// Writes the stores not yet written (the last 512 at most) to f, oldest first, then each thread's name. Returns the
// number of stores written. Not for a signal handler.
extern "C" int bc5_wp448_dump(FILE* f, const char* why) {
	if (f == nullptr) return 0;
	const uint64_t head = wp448::g_head.load(std::memory_order_acquire);
	uint64_t       from = wp448::g_written.exchange(head, std::memory_order_acq_rel);
	if (head - from > 512) from = head - 512;
	std::fprintf(f, "[wp448] dump (%s): %llu stores recorded so far on %d watched pages, %llu written here\n", why != nullptr ? why : "", static_cast<unsigned long long>(head), wp448::g_n.load(),
	             static_cast<unsigned long long>(head - from));
	uint64_t tids[32];
	int      n_tids = 0;
	for (uint64_t k = from; k < head; k++) {
		const uint64_t i   = k % wp448::kRing;
		const uint64_t tid = wp448::g_r_tid[i].load(std::memory_order_relaxed);
		std::fprintf(f, "[wp448] store t=%.6f addr 0x%llx now 0x%llx tid %llu\n", static_cast<double>(wp448::g_r_t[i].load(std::memory_order_relaxed)) / 1e9,
		             static_cast<unsigned long long>(wp448::g_r_addr[i].load(std::memory_order_relaxed)), static_cast<unsigned long long>(wp448::g_r_val[i].load(std::memory_order_relaxed)),
		             static_cast<unsigned long long>(tid));
		bool have = false;
		for (int j = 0; j < n_tids; j++) have = have || tids[j] == tid;
		if (!have && n_tids < 32) tids[n_tids++] = tid;
	}
	for (int j = 0; j < n_tids; j++) { // the thread's name, as the system holds it (a name; nothing of its code)
		char path[64], name[32] = "?";
		std::snprintf(path, sizeof(path), "/proc/self/task/%llu/comm", static_cast<unsigned long long>(tids[j]));
		if (FILE* c = std::fopen(path, "r")) {
			if (std::fgets(name, sizeof(name), c) != nullptr) {
				for (char* q = name; *q != 0; q++) {
					if (*q == '\n') *q = 0;
				}
			}
			std::fclose(c);
		}
		std::fprintf(f, "[wp448] thread %llu is \"%s\"\n", static_cast<unsigned long long>(tids[j]), name);
	}
	return static_cast<int>(head - from);
}
'''

UNIT = r'''// exp 0448 (tag wp448): the write watch of waited labels (mkwp448.py), off unless BC5_0448_WATCH=1. The handlers are in
// common/hostException.cpp; here the arming and the writing out, into the waits census's file.
extern "C" int bc5_wp448_arm(uint64_t addr);
extern "C" int bc5_wp448_dump(FILE* f, const char* why);
static bool wp448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_WATCH");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
static double wp448_t() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
// The page of a label a submitted buffer waits on and does not write itself: armed once.
static void wp448_arm(uint64_t label) {
	if (!wp448_on() || label == 0) return;
	static std::atomic<uint64_t> last {0}; // the page armed last: the common case costs one load
	const uint64_t               page = label & ~0xfffull;
	if (last.load(std::memory_order_relaxed) == page) return;
	const int rc = bc5_wp448_arm(page);
	last.store(page, std::memory_order_relaxed);
	if (rc == 1) return;
	static std::atomic<int> told {0};
	if (told.fetch_add(1) < 80) std::fprintf(wt448_out(), "[wp448] t=%.6f page 0x%" PRIx64 " (of the waited label 0x%" PRIx64 "): %s\n", wp448_t(), page, label, rc == 0 ? "armed" : (rc == -1 ? "NOT ARMED: 64 pages are watched" : "NOT ARMED: the protection or the trap handler failed"));
}
// A wait of the submit path ended: when it was not served, or took 5 ms or more, the stores recorded since the last
// time are written out, after a line that says which wait this was (the waiter's kernel thread id, when it began).
static void wp448_wait_end(uint64_t label, uint64_t dur_ns, int how_ended) {
	if (!wp448_on() || (how_ended == 0 && dur_ns < 5'000'000ull)) return;
	static std::atomic<int> n {0};
	if (n.fetch_add(1) >= 400) return;
	const double now = wp448_t();
	std::fprintf(wt448_out(), "[wp448] wait: label 0x%" PRIx64 " tid %ld began t=%.6f ended t=%.6f (%.1f ms), %s\n", label & ~3ull, static_cast<long>(syscall(SYS_gettid)), now - static_cast<double>(dur_ns) / 1e9, now,
	             static_cast<double>(dur_ns) / 1e6, how_ended == 0 ? "satisfied" : (how_ended == 1 ? "GIVEN UP" : "CYCLE"));
	bc5_wp448_dump(wt448_out(), "a wait of the submit path ended");
}
'''

# ---- hostException.cpp ----
name = 'hostException.cpp'
s, crlf = load(name)
n0 = (s.count('\n#if'), s.count('\n#endif'))
a = '#include <ucontext.h> // IWYU pragma: keep\n#include <unistd.h>\n#endif\n'
s = rep(s, a, '#include <ucontext.h> // IWYU pragma: keep\n#include <unistd.h>\n' + lean('#include <cstring> // exp 0448 (tag wp448)\n#include <ctime>\n#include <sys/mman.h>\n#include <sys/syscall.h>\n') + '#endif\n', name)
a = 'static void ChainToDefault(int signal_number) noexcept {\n'
s = rep(s, a, lean(CORE) + a, name)
a = 'static void SignalHandler(int signal_number, siginfo_t* signal_info, void* native_context) {\n\tFilterScope filter_scope;\n'
s = rep(s, a, 'static void SignalHandler(int signal_number, siginfo_t* signal_info, void* native_context) {\n' +
        lean('\tif (wp448::Fault(signal_number, signal_info, native_context)) return; // exp 0448 (tag wp448): a store to a watched page\n') + '\tFilterScope filter_scope;\n', name)
i, j = s.index('// exp 0448 (tag wp448): the write watch'), s.index('static void SignalHandler(int signal_number, siginfo_t* signal_info, void* native_context) {')
k = s.rfind('\n#else\n', 0, i)
assert k > 0 and s.find('\n#endif', k, i) < 0 and s.find('\n#elif', k, i) < 0 and i < j, name + ': the block is not in the last branch of the platform conditional (the Linux one)'
save(name, s, crlf, n0)
print('mkwp448: hostException.cpp: the handlers, the arm and the dump')

# ---- bc5LleAgc.cpp ----
name = 'bc5LleAgc.cpp'
s, crlf = load(name)
n0 = (s.count('\n#if'), s.count('\n#endif'))
assert 'static FILE* wt448_out()' in s, name + ': mkwt448.py (the form with the file sink) is not applied'
a = 'static int wt448_tid() {'
s = rep(s, a, UNIT + a, name)  # inside the waits census's own #ifndef BC5_LEAN block, after wt448_out
a = '\t\t\t\t\tho430::at_wait(p, op == 0x93, label, kind, job_ring(kind), ib, num_dwords, i); // exp 0430 (tag ho430): F10, F2 + F4\n'
s = rep(s, a, lean('\t\t\t\t\twp448_arm(label); // exp 0448 (tag wp448): a waited label the buffer does not write itself\n') + a, name)
a = '\t\t\t\t\twt448_wait(label, SoftCp::now_ns() - t0, ok ? 0 : (broken ? 2 : 1), on_game_thread()); // exp 0448 (tag wt448)\n'
s = rep(s, a, a + '\t\t\t\t\twp448_wait_end(label, SoftCp::now_ns() - t0, ok ? 0 : (broken ? 2 : 1)); // exp 0448 (tag wp448)\n', name)
a = '[[noreturn]] static void fr412_record_and_exit(uint64_t fault, uint32_t status, bool timed_out, int rc) {\n'
s = rep(s, a, a + lean('\tif (wp448_on()) bc5_wp448_dump(wt448_out(), "a fault record is being written"); // exp 0448 (tag wp448)\n'), name)
lines = s.split('\n')
for nm in ('bc5_wp448_arm', 'bc5_wp448_dump', 'wp448_on', 'wp448_t', 'wp448_arm', 'wp448_wait_end'):
    first = next(i for i, l in enumerate(lines) if nm + '(' in l.split('//')[0])
    assert lines[first].startswith(('static ', 'extern "C" ')), '%s is used on line %d before its declaration' % (nm, first + 1)
for inc in ('#include <sys/syscall.h>', '#include <unistd.h>'):
    if ('\n' + inc) not in ('\n' + s):
        s = lean(inc + ' // exp 0448 (tag wp448)\n') + s
save(name, s, crlf, n0)
print('mkwp448: bc5LleAgc.cpp: the arming at each waited label, the dump at a wait end and at a fault record')
