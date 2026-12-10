# BC5 exp 0451 (tag hw451): u42's catcher, direct.cpp after mkws451b.py (applied last; normal only).
# usage: python3 -I mkhw451b.py <direct.cpp after mkws451b.py> <out>
#
# Why (u41, RUNS.md): the GPU witness ws451 shows no freed continuation entered again after its fence, and one named
# older releaser never ran. The top's addition: a CPU write of an older value (BC5's soft CP flip labels, the AMM/APR
# worker, pd/fl waits, or the title's own code) must be caught as well.
#
# hw451, BC5_0451_HOST_WATCH=<hex address>[,<hex address>...] (up to 4; catcher, normal only):
#   - one hardware write watchpoint (4 bytes) per address on every thread of the process: perf_event_open with
#     PERF_TYPE_BREAKPOINT / HW_BREAKPOINT_W, exclude_kernel, sigtrap (the writing thread gets SIGTRAP with
#     si_code TRAP_PERF right after its store). Sources: Linux include/uapi/linux/perf_event.h (sigtrap,
#     remove_on_exec, sig_data), include/uapi/linux/hw_breakpoint.h, include/uapi/asm-generic/siginfo.h (TRAP_PERF 6).
#     perf_event_paranoid 2 allows user-space breakpoints on one's own threads.
#   - x86 debug registers watch at most 8 aligned bytes each, four per thread: so the label words, not the whole
#     4 KB page. A page-wide watch would need the page write-protected and the emulator's own fault handling crossed.
#   - u42 (rescan every 20 ms, inherit off) ended at 48 s with vkAcquireNextImageKHR ErrorOutOfDeviceMemory, new in
#     exp 0451; each thread ever seen kept two perf fds open, so the catcher is suspected.
#     u42b: the threads that exist at the start are armed once with inherit + inherit_thread (threads they create
#     get the watchpoints without an fd); no rescan, so no thread is armed twice; the highest perf fd is printed.
#   - the handler (async-signal-safe) keeps time, tid, address, the value after the store and the RIP; a printer
#     thread prints each write (first 256, then powers of two) with the thread's name and the RIP's module (dladdr).
#     Other SIGTRAPs go to the handler that was there before.
#   - at a step back (sb451, first 8): the last 8 CPU writes to that label with their age.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("namespace ml451 { // exp 0451 (tag ml451): BC5_0451_LABEL_MULTI, see mkml451b.py\n", r"""#include <linux/perf_event.h> // exp 0451 (tag hw451)
#include <linux/hw_breakpoint.h>
#include <sys/syscall.h>
#include <sys/ioctl.h>
#include <signal.h>
#include <ucontext.h>
#include <dirent.h>
#include <dlfcn.h>
#include <set>
namespace hw451 { // exp 0451 (tag hw451): see mkhw451b.py
struct W { std::uint64_t t, a, rip; std::uint32_t v; int tid; };
constexpr std::size_t kW = 65536;
inline W g_w[kW];
inline std::atomic<std::uint64_t> g_n{0}, g_other{0};
inline std::uint64_t g_a[4] = {};
inline std::size_t g_na = 0;
inline struct sigaction g_old{};
inline std::uint64_t mono() { timespec ts{}; clock_gettime(CLOCK_MONOTONIC, &ts); return static_cast<std::uint64_t>(ts.tv_sec) * 1'000'000'000ull + static_cast<std::uint64_t>(ts.tv_nsec); }
inline void on_trap(int sig, siginfo_t *si, void *uc) {
    if (si != nullptr && si->si_code == 6) { // TRAP_PERF
        const std::uint64_t a = reinterpret_cast<std::uint64_t>(si->si_addr);
        const std::uint64_t k = g_n.fetch_add(1);
        W &w = g_w[k % kW];
        w.t = mono(), w.a = a, w.tid = static_cast<int>(syscall(SYS_gettid));
        w.v = a != 0 ? *reinterpret_cast<const volatile std::uint32_t *>(a & ~3ull) : 0u;
        w.rip = uc != nullptr ? static_cast<std::uint64_t>(static_cast<ucontext_t *>(uc)->uc_mcontext.gregs[REG_RIP]) : 0;
        return;
    }
    g_other++;
    if (g_old.sa_flags & SA_SIGINFO) { if (g_old.sa_sigaction != nullptr) g_old.sa_sigaction(sig, si, uc); return; }
    if (g_old.sa_handler == SIG_IGN) return;
    if (g_old.sa_handler != SIG_DFL && g_old.sa_handler != nullptr) { g_old.sa_handler(sig); return; }
    signal(sig, SIG_DFL);
    raise(sig);
}
inline int arm(int tid, std::uint64_t a, std::size_t i) {
    perf_event_attr pa{};
    pa.size = sizeof pa;
    pa.type = PERF_TYPE_BREAKPOINT;
    pa.bp_type = HW_BREAKPOINT_W;
    pa.bp_addr = a;
    pa.bp_len = HW_BREAKPOINT_LEN_4;
    pa.sample_period = 1;
    pa.exclude_kernel = 1, pa.exclude_hv = 1;
    pa.sigtrap = 1, pa.remove_on_exec = 1;
    pa.sig_data = i;
    pa.inherit = 1, pa.inherit_thread = 1; // u42b: new threads inherit, no fd each
    return static_cast<int>(syscall(SYS_perf_event_open, &pa, tid, -1, -1, PERF_FLAG_FD_CLOEXEC));
}
// u42b coverage (the top's check): a thread is covered when armed directly at the start, or started after the arm
// ended (it was cloned by a covered thread, since every thread alive then was armed). A thread started inside the arm's
// window and not armed directly is armed late. Counted per live tid every 10 s and at each step back.
inline std::mutex g_cmu;
inline std::set<int> g_done;          // armed directly, under g_cmu
inline std::uint64_t g_t0 = 0, g_t1 = 0; // the arm's window, clock ticks since boot (as /proc/<tid>/stat starttime)
inline std::uint64_t ticks_now() { timespec ts{}; clock_gettime(CLOCK_BOOTTIME, &ts); const long hz = sysconf(_SC_CLK_TCK); return static_cast<std::uint64_t>(ts.tv_sec) * static_cast<std::uint64_t>(hz) + static_cast<std::uint64_t>(ts.tv_nsec) * static_cast<std::uint64_t>(hz) / 1'000'000'000ull; }
inline std::uint64_t start_ticks(int tid) {
    char path[64], b[1024];
    std::snprintf(path, sizeof path, "/proc/self/task/%d/stat", tid);
    FILE *f = std::fopen(path, "r");
    if (f == nullptr) return 0;
    const std::size_t n = std::fread(b, 1, sizeof b - 1, f);
    std::fclose(f);
    b[n] = 0;
    const char *q = std::strrchr(b, ')');
    if (q == nullptr) return 0;
    int field = 2;
    for (; *q != 0 && field < 22; ++q) if (*q == ' ') field++;
    return std::strtoull(q, nullptr, 10);
}
// live threads: armed directly / started after the arm (inherited) / in the window (to arm late) / unknown
inline void cov(const char *when, std::vector<int> *late) {
    std::size_t direct = 0, after = 0, window = 0, unknown = 0, live = 0;
    if (DIR *d = opendir("/proc/self/task")) {
        while (dirent *e = readdir(d)) {
            const int tid = std::atoi(e->d_name);
            if (tid <= 0) continue;
            live++;
            bool dir;
            { std::lock_guard<std::mutex> lk(g_cmu); dir = g_done.count(tid) != 0; }
            if (dir) { direct++; continue; }
            const std::uint64_t st = start_ticks(tid);
            if (st == 0) unknown++;
            else if (st > g_t1 + 1) after++;
            else { window++; if (late != nullptr) late->push_back(tid); }
        }
        closedir(d);
    }
    std::fprintf(stderr, "[bc5] exp 0451 (tag hw451): coverage %s: %zu live threads: %zu armed directly, %zu started after the arm (inherited), %zu started in or before the arm's window and not armed directly%s, %zu unreadable\n",
                 when, live, direct, after, window, late != nullptr && window != 0 ? " (armed now)" : "", unknown);
}
inline void loop() {
    pthread_setname_np(pthread_self(), "bc5-hw451");
    std::set<int> &done = g_done;
    std::uint64_t last_cov = 0;
    std::uint64_t printed = 0, fails = 0, last_scan = 0;
    int first_err = 0;
    for (;;) {
        const std::uint64_t now = mono();
        if (last_scan == 0) { // u42b: once; later threads inherit
            last_scan = now;
            int maxfd = -1;
            g_t0 = ticks_now();
            std::lock_guard<std::mutex> clk(g_cmu);
            if (DIR *d = opendir("/proc/self/task")) {
                while (dirent *e = readdir(d)) {
                    const int tid = std::atoi(e->d_name);
                    if (tid <= 0 || done.count(tid) != 0) continue;
                    done.insert(tid);
                    for (std::size_t i = 0; i < g_na; ++i)
                        { const int fd = arm(tid, g_a[i], i); if (fd < 0) { if (fails++ == 0) first_err = errno; } else maxfd = std::max(maxfd, fd); }
                }
                closedir(d);
            }
            g_t1 = ticks_now();
            std::fprintf(stderr, "[bc5] exp 0451 (tag hw451): %zu threads armed once (%zu watchpoints each, inherited by the threads they create), %llu arm failures%s%s; highest perf fd %d\n",
                         done.size(), g_na, static_cast<unsigned long long>(fails), fails != 0 ? ", first: " : "", fails != 0 ? std::strerror(first_err) : "", maxfd);
        }
        if (now - last_cov >= 10'000'000'000ull) { // u42b: coverage every 10 s; window threads armed late
            last_cov = now;
            std::vector<int> late;
            cov("(10 s)", &late);
            for (const int tid : late) {
                { std::lock_guard<std::mutex> lk(g_cmu); if (!done.insert(tid).second) continue; }
                for (std::size_t i = 0; i < g_na; ++i) if (arm(tid, g_a[i], i) < 0) fails++;
            }
        }
        const std::uint64_t n = g_n.load();
        for (; printed < n; ++printed) {
            if (n - printed > kW) { printed = n - kW; continue; }
            const std::uint64_t c = printed + 1;
            if (!(c <= 256 || (c & (c - 1)) == 0)) continue;
            const W w = g_w[printed % kW];
            char comm[32] = "?", path[64];
            std::snprintf(path, sizeof path, "/proc/self/task/%d/comm", w.tid);
            if (FILE *f = std::fopen(path, "r")) { if (std::fgets(comm, sizeof comm, f) != nullptr) comm[std::strcspn(comm, "\n")] = 0; std::fclose(f); }
            Dl_info di{};
            const bool known = w.rip != 0 && dladdr(reinterpret_cast<void *>(w.rip), &di) != 0 && di.dli_fname != nullptr;
            std::fprintf(stderr, "[bc5] exp 0451 (tag hw451): CPU write #%llu to 0x%llx: now 0x%x, by tid %d (%s), RIP 0x%llx (%s%s%s)\n", static_cast<unsigned long long>(c),
                         static_cast<unsigned long long>(w.a), w.v, w.tid, comm, static_cast<unsigned long long>(w.rip), known ? di.dli_fname : "not in a loaded ELF: the title's code or JIT",
                         known && di.dli_sname != nullptr ? " " : "", known && di.dli_sname != nullptr ? di.dli_sname : "");
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
    }
}
inline void start() {
    static std::once_flag once;
    std::call_once(once, [] {
        const char *p = std::getenv("BC5_0451_HOST_WATCH");
        while (p != nullptr && *p != 0 && g_na < 4) {
            char *end = nullptr;
            const std::uint64_t v = std::strtoull(p, &end, 16) & ~3ull;
            if (end == p) break;
            if (v != 0) g_a[g_na++] = v;
            if (*end != ',') break;
            p = end + 1;
        }
        if (g_na == 0) return;
        struct sigaction sa{};
        sa.sa_sigaction = on_trap;
        sa.sa_flags = SA_SIGINFO | SA_RESTART;
        sigemptyset(&sa.sa_mask);
        sigaction(SIGTRAP, &sa, &g_old);
        std::fprintf(stderr, "[bc5] exp 0451 (tag hw451): BC5_0451_HOST_WATCH: %zu hardware write watchpoints (4 bytes each) on every thread:", g_na);
        for (std::size_t i = 0; i < g_na; ++i) std::fprintf(stderr, " 0x%llx", static_cast<unsigned long long>(g_a[i]));
        std::fprintf(stderr, "; each CPU store there logged with thread, value and RIP\n");
        std::thread(loop).detach();
    });
}
// at a step back: the last 8 CPU writes to a (caller may hold any lock; reads the ring only)
inline void last(std::uint64_t a) {
    if (g_na == 0) return;
    cov("at a step back", nullptr);
    const std::uint64_t n = g_n.load(), now = mono();
    int shown = 0;
    for (std::uint64_t k = n; k > 0 && n - k < kW && shown < 8; --k) {
        const W w = g_w[(k - 1) % kW];
        if ((w.a & ~3ull) != a) continue;
        shown++;
        std::fprintf(stderr, "[bc5] exp 0451 (tag hw451):   CPU write #%llu to the label: 0x%x by tid %d, RIP 0x%llx, %.3f ms ago\n", static_cast<unsigned long long>(k), w.v, w.tid,
                     static_cast<unsigned long long>(w.rip), static_cast<double>(now - w.t) / 1e6);
    }
    std::fprintf(stderr, "[bc5] exp 0451 (tag hw451): at this step back: %d CPU writes to the label shown of %llu to all watched words so far (%llu other SIGTRAPs)\n", shown,
                 static_cast<unsigned long long>(n), static_cast<unsigned long long>(g_other.load()));
}
} // namespace hw451
namespace ml451 { // exp 0451 (tag ml451): BC5_0451_LABEL_MULTI, see mkml451b.py
""")
sub('    pthread_setname_np(pthread_self(), "bc5-ml451");\n',
    '    pthread_setname_np(pthread_self(), "bc5-ml451");\n    hw451::start(); // exp 0451 (tag hw451)\n')
sub("    if (ws451::on()) { // exp 0451 (tag ws451)\n", "    hw451::last(lab); // exp 0451 (tag hw451)\n    if (ws451::on()) { // exp 0451 (tag ws451)\n")
open(out, "wb").write(t.encode("utf-8"))
print("hw451b: hardware write watchpoints on the listed label words, every thread (BC5_0451_HOST_WATCH=<addresses>)")
