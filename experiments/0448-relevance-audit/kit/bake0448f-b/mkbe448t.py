#!/usr/bin/env python3
# bake 0448f kitRt, the backend part (tag nr448), on kitRs's direct.cpp cc82c9ba: a REPLACE or MAP that would write the
# same page-table entries the kernel already holds is not sent.
# The cause, from the VA_LOG run (record 20261203-190249, va-v1.log): the first title's hang. Replayed over the whole
# log, 48 of the 415 VA ops cut an existing mapping, and every one of them is a REPLACE from va_map's "a map over kept
# unmaps" path (direct.cpp line 426 in kitRo's numbering) with the same BO, the same BO offset for the VA and the same
# flags as the mapping it cuts: it rewrites the same PTEs, piece by piece (the heap's "tail" mapping re-cut at each
# view import). The last four came while a job was in flight, 1400.7195 to 1400.7886, right after the hung dcb's submit;
# then nothing more was submitted that ran. At bc5_vm_nohole=3 a REPLACE that cuts an old mapping takes the kernel's
# stock path (exp 0443 section 33.31, the counter bc5_vm_nohole_remainder): amdgpu_vm_clear_freed syncs to every
# in-flight job of the VM, the CS and page-table jobs after it queue behind it (section 33.1), and the dcb waits on the
# GPU for an acb that is queued behind that clear.
# The fix: the backend keeps the kernel's mappings as it set them (each VA op that returned 0: start, end, BO, BO offset
# minus VA, flags; PRT pages as BO 0; a BO's entries dropped when it is freed). A MAP or REPLACE whose whole range is
# already mapped by that BO at the same offset and flags is answered 0 without the ioctl: the kernel's PTEs are already
# the ones it asks for. Only with BC5_0439_VA_DEFER=4 (no exact-start UNMAP is ever sent then, so a longer kernel
# mapping than BC5 asked for can never make a later unmap miss), and under word BC5_0448_VA_SAME (std::getenv; on
# unless "0"). With vc448's word on, one stderr line at powers of two counts the ops not sent, busy and idle.
#   mkbe448t.py <direct.cpp cc82c9ba> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'cc82c9ba', 'not kitRs direct.cpp cc82c9ba'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''int fn439_va_op(amdgpu_device_handle dev, amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t addr, std::uint64_t flags, std::uint32_t ops) {
''', r'''// exp 0448 (tag nr448): see mkbe448t.py. BC5_0448_VA_SAME (std::getenv; on unless "0"), only with BC5_0439_VA_DEFER=4.
bool nr448_on() {
    static const bool v = [] {
        const char *e = std::getenv("BC5_0448_VA_SAME");
        const bool  b = va439_env_mode() == 4 && !(e != nullptr && e[0] == '0' && e[1] == 0);
        std::fprintf(stderr, "bc5-direct: exp 0448 (tag nr448): BC5_0448_VA_SAME %s\n", b ? "on: a MAP or REPLACE that rewrites the kernel's own PTEs is not sent" : "off");
        return b;
    }();
    return v;
}
struct Nr448M {
    std::uint64_t end = 0;
    const void   *bo = nullptr; // nullptr: PRT pages
    std::uint64_t delta = 0;    // BO offset minus VA (mod 2^64)
    std::uint64_t flags = 0;
};
std::mutex                        g_nr448_mu; // taken after g_va448_mu, never before it
std::map<std::uint64_t, Nr448M>   g_nr448_m;  // under g_nr448_mu: the kernel's mappings as BC5 set them, by start
std::atomic<std::uint64_t>        g_nr448_skip[2] = {}; // ops not sent: idle, busy
void nr448_cut_locked(std::uint64_t a, std::uint64_t b) {
    auto it = g_nr448_m.upper_bound(a);
    if (it != g_nr448_m.begin() && std::prev(it)->second.end > a) --it;
    while (it != g_nr448_m.end() && it->first < b) {
        const std::uint64_t s0 = it->first;
        const Nr448M        m  = it->second;
        it = g_nr448_m.erase(it);
        if (s0 < a) g_nr448_m.emplace(s0, Nr448M {a, m.bo, m.delta, m.flags});
        if (m.end > b) {
            g_nr448_m.emplace(b, Nr448M {m.end, m.bo, m.delta, m.flags});
            break;
        }
    }
}
bool nr448_same_locked(const void *bo, std::uint64_t offset, std::uint64_t size, std::uint64_t addr, std::uint64_t flags) {
    const std::uint64_t b = addr + size, delta = offset - addr;
    auto                it = g_nr448_m.upper_bound(addr);
    if (it == g_nr448_m.begin()) return false;
    --it;
    std::uint64_t at = addr;
    while (at < b) {
        if (it == g_nr448_m.end() || it->first > at || it->second.end <= at) return false; // a hole
        const Nr448M &m = it->second;
        if (m.bo != bo || m.delta != delta || m.flags != flags) return false;
        at = m.end;
        ++it;
    }
    return true;
}
void nr448_forget(const void *bo) { // a freed BO: the kernel dropped its mappings
    if (!nr448_on() || bo == nullptr) return;
    std::lock_guard<std::mutex> lk(g_nr448_mu);
    for (auto it = g_nr448_m.begin(); it != g_nr448_m.end();)
        it = it->second.bo == bo ? g_nr448_m.erase(it) : std::next(it);
}
int fn439_va_op(amdgpu_device_handle dev, amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t addr, std::uint64_t flags, std::uint32_t ops) {
''')
rep('''    const int rc = amdgpu_bo_va_op_raw(dev, bo, offset, size, addr, flags, ops);
    if (va448_lk.owns_lock() && rc == 0 && size != 0) { // exp 0448 (tag va448s): noted, or taken off the note
''', '''    std::unique_lock<std::mutex> nr448_lk; // exp 0448 (tag nr448): the check, the ioctl and the note as one step
    if (nr448_on()) {
        nr448_lk = std::unique_lock<std::mutex>(g_nr448_mu);
        if (bo != nullptr && (ops == AMDGPU_VA_OP_MAP || ops == AMDGPU_VA_OP_REPLACE) && size != 0 && nr448_same_locked(bo, offset, size, addr, flags)) {
            const bool          busy = g_va439_busy_fn != nullptr && g_va439_busy_fn(g_va439_busy_ctx);
            const std::uint64_t k    = ++g_nr448_skip[busy ? 1 : 0];
            if (vc448_on() && (k & (k - 1)) == 0)
                std::fprintf(stderr, "bc5-direct: exp 0448 (tag nr448): %s not sent, the kernel's PTEs are already these: va 0x%llx size 0x%llx, direct.cpp line %d; not sent so far %llu with a job in flight, %llu idle\\n",
                             ops == AMDGPU_VA_OP_MAP ? "MAP" : "REPLACE", static_cast<unsigned long long>(addr), static_cast<unsigned long long>(size), g_va439_line,
                             static_cast<unsigned long long>(g_nr448_skip[1].load()), static_cast<unsigned long long>(g_nr448_skip[0].load()));
            return 0;
        }
    }
    const int rc = amdgpu_bo_va_op_raw(dev, bo, offset, size, addr, flags, ops);
    if (nr448_lk.owns_lock() && rc == 0 && size != 0) { // exp 0448 (tag nr448): the kernel's mappings after this op
        nr448_cut_locked(addr, addr + size);
        if (ops == AMDGPU_VA_OP_MAP || ops == AMDGPU_VA_OP_REPLACE) g_nr448_m.emplace(addr, Nr448M {addr + size, bo, offset - addr, flags});
    }
    if (nr448_lk.owns_lock()) nr448_lk.unlock();
    if (va448_lk.owns_lock() && rc == 0 && size != 0) { // exp 0448 (tag va448s): noted, or taken off the note
''')
rep('''inline int va439_bo_free(amdgpu_bo_handle b) { // tag va439c: a pending op that names or covers this BO goes out first
    bc5_va439_coalesce_flush();
''', '''inline int va439_bo_free(amdgpu_bo_handle b) { // tag va439c: a pending op that names or covers this BO goes out first
    bc5_va439_coalesce_flush();
    nr448_forget(b); // exp 0448 (tag nr448)
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
