# BC5 exp 0451 (tag mw451): u51's backend catcher, direct.cpp after mkro451b.py (applied last). No host part.
# usage: python3 -I mkmw451b.py <direct.cpp after mkro451b.py> <out>
#
# Why (u49, u50; RUNS.md): in u49 most of the hung gfx job's command words were rewritten in place about 2 s after BC5
# read them, many as the old value in 256-byte units (>> 8, or rounded up first). u50 made those pages read-only on the
# GPU: no GPU client wrote them, and no second GPU mapping covers them. The writer left to find is on the CPU.
#
# mw451, BC5_0451_CPU_TRAP=1 (catcher, normal build; off unless "1"): from BC5_0451_CPU_TRAP_AFTER seconds after the
#   first gfx submit (default 55), each gfx job's pieces (pi451's list, so BC5_0451_PIECE_DETECT=1 is needed) give
#   their 4-KiB pages, and each page whose GPU mapping is writable is made read-only on the CPU (mprotect PROT_READ)
#   right after BC5's read, at the submit. The first CPU write to it then takes a SIGSEGV. mw451's handler (installed at
#   the first arming, before the emulator's own, which it chains to for every other fault) finds the page in its table,
#   makes it read-write again and records the thread id, the RIP, the address and the 32-bit word there before the
#   write. The write then retries and succeeds: the title goes on. A page is armed again by the next job that holds it.
#   - A printer thread (bc5-mw451) reads each recorded word again 5 ms or more later and names the writer: thread
#     name (/proc/self/task/<tid>/comm) and the RIP's mapping (/proc/self/maps: a module + offset, or "the title's
#     code"). It flags a write whose new word is the old one >> 8 (or rounded up to 256 first): u49's pattern.
#   - Lines: the first 300 events; every flagged event (up to 2,000); every 10 s the 16 commonest writers.
#   - Two threads faulting on one page at once: the second finds the page already disarmed but known (a second
#     table), makes it read-write and retries. A fault on any other address goes to the emulator's handler as before.
#   - Only pages in the title's memfd mappings whose GPU mapping is writable are armed (their CPU mapping is
#     read-write too), so restoring PROT_READ | PROT_WRITE gives each page back its own protection.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("#include <thread> // exp 0451 (tag jt451)\n",
    "#include <thread> // exp 0451 (tag jt451)\n#include <sys/mman.h> // exp 0451 (tag mw451)\n#include <signal.h> // exp 0451 (tag mw451)\n#include <ucontext.h> // exp 0451 (tag mw451)\n#include <fstream> // exp 0451 (tag mw451)\n")

sub("SubmitResult Device::submit_impl(std::span<const std::uint32_t> ib, const policy::FilterOptions &opt,\n",
    r'''namespace mw451 { // exp 0451 (tag mw451): see mkmw451b.py
inline bool on() {
    static const bool b = [] { const char *e = std::getenv("BC5_0451_CPU_TRAP"); const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
        std::fprintf(stderr, "[bc5] exp 0451 (tag mw451): BC5_0451_CPU_TRAP=%d (the title's gfx command pages read-only on the CPU after BC5's read; the first writer of each named)\n", v ? 1 : 0);
        return v; }();
    return b;
}
inline double after_s() { static const double v = [] { const char *e = std::getenv("BC5_0451_CPU_TRAP_AFTER"); return e != nullptr && e[0] != 0 ? std::atof(e) : 55.0; }(); return v; }
inline double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
inline double t0() { static const double v = now(); return v; }
constexpr std::size_t kSlots = 8192, kEv = 1u << 16;
inline std::atomic<std::uint64_t> g_armed[kSlots]; // pages read-only now (0: empty)
inline std::atomic<std::uint64_t> g_ever[kSlots];  // pages ever armed (open addressing by page)
struct Ev { std::uint64_t addr, rip; std::uint32_t old; int tid; double t; };
inline Ev g_ev[kEv];
inline std::atomic<std::uint64_t> g_n{0}, g_arms{0}, g_retry{0}, g_lost{0};
inline struct sigaction g_old {};
inline std::size_t h(std::uint64_t pg) { return static_cast<std::size_t>((pg >> 12) * 0x9E3779B97F4A7C15ull >> 51) & (kSlots - 1); }
inline bool ever_has(std::uint64_t pg) {
    for (std::size_t i = h(pg), k = 0; k < kSlots; ++k, i = (i + 1) & (kSlots - 1)) {
        const std::uint64_t v = g_ever[i].load(std::memory_order_acquire);
        if (v == pg) return true;
        if (v == 0) return false;
    }
    return false;
}
inline void ever_add(std::uint64_t pg) {
    for (std::size_t i = h(pg), k = 0; k < kSlots; ++k, i = (i + 1) & (kSlots - 1)) {
        std::uint64_t v = g_ever[i].load();
        if (v == pg) return;
        if (v == 0 && g_ever[i].compare_exchange_strong(v, pg)) return;
        if (v == pg) return;
    }
}
inline bool take(std::uint64_t pg) { // the handler: disarm pg if armed
    for (std::size_t i = h(pg), k = 0; k < kSlots; ++k, i = (i + 1) & (kSlots - 1)) {
        std::uint64_t v = g_armed[i].load(std::memory_order_acquire);
        if (v == pg) return g_armed[i].compare_exchange_strong(v, 1); // 1: a tombstone
        if (v == 0) return false;
    }
    return false;
}
inline bool arm_slot(std::uint64_t pg) { // false: already armed or table full
    std::size_t tomb = kSlots;
    for (std::size_t i = h(pg), k = 0; k < kSlots; ++k, i = (i + 1) & (kSlots - 1)) {
        std::uint64_t v = g_armed[i].load();
        if (v == pg) return false;
        if (v == 1 && tomb == kSlots) tomb = i;
        if (v == 0) {
            const std::size_t j = tomb != kSlots ? tomb : i;
            std::uint64_t e = g_armed[j].load();
            return (e == 0 || e == 1) && g_armed[j].compare_exchange_strong(e, pg);
        }
    }
    return false;
}
inline void handler(int sig, siginfo_t *si, void *uc) {
    const std::uint64_t a = reinterpret_cast<std::uint64_t>(si->si_addr), pg = a & ~0xfffull;
    if (sig == SIGSEGV && a != 0 && ever_has(pg)) {
        const bool mine = take(pg);
        const std::uint32_t old = *reinterpret_cast<const volatile std::uint32_t *>(a & ~3ull);
        ::mprotect(reinterpret_cast<void *>(pg), 0x1000, PROT_READ | PROT_WRITE);
        if (!mine) { g_retry.fetch_add(1, std::memory_order_relaxed); return; }
        const std::uint64_t n = g_n.fetch_add(1, std::memory_order_acq_rel);
        if (n < kEv) {
            Ev &e = g_ev[n];
            e.addr = a, e.old = old, e.tid = static_cast<int>(::syscall(SYS_gettid)), e.t = now();
            e.rip = static_cast<std::uint64_t>(static_cast<ucontext_t *>(uc)->uc_mcontext.gregs[REG_RIP]);
        } else g_lost.fetch_add(1, std::memory_order_relaxed);
        return;
    }
    if ((g_old.sa_flags & SA_SIGINFO) != 0 && g_old.sa_sigaction != nullptr) { g_old.sa_sigaction(sig, si, uc); return; }
    if (g_old.sa_handler == SIG_IGN) return;
    if (g_old.sa_handler == SIG_DFL || g_old.sa_handler == nullptr) { ::signal(sig, SIG_DFL); ::raise(sig); return; }
    g_old.sa_handler(sig);
}
struct Map { std::uint64_t a, b, off; std::string name; };
inline std::vector<Map> read_maps() {
    std::vector<Map> v;
    std::ifstream f("/proc/self/maps");
    std::string l;
    while (std::getline(f, l)) {
        Map m{};
        unsigned long long a = 0, b = 0, off = 0;
        char perm[8] = {}, dev[16] = {};
        unsigned long long ino = 0;
        int pos = 0;
        if (std::sscanf(l.c_str(), "%llx-%llx %7s %llx %15s %llu %n", &a, &b, perm, &off, dev, &ino, &pos) < 6) continue;
        m.a = a, m.b = b, m.off = off;
        m.name = pos > 0 && static_cast<std::size_t>(pos) <= l.size() ? l.substr(static_cast<std::size_t>(pos)) : std::string();
        if (m.name.empty()) m.name = "(anonymous)";
        if (m.name.find("Kyty") != std::string::npos || m.name.find("memfd") != std::string::npos) m.name = "the title's code (" + m.name.substr(0, 40) + ")";
        else if (const auto s = m.name.rfind('/'); s != std::string::npos) m.name = m.name.substr(s + 1);
        v.push_back(std::move(m));
    }
    return v;
}
inline std::string where(const std::vector<Map> &mp, std::uint64_t rip) {
    for (const Map &m : mp)
        if (rip >= m.a && rip < m.b) { char s[96]; std::snprintf(s, sizeof s, "+0x%llx", static_cast<unsigned long long>(rip - m.a + m.off)); return m.name + s; }
    return "(no mapping)";
}
inline std::string comm(int tid) {
    std::ifstream f("/proc/self/task/" + std::to_string(tid) + "/comm");
    std::string s;
    std::getline(f, s);
    return s.empty() ? "?" : s;
}
inline void printer() {
    pthread_setname_np(pthread_self(), "bc5-mw451");
    std::uint64_t done = 0, said = 0, flagged = 0;
    std::map<std::string, std::uint64_t> by;
    std::vector<Map> mp = read_maps();
    double next_maps = now() + 2, next_sum = now() + 10;
    for (;;) {
        std::this_thread::sleep_for(std::chrono::milliseconds(20));
        const double tn = now();
        if (tn >= next_maps) mp = read_maps(), next_maps = tn + 2;
        const std::uint64_t n = std::min<std::uint64_t>(g_n.load(), kEv);
        while (done < n) {
            const Ev &e = g_ev[done];
            if (e.t == 0 || tn - e.t < 0.005) break; // not filled yet, or too fresh to read the new word
            ++done;
            const std::uint32_t nw = *reinterpret_cast<const volatile std::uint32_t *>(e.addr & ~3ull);
            const bool f8 = e.old != 0 && (nw == (e.old >> 8) || nw == ((e.old + 0xffu) >> 8));
            const std::string who = comm(e.tid) + " at " + where(mp, e.rip);
            by[who]++;
            if (f8) flagged++;
            if (said < 300 || (f8 && flagged <= 2000)) {
                said++;
                std::fprintf(stderr, "[bc5] exp 0451 (tag mw451): %s%.3f: page 0x%llx written by tid %d %s; word at 0x%llx 0x%08x -> 0x%08x\n",
                             f8 ? "256-UNIT WRITE: " : "", e.t, static_cast<unsigned long long>(e.addr & ~0xfffull), e.tid, who.c_str(),
                             static_cast<unsigned long long>(e.addr & ~3ull), e.old, nw);
            }
        }
        if (tn >= next_sum) {
            next_sum = tn + 10;
            std::vector<std::pair<std::uint64_t, std::string>> v;
            for (const auto &[k, c] : by) v.emplace_back(c, k);
            std::sort(v.rbegin(), v.rend());
            std::fprintf(stderr, "[bc5] exp 0451 (tag mw451): %.3f: %llu arms, %llu first writes (%llu flagged 256-unit), %llu retries, %llu lost; commonest writers:\n", tn,
                         static_cast<unsigned long long>(g_arms.load()), static_cast<unsigned long long>(done), static_cast<unsigned long long>(flagged),
                         static_cast<unsigned long long>(g_retry.load()), static_cast<unsigned long long>(g_lost.load()));
            for (std::size_t i = 0; i < v.size() && i < 16; ++i)
                std::fprintf(stderr, "[bc5] exp 0451 (tag mw451):   %llu  %s\n", static_cast<unsigned long long>(v[i].first), v[i].second.c_str());
        }
    }
}
inline void install() {
    static std::once_flag o;
    std::call_once(o, [] {
        struct sigaction sa {};
        sa.sa_sigaction = handler;
        sa.sa_flags = SA_SIGINFO | SA_ONSTACK | SA_NODEFER;
        sigemptyset(&sa.sa_mask);
        const int rc = ::sigaction(SIGSEGV, &sa, &g_old);
        std::fprintf(stderr, "[bc5] exp 0451 (tag mw451): SIGSEGV handler installed (rc %d), the old one %s\n", rc,
                     (g_old.sa_flags & SA_SIGINFO) != 0 ? "an sa_sigaction (chained)" : g_old.sa_handler == SIG_DFL ? "SIG_DFL" : "an sa_handler (chained)");
        std::thread(printer).detach();
    });
}
} // namespace mw451
SubmitResult Device::submit_impl(std::span<const std::uint32_t> ib, const policy::FilterOptions &opt,
''')

sub("    if (r.rc == 0 && pi451::detect_on() && !pi_snaps.empty()) pi451::record(cur, ring, req.seq_no, std::move(pi_snaps)); // exp 0451 (tag pi451)\n",
    r'''    if (r.rc == 0 && mw451::on() && ring == kGfxRing && !pi_snaps.empty() && (mw451::t0(), mw451::now() - mw451::t0() >= mw451::after_s())) { // exp 0451 (tag mw451)
        mw451::install();
        for (const auto &mw_s : pi_snaps) {
            const std::uint64_t mw_a = reinterpret_cast<std::uint64_t>(mw_s.src);
            if (mw_a == 0 || mw_s.n == 0 || mw_a >= 0x1000'0000'0000ull) continue;
            for (std::uint64_t mw_p = mw_a & ~0xfffull; mw_p < mw_a + mw_s.n * 4; mw_p += 0x1000) {
                bool mw_rw = false;
                for (const auto &mw_m : impl_->shared_maps)
                    if (mw_p >= mw_m.va && mw_p < mw_m.va + mw_m.size) { mw_rw = !mw_m.readonly; break; }
                if (!mw_rw) continue;
                mw451::ever_add(mw_p);
                if (!mw451::arm_slot(mw_p)) continue;
                if (::mprotect(reinterpret_cast<void *>(mw_p), 0x1000, PROT_READ) == 0) mw451::g_arms++;
                else { std::uint64_t mw_e = mw_p; (void)mw451::take(mw_e); }
            }
        }
    }
    if (r.rc == 0 && pi451::detect_on() && !pi_snaps.empty()) pi451::record(cur, ring, req.seq_no, std::move(pi_snaps)); // exp 0451 (tag pi451)
''')
open(out, "wb").write(t.encode("utf-8"))
print("mw451b: command pages read-only on the CPU after BC5's read; first writers named (BC5_0451_CPU_TRAP=1)")
