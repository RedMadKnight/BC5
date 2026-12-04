#!/usr/bin/env python3
# bake 0448f kitS9 (exp 0450; tags gp450, cw450, ex448h), on the kitS8 unit 0f294bee (mkr450h.py). Three changes, each
# with its own word, on unless "0".
#
# A. BC5_0448_GATE_PINNED (tag gp450; lean too). Record 20261204-171618 (first title, normal, kitS8): the game thread
#    sat 10.2 s inside one kernel CS until the ring reset; the head acb waited on a label that CS's dcb writes. The
#    run's only userptr BO was the submit gate's page (F951: g_sg448_gate, a static array in the emulator's .bss,
#    mapped with map_userptr). Every submission lists every userptr BO. amdgpu's userptr notifier
#    (amdgpu_hmm_invalidate_gfx, read in OGC v7.3.5-ogc3 and mainline) waits with no bound for every fence on the BO,
#    and a CS that lists it sleeps in mmu_interval_read_begin while that invalidation runs. At the memory wall, reclaim
#    or migration of the gate page closes the cycle: notifier -> acb -> label -> the blocked CS -> notifier.
#    The gate becomes one page of a sealed memfd, imported through udmabuf (Device::import_memfd, ADR 0006, the path
#    of all direct memory) and mapped at its CPU address (map_shared, the same R/W/X VA flags as map_userptr).
#    udmabuf pins the memfd's folios for the dma-buf's lifetime (memfd_pin_folios). amdgpu registers an MMU notifier
#    only in its userptr ioctl, so the page has no notifier and cannot be reclaimed. g_sg448_gate becomes a pointer,
#    whose default is the old .bss array: if the import fails, the gate is the userptr page as before. The gate's
#    packets and CPU stores are unchanged except for the page's address.
#
# B. BC5_0448_CS_WCHAN (tag cw450; normal only, compiled out of lean). While a thread is inside the backend's kernel
#    call for over 500 ms, a watcher journals that thread's /proc/self/task/<tid>/wchan every 100 ms. This says where
#    the kernel holds it (a notifier wait, TTM eviction, ...). The window is from before_call (su436) or the submit's
#    start, to the submit's return.
#
# C. BC5_0448_EXIT_QUEUED_DRAIN (tag ex448h; lean too). Run zs-NW1-172254 (second title, kitS8): bc5-ring's ex448f
#    pass sent a queued acb 8 ms after the exit drain had found every job done. That acb waited on a label the
#    title's next dcb would write, and comp_1.1.0 timed out 10 s later (F950's remainder). The drain now ends only
#    after bc5-ring has made two full passes since the last live job. Anything bc5-ring takes after the flag is then
#    in the job table before the drain ends, and the teardown (ex448c) releases its head as before. If bc5-ring makes
#    no pass within the kernel's lockup bound (ex448b's), the drain ends as before: a stuck thread, not a fix.
#   mkr450i.py <unit 0f294bee> <out>
import hashlib, re, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '0f294bee', 'not the kitS8 unit 0f294bee (mkr450h.py)'
s = raw.decode('utf-8', 'surrogateescape')
assert 'tag gp450' not in s and 'tag cw450' not in s and 'tag ex448h' not in s


def T(x):  # leading groups of four spaces -> tabs, line by line
    return re.sub(r'(?m)^((?:    )+)', lambda m: '\t' * (len(m.group(1)) // 4), x)


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:80], s.count(a))
    s = s.replace(a, b)


# ---- A: the gate as a pinned memfd page
rep('alignas(4096) static volatile uint64_t g_sg448_gate[512] = {};          // exp 0448 (tag sg448): the submit gate, one word per chain slot\n',
    'alignas(4096) static volatile uint64_t g_sg448_gate_bss[512] = {};      // exp 0448 (tag sg448): the submit gate, one word per chain slot; exp 0450 (tag gp450): the fallback page\n'
    'static volatile uint64_t* g_sg448_gate = g_sg448_gate_bss;              // exp 0450 (tag gp450): the gate in use (a pinned memfd page with BC5_0448_GATE_PINNED)\n')

rep(T('        const bool ok = g_dev->map_userptr(reinterpret_cast<uint64_t>(&g_sg448_gate[0]), sizeof(g_sg448_gate));\n'
      '        g_sg448_mapped.store(ok);\n'
      '        std::fprintf(stderr, "[bc5] exp 0448 (tag sg448): the submit gate at %p mapped for the GPU: %s\\n", static_cast<const void*>(const_cast<const uint64_t*>(&g_sg448_gate[0])), ok ? "yes" : "NO (no gate)");\n'),
    T('        bool        ok   = false; // exp 0450 (tag gp450): see mkr450i.py\n'
      '        const char* kind = "a userptr page";\n'
      '        const char* gpe  = std::getenv("BC5_0448_GATE_PINNED");\n'
      '        const bool  gpon = !(gpe != nullptr && gpe[0] == \'0\' && gpe[1] == 0);\n'
      '        std::fprintf(stderr, "[bc5] exp 0450 (tag gp450): BC5_0448_GATE_PINNED=%d (%s)\\n", gpon ? 1 : 0,\n'
      '                     gpon ? "the submit gate is a pinned memfd page imported as a dma-buf, no userptr BO" : "off");\n'
      '        if (gpon) {\n'
      '            const int fd = memfd_create("bc5-sg448-gate", MFD_CLOEXEC | MFD_ALLOW_SEALING);\n'
      '            void*     p  = MAP_FAILED;\n'
      '            if (fd >= 0 && ftruncate(fd, 4096) == 0 && fcntl(fd, F_ADD_SEALS, F_SEAL_SHRINK) == 0) p = mmap(nullptr, 4096, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);\n'
      '            if (p != MAP_FAILED) {\n'
      '                const uint32_t id = g_dev->import_memfd(fd, 0, 4096);\n'
      '                if (id != 0 && g_dev->map_shared(id, 0, 4096, reinterpret_cast<uint64_t>(p))) {\n'
      '                    g_sg448_gate = static_cast<volatile uint64_t*>(p); // zero-filled, as the .bss page; the memfd stays open with the mapping\n'
      '                    ok           = true;\n'
      '                    kind         = "a pinned memfd page";\n'
      '                } else {\n'
      '                    if (id != 0) g_dev->free_shared(id);\n'
      '                    munmap(p, 4096);\n'
      '                }\n'
      '            }\n'
      '            if (!ok && fd >= 0) close(fd);\n'
      '        }\n'
      '        if (!ok) ok = g_dev->map_userptr(reinterpret_cast<uint64_t>(&g_sg448_gate[0]), sizeof(g_sg448_gate_bss));\n'
      '        g_sg448_mapped.store(ok);\n'
      '        std::fprintf(stderr, "[bc5] exp 0448 (tag sg448): the submit gate at %p mapped for the GPU: %s (%s)\\n", static_cast<const void*>(const_cast<const uint64_t*>(&g_sg448_gate[0])), ok ? "yes" : "NO (no gate)",\n'
      '                     ok ? kind : "-");\n'))

# ---- B: the catcher
CW = T('''// exp 0450 (tag cw450): see mkr450i.py. BC5_0448_CS_WCHAN (on unless "0"; normal only, compiled out of lean).
namespace csw450 {
#ifndef BC5_LEAN
static bool on() {
    static const bool v = [] {
        const char* e = std::getenv("BC5_0448_CS_WCHAN");
        const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
        std::fprintf(stderr, "[bc5] exp 0450 (tag cw450): BC5_0448_CS_WCHAN=%d (%s)\\n", b ? 1 : 0,
                     b ? "a thread inside the kernel submit for over 500 ms has its wchan journaled every 100 ms" : "off");
        return b;
    }();
    return v;
}
struct Slot {
    std::atomic<long>     tid {0};
    std::atomic<uint64_t> t0 {0}; // SoftCp::now_ns() at the call's start, 0 = not inside
};
constexpr int                kSlots = 64;
static Slot                  g_slot[kSlots];
static std::atomic<int>      g_next {0};
static thread_local int      t_slot = -1;
static std::atomic<uint64_t> g_lines {0};
static void read_line(const char* path, char* out, size_t cap) {
    std::snprintf(out, cap, "?");
    if (FILE* f = std::fopen(path, "r"); f != nullptr) {
        if (std::fgets(out, static_cast<int>(cap), f) == nullptr) std::snprintf(out, cap, "?");
        std::fclose(f);
    }
    for (size_t i = 0; i < cap && out[i] != 0; i++)
        if (out[i] == '\\n') out[i] = 0;
}
static void watch() {
    pthread_setname_np(pthread_self(), "bc5-cs-wchan");
    for (;;) {
        std::this_thread::sleep_for(std::chrono::milliseconds(100));
        const uint64_t now = SoftCp::now_ns();
        const int      n   = std::min(g_next.load(), kSlots);
        for (int i = 0; i < n; i++) {
            const uint64_t t0 = g_slot[i].t0.load();
            if (t0 == 0 || now < t0 || now - t0 < 500'000'000ull) continue;
            const long tid = g_slot[i].tid.load();
            char       path[64], w[96], comm[32];
            std::snprintf(path, sizeof path, "/proc/self/task/%ld/wchan", tid);
            read_line(path, w, sizeof w);
            std::snprintf(path, sizeof path, "/proc/self/task/%ld/comm", tid);
            read_line(path, comm, sizeof comm);
            const uint64_t k = ++g_lines;
            if (k <= 2000 || (k & 0xffu) == 0)
                journal("cw450 (exp 0450): thread %ld (%s) inside the kernel submit for %.1f ms: wchan %s (%" PRIu64 " lines so far)\\n", tid, comm,
                        static_cast<double>(now - t0) / 1e6, w, k);
        }
    }
}
static void begin() { // the calling thread enters the kernel submit
    if (!on()) return;
    if (t_slot < 0) {
        const int i = g_next.fetch_add(1);
        t_slot      = i < kSlots ? i : kSlots;
        if (t_slot < kSlots) g_slot[t_slot].tid.store(static_cast<long>(syscall(SYS_gettid)));
        static std::once_flag once;
        std::call_once(once, [] { std::thread(watch).detach(); });
    }
    if (t_slot < kSlots) g_slot[t_slot].t0.store(SoftCp::now_ns());
}
static void end() { // the submit returned
    if (t_slot >= 0 && t_slot < kSlots) g_slot[t_slot].t0.store(0);
}
#else
static inline void begin() {}
static inline void end() {}
#endif
} // namespace csw450
''')
rep('static uint64_t lw439_wait_ns() {\n', CW + 'static uint64_t lw439_wait_ns() {\n')

rep(T('        const std::function<void()> unlock_dev = [&lock, &let_go] {\n'
      '            lock.unlock();\n'
      '            let_go = true;\n'
      '        };\n'
      '        r = g_dev->submit(std::span<const uint32_t>(sub_ib, sub_n), opt, lw439_wait_ns(), true, qring, unlock_dev); // exp 0439 (tag lw439)\n'),
    T('        const std::function<void()> unlock_dev = [&lock, &let_go] {\n'
      '            lock.unlock();\n'
      '            let_go = true;\n'
      '            csw450::begin(); // exp 0450 (tag cw450): the kernel call starts\n'
      '        };\n'
      '        r = g_dev->submit(std::span<const uint32_t>(sub_ib, sub_n), opt, lw439_wait_ns(), true, qring, unlock_dev); // exp 0439 (tag lw439)\n'
      '        csw450::end(); // exp 0450 (tag cw450)\n'))
rep(T('    } else {\n'
      '        r = g_dev->submit(std::span<const uint32_t>(sub_ib, sub_n), opt, lw439_wait_ns(), true, qring); // exp 0439 (tag lw439)\n'
      '    }\n'),
    T('    } else {\n'
      '        csw450::begin(); // exp 0450 (tag cw450)\n'
      '        r = g_dev->submit(std::span<const uint32_t>(sub_ib, sub_n), opt, lw439_wait_ns(), true, qring); // exp 0439 (tag lw439)\n'
      '        csw450::end();\n'
      '    }\n'))
RS = '\t\tr       = g_dev->submit(std::span<const uint32_t>(sub_ib, sub_n), opt, lw439_wait_ns(), true, qring); // exp 0439 (tag lw439)\n'
rep(RS, '\t\tcsw450::begin(); // exp 0450 (tag cw450)\n' + RS + '\t\tcsw450::end();\n')

# ---- C: the exit drain waits for bc5-ring's passes
rep(T('static bool ex448f_reap_on() {\n'
      '    static const bool v = ex448f_word("BC5_0448_EXIT_REAP");\n'
      '    return v;\n'
      '}\n'),
    T('static bool ex448f_reap_on() {\n'
      '    static const bool v = ex448f_word("BC5_0448_EXIT_REAP");\n'
      '    return v;\n'
      '}\n'
      '// exp 0450 (tag ex448h): see mkr450i.py. BC5_0448_EXIT_QUEUED_DRAIN (lean too; on unless "0").\n'
      'static bool ex448h_on() {\n'
      '    static const bool v = ex448f_word("BC5_0448_EXIT_QUEUED_DRAIN");\n'
      '    return v;\n'
      '}\n'))
rep(T('    std::vector<std::tuple<uint64_t, uint64_t, uint64_t>> rel;\n'),
    T('    std::vector<std::tuple<uint64_t, uint64_t, uint64_t>> rel;\n'
      '    const uint64_t   h_pass0 = g_wf450_pass.load(); // exp 0450 (tag ex448h): bc5-ring\'s passes at the drain\'s start (0: it never ran)\n'
      '    uint64_t         h_pass = h_pass0, h_last_p = h_pass0, h_last_t = SoftCp::now_ns();\n'
      '    [[maybe_unused]] bool h_stalled = false;\n'))
rep(T('        if (live.empty()) break;\n'),
    T('        if (live.empty()) { // exp 0450 (tag ex448h): ends once bc5-ring has made two full passes since the last live job\n'
      '            const uint64_t p = g_wf450_pass.load();\n'
      '            if (!ex448h_on() || h_pass0 == 0 || p - h_pass >= 2) break;\n'
      '            const uint64_t now = SoftCp::now_ns();\n'
      '            if (p != h_last_p) {\n'
      '                h_last_p = p;\n'
      '                h_last_t = now;\n'
      '            } else if (now - h_last_t > lockup) { // no pass within the kernel\'s lockup bound: a stuck bc5-ring, as ex448b\n'
      '                h_stalled = true;\n'
      '                break;\n'
      '            }\n'
      '            std::this_thread::sleep_for(std::chrono::milliseconds(1));\n'
      '            continue;\n'
      '        }\n'
      '        h_pass = g_wf450_pass.load(); // exp 0450 (tag ex448h)\n'))
EQ = '\t             g_ex448f_passed.load(), ex448f_queued_on() ? 1 : 0, g_ex448f_reaped.load(), ex448f_reap_on() ? 1 : 0);\n'
rep(EQ, EQ + '\tstd::fprintf(stderr, "[bc5] exp 0450 (tag ex448h): exit: BC5_0448_EXIT_QUEUED_DRAIN=%d; %" PRIu64 " bc5-ring pass(es) since the drain began%s\\n", ex448h_on() ? 1 : 0,\n'
    '\t             g_wf450_pass.load() - h_pass0, h_stalled ? "; no pass within the lockup bound (a stuck bc5-ring)" : "");\n')

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print(sys.argv[2], hashlib.md5(out).hexdigest()[:8])
