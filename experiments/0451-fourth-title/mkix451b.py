# BC5 exp 0451 (tags ix451, cz451): u52's backend part, direct.cpp after mkmw451b.py (applied last). No host part.
# usage: python3 -I mkix451b.py <direct.cpp after mkmw451b.py> <out>
#
# Why (rw451, RUNS.md): the BC-250's CP runs REWIND natively on the gfx and compute rings: it holds at VALID clear,
# goes on when the CPU sets VALID and fetches the words after it fresh, provided the command memory is mapped
# MTYPE_UC or MTYPE_CC. So a piece of the title's command memory can run in place, as on the console, with the CP
# waiting at each REWIND itself, instead of rc451 building its tail on the CPU.
#
# ix451, BC5_0451_INPLACE=1 (fix, normal and lean; off unless "1"):
#  1. Every guest GPU mapping (shared maps, read-only ones included, and userptr maps) is MTYPE_CC (uc439_flags).
#  2. Before the filter's real pass, each chained or called piece (not the root) is filtered once into a scratch
#     buffer and compared with the title's words. Differences of these kinds do not count as an edit; the CP gets
#     the title's words for them:
#       - REWIND (0x59): native (rw451);
#       - SET_UCONFIG_REG of 0xc342-0xc343 and register WRITE_DATA to 0xc342-0xc343: SQ_THREAD_TRACE_USERDATA_2/3,
#         the title's debug markers (F908); RADV writes the same register from user command buffers on GFX10;
#       - RELEASE_MEM data_cntl INT_SEL / DST_SEL only, EVENT_WRITE_EOP INT_SEL only (the host fires the events;
#         the CC mapping stands in for DST_SEL MEM).
#     A piece with no other difference, mapped for the GPU, without a cs439 stack or an sr439c block, and whose IB
#     packets before its first REWIND with VALID clear all reach such pieces, is "eligible": rc451 does not hook it,
#     and after the real filter ip448 runs it from the title's memory (its words are re-checked against the real
#     filter's output; a mismatch is counted and the piece is copied). The words after a REWIND with VALID clear are
#     not looked at: the CP fetches them when the title sets VALID, unfiltered, as on the console.
#     Every other piece is copied, with rc451, exactly as without ix451.
# cz451, BC5_0451_INPLACE_CENSUS=1 (catcher, normal build; also with ix451 off): the same comparison for every piece,
#   recorded: each differing packet's class (accepted kinds; every other one as its opcode and first differing
#   dword), eligible pieces, the first blocking class of the others, unmapped/extra/reach losses, eligible pieces
#   holding a REWIND with VALID clear (the CP waits there itself), mismatches with the real filter, and demotions.
#   The first 40 blocking packets are printed with their old and new words; a summary every 10 s.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# ---- the switch, early in the file (map_shared uses it) ----
sub("namespace { std::uint64_t uc439_flags(std::uint64_t va, std::uint64_t size); } // exp 0439 (tag uc439): defined below\n",
    r'''namespace ix451 { // exp 0451 (tag ix451): see mkix451b.py
inline bool on() {
    static const bool b = [] { const char *e = std::getenv("BC5_0451_INPLACE"); const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
        std::fprintf(stderr, "[bc5] exp 0451 (tag ix451): BC5_0451_INPLACE=%d (guest mappings MTYPE_CC; pieces whose only edits are REWIND, the 0xc342/0xc343 markers, INT_SEL or DST_SEL run in place, the CP waiting at each REWIND)\n", v ? 1 : 0);
        return v; }();
    return b;
}
inline std::uint64_t ro_mtype() { return on() ? AMDGPU_VM_MTYPE_CC : 0; }
} // namespace ix451
namespace { std::uint64_t uc439_flags(std::uint64_t va, std::uint64_t size); } // exp 0439 (tag uc439): defined below
''')
sub("readonly ? AMDGPU_VM_PAGE_READABLE // exp 0412 (tag k1r412)",
    "readonly ? (AMDGPU_VM_PAGE_READABLE | ix451::ro_mtype()) // exp 0412 (tag k1r412); exp 0451 (tag ix451): CC")
sub("std::uint64_t uc439_flags(std::uint64_t va, std::uint64_t size) {\n",
    "std::uint64_t uc439_flags(std::uint64_t va, std::uint64_t size) {\n    if (ix451::on()) { g_uc_maps++; return AMDGPU_VM_MTYPE_CC; } // exp 0451 (tag ix451)\n")

# ---- the classifier and census ----
sub("SubmitResult Device::submit_impl(std::span<const std::uint32_t> ib, const policy::FilterOptions &opt,\n",
    r'''namespace ix451 { // exp 0451 (tags ix451, cz451): see mkix451b.py
inline bool census_on() {
    static const bool b = [] { const char *e = std::getenv("BC5_0451_INPLACE_CENSUS"); const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
        std::fprintf(stderr, "[bc5] exp 0451 (tag cz451): BC5_0451_INPLACE_CENSUS=%d (every piece's filter edits by class, and whether it could run in place)\n", v ? 1 : 0);
        return v; }();
    return b;
}
constexpr std::uint32_t kRewind = 0x10001, kMarkerU = 0x10002, kMarkerW = 0x10003, kRelField = 0x10004;
inline bool accepted(std::uint32_t c) { return c >= kRewind && c <= kRelField; }
inline std::mutex g_mu;
inline std::map<std::uint32_t, std::uint64_t> g_cls, g_blk; // under g_mu: differing packets by class; first blocking class of a piece
inline std::atomic<std::uint64_t> g_pieces{0}, g_elig{0}, g_unmapped{0}, g_extra{0}, g_reach{0}, g_wait{0}, g_mismatch{0}, g_demoted{0}, g_inplace{0}, g_jobs{0}, g_jobs_all{0}, g_said{0};
inline double g_next = 0;
inline std::uint32_t classify(const std::uint32_t *s, const std::uint32_t *d, std::size_t len, std::uint32_t type, std::uint32_t op) {
    std::size_t first = 0;
    while (first < len && s[first] == d[first]) ++first;
    auto blocking = [&] { return (type << 16) | (op << 8) | static_cast<std::uint32_t>(std::min<std::size_t>(first, 255)); };
    if (type != 3) return blocking();
    if (op == 0x59) return kRewind;
    if (op == 0x79 && len >= 3) {
        const std::uint32_t o = s[1] & 0xffffu;
        if (o >= 0x342 && o + (len - 2) - 1 <= 0x343) return kMarkerU;
        return blocking();
    }
    if (op == 0x37 && len >= 5) {
        if (((s[1] >> 8) & 0xfu) == 0 && s[2] >= 0xc342 && s[2] + (len - 4) - 1 <= 0xc343) return kMarkerW;
        return blocking();
    }
    if ((op == 0x49 && len >= 3) || (op == 0x47 && len >= 4)) {
        const std::size_t dc = op == 0x49 ? 2 : 3;
        const std::uint32_t mask = op == 0x49 ? ((3u << 24) | (3u << 16)) : (3u << 24);
        for (std::size_t j = 0; j < len; ++j)
            if (s[j] != d[j] && (j != dc || ((s[j] ^ d[j]) & ~mask) != 0)) return blocking();
        return kRelField;
    }
    return blocking();
}
// true when every difference between the title's words s and the filter's d is of an accepted kind
inline bool piece_ok(const std::uint32_t *s, std::size_t n, const std::uint32_t *d, std::uint32_t &blk, bool rec) {
    bool ok = true;
    blk = 0;
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = s[i], type = h >> 30;
        std::size_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fffu; len = c == 0x3fff ? 1 : c + 2; }
        if (i + len > n) len = n - i;
        if (std::memcmp(s + i, d + i, len * 4) != 0) {
            const std::uint32_t op = (h >> 8) & 0xffu, c = classify(s + i, d + i, len, type, op);
            if (rec) {
                std::lock_guard<std::mutex> lk(g_mu);
                g_cls[c]++;
                if (!accepted(c) && g_said.load() < 40) {
                    std::size_t f = 0;
                    while (f < len && s[i + f] == d[i + f]) ++f;
                    g_said++;
                    std::fprintf(stderr, "[bc5] exp 0451 (tag cz451): blocking edit: type %u op 0x%02x (%zu dwords), dword %zu 0x%08x -> 0x%08x\n", type, op, len, f, f < len ? s[i + f] : 0u, f < len ? d[i + f] : 0u);
                }
            }
            if (!accepted(c)) {
                if (ok) blk = c;
                ok = false;
                if (!rec) return false;
            }
        }
        i += len;
    }
    return ok;
}
inline bool waits_itself(const std::uint32_t *s, std::size_t n) { // a REWIND with VALID clear in the piece
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = s[i], type = h >> 30;
        std::size_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fffu; len = c == 0x3fff ? 1 : c + 2; }
        if (i + len > n) break;
        if (type == 3 && ((h >> 8) & 0xffu) == 0x59 && len >= 2 && (s[i + 1] & 0x80000000u) == 0) return true;
        i += len;
    }
    return false;
}
inline std::string name(std::uint32_t c) {
    if (c == kRewind) return "REWIND (passed)";
    if (c == kMarkerU) return "SET_UCONFIG_REG 0xc342/0xc343 (passed)";
    if (c == kMarkerW) return "WRITE_DATA reg 0xc342/0xc343 (passed)";
    if (c == kRelField) return "RELEASE_MEM/EOP INT_SEL/DST_SEL (passed)";
    char b[64];
    std::snprintf(b, sizeof b, "type %u op 0x%02x dword %u", c >> 16, (c >> 8) & 0xffu, c & 0xffu);
    return b;
}
inline void maybe_print() {
    const double tn = std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
    std::vector<std::pair<std::uint64_t, std::uint32_t>> vc, vb;
    {
        std::lock_guard<std::mutex> lk(g_mu);
        if (tn < g_next) return;
        g_next = tn + 10;
        for (const auto &[k, v] : g_cls) vc.emplace_back(v, k);
        for (const auto &[k, v] : g_blk) vb.emplace_back(v, k);
    }
    std::sort(vc.rbegin(), vc.rend());
    std::sort(vb.rbegin(), vb.rend());
    std::fprintf(stderr, "[bc5] exp 0451 (tag cz451): %.3f: %llu pieces: %llu eligible (%llu of them hold a REWIND with VALID clear), not: %llu by an edit, %llu unmapped, %llu stack/block, %llu by reach; run in place %llu, mismatched with the real filter %llu, demoted %llu; jobs with pieces %llu, all in place %llu\n",
                 tn, static_cast<unsigned long long>(g_pieces.load()), static_cast<unsigned long long>(g_elig.load()), static_cast<unsigned long long>(g_wait.load()),
                 static_cast<unsigned long long>(g_pieces.load() - g_elig.load() - g_unmapped.load() - g_extra.load() - g_reach.load()),
                 static_cast<unsigned long long>(g_unmapped.load()), static_cast<unsigned long long>(g_extra.load()), static_cast<unsigned long long>(g_reach.load()),
                 static_cast<unsigned long long>(g_inplace.load()), static_cast<unsigned long long>(g_mismatch.load()), static_cast<unsigned long long>(g_demoted.load()),
                 static_cast<unsigned long long>(g_jobs.load()), static_cast<unsigned long long>(g_jobs_all.load()));
    for (std::size_t i = 0; i < vc.size() && i < 24; ++i)
        std::fprintf(stderr, "[bc5] exp 0451 (tag cz451):   edits %llu  %s\n", static_cast<unsigned long long>(vc[i].first), name(vc[i].second).c_str());
    for (std::size_t i = 0; i < vb.size() && i < 16; ++i)
        std::fprintf(stderr, "[bc5] exp 0451 (tag cz451):   first block of %llu pieces  %s\n", static_cast<unsigned long long>(vb[i].first), name(vb[i].second).c_str());
}
} // namespace ix451
SubmitResult Device::submit_impl(std::span<const std::uint32_t> ib, const policy::FilterOptions &opt,
''')

# ---- the pre-pass, before rc451 picks its pieces ----
sub("    std::vector<std::size_t> rc_r(rc451::on() ? pieces.size() : 0, ~std::size_t{0}); // exp 0451 (tag rc451): the REWIND handled in each piece\n",
    r'''    std::vector<char> ix_ok(pieces.size(), 0); // exp 0451 (tags ix451, cz451): pieces that will run in place
    if ((ix451::on() || ix451::census_on()) && opt.mapped && pieces.size() > 1) {
        policy::FilterOptions ix_o = fopt;
        ix_o.stat_sample_va = 0;
        std::vector<std::uint32_t> ix_buf;
        const bool ix_rec = ix451::census_on();
        for (std::size_t k = 1; k < pieces.size(); ++k) {
            const Piece &pc = pieces[k];
            ix451::g_pieces++;
            ix_buf.assign(pc.n, 0);
            policy::FilterStats ix_st;
            policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(pc.src, pc.n), std::span<std::uint32_t>(ix_buf), ix_o, ix_st);
            std::uint32_t ix_blk = 0;
            if (!ix451::piece_ok(pc.src, pc.n, ix_buf.data(), ix_blk, ix_rec)) {
                if (ix_rec) { std::lock_guard<std::mutex> lk(ix451::g_mu); ix451::g_blk[ix_blk]++; }
                continue;
            }
            if (cs_stack || !sc439_pb[k].empty()) { ix451::g_extra++; continue; }
            if (!opt.mapped(reinterpret_cast<std::uint64_t>(pc.src), static_cast<std::uint64_t>(pc.n) * 4u)) { ix451::g_unmapped++; continue; }
            ix_ok[k] = 1;
        }
        for (bool again = true; again;) { // its IB packets before a REWIND with VALID clear must reach eligible pieces
            again = false;
            for (std::size_t k = 1; k < pieces.size(); ++k) {
                if (!ix_ok[k]) continue;
                const std::uint32_t *s = pieces[k].src;
                const std::size_t sn = pieces[k].n;
                for (std::size_t i = 0; i < sn;) {
                    const std::uint32_t h = s[i], type = h >> 30;
                    std::size_t len = 1;
                    if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fffu; len = c == 0x3fff ? 1 : c + 2; }
                    if (i + len > sn) break;
                    const std::uint32_t op = (h >> 8) & 0xffu;
                    if (type == 3 && op == 0x59 && len >= 2 && (s[i + 1] & 0x80000000u) == 0) break; // the CP's from here on
                    if (type == 3 && (op == 0x3f || op == 0x33) && len >= 4) {
                        const std::uint64_t a = (static_cast<std::uint64_t>(s[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(s[i + 2] & 0xffu) << 32);
                        const std::size_t tn = s[i + 3] & 0xfffffu;
                        bool ok = false;
                        for (std::size_t q = 1; q < pieces.size(); ++q)
                            if (reinterpret_cast<std::uint64_t>(pieces[q].src) == a && pieces[q].n == tn) { ok = ix_ok[q] != 0; break; }
                        if (!ok) { ix_ok[k] = 0; ix451::g_reach++; again = true; break; }
                    }
                    i += len;
                }
            }
        }
        for (std::size_t k = 1; k < pieces.size(); ++k)
            if (ix_ok[k]) { ix451::g_elig++; if (ix451::waits_itself(pieces[k].src, pieces[k].n)) ix451::g_wait++; }
        if (ix_rec) ix451::maybe_print();
        if (!ix451::on()) std::fill(ix_ok.begin(), ix_ok.end(), 0); // the census alone changes nothing
    }
    std::vector<std::size_t> rc_r(rc451::on() ? pieces.size() : 0, ~std::size_t{0}); // exp 0451 (tag rc451): the REWIND handled in each piece
''')
sub("            if (rr == ~std::size_t{0}) continue;\n",
    "            if (rr == ~std::size_t{0}) continue;\n            if (k < ix_ok.size() && ix_ok[k]) continue; // exp 0451 (tag ix451): the CP waits at it itself\n")

# ---- ip448's decision ----
sub("            if (pc.out_n != 0 || !sc439_pb[k].empty()) { ip_extra++; continue; }\n",
    r'''            if (k < ix_ok.size() && ix_ok[k]) { // exp 0451 (tag ix451): re-checked against the real filter's output
                std::uint32_t ix_b = 0;
                if (pc.out_n == 0 && sc439_pb[k].empty() && ix451::piece_ok(pc.src, pc.n, dst + pc.off, ix_b, false)) { inplace[k] = 1; continue; }
                ix451::g_mismatch++;
            }
            if (pc.out_n != 0 || !sc439_pb[k].empty()) { ip_extra++; continue; }
''')
sub(r'''                    const std::uint32_t op = (h >> 8) & 0xff;
                    if (type == 3 && (op == 0x3f || op == 0x33) && len >= 4) {
                        const std::uint64_t a = (static_cast<std::uint64_t>(s[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(s[i + 2] & 0xffu) << 32);
                        const std::size_t tn = s[i + 3] & 0xfffffu;
                        bool ok = false;
                        for (std::size_t t = 1; t < pieces.size(); ++t)''',
    r'''                    const std::uint32_t op = (h >> 8) & 0xff;
                    if (type == 3 && op == 0x59 && len >= 2 && (s[i + 1] & 0x80000000u) == 0 && k < ix_ok.size() && ix_ok[k]) break; // exp 0451 (tag ix451)
                    if (type == 3 && (op == 0x3f || op == 0x33) && len >= 4) {
                        const std::uint64_t a = (static_cast<std::uint64_t>(s[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(s[i + 2] & 0xffu) << 32);
                        const std::size_t tn = s[i + 3] & 0xfffffu;
                        bool ok = false;
                        for (std::size_t t = 1; t < pieces.size(); ++t)''')
sub("        std::uint64_t now_in = 0;\n        for (std::size_t k = 1; k < pieces.size(); ++k) now_in += inplace[k] ? 1 : 0;\n",
    r'''        std::uint64_t now_in = 0;
        for (std::size_t k = 1; k < pieces.size(); ++k) now_in += inplace[k] ? 1 : 0;
        if (ix451::on()) { // exp 0451 (tag ix451)
            std::size_t ix_all = 0;
            for (std::size_t k = 1; k < pieces.size(); ++k) {
                if (k < ix_ok.size() && ix_ok[k] && !inplace[k]) ix451::g_demoted++;
                ix_all += inplace[k] ? 1 : 0;
            }
            ix451::g_inplace += now_in;
            ix451::g_jobs++;
            if (ix_all + 1 == pieces.size()) ix451::g_jobs_all++;
        }
''')
open(out, "wb").write(t.encode("utf-8"))
print("ix451b/cz451b: pieces run in place with native REWIND (BC5_0451_INPLACE=1); the census (BC5_0451_INPLACE_CENSUS=1)")
