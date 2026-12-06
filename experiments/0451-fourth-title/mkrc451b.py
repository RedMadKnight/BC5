# BC5 exp 0451 (tag rc451): REWIND honoured with an order-keeping continuation (backend direct.cpp).
# usage: python -I mkrc451b.py <backend/src/direct.cpp after mkpi451b.py and mkpe451b.py> <out>
# Needs the host's opt.mapped to own its mapping snapshot (mkrc451h.py), since a continuation filters after the
# submit has returned.
#
# BC5_0451_REWIND_CONT=1 (std::getenv; off unless "1"). Its control arm is the same build with the word off.
#
# Why (RUNS.md, u23): the fourth title ends some IB pieces with a REWIND (PKT3 0x59) whose VALID bit is clear and
# writes VALID and the dwords after it (a 4-dword tail: the shape of an INDIRECT_BUFFER chain to its next segment)
# 0.4-0.9 ms after BC5 has copied the piece. The policy NOPs REWIND (no row in pm4-policy.tsv: default-op drop), so
# the GPU ran whatever the tail held at the copy: the previous use of that memory. On the PS5 the CP stalls at a
# REWIND without VALID and fetches again until the CPU sets it (the top's reading; TODO(verify) against a public
# PM4 description of REWIND; the VALID bit is dword 1 bit 31, as BC5's own sceAgc*RewindPatchSetRewindState writes
# it, backend src/reimpl/agc_patch.cpp rewind_set_state, and as run u23a saw the title set it: 0 -> 0x80000000).
# The dcb is copied inside the title's own submit call, by the thread that later writes the tail, so a CPU wait there
# would deadlock (the top's decision of 2026-12-06: build the continuation).
#
# What it does when on:
#  - At a submit, each copied piece (not the root) whose guest copy holds a REWIND with VALID clear is handled at its
#    first such REWIND, offset r: in the copy, from r on, a WAIT_REG_MEM on a BC5 word (= 1) and an INDIRECT_BUFFER
#    chain to a small trampoline; NOPs after. The piece's size in its caller's IB packet becomes at least r + 11.
#  - The word, the trampoline and the continuation live in one buffer of a BC5-owned pool (1 MiB each, GTT, mapped
#    uncached for the GPU like the job slots: the CP must not read them through a stale L2 line). Every pool buffer is
#    on every later job's BO list; a job with a continuation sends its full BO list (as a job with draws does).
#  - A BC5 thread (bc5-rc451) polls VALID in the guest's memory: short sleeps that grow from 5 us to 500 us while
#    nothing changes, a condition variable while nothing is pending. One log line for a REWIND not valid after 100 ms
#    (the piece, the offset, the ring, the time). A VALID that never comes keeps the GPU waiting: no skip, no timeout
#    (the kernel's own lockup timeout still applies to the job).
#  - Once VALID is set it reads the tail (r + 2 to the piece's end) and every piece it reaches (ib_chain::collect),
#    filters each with the same filter and the same options as the piece's own copy (policy::filter, the piece's
#    FilterOptions; the root-offset lists cleared; DMA snapshots off), points their IB packets at the copies, writes
#    them to the buffer, then the trampoline (a chain to the tail's copy), a store fence, and the word. A REWIND
#    without VALID in the new pieces is handled the same way (another pool buffer, same job).
#  - A buffer goes back to the pool only when the job's fence has passed (Device::finish with ok), never on the
#    CPU's word. A timed-out job keeps its buffers.
#  - At release, the copied sources are hashed again: a tail that changed after its deferred copy is logged.
#  - Counts: REWINDs handled, nested, not handled (pool empty, a piece with a state block or the state stack, too
#    large), VALID latency min / median / max, logged at powers of two.
# Packets (Mesa src/amd/common/sid.h; TODO(verify) its commit): PKT3_WAIT_REG_MEM 0x3C, WAIT_REG_MEM_EQUAL 3,
# WAIT_REG_MEM_MEM_SPACE(1) = 1 << 4, WAIT_REG_MEM_PFP = 1 << 8 (GFX ring only: the PFP must not run ahead into the
# trampoline); cache policy 2 << 25 as BC5's own submit-gate wait uses it (exp 0448 sg448, F951; TODO(verify));
# PKT3_INDIRECT_BUFFER 0x3F with S_3F2_CHAIN (bit 20) and S_3F2_VALID (bit 23). TODO(verify): IB chaining on the
# compute rings (the titles' own chained acbs run there through ib_chain today).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# ---- the namespace, after pi451's ----
sub("""} // namespace pi451
""", r"""} // namespace pi451

// exp 0451 (tag rc451): see mkrc451b.py
namespace rc451 {
inline bool on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_REWIND_CONT");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag rc451): BC5_0451_REWIND_CONT=1 (a REWIND without VALID: the GPU waits on a BC5 word; the tail is copied once the title sets VALID)\n");
        return v;
    }();
    return b;
}
constexpr std::size_t kBufDw = 1u << 18;               // 1 MiB a buffer
constexpr std::size_t kPoolMax = 64;
constexpr std::uint64_t kPoolVa = 0x1200'0000'0000ull;  // above exp 0439's census arena (0x1100'0000'0000)
constexpr std::size_t kC = 8, kD = 16;                  // dword offsets: the word at 0, the trampoline at 8, the copy at 16
constexpr std::size_t kHook = 11;                       // WAIT_REG_MEM (7) + INDIRECT_BUFFER (4)
struct Buf { amdgpu_bo_handle bo = nullptr; std::uint64_t va = 0; std::uint32_t *cpu = nullptr; bool busy = false; };
struct Rec {
    std::uint64_t id = 0, root = 0; // root: the record made at the submit, whose job this is
    std::size_t buf = 0, pool_lim = 0;
    const std::uint32_t *rw = nullptr; // the REWIND packet in the guest
    std::size_t tail_n = 0;            // dwords after its 2
    std::shared_ptr<const policy::FilterOptions> opt;
    int ring = 0, slot = -1, nest = 0;
    bool comp = false, seq_set = false, done = false, said = false, finished = false, stuck = false;
    std::uint64_t seq = 0, t_reg = 0, t_valid = 0;
    std::vector<std::pair<const std::uint32_t *, std::pair<std::size_t, std::uint64_t>>> snaps; // src, (n, hash) of the deferred copy
};
inline std::mutex g_mu;
inline std::condition_variable g_cv;
inline Buf g_pool[kPoolMax];
inline std::size_t g_pool_n = 0;                       // under g_mu
inline std::deque<std::unique_ptr<Rec>> g_recs;         // under g_mu
inline std::uint64_t g_next_id = 1;
inline std::vector<std::uint64_t> g_lat;                // VALID latencies, ns
inline std::atomic<std::uint64_t> g_handled{0}, g_nested{0}, g_np_pool{0}, g_np_block{0}, g_np_big{0}, g_freed{0}, g_stale{0}, g_cut{0}, g_valid_at_copy{0};
inline thread_local std::vector<Rec *> t_job;            // this submit's records, until its seq is known

// The first REWIND whose VALID bit is clear, as a dword offset in the piece; ~0 when there is none.
inline std::size_t find_rewind(const std::uint32_t *s, std::size_t n) {
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = s[i], type = h >> 30;
        std::size_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
        if (i + len > n) return ~std::size_t{0};
        if (type == 3 && ((h >> 8) & 0xff) == 0x59 && len >= 2 && (reinterpret_cast<const volatile std::uint32_t *>(s)[i + 1] & 0x80000000u) == 0) return i;
        i += len;
    }
    return ~std::size_t{0};
}
// true when a COND_EXEC before r skips over r: the hook (longer than REWIND and its tail) would be cut by the skip
inline bool cond_over(const std::uint32_t *s, std::size_t n, std::size_t r) {
    for (std::size_t i = 0; i < n && i < r;) {
        const std::uint32_t h = s[i], type = h >> 30;
        std::size_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
        if (i + len > n) return true;
        if (type == 3 && ((h >> 8) & 0xff) == 0x22 && len >= 5 && i + len + (s[i + 4] & 0x3fffu) > r) return true;
        i += len;
    }
    return false;
}
// the hook at dst[0..kHook): wait for the buffer's word, then chain to its trampoline
inline void hook(std::uint32_t *d, const Buf &b, bool comp) {
    const std::uint64_t w = b.va, c = b.va + kC * 4;
    d[0] = 0xC0053C00u;                                                      // PKT3(WAIT_REG_MEM, 5)
    d[1] = 3u | (1u << 4) | (comp ? 0u : (1u << 8)) | (2u << 25);            // ==, memory, PFP on GFX, cache policy 2
    d[2] = static_cast<std::uint32_t>(w), d[3] = static_cast<std::uint32_t>(w >> 32) & 0xffffu;
    d[4] = 1u, d[5] = 0xffffffffu, d[6] = 4u;
    d[7] = 0xC0023F00u;                                                      // PKT3(INDIRECT_BUFFER, 2)
    d[8] = static_cast<std::uint32_t>(c), d[9] = static_cast<std::uint32_t>(c >> 32) & 0xffffu;
    d[10] = 8u | (1u << 20) | (1u << 23);                                    // 8 dwords, CHAIN, VALID
}
inline bool alloc_one(amdgpu_device_handle dev) { // caller holds g_mu
    if (g_pool_n >= kPoolMax) return false;
    Buf &b = g_pool[g_pool_n];
    amdgpu_bo_alloc_request req{};
    req.alloc_size = kBufDw * 4;
    req.phys_alignment = 4096;
    req.preferred_heap = AMDGPU_GEM_DOMAIN_GTT;
    if (amdgpu_bo_alloc(dev, &req, &b.bo) != 0) { b.bo = nullptr; return false; }
    b.va = kPoolVa + static_cast<std::uint64_t>(g_pool_n) * kBufDw * 4;
    const std::uint64_t flags = AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE | AMDGPU_VM_MTYPE_UC;
    void *cpu = nullptr;
    if (amdgpu_bo_va_op_raw(dev, b.bo, 0, kBufDw * 4, b.va, flags, AMDGPU_VA_OP_MAP) != 0) { amdgpu_bo_free(b.bo); b.bo = nullptr; return false; }
    if (amdgpu_bo_cpu_map(b.bo, &cpu) != 0) {
        amdgpu_bo_va_op_raw(dev, b.bo, 0, kBufDw * 4, b.va, 0, AMDGPU_VA_OP_UNMAP);
        amdgpu_bo_free(b.bo);
        b.bo = nullptr;
        return false;
    }
    b.cpu = static_cast<std::uint32_t *>(cpu);
    b.busy = false;
    g_pool_n++;
    return true;
}
inline long take(std::size_t lim) { // caller holds g_mu; a free buffer below lim, its word cleared
    for (std::size_t i = 0; i < lim && i < g_pool_n; ++i)
        if (!g_pool[i].busy) {
            g_pool[i].busy = true;
            reinterpret_cast<volatile std::uint32_t *>(g_pool[i].cpu)[0] = 0;
            return static_cast<long>(i);
        }
    return -1;
}
inline void lat_report() { // caller holds g_mu
    const std::uint64_t n = g_handled.load();
    if (n == 0 || (n & (n - 1)) != 0) return;
    std::vector<std::uint64_t> v = g_lat;
    std::sort(v.begin(), v.end());
    const double mn = v.empty() ? 0.0 : static_cast<double>(v.front()) / 1e3, md = v.empty() ? 0.0 : static_cast<double>(v[v.size() / 2]) / 1e3,
                 mx = v.empty() ? 0.0 : static_cast<double>(v.back()) / 1e3;
    std::fprintf(stderr, "[bc5] exp 0451 (tag rc451): %llu REWINDs handled (%llu nested, %llu already valid at the copy); VALID after the copy: min %.1f us, median %.1f us, max %.1f us; not handled: %llu pool empty, %llu with a state block or under a COND_EXEC, %llu too large; %llu IBs cut; pool %zu buffers; %llu freed, %llu tails changed after the deferred copy\n",
                 static_cast<unsigned long long>(n), static_cast<unsigned long long>(g_nested.load()), static_cast<unsigned long long>(g_valid_at_copy.load()), mn, md, mx,
                 static_cast<unsigned long long>(g_np_pool.load()), static_cast<unsigned long long>(g_np_block.load()), static_cast<unsigned long long>(g_np_big.load()),
                 static_cast<unsigned long long>(g_cut.load()), g_pool_n, static_cast<unsigned long long>(g_freed.load()), static_cast<unsigned long long>(g_stale.load()));
}
// register a record; caller holds g_mu
inline Rec *add(std::size_t buf, std::size_t lim, const std::uint32_t *rw, std::size_t tail_n, std::shared_ptr<const policy::FilterOptions> opt, int ring, bool comp, int slot, int nest,
                std::uint64_t root) {
    auto r = std::make_unique<Rec>();
    r->id = g_next_id++, r->root = root != 0 ? root : r->id, r->buf = buf, r->pool_lim = lim, r->rw = rw, r->tail_n = tail_n, r->opt = std::move(opt);
    r->ring = ring, r->comp = comp, r->slot = slot, r->nest = nest, r->t_reg = pi451::now_ns();
    Rec *p = r.get();
    g_recs.push_back(std::move(r));
    g_cv.notify_all();
    return p;
}
// the continuation of rec, built from the guest's memory now (VALID is set); false: it cannot be built (logged; the
// GPU keeps waiting). Runs on bc5-rc451 without g_mu, except where it takes buffers and adds records.
inline bool build(Rec &rec) {
    Buf &B = g_pool[rec.buf];
    const std::uint32_t *tail = rec.rw + 2;
    const policy::FilterOptions &opt = *rec.opt;
    ib_chain::Result cr;
    if (ib_chain::enabled()) cr = ib_chain::collect(tail, rec.tail_n, opt.mapped, true);
    else cr.pieces.push_back({tail, rec.tail_n, 0, -1, false});
    if (cr.cycle || cr.chain_cap) { // the root alone; its IBs are cut below
        std::fprintf(stderr, "[bc5] exp 0451 (tag rc451): continuation #%llu: %s; the tail alone is copied\n", static_cast<unsigned long long>(rec.id), cr.cycle ? "an IB cycle" : "over the chain cap");
        cr.pieces.resize(1);
    }
    const std::size_t np = cr.pieces.size();
    std::vector<std::size_t> off(np), room(np), rwo(np, ~std::size_t{0});
    std::size_t at = kD;
    for (std::size_t j = 0; j < np; ++j) {
        rwo[j] = find_rewind(cr.pieces[j].src, cr.pieces[j].n);
        if (rwo[j] != ~std::size_t{0} && cond_over(cr.pieces[j].src, cr.pieces[j].n, rwo[j])) rwo[j] = ~std::size_t{0}, g_np_block++;
        room[j] = rwo[j] == ~std::size_t{0} ? cr.pieces[j].n : std::max(cr.pieces[j].n, rwo[j] + kHook);
        off[j] = at;
        at += (room[j] + 7) & ~std::size_t{7};
    }
    if (at > kBufDw) {
        g_np_big++;
        std::fprintf(stderr, "[bc5] exp 0451 (tag rc451): continuation #%llu of the REWIND at %p: %zu dwords in %zu pieces, over the buffer's %zu; NOT built, the GPU keeps waiting\n",
                     static_cast<unsigned long long>(rec.id), static_cast<const void *>(rec.rw), at, np, kBufDw);
        return false;
    }
    std::vector<std::uint32_t> img(at - kD, policy::kNop);
    policy::FilterOptions o = opt;
    o.drop_offsets.clear();
    o.keep_wait_offsets.clear();
    o.dma_source = nullptr;
    o.dma_source_min = 0;
    o.stat_sample_va = 0;
    std::vector<std::pair<const std::uint32_t *, std::pair<std::size_t, std::uint64_t>>> snaps;
    for (std::size_t j = 0; j < np; ++j) {
        const auto &pc = cr.pieces[j];
        std::vector<std::uint32_t> live(pc.n);
        if (!pi451::read_safe(pc.src, pc.n, live.data())) {
            std::fprintf(stderr, "[bc5] exp 0451 (tag rc451): continuation #%llu: piece %zu at %p (%zu dwords) unreadable; NOT built, the GPU keeps waiting\n",
                         static_cast<unsigned long long>(rec.id), j, static_cast<const void *>(pc.src), pc.n);
            return false;
        }
        snaps.push_back({pc.src, {pc.n, pi451::fnv(live.data(), pc.n)}});
        policy::FilterStats st;
        policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(live.data(), pc.n), std::span<std::uint32_t>(img.data() + (off[j] - kD), pc.n), o, st);
    }
    for (std::size_t j = 0; j < np; ++j) { // IB packets to the copies
        std::uint32_t *d = img.data() + (off[j] - kD);
        const std::size_t n = cr.pieces[j].n;
        for (std::size_t i = 0; i < n;) {
            const std::uint32_t h = d[i], type = h >> 30;
            std::size_t len = 1;
            if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
            if (i + len > n) break;
            const std::uint32_t op = (h >> 8) & 0xff;
            if (type == 3 && (op == 0x3f || op == 0x33) && len >= 4) {
                const std::uint64_t a = (static_cast<std::uint64_t>(d[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 2] & 0xffu) << 32);
                const std::size_t tn = d[i + 3] & 0xfffffu;
                bool found = false;
                for (std::size_t q = 0; q < np; ++q)
                    if (reinterpret_cast<std::uint64_t>(cr.pieces[q].src) == a && cr.pieces[q].n == tn) {
                        const std::uint64_t va = B.va + off[q] * 4;
                        d[i + 1] = static_cast<std::uint32_t>(va);
                        d[i + 2] = static_cast<std::uint32_t>(va >> 32) & 0xffffu;
                        d[i + 3] = (d[i + 3] & ~0xfffffu) | static_cast<std::uint32_t>(room[q]);
                        found = true;
                        break;
                    }
                if (!found) {
                    g_cut++;
                    for (std::size_t q = 0; q < len; ++q) d[i + q] = policy::kNop;
                }
            }
            i += len;
        }
    }
    for (std::size_t j = 0; j < np; ++j) { // a REWIND without VALID in the new pieces: another buffer of this job
        if (rwo[j] == ~std::size_t{0}) continue;
        std::uint32_t *d = img.data() + (off[j] - kD);
        std::lock_guard<std::mutex> lk(g_mu);
        const long b2 = take(rec.pool_lim);
        if (b2 < 0) {
            g_np_pool++;
            std::fprintf(stderr, "[bc5] exp 0451 (tag rc451): continuation #%llu: a REWIND without VALID at %p +%zu, no pool buffer free: its tail runs as copied\n",
                         static_cast<unsigned long long>(rec.id), static_cast<const void *>(cr.pieces[j].src), rwo[j]);
            continue;
        }
        hook(d + rwo[j], g_pool[static_cast<std::size_t>(b2)], rec.comp);
        for (std::size_t i = rwo[j] + kHook; i < ((room[j] + 7) & ~std::size_t{7}); ++i) d[i] = policy::kNop;
        Rec *n2 = add(static_cast<std::size_t>(b2), rec.pool_lim, cr.pieces[j].src + rwo[j], cr.pieces[j].n - rwo[j] - 2, rec.opt, rec.ring, rec.comp, rec.slot, rec.nest + 1, rec.root);
        n2->seq = rec.seq, n2->seq_set = rec.seq_set;
        g_nested++;
    }
    std::memcpy(B.cpu + kD, img.data(), img.size() * 4);
    std::uint32_t c[8];
    const std::uint64_t va = B.va + off[0] * 4;
    c[0] = 0xC0023F00u, c[1] = static_cast<std::uint32_t>(va), c[2] = static_cast<std::uint32_t>(va >> 32) & 0xffffu;
    c[3] = static_cast<std::uint32_t>(room[0]) | (1u << 20) | (1u << 23);
    for (int i = 4; i < 8; ++i) c[i] = policy::kNop;
    std::memcpy(B.cpu + kC, c, sizeof c);
    rec.snaps = std::move(snaps);
    std::atomic_thread_fence(std::memory_order_seq_cst);
    __builtin_ia32_sfence();
    reinterpret_cast<volatile std::uint32_t *>(B.cpu)[0] = 1u;
    __builtin_ia32_sfence();
    return true;
}
// caller holds g_mu; returns the iterator after the erased record (a deque's erase invalidates every other iterator)
inline std::deque<std::unique_ptr<Rec>>::iterator free_rec_locked(std::deque<std::unique_ptr<Rec>>::iterator it) {
    Rec &r = **it;
    std::size_t changed = 0;
    for (const auto &[s, nh] : r.snaps) {
        std::vector<std::uint32_t> live(nh.first);
        if (pi451::read_safe(s, nh.first, live.data()) && pi451::fnv(live.data(), nh.first) != nh.second) changed++;
    }
    if (changed != 0) {
        const std::uint64_t k = ++g_stale;
        if (k <= 16 || (k & (k - 1)) == 0)
            std::fprintf(stderr, "[bc5] exp 0451 (tag rc451): continuation #%llu (REWIND at %p, ring %d): %zu of its %zu copied pieces changed after the deferred copy (#%llu)\n",
                         static_cast<unsigned long long>(r.id), static_cast<const void *>(r.rw), r.ring, changed, r.snaps.size(), static_cast<unsigned long long>(k));
    }
    g_pool[r.buf].busy = false;
    g_freed++;
    return g_recs.erase(it);
}
// Device::finish: the job's fence has passed (ok) or its wait timed out
inline void at_finish(std::uint32_t slot, std::uint64_t seq, bool ok) {
    if (!on() || !ok) return;
    std::lock_guard<std::mutex> lk(g_mu);
    for (auto it = g_recs.begin(); it != g_recs.end();) {
        Rec &r = **it;
        if (r.seq_set && r.slot == static_cast<int>(slot) && r.seq == seq) {
            if (!r.done) {
                std::fprintf(stderr, "[bc5] exp 0451 (tag rc451): continuation #%llu: its job ring %d seq %llu passed its fence before VALID was seen (a reset?); its buffer is kept\n",
                             static_cast<unsigned long long>(r.id), r.ring, static_cast<unsigned long long>(seq));
                r.finished = true;
                ++it;
                continue;
            }
            it = free_rec_locked(it); // run u24a-void: erase(it++) left `it` invalid
            continue;
        }
        ++it;
    }
}
inline void poller() {
    pthread_setname_np(pthread_self(), "bc5-rc451");
    std::uint64_t nap_us = 5;
    for (;;) {
        std::vector<Rec *> due;
        {
            std::unique_lock<std::mutex> lk(g_mu);
            bool pending = false;
            for (auto &p : g_recs) pending = pending || (!p->done && !p->stuck);
            if (!pending) {
                g_cv.wait(lk);
                nap_us = 5;
                continue;
            }
            const std::uint64_t now = pi451::now_ns();
            for (auto &p : g_recs) {
                if (p->done || p->stuck) continue;
                std::uint32_t v = 0;
                if (!pi451::read_safe(p->rw + 1, 1, &v)) {
                    p->stuck = true;
                    std::fprintf(stderr, "[bc5] exp 0451 (tag rc451): continuation #%llu: the REWIND at %p is no longer readable; the GPU keeps waiting\n",
                                 static_cast<unsigned long long>(p->id), static_cast<const void *>(p->rw));
                } else if ((v & 0x80000000u) != 0) {
                    due.push_back(p.get());
                } else if (!p->said && now - p->t_reg >= 100'000'000ull) {
                    p->said = true;
                    std::fprintf(stderr, "[bc5] exp 0451 (tag rc451): continuation #%llu: the REWIND at %p (ring %d, slot %d, nest %d) has no VALID %.1f ms after the copy; the GPU waits for it\n",
                                 static_cast<unsigned long long>(p->id), static_cast<const void *>(p->rw), p->ring, p->slot, p->nest, static_cast<double>(now - p->t_reg) / 1e6);
                }
            }
        }
        for (Rec *p : due) { // records are erased only when done, so p stays valid while not done
            p->t_valid = pi451::now_ns();
            const bool ok = build(*p);
            std::lock_guard<std::mutex> lk(g_mu);
            if (!ok) { p->stuck = true; continue; }
            p->done = true;
            g_handled++;
            if (g_lat.size() < (1u << 20)) g_lat.push_back(p->t_valid - p->t_reg);
            lat_report();
            if (p->finished) // the job passed its fence first (reset): nothing waits for the buffer now
                for (auto it = g_recs.begin(); it != g_recs.end(); ++it)
                    if (it->get() == p) { (void)free_rec_locked(it); break; }
        }
        if (due.empty()) {
            std::this_thread::sleep_for(std::chrono::microseconds(static_cast<std::chrono::microseconds::rep>(nap_us)));
            nap_us = std::min<std::uint64_t>(nap_us * 2, 500);
        } else {
            nap_us = 5;
        }
    }
}
inline void start() {
    static std::once_flag once;
    std::call_once(once, [] { std::thread(poller).detach(); });
}
} // namespace rc451
""")

# ---- the layout: room for the hook in each handled piece ----
sub("""    const Piece &last = pieces.back();
    const std::size_t flag_off = last.off + last.padded; // experiment 0052: 8 dwords""", """    std::vector<std::size_t> rc_r(rc451::on() ? pieces.size() : 0, ~std::size_t{0}); // exp 0451 (tag rc451): the REWIND handled in each piece
    std::vector<std::shared_ptr<const policy::FilterOptions>> rc_opt(rc_r.size());
    if (!rc_r.empty()) {
        bool any = false;
        for (std::size_t k = 1; k < pieces.size(); ++k) {
            const std::size_t rr = rc451::find_rewind(pieces[k].src, pieces[k].n);
            if (rr == ~std::size_t{0}) continue;
            if (cs_stack || !sc439_pb[k].empty() || rc451::cond_over(pieces[k].src, pieces[k].n, rr)) { rc451::g_np_block++; continue; }
            rc_r[k] = rr;
            pieces[k].out_n = std::max(pieces[k].n, rr + rc451::kHook);
            pieces[k].padded = std::max(pieces[k].padded, (pieces[k].out_n + 7) & ~std::size_t{7});
            any = true;
        }
        if (any)
            for (std::size_t k = 1; k < pieces.size(); ++k) pieces[k].off = pieces[k - 1].off + pieces[k - 1].padded;
    }
    const Piece &last = pieces.back();
    const std::size_t flag_off = last.off + last.padded; // experiment 0052: 8 dwords""")

# ---- each handled piece's filter options, as its copy used them ----
sub("""        if (!pk_opts.empty()) pk_opts[k] = nested_opt; // exp 0451 (tag pk451)
""", """        if (!pk_opts.empty()) pk_opts[k] = nested_opt; // exp 0451 (tag pk451)
        if (!rc_r.empty() && rc_r[k] != ~std::size_t{0}) { // exp 0451 (tag rc451): the host's own mapped (it holds its snapshot)
            auto o = std::make_shared<policy::FilterOptions>(nested_opt);
            o->mapped = opt.mapped;
            rc_opt[k] = std::move(o);
        }
""")

# ---- the hooks, after the IB pointers are set (they would NOP an IB to the pool) ----
sub("""    const std::size_t padded = pro_padded + pieces[0].padded; // the CP runs prologue then IB""", """    rc451::t_job.clear();
    if (!rc_r.empty()) { // exp 0451 (tag rc451)
        std::lock_guard<std::mutex> lk(rc451::g_mu);
        std::size_t need = 0;
        for (std::size_t k = 1; k < rc_r.size(); ++k) need += rc_r[k] != ~std::size_t{0} ? 1 : 0;
        std::size_t free_n = 0;
        for (std::size_t i = 0; i < rc451::g_pool_n; ++i) free_n += rc451::g_pool[i].busy ? 0 : 1;
        bool grew = false;
        while (need != 0 && free_n < need + 4 && rc451::alloc_one(impl_->dev)) free_n++, grew = true;
        if (grew) impl_->list_gen++; // the BO list must name them
        for (std::size_t k = 1; k < rc_r.size(); ++k) {
            if (rc_r[k] == ~std::size_t{0}) continue;
            if ((reinterpret_cast<const volatile std::uint32_t *>(pieces[k].src)[rc_r[k] + 1] & 0x80000000u) != 0) rc451::g_valid_at_copy++;
            const long b = rc451::take(rc451::g_pool_n);
            if (b < 0) { // no buffer: the piece stays as filtered (the old way), its size as it was
                rc451::g_np_pool++;
                continue;
            }
            std::uint32_t *d = dst + pieces[k].off;
            rc451::hook(d + rc_r[k], rc451::g_pool[static_cast<std::size_t>(b)], comp);
            for (std::size_t i = rc_r[k] + rc451::kHook; i < pieces[k].padded; ++i) d[i] = policy::kNop;
            rc451::t_job.push_back(rc451::add(static_cast<std::size_t>(b), rc451::g_pool_n, pieces[k].src + rc_r[k], pieces[k].n - rc_r[k] - 2, rc_opt[k], ring, comp,
                                              static_cast<int>(impl_->cur), 0, 0));
        }
        if (!rc451::t_job.empty()) rc451::start();
    }
    const std::size_t padded = pro_padded + pieces[0].padded; // the CP runs prologue then IB""")

# ---- the pool on every BO list ----
sub("""    if (g_sc439.bo != nullptr) bos.push_back(g_sc439.bo); // exp 0439 (tag sr439c): the pass census's arena
""", """    if (g_sc439.bo != nullptr) bos.push_back(g_sc439.bo); // exp 0439 (tag sr439c): the pass census's arena
    if (rc451::on()) { // exp 0451 (tag rc451): every pool buffer
        std::lock_guard<std::mutex> lk(rc451::g_mu);
        for (std::size_t i = 0; i < rc451::g_pool_n; ++i) bos.push_back(rc451::g_pool[i].bo);
    }
""")
sub("""    // Imported memfd ranges (ADR 0006): each BO once, however many addresses it is mapped at.
""", """    if (!rc451::t_job.empty()) draws = true; // exp 0451 (tag rc451): a continuation may reach any mapping: the full list
    // Imported memfd ranges (ADR 0006): each BO once, however many addresses it is mapped at.
""")

# ---- the job's seq, once known ----
sub("""    r.seq_no = req.seq_no;
""", """    r.seq_no = req.seq_no;
    if (!rc451::t_job.empty()) { // exp 0451 (tag rc451)
        std::lock_guard<std::mutex> lk(rc451::g_mu);
        for (rc451::Rec *p : rc451::t_job)
            for (auto &q : rc451::g_recs) // the record and the nested ones made from it meanwhile
                if (q->root == p->id) q->seq = req.seq_no, q->seq_set = true;
        rc451::t_job.clear();
    }
""")

sub("""    pi451::at_finish(slot, seq_no, r.ok, r.timed_out); // exp 0451 (tag pi451)
""", """    pi451::at_finish(slot, seq_no, r.ok, r.timed_out); // exp 0451 (tag pi451)
    rc451::at_finish(slot, seq_no, r.ok); // exp 0451 (tag rc451)
""")

for inc in ("#include <deque>\n", "#include <condition_variable>\n", "#include <memory>\n", "#include <thread>\n"):
    if inc not in t:
        sub("#include <time.h>\n#include <vector>\n", "#include <time.h>\n#include <vector>\n" + inc)
open(out, "wb").write(t.encode("utf-8"))
print("rc451: a REWIND without VALID waits on the GPU; its tail is copied and filtered once the title sets VALID (off unless BC5_0451_REWIND_CONT=1)")
