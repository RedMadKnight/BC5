# BC5 exp 0451 (tag pv451): u76's catcher, backend/direct.cpp (after mkuc451b.py). Read-only.
# usage: python3 -I mkpv451b.py <direct.cpp> <out>
#
# Why (u74a): the first gfx REWIND whose VALID is clear at the submit comes at the ~90 s load in every run; right
# behind it the title holds an INDIRECT_BUFFER CHAIN to address 0, size 0, that it writes later. u74a chained that
# REWIND in place (rn451) and died 4 s later.
# pv451 (BC5_0451_PRE_VALID_WATCH=1, catcher, off in code; normal build only): for each of the first 8 REWINDs rn451
#   chains in place with VALID clear, a thread reads the REWIND and the 6 dwords after it from the title's memory at
#   the submit and every 0.2 ms after it, and prints every change with its time since the submit and the VALID bit,
#   until 5 s after VALID or 30 s at most, then a final line. So the CHAIN's address and size are seen going from 0
#   to what the title writes, and when, relative to VALID. It writes nothing; the GPU's own reads are not seen (the
#   devcoredump's CP_IB1/IB2 and pc451's per-piece marks of the next jobs on the ring say whether the CP got past).
# A GPU marker after the REWIND is not placed: in the native path the CP runs the title's own memory from the REWIND
# on, and a CHAIN does not return, so BC5 has no place after it that the CP reaches without writing into the title's
# memory (not faithful). The next gfx jobs' marks (pc451) and the devcoredump answer the same question.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


sub("inline void note(const std::uint32_t *rw, std::size_t rest, bool nested) {\n",
    r'''inline bool pv_on() { // exp 0451 (tag pv451): see mkpv451b.py
    static const bool b = [] {
        const char *e = std::getenv("BC5_0451_PRE_VALID_WATCH"); const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
        std::fprintf(stderr, "[bc5] exp 0451 (tag pv451): BC5_0451_PRE_VALID_WATCH=%d (1: the first 8 native REWINDs with VALID clear and the 6 dwords after them watched in the title's memory)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
inline std::atomic<int> g_pv_n{0};
// pv451's walk: at VALID, the title's chain behind the REWIND as the CP will fetch it (process_vm_readv, so an unmapped
// page ends that buffer instead of faulting): every RELEASE_MEM (0x49) and WRITE_DATA (0x37) with its destination and
// value, following INDIRECT_BUFFER (0x3f; CHAIN, bit 20 of the size dword, ends the current buffer), depth 4 for
// calls, at most 4096 buffers and 512 printed releases. Packet fields as ml451::scan reads them.
inline void pv_walk(int id, std::uint64_t a, std::size_t n) {
    std::size_t bufs = 0, rels = 0, printed = 0;
    struct Fr { std::uint64_t a; std::size_t n; int depth; };
    std::vector<Fr> st{{a, n, 0}};
    while (!st.empty() && bufs < 4096) {
        Fr f = st.back(); st.pop_back();
        if (f.n == 0 || f.n > (1u << 20)) continue;
        std::vector<std::uint32_t> d(f.n);
        iovec l{d.data(), f.n * 4}, r{reinterpret_cast<void *>(f.a), f.n * 4};
        if (process_vm_readv(getpid(), &l, 1, &r, 1, 0) != static_cast<ssize_t>(f.n * 4)) {
            std::fprintf(stderr, "[bc5] exp 0451 (tag pv451): #%d walk: buffer 0x%llx (%zu dwords) not readable\n", id, static_cast<unsigned long long>(f.a), f.n);
            continue;
        }
        ++bufs;
        for (std::size_t i = 0; i < f.n;) {
            const std::uint32_t h = d[i], type = h >> 30;
            std::size_t len = 1;
            if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
            if (i + len > f.n) break;
            const std::uint32_t op = type == 3 ? (h >> 8) & 0xff : 0x100u;
            auto at = [&](std::size_t lo, std::size_t hi) { return (static_cast<std::uint64_t>(d[i + lo]) & ~3ull) | (static_cast<std::uint64_t>(d[i + hi] & 0xffffu) << 32); };
            if ((op == 0x49 && len >= 8) || (op == 0x37 && len >= 5)) {
                ++rels;
                if (++printed <= 512)
                    std::fprintf(stderr, "[bc5] exp 0451 (tag pv451): #%d walk: %s to 0x%llx value 0x%x at 0x%llx +%zu (depth %d)\n", id, op == 0x49 ? "RELEASE_MEM" : "WRITE_DATA",
                                 static_cast<unsigned long long>(op == 0x49 ? at(3, 4) : at(2, 3)), op == 0x49 ? d[i + 5] : d[i + 4], static_cast<unsigned long long>(f.a), i, f.depth);
            }
            if (op == 0x3f && len >= 4) {
                const std::uint64_t ta = at(1, 2);
                const std::size_t tn = d[i + 3] & 0xfffffu;
                const bool chain = ((d[i + 3] >> 20) & 1u) != 0;
                if (ta != 0 && tn != 0) {
                    if (chain) { st.push_back({ta, tn, f.depth}); break; }
                    if (f.depth < 4) st.push_back({ta, tn, f.depth + 1});
                } else if (chain) {
                    std::fprintf(stderr, "[bc5] exp 0451 (tag pv451): #%d walk: a CHAIN to 0x%llx size %zu at 0x%llx +%zu still unwritten at VALID\n", id,
                                 static_cast<unsigned long long>(ta), tn, static_cast<unsigned long long>(f.a), i);
                    break;
                }
            }
            i += len;
        }
    }
    std::fprintf(stderr, "[bc5] exp 0451 (tag pv451): #%d walk done: %zu buffers, %zu releases (%zu printed)\n", id, bufs, rels, std::min<std::size_t>(printed, 512));
}
inline void pv_watch(const std::uint32_t *rw, std::size_t rest, bool nested) {
#ifndef BC5_LEAN
    const volatile std::uint32_t *p = reinterpret_cast<const volatile std::uint32_t *>(rw);
    if ((p[1] & 0x80000000u) != 0) return; // VALID already set at the submit
    const int id = ++g_pv_n;
    if (id > 8) return;
    std::thread([p, id, nested, rest] {
        pthread_setname_np(pthread_self(), "bc5-pv451");
        using clk = std::chrono::steady_clock;
        const auto t0 = clk::now();
        auto ms = [&] { return std::chrono::duration<double, std::milli>(clk::now() - t0).count(); };
        std::uint32_t w[8], o[8];
        for (int i = 0; i < 8; ++i) w[i] = p[i];
        auto say = [&](const char *what) {
            std::fprintf(stderr, "[bc5] exp 0451 (tag pv451): #%d %sREWIND at %p, %+.3f ms after the submit, %s: VALID %d; words [%08x %08x | %08x %08x %08x %08x | %08x %08x]\n",
                         id, nested ? "nested " : "", const_cast<const void *>(static_cast<const volatile void *>(p)), ms(), what, (w[1] >> 31) & 1,
                         w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7]);
        };
        say("at the submit");
        double valid_ms = -1;
        int changes = 0;
        while (ms() < 30000.0 && (valid_ms < 0 || ms() < valid_ms + 5000.0)) {
            std::this_thread::sleep_for(std::chrono::microseconds(200));
            for (int i = 0; i < 8; ++i) o[i] = w[i], w[i] = p[i];
            bool ch = false;
            for (int i = 0; i < 8; ++i) ch |= o[i] != w[i];
            if (!ch) continue;
            const bool now_valid = valid_ms < 0 && (w[1] & 0x80000000u) != 0;
            if (now_valid) valid_ms = ms();
            if (++changes <= 64 || now_valid) say(now_valid ? "VALID now set" : "changed");
            if (now_valid) pv_walk(id, reinterpret_cast<std::uint64_t>(p), rest);
        }
        say(valid_ms < 0 ? "end of the watch, VALID never seen" : "end of the watch");
    }).detach();
#else
    (void)rw, (void)rest, (void)nested;
#endif
}
inline void note(const std::uint32_t *rw, std::size_t rest, bool nested) {
    if (pv_on()) pv_watch(rw, rest, nested); // exp 0451 (tag pv451)
''')

open(out, "wb").write(t.encode("utf-8"))
print("pv451b: the first native REWINDs with VALID clear watched in the title's memory (BC5_0451_PRE_VALID_WATCH)")
