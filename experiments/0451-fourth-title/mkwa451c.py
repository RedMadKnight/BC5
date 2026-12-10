# BC5 exp 0451 (u92): mkwa451b.py with two fixes found by u91's runs: the COND_EXEC flag reads take any mapped
# address (faddr; gaddr's floor 0x10'0000'0000 left the flag at 0xfe0040060 unread), and the compute-target
# sample cap is 32 ranges per job (u91's global 256 went to one job). Everything else is mkwa451b.py's.
# usage: python3 -I mkwa451c.py <direct.cpp after mkpp451b.py> <out>
# BC5 exp 0451 (u91, tag wa451): who writes the indirect draw arguments, the stuck frame's compute targets, the IB
# history, the CLEAR_STATE census with COND_EXEC; backend direct.cpp (after mkpp451b.py).
# usage: python3 -I mkwa451b.py <direct.cpp after mkpp451b.py> <out>
#
# Why (RUNS.md, "u90" and "u91 kit"): the maintainer saw u90's models load only in part, the picture dark, then the hang.
# u88's stuck draw read 0 instances from its indirect arguments at the stop, and no kept record names a writer of the
# arguments' range, so the writer is a shader (through a V#) or the CPU. u90's sd451c found no job: CP_IB1 sat inside
# guest memory where in-place pieces of three kept jobs start, and its lookup only matched a piece's first dword.
#
# wa451, BC5_0451_ARGS_CENSUS=1 (off in code; a catcher, normal only, compiled out under BC5_LEAN):
#  1. At each submit (gfx and compute), the memory the job names, from its words as the GPU gets them: at each
#     DISPATCH_DIRECT/INDIRECT the COMPUTE_USER_DATA_0..15 pairs that form a guest address ("u", 256 bytes), the buffer
#     V#s inline in the user data or in the first 64 dwords those pointers reach ("v", base .. base + num_records x
#     stride), the address pairs in those 64 dwords ("t", 256 bytes); and the memory operands of the packets that write
#     (WRITE_DATA, RELEASE_MEM, EVENT_WRITE_EOP, COPY_DATA, DMA_DATA, ATOMIC_MEM; policy::memory_operands) ("p"). The
#     last 1,024 jobs are kept, 1,024 ranges each.
#  2. Each indirect draw's arguments (sd451d reads them at submit: SET_BASE 1 + the draw's offset, 5 words) with the kept
#     jobs whose ranges hold the address (this job's own ones too), newest four, and their fence state at this submit.
#  3. An IB history ring (65,536 pieces: in place the title's range, copied the slot image's range); sd451c's lookup
#     falls back to it when CP_IB1 is inside no slot image and starts no kept piece (u90), the range end included
#     (BUFSZ 0: the CP fetched the whole IB).
#  4. Per gfx job, every CLEAR_STATE with cmd != 0 in the title's words: piece, dword, in place or copied, under a
#     COND_EXEC or not, the COND_EXEC's flag address and its value at submit. Printed for the first 16 jobs that have
#     one and for every job with a push up to 64.
#  5. At sd451c's record (also when it finds no job, with pp451's totals then too): the history's matches for CP_IB1;
#     for the stuck job and the last four gfx jobs with indirect draws, each draw's arguments at submit and now, zero
#     counts and instances, the writers then and the kept jobs submitted after it that name the address, and a verdict
#     (unchanged; rewritten, a kept job names it; rewritten by no kept job: the CPU or a job not kept); the compute
#     targets ("v" and "p") of the jobs from 50 ms before the stuck job's submit to the stop, each sampled (first 4 KiB:
#     FNV-1a, zero words, words equal to the first); the CLEAR_STATE census of those jobs with the flags now.
# Limits: shaders of draws (PS/VS UAV writes) are not followed; pointers two tables deep are recorded as "t" only.
# V# layout: gfx10 SQ_BUF_RSRC_WORD0..3 (base 47:0 in words 0-1, stride 29:16 of word 1, NUM_RECORDS word 2, TYPE 31:30
# of word 3 = 0 for a buffer), Mesa 0866ae7 src/amd/registers/gfx10.json; COMPUTE_USER_DATA_0 = 0x2e40 (SH offset
# 0x240), DISPATCH_DIRECT 0x15, DISPATCH_INDIRECT 0x16, COND_EXEC 0x22 (exec count in dword 4), Mesa sid.h.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


NS = r"""// exp 0451 (u91, tag wa451): see mkwa451b.py
namespace wa451 {
struct Arg { std::uint32_t piece = 0, dw = 0; std::uint64_t a = 0; bool ok = false; std::uint32_t w[5] = {}; std::uint32_t nw = 0; bool self = false; std::uint64_t wgp[4] = {}; char wst[4] = {}; };
#ifndef BC5_LEAN
inline bool on() {
    static const bool b = gp451::said("wa451", gp451::env1("BC5_0451_ARGS_CENSUS"),
                                      "BC5_0451_ARGS_CENSUS=1 (per job the memory its dispatches and writing packets name; each indirect draw's arguments with the kept jobs that name them; an IB history; "
                                      "the CLEAR_STATE census with COND_EXEC; at the stop the arguments now, their writers, the frame's compute targets sampled)");
    return b;
}
constexpr std::uint64_t kLo = 0x10'0000'0000ull, kHi = 0x100'0000'0000ull;
inline bool gaddr(std::uint64_t a) { return a >= kLo && a < kHi && (a & 3u) == 0; }
// u92: a COND_EXEC flag is read wherever it is (BC5's own area at 0xfe00xxxxx included, below kLo); read_safe
// refuses an unmapped one
inline bool faddr(std::uint64_t a) { return a >= 0x10000ull && a < kHi && (a & 3u) == 0; }
struct Rg { std::uint64_t lo = 0, hi = 0; char kind = 0; std::uint8_t op = 0; };
struct Cs { std::uint32_t piece = 0, dw = 0, cmd = 0, flag = 0; bool inplace = false, cond = false, flag_ok = false; std::uint64_t fa = 0; };
struct Job { std::uint64_t gp = 0, t_ns = 0; int ring = 0; bool comp = false; std::uint32_t disp = 0, rg_all = 0; std::vector<Rg> rg; std::vector<Arg> args; std::vector<Cs> cs; };
struct Ib { std::uint64_t lo = 0, hi = 0, gp = 0, t_ns = 0; std::uint32_t piece = 0; bool inplace = false, comp = false; };
constexpr std::size_t kJobs = 1024, kRg = 1024, kIb = 65536, kArgN = 256, kCsN = 64;
inline std::mutex g_mu;
inline std::deque<Job> g_job;                       // under g_mu
inline std::vector<Ib> g_ib;                        // under g_mu
inline std::uint64_t g_ib_n = 0, g_cs_jobs = 0, g_push_jobs = 0, g_args_jobs = 0; // under g_mu
inline thread_local std::vector<Arg> t_args;
// sd451d's argument read at a gfx submit
inline void note_arg(std::uint32_t piece, std::uint32_t dw, std::uint64_t a, bool ok, const std::uint32_t *w) {
    if (!on() || t_args.size() >= kArgN) return;
    Arg x;
    x.piece = piece, x.dw = dw, x.a = a, x.ok = ok;
    if (ok)
        for (int k = 0; k < 5; ++k) x.w[k] = w[k];
    t_args.push_back(x);
}
inline bool vsharp(const std::uint32_t *d, std::uint64_t *lo, std::uint64_t *hi) {
    const std::uint64_t b = d[0] | (static_cast<std::uint64_t>(d[1] & 0xffffu) << 32);
    const std::uint32_t stride = (d[1] >> 16) & 0x3fffu, nr = d[2];
    if (!gaddr(b) || nr == 0 || (d[3] >> 30) != 0 || d[3] == 0) return false;
    std::uint64_t bytes = stride != 0 ? static_cast<std::uint64_t>(nr) * stride : nr;
    if (bytes > (256ull << 20)) bytes = 256ull << 20;
    *lo = b, *hi = b + bytes;
    return true;
}
inline void add(Job &J, std::uint64_t lo, std::uint64_t hi, char kind, std::uint8_t op) {
    J.rg_all++;
    for (const Rg &r : J.rg)
        if (r.lo == lo && r.kind == kind) return;
    if (J.rg.size() < kRg) J.rg.push_back({lo, hi, kind, op});
}
// the ranges a dispatch's user data names
inline void at_dispatch(Job &J, const std::uint32_t *ud, std::uint8_t op, std::set<std::uint64_t> &read) {
    for (int u = 0; u + 3 < 16; ++u) {
        std::uint64_t lo = 0, hi = 0;
        if (vsharp(ud + u, &lo, &hi)) add(J, lo, hi, 'v', op);
    }
    for (int u = 0; u + 1 < 16; ++u) {
        const std::uint64_t a = ud[u] | (static_cast<std::uint64_t>(ud[u + 1] & 0xffffu) << 32);
        if (!gaddr(a)) continue;
        add(J, a, a + 256, 'u', op);
        if (!read.insert(a).second || read.size() > 4096) continue; // each table read once a job
        std::uint32_t tb[64];
        if (!pi451::read_safe(reinterpret_cast<const std::uint32_t *>(a), 64, tb)) continue;
        for (int k = 0; k + 3 < 64; ++k) {
            std::uint64_t lo = 0, hi = 0;
            if (vsharp(tb + k, &lo, &hi)) add(J, lo, hi, 'v', op);
        }
        for (int k = 0; k + 1 < 64; k += 2) {
            const std::uint64_t p = tb[k] | (static_cast<std::uint64_t>(tb[k + 1] & 0xffffu) << 32);
            if (gaddr(p)) add(J, p, p + 256, 't', op);
        }
    }
}
inline bool writes(std::uint32_t op) { return op == 0x37 || op == 0x49 || op == 0x47 || op == 0x40 || op == 0x50 || op == 0x1e; }
inline const char *st_name(char c) { return c == 'p' ? "passed" : c == 'f' ? "IN FLIGHT" : c == 's' ? "not sent" : c == 'o' ? "this job" : "slot gone"; }
// at a submit, before wg451 keeps the slot; neither wg451's nor sd451d's lock is held
inline void at_submit(const wg451::Slot &ws) {
    std::vector<Arg> args;
    args.swap(t_args);
    if (!on()) return;
    Job J;
    J.gp = ws.gp, J.t_ns = pi451::now_ns(), J.ring = ws.ring, J.comp = ws.comp;
    std::vector<Ib> ibs;
    std::uint32_t ud[16] = {}, last[16] = {};
    bool any = false;
    std::set<std::uint64_t> read;
    for (std::size_t j = 0; j < ws.pcs.size(); ++j) {
        const wg451::Pc &p = ws.pcs[j];
        if (p.src == nullptr || p.n == 0 || p.n > 0x40000) continue;
        const std::size_t pn = wg451::piece_len(ws, j);
        const std::uint32_t *g = p.src;
        std::size_t gn = p.n;
        if (!p.inplace) {
            if (ws.cpu == nullptr || (p.off + pn) * 4 > ws.size) continue;
            g = ws.cpu + p.off, gn = pn;
        }
        Ib h;
        h.gp = ws.gp, h.t_ns = J.t_ns, h.piece = static_cast<std::uint32_t>(j), h.inplace = p.inplace, h.comp = ws.comp;
        h.lo = p.inplace ? reinterpret_cast<std::uint64_t>(p.src) : ws.va + p.off * 4;
        h.hi = h.lo + 4 * (p.inplace ? p.n : pn);
        ibs.push_back(h);
        for (std::size_t i = 0; i < gn;) {
            const std::uint32_t hd = g[i];
            const std::size_t len = tj451::plen(hd);
            if (i + len > gn) break;
            if ((hd >> 30) == 3) {
                const std::uint32_t op = (hd >> 8) & 0xffu;
                if ((op == 0x76 || op == 0x9b) && len >= 3)
                    for (std::size_t q = 2; q < len; ++q) {
                        const std::uint32_t reg = (g[i + 1] & 0xffffu) + static_cast<std::uint32_t>(q - 2);
                        if (reg >= 0x240 && reg < 0x250) ud[reg - 0x240] = g[i + q];
                    }
                if (op == 0x15 || op == 0x16) { // the same user data as the dispatch before: nothing new to name
                    J.disp++;
                    if (!any || std::memcmp(ud, last, sizeof ud) != 0) at_dispatch(J, ud, static_cast<std::uint8_t>(op), read);
                    std::memcpy(last, ud, sizeof ud), any = true;
                }
                if (writes(op))
                    for (const auto &[a, bytes] : policy::memory_operands(g + i, static_cast<std::uint32_t>(len)))
                        if (gaddr(a)) add(J, a, a + std::max<std::uint64_t>(bytes, 4), 'p', static_cast<std::uint8_t>(op));
            }
            i += len;
        }
        // CLEAR_STATE cmd != 0 in the title's words, with the COND_EXEC that covers it
        if (!ws.comp) {
            std::size_t cend = 0;
            std::uint64_t fa = 0;
            for (std::size_t i = 0; i < p.n;) {
                const std::uint32_t hd = p.src[i];
                const std::size_t len = tj451::plen(hd);
                if (i + len > p.n) break;
                const std::uint32_t op = (hd >> 30) == 3 ? (hd >> 8) & 0xffu : 0x100u;
                if (op == 0x22 && len >= 5) {
                    fa = (p.src[i + 1] | (static_cast<std::uint64_t>(p.src[i + 2] & 0xffffu) << 32)) & ~3ull;
                    cend = i + len + (p.src[i + 4] & 0x3fffu);
                }
                if (op == 0x12 && len >= 2 && (p.src[i + 1] & 0xfu) != 0 && J.cs.size() < kCsN) {
                    Cs c;
                    c.piece = static_cast<std::uint32_t>(j), c.dw = static_cast<std::uint32_t>(i), c.cmd = p.src[i + 1] & 0xfu, c.inplace = p.inplace, c.cond = i < cend;
                    if (c.cond) c.fa = fa, c.flag_ok = faddr(fa) && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(fa), 1, &c.flag);
                    J.cs.push_back(c);
                }
                i += len;
            }
        }
    }
    // the arguments' writers among the kept jobs (and this one)
    struct Wq { std::uint64_t gp; std::size_t ai, wi; };
    std::vector<Wq> wq;
    {
        std::lock_guard<std::mutex> lk(g_mu);
        // the addresses sorted, so each kept range finds its arguments by a binary search (newest jobs first)
        std::vector<std::pair<std::uint64_t, std::size_t>> by;
        for (std::size_t ai = 0; ai < args.size(); ++ai) by.push_back({args[ai].a, ai});
        std::sort(by.begin(), by.end());
        auto each = [&](const Rg &r, auto &&fn) {
            for (auto it = std::lower_bound(by.begin(), by.end(), std::make_pair(r.lo, std::size_t{0})); it != by.end() && it->first < r.hi; ++it) fn(args[it->second], it->second);
        };
        for (const Rg &r : J.rg) each(r, [](Arg &x, std::size_t) { x.self = true; });
        for (auto jt = g_job.rbegin(); jt != g_job.rend() && !by.empty(); ++jt)
            for (const Rg &r : jt->rg)
                each(r, [&](Arg &x, std::size_t ai) {
                    if (x.nw >= 4 || (x.nw != 0 && x.wgp[x.nw - 1] == jt->gp)) return;
                    x.wgp[x.nw] = jt->gp, x.wst[x.nw] = 'u';
                    wq.push_back({jt->gp, ai, x.nw});
                    x.nw++;
                });
    }
    if (!wq.empty()) {
        struct F { std::uint64_t gp; amdgpu_cs_fence fe; bool sent; };
        std::vector<F> fs;
        {
            std::lock_guard<std::mutex> lk(wg451::g_mu);
            for (const auto &[k, s] : wg451::g_slot)
                for (const Wq &q : wq)
                    if (s.gp == q.gp) { fs.push_back({s.gp, s.fence, s.sent}); break; }
        }
        std::map<std::uint64_t, char> st;
        for (F &f : fs) {
            if (st.size() >= 16) break;
            if (!f.sent || f.fe.context == nullptr) { st[f.gp] = 's'; continue; }
            std::uint32_t expired = 0;
            st[f.gp] = amdgpu_cs_query_fence_status(&f.fe, 0, 0, &expired) != 0 ? 'u' : expired != 0 ? 'p' : 'f';
        }
        for (const Wq &q : wq) {
            auto it = st.find(q.gp);
            if (it != st.end()) args[q.ai].wst[q.wi] = it->second;
        }
    }
    J.args = std::move(args);
    std::lock_guard<std::mutex> lk(g_mu);
    if (g_ib.size() < kIb) g_ib.resize(kIb);
    for (const Ib &h : ibs) g_ib[g_ib_n++ % kIb] = h;
    if (!J.cs.empty()) {
        g_cs_jobs++;
        bool push = false;
        for (const Cs &c : J.cs) push = push || c.cmd == 1 || c.cmd == 3;
        if (push) g_push_jobs++;
        if (g_cs_jobs <= 16 || (push && g_push_jobs <= 64))
            for (const Cs &c : J.cs)
                std::fprintf(stderr, "[bc5] exp 0451 (u91, tag wa451): job gp #%llu: CLEAR_STATE cmd %u at piece %u +%u (%s)%s%s\n", static_cast<unsigned long long>(J.gp), c.cmd, c.piece, c.dw,
                             c.inplace ? "in place" : "copied", c.cond ? ", under a COND_EXEC" : ", unconditional", !c.cond ? "" : c.flag_ok ? (c.flag != 0 ? " whose flag is set at submit" : " whose flag is 0 at submit") : " whose flag was not read");
    }
    if (!J.comp && !J.args.empty()) {
        g_args_jobs++;
        if (g_args_jobs <= 16 || (g_args_jobs & (g_args_jobs - 1)) == 0) {
            std::size_t kept = 0, self = 0, none = 0, zi = 0, zc = 0, unread = 0;
            for (const Arg &x : J.args) {
                kept += x.nw != 0, self += x.self, none += x.nw == 0 && !x.self, unread += !x.ok;
                if (x.ok) zc += x.w[0] == 0, zi += x.w[1] == 0;
            }
            std::fprintf(stderr, "[bc5] exp 0451 (u91, tag wa451): gfx job gp #%llu (#%llu with indirect draws): %zu indirect draws; arguments named by a kept job %zu, by this job %zu, by none %zu; "
                                 "at submit 0 counts %zu, 0 instances %zu, unread %zu; the job names %zu ranges (%u dispatches)\n",
                         static_cast<unsigned long long>(J.gp), static_cast<unsigned long long>(g_args_jobs), J.args.size(), kept, self, none, zc, zi, unread, J.rg.size(), J.disp);
        }
    }
    g_job.push_back(std::move(J));
    while (g_job.size() > kJobs) g_job.pop_front();
}
// the history's pieces that hold CP_IB1 (end included), newest first
inline std::vector<Ib> find(std::uint64_t ib1) {
    std::vector<Ib> v;
    if (!on()) return v;
    std::unique_lock<std::mutex> lk(g_mu, std::defer_lock);
    for (int i = 0; i < 500 && !lk.try_lock(); ++i) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    if (!lk.owns_lock() || g_ib.empty()) return v;
    for (std::uint64_t k = g_ib_n; k > 0 && k + kIb > g_ib_n && v.size() < 16; --k) {
        const Ib &h = g_ib[(k - 1) % kIb];
        if (ib1 >= h.lo && ib1 <= h.hi) v.push_back(h);
    }
    return v;
}
inline void sample(FILE *f, std::uint64_t lo, std::uint64_t hi) {
    std::size_t n = static_cast<std::size_t>(std::min<std::uint64_t>((hi - lo) / 4, 1024));
    if (n == 0) n = 1;
    std::vector<std::uint32_t> b(n);
    if (!pi451::read_safe(reinterpret_cast<const std::uint32_t *>(lo), n, b.data())) { std::fprintf(f, "unreadable"); return; }
    std::size_t z = 0, same = 0;
    std::uint64_t h = 1469598103934665603ull;
    for (std::uint32_t x : b) z += x == 0, same += x == b[0], h = (h ^ x) * 1099511628211ull;
    std::fprintf(f, "%zu dwords read: %zu zero, %zu equal to the first (0x%08x), fnv %016llx", n, z, same, b[0], static_cast<unsigned long long>(h));
}
// at sd451c's record, under wg451::g_mu
inline void stop(FILE *f, std::uint64_t ib1, std::uint64_t stuck_gp) {
    if (!on()) return;
    const std::vector<Ib> hm = find(ib1);
    std::unique_lock<std::mutex> lk(g_mu, std::defer_lock);
    for (int i = 0; i < 500 && !lk.try_lock(); ++i) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    if (!lk.owns_lock()) { std::fprintf(f, "=== wa451: the lock not free\n"); return; }
    const std::uint64_t now = pi451::now_ns();
    std::fprintf(f, "=== wa451 (u91): CP_IB1 0x%llx in the IB history (%llu pieces kept of %llu): %zu matches, newest first\n", static_cast<unsigned long long>(ib1),
                 static_cast<unsigned long long>(std::min<std::uint64_t>(g_ib_n, kIb)), static_cast<unsigned long long>(g_ib_n), hm.size());
    for (const Ib &h : hm) {
        bool kept = false;
        for (const auto &[k, s] : wg451::g_slot) kept = kept || s.gp == h.gp;
        std::fprintf(f, "  job gp #%llu (%s) piece %u, %s, 0x%llx..0x%llx, +%llu dwords at CP_IB1, submitted %.1f ms ago%s\n", static_cast<unsigned long long>(h.gp), h.comp ? "compute" : "gfx", h.piece,
                     h.inplace ? "run in place" : "copied", static_cast<unsigned long long>(h.lo), static_cast<unsigned long long>(h.hi), static_cast<unsigned long long>((ib1 - h.lo) / 4),
                     static_cast<double>(now - h.t_ns) / 1e6, kept ? ", its slot kept" : "");
    }
    // the jobs to show: the stuck one and the last four gfx jobs with indirect draws
    std::vector<const Job *> show;
    const Job *stuck = nullptr;
    for (const Job &J : g_job)
        if (J.gp == stuck_gp && stuck_gp != 0) stuck = &J;
    for (auto it = g_job.rbegin(); it != g_job.rend() && show.size() < 4; ++it)
        if (!it->comp && !it->args.empty() && &*it != stuck) show.push_back(&*it);
    if (stuck != nullptr) show.insert(show.begin(), stuck);
    std::fprintf(f, "=== wa451: indirect arguments (the stuck job %s, then the last gfx jobs with indirect draws); %llu jobs kept\n", stuck != nullptr ? "first" : "not kept",
                 static_cast<unsigned long long>(g_job.size()));
    for (const Job *J : show) {
        std::size_t ch = 0, zc = 0, zi = 0, wr = 0, cpu = 0;
        std::uint64_t h0 = 1469598103934665603ull, h1 = h0;
        std::fprintf(f, "--- gfx job gp #%llu, submitted %.1f ms ago, %zu indirect draws\n", static_cast<unsigned long long>(J->gp), static_cast<double>(now - J->t_ns) / 1e6, J->args.size());
        for (std::size_t ai = 0; ai < J->args.size(); ++ai) {
            const Arg &x = J->args[ai];
            std::uint32_t w[5] = {};
            const bool okn = x.a != 0 && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(x.a), 5, w);
            const bool changed = !x.ok || !okn || std::memcmp(w, x.w, sizeof w) != 0;
            for (int k = 0; k < 5; ++k) h0 = (h0 ^ x.w[k]) * 1099511628211ull, h1 = (h1 ^ w[k]) * 1099511628211ull;
            std::uint64_t later[4] = {};
            int nl = 0;
            for (const Job &L : g_job)
                if (L.t_ns > J->t_ns && nl < 4)
                    for (const Rg &r : L.rg)
                        if (x.a >= r.lo && x.a < r.hi) { later[nl++] = L.gp; break; }
            ch += changed, zc += okn && w[0] == 0, zi += okn && w[1] == 0;
            const char *verdict = !changed ? "unchanged since the submit" : nl != 0 ? "REWRITTEN after the submit, a later kept job names it" : x.nw != 0 || x.self ? "REWRITTEN after the submit; only earlier jobs name it" : "REWRITTEN after the submit by no kept job: the CPU or a job not kept";
            wr += changed && (nl != 0 || x.nw != 0 || x.self), cpu += changed && nl == 0 && x.nw == 0 && !x.self;
            if (ai >= 64 && !changed) continue;
            std::fprintf(f, "  piece %u +%u args 0x%llx: submit %s %08x %08x %08x %08x %08x; now %s %08x %08x %08x %08x %08x%s%s; %s\n", x.piece, x.dw, static_cast<unsigned long long>(x.a), x.ok ? "" : "(unread)",
                         x.w[0], x.w[1], x.w[2], x.w[3], x.w[4], okn ? "" : "(unread)", w[0], w[1], w[2], w[3], w[4], okn && w[0] == 0 ? " ZERO COUNT" : "", okn && w[1] == 0 ? " ZERO INSTANCES" : "", verdict);
            std::fprintf(f, "    named at submit by:%s", x.self ? " this job;" : "");
            for (std::uint32_t q = 0; q < x.nw; ++q) std::fprintf(f, " gp #%llu (%s then);", static_cast<unsigned long long>(x.wgp[q]), st_name(x.wst[q]));
            if (x.nw == 0 && !x.self) std::fprintf(f, " no kept job;");
            std::fprintf(f, " after it by:");
            for (int q = 0; q < nl; ++q) std::fprintf(f, " gp #%llu;", static_cast<unsigned long long>(later[q]));
            std::fprintf(f, nl == 0 ? " none\n" : "\n");
        }
        std::fprintf(f, "  => %zu changed since submit (hash %016llx -> %016llx), 0 counts now %zu, 0 instances now %zu; of the changed, %zu with a kept writer, %zu with none (CPU?)\n", ch,
                     static_cast<unsigned long long>(h0), static_cast<unsigned long long>(h1), zc, zi, wr, cpu);
    }
    // the frame's compute targets
    const std::uint64_t t0 = (stuck != nullptr ? stuck->t_ns : (show.empty() ? now : show.front()->t_ns)) - 50'000'000ull;
    std::fprintf(f, "=== wa451: compute targets (V# and written packet operands) of the jobs from 50 ms before %s submit to the stop, first 4 KiB each, sampled now\n",
                 stuck != nullptr ? "the stuck job's" : "the last gfx job's");
    std::set<std::uint64_t> seen;
    std::size_t ns = 0;
    for (const Job &J : g_job) {
        if (J.t_ns < t0 || (!J.comp && J.disp == 0)) continue;
        std::size_t nj = 0; // u92: the sample cap is per job (32 ranges), not per record
        std::fprintf(f, "--- %s job gp #%llu ring %d, %u dispatches, %zu ranges (%u named), submitted %.1f ms ago\n", J.comp ? "compute" : "gfx", static_cast<unsigned long long>(J.gp), J.ring, J.disp, J.rg.size(),
                     J.rg_all, static_cast<double>(now - J.t_ns) / 1e6);
        for (const Rg &r : J.rg) {
            if ((r.kind != 'v' && r.kind != 'p') || nj >= 32) continue;
            if (!seen.insert(r.lo).second) { std::fprintf(f, "  %c op 0x%02x 0x%llx: sampled above\n", r.kind, r.op, static_cast<unsigned long long>(r.lo)); continue; }
            ns++, nj++;
            bool arg = false;
            if (stuck != nullptr)
                for (const Arg &x : stuck->args) arg = arg || (x.a >= r.lo && x.a < r.hi);
            std::fprintf(f, "  %c op 0x%02x 0x%llx..0x%llx (%llu bytes)%s: ", r.kind, r.op, static_cast<unsigned long long>(r.lo), static_cast<unsigned long long>(r.hi), static_cast<unsigned long long>(r.hi - r.lo),
                         arg ? " HOLDS A STUCK-JOB ARGUMENT" : "");
            sample(f, r.lo, r.hi);
            std::fprintf(f, "\n");
        }
    }
    std::fprintf(f, "  (%zu ranges sampled)\n", ns);
    // CLEAR_STATE
    std::fprintf(f, "=== wa451: CLEAR_STATE cmd != 0 over the run: %llu gfx jobs, %llu of them with a push\n", static_cast<unsigned long long>(g_cs_jobs), static_cast<unsigned long long>(g_push_jobs));
    for (const Job *J : show)
        for (const Cs &c : J->cs) {
            std::uint32_t fl = 0;
            const bool okn = c.cond && faddr(c.fa) && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(c.fa), 1, &fl);
            std::fprintf(f, "  gp #%llu piece %u +%u cmd %u (%s)%s", static_cast<unsigned long long>(J->gp), c.piece, c.dw, c.cmd, c.inplace ? "in place" : "copied", c.cond ? ", under a COND_EXEC" : ", unconditional\n");
            if (c.cond)
                std::fprintf(f, " on 0x%llx: flag at submit %s0x%x, now %s0x%x\n", static_cast<unsigned long long>(c.fa), c.flag_ok ? "" : "(unread) ", c.flag, okn ? "" : "(unread) ", fl);
        }
}
#else
inline bool on() { return false; }
inline void note_arg(std::uint32_t, std::uint32_t, std::uint64_t, bool, const std::uint32_t *) {}
inline void at_submit(const wg451::Slot &) {}
struct Ib { std::uint64_t gp = 0; std::uint32_t piece = 0; };
inline std::vector<Ib> find(std::uint64_t) { return {}; }
inline void stop(FILE *, std::uint64_t, std::uint64_t) {}
#endif
} // namespace wa451
"""

# the namespace, before sd451d (whose argument read feeds it)
A = "// exp 0451 (u89, tag sd451d): see mksd451d.py\nnamespace sd451d {\n"
sub(A, NS + A)
# sd451d's argument read
B = "                        a[1] = m.base[1] != 0 && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(at), 5, a.data() + 2) ? 1u : 0u;\n"
sub(B, B + "                        wa451::note_arg(static_cast<std::uint32_t>(j), static_cast<std::uint32_t>(i), at, a[1] != 0, a.data() + 2); // exp 0451 (u91, tag wa451)\n")
# the submit hook, after pp451's
C = "        if (!comp) pp451::at_job(ws.gp, ws.pcs); // exp 0451 (u90, tag pp451)\n"
sub(C, C + "        if (wa451::on()) wa451::at_submit(ws); // exp 0451 (u91, tag wa451)\n")
# sd451c's lookup: the history when CP_IB1 is inside no slot image and starts no kept piece
D = ("                if (reinterpret_cast<std::uint64_t>(s.pcs[j].src) == ib1 && (S == nullptr || s.t_ns > S->t_ns)) S = &s, sl = i, kc = j;\n")
sub(D, D + "    if (S == nullptr) // exp 0451 (u91, tag wa451): the IB history, the newest piece holding CP_IB1 whose slot is kept\n"
          "        for (const auto &h : wa451::find(ib1)) {\n"
          "            for (const auto &[i, s] : w::g_slot)\n"
          "                if (s.gp == h.gp && h.piece < s.pcs.size()) S = &s, sl = i, kc = h.piece;\n"
          "            if (S != nullptr) break;\n"
          "        }\n")
# no job found: pp451's totals and wa451's record still
E = ("        std::fprintf(f, \"sd451c: CP_IB1 0x%llx is in no kept slot's image and starts no kept piece\\n\", static_cast<unsigned long long>(ib1));\n"
     "        std::fclose(f);\n")
sub(E, "        std::fprintf(f, \"sd451c: CP_IB1 0x%llx is in no kept slot's image and starts no kept piece\\n\", static_cast<unsigned long long>(ib1));\n"
       "        pp451::stop_line(f, 0); // exp 0451 (u91, tag wa451)\n"
       "        wa451::stop(f, ib1, 0); // exp 0451 (u91, tag wa451)\n"
       "        std::fclose(f);\n")
F = "    pp451::stop_line(f, S->gp); // exp 0451 (u90, tag pp451)\n"
sub(F, F + "    wa451::stop(f, ib1, S->gp); // exp 0451 (u91, tag wa451)\n")

open(out, "wb").write(t.encode("utf-8"))
print("wa451: the args census, the IB history, the frame's compute targets, the CLEAR_STATE census with COND_EXEC")
