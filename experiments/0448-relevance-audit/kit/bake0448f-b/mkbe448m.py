#!/usr/bin/env python3
# bake 0448f kitRm, the backend part (tags ip448, pm448, rl448): three candidate fixes in the backend export's
# src/direct.cpp (9feb714c) and src/policy.cpp (06922dd8), each with its own word, on unless "0" (the new behaviour);
# "=0" gives today's.
# - ip448 (BC5_0448_IB_INPLACE, direct.cpp): an IB the submitted buffer calls or chains to (a "piece") runs from the
#   guest's own memory, as the console's CP reads it, instead of from BC5's scratch copy taken at submit, when the
#   filter left it exactly as it is (no packet dropped or rewritten, no block or restore added), the GPU has its whole
#   range mapped, and every IB it calls in turn runs in place too (its packets are the guest's, never re-pointed).
#   Otherwise the copy runs, as today. One line at powers of two counts pieces in place and copied, and why copied.
#   Not in place, by construction: the submitted root itself (the unit hands the backend a host buffer: an acb with its
#   CS prefix, a dcb chain or piece), which the unit builds; that is the next step (see the kit's README).
# - pm448 (BC5_0448_PM4_PASS, policy.cpp): CONTEXT_REG_RMW (0x51), PREAMBLE_CNTL (0x4a) and a SET_SH_REG of the single
#   register 0x2e80 pass instead of being NOP-ed by the table (pm4-policy.tsv's default-op drop, 0x4a drop, 0x2e80
#   drop). The table is unchanged; the code overrides its verdict for these three.
# - rl448 (BC5_0448_REL_L2, policy.cpp): RELEASE_MEM's data write keeps the guest's DST_SEL (TC_L2) instead of being
#   rewritten to MEM (uc439/rm448). With "=0" the rewrite comes back (and BC5_0439_REL_DST_MEM=0 still turns it off).
#   mkbe448m.py <export or kit be-changed dir> <out dir>
import hashlib, os, sys

S, O = sys.argv[1], sys.argv[2]


def load(rel, want):
    raw = open(os.path.join(S, rel), 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (rel, 'not ' + want)
    return raw.decode('utf-8')


def save(rel, s):
    p = os.path.join(O, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    out = s.encode('utf-8')
    open(p, 'wb').write(out)
    print(p, hashlib.md5(out).hexdigest()[:8])


def rep(s, a, b, count=1):
    assert s.count(a) == count, (a[:80], s.count(a))
    return s.replace(a, b)


# ---- policy.cpp ----
p = load('src/policy.cpp', '06922dd8')
p = rep(p, '''std::size_t filter(const Policy &policy, std::span<const std::uint32_t> src,
                   std::span<std::uint32_t> out, const FilterOptions &opt, FilterStats &stats) {
''', '''// exp 0448 (tag pm448): BC5_0448_PM4_PASS, on unless "0": CONTEXT_REG_RMW 0x51, PREAMBLE_CNTL 0x4a and SET_SH_REG of the single
// register 0x2e80 pass instead of the table's drop (mkbe448m.py)
static bool pm448_pass() {
    static const bool v = [] {
        const char *e = std::getenv("BC5_0448_PM4_PASS");
        const bool b = !(e != nullptr && e[0] == '0' && e[1] == 0);
        std::fprintf(stderr, "[bc5] exp 0448 (tag pm448): BC5_0448_PM4_PASS=%d (1: CONTEXT_REG_RMW, PREAMBLE_CNTL and SH register 0x2e80 pass)\\n", b ? 1 : 0);
        return b;
    }();
    return v;
}
// exp 0448 (tag rl448): BC5_0448_REL_L2, on unless "0": RELEASE_MEM keeps the guest's DST_SEL (TC_L2) (mkbe448m.py)
static bool rl448_keep_l2() {
    static const bool v = [] {
        const char *e = std::getenv("BC5_0448_REL_L2");
        const bool b = !(e != nullptr && e[0] == '0' && e[1] == 0);
        std::fprintf(stderr, "[bc5] exp 0448 (tag rl448): BC5_0448_REL_L2=%d (1: RELEASE_MEM data writes keep DST_SEL TC_L2)\\n", b ? 1 : 0);
        return b;
    }();
    return v;
}
std::size_t filter(const Policy &policy, std::span<const std::uint32_t> src,
                   std::span<std::uint32_t> out, const FilterOptions &opt, FilterStats &stats) {
''')
p = rep(p, '''        Verdict v = policy.packet(&src[i], len);
        const auto opcode3 = static_cast<std::uint8_t>((header >> 8) & 0xff);
''', '''        Verdict v = policy.packet(&src[i], len);
        const auto opcode3 = static_cast<std::uint8_t>((header >> 8) & 0xff);
        if (v == Verdict::Drop && type == 3 && pm448_pass()) { // exp 0448 (tag pm448)
            std::uint32_t set_base = 0;
            if (opcode3 == 0x51 || opcode3 == 0x4a) v = Verdict::Pass;
            else if (len == 3 && is_plain_set(opcode3, set_base) && set_base + (src[i + 1] & 0xffffu) == 0x2e80u) v = Verdict::Pass;
        }
''')
p = rep(p, '''                if (dst_mem && ((out[i + 2] >> 29) & 7) != 0 && ((out[i + 2] >> 16) & 3) == 1) {''',
        '''                if (dst_mem && !rl448_keep_l2() && ((out[i + 2] >> 29) & 7) != 0 && ((out[i + 2] >> 16) & 3) == 1) { // exp 0448 (tag rl448)''')
save('src/policy.cpp', p)

# ---- direct.cpp ----
d = load('src/direct.cpp', '9feb714c')
d = rep(d, '''    // Point the surviving INDIRECT_BUFFER packets at the scratch copies.
    std::size_t ib_cut = 0, ib_cut_chain = 0; // exp 0439 (tag ib439): IBs NOP-ed here, logged below (diagnosis)
''', '''    // exp 0448 (tag ip448): BC5_0448_IB_INPLACE, on unless "0": a piece the filter left exactly as it is, mapped for the GPU,
    // whose own IB packets all reach pieces that run in place too, is run from the guest's memory (mkbe448m.py)
    static const bool ip448 = [] {
        const char *e = std::getenv("BC5_0448_IB_INPLACE");
        const bool b = !(e != nullptr && e[0] == '0' && e[1] == 0);
        std::fprintf(stderr, "[bc5] exp 0448 (tag ip448): BC5_0448_IB_INPLACE=%d (1: unchanged pieces run from the guest's memory)\\n", b ? 1 : 0);
        return b;
    }();
    static std::atomic<std::uint64_t> ip_in{0}, ip_changed{0}, ip_unmapped{0}, ip_called{0}, ip_extra{0}, ip_jobs{0};
    std::vector<char> inplace(pieces.size(), 0);
    if (ip448 && opt.mapped && pieces.size() > 1) {
        for (std::size_t k = 1; k < pieces.size(); ++k) {
            const Piece &pc = pieces[k];
            if (pc.out_n != 0 || !sc439_pb[k].empty()) { ip_extra++; continue; }
            if (std::memcmp(dst + pc.off, pc.src, pc.n * sizeof(std::uint32_t)) != 0) { ip_changed++; continue; }
            if (!opt.mapped(reinterpret_cast<std::uint64_t>(pc.src), static_cast<std::uint64_t>(pc.n) * 4u)) { ip_unmapped++; continue; }
            inplace[k] = 1;
        }
        for (bool again = true; again;) { // a piece in place keeps the guest's IB packets: each must reach a piece in place
            again = false;
            for (std::size_t k = 1; k < pieces.size(); ++k) {
                if (!inplace[k]) continue;
                const std::uint32_t *s = pieces[k].src;
                const std::size_t sn = pieces[k].n;
                for (std::size_t i = 0; i < sn;) {
                    const std::uint32_t h = s[i];
                    const std::uint32_t type = h >> 30;
                    std::size_t len = 1;
                    if (type == 3 || type == 0) { const std::uint32_t count = (h >> 16) & 0x3fff; len = count == 0x3fff ? 1 : count + 2; }
                    if (i + len > sn) break;
                    const std::uint32_t op = (h >> 8) & 0xff;
                    if (type == 3 && (op == 0x3f || op == 0x33) && len >= 4) {
                        const std::uint64_t a = (static_cast<std::uint64_t>(s[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(s[i + 2] & 0xffu) << 32);
                        const std::size_t tn = s[i + 3] & 0xfffffu;
                        bool ok = false;
                        for (std::size_t t = 1; t < pieces.size(); ++t)
                            if (reinterpret_cast<std::uint64_t>(pieces[t].src) == a && pieces[t].n == tn) { ok = inplace[t] != 0; break; }
                        if (!ok) { inplace[k] = 0; ip_called++; again = true; break; }
                    }
                    i += len;
                }
            }
        }
        std::uint64_t now_in = 0;
        for (std::size_t k = 1; k < pieces.size(); ++k) now_in += inplace[k] ? 1 : 0;
        ip_in += now_in;
        const std::uint64_t j = ++ip_jobs;
        if ((j & (j - 1)) == 0)
            std::fprintf(stderr, "[bc5] exp 0448 (tag ip448): %llu jobs with pieces: %llu pieces run in place; copied: %llu changed by the filter, %llu not GPU-mapped, %llu with a block or restore, %llu calling a copied piece\\n",
                         static_cast<unsigned long long>(j), static_cast<unsigned long long>(ip_in.load()), static_cast<unsigned long long>(ip_changed.load()),
                         static_cast<unsigned long long>(ip_unmapped.load()), static_cast<unsigned long long>(ip_extra.load()), static_cast<unsigned long long>(ip_called.load()));
    }
    // Point the surviving INDIRECT_BUFFER packets at the scratch copies.
    std::size_t ib_cut = 0, ib_cut_chain = 0; // exp 0439 (tag ib439): IBs NOP-ed here, logged below (diagnosis)
''')
d = rep(d, '''                for (const Piece &q : pieces) {
                    if (reinterpret_cast<std::uint64_t>(q.src) == a && q.n == n) {
                        const std::uint64_t va = impl_->slots[impl_->cur].va + q.off * 4;''', '''                for (const Piece &q : pieces) {
                    if (reinterpret_cast<std::uint64_t>(q.src) == a && q.n == n) {
                        if (inplace[static_cast<std::size_t>(&q - pieces.data())]) { // exp 0448 (tag ip448): the guest's own address stays
                            found = true;
                            break;
                        }
                        const std::uint64_t va = impl_->slots[impl_->cur].va + q.off * 4;''')
save('src/direct.cpp', d)
