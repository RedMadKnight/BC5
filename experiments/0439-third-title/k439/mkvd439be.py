#!/usr/bin/env python3
# BC5 exp 0439 (tag va439, the top session's order of 11-23 ~21:45): the deferred GPU unmap, on direct.cpp after
# mkfn439be. A private test arm, inert unless BC5_0439_VA_DEFER=1.
# Why (fn2 and k0, records bc5-private/rb-1123): a GEM VA unmap makes the kernel's page-table clear sync to every job of
# the VM still in flight (amdgpu_vm_clear_freed: amdgpu_sync_resv on the VM root's reservation, AMDGPU_SYNC_EQ_OWNER),
# and every later command submission syncs to that update (amdgpu_cs_vm_handling: vm->last_update) — torvalds master as
# read on 11-23, to be checked against the box's kernel. One unmap while a GFX job with kept piece waits runs (K1R's
# cover drop in fn2, a 16 KiB private page in k0) held every later compute job, the releaser of the GFX wait included.
# On the console a mapping never orders jobs.
# 11-26 evening (va439b): BC5_0439_VA_DEFER=2 keeps them while a job is in flight on any ring (the long session's S3).
# The arm: Impl::va_unmap, while the last GFX job is not signalled (amdgpu_cs_query_fence_status, timeout 0), keeps the
# unmap (and a BO free that follows it, through vd439_free) and returns 0; the kept unmaps are issued when no GFX job is
# in flight (checked at each submit), or at once when a new mapping would overlap one (va_map). Counts on stderr.
#   python mkvd439be.py <direct.cpp>   (in place; every anchor exactly once)
import sys

p = sys.argv[1]
s = open(p, 'rb').read().decode('utf-8')
assert '\r' not in s and 'vd439' not in s and 'fn439' in s


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:70], s.count(a))
    s = s.replace(a, b)


rep('''    int va_map(amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t va, std::uint64_t flags) {
        return amdgpu_bo_va_op_raw(dev, bo, offset, size, va, flags, in_prt(va, size) ? AMDGPU_VA_OP_REPLACE : AMDGPU_VA_OP_MAP);
    }
    int va_unmap(amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t va) {
        if (in_prt(va, size)) return amdgpu_bo_va_op_raw(dev, nullptr, 0, size, va, AMDGPU_VM_PAGE_PRT, AMDGPU_VA_OP_REPLACE);
        return amdgpu_bo_va_op_raw(dev, bo, offset, size, va, 0, AMDGPU_VA_OP_UNMAP);
    }''', '''    int va_map(amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t va, std::uint64_t flags) {
        if (vd439_mode() >= 3 && !in_prt(va, size)) { // exp 0439 (tag va439r): one REPLACE over kept unmaps of this range
            bool any = false;
            for (std::size_t i = 0; i < vd439_unmaps.size();) {
                Vd439 &u = vd439_unmaps[i];
                if (u.va < va + size && va < u.va + u.size) {
                    any = true;
                    if (va <= u.va && u.va + u.size <= va + size) { // wholly replaced: no unmap of it is ever issued
                        vd439_unmaps.erase(vd439_unmaps.begin() + static_cast<std::ptrdiff_t>(i));
                        vd439_replaced++;
                        continue;
                    }
                    u.cov.push_back({std::max(va, u.va), std::min(va + size, u.va + u.size)}); // partly: its rest is cleared later
                }
                ++i;
            }
            if (any) {
                const int r = amdgpu_bo_va_op_raw(dev, bo, offset, size, va, flags, AMDGPU_VA_OP_REPLACE);
                vd439_replace_ops++;
                vd439_force_full = true; // exp 0443's remark: the next submit, draws or not, carries the full BO list once
                vd439_free_ready();
                vd439_report("a map over kept unmaps issued as one REPLACE");
                return r;
            }
            return amdgpu_bo_va_op_raw(dev, bo, offset, size, va, flags, AMDGPU_VA_OP_MAP);
        }
        vd439_flush_overlap(va, size); // exp 0439 (tag va439): a kept unmap of this range goes first
        return amdgpu_bo_va_op_raw(dev, bo, offset, size, va, flags, in_prt(va, size) ? AMDGPU_VA_OP_REPLACE : AMDGPU_VA_OP_MAP);
    }
    int va_unmap_now(amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t va) {
        if (in_prt(va, size)) return amdgpu_bo_va_op_raw(dev, nullptr, 0, size, va, AMDGPU_VM_PAGE_PRT, AMDGPU_VA_OP_REPLACE);
        return amdgpu_bo_va_op_raw(dev, bo, offset, size, va, 0, AMDGPU_VA_OP_UNMAP);
    }
    // exp 0439 (tag va439): BC5_0439_VA_DEFER=1, the unmap kept while a GFX job is in flight
    struct Vd439 {
        amdgpu_bo_handle bo = nullptr;
        std::uint64_t    offset = 0, size = 0, va = 0;
        std::vector<std::pair<std::uint64_t, std::uint64_t>> cov; // mode 3: parts already taken by a REPLACE
    };
    std::vector<Vd439>            vd439_unmaps;
    std::vector<amdgpu_bo_handle> vd439_frees;
    std::uint64_t                 vd439_kept = 0, vd439_issued = 0, vd439_overlap = 0, vd439_freed = 0;
    std::uint64_t                 vd439_replaced = 0, vd439_replace_ops = 0, vd439_cleared = 0; // mode 3 (tag va439r)
    bool                          vd439_force_full = false; // mode 3: set by a REPLACE, taken by the next submit
    // 11-26 evening (tag va439b, the long session's arms B-D): BC5_0439_VA_DEFER=2 keeps them while a job is in flight on ANY
    // ring: on pinned queues the jobs in flight are acbs standing on labels the next dcb writes, and a page-table clear
    // ordered behind them holds that dcb in the kernel's scheduler (the gfx ring idle, the dcb's fence not signalled)
    static int vd439_mode() {
        static const int v = [] {
            const int m = va439_env_mode();
            std::fprintf(stderr, "bc5-direct: exp 0439 (tag va439): GPU unmaps %s\\n", m == 4 ? "as mode 3, and every MAP of this file a REPLACE, every UNMAP/CLEAR a REPLACE with PRT pages (BC5_0439_VA_DEFER=4, exp 0443 phase 2)" : m == 3 ? "KEPT until the next map or submit; a map over them is one REPLACE (BC5_0439_VA_DEFER=3, exp 0443 README 33.8)" : m == 2 ? "KEPT while a job is in flight on any ring (BC5_0439_VA_DEFER=2)" : m == 1 ? "KEPT while a GFX job is in flight (BC5_0439_VA_DEFER=1)" : "issued at once");
            return m;
        }();
        return v;
    }
    static bool vd439_on() { return vd439_mode() != 0; }
    bool vd439_busy_one(int ring, std::uint64_t q) const {
        if (q == 0) return false;
        amdgpu_cs_fence f = fence_of(ring, q);
        std::uint32_t   expired = 0;
        return amdgpu_cs_query_fence_status(&f, 0, 0, &expired) == 0 && expired == 0;
    }
    bool vd439_gfx_busy() const { // with mode 2: any ring
        if (vd439_busy_one(kGfxRing, last_seq.load())) return true;
        if (vd439_mode() == 2)
            for (int k = 0; k < kComputeRings; ++k)
                if (vd439_busy_one(k, last_seq_comp[k].load())) return true;
        return false;
    }
    void vd439_report(const char *what) {
        const std::uint64_t n = vd439_kept + vd439_overlap;
        if (n <= 8 || (n & 0x3ffu) == 0)
            std::fprintf(stderr, "bc5-direct: exp 0439 (tag va439): %s; %llu unmaps kept so far, %llu issued later, %llu issued at once for an overlapping map, %llu BO frees deferred, %zu waiting; mode 3: %llu REPLACE ops took %llu unmaps whole, %llu CLEARs of rests\\n", what,
                         static_cast<unsigned long long>(vd439_kept), static_cast<unsigned long long>(vd439_issued), static_cast<unsigned long long>(vd439_overlap),
                         static_cast<unsigned long long>(vd439_freed), vd439_unmaps.size(), static_cast<unsigned long long>(vd439_replace_ops),
                         static_cast<unsigned long long>(vd439_replaced), static_cast<unsigned long long>(vd439_cleared));
    }
    void vd439_free_ready() { // the BOs whose kept unmaps have all been issued
        for (std::size_t i = 0; i < vd439_frees.size();) {
            const amdgpu_bo_handle b = vd439_frees[i];
            bool                   used = false;
            for (const auto &u : vd439_unmaps) used = used || u.bo == b;
            if (used) { ++i; continue; }
            amdgpu_bo_free(b);
            vd439_frees.erase(vd439_frees.begin() + static_cast<std::ptrdiff_t>(i));
        }
    }
    void vd439_flush_idle() { // at each submit: the kept unmaps go when no GFX job is in flight
        if (vd439_mode() >= 3) { // tag va439r: every submit; a plain UNMAP, or a CLEAR of what no REPLACE took
            if (vd439_unmaps.empty()) return;
            for (auto &u : vd439_unmaps) {
                if (u.cov.empty()) {
                    va_unmap_now(u.bo, u.offset, u.size, u.va);
                    vd439_issued++;
                    continue;
                }
                std::sort(u.cov.begin(), u.cov.end());
                std::uint64_t at = u.va;
                for (const auto &[a, b] : u.cov) {
                    if (a > at) { amdgpu_bo_va_op_raw(dev, nullptr, 0, a - at, at, 0, AMDGPU_VA_OP_CLEAR); vd439_cleared++; }
                    at = std::max(at, b);
                }
                if (at < u.va + u.size) { amdgpu_bo_va_op_raw(dev, nullptr, 0, u.va + u.size - at, at, 0, AMDGPU_VA_OP_CLEAR); vd439_cleared++; }
            }
            vd439_unmaps.clear();
            vd439_free_ready();
            return;
        }
        if (vd439_unmaps.empty() || vd439_gfx_busy()) return;
        for (const auto &u : vd439_unmaps) va_unmap_now(u.bo, u.offset, u.size, u.va);
        vd439_issued += vd439_unmaps.size();
        vd439_unmaps.clear();
        vd439_free_ready();
    }
    void vd439_flush_overlap(std::uint64_t va, std::uint64_t size) {
        if (vd439_unmaps.empty()) return;
        bool any = false;
        for (std::size_t i = 0; i < vd439_unmaps.size();) {
            const Vd439 u = vd439_unmaps[i];
            if (u.va < va + size && va < u.va + u.size) {
                va_unmap_now(u.bo, u.offset, u.size, u.va);
                vd439_unmaps.erase(vd439_unmaps.begin() + static_cast<std::ptrdiff_t>(i));
                vd439_overlap++;
                any = true;
                continue;
            }
            ++i;
        }
        if (any) {
            vd439_free_ready();
            vd439_report("a new mapping overlapped a kept unmap: issued at once");
        }
    }
    int va_unmap(amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t va) {
        if (vd439_on() && (vd439_mode() >= 3 ? !in_prt(va, size) : vd439_gfx_busy())) {
            vd439_unmaps.push_back({bo, offset, size, va, {}});
            vd439_kept++;
            vd439_report("an unmap kept while a job is in flight");
            return 0;
        }
        return va_unmap_now(bo, offset, size, va);
    }
    void vd439_free(amdgpu_bo_handle b) { // a BO free after va_unmap: deferred while one of its unmaps is kept
        for (const auto &u : vd439_unmaps)
            if (u.bo == b) {
                vd439_frees.push_back(b);
                vd439_freed++;
                return;
            }
        amdgpu_bo_free(b);
    }''')
rep('''            impl_->va_unmap(it->bo, 0, it->size, it->va);
            amdgpu_bo_free(it->bo);''', '''            impl_->va_unmap(it->bo, 0, it->size, it->va);
            impl_->vd439_free(it->bo); // exp 0439 (tag va439)''')
rep('''        amdgpu_bo_free(b->bo);
        impl_->shared.erase(b);''', '''        impl_->vd439_free(b->bo); // exp 0439 (tag va439)
        impl_->shared.erase(b);''')
rep('''    std::unique_lock lock(impl_->mutex);
    const bool comp = ring != kGfxRing;''', '''    std::unique_lock lock(impl_->mutex);
    if (Impl::vd439_on()) impl_->vd439_flush_idle(); // exp 0439 (tag va439)
    const bool comp = ring != kGfxRing;''')
# mode 3 (11-26 evening, exp 0443's remark on its README 33.9): a job without a draw or dispatch carries only the BOs of its
# touched ranges, so one that reads a REPLACE'd range through the VA could run before that BO's PTE update; the next
# submit after a REPLACE takes the full list once
rep('''    const bool full = include_mappings_ && draws;''',
    '''    const bool full = include_mappings_ && (draws || std::exchange(impl_->vd439_force_full, false)); // exp 0439 (tag va439r)''')
# 11-26 evening (tag va439s, the first 0006 boot's arm R, trace-k6aR): the scratch slot regrow unmapped the old slot BO and
# mapped a larger one at the same VA with raw ioctls (scratch_free + MAP), outside va_unmap/va_map: a plain UNMAP while
# jobs of the VM stood, the page-table clear synced to them (stalls 2 and 3 of k6aR). Mode 3: one REPLACE of the new BO over
# the slot (the same start, the new size never smaller), the old BO freed after it. And a counter of plain UNMAPs/CLEARs
# issued while any job of the VM is in flight (0 in a clean run), read by the unit through bc5_va439_plain_busy().
rep('''struct Device::Impl {
''', '''std::atomic<std::uint64_t> g_va439_plain_busy {0}, g_va439_scratch_replace {0}; // exp 0439 (tag va439s)
extern "C" unsigned long long bc5_va439_plain_busy() { return g_va439_plain_busy.load(); }
extern "C" unsigned long long bc5_va439_scratch_replace() { return g_va439_scratch_replace.load(); }
struct Device::Impl {
''')
rep('''    int va_unmap_now(amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t va) {
        if (in_prt(va, size)) return amdgpu_bo_va_op_raw(dev, nullptr, 0, size, va, AMDGPU_VM_PAGE_PRT, AMDGPU_VA_OP_REPLACE);
''', '''    int va_unmap_now(amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t va) {
        if (in_prt(va, size)) return amdgpu_bo_va_op_raw(dev, nullptr, 0, size, va, AMDGPU_VM_PAGE_PRT, AMDGPU_VA_OP_REPLACE);
        if (va439_env_mode() < 4 && va439_env_mode() < 4 && vd439_any_busy()) g_va439_plain_busy++; // exp 0439 (tag va439s)
''')
rep('''    bool vd439_gfx_busy() const { // with mode 2: any ring''', '''    bool vd439_any_busy() const { // tag va439s: any ring, whatever the mode
        if (vd439_busy_one(kGfxRing, last_seq.load())) return true;
        for (int k = 0; k < kComputeRings; ++k)
            if (vd439_busy_one(k, last_seq_comp[k].load())) return true;
        return false;
    }
    bool vd439_gfx_busy() const { // with mode 2: any ring''')
rep('''                    if (a > at) { amdgpu_bo_va_op_raw(dev, nullptr, 0, a - at, at, 0, AMDGPU_VA_OP_CLEAR); vd439_cleared++; }''',
    '''                    if (a > at) { if (va439_env_mode() < 4 && va439_env_mode() < 4 && vd439_any_busy()) g_va439_plain_busy++; amdgpu_bo_va_op_raw(dev, nullptr, 0, a - at, at, 0, AMDGPU_VA_OP_CLEAR); vd439_cleared++; }''')
rep('''                if (at < u.va + u.size) { amdgpu_bo_va_op_raw(''', '''                if (at < u.va + u.size) { if (va439_env_mode() < 4 && va439_env_mode() < 4 && vd439_any_busy()) g_va439_plain_busy++; amdgpu_bo_va_op_raw(''')
rep('''        double s432_t[4] = {now_ms(), 0, 0, 0};
        scratch_free();
''', '''        double s432_t[4] = {now_ms(), 0, 0, 0};
        ScratchBo va439_old {}; // exp 0439 (tag va439s): mode 3 keeps the old slot mapped for one REPLACE
        if (vd439_mode() >= 3 && scratch.bo != nullptr && !opts.legacy_scratch_va) {
            if (scratch.cpu) amdgpu_bo_cpu_unmap(scratch.bo);
            va439_old = scratch;
            scratch = ScratchBo {};
        } else {
            scratch_free();
        }
''')
rep('''        if (amdgpu_bo_va_op_raw(dev, scratch.bo, 0, size, scratch.va, flags, AMDGPU_VA_OP_MAP) != 0) {''',
    '''        const bool va439_repl = va439_old.bo != nullptr && va439_old.va == scratch.va && va439_old.size <= size; // tag va439s
        if (va439_old.bo != nullptr && !va439_repl) { // not the same start or a smaller slot: the old way
            if (va439_env_mode() < 4 && va439_env_mode() < 4 && vd439_any_busy()) g_va439_plain_busy++;
            amdgpu_bo_va_op_raw(dev, va439_old.bo, 0, va439_old.size, va439_old.va, 0, AMDGPU_VA_OP_UNMAP);
        }
        const int va439_rc = amdgpu_bo_va_op_raw(dev, scratch.bo, 0, size, scratch.va, flags, va439_repl ? AMDGPU_VA_OP_REPLACE : AMDGPU_VA_OP_MAP);
        if (va439_old.bo != nullptr) { // the old slot BO goes now (0006 holds its pages until the fences the clear would have waited for)
            amdgpu_bo_free(va439_old.bo);
            if (va439_repl) g_va439_scratch_replace++;
            list_gen++;
        }
        if (va439_rc != 0) {''')
# tag va439s, the top's point 1: every other raw unmap of the backend counts too. Inside Impl with the busy test: scratch_free
# (a slot regrow outside mode 3, and teardown) and snap_free (the DMA snapshot ring). Outside Impl, without the ring test,
# the sr439c pass-census arena's regrow (g_va439_plain_other). Not counted: the destructor's teardown loop and the
# failure paths of snap_add and the code area (an unmap of a mapping that was never used).
rep('''        if (scratch.va && scratch.bo) amdgpu_bo_va_op_raw(dev, scratch.bo, 0, scratch.size, scratch.va, 0, AMDGPU_VA_OP_UNMAP);''',
    '''        if (scratch.va && scratch.bo && va439_env_mode() < 4 && vd439_any_busy()) g_va439_plain_busy++; // exp 0439 (tag va439s)
        if (scratch.va && scratch.bo) amdgpu_bo_va_op_raw(dev, scratch.bo, 0, scratch.size, scratch.va, 0, AMDGPU_VA_OP_UNMAP);''')
rep('''            if (s.va && s.bo) amdgpu_bo_va_op_raw(dev, s.bo, 0, s.size, s.va, 0, AMDGPU_VA_OP_UNMAP);''',
    '''            if (s.va && s.bo && va439_env_mode() < 4 && vd439_any_busy()) g_va439_plain_busy++; // exp 0439 (tag va439s)
            if (s.va && s.bo) amdgpu_bo_va_op_raw(dev, s.bo, 0, s.size, s.va, 0, AMDGPU_VA_OP_UNMAP);''')
rep('''        amdgpu_bo_va_op_raw(g_sc439_dev, a.bo, 0, a.size, a.va, 0, AMDGPU_VA_OP_UNMAP);''',
    '''        g_va439_plain_other++; // exp 0439 (tag va439s): the arena's regrow, a plain UNMAP (its ring state is not visible here)
        amdgpu_bo_va_op_raw(g_sc439_dev, a.bo, 0, a.size, a.va, 0, AMDGPU_VA_OP_UNMAP);''')
rep('''std::atomic<std::uint64_t> g_va439_plain_busy {0}, g_va439_scratch_replace {0}; // exp 0439 (tag va439s)''',
    '''std::atomic<std::uint64_t> g_va439_plain_busy {0}, g_va439_scratch_replace {0}, g_va439_plain_other {0}; // exp 0439 (tag va439s)
extern "C" unsigned long long bc5_va439_plain_other() { return g_va439_plain_other.load(); }''')
# 11-26 evening (tag va439p, exp 0443's phase 2, README 33.11): BC5_0439_VA_DEFER=4 = mode 3 plus, at the one point every VA
# op of this file passes (fn439_va_op, the #define after it), every MAP issued as a REPLACE (a MAP over a range that PRT
# pages hold gets -EINVAL; a REPLACE over an empty range is a MAP) and every UNMAP/CLEAR as a REPLACE with PRT pages (no
# plain clear during play, so 0006 phase 1 covers all of it). Not touched: the destructor's amdgpu_bo_va_op (not the raw
# form) at device close. -EINVAL returns of VA ops are counted (a missed path shows at once).
rep('''int fn439_va_op(amdgpu_device_handle dev, amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t addr, std::uint64_t flags, std::uint32_t ops) {
    const int rc = amdgpu_bo_va_op_raw(dev, bo, offset, size, addr, flags, ops);
''', '''int va439_env_mode() { // exp 0439 (tag va439p): BC5_0439_VA_DEFER, 0-4
    static const int m = [] {
        const char *e = std::getenv("BC5_0439_VA_DEFER");
        return e != nullptr && e[0] >= '1' && e[0] <= '4' && e[1] == 0 ? e[0] - '0' : 0;
    }();
    return m;
}
std::atomic<std::uint64_t> g_va439_prt_cvt {0}, g_va439_map_cvt {0}, g_va439_einval {0}; // exp 0439 (tag va439p)
int fn439_va_op(amdgpu_device_handle dev, amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t addr, std::uint64_t flags, std::uint32_t ops) {
    if (va439_env_mode() == 4) { // exp 0439 (tag va439p)
        if (ops == AMDGPU_VA_OP_MAP) {
            ops = AMDGPU_VA_OP_REPLACE;
            g_va439_map_cvt++;
        } else if (ops == AMDGPU_VA_OP_UNMAP || ops == AMDGPU_VA_OP_CLEAR) {
            bo = nullptr, offset = 0, flags = AMDGPU_VM_PAGE_PRT, ops = AMDGPU_VA_OP_REPLACE;
            g_va439_prt_cvt++;
        }
    }
    const int rc = amdgpu_bo_va_op_raw(dev, bo, offset, size, addr, flags, ops);
    if (rc == -EINVAL) g_va439_einval++; // exp 0439 (tag va439p)
''')
rep('''extern "C" unsigned long long bc5_va439_plain_other() { return g_va439_plain_other.load(); }''',
    '''extern "C" unsigned long long bc5_va439_plain_other() { return g_va439_plain_other.load(); }
extern "C" unsigned long long bc5_va439_prt_cvt() { return g_va439_prt_cvt.load(); }
extern "C" unsigned long long bc5_va439_map_cvt() { return g_va439_map_cvt.load(); }
extern "C" unsigned long long bc5_va439_einval() { return g_va439_einval.load(); }''')
# 11-26 night (tag va439l, the second 0006 boot's fault that took the box down before any record): BC5_0439_VA_LOG=<file>, one
# line per VA op of this file at fn439_va_op (CLOCK_MONOTONIC ns as the kernel trace's clock, realtime ns, op as issued, va,
# size, flags, BO handle, rc, and whether a job of the VM was in flight on any ring), written in batches and fsync'd every 64
# lines or 100 ms, so the last op before a crash is on disk. Off unless the word names a file. Not in lean (the backend is
# shared, but nothing sets the word there).
rep('''std::atomic<std::uint64_t> g_va439_prt_cvt {0}, g_va439_map_cvt {0}, g_va439_einval {0}; // exp 0439 (tag va439p)
''', '''std::atomic<std::uint64_t> g_va439_prt_cvt {0}, g_va439_map_cvt {0}, g_va439_einval {0}; // exp 0439 (tag va439p)
bool (*g_va439_busy_fn)(void *) = nullptr; // exp 0439 (tag va439l): set at Device::open, the device's any-ring busy test
void *g_va439_busy_ctx = nullptr;
std::mutex g_va439_log_mu;
FILE *va439_log_file() {
    static FILE *f = [] {
        const char *e = std::getenv("BC5_0439_VA_LOG");
        if (e == nullptr || *e == 0) return static_cast<FILE *>(nullptr);
        FILE *o = std::fopen(e, "a");
        if (o != nullptr) std::fprintf(stderr, "bc5-direct: exp 0439 (tag va439l): VA ops logged to %s\\n", e);
        return o;
    }();
    return f;
}
std::uint64_t va439_log_lines = 0, va439_log_unsynced = 0, va439_log_last_sync = 0, va439_log_sync_ns = 0;
thread_local int g_va439_line = 0; // the caller's line in direct.cpp, set by the amdgpu_bo_va_op_raw macro
void va439_log(amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t addr, std::uint64_t flags, std::uint32_t ops, int rc) {
    FILE *f = va439_log_file();
    if (f == nullptr) return;
    const bool busy = g_va439_busy_fn != nullptr && g_va439_busy_fn(g_va439_busy_ctx);
    const std::uint64_t mono = fn439_now(); // steady_clock = CLOCK_MONOTONIC, the kernel trace's clock base
    std::lock_guard<std::mutex> lk(g_va439_log_mu);
    static const char *const names[] = {"?", "MAP", "UNMAP", "CLEAR", "REPLACE"};
    std::fprintf(f, "%llu.%09llu %llu %s va 0x%llx size 0x%llx flags 0x%llx bo %p off 0x%llx rc %d busy %d line %d\\n", static_cast<unsigned long long>(mono / 1000000000ull),
                 static_cast<unsigned long long>(mono % 1000000000ull), static_cast<unsigned long long>(fn439_rt()), ops <= 4 ? names[ops] : "?", static_cast<unsigned long long>(addr),
                 static_cast<unsigned long long>(size), static_cast<unsigned long long>(flags), static_cast<const void *>(bo), static_cast<unsigned long long>(offset), rc, busy ? 1 : 0, g_va439_line);
    va439_log_lines++;
    if (++va439_log_unsynced >= 64 || mono - va439_log_last_sync > 100000000ull) {
        std::fflush(f);
        const std::uint64_t a = fn439_now();
        fsync(fileno(f));
        va439_log_sync_ns += fn439_now() - a;
        va439_log_unsynced = 0;
        va439_log_last_sync = mono;
    }
}
''')
rep('''    if (rc == -EINVAL) g_va439_einval++; // exp 0439 (tag va439p)
''', '''    if (rc == -EINVAL) g_va439_einval++; // exp 0439 (tag va439p)
    va439_log(bo, offset, size, addr, flags, ops, rc); // exp 0439 (tag va439l)
''')
rep('''    g_sc439_dev = d->impl_->dev, g_sc439_gen = &d->impl_->list_gen, g_sc439_mu = &d->impl_->mutex, g_sc439_flight = &d->impl_->flight_mu; // exp 0439 (tag sr439c)
''', '''    g_sc439_dev = d->impl_->dev, g_sc439_gen = &d->impl_->list_gen, g_sc439_mu = &d->impl_->mutex, g_sc439_flight = &d->impl_->flight_mu; // exp 0439 (tag sr439c)
    g_va439_busy_ctx = &*d->impl_; // exp 0439 (tag va439l)
    g_va439_busy_fn = [](void *p) { return static_cast<Device::Impl *>(p)->vd439_any_busy(); };
''')
rep('''extern "C" unsigned long long bc5_va439_einval() { return g_va439_einval.load(); }''',
    '''extern "C" unsigned long long bc5_va439_einval() { return g_va439_einval.load(); }
extern "C" unsigned long long bc5_va439_log_lines() { std::lock_guard<std::mutex> lk(g_va439_log_mu); return va439_log_lines; } // tag va439l
extern "C" unsigned long long bc5_va439_log_sync_us() { std::lock_guard<std::mutex> lk(g_va439_log_mu); return va439_log_sync_ns / 1000ull; }
extern "C" void bc5_va439_mark(const char *what, double emu_s) { // tag va439l: a marker line (emulator time, both clocks), synced at once
    FILE *f = va439_log_file();
    if (f == nullptr) return;
    std::lock_guard<std::mutex> lk(g_va439_log_mu);
    const std::uint64_t mono = fn439_now();
    std::fprintf(f, "%llu.%09llu %llu MARK %s emu %.3f\\n", static_cast<unsigned long long>(mono / 1000000000ull), static_cast<unsigned long long>(mono % 1000000000ull),
                 static_cast<unsigned long long>(fn439_rt()), what != nullptr ? what : "-", emu_s);
    std::fflush(f);
    fsync(fileno(f));
    va439_log_unsynced = 0;
    va439_log_last_sync = mono;
}''')
# tag va439l: the caller's line in every logged op (the top's requirement: each op tagged with its caller)
rep('''#define amdgpu_bo_va_op_raw fn439_va_op // exp 0439 (tag fn439): every VA op of this file is recorded (the call above is before it)''',
    '''// exp 0439 (tag va439c, 11-26 night, after the 0007 boot's arm V): BC5_0439_VA_COALESCE=1. A run of MAP or REPLACE ops of one BO
// with the same op and flags, each at the next VA and the next BO offset (one mapping per 128-KiB view: a merge moved 16 of
// them as 16 REPLACEs), is issued as ONE kernel op over the whole range. The pending op goes out before any other VA op,
// before any BO free (amdgpu_bo_free below), and at every submit (bc5_va439_coalesce_flush). Every UNMAP becomes a CLEAR of
// its range, since the kernel's mapping may now be longer than one view. A deferred op's failure is counted.
struct Va439Pend {
    bool                 on = false;
    amdgpu_device_handle dev = nullptr;
    amdgpu_bo_handle     bo = nullptr;
    std::uint64_t        off = 0, size = 0, addr = 0, flags = 0;
    std::uint32_t        ops = 0;
    int                  line = 0, pieces = 0;
};
inline Va439Pend                  g_va439_pend;
inline std::recursive_mutex       g_va439_pend_mu;
inline std::atomic<std::uint64_t> g_va439_coal_in {0}, g_va439_coal_out {0}, g_va439_coal_fail {0}, g_va439_coal_maxp {0};
inline bool va439_coalesce_on() {
    static const bool v = [] {
        const char *e = std::getenv("BC5_0439_VA_COALESCE");
        const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
        if (b) std::fprintf(stderr, "bc5-direct: exp 0439 (tag va439c): contiguous MAP/REPLACE runs issued as one op; UNMAP as CLEAR of its range\\n");
        return b;
    }();
    return v;
}
inline void va439_flush_pending_locked() {
    Va439Pend &p = g_va439_pend;
    if (!p.on) return;
    p.on = false;
    g_va439_line = p.line;
    if (fn439_va_op(p.dev, p.bo, p.off, p.size, p.addr, p.flags, p.ops) != 0) g_va439_coal_fail++;
    g_va439_coal_out++;
    for (std::uint64_t m = g_va439_coal_maxp.load(); static_cast<std::uint64_t>(p.pieces) > m && !g_va439_coal_maxp.compare_exchange_weak(m, static_cast<std::uint64_t>(p.pieces));) {}
}
extern "C" void bc5_va439_coalesce_flush() {
    if (!va439_coalesce_on()) return;
    std::lock_guard<std::recursive_mutex> lk(g_va439_pend_mu);
    va439_flush_pending_locked();
}
extern "C" unsigned long long bc5_va439_coal_in() { return g_va439_coal_in.load(); }
extern "C" unsigned long long bc5_va439_coal_out() { return g_va439_coal_out.load(); }
extern "C" unsigned long long bc5_va439_coal_fail() { return g_va439_coal_fail.load(); }
extern "C" unsigned long long bc5_va439_coal_maxp() { return g_va439_coal_maxp.load(); }
inline int fn439_va_op_at(int line, amdgpu_device_handle dev, amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t addr, std::uint64_t flags, std::uint32_t ops) {
    g_va439_line = line; // exp 0439 (tag va439l)
    if (!va439_coalesce_on()) return fn439_va_op(dev, bo, offset, size, addr, flags, ops);
    std::lock_guard<std::recursive_mutex> lk(g_va439_pend_mu); // tag va439c
    Va439Pend &p = g_va439_pend;
    const bool mapop = (ops == AMDGPU_VA_OP_MAP || ops == AMDGPU_VA_OP_REPLACE) && bo != nullptr;
    if (mapop && p.on && p.dev == dev && p.bo == bo && p.ops == ops && p.flags == flags && p.addr + p.size == addr && p.off + p.size == offset) {
        p.size += size;
        p.pieces++;
        g_va439_coal_in++;
        return 0;
    }
    va439_flush_pending_locked();
    if (mapop) {
        p = Va439Pend {true, dev, bo, offset, size, addr, flags, ops, line, 1};
        g_va439_coal_in++;
        return 0;
    }
    g_va439_line = line;
    if (ops == AMDGPU_VA_OP_UNMAP) return fn439_va_op(dev, nullptr, 0, size, addr, 0, AMDGPU_VA_OP_CLEAR);
    return fn439_va_op(dev, bo, offset, size, addr, flags, ops);
}
inline int va439_bo_free(amdgpu_bo_handle b) { // tag va439c: a pending op that names or covers this BO goes out first
    bc5_va439_coalesce_flush();
    return (amdgpu_bo_free)(b);
}
#define amdgpu_bo_va_op_raw(...) fn439_va_op_at(__LINE__, __VA_ARGS__) // exp 0439 (tag fn439; va439l: with the caller's line)
#define amdgpu_bo_free(b) va439_bo_free(b) // exp 0439 (tag va439c)''')
rep('''    if (Impl::vd439_on()) impl_->vd439_flush_idle(); // exp 0439 (tag va439)''',
    '''    bc5_va439_coalesce_flush(); // exp 0439 (tag va439c): a pending coalesced op goes out before this submit's kernel call
    if (Impl::vd439_on()) impl_->vd439_flush_idle(); // exp 0439 (tag va439)''')
# 11-26 night (tag va439r2, exp 0443's trace3 reading: the merge's REPLACEs wrote PTEs without VALID because the new BO was
# not resident at its VA op). Direct memory is imported as a dma-buf (udmabuf over the memfd, amdgpu_bo_import); the kernel
# validates an imported BO only when a CS lists it, so its first VA op writes entries without VALID (TODO(verify) against
# source K: amdgpu_dma_buf_create_obj's CPU domain, amdgpu_vm_bo_update's flags). BC5_0439_VA_RESIDE=1: right after the
# import, one CS on the SDMA ring (8 SDMA NOP dwords) whose BO list is that BO and the NOP IB: the CS ioctl validates the
# list before it returns, so the BO is resident before BC5's first VA op on it. The NOP job is not waited for. Counted:
# BOs made resident, failures, the time in those ioctls; and, in every mode, maps of shared BOs while a job was in flight.
rep('''std::atomic<std::uint64_t> g_va439_plain_busy {0}, g_va439_scratch_replace {0}, g_va439_plain_other {0}; // exp 0439 (tag va439s)''',
    '''std::atomic<std::uint64_t> g_va439_plain_busy {0}, g_va439_scratch_replace {0}, g_va439_plain_other {0}; // exp 0439 (tag va439s)
std::atomic<std::uint64_t> g_va439_res_n {0}, g_va439_res_fail {0}, g_va439_res_ns {0}, g_va439_map_busy {0}; // exp 0439 (tag va439r2)
inline bool va439_reside_on() {
    static const bool v = [] {
        const char *e = std::getenv("BC5_0439_VA_RESIDE");
        const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
        if (b) std::fprintf(stderr, "bc5-direct: exp 0439 (tag va439r2): an imported BO is made resident (a NOP CS on SDMA listing it) before its first VA op\\n");
        return b;
    }();
    return v;
}
extern "C" unsigned long long bc5_va439_res_n() { return g_va439_res_n.load(); }
extern "C" unsigned long long bc5_va439_res_fail() { return g_va439_res_fail.load(); }
extern "C" unsigned long long bc5_va439_res_us() { return g_va439_res_ns.load() / 1000ull; }
extern "C" unsigned long long bc5_va439_map_busy() { return g_va439_map_busy.load(); }''')
rep('''    bool vd439_any_busy() const { // tag va439s: any ring, whatever the mode''', '''    // tag va439r2: the NOP IB for the residency CS, made on first use
    amdgpu_bo_handle va439_nop_bo = nullptr;
    amdgpu_va_handle va439_nop_vah = nullptr;
    std::uint64_t    va439_nop_va = 0;
    bool             va439_nop_failed = false;
    bool va439_reside(amdgpu_bo_handle bo) {
        const std::uint64_t t0 = fn439_now();
        if (va439_nop_bo == nullptr && !va439_nop_failed) {
            amdgpu_bo_alloc_request rq {};
            rq.alloc_size = 4096;
            rq.phys_alignment = 4096;
            rq.preferred_heap = AMDGPU_GEM_DOMAIN_GTT;
            void *cpu = nullptr;
            if (amdgpu_bo_alloc(dev, &rq, &va439_nop_bo) != 0 || amdgpu_bo_cpu_map(va439_nop_bo, &cpu) != 0) {
                va439_nop_failed = true;
            } else {
                std::memset(cpu, 0, 4096); // SDMA NOP is opcode 0
                amdgpu_bo_cpu_unmap(va439_nop_bo);
                if (amdgpu_va_range_alloc(dev, amdgpu_gpu_va_range_general, 4096, 4096, 0, &va439_nop_va, &va439_nop_vah, 0) != 0 ||
                    amdgpu_bo_va_op_raw(dev, va439_nop_bo, 0, 4096, va439_nop_va, AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_EXECUTABLE, AMDGPU_VA_OP_MAP) != 0)
                    va439_nop_failed = true;
                bc5_va439_coalesce_flush();
            }
            if (va439_nop_failed) std::fprintf(stderr, "bc5-direct: exp 0439 (tag va439r2): the NOP IB could not be made: residency off\\n");
        }
        if (va439_nop_failed) {
            g_va439_res_fail++;
            return false;
        }
        amdgpu_bo_handle     hs[2] = {va439_nop_bo, bo};
        amdgpu_bo_list_handle list = nullptr;
        int rc = amdgpu_bo_list_create(dev, 2, hs, nullptr, &list);
        if (rc == 0) {
            amdgpu_cs_ib_info ib {};
            ib.ib_mc_address = va439_nop_va;
            ib.size = 8;
            amdgpu_cs_request req {};
            req.ip_type = AMDGPU_HW_IP_DMA;
            req.ring = 0;
            req.resources = list;
            req.number_of_ibs = 1;
            req.ibs = &ib;
            rc = amdgpu_cs_submit(ctx, 0, &req, 1);
            amdgpu_bo_list_destroy(list);
        }
        g_va439_res_ns += fn439_now() - t0;
        if (rc != 0) {
            g_va439_res_fail++;
            static std::atomic<int> said {0};
            if (said++ < 4) std::fprintf(stderr, "bc5-direct: exp 0439 (tag va439r2): the residency CS failed: %d\\n", rc);
            return false;
        }
        g_va439_res_n++;
        return true;
    }
    bool vd439_any_busy() const { // tag va439s: any ring, whatever the mode''')
rep('''    impl_->shared.push_back(b);
    return b.id;''', '''    impl_->shared.push_back(b);
    if (va439_reside_on()) impl_->va439_reside(b.bo); // exp 0439 (tag va439r2): resident before its first VA op
    return b.id;''')
rep('''bool Device::map_shared(std::uint32_t id, std::uint64_t bo_offset, std::uint64_t size, std::uint64_t gpu_va, bool readonly) {
    std::lock_guard lock(impl_->mutex);
''', '''bool Device::map_shared(std::uint32_t id, std::uint64_t bo_offset, std::uint64_t size, std::uint64_t gpu_va, bool readonly) {
    std::lock_guard lock(impl_->mutex);
    if (impl_->vd439_any_busy()) g_va439_map_busy++; // exp 0439 (tag va439r2): a shared BO mapped while a job was in flight
''')
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('mkvd439be: patched', p)
