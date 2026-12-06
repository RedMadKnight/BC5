# BC5 exp 0451 (tags pi451, pk451): the stale-copy detector and the in-place fix for chained pieces (u23, backend).
# usage: python3 -I mkpi451b.py <backend src/direct.cpp, export 8b628407> <out>
#
# The question (F956, the top's order of 2026-12-05 for u23). On the PS5 the GPU fetches a chained ring live, so the
# title may keep writing pieces it has chained after the submit. BC5 copies every piece the filter changed into its
# scratch at the submit (ip448 ran 0 pieces in place in the fourth title: each held a RELEASE_MEM the filter edits,
# policy.cpp uc439/rl448). A copy taken before the title has finished a piece runs the old words.
#
# pi451, BC5_0451_PIECE_DETECT=1 (off unless "1"). Each copied chained or called piece (not the root IB: a first build
# took it too, and BC5's own reused 57-dword root buffers filled the line budget in a minute, run u23a-void) is kept as it was read at its
# filter: a copy of its dwords (up to 128 MiB in flight; past that a hash only) and the time. When the job's fence is
# met or times out (Device::finish), when its slot is taken again, or at sw451's stall (bc5_pi451_stall), the guest's
# piece is read again (process_vm_readv: the title may have unmapped it) and compared. A difference is one line: the
# job, the piece (index, depth, address, size), how many dwords differ and their span, the first one's offset, old and
# new value, the packet it is in, and the time from the copy to this check (an upper bound for when it changed). No
# walk of the chain after the submit: the check reads only the pieces the submit already listed.
#
# pk451, BC5_0451_PIECE_INPLACE=1 (off unless "1"; needs ip448, on by default). The PS5 way, as far as BC5 can:
#  - A piece whose only edits are field rewrites the filter makes the same way on every pass (RELEASE_MEM: the event
#    field of cs_done_to_bottom_of_pipe, DST_SEL of uc439/rl448, INT_SEL; EVENT_WRITE_EOP INT_SEL; the DISPATCH
#    initiator's ordered-append bit) gets those fields written into the guest's own piece (a compare-and-swap per
#    dword on the value the filter read; undone if any swap loses to a guest write) and then runs in place, from the
#    guest's memory, like an unchanged piece. Only pages /proc/self/maps names writable are written.
#  - Every other piece is still copied, with its reason counted (the first edit: its packet, and which dword). Such a
#    piece is read again just before the kernel call (after the submit gate's wait, under the device lock): when its
#    words changed since the filter, it is filtered again from the new words and its scratch copy replaced, with its
#    IB packets pointed again. A chained target that is not one of the job's pieces is cut (NOP), as at the submit.
#  - One line at each power of two of jobs with pieces: pieces in place, written back, copied by reason, copies
#    refreshed late, and the longest time from a filter to its kernel call.
# Known risk: a piece run in place follows the guest's chain live, so a chain the title adds after the submit runs
# without BC5's filter or its mapping check (what the PS5 does; a GPU fault there is a finding, not a regression).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""#include <pthread.h> // exp 0448 (tag vc448)
""", """#include <pthread.h> // exp 0448 (tag vc448)
#include <string> // exp 0451 (tags pi451, pk451)
#include <time.h>
#include <vector>
""")

CORE = r"""
// exp 0451 (tags pi451, pk451): see mkpi451b.py
namespace pi451 {
inline bool env1(const char *n) { const char *e = std::getenv(n); return e != nullptr && e[0] == '1' && e[1] == 0; }
inline bool detect_on() {
    static const bool b = [] {
        const bool v = env1("BC5_0451_PIECE_DETECT");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag pi451): BC5_0451_PIECE_DETECT=1 (each copied piece kept as filtered, compared with the guest's at the job's end, its slot's reuse or a stall)\n");
        return v;
    }();
    return b;
}
inline bool inplace_on() {
    static const bool b = [] {
        const bool v = env1("BC5_0451_PIECE_INPLACE");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag pk451): BC5_0451_PIECE_INPLACE=1 (field rewrites written into the guest's piece, which then runs in place; other pieces copied again just before the kernel call when changed)\n");
        return v;
    }();
    return b;
}
inline bool want() { return detect_on() || inplace_on(); }
inline std::uint64_t now_ns() {
    timespec ts{};
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return static_cast<std::uint64_t>(ts.tv_sec) * 1000000000ull + static_cast<std::uint64_t>(ts.tv_nsec);
}
inline std::uint64_t fnv(const std::uint32_t *p, std::size_t n) {
    std::uint64_t h = 1469598103934665603ull;
    for (std::size_t i = 0; i < n; ++i) { h ^= p[i]; h *= 1099511628211ull; }
    return h;
}
// a read of the guest's memory that cannot fault (the title may have unmapped the piece since)
inline bool read_safe(const std::uint32_t *s, std::size_t n, std::uint32_t *o) {
    iovec l{o, n * 4}, rm{const_cast<std::uint32_t *>(s), n * 4};
    return process_vm_readv(getpid(), &l, 1, &rm, 1, 0) == static_cast<ssize_t>(n * 4);
}
inline std::atomic<std::uint64_t> g_bytes{0}, g_lines{0}, g_checked{0}, g_changed{0}, g_dw{0}, g_unreadable{0}, g_jobs_done{0};
constexpr std::uint64_t kBudget = 128ull << 20;
constexpr std::uint64_t kLines = 4000;
struct Budget { // the copy's bytes, given back when the copy goes
    std::uint64_t b = 0;
    Budget() = default;
    Budget(Budget &&o) noexcept : b(std::exchange(o.b, 0)) {}
    Budget &operator=(Budget &&o) noexcept { g_bytes -= b; b = std::exchange(o.b, 0); return *this; }
    ~Budget() { g_bytes -= b; }
};
struct Snap {
    std::uint32_t k = 0;
    int depth = 0;
    const std::uint32_t *src = nullptr;
    std::size_t n = 0;
    std::uint64_t hash = 0, t_ns = 0;
    bool late = false;
    std::vector<std::uint32_t> copy;
    Budget bud;
};
inline Snap snap(std::size_t k, int depth, const std::uint32_t *s, std::size_t n) {
    Snap x;
    x.k = static_cast<std::uint32_t>(k), x.depth = depth, x.src = s, x.n = n, x.t_ns = now_ns();
    if (detect_on() && g_bytes.load(std::memory_order_relaxed) + n * 4 <= kBudget) {
        x.copy.resize(n);
        if (read_safe(s, n, x.copy.data())) {
            g_bytes += n * 4;
            x.bud.b = n * 4;
            x.hash = fnv(x.copy.data(), n);
            return x;
        }
        x.copy.clear();
    }
    x.hash = fnv(s, n); // the filter reads it right after this
    return x;
}
inline std::uint32_t op_at(const std::uint32_t *d, std::size_t n, std::size_t at, std::size_t &pkt) {
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = d[i], type = h >> 30;
        std::size_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
        if (at < i + len) { pkt = i; return type == 3 ? (h >> 8) & 0xff : 0x100u + type; }
        i += len;
    }
    pkt = n;
    return 0x1ffu;
}
struct Job { int ring = -1; std::uint64_t seq = 0; bool live = false; std::vector<Snap> s; };
inline std::mutex g_mu;
inline std::vector<Job> g_jobs; // by slot
inline void check_job(int slot, Job &j, const char *when) {
    const std::uint64_t now = now_ns();
    std::vector<std::uint32_t> live;
    for (Snap &s : j.s) {
        g_checked++;
        live.resize(s.n);
        if (!read_safe(s.src, s.n, live.data())) {
            g_unreadable++;
            if (g_lines++ < kLines)
                std::fprintf(stderr, "[bc5] exp 0451 (tag pi451): %s: ring %d seq %llu slot %d piece %u at %p: no longer readable\n", when, j.ring,
                             static_cast<unsigned long long>(j.seq), slot, s.k, static_cast<const void *>(s.src));
            continue;
        }
        if (fnv(live.data(), s.n) == s.hash) continue;
        g_changed++;
        const double ms = static_cast<double>(now - s.t_ns) / 1e6;
        if (s.copy.empty()) {
            if (g_lines++ < kLines)
                std::fprintf(stderr, "[bc5] exp 0451 (tag pi451): %s: ring %d seq %llu slot %d: copied piece %u depth %d at %p, %zu dwords, changed after its copy (hash only, over the budget); copy -> check %.3f ms%s\n",
                             when, j.ring, static_cast<unsigned long long>(j.seq), slot, s.k, s.depth, static_cast<const void *>(s.src), s.n, ms, s.late ? ", copied again late" : "");
            continue;
        }
        std::size_t first = s.n, last = 0, nd = 0;
        for (std::size_t i = 0; i < s.n; ++i)
            if (live[i] != s.copy[i]) { if (first == s.n) first = i; last = i; nd++; }
        g_dw += nd;
        std::size_t pkt = 0;
        const std::uint32_t op = op_at(s.copy.data(), s.n, first, pkt);
        if (g_lines++ < kLines)
            std::fprintf(stderr, "[bc5] exp 0451 (tag pi451): %s: ring %d seq %llu slot %d: copied piece %u depth %d at %p, %zu dwords, changed after its copy: %zu dwords differ in +%zu..+%zu, the first at +%zu: 0x%08x -> 0x%08x (in packet op 0x%02x at +%zu, its dword %zu); copy -> check %.3f ms%s\n",
                         when, j.ring, static_cast<unsigned long long>(j.seq), slot, s.k, s.depth, static_cast<const void *>(s.src), s.n, nd, first, last, first,
                         s.copy[first], live[first], op, pkt, first - pkt, ms, s.late ? ", copied again late" : "");
    }
}
inline void record(int slot, int ring, std::uint64_t seq, std::vector<Snap> &&s) {
    if (slot < 0) return;
    std::lock_guard<std::mutex> lk(g_mu);
    if (g_jobs.size() <= static_cast<std::size_t>(slot)) g_jobs.resize(static_cast<std::size_t>(slot) + 1);
    Job &j = g_jobs[static_cast<std::size_t>(slot)];
    if (j.live) check_job(slot, j, "slot taken again");
    j.ring = ring, j.seq = seq, j.live = true, j.s = std::move(s);
}
inline void at_finish(std::uint32_t slot, std::uint64_t seq, bool ok, bool timed_out) {
    if (!detect_on() || (!ok && !timed_out)) return;
    std::lock_guard<std::mutex> lk(g_mu);
    if (slot >= g_jobs.size()) return;
    Job &j = g_jobs[slot];
    if (!j.live || j.seq != seq) return;
    check_job(static_cast<int>(slot), j, timed_out ? "job timed out" : "job done");
    j.live = false;
    j.s.clear();
    const std::uint64_t d = ++g_jobs_done;
    if ((d & (d - 1)) == 0)
        std::fprintf(stderr, "[bc5] exp 0451 (tag pi451): %llu jobs checked: %llu copied pieces compared, %llu changed after their copy (%llu dwords), %llu unreadable; %.1f MiB of copies held\n",
                     static_cast<unsigned long long>(d), static_cast<unsigned long long>(g_checked.load()), static_cast<unsigned long long>(g_changed.load()),
                     static_cast<unsigned long long>(g_dw.load()), static_cast<unsigned long long>(g_unreadable.load()), static_cast<double>(g_bytes.load()) / 1048576.0);
}
inline void stall_all() {
    if (!detect_on()) return;
    std::lock_guard<std::mutex> lk(g_mu);
    std::size_t n = 0;
    for (const Job &j : g_jobs) n += j.live ? 1 : 0;
    std::fprintf(stderr, "[bc5] exp 0451 (tag pi451): stall: %zu jobs with copied pieces in flight; each compared now\n", n);
    for (std::size_t i = 0; i < g_jobs.size(); ++i)
        if (g_jobs[i].live) check_job(static_cast<int>(i), g_jobs[i], "stall");
    std::fprintf(stderr, "[bc5] exp 0451 (tag pi451): stall: so far %llu copied pieces compared, %llu changed after their copy (%llu dwords)\n",
                 static_cast<unsigned long long>(g_checked.load()), static_cast<unsigned long long>(g_changed.load()), static_cast<unsigned long long>(g_dw.load()));
}

// pk451: the pages the guest may write, from /proc/self/maps, read again at most every 2 s
inline std::mutex g_wr_mu;
inline std::vector<std::pair<std::uint64_t, std::uint64_t>> g_wr;
inline std::uint64_t g_wr_t = 0, g_wr_reads = 0;
inline bool writable(std::uint64_t a, std::uint64_t n) {
    std::lock_guard<std::mutex> lk(g_wr_mu);
    auto in = [&] {
        for (const auto &[lo, hi] : g_wr) if (a >= lo && a + n <= hi) return true;
        return false;
    };
    if (in()) return true;
    const std::uint64_t now = now_ns();
    if (g_wr_t != 0 && now - g_wr_t < 2000000000ull) return false;
    g_wr_t = now, g_wr_reads++;
    g_wr.clear();
    if (std::FILE *f = std::fopen("/proc/self/maps", "r")) {
        char line[512];
        while (std::fgets(line, sizeof line, f) != nullptr) {
            unsigned long long lo = 0, hi = 0;
            char perms[5] = {};
            if (std::sscanf(line, "%llx-%llx %4s", &lo, &hi, perms) == 3 && perms[0] == 'r' && perms[1] == 'w') {
                if (!g_wr.empty() && g_wr.back().second == lo) g_wr.back().second = hi;
                else g_wr.push_back({lo, hi});
            }
        }
        std::fclose(f);
    }
    return in();
}
inline std::uint32_t allowed_mask(std::uint32_t op, std::size_t j) {
    if (op == 0x49) return j == 1 ? 0xf3fu : j == 2 ? 0x03030000u : 0u; // RELEASE_MEM: event (cs_done), DST_SEL, INT_SEL
    if (op == 0x47) return j == 3 ? 0x03000000u : 0u;                   // EVENT_WRITE_EOP: INT_SEL
    if (op == 0x15) return j == 4 ? 0x8u : 0u;                          // DISPATCH_DIRECT: ordered append
    if (op == 0x16) return j == 2 ? 0x8u : 0u;                          // DISPATCH_INDIRECT: ordered append
    return 0;
}
inline std::mutex g_why_mu;
inline std::map<std::string, std::uint64_t> g_why;
inline std::atomic<std::uint64_t> g_back{0}, g_late{0}, g_late_cut{0}, g_max_wait_us{0}, g_jobs_pk{0}, g_in{0}, g_pieces{0};
inline void why(const std::string &w) { std::lock_guard<std::mutex> lk(g_why_mu); g_why[w]++; }
// The filter's output `o` differs from the guest's piece `s`: when every difference is a field rewrite, write those
// fields into the guest's piece and say yes.
inline bool write_back(const std::uint32_t *o, const std::uint32_t *s, std::size_t n) {
    std::vector<std::pair<std::size_t, std::uint32_t>> cas; // where, the guest's value the filter saw
    char w[96];
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = s[i], type = h >> 30;
        std::size_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
        if (i + len > n) len = n - i;
        const std::uint32_t op = type == 3 ? (h >> 8) & 0xff : 0x100u + type;
        for (std::size_t j = 0; j < len; ++j) {
            const std::uint32_t a = s[i + j], b = o[i + j];
            if (a == b) continue;
            if (j == 0) { std::snprintf(w, sizeof w, "op 0x%02x replaced or dropped", op); why(w); return false; }
            if (((a ^ b) & ~(type == 3 ? allowed_mask(op, j) : 0u)) != 0) { std::snprintf(w, sizeof w, "op 0x%02x dword %zu", op, j); why(w); return false; }
            cas.push_back({i + j, a});
        }
        i += len;
    }
    if (cas.empty()) return true;
    if (!writable(reinterpret_cast<std::uint64_t>(s), n * 4)) { why("not writable"); return false; }
    auto *g = const_cast<std::uint32_t *>(s);
    for (std::size_t c = 0; c < cas.size(); ++c) {
        std::uint32_t e = cas[c].second;
        if (!__atomic_compare_exchange_n(g + cas[c].first, &e, o[cas[c].first], false, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST)) {
            for (std::size_t u = 0; u < c; ++u) {
                std::uint32_t e2 = o[cas[u].first];
                __atomic_compare_exchange_n(g + cas[u].first, &e2, cas[u].second, false, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST);
            }
            why("the guest wrote the packet meanwhile");
            return false;
        }
    }
    g_back++;
    return true;
}
inline void note_job(std::size_t pieces, std::size_t in) {
    g_pieces += pieces, g_in += in;
    const std::uint64_t j = ++g_jobs_pk;
    if ((j & (j - 1)) != 0) return;
    std::string r;
    {
        std::lock_guard<std::mutex> lk(g_why_mu);
        for (const auto &[k, v] : g_why) r += "; " + k + " " + std::to_string(v);
    }
    std::fprintf(stderr, "[bc5] exp 0451 (tag pk451): %llu jobs with pieces: %llu pieces, %llu in place (%llu after a write-back); copied again late %llu (%llu chains cut then); longest filter -> kernel call %.3f ms; first edits of the copied%s\n",
                 static_cast<unsigned long long>(j), static_cast<unsigned long long>(g_pieces.load()), static_cast<unsigned long long>(g_in.load()),
                 static_cast<unsigned long long>(g_back.load()), static_cast<unsigned long long>(g_late.load()), static_cast<unsigned long long>(g_late_cut.load()),
                 static_cast<double>(g_max_wait_us.load()) / 1e3, r.empty() ? ": none" : r.c_str());
}
} // namespace pi451
"""

sub("""    std::size_t out_n = 0; // exp 0439 (tag cs439): the size after the piece's state stack grew it (0: n)
};
""", """    std::size_t out_n = 0; // exp 0439 (tag cs439): the size after the piece's state stack grew it (0: n)
};
""" + CORE)

sub("""    std::vector<std::vector<std::uint32_t>> sc439_pb(pieces.size()); // exp 0439 (tag sr439c): each piece's block
""", """    std::vector<std::vector<std::uint32_t>> sc439_pb(pieces.size()); // exp 0439 (tag sr439c): each piece's block
    std::vector<pi451::Snap> pi_snaps; // exp 0451 (tags pi451, pk451): each piece as filtered
    std::vector<policy::FilterOptions> pk_opts(pi451::inplace_on() ? pieces.size() : 0); // exp 0451 (tag pk451): its filter options
""")

sub("""    for (std::size_t k = 0; k < pieces.size(); ++k) {
        const Piece &pc = pieces[k];
        if (k == 1) { // the main copy is done; what follows are the nested filters
""", """    for (std::size_t k = 0; k < pieces.size(); ++k) {
        const Piece &pc = pieces[k];
        if (k != 0 && pi451::want()) pi_snaps.push_back(pi451::snap(k, pc.depth, pc.src, pc.n)); // exp 0451 (tags pi451, pk451): the chained and called pieces
        if (k == 1) { // the main copy is done; what follows are the nested filters
""")

sub("""        std::vector<std::uint32_t> cs_io; // exp 0439 (tag cs439): the piece's filtered copy when its state stack runs
""", """        if (!pk_opts.empty()) pk_opts[k] = nested_opt; // exp 0451 (tag pk451)
        std::vector<std::uint32_t> cs_io; // exp 0439 (tag cs439): the piece's filtered copy when its state stack runs
""")

sub("""            if (std::memcmp(dst + pc.off, pc.src, pc.n * sizeof(std::uint32_t)) != 0) { ip_changed++; continue; }
""", """            if (std::memcmp(dst + pc.off, pc.src, pc.n * sizeof(std::uint32_t)) != 0) { // exp 0451 (tag pk451): or its edits written back
                if (!pi451::inplace_on() || !opt.mapped(reinterpret_cast<std::uint64_t>(pc.src), static_cast<std::uint64_t>(pc.n) * 4u) ||
                    !pi451::write_back(dst + pc.off, pc.src, pc.n)) { ip_changed++; continue; }
            }
""")

sub("""    // Point the surviving INDIRECT_BUFFER packets at the scratch copies.
""", """    if (!pi_snaps.empty()) { // exp 0451 (tags pi451, pk451): only the copied pieces are kept
        std::erase_if(pi_snaps, [&](const pi451::Snap &s) { return s.k < inplace.size() && inplace[s.k] != 0; });
        if (pi451::inplace_on() && pieces.size() > 1) {
            std::size_t in = 0;
            for (std::size_t k = 1; k < pieces.size(); ++k) in += inplace[k] ? 1 : 0;
            pi451::note_job(pieces.size() - 1, in);
        }
    }
    // Point the surviving INDIRECT_BUFFER packets at the scratch copies.
""")

sub("""    if (split) { // exp 0436 (tag su436): the kernel call without the lock; the caller keeps this ring's order
        lock.unlock();
        (*before_call)();
    }
    const double t0 = now_ms();
""", """    if (split) { // exp 0436 (tag su436): the kernel call without the lock; the caller keeps this ring's order
        lock.unlock();
        (*before_call)();
    }
    if (pi451::inplace_on() && !pi_snaps.empty()) { // exp 0451 (tag pk451): a copied piece the guest changed since its filter is copied again now
        static const bool pk_dk = pi451::env1("BC5_0439_DCC_UNCOMPRESSED");
        if (split) lock.lock();
        const std::uint64_t now = pi451::now_ns();
        auto *slot_dw = static_cast<std::uint32_t *>(impl_->slots[cur].cpu);
        std::vector<std::uint32_t> live, fo;
        for (pi451::Snap &s : pi_snaps) {
            const std::uint64_t us = (now - s.t_ns) / 1000;
            for (std::uint64_t m = pi451::g_max_wait_us.load(); us > m && !pi451::g_max_wait_us.compare_exchange_weak(m, us);) {}
            const std::size_t k = s.k;
            if (k == 0 || k >= pieces.size() || k >= pk_opts.size() || !sc439_pb[k].empty() || pieces[k].out_n != 0 || cs_stack || pk_dk) continue;
            live.resize(s.n);
            if (!pi451::read_safe(s.src, s.n, live.data()) || pi451::fnv(live.data(), s.n) == s.hash) continue;
            fo.assign(s.n, 0);
            policy::FilterStats st;
            policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(live.data(), s.n), std::span<std::uint32_t>(fo), pk_opts[k], st);
            if (!comp && cs439::env().push_no_clear) cs439::push_nops(live.data(), fo.data(), s.n, policy::kNop);
            for (std::size_t i = 0; i < s.n;) { // its IB packets pointed again, as below at the submit
                const std::uint32_t h = fo[i], type = h >> 30;
                std::size_t len = 1;
                if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
                if (i + len > s.n) break;
                const std::uint32_t op = (h >> 8) & 0xff;
                if (type == 3 && (op == 0x3f || op == 0x33) && len >= 4) {
                    const std::uint64_t a = (static_cast<std::uint64_t>(fo[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(fo[i + 2] & 0xffu) << 32);
                    const std::size_t tn = fo[i + 3] & 0xfffffu;
                    bool found = false;
                    for (std::size_t q = 0; q < pieces.size(); ++q) {
                        if (reinterpret_cast<std::uint64_t>(pieces[q].src) != a || pieces[q].n != tn) continue;
                        found = true;
                        if (inplace[q]) break;
                        const std::uint64_t va = impl_->slots[cur].va + pieces[q].off * 4;
                        fo[i + 1] = static_cast<std::uint32_t>(va & 0xffffffffu);
                        fo[i + 2] = static_cast<std::uint32_t>((va >> 32) & 0xffffu);
                        if (pieces[q].out_n != 0) fo[i + 3] = (fo[i + 3] & ~0xfffffu) | static_cast<std::uint32_t>(pieces[q].out_n);
                        if (const std::size_t ext = sc439_pb[q].size(); ext != 0) fo[i + 3] = (fo[i + 3] & ~0xfffffu) | static_cast<std::uint32_t>(pieces[q].n + ext);
                        break;
                    }
                    if (!found) {
                        pi451::g_late_cut++;
                        for (std::size_t q = 0; q < len; ++q) fo[i + q] = policy::kNop;
                    }
                }
                i += len;
            }
            std::memcpy(slot_dw + pieces[k].off, fo.data(), s.n * sizeof(std::uint32_t));
            pi451::g_late++;
            s.late = true, s.t_ns = pi451::now_ns(), s.hash = pi451::fnv(live.data(), s.n);
            if (!s.copy.empty()) s.copy = live;
        }
        if (split) lock.unlock();
    }
    const double t0 = now_ms();
""")

sub("""    r.seq_no = req.seq_no;
    if (fn439_on()) { // exp 0439 (tag fn439): this submit, as the kernel got it
""", """    r.seq_no = req.seq_no;
    if (r.rc == 0 && pi451::detect_on() && !pi_snaps.empty()) pi451::record(cur, ring, req.seq_no, std::move(pi_snaps)); // exp 0451 (tag pi451)
    if (fn439_on()) { // exp 0439 (tag fn439): this submit, as the kernel got it
""")

sub("""    if (r.ok && slot < static_cast<std::uint32_t>(Impl::kSlots)) impl_->slot_seq[slot] = 0;
    return r;
}
""", """    if (r.ok && slot < static_cast<std::uint32_t>(Impl::kSlots)) impl_->slot_seq[slot] = 0;
    pi451::at_finish(slot, seq_no, r.ok, r.timed_out); // exp 0451 (tag pi451)
    return r;
}
""")

assert t.endswith("} // namespace bc5::direct\n"), repr(t[-60:])
t += """
// exp 0451 (tag pi451): sw451's stall compares every job's copied pieces with the guest's now (see mkpi451b.py)
extern "C" void bc5_pi451_stall() { bc5::direct::pi451::stall_all(); }
"""
open(out, "wb").write(t.encode("utf-8"))
print("pi451, pk451: the stale-copy detector and the in-place fix")
