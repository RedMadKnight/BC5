# BC5 exp 0451 (tags if451, ic451): u29o's backend part, after mkgr451b.py (direct.cpp, normal and lean).
# usage: python3 -I mkif451b.py <direct.cpp after mkgr451b.py> <out>
#
# Every F956 hang run since u20b (u20b, u23b, u26a, u27a, u29c, u29e, u29g, u29j, u29n) logged one submit of 337
# dwords with one INDIRECT_BUFFER chain NOP-ed by submit_impl ("target unmapped, too deep or over the cap", exp 0439's
# ib439 line); the runs without that hang did not. A chain replaces the rest of its buffer, so a NOP-ed chain drops the
# rest of the frame. With IB_CHAIN on, a chain has no depth limit and a cap of 4096, so the only way a chain target is
# missing from the pieces is that ib_chain::targets_of skipped it: opt.mapped refused its range (or its address or size
# is 0). The PS5 runs that buffer.
#
# ic451 (BC5_0451_IB_CUT_LOG=1, default off): every NOP-ed INDIRECT_BUFFER is logged with its piece, opcode (0x3f, or
# 0x33 the CE's INDIRECT_BUFFER_CNST), chain or call, target, size, whether the GPU-mapped ranges hold it and whether
# the host can read it.
# if451 (BC5_0451_IB_FOLLOW=1, default off): an IB target the GPU-mapped ranges refuse but the host can read (first and
# last dword) is collected like any other piece. Pieces are copied into the job's slot, so the CP reads the copy, not
# the guest's address; the packets inside it go through the same filter as every piece. Applied to a submit's
# collection and to rc451's continuation tails.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


HELP = r"""// exp 0451 (tags if451, ic451): see mkif451b.py
namespace if451 {
inline bool env1(const char *name) {
    const char *e = std::getenv(name);
    return e != nullptr && e[0] == '1' && e[1] == 0;
}
inline bool follow_on() {
    static const bool b = [] {
        const bool v = env1("BC5_0451_IB_FOLLOW");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag if451): BC5_0451_IB_FOLLOW=1 (an IB target outside the GPU-mapped ranges that the host can read is copied as a piece, not NOP-ed)\n");
        return v;
    }();
    return b;
}
inline bool log_on() {
    static const bool b = [] {
        const bool v = env1("BC5_0451_IB_CUT_LOG");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag ic451): BC5_0451_IB_CUT_LOG=1 (every NOP-ed INDIRECT_BUFFER: its target and why)\n");
        return v;
    }();
    return b;
}
inline bool readable(std::uint64_t a, std::uint64_t bytes) { // the first and the last dword
    if (a == 0 || bytes < 4 || bytes > (64ull << 20)) return false;
    std::uint32_t w[2] = {};
    iovec l0{&w[0], 4}, r0{reinterpret_cast<void *>(a), 4}, l1{&w[1], 4}, r1{reinterpret_cast<void *>(a + bytes - 4), 4};
    return process_vm_readv(getpid(), &l0, 1, &r0, 1, 0) == 4 && process_vm_readv(getpid(), &l1, 1, &r1, 1, 0) == 4;
}
inline std::atomic<std::uint64_t> g_followed{0};
inline std::function<bool(std::uint64_t, std::uint64_t)> mapped_or_readable(const std::function<bool(std::uint64_t, std::uint64_t)> &m) {
    if (!follow_on()) return m;
    return [m](std::uint64_t a, std::uint64_t bytes) {
        if (!m || m(a, bytes)) return true;
        if (!readable(a, bytes)) return false;
        const std::uint64_t k = ++g_followed;
        if (k <= 16 || (k & (k - 1)) == 0)
            std::fprintf(stderr, "[bc5] exp 0451 (tag if451): IB target 0x%llx (%llu dwords) outside the GPU-mapped ranges, readable by the host: copied as a piece (#%llu)\n",
                         static_cast<unsigned long long>(a), static_cast<unsigned long long>(bytes / 4), static_cast<unsigned long long>(k));
        return true;
    };
}
} // namespace if451
"""
sub("namespace rc451 {\ninline bool on() {", HELP + "namespace rc451 {\ninline bool on() {")
sub("ib_chain::collect(ib.data(), ib.size(), opt.mapped, true);", "ib_chain::collect(ib.data(), ib.size(), if451::mapped_or_readable(opt.mapped), true); // exp 0451 (tag if451)")
sub("ib_chain::collect(tail, rec.tail_n, opt.mapped, true);", "ib_chain::collect(tail, rec.tail_n, if451::mapped_or_readable(opt.mapped), true); // exp 0451 (tag if451)")
sub("""                if (!found) { // an unmapped or over-deep target: never let the CP follow it
                    ib_cut++;
""", """                if (!found) { // an unmapped or over-deep target: never let the CP follow it
                    if (if451::log_on()) { // exp 0451 (tag ic451)
                        static std::atomic<std::uint64_t> n_ic{0};
                        const std::uint64_t c = ++n_ic;
                        const bool gm = opt.mapped ? opt.mapped(a, n * 4) : true, hr = if451::readable(a, n * 4);
                        std::fprintf(stderr, "[bc5] exp 0451 (tag ic451): NOP-ed #%llu: piece %zu of %zu (depth %d, guest %p, %zu dw) dword %zu: %s %s to 0x%llx, %zu dwords (size dword 0x%08x); GPU-mapped %s, host-readable %s; %s\\n",
                                     static_cast<unsigned long long>(c), k, pieces.size(), pc.depth, static_cast<const void *>(pc.src), pc.n, i,
                                     op == 0x33 ? "INDIRECT_BUFFER_CNST (CE)" : "INDIRECT_BUFFER", ib_chain::is_chain(d[i + 3]) ? "chain" : "call",
                                     static_cast<unsigned long long>(a), n, d[i + 3], gm ? "yes" : "NO", hr ? "yes" : "NO",
                                     a == 0 || n == 0 ? "a zero address or size" : !gm ? "the GPU-mapped ranges refuse it" : "mapped: a depth or cap limit, or not collected");
                    }
                    ib_cut++;
""")
open(out, "wb").write(t.encode("utf-8"))
print("if451b/ic451b: NOP-ed IB catcher (BC5_0451_IB_CUT_LOG=1); host-readable IB targets copied (BC5_0451_IB_FOLLOW=1)")
