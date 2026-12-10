# BC5 exp 0451 (u83, tag ck451): direct.cpp after mkpw451b.py. Normal and lean.
# usage: python3 -I mkck451b.py <direct.cpp after mkpw451b.py> <out>
#
# The NOP of an INDIRECT_BUFFER target that the submit did not collect (direct.cpp, "an unmapped or over-deep target:
# never let the CP follow it"; ADR 0005 amendment (xv) of 2026-09-30: every IB target is copied, filtered and reached
# through a rewritten address "so no packet the CP executes escapes the filter"; an unmapped or over-deep target is
# NOP-ed). Collection is bc5/ib_chain.hpp collect() at the submit, its limits:
#   - kMaxCallDepth 3 (ib_chain.hpp:27) and kMaxCallPieces 64 (:28): calls only (the pre-0439 loop's limits);
#   - kMaxChainPieces 4096 (:29): chains; reaching it refuses the whole submit (-EINVAL), it never NOPs;
#   - a cycle refuses the whole submit too;
#   - targets_of (ib_chain.hpp:84) skips a zero address or size and a target `mapped` refuses;
#   - a target is matched again in the found loop by (address, size): a packet BC5's walk did not see is not found.
# ck451 classifies each NOP (logged with BC5_0451_CP_WHERE=1 or BC5_0451_CHAIN_KEEP=1), with running totals:
#   Z zero address or size; U the GPU-mapped ranges refuse it now; D a call below the depth limit; C a call past the
#   64-piece cap; S the same address collected with another size; L not among the targets BC5's walk saw (written after
#   the walk: in u77a, u79d, u80b and u82b exp 0439's c105 check saw the same dcb's walk grow within one submit, e.g.
#   43 -> 133 pieces, just before each such NOP).
# BC5_0451_CHAIN_KEEP=1 (fix candidate, off in code; lean too): a CHAIN (size bit 20) whose target the GPU-mapped
#   ranges accept is not NOP-ed: the packet stays as the title wrote it and the CP follows the title's own memory, as the
#   console's CP does. No size bound applies (nothing is copied). What it gives up: the target and every chain after it
#   run unfiltered (policy drops, RELEASE_MEM INT_SEL rewrites, rc451 hooks, flat-aperture rewrites and BC5's marks do not
#   apply to them), the case ADR 0005 (xv) was written against; exp 0451's in-place pieces already run that way.
#   Calls and unmapped targets are NOP-ed as before.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once (%d): %s" % (t.count(old), old[:90])
    t = t.replace(old, new)


CK = r"""} // namespace if451
// exp 0451 (u83, tag ck451): see mkck451b.py
namespace ck451 {
inline bool keep_on() {
    static const bool b = [] {
        const char *e = std::getenv("BC5_0451_CHAIN_KEEP");
        const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (u83, tag ck451): BC5_0451_CHAIN_KEEP=1 (a chain BC5 did not collect whose target is GPU-mapped is kept: the CP follows the title's memory)\n");
        return v;
    }();
    return b;
}
inline bool log_on() {
    static const bool b = [] {
        const char *e = std::getenv("BC5_0451_CP_WHERE");
        return keep_on() || (e != nullptr && e[0] == '1' && e[1] == 0);
    }();
    return b;
}
inline std::atomic<std::uint64_t> g_n[7] = {}; // Z U D C S L, then kept
inline const char *kWhy[6] = {"Z: a zero address or size", "U: the GPU-mapped ranges refuse it", "D: a call at the call depth limit (3)", "C: a call past the call cap (64 pieces)",
                              "S: the same address collected with another size", "L: not among the targets BC5's walk saw (written after the walk)"};
template <class P>
inline int why(std::uint64_t a, std::size_t n, bool chain, bool gm, int depth, const std::vector<P> &pieces) {
    if (a == 0 || n == 0) return 0;
    if (!gm) return 1;
    if (!chain && depth >= ib_chain::kMaxCallDepth) return 2;
    if (!chain && pieces.size() >= ib_chain::kMaxCallPieces) return 3;
    for (const P &q : pieces) if (reinterpret_cast<std::uint64_t>(q.src) == a) return 4;
    return 5;
}
inline void note(int w, bool kept, std::uint64_t a, std::size_t n, bool chain, int depth, std::size_t k, std::size_t np, std::size_t at, std::size_t root_n) {
    const std::uint64_t c = ++g_n[w];
    if (kept) ++g_n[6];
    const std::uint64_t all = g_n[0] + g_n[1] + g_n[2] + g_n[3] + g_n[4] + g_n[5];
    if (all > 64 && (all & (all - 1)) != 0) return;
    std::fprintf(stderr, "[bc5] exp 0451 (u83, tag ck451): %s #%llu (%s): %s to 0x%llx, %zu dwords, at piece %zu of %zu (depth %d) dword %zu, root %zu dwords; totals Z %llu U %llu D %llu C %llu S %llu L %llu, kept %llu\n",
                 kept ? "KEPT" : "NOP-ed", static_cast<unsigned long long>(c), kWhy[w], chain ? "chain" : "call", static_cast<unsigned long long>(a), n, k, np, depth, at, root_n,
                 static_cast<unsigned long long>(g_n[0].load()), static_cast<unsigned long long>(g_n[1].load()), static_cast<unsigned long long>(g_n[2].load()),
                 static_cast<unsigned long long>(g_n[3].load()), static_cast<unsigned long long>(g_n[4].load()), static_cast<unsigned long long>(g_n[5].load()),
                 static_cast<unsigned long long>(g_n[6].load()));
}
} // namespace ck451
"""
sub("} // namespace if451\n", CK)

sub("                if (!found) { // an unmapped or over-deep target: never let the CP follow it\n",
    "                if (!found && ck451::log_on()) { // exp 0451 (u83, tag ck451): which reason, and BC5_0451_CHAIN_KEEP\n"
    "                    const bool ch = ib_chain::is_chain(d[i + 3]), gm = a != 0 && n != 0 && (opt.mapped ? opt.mapped(a, n * 4) : true);\n"
    "                    const int w = ck451::why(a, n, ch, gm, pc.depth, pieces);\n"
    "                    const bool keep = ck451::keep_on() && ch && gm;\n"
    "                    ck451::note(w, keep, a, n, ch, pc.depth, k, pieces.size(), i, ib.size());\n"
    "                    if (keep) found = true; // the packet stays as the title wrote it\n"
    "                }\n"
    "                if (!found) { // an unmapped or over-deep target: never let the CP follow it\n")

open(out, "wb").write(t.encode("utf-8"))
print("ck451b: each NOP-ed IB's reason with totals; BC5_0451_CHAIN_KEEP keeps a GPU-mapped chain BC5 did not collect")
