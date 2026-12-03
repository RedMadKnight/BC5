#!/usr/bin/env python3
# bake 0448f (d), backend: the PRT pages of BC5_0439_VA_DEFER=4 do not stay for good (tag va448s).
# Mode 4 issues every UNMAP/CLEAR as a REPLACE with PRT pages (exp 0443 §33.12): on the ten-ring module that takes no
# page-table clear, so no later submit waits behind a GPU-waiting job. Its cost: a released range reads zeros and drops
# writes, where an unmapped one faults with a record (a GPU fault is a bug). Now each range made PRT by that conversion is
# noted; any other VA op over it (a MAP/REPLACE of a BO, a PRT window, a CLEAR) takes it off the note. At a submit, when
# no kernel call is in progress (flight_mu taken without waiting) and no job of the VM is in flight on any ring, the
# noted ranges are CLEARed: with nothing in flight the clear syncs to nothing, and the range faults again. The note's
# lock is held across every VA op while it is on, so a sweep never clears a range a concurrent op is mapping.
# BC5_0448_PRT_SWEEP=0 leaves the PRT pages in place (A/B). Only with mode 4. No diagnostic line.
#   mkva448.py <direct.cpp after mkrd448.py (6c0b2d4c)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '6c0b2d4c', 'not direct.cpp 6c0b2d4c'
s = raw.decode('utf-8')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('#include <cstdlib>\n', '#include <cstdlib>\n#include <map> // exp 0448 (tag va448s)\n')
rep('''int fn439_va_op(amdgpu_device_handle dev, amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t addr, std::uint64_t flags, std::uint32_t ops) {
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
''', '''// exp 0448 (tag va448s): the ranges mode 4 made PRT, cleared at a submit with nothing of the VM in flight; BC5_0448_PRT_SWEEP
// (std::getenv; on unless "0", only with mode 4)
bool va448_sweep_on() {
    static const bool v = [] {
        const char *e = std::getenv("BC5_0448_PRT_SWEEP");
        return va439_env_mode() == 4 && !(e != nullptr && e[0] == '0' && e[1] == 0);
    }();
    return v;
}
std::mutex                             g_va448_mu;  // held across every VA op while the sweep is on
std::map<std::uint64_t, std::uint64_t> g_va448_prt; // under g_va448_mu: start -> end of the PRT-made ranges
std::atomic<std::size_t>               g_va448_n {0};
thread_local bool                      t_va448_sweeping = false; // this thread holds g_va448_mu in the sweep
void va448_cut_locked(std::uint64_t a, std::uint64_t b) {
    auto it = g_va448_prt.upper_bound(a);
    if (it != g_va448_prt.begin() && std::prev(it)->second > a) --it;
    while (it != g_va448_prt.end() && it->first < b) {
        const std::uint64_t s0 = it->first, e0 = it->second;
        it = g_va448_prt.erase(it);
        if (s0 < a) g_va448_prt.emplace(s0, a);
        if (e0 > b) { g_va448_prt.emplace(b, e0); break; }
    }
}
void va448_add_locked(std::uint64_t a, std::uint64_t b) {
    va448_cut_locked(a, b);
    auto nx = g_va448_prt.lower_bound(a);
    if (nx != g_va448_prt.end() && nx->first == b) { b = nx->second; nx = g_va448_prt.erase(nx); }
    if (nx != g_va448_prt.begin()) {
        auto pv = std::prev(nx);
        if (pv->second == a) { a = pv->first; g_va448_prt.erase(pv); }
    }
    g_va448_prt.emplace(a, b);
}
int fn439_va_op(amdgpu_device_handle dev, amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t addr, std::uint64_t flags, std::uint32_t ops) {
    std::unique_lock<std::mutex> va448_lk; // exp 0448 (tag va448s)
    if (va448_sweep_on() && !t_va448_sweeping) va448_lk = std::unique_lock<std::mutex>(g_va448_mu);
    bool va448_prt = false;
    if (va439_env_mode() == 4 && !t_va448_sweeping) { // exp 0439 (tag va439p); the sweep's own CLEARs stay CLEARs
        if (ops == AMDGPU_VA_OP_MAP) {
            ops = AMDGPU_VA_OP_REPLACE;
            g_va439_map_cvt++;
        } else if (ops == AMDGPU_VA_OP_UNMAP || ops == AMDGPU_VA_OP_CLEAR) {
            bo = nullptr, offset = 0, flags = AMDGPU_VM_PAGE_PRT, ops = AMDGPU_VA_OP_REPLACE;
            g_va439_prt_cvt++;
            va448_prt = true;
        }
    }
    const int rc = amdgpu_bo_va_op_raw(dev, bo, offset, size, addr, flags, ops);
    if (va448_lk.owns_lock() && rc == 0 && size != 0) { // exp 0448 (tag va448s): noted, or taken off the note
        if (va448_prt) va448_add_locked(addr, addr + size);
        else va448_cut_locked(addr, addr + size);
        g_va448_n.store(g_va448_prt.size());
    }
''')
rep('''}
inline int va439_bo_free(amdgpu_bo_handle b) {''', '''}
// exp 0448 (tag va448s): the caller holds no kernel call in progress and saw no job of the VM in flight
void va448_sweep(amdgpu_device_handle dev) {
    std::lock_guard<std::mutex> lk(g_va448_mu);
    t_va448_sweeping = true;
    for (const auto &[a, b] : g_va448_prt) fn439_va_op(dev, nullptr, 0, b - a, a, 0, AMDGPU_VA_OP_CLEAR);
    t_va448_sweeping = false;
    g_va448_prt.clear();
    g_va448_n.store(0);
}
inline int va439_bo_free(amdgpu_bo_handle b) {''')
rep('''    SubmitResult r;
    // Experiment 0436 (tag su436): with before_call in async mode the kernel call runs without `mutex` (see direct.hpp).
    const bool split = before_call != nullptr && async_;
''', '''    SubmitResult r;
    if (va448_sweep_on() && g_va448_n.load() != 0) { // exp 0448 (tag va448s): flight_mu, then mutex, as everywhere
        std::unique_lock<std::shared_mutex> fx(impl_->flight_mu, std::try_to_lock);
        if (fx.owns_lock()) {
            std::unique_lock lx(impl_->mutex);
            bc5_va439_coalesce_flush();
            if (!impl_->vd439_any_busy()) va448_sweep(impl_->dev);
        }
    }
    // Experiment 0436 (tag su436): with before_call in async mode the kernel call runs without `mutex` (see direct.hpp).
    const bool split = before_call != nullptr && async_;
''')
open(p, 'wb').write(s.encode('utf-8'))
print('mkva448: direct.cpp', hashlib.md5(s.encode('utf-8')).hexdigest()[:8])
