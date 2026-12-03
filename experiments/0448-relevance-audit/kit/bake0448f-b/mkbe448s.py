#!/usr/bin/env python3
# bake 0448f kitRs, the backend part (tag vc448), on kitRo's direct.cpp 73fa94dc: a catcher for the VA operations that can
# hold every later submit of the VM behind a page-table clear (exp 0443 sections 33.1 and 33.11, F918 (3)). kitRr's
# records (20261203-182835, -183100, -183334): the first title's acb was given a kernel seq but never reached its
# hardware queue (amdgpu_fence_info signaled == emitted on both compute rings, their HQDs empty), and the later compute
# jobs on the other ring were held too: a hold for the whole VM, not one job's dependency. An UNMAP, a CLEAR, or a
# REPLACE that the kernel cannot treat as covered puts the old mapping on vm->freed; amdgpu_vm_clear_freed then syncs
# to every in-flight job of the VM, and the CS and page-table jobs after it queue behind that clear. With the GFX job
# waiting on the GPU for a compute job that is itself queued behind the clear, nothing moves.
# With BC5_0448_VA_CATCH=1 (std::getenv; off unless "1": a diagnostic, and the backend archive is shared by the normal
# and the lean build) each VA op the backend sends while a job of the device is in flight (the same busy test as
# va439's log) gives one stderr line: the op as the kernel got it (after VA_DEFER's conversion), its range, the BO and
# flags, rc, the calling line in direct.cpp and the thread. UNMAP and CLEAR: the first 16 per calling line, then at
# powers of two. REPLACE: the first 4 per calling line, then at powers of two (mode 4 makes thousands; most are
# covered). One summary line every 10 s with the counts by op, busy and not. The same test as BC5_0439_VA_LOG,
# without the file. Not covered here: a BO freed with mappings still on it (its mappings go to vm->freed too); the
# backend unmaps before it frees, and those unmaps are caught.
#   mkbe448s.py <direct.cpp 73fa94dc> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '73fa94dc', 'not kitRo direct.cpp 73fa94dc'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''int fn439_va_op(amdgpu_device_handle dev, amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t addr, std::uint64_t flags, std::uint32_t ops) {
''', r'''// exp 0448 (tag vc448): see mkbe448s.py. BC5_0448_VA_CATCH=1 (std::getenv; off unless "1").
bool vc448_on() {
    static const bool v = [] {
        const char *e = std::getenv("BC5_0448_VA_CATCH");
        const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
        if (b) std::fprintf(stderr, "bc5-direct: exp 0448 (tag vc448): BC5_0448_VA_CATCH=1: every VA op sent while a job is in flight is reported\n");
        return b;
    }();
    return v;
}
void vc448_note(amdgpu_bo_handle bo, std::uint64_t size, std::uint64_t addr, std::uint64_t flags, std::uint32_t ops, int rc) {
    if (!vc448_on()) return;
    const bool busy = g_va439_busy_fn != nullptr && g_va439_busy_fn(g_va439_busy_ctx);
    static std::mutex                      mu;
    static std::map<std::uint64_t, std::uint64_t> per; // (ops << 32 | line) -> busy ops so far
    static std::uint64_t                   n[5][2] = {};
    static std::uint64_t                   last_ns = 0;
    const std::uint32_t                    o = ops <= 4 ? ops : 0;
    static const char *const               names[] = {"?", "MAP", "UNMAP", "CLEAR", "REPLACE"};
    std::lock_guard<std::mutex>            lk(mu);
    n[o][busy ? 1 : 0]++;
    const std::uint64_t now = fn439_now();
    if (busy && o >= 2) {
        const std::uint64_t k = ++per[(static_cast<std::uint64_t>(o) << 32u) | static_cast<std::uint32_t>(g_va439_line)];
        const std::uint64_t first = o == 4 ? 4 : 16;
        if (k <= first || (k & (k - 1)) == 0) {
            char tn[32] = "?";
            pthread_getname_np(pthread_self(), tn, sizeof(tn));
            std::fprintf(stderr, "bc5-direct: exp 0448 (tag vc448): %llu.%06llu %s WHILE A JOB IS IN FLIGHT: va 0x%llx size 0x%llx bo %p flags 0x%llx rc %d, direct.cpp line %d, thread %s (%llu such from this line)\n",
                         static_cast<unsigned long long>(now / 1000000000ull), static_cast<unsigned long long>((now % 1000000000ull) / 1000ull), names[o], static_cast<unsigned long long>(addr),
                         static_cast<unsigned long long>(size), static_cast<const void *>(bo), static_cast<unsigned long long>(flags), rc, g_va439_line, tn, static_cast<unsigned long long>(k));
        }
    }
    if (now - last_ns >= 10'000'000'000ull) {
        last_ns = now;
        std::fprintf(stderr, "bc5-direct: exp 0448 (tag vc448): VA ops so far (busy/idle): MAP %llu/%llu UNMAP %llu/%llu CLEAR %llu/%llu REPLACE %llu/%llu\n", static_cast<unsigned long long>(n[1][1]),
                     static_cast<unsigned long long>(n[1][0]), static_cast<unsigned long long>(n[2][1]), static_cast<unsigned long long>(n[2][0]), static_cast<unsigned long long>(n[3][1]),
                     static_cast<unsigned long long>(n[3][0]), static_cast<unsigned long long>(n[4][1]), static_cast<unsigned long long>(n[4][0]));
    }
}
int fn439_va_op(amdgpu_device_handle dev, amdgpu_bo_handle bo, std::uint64_t offset, std::uint64_t size, std::uint64_t addr, std::uint64_t flags, std::uint32_t ops) {
''')
rep('''    va439_log(bo, offset, size, addr, flags, ops, rc); // exp 0439 (tag va439l)
''', '''    va439_log(bo, offset, size, addr, flags, ops, rc); // exp 0439 (tag va439l)
    vc448_note(bo, size, addr, flags, ops, rc);         // exp 0448 (tag vc448)
''')
if '#include <pthread.h>' not in s:
    rep('#include <map> // exp 0448 (tag va448s)\n', '#include <map> // exp 0448 (tag va448s)\n#include <pthread.h> // exp 0448 (tag vc448)\n')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
