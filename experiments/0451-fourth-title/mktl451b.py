# BC5 exp 0451 (u86, tag tl451): an image never ends silently while the title's stream goes on, backend direct.cpp
# (after mktj451b.py).
# usage: python3 -I mktl451b.py <direct.cpp after mktj451b.py> <out>
#
# Why (RUNS.md, u85): gfx jobs #1778, #1783 and #1789 ended at a VALID REWIND whose 4-dword tail chain BC5 did not
# follow. ck451/ic451 logged each: "L: not among the targets BC5's walk saw (written after the walk)", the chain GPU-mapped
# and host-readable, and the repoint pass NOP-ed it (BC5_0451_CHAIN_KEEP was off). The title writes the chain packet
# behind its REWIND after BC5's walk (ib_chain::collect) read the piece; collect has no dword or byte budget, it only
# takes the IB packets present when it reads. The same late packet turned in-place off for the whole job: both reach
# checks (ix451's and ip448's: "each IB packet of a piece in place must reach a piece in place") read the live piece,
# meet the chain to a target that is not a piece and demote it, and the demotion runs back through every chained piece
# (all 133-146 copied).
#
# BC5_0451_TAIL_FOLLOW=1 (fix, off unless "1"; one backend archive for normal and lean; universal, run-time):
#  1. the reach checks: a chain (bit 20) from a piece in place to a GPU-mapped target that is not a piece counts as
#     reachable: the CP follows it in the title's memory, as it does every in-place piece (the console's CP follows the
#     chain); calls and unmapped targets are demoted as before;
#  2. the repoint pass and pk451's late re-copy: a chain to a GPU-mapped target that is not a piece is kept as the title
#     wrote it (as BC5_0451_CHAIN_KEEP), not NOP-ed;
#  3. a copied piece whose top level ends with a REWIND and holds no IB packet after it in BC5's copy (the stream may go
#     on there later) hands the CP to the title's memory at that REWIND: the copy's 4 dwords from the REWIND become an
#     INDIRECT_BUFFER chain to the title's REWIND itself (size to the piece's end; the high bits of the size dword as
#     the title's own chain to that piece, else CHAIN | VALID as Mesa 0866ae7 src/amd/common/sid.h S_3F2_CHAIN /
#     S_3F2_VALID), so the CP meets the live REWIND (waits while VALID is clear, re-fetches after it) and runs whatever
#     the title wrote behind it. Only when the title's range is GPU-mapped, no COND_EXEC precedes the REWIND, no chain
#     precedes it, the piece's layout is the guest's (no block, no size change), rc451 does not handle it, and either
#     the tail in the copy equals the live tail (filter-neutral) or the live tail now holds an IB packet the copy lacks.
#     The job's fence stays after it: the chain replaces the rest of the piece and the stream returns as the title's.
#     Not GPU-mapped: no hand-off; counted (U) and the end-of-image check below reports such an image.
# Catchers (into tj451's record, BC5_0451_TAIL_JOB=1; counts on stderr either word):
#  - the tail words at read: right after collect, per piece, every chain to a target that is not a piece (Z zero, U not
#    mapped, S the same address with another size, L present now and not collected) and every piece whose top level ends
#    with a REWIND and nothing after it (E), with up to 6 words after the REWIND / of the packet as read;
#  - collect's stop reasons per image (those counts);
#  - the in-place / copy decision reasons per job (ix451 in place, in place, ix mismatch, block or restore, changed by
#    the filter, not GPU-mapped, demoted: target not collected / target copied, live target accepted (per check));
#  - images cut with the stream going on: at each job's fence (and at the stop record for unfenced jobs), a copied piece
#    of the image (not handed off, no kept chain, its head unchanged) whose live top level now chains to a target that
#    is not in the image. Must be 0 with the fix.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once (%d): %s" % (t.count(old), old[:90])
    t = t.replace(old, new)


TF = r"""// exp 0451 (u86, tag tl451): see mktl451b.py
namespace tl451 {
inline bool on() {
    static const bool b = [] {
        const char *e = std::getenv("BC5_0451_TAIL_FOLLOW");
        const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (u86, tag tl451): BC5_0451_TAIL_FOLLOW=1 (a chain to a GPU-mapped target BC5 did not collect is followed in the title's memory; a copied piece ending at a REWIND hands the CP to the title's memory there)\n");
        return v;
    }();
    return b;
}
using Mapped = std::function<bool(std::uint64_t, std::uint64_t)>;
enum : int { kIxIn, kIn, kIxMis, kBlock, kChanged, kUnmapped, kDemNot, kDemCopied, kLive, kIxDemNot, kIxDemBad, kIxLive, kWhyN };
inline const char *kWhyName[kWhyN] = {"ix451 in place", "in place", "ix451 mismatch", "block or restore", "changed by the filter", "not GPU-mapped",
                                      "demoted: target not collected", "demoted: target copied", "live target accepted (per check)",
                                      "ix451 demoted: target not collected", "ix451 demoted: target not eligible", "ix451 live target accepted (per check)"};
enum : int { kSZ, kSU, kSS, kSL, kSE, kSPiece, kSCall, kStopN };
inline const char *kStopName[kStopN] = {"Z zero", "U not mapped", "S same address other size", "L present now, not collected", "E ends after a REWIND, nothing after it",
                                        "chains to a piece", "calls not collected"};
enum : int { kHE, kHW, kRC, kRF, kRS, kRU, kRK, kHoN };
inline const char *kHoName[kHoN] = {"handed off E (tail as copied, nothing after it)", "handed off W (the live tail holds an IB the copy lacks)", "refused C (COND_EXEC before)",
                                    "refused F (the filter changed the tail)", "refused S (under 4 dwords from the REWIND)", "refused U (not GPU-mapped)",
                                    "left K (the copy holds an IB after the REWIND)"};
struct Tail { const std::uint32_t *src = nullptr; std::uint32_t piece = 0, at = 0, n = 0, nw = 0; std::uint32_t w[6] = {}; char why = 0; };
inline thread_local std::uint32_t t_why[kWhyN] = {}, t_stop[kStopN] = {}, t_ho[kHoN] = {}, t_kept = 0;
inline thread_local std::vector<std::uint32_t> t_bits;  // the size dword of the chain that led to each piece (0: none)
inline thread_local std::vector<char> t_follow;          // per piece: 'H' handed off, 'K' a kept chain
inline thread_local std::vector<Tail> t_tails;
inline std::atomic<std::uint64_t> g_why[kWhyN] = {}, g_stop[kStopN] = {}, g_ho[kHoN] = {}, g_kept{0}, g_jobs{0}, g_cut{0}, g_cut_judged{0};
inline void why(int w) { t_why[w]++; g_why[w]++; }
inline bool is_chain(std::uint32_t sz) { return (sz & (1u << 20)) != 0; }
inline std::size_t plen(std::uint32_t h) {
    const std::uint32_t type = h >> 30;
    if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; return c == 0x3fff ? 1 : c + 2; }
    return 1;
}
// 1: a chain from a piece in place to a GPU-mapped target that is not a piece
inline bool live_ok(std::uint32_t sz, std::uint64_t a, std::size_t tn, const Mapped &mapped) {
    return on() && is_chain(sz) && a != 0 && tn != 0 && mapped && mapped(a, static_cast<std::uint64_t>(tn) * 4u);
}
// 2: a chain in a copy to a GPU-mapped target that is not a piece stays as the title wrote it
inline bool keep_chain(std::uint32_t sz, std::uint64_t a, std::size_t tn, const Mapped &mapped, std::size_t k) {
    if (!live_ok(sz, a, tn, mapped)) return false;
    t_kept++, g_kept++;
    if (k < t_follow.size()) t_follow[k] = 'K';
    return true;
}
inline void print_sum(std::uint64_t j) {
    std::string s;
    char b[160];
    for (int i = 0; i < kHoN; ++i) { std::snprintf(b, sizeof b, "%s%s %llu", i ? ", " : "", kHoName[i], static_cast<unsigned long long>(g_ho[i].load())); s += b; }
    s += "; stops at read:";
    for (int i = 0; i < kStopN; ++i) { std::snprintf(b, sizeof b, " %s %llu%s", kStopName[i], static_cast<unsigned long long>(g_stop[i].load()), i + 1 < kStopN ? "," : ""); s += b; }
    s += "; decisions:";
    for (int i = 0; i < kWhyN; ++i) { std::snprintf(b, sizeof b, " %s %llu%s", kWhyName[i], static_cast<unsigned long long>(g_why[i].load()), i + 1 < kWhyN ? "," : ""); s += b; }
    std::fprintf(stderr, "[bc5] exp 0451 (u86, tag tl451): %llu jobs: chains kept %llu; %s; images cut with the stream going on %llu (of %llu judged at a fence)\n", static_cast<unsigned long long>(j),
                 static_cast<unsigned long long>(g_kept.load()), s.c_str(), static_cast<unsigned long long>(g_cut.load()), static_cast<unsigned long long>(g_cut_judged.load()));
}
// right after collect: the parents' chain bits, and why the walk ended where it did (the tail words as read)
inline void after_collect(const ib_chain::Result &cr, const Mapped &mapped, bool rec) {
    for (auto &x : t_why) x = 0;
    for (auto &x : t_stop) x = 0;
    for (auto &x : t_ho) x = 0;
    t_kept = 0;
    t_tails.clear();
    t_bits.assign(cr.pieces.size(), 0);
    t_follow.assign(cr.pieces.size(), 0);
    const std::uint64_t jn = ++g_jobs;
    if ((on() || rec) && (jn & (jn - 1)) == 0) print_sum(jn);
    if (!on() && !rec) return;
    std::vector<std::uint32_t> w;
    auto stop = [&](int s, std::size_t k, std::size_t at, const std::uint32_t *from, std::size_t avail) {
        t_stop[s]++, g_stop[s]++;
        if (t_tails.size() >= 8 && s == kSE && !cr.pieces[k].chained) return;
        if (t_tails.size() >= 16) return;
        Tail tl;
        tl.src = cr.pieces[k].src, tl.piece = static_cast<std::uint32_t>(k), tl.at = static_cast<std::uint32_t>(at), tl.n = static_cast<std::uint32_t>(cr.pieces[k].n), tl.why = "ZUSLE"[s];
        tl.nw = static_cast<std::uint32_t>(avail < 6 ? avail : 6);
        for (std::uint32_t q = 0; q < tl.nw; ++q) tl.w[q] = from[q];
        t_tails.push_back(tl);
    };
    for (std::size_t k = 0; k < cr.pieces.size(); ++k) {
        const ib_chain::Piece &p = cr.pieces[k];
        if (p.n == 0 || p.n > 0xfffffu) continue;
        w.assign(p.n, 0);
        if (!pi451::read_safe(p.src, p.n, w.data())) continue;
        std::size_t r = ~std::size_t{0};
        bool ib_after = false, chained = false;
        for (std::size_t i = 0; i < p.n;) {
            const std::uint32_t h = w[i];
            const std::size_t len = plen(h);
            if (i + len > p.n) break;
            const std::uint32_t op = (h >> 8) & 0xff;
            if ((h >> 30) == 3 && op == 0x59 && len >= 2) r = i, ib_after = false;
            if ((h >> 30) == 3 && (op == 0x3f || op == 0x33) && len >= 4) {
                ib_after = true;
                const std::uint64_t a = (static_cast<std::uint64_t>(w[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(w[i + 2] & 0xffu) << 32);
                const std::size_t tn = w[i + 3] & 0xfffffu;
                bool piece = false, same_a = false;
                for (std::size_t q = 1; q < cr.pieces.size(); ++q) {
                    const auto qa = reinterpret_cast<std::uint64_t>(cr.pieces[q].src);
                    if (qa == a && cr.pieces[q].n == tn) {
                        piece = true;
                        if (cr.pieces[q].parent == static_cast<int>(k) && t_bits[q] == 0) t_bits[q] = w[i + 3];
                    } else if (qa == a) same_a = true;
                }
                const bool ch = is_chain(w[i + 3]);
                if (piece) { if (ch) t_stop[kSPiece]++, g_stop[kSPiece]++; }
                else if (!ch) t_stop[kSCall]++, g_stop[kSCall]++;
                else stop(a == 0 || tn == 0 ? kSZ : !mapped || !mapped(a, static_cast<std::uint64_t>(tn) * 4u) ? kSU : same_a ? kSS : kSL, k, i, w.data() + i, p.n - i);
                if (ch) { chained = true; break; } // a chain ends the segment
            }
            i += len;
        }
        if (!chained && r != ~std::size_t{0} && !ib_after) stop(kSE, k, r, w.data() + r, p.n - r);
    }
}
// 3: a copied piece ending at a REWIND hands the CP to the title's memory at it
inline void hand_off(std::uint32_t *copy, const std::uint32_t *src, std::size_t n, std::size_t k, const Mapped &mapped) {
    if (!on() || n < 4 || n > 0xfffffu || copy == nullptr) return;
    std::vector<std::uint32_t> w(n);
    if (!pi451::read_safe(src, n, w.data())) return;
    std::size_t r = ~std::size_t{0};
    bool cond = false, cond_before = false;
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = w[i];
        const std::size_t len = plen(h);
        if (i + len > n) break;
        const std::uint32_t op = (h >> 8) & 0xff;
        if ((h >> 30) == 3 && op == 0x22) cond = true;
        if ((h >> 30) == 3 && op == 0x59 && len >= 2) r = i, cond_before = cond;
        if ((h >> 30) == 3 && op == 0x3f && len >= 4 && is_chain(w[i + 3])) {
            if (r == ~std::size_t{0} || i < r) return; // the stream leaves before any REWIND: nothing to hand
            break;
        }
        i += len;
    }
    if (r == ~std::size_t{0}) return;
    auto has_ib = [](const std::uint32_t *d, std::size_t from, std::size_t to) {
        for (std::size_t i = from; i < to;) {
            const std::uint32_t h = d[i];
            const std::size_t len = plen(h);
            if (i + len > to) break;
            const std::uint32_t op = (h >> 8) & 0xff;
            if ((h >> 30) == 3 && (op == 0x3f || op == 0x33) && len >= 4) return true;
            i += len;
        }
        return false;
    };
    int res;
    const bool live_ib = has_ib(w.data(), r + 2, n), copy_ib = has_ib(copy, r + 2, n);
    if (copy_ib) res = kRK;
    else if (cond_before) res = kRC;
    else if (r + 4 > n) res = kRS;
    else if (!mapped || !mapped(reinterpret_cast<std::uint64_t>(src + r), static_cast<std::uint64_t>(n - r) * 4u)) res = kRU;
    else if (live_ib) res = kHW;
    else res = std::memcmp(copy + r + 2, w.data() + r + 2, (n - r - 2) * sizeof(std::uint32_t)) == 0 ? kHE : kRF;
    t_ho[res]++, g_ho[res]++;
    if (res != kHE && res != kHW) return;
    const auto ga = reinterpret_cast<std::uint64_t>(src + r);
    const std::uint32_t bits = k < t_bits.size() && t_bits[k] != 0 ? (t_bits[k] & ~0xfffffu) | (1u << 20) : (1u << 20) | (1u << 23);
    copy[r] = 0xC0023F00u; // PKT3(INDIRECT_BUFFER, 2, 0)
    copy[r + 1] = static_cast<std::uint32_t>(ga & 0xfffffffcu);
    copy[r + 2] = static_cast<std::uint32_t>((ga >> 32) & 0xffffu);
    copy[r + 3] = bits | static_cast<std::uint32_t>(n - r);
    if (k < t_follow.size()) t_follow[k] = 'H';
    const std::uint64_t c = g_ho[kHE] + g_ho[kHW];
    if (c <= 16 || (c & (c - 1)) == 0)
        std::fprintf(stderr, "[bc5] exp 0451 (u86, tag tl451): hand-off #%llu (%s): piece %zu (guest %p, %zu dw), the REWIND at +%zu: the CP chains to the title's memory there (%zu dw, size dword 0x%08x)\n",
                     static_cast<unsigned long long>(c), res == kHW ? "W" : "E", k, static_cast<const void *>(src), n, r, n - r, copy[r + 3]);
}
inline std::string note() {
    std::string s = "decisions:";
    char b[160];
    for (int i = 0; i < kWhyN; ++i) if (t_why[i] != 0) { std::snprintf(b, sizeof b, " %s %u;", kWhyName[i], t_why[i]); s += b; }
    s += " stops at read:";
    for (int i = 0; i < kStopN; ++i) if (t_stop[i] != 0) { std::snprintf(b, sizeof b, " %s %u;", kStopName[i], t_stop[i]); s += b; }
    s += " TAIL_FOLLOW:";
    for (int i = 0; i < kHoN; ++i) if (t_ho[i] != 0) { std::snprintf(b, sizeof b, " %s %u;", kHoName[i], t_ho[i]); s += b; }
    std::snprintf(b, sizeof b, " chains kept %u", t_kept);
    return s + b;
}
} // namespace tl451
"""

sub("} // namespace og451\n// exp 0451 (u85, tag tj451): see mktj451b.py\n",
    "} // namespace og451\n" + TF + "// exp 0451 (u85, tag tj451): see mktj451b.py\n")

# --- tj451: the record carries tl451's notes; the end-of-image check at the fence and at the stop record
sub("struct Pc { const std::uint32_t *src = nullptr; std::uint32_t n = 0, cut = 0; char how = 'C'; };",
    "struct Pc { const std::uint32_t *src = nullptr; std::uint32_t n = 0, cut = 0; char how = 'C'; std::uint64_t hh = 0; }; // u86: hh the head's hash as read")
sub("    const std::uint32_t *root = nullptr;\n    std::vector<std::uint32_t> root_copy;\n};\n",
    "    const std::uint32_t *root = nullptr;\n    std::vector<std::uint32_t> root_copy;\n"
    "    std::string tf;                 // exp 0451 (u86, tag tl451): decisions, stops at read, hand-offs\n"
    "    std::vector<tl451::Tail> tl;    // exp 0451 (u86, tag tl451): the tail words at read\n"
    "    std::uint32_t cut = 0;          // exp 0451 (u86, tag tl451): pieces cut with the stream going on, at the fence\n"
    "};\n")
sub("        w.assign(p.n, 0);\n        if (!pi451::read_safe(p.src, p.n, w.data())) continue;\n        for (std::size_t i = 0; i < p.n;) {\n            const std::uint32_t h = w[i];\n            const std::size_t len = plen(h);\n",
    "        w.assign(p.n, 0);\n        if (!pi451::read_safe(p.src, p.n, w.data())) continue;\n"
    "        if (k < j.pc.size()) j.pc[k].hh = pi451::fnv(w.data(), p.n < 16 ? p.n : 16); // exp 0451 (u86, tag tl451)\n"
    "        for (std::size_t i = 0; i < p.n;) {\n            const std::uint32_t h = w[i];\n            const std::size_t len = plen(h);\n")
sub("    t_pend = std::move(j);\n",
    "    for (std::size_t k = 0; k < j.pc.size() && k < tl451::t_follow.size(); ++k) // exp 0451 (u86, tag tl451)\n"
    "        if (tl451::t_follow[k] != 0 && j.pc[k].how == 'C') j.pc[k].how = tl451::t_follow[k];\n"
    "    j.tf = tl451::note();\n"
    "    j.tl = tl451::t_tails;\n"
    "    t_pend = std::move(j);\n")
CUT = r"""// exp 0451 (u86, tag tl451): a copied piece (not handed off, no kept chain, no rc451 hook, its head as read) whose live
// top level chains to a target that is not in the image: the image was cut with the stream going on
inline std::uint32_t tl_cut(const Job &j, bool count, const char *when) {
    std::uint32_t cut = 0;
    std::vector<std::uint32_t> w;
    for (std::size_t k = 0; k < j.pc.size(); ++k) {
        const Pc &p = j.pc[k];
        if (p.how != 'C' || p.n == 0 || p.n > 0xfffffu || p.cut != p.n) continue;
        w.assign(p.n, 0);
        if (!pi451::read_safe(p.src, p.n, w.data())) continue;
        if (pi451::fnv(w.data(), p.n < 16 ? p.n : 16) != p.hh) continue; // the memory was reused since: not judged
        for (std::size_t i = 0; i < p.n;) {
            const std::uint32_t h = w[i];
            const std::size_t len = plen(h);
            if (i + len > p.n) break;
            if ((h >> 30) == 3 && ((h >> 8) & 0xff) == 0x3f && len >= 4 && (w[i + 3] & (1u << 20)) != 0) {
                const std::uint64_t a = (static_cast<std::uint64_t>(w[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(w[i + 2] & 0xffu) << 32);
                const std::size_t tn = w[i + 3] & 0xfffffu;
                bool in = false;
                for (const Pc &q : j.pc) in = in || (reinterpret_cast<std::uint64_t>(q.src) == a && q.n == tn);
                if (!in) {
                    cut++;
                    const std::uint64_t c = count ? ++tl451::g_cut : tl451::g_cut.load();
                    if (!count || c <= 16 || (c & (c - 1)) == 0)
                        std::fprintf(stderr, "[bc5] exp 0451 (u86, tag tl451): image cut with the stream going on (%s, #%llu): job #%llu seq %llu, piece %zu (guest %p, %u dw) +%zu: its chain to 0x%llx (%zu dw) is not in the image\n",
                                     when, static_cast<unsigned long long>(c), static_cast<unsigned long long>(j.jid), static_cast<unsigned long long>(j.seq), k,
                                     static_cast<const void *>(p.src), p.n, i, static_cast<unsigned long long>(a), tn);
                }
                break;
            }
            i += len;
        }
    }
    return cut;
}
// at the job's fence
"""
sub("// at the job's fence\n", CUT)
sub("        for (Rw &r : j.rw) r.end_ok = pi451::read_safe(r.at + 1, 1, &r.w_end);\n        return;\n",
    "        for (Rw &r : j.rw) r.end_ok = pi451::read_safe(r.at + 1, 1, &r.w_end);\n"
    "        tl451::g_cut_judged++;\n"
    "        j.cut = tl_cut(j, true, \"at its fence\"); // exp 0451 (u86, tag tl451)\n"
    "        return;\n")
sub("        if (j.ended) std::fprintf(f, \"  fence at",
    "        { // exp 0451 (u86, tag tl451)\n"
    "            std::fprintf(f, \"  tl451: %s; cut with the stream going on: %s %u\\n\", j.tf.c_str(), j.ended ? \"at its fence\" : \"now (unfenced)\", j.ended ? j.cut : tl_cut(j, false, \"unfenced, at the stop record\"));\n"
    "            for (const tl451::Tail &q : j.tl) {\n"
    "                std::fprintf(f, \"  tail at read: piece %u +%u (guest %p, %u dw), %c:\", q.piece, q.at, static_cast<const void *>(q.src), q.n, q.why);\n"
    "                for (std::uint32_t z = 0; z < q.nw; ++z) std::fprintf(f, \" %08x\", q.w[z]);\n"
    "                std::uint32_t nw[6] = {};\n"
    "                if (q.nw != 0 && pi451::read_safe(q.src + q.at, q.nw, nw)) { std::fprintf(f, \"; now\"); for (std::uint32_t z = 0; z < q.nw; ++z) std::fprintf(f, \" %08x\", nw[z]); }\n"
    "                std::fprintf(f, \"\\n\");\n"
    "            }\n"
    "        }\n"
    "        if (j.ended) std::fprintf(f, \"  fence at")
sub("    std::fprintf(f, \"=== rc451 events (oldest first)",
    "    std::fprintf(f, \"=== tl451: images cut with the stream going on: %llu at fences (of %llu judged); hand-offs %llu, chains kept %llu\\n\", static_cast<unsigned long long>(tl451::g_cut.load()),\n"
    "                 static_cast<unsigned long long>(tl451::g_cut_judged.load()), static_cast<unsigned long long>(tl451::g_ho[tl451::kHE].load() + tl451::g_ho[tl451::kHW].load()),\n"
    "                 static_cast<unsigned long long>(tl451::g_kept.load()));\n"
    "    std::fprintf(f, \"=== rc451 events (oldest first)")

# --- the submit: after collect
sub("        if (cr.chains != 0) ++n_chained;\n",
    "        if (cr.chains != 0) ++n_chained;\n"
    "        tl451::after_collect(cr, if451::mapped_or_readable(opt.mapped), tj451::on() && !comp); // exp 0451 (u86, tag tl451)\n")

# --- the decisions (ip448 / ix451)
sub("{ inplace[k] = 1; continue; }", "{ inplace[k] = 1; tl451::why(tl451::kIxIn); continue; }")
sub("ix451::g_mismatch++;", "ix451::g_mismatch++; tl451::why(tl451::kIxMis);")
sub("{ ip_extra++; continue; }", "{ ip_extra++; tl451::why(tl451::kBlock); continue; }")
sub("{ ip_changed++; continue; }", "{ ip_changed++; tl451::why(tl451::kChanged); continue; }")
sub("{ ip_unmapped++; continue; }", "{ ip_unmapped++; tl451::why(tl451::kUnmapped); continue; }")
sub("            inplace[k] = 1;\n        }\n        for (bool again = true; again;) { // a piece in place keeps",
    "            inplace[k] = 1;\n            tl451::why(tl451::kIn); // exp 0451 (u86, tag tl451)\n        }\n        for (bool again = true; again;) { // a piece in place keeps")
sub("""                        bool ok = false;
                        for (std::size_t t = 1; t < pieces.size(); ++t)
                            if (reinterpret_cast<std::uint64_t>(pieces[t].src) == a && pieces[t].n == tn) { ok = inplace[t] != 0; break; }
                        if (!ok) { inplace[k] = 0; ip_called++; again = true; break; }
""", """                        bool ok = false, tl_found = false;
                        for (std::size_t t = 1; t < pieces.size(); ++t)
                            if (reinterpret_cast<std::uint64_t>(pieces[t].src) == a && pieces[t].n == tn) { tl_found = true; ok = inplace[t] != 0; break; }
                        if (!ok && !tl_found && tl451::live_ok(s[i + 3], a, tn, opt.mapped)) { ok = true; tl451::why(tl451::kLive); } // exp 0451 (u86, tag tl451): the CP follows it in the title's memory
                        if (!ok) { inplace[k] = 0; ip_called++; tl451::why(tl_found ? tl451::kDemCopied : tl451::kDemNot); again = true; break; }
""")
sub("""                        bool ok = false;
                        for (std::size_t q = 1; q < pieces.size(); ++q)
                            if (reinterpret_cast<std::uint64_t>(pieces[q].src) == a && pieces[q].n == tn) { ok = ix_ok[q] != 0; break; }
                        if (!ok) { ix_ok[k] = 0; ix451::g_reach++; again = true; break; }
""", """                        bool ok = false, tl_found = false;
                        for (std::size_t q = 1; q < pieces.size(); ++q)
                            if (reinterpret_cast<std::uint64_t>(pieces[q].src) == a && pieces[q].n == tn) { tl_found = true; ok = ix_ok[q] != 0; break; }
                        if (!ok && !tl_found && tl451::live_ok(s[i + 3], a, tn, opt.mapped)) { ok = true; tl451::why(tl451::kIxLive); } // exp 0451 (u86, tag tl451)
                        if (!ok) { ix_ok[k] = 0; ix451::g_reach++; tl451::why(tl_found ? tl451::kIxDemBad : tl451::kIxDemNot); again = true; break; }
""")

# --- the repoint pass and pk451's late re-copy: keep the chain
sub("                if (!found) { // an unmapped or over-deep target",
    "                if (!found && tl451::keep_chain(d[i + 3], a, n, opt.mapped, k)) found = true; // exp 0451 (u86, tag tl451): the CP follows the title's memory\n"
    "                if (!found) { // an unmapped or over-deep target")
sub("                    if (!found) {\n                        pi451::g_late_cut++;",
    "                    if (!found && tl451::keep_chain(fo[i + 3], a, tn, opt.mapped, k)) found = true; // exp 0451 (u86, tag tl451)\n"
    "                    if (!found) {\n                        pi451::g_late_cut++;")
sub("            std::memcpy(slot_dw + pieces[k].off, fo.data(), s.n * sizeof(std::uint32_t));\n",
    "            std::memcpy(slot_dw + pieces[k].off, fo.data(), s.n * sizeof(std::uint32_t));\n"
    "            if (tl451::on() && (k >= rc_r.size() || rc_r[k] == ~std::size_t{0})) tl451::hand_off(slot_dw + pieces[k].off, pieces[k].src, s.n, k, opt.mapped); // exp 0451 (u86, tag tl451)\n")

# --- the hand-off, after the repoint pass
sub("    rn451::t_job = false; // exp 0451 (tag rn451)\n",
    "    rn451::t_job = false; // exp 0451 (tag rn451)\n"
    "    if (tl451::on()) // exp 0451 (u86, tag tl451): a copied piece ending at a REWIND hands the CP to the title's memory there\n"
    "        for (std::size_t k = 1; k < pieces.size(); ++k) {\n"
    "            if ((k < inplace.size() && inplace[k]) || (k < rc_r.size() && rc_r[k] != ~std::size_t{0})) continue;\n"
    "            if (pieces[k].out_n != 0 || !sc439_pb[k].empty() || cs_stack) continue;\n"
    "            tl451::hand_off(dst + pieces[k].off, pieces[k].src, pieces[k].n, k, opt.mapped);\n"
    "        }\n")

open(out, "wb").write(t.encode("utf-8"))
