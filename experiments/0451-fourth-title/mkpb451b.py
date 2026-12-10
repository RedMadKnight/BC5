# BC5 exp 0451 (tag pb451): u47's backend part, direct.cpp after mkog451b.py (applied last). Host part: mknm451h.py.
# usage: python3 -I mkpb451b.py <direct.cpp after mkog451b.py> <out>
#
# Why (u46, RUNS.md): the gfx head waited at the hook of #15196 (REWIND 0x1055c00e20, a second visit of that site in
# job seq 2014). rc451's poller does not key records by address: every record, a re-visit included, is polled on its
# own by reading its REWIND's VALID dword. But the poller never logged its "has no VALID 100 ms after the copy" line for
# #15196 or for 11 other unbuilt records (registered 1.36-1.80 s before the dump), and at the dump bc5-rc451 slept in
# futex_do_wait with 0 CPU ticks. The poller was blocked on a lock, not looking at VALID. Who held it is not in the
# record (mo451's stacks stop at the 40th thread).
#
# pb451, BC5_0451_POLLER_WATCH=1 (catcher, env-gated; the backend archive is shared by normal and lean):
#   - rc451's g_mu becomes Mu451: a std::mutex that keeps its holder (tid, name, the locking call's return address,
#     since when). Always on (a cached tid, a clock read and three stores per lock); behaviour unchanged.
#     g_cv becomes a condition_variable_any for it.
#   - The poller and build() set a phase (poll round, waiting for g_mu, building #id, takes, pm451 marks, lt451 scan,
#     ml451 scan, image copy, after the build) with a heartbeat.
#   - A watcher thread (every 50 ms): when the heartbeat has not moved for 300 ms, it logs the poller's phase and record,
#     the poller's state and wchan, and g_mu's holder (tid, name, return address as kyty_emulator+offset, held ms,
#     state, wchan); again every 1 s of the same episode, at most 10 lines an episode, 64 episodes.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# ---- Mu451 and the phase, inside rc451 before g_mu ----
sub("inline std::mutex g_mu;\ninline std::condition_variable g_cv;\n", r"""// exp 0451 (tag pb451): see mkpb451b.py
inline thread_local int t_pb_tid = 0;
inline std::uint64_t pb_now() { timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); return static_cast<std::uint64_t>(ts.tv_sec) * 1000000000ull + static_cast<std::uint64_t>(ts.tv_nsec); }
struct Mu451 {
    std::mutex m;
    std::atomic<int> tid{0};
    std::atomic<std::uint64_t> since{0};
    std::atomic<const void *> where{nullptr};
    __attribute__((noinline)) void own(const void *ra) {
        if (t_pb_tid == 0) t_pb_tid = static_cast<int>(::gettid());
        tid.store(t_pb_tid, std::memory_order_relaxed), since.store(pb_now(), std::memory_order_relaxed), where.store(ra, std::memory_order_relaxed);
    }
    __attribute__((noinline)) void lock() { m.lock(); own(__builtin_return_address(0)); }
    __attribute__((noinline)) bool try_lock() { if (!m.try_lock()) return false; own(__builtin_return_address(0)); return true; }
    void unlock() { tid.store(0, std::memory_order_relaxed); m.unlock(); }
};
inline Mu451 g_mu;
inline std::condition_variable_any g_cv;
inline std::atomic<int> g_pb_ph{0};             // the poller's phase
inline std::atomic<std::uint64_t> g_pb_id{0}, g_pb_beat{0}, g_pb_t{0};
inline std::atomic<int> g_pb_tid{0};
inline void ph(int p, std::uint64_t id = 0) { g_pb_ph.store(p, std::memory_order_relaxed), g_pb_id.store(id, std::memory_order_relaxed), g_pb_t.store(pb_now(), std::memory_order_relaxed), g_pb_beat.fetch_add(1, std::memory_order_relaxed); }
""")

# every lock of rc451's g_mu takes Mu451
ns_a = t.index("namespace rc451 {\ninline bool on() {")
ns_b = t.index("} // namespace rc451", ns_a)
body = t[ns_a:ns_b]
n1 = body.count("<std::mutex> lk(g_mu)")
body = body.replace("<std::mutex> lk(g_mu)", "<Mu451> lk(g_mu)")
t = t[:ns_a] + body + t[ns_b:]
n2 = t.count("<std::mutex> lk(rc451::g_mu")
t = t.replace("<std::mutex> lk(rc451::g_mu", "<rc451::Mu451> lk(rc451::g_mu")
n3 = t.count("<std::mutex> lk(rc::g_mu")
t = t.replace("<std::mutex> lk(rc::g_mu", "<rc::Mu451> lk(rc::g_mu")
n2 += n3
print("pb451b: %d locks of g_mu inside rc451, %d of rc451::g_mu outside, now Mu451" % (n1, n2))

# ---- the phases ----
sub("inline bool build(Rec &rec) {\n", "inline bool build(Rec &rec) {\n    ph(20, rec.id); // exp 0451 (tag pb451): building\n")
sub("    std::vector<std::size_t> ord; // u46 (bw451)", "    ph(21, rec.id); // pb451: takes\n    std::vector<std::size_t> ord; // u46 (bw451)")
sub("    if (pm_c) // exp 0451 (tag pm451): each piece's mark\n", "    ph(22, rec.id); // pb451: pm451 marks\n    if (pm_c) // exp 0451 (tag pm451): each piece's mark\n")
sub("    if (lt451::on()) // exp 0451 (tag lt451)\n", "    ph(23, rec.id); // pb451: lt451 scan\n    if (lt451::on()) // exp 0451 (tag lt451)\n")
sub("    if (ml451::on()) // exp 0451 (tag ml451)\n        for (std::size_t j = 0; j < np; ++j)\n            ml451::scan(img",
    "    ph(24, rec.id); // pb451: ml451 scan\n    if (ml451::on()) // exp 0451 (tag ml451)\n        for (std::size_t j = 0; j < np; ++j)\n            ml451::scan(img")
sub("    std::memcpy(B.cpu + kD, img.data(), img.size() * 4);\n", "    ph(25, rec.id); // pb451: the image copied\n    std::memcpy(B.cpu + kD, img.data(), img.size() * 4);\n")
sub("            std::unique_lock<Mu451> lk(g_mu);\n            bool pending = false;\n",
    "            ph(10); // pb451: the round waits for g_mu\n            if (g_pb_tid.load() == 0) g_pb_tid.store(static_cast<int>(::gettid()));\n"
    "            std::unique_lock<Mu451> lk(g_mu);\n            ph(11); // pb451: polling\n            bool pending = false;\n")
sub("                g_cv.wait(lk);\n                nap_us = 5;\n", "                ph(12); // pb451: idle\n                g_cv.wait(lk);\n                nap_us = 5;\n")
sub("            const bool ok = build(*p);\n            std::lock_guard<Mu451> lk(g_mu);\n",
    "            const bool ok = build(*p);\n            ph(30, p->id); // pb451: after the build, waits for g_mu\n            std::lock_guard<Mu451> lk(g_mu);\n            ph(31, p->id);\n")

# ---- the watcher ----
sub("inline void start() {\n    static std::once_flag once;\n    std::call_once(once, [] { std::thread(poller).detach(); });\n}\n} // namespace rc451",
    r"""inline const char *ph_name(int p) {
    switch (p) {
    case 10: return "a poll round waiting for g_mu";
    case 11: return "polling (holds g_mu)";
    case 12: return "idle (no pending record)";
    case 20: return "building, before its takes";
    case 21: return "building: its takes (g_mu per take)";
    case 22: return "building: pm451 marks";
    case 23: return "building: lt451 scan";
    case 24: return "building: ml451 scan";
    case 25: return "building: the image copy";
    case 30: return "after a build, waiting for g_mu";
    case 31: return "after a build (holds g_mu)";
    default: return "(not started)";
    }
}
inline void pb_task(int tid, char *st, std::size_t st_n, char *wc, std::size_t wc_n, char *nm, std::size_t nm_n) { // state, wchan, name of a thread of ours
    std::snprintf(st, st_n, "?"), std::snprintf(wc, wc_n, "?"), std::snprintf(nm, nm_n, "?");
    if (tid == 0) return;
    char p[96], b[512];
    std::snprintf(p, sizeof p, "/proc/self/task/%d/stat", tid);
    if (FILE *f = std::fopen(p, "r")) {
        const std::size_t n = std::fread(b, 1, sizeof b - 1, f);
        std::fclose(f);
        b[n] = 0;
        const char *o = std::strchr(b, '('), *c = std::strrchr(b, ')');
        if (o != nullptr && c != nullptr && c > o) {
            std::snprintf(nm, nm_n, "%.*s", static_cast<int>(c - o - 1), o + 1);
            if (c[1] == ' ' && c[2] != 0) std::snprintf(st, st_n, "%c", c[2]);
        }
    }
    std::snprintf(p, sizeof p, "/proc/self/task/%d/wchan", tid);
    if (FILE *f = std::fopen(p, "r")) {
        const std::size_t n = std::fread(b, 1, sizeof b - 1, f);
        std::fclose(f);
        b[n] = 0;
        std::snprintf(wc, wc_n, "%s", n != 0 ? b : "0");
    }
}
inline void pb_watch() {
    pthread_setname_np(pthread_self(), "bc5-pb451");
    Dl_info di{};
    const bool have = dladdr(reinterpret_cast<const void *>(&pb_watch), &di) != 0;
    const std::uintptr_t base = have ? reinterpret_cast<std::uintptr_t>(di.dli_fbase) : 0;
    std::uint64_t last_beat = g_pb_beat.load(), last_move = pb_now(), next_say = 0;
    int ep = 0, lines = 0;
    bool in_ep = false;
    for (;;) {
        std::this_thread::sleep_for(std::chrono::milliseconds(50));
        const std::uint64_t now = pb_now(), beat = g_pb_beat.load();
        const int p = g_pb_ph.load();
        if (beat != last_beat || p == 12) { last_beat = beat, last_move = now; in_ep = false; continue; }
        if (now - last_move < 300'000'000ull) continue;
        if (!in_ep) {
            in_ep = true, lines = 0, next_say = now;
            if (++ep > 64) return;
        }
        if (now < next_say || lines >= 10) continue;
        next_say = now + 1'000'000'000ull, lines++;
        const int ht = g_mu.tid.load();
        const std::uint64_t hs = g_mu.since.load();
        const std::uintptr_t ra = reinterpret_cast<std::uintptr_t>(g_mu.where.load());
        char pst[4], pwc[64], pnm[32], hst[4], hwc[64], hnm[32];
        pb_task(g_pb_tid.load(), pst, sizeof pst, pwc, sizeof pwc, pnm, sizeof pnm);
        pb_task(ht, hst, sizeof hst, hwc, sizeof hwc, hnm, sizeof hnm);
        std::fprintf(stderr, "[bc5] exp 0451 (tag pb451): episode %d: rc451's poller has not moved for %.1f ms: %s, record #%llu; the poller (tid %d) %s %s; g_mu %s",
                     ep, static_cast<double>(now - last_move) / 1e6, ph_name(p), static_cast<unsigned long long>(g_pb_id.load()), g_pb_tid.load(), pst, pwc, ht == 0 ? "is free" : "is held");
        if (ht != 0)
            std::fprintf(stderr, " by tid %d (%s, %s %s) for %.1f ms, locked at kyty_emulator+0x%llx", ht, hnm, hst, hwc, hs != 0 && now > hs ? static_cast<double>(now - hs) / 1e6 : -1.0,
                         static_cast<unsigned long long>(ra >= base ? ra - base : ra));
        std::fprintf(stderr, "\n");
    }
}
inline bool pb_on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_POLLER_WATCH");
        std::fprintf(stderr, "[bc5] exp 0451 (tag pb451): BC5_0451_POLLER_WATCH=%d (1: when rc451's poller stands 300 ms, its phase, its state and g_mu's holder are logged)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
inline void start() {
    static std::once_flag once;
    std::call_once(once, [] {
        std::thread(poller).detach();
        if (pb_on()) std::thread(pb_watch).detach(); // exp 0451 (tag pb451)
    });
}
} // namespace rc451""")
if "#include <dlfcn.h>" not in t:
    t = "#include <dlfcn.h> // exp 0451 (tag pb451)\n" + t
open(out, "wb").write(t.encode("utf-8"))
print("pb451b: rc451's g_mu keeps its holder; the poller's phase watched (BC5_0451_POLLER_WATCH=1)")
