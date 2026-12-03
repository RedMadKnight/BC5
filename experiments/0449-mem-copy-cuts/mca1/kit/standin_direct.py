#!/usr/bin/env python3
# BC5 kit mca1: the stand-in for Device::submit's changed blocks. direct.cpp needs libdrm_amdgpu and never compiles
# on the laptop, so this script cuts the changed regions out of the PATCHED src/direct.cpp, text unchanged, and puts
# them into one function between stand-ins for what surrounds them (the slot, the image, the result). The file it
# writes compiles against the backend's real headers and links with the real policy.cpp and indirect_check.cpp, so
# the filter and the predicates are the real ones.
# Usage: python3 standin_direct.py <patched backend dir> <out.cpp>
# The program it makes feeds random packet streams through the blocks and prints one line:
#   "standin: N jobs, hash <all scratch bytes, executed offsets, draws flags>" and the kit's own summary on stderr.
# Run it with no word, with the words, and with the words plus BC5_MCA_CHECK=1: the three hashes must be equal and the
# summary must say DIFFERENCES 0 (dryrun.sh does that).
import os
import sys

assert len(sys.argv) == 3, 'usage: standin_direct.py <patched backend dir> <out.cpp>'
src = open(os.path.join(sys.argv[1], 'src', 'direct.cpp'), 'rb').read().decode('utf-8')
# Which form is this? The test form has the switch variables; the after-acceptance form (mkmca_final_backend.py, any
# choice of cuts) has none; the original file is taken too, so that its hash is made by the same program.
TEST = 'mca1_sv' in src
F4 = not TEST and 'struct Survey {' in src            # proposal 4 baked
F3 = not TEST and 'const bool main_direct = ' in src  # proposal 3 baked


def cut(a, b, include_b=False):
    assert src.count(a) == 1, 'start %r found %d times' % (a[:60], src.count(a))
    i = src.index(a)
    j = src.index(b, i)
    assert j > i, 'end %r not after its start' % b[:60]
    return src[i:j + (len(b) if include_b else 0)]


ANON_START = '// One walk over a buffer `src` and its filtered copy `out`' if F4 else '// Which type-3 packets of `src` survived the filter into `dst`'
assert src.count(ANON_START) == 1 and src.count('struct Piece {') == 1, 'the helper region or struct Piece is not there once'
ANON = src[src.index(ANON_START):src.index('};\n', src.index('struct Piece {')) + 3]
# Bake 0448f (exp 0439's code merged): the census block that the unit may insert into the main buffer after the filter
# (sr439c), the pieces' state stack (cs439) and the colour-DCC strip (dk439) lie in or next to the cut regions. The
# stand-in then carries the census block's region too, with a stand-in census that sometimes returns a block holding a
# draw, so that a survey that is not dropped after it would answer "no draw" wrongly and change the hash.
NEW = 'bc5_sr439c_block' in src
SC = cut('    static std::atomic<std::uint64_t> sc439_blocks{0}, sc439_dwords{0}, sc439_refused{0};', '    if (dma_idle_ && !comp) {') if NEW else ''
A = cut('    std::vector<std::uint32_t> &main_out = impl_->main_buf; // every dword is written by the filter\n',
        '    r.prep_filter_ms = now_ms() - t_phase;\n', True)
ANY = ('(!impl_->gc_nocopy || mca1_any_checked(mca1_sv, main_out, comp))' if TEST
       else '(!impl_->gc_nocopy || (sv.plain ? sv.any_checked : indirect_check::any_checked(main_out, comp)))' if F4
       else '(!impl_->gc_nocopy || indirect_check::any_checked(main_out, comp))')
assert ANY in src
C = cut('    // kit mca1 (BC5_MCA_ONE_COPY): the main buffer stays in its vector' if TEST
        else '    // The main buffer goes from its vector straight to the scratch (below)' if F3
        else '    for (std::size_t i = 0; i < pro; ++i) dst[i] = pro_v[i];\n', '    if (ib_cut != 0) {')
Dblk = cut('    if (mca1_direct) { // kit mca1 (BC5_MCA_ONE_COPY)\n' if TEST
           else '    // Sequential copies into the uncached scratch (MTYPE_UC, F25), front to back; nothing reads it back.\n' if F3
           else '    // One sequential copy into the uncached scratch (MTYPE_UC, F25); nothing reads it back.\n', '    r.prep_copy_ms += now_ms() - t_phase;\n', True)
E = cut('    bool draws = !short_possible;\n', '    // Imported memfd ranges (ADR 0006)')
NEWINC = '#include "bc5/cs0439.hpp"\n#include "bc5/dk0439.hpp"\n#include "bc5/sr0439c.hpp"\n#include "bc5/state_stack.hpp"\n#include <atomic>\nstatic std::uint64_t g_standin_census = 0;\n// stand-in for the unit\'s census: every 7th root returns a block holding a DRAW_INDEX_AUTO (3 dwords)\nstatic std::uint32_t standin_sr439c(const std::uint32_t *, int, int where, std::uint32_t *out, std::uint32_t cap) {\n    if (where != 1 || g_standin_census % 7 != 3) return 0;\n    if (out == nullptr) return 3;\n    const std::uint32_t b[3] = {0xC0012D00u, 3u, 2u};\n    for (std::uint32_t i = 0; i < 3 && i < cap; ++i) out[i] = b[i];\n    return cap < 3 ? cap : 3;\n}\nstatic std::uint32_t (*bc5_sr439c_block)(const std::uint32_t *, int, int, std::uint32_t *, std::uint32_t) = standin_sr439c;\n'
NEWIMPL = '    state_stack::Tracker tracker;\n'
NEWLOCALS = '    const bool cs_stack = false;\n    std::vector<std::vector<std::uint32_t>> sc439_pb(pieces.size());\n'
NEWPRE = '    const int ring = comp ? 0 : kGfxRing;\n    const std::uint32_t *sc439_orig = ib.data();\n    g_standin_census++;\n'

TU = r'''// Generated by kit mca1's standin_direct.py from the patched src/direct.cpp: do not edit, generate again.
#include "bc5/direct.hpp"
@NEWINC@#include "bc5/ib_chain.hpp"
#include "bc5/indirect_check.hpp"
#include "bc5/mca.hpp"

#include <chrono>
#include <cinttypes>
#include <cstdio>
#include <cstring>
#include <random>

namespace bc5::direct {
namespace {
double now_ms() { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count(); }

// ---- from direct.cpp, unchanged text ----
@ANON@
// ---- stand-ins ----
struct StandSlot {
    void *cpu = nullptr;
    std::uint64_t va = 0x100000000ull;
};
struct StandImpl {
    std::vector<std::uint32_t> main_buf, image;
    std::vector<StandSlot> slots = std::vector<StandSlot>(1);
    int cur = 0;
    std::size_t ib_max_dw = 0x40000;
    bool gc_nocopy = true;
@NEWIMPL@};
struct StandOut {
    bool draws = false, any_checked = false;
    std::uint64_t bytes = 0;
    std::vector<std::uint32_t> executed;
};
} // namespace

static StandOut standin(std::span<const std::uint32_t> ib, const policy::FilterOptions &opt, StandImpl *impl_, bool comp, bool short_possible,
                        const std::vector<std::uint32_t> &pro_v, const std::vector<std::uint32_t> &epi_v) {
    SubmitResult r;
    policy::FilterOptions fopt = opt;
    fopt.compute_ring = comp;
    std::vector<ib_chain::FlatSeg> flat_segs;
    std::vector<Piece> pieces;
    const std::size_t pro = pro_v.size();
    const std::size_t pro_padded = (pro + 7) & ~std::size_t{7};
    const std::size_t epi = epi_v.size();
// ---- from direct.cpp, unchanged text ----
@A@
@NEWPRE@    const bool any = @ANY@;
@SC@    main_out.insert(main_out.end(), {0xC0055000u, 0xE0300000u, 0u, 0u, 0u, 0u, 0u}); // the DMA idle wait, as an insertion after the survey
    const std::size_t main_n = main_out.size();
    pieces.push_back({ib.data(), ib.size(), pro_padded, (main_n + epi + 7) & ~std::size_t{7}, 0});
@NEWLOCALS@    const Piece &last = pieces.back();
    const std::uint64_t bytes = (last.off + last.padded + 8) * sizeof(std::uint32_t); // 8 dwords of flags behind
    if (impl_->image.size() < bytes / sizeof(std::uint32_t)) impl_->image.resize(bytes / sizeof(std::uint32_t));
    auto *dst = impl_->image.data();
    for (std::size_t i = 0; i < 8; ++i) dst[last.off + last.padded + i] = 0;
// ---- from direct.cpp, unchanged text ----
@C@
    (void)ib_cut;
    (void)ib_cut_chain;
    t_phase = now_ms();
// ---- from direct.cpp, unchanged text ----
@D@
// ---- from direct.cpp, unchanged text ----
@E@
    StandOut o;
    o.draws = draws;
    o.any_checked = any;
    o.bytes = bytes;
    o.executed = r.executed_offsets;
    return o;
}
} // namespace bc5::direct

int main() {
    using namespace bc5;
    std::mt19937_64 rng(0x7374616eull);
    const auto rnd = [&](std::uint32_t n) { return static_cast<std::uint32_t>(rng() % n); };
    static const std::uint32_t ops[] = {0x10, 0x15, 0x16, 0x24, 0x25, 0x27, 0x2d, 0x3f, 0x33, 0x68, 0x69, 0x76, 0x79, 0x37, 0x40, 0x46, 0x50, 0x3c, 0x12, 0x28};
    direct::StandImpl impl;
    std::vector<unsigned char> slot(1u << 20);
    impl.slots[0].cpu = slot.data();
    impl.ib_max_dw = 600; // small, so that some jobs are over the limit and take the old copy
    std::uint64_t h = 0xcbf29ce484222325ull, jobs = 0;
    for (int round = 0; round < 20000; ++round) {
        std::vector<std::uint32_t> ib;
        const std::uint32_t packets = 1 + rnd(60);
        for (std::uint32_t p = 0; p < packets; ++p) {
            const std::uint32_t kind = rnd(12);
            if (kind == 0) {
                ib.push_back(0x80000000u);
            } else if (kind == 1) {
                ib.push_back(0xffff1000u);
            } else if (kind == 2) { // type 0
                const std::uint32_t c = rnd(4);
                ib.push_back((c << 16) | rnd(0xffff));
                for (std::uint32_t k = 0; k <= c; ++k) ib.push_back(static_cast<std::uint32_t>(rng()));
            } else {
                const std::uint32_t op = ops[rnd(sizeof(ops) / sizeof(ops[0]))];
                const std::uint32_t len = 2 + rnd(8);
                ib.push_back(0xC0000000u | ((len - 2) << 16) | (op << 8));
                for (std::uint32_t k = 1; k < len; ++k) ib.push_back(rnd(4) == 0 ? 0u : static_cast<std::uint32_t>(rng()));
            }
        }
        policy::FilterOptions opt;
        if (round % 3 == 0) opt.mapped = [](std::uint64_t a, std::uint64_t) { return (a >> 12) % 3 != 0; };
        std::vector<std::uint32_t> pro_v(rnd(12)), epi_v(rnd(3) == 0 ? 0 : 1 + rnd(8));
        for (auto &v : pro_v) v = static_cast<std::uint32_t>(rng());
        for (auto &v : epi_v) v = static_cast<std::uint32_t>(rng());
        const bool comp = round % 5 == 4;
        const direct::StandOut o = direct::standin(ib, opt, &impl, comp, round % 2 == 0, pro_v, epi_v);
        h = mca::fnv(h, slot.data(), static_cast<std::size_t>(o.bytes));
        h = mca::fnv(h, o.executed.data(), o.executed.size() * 4);
        const unsigned char f[2] = {static_cast<unsigned char>(o.draws), static_cast<unsigned char>(o.any_checked)};
        h = mca::fnv(h, f, 2);
        jobs++;
    }
    mca::summary("at close");
    std::printf("standin: %" PRIu64 " jobs, hash %016" PRIx64 ", differences %" PRIu64 "\n", jobs, h, mca::bad_total());
    return mca::bad_total() == 0 ? 0 : 1;
}
'''
TU = TU.replace('@NEWINC@', NEWINC if NEW else '').replace('@NEWIMPL@', NEWIMPL if NEW else '').replace('@NEWLOCALS@', NEWLOCALS if NEW else '').replace('@NEWPRE@', NEWPRE if NEW else '').replace('@SC@', SC)
TU = TU.replace('@ANY@', ANY).replace('@ANON@', ANON).replace('@A@', A).replace('@C@', C).replace('@D@', Dblk).replace('@E@', E)
open(sys.argv[2], 'wb').write(TU.encode('utf-8'))
print('standin_direct: wrote %s (%d lines; regions: helpers %d, filter+survey %d, layout+re-point %d, scratch copy %d, draws %d lines)' % (
    sys.argv[2], TU.count('\n'), ANON.count('\n'), A.count('\n'), C.count('\n'), Dblk.count('\n'), E.count('\n')))
