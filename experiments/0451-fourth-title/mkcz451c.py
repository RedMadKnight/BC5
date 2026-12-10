# BC5 exp 0451 (tag cz451c): u53's backend part, direct.cpp after mkix451b.py (applied last). No host part.
# usage: python3 -I mkcz451c.py <direct.cpp after mkix451b.py> <out>
#
# Why (u52, RUNS.md): u52's census found every job's pieces blocked by a dropped WRITE_DATA, RELEASE_MEM and
# WAIT_REG_MEM64, but it printed only the headers. It also filtered each piece with the root IB's options, while the
# real piece filter (Device::submit_impl, "nested IBs") clears the root's drop/keep offset lists (pw439,
# BC5_0439_PIECE_WAITS) and, under BC5_0439_XQ_GFX / BC5_0439_XQ_ACB, keeps the memory waits whose writer the host
# finds ahead (xq448). The census could therefore block a piece for an edit the real pass never makes.
#
# cz451c (with BC5_0451_INPLACE_CENSUS=1, catcher, normal build; changes nothing that reaches the GPU):
#  1. Each piece is filtered for the census with the real piece filter's options (the same pw439/xq439/xq448 steps),
#     and also with u52's root options; the summary counts pieces blocked only under the root options, and the
#     reverse.
#  2. For each blocking packet (budget 6000 per run): the filter rule that changed it, read from the filter's own
#     counters (the piece filtered up to the packet and up to its end; the counters that moved name the rule;
#     "dropped" with no named counter = the policy table's verdict or the register catcher).
#  3. The first 3 examples of each (class, rule) pair, 150 at most, printed with the packet's full body (12 dwords at
#     most), the ring and the piece. For a memory wait also: its target, function, reference and mask, the value the
#     CPU reads there now, whether the offset is in the keep list, the host's xq448 test (the writer ahead), and the
#     writer search: packets that write the target (WRITE_DATA to memory, RELEASE_MEM, EVENT_WRITE_EOP, ATOMIC_MEM,
#     as the filter's own label_of) earlier in the same piece, later in it, and in the job's other pieces.
#  4. The summary every 10 s adds the (class, rule) counts.
# ix451 (BC5_0451_INPLACE) stays as in mkix451b.py; u53 runs with it off.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# ---- the recorder: blocking offsets of the piece being checked ----
sub('''                if (!accepted(c) && g_said.load() < 40) {
                    std::size_t f = 0;
                    while (f < len && s[i + f] == d[i + f]) ++f;
                    g_said++;
                    std::fprintf(stderr, "[bc5] exp 0451 (tag cz451): blocking edit: type %u op 0x%02x (%zu dwords), dword %zu 0x%08x -> 0x%08x\\n", type, op, len, f, f < len ? s[i + f] : 0u, f < len ? d[i + f] : 0u);
                }
''', '''                if (!accepted(c)) t_blk.emplace_back(static_cast<std::uint32_t>(i), c); // exp 0451 (tag cz451c)
''')

sub("// true when every difference between the title's words s and the filter's d is of an accepted kind\n",
    r'''// exp 0451 (tag cz451c): the blocking packets of the piece being checked, and the rules that changed them
inline thread_local std::vector<std::pair<std::uint32_t, std::uint32_t>> t_blk; // (offset, class)
inline std::atomic<std::uint64_t> g_ruled{0}, g_said2{0}, g_old_blocked{0}, g_old_only{0}, g_new_only{0};
inline std::map<std::pair<std::uint32_t, std::string>, std::uint64_t> g_rule; // under g_mu
inline std::string rule_of(const policy::FilterStats &a, const policy::FilterStats &z) {
    std::string r;
    auto f = [&](std::uint64_t x, std::uint64_t y, const char *n) { if (y != x) { if (!r.empty()) r += '+'; r += n; } };
    f(a.unmapped_drops, z.unmapped_drops, "unmapped");
    f(a.extra_drops, z.extra_drops, "extra_drop");
    f(a.reg_write_drops, z.reg_write_drops, "reg_write(DST_SEL 0)");
    f(a.unsatisfiable_wait_drops, z.unsatisfiable_wait_drops, "wait_not_written_in_IB(self_waits_only)");
    f(a.ring_ordered_waits, z.ring_ordered_waits, "wait_kept");
    f(a.gds_drops, z.gds_drops, "gds_drop");
    f(a.gds_rewrites, z.gds_rewrites, "gds_shadow");
    f(a.offset_drops, z.offset_drops, "drop_offsets");
    f(a.mec_indirect_drops, z.mec_indirect_drops, "mec_indirect_drop");
    f(a.mec_indirect_rewrites, z.mec_indirect_rewrites, "mec_indirect_rewrite");
    f(a.gfx_only_drops, z.gfx_only_drops, "gfx_only_on_compute");
    f(a.clear_state_rewrites, z.clear_state_rewrites, "clear_state");
    f(a.cs_done_rewrites, z.cs_done_rewrites, "cs_done_to_bottom_of_pipe");
    f(a.gcr_rewrites, z.gcr_rewrites, "gcr_clear");
    f(a.dma_sources, z.dma_sources, "dma_source");
    f(a.int_sel_rewrites, z.int_sel_rewrites, "int_sel");
    f(a.context_control_rewrites, z.context_control_rewrites, "context_control");
    f(a.cu_mask_rewrites, z.cu_mask_rewrites, "cu_mask");
    f(a.dispatch_rewrites, z.dispatch_rewrites, "dispatch_ordered_append");
    f(a.truncated, z.truncated, "truncated");
    if (r.empty()) {
        if (z.dropped != a.dropped) r = "dropped:table_verdict_or_reg_catch";
        else if (z.rewritten != a.rewritten) r = "rewritten:table_or_unnamed";
        else if (z.split != a.split) r = "split";
        else r = "unnamed";
    }
    return r;
}
inline std::uint64_t cz_label_of(const std::uint32_t *p, std::size_t len, std::uint32_t op) { // as policy.cpp's label_of
    auto a = [&](std::size_t lo, std::size_t hi) { return (static_cast<std::uint64_t>(p[lo]) & ~3ull) | (static_cast<std::uint64_t>(p[hi] & 0xffffu) << 32); };
    const std::uint32_t dst_sel = len >= 2 ? (p[1] >> 8) & 0xfu : 0u;
    switch (op) {
    case 0x37: return (len >= 4 && (dst_sel == 1 || dst_sel == 2 || dst_sel == 5)) ? a(2, 3) : 0;
    case 0x49: return len >= 6 ? a(3, 4) : 0;
    case 0x47: return len >= 4 ? a(2, 3) : 0;
    case 0x1e: return len >= 4 ? a(2, 3) : 0;
    default: return 0;
    }
}
inline std::size_t cz_len(const std::uint32_t *s, std::size_t i, std::size_t n) {
    const std::uint32_t h = s[i], type = h >> 30;
    std::size_t len = 1;
    if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fffu; len = c == 0x3fff ? 1 : c + 2; }
    return i + len > n ? n - i : len;
}
// the writers of label a in s[from, to): count, and the first three as "+offset op"
inline std::string cz_writers(const std::uint32_t *s, std::size_t n, std::size_t from, std::size_t to, std::uint64_t a, std::size_t &cnt) {
    std::string w;
    for (std::size_t i = 0; i < n && i < to;) {
        const std::size_t len = cz_len(s, i, n);
        if (i >= from && (s[i] >> 30) == 3 && cz_label_of(s + i, len, (s[i] >> 8) & 0xffu) == a) {
            if (cnt++ < 3) { char b[48]; std::snprintf(b, sizeof b, " +%zu op 0x%02x", i, (s[i] >> 8) & 0xffu); w += b; }
        }
        i += len;
    }
    return w;
}
template <class PV>
inline void explain(const PV &pieces, std::size_t k, const policy::FilterOptions &o, int ring, bool gfx,
                    const std::function<bool(std::uint64_t, std::uint64_t)> &mapped) {
    if (t_blk.empty()) return;
    const std::uint32_t *s = pieces[k].src;
    const std::size_t n = pieces[k].n;
    std::vector<std::uint32_t> b;
    for (const auto &[off, c] : t_blk) {
        if (g_ruled.fetch_add(1) >= 6000) return;
        const std::size_t len = cz_len(s, off, n);
        policy::FilterStats sa, sz;
        if (off != 0) { b.assign(off, 0); policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(s, off), std::span<std::uint32_t>(b), o, sa); }
        b.assign(off + len, 0);
        policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(s, off + len), std::span<std::uint32_t>(b), o, sz);
        const std::string rule = rule_of(sa, sz);
        bool say = false;
        {
            std::lock_guard<std::mutex> lk(g_mu);
            say = ++g_rule[{c, rule}] <= 3 && g_said2.load() < 150;
            if (say) g_said2++;
        }
        if (!say) continue;
        char body[160];
        std::size_t p = 0;
        for (std::size_t q = 0; q < len && q < 12 && p + 10 < sizeof body; ++q) p += static_cast<std::size_t>(std::snprintf(body + p, sizeof body - p, " %08x", s[off + q]));
        body[p] = 0;
        const std::uint32_t op = (s[off] >> 8) & 0xffu;
        std::fprintf(stderr, "[bc5] exp 0451 (tag cz451c): %s ring %d piece %zu (%zu dwords) +%u: op 0x%02x (%zu dwords) rule %s; body%s\n",
                     gfx ? "gfx" : "compute", ring, k, n, off, op, len, rule.c_str(), body);
        if ((s[off] >> 30) == 3 && (op == 0x3c || op == 0x93) && len >= 4) {
            const bool is64 = op == 0x93, mem = ((s[off + 1] >> 4) & 1u) != 0;
            const std::uint64_t a = (static_cast<std::uint64_t>(s[off + 2]) & ~3ull) | (static_cast<std::uint64_t>(s[off + 3] & 0xffffu) << 32);
            const std::uint64_t ref = is64 ? (len >= 6 ? s[off + 4] | (static_cast<std::uint64_t>(s[off + 5]) << 32) : 0) : (len >= 5 ? s[off + 4] : 0);
            const std::uint64_t mask = is64 ? (len >= 8 ? s[off + 6] | (static_cast<std::uint64_t>(s[off + 7]) << 32) : 0) : (len >= 6 ? s[off + 5] : 0);
            char cur[40] = "unmapped";
            if (mem && a != 0 && mapped && mapped(a, is64 ? 8 : 4)) {
                if (is64) std::snprintf(cur, sizeof cur, "0x%llx", static_cast<unsigned long long>(*reinterpret_cast<const volatile std::uint64_t *>(a)));
                else std::snprintf(cur, sizeof cur, "0x%x", *reinterpret_cast<const volatile std::uint32_t *>(a));
            }
            const bool kept = std::find(o.keep_wait_offsets.begin(), o.keep_wait_offsets.end(), off) != o.keep_wait_offsets.end();
            const auto &f = xq448_wait_ahead();
            const int ahead = mem && f ? (f(s + off, is64, ring) ? 1 : 0) : -1;
            std::size_t nb = 0, na = 0, no = 0;
            const std::string wb = cz_writers(s, n, 0, off, a, nb), wa = cz_writers(s, n, off + len, n, a, na);
            std::string wo;
            for (std::size_t q = 0; q < pieces.size(); ++q) {
                if (q == k) continue;
                std::size_t c1 = 0;
                const std::string w1 = cz_writers(pieces[q].src, pieces[q].n, 0, pieces[q].n, a, c1);
                if (c1 != 0 && no < 3) { char h[24]; std::snprintf(h, sizeof h, " piece %zu:", q); wo += h; wo += w1; }
                no += c1;
            }
            std::fprintf(stderr, "[bc5] exp 0451 (tag cz451c):   wait: mem %d label 0x%llx fn %u ref 0x%llx mask 0x%llx, CPU reads %s; keep list %d, xq448 writer ahead %d (-1 no test); "
                                 "writers in this piece before it %zu%s, after it %zu%s; in the job's other pieces %zu%s; self_waits_only %d\n",
                         mem ? 1 : 0, static_cast<unsigned long long>(a), s[off + 1] & 7u, static_cast<unsigned long long>(ref), static_cast<unsigned long long>(mask), cur,
                         kept ? 1 : 0, ahead, nb, wb.c_str(), na, wa.c_str(), no, wo.c_str(), o.self_waits_only ? 1 : 0);
        } else if ((s[off] >> 30) == 3) {
            const std::uint64_t a = cz_label_of(s + off, len, op);
            if (a != 0) {
                std::size_t nw = 0;
                for (std::size_t q = 0; q < pieces.size(); ++q) {
                    const std::uint32_t *ps = pieces[q].src;
                    const std::size_t pn = pieces[q].n;
                    for (std::size_t i = 0; i < pn;) { // memory waits on this label anywhere in the job
                        const std::size_t l2 = cz_len(ps, i, pn);
                        const std::uint32_t o2 = (ps[i] >> 8) & 0xffu;
                        if ((ps[i] >> 30) == 3 && (o2 == 0x3c || o2 == 0x93) && l2 >= 4 && ((ps[i + 1] >> 4) & 1u) != 0 &&
                            ((static_cast<std::uint64_t>(ps[i + 2]) & ~3ull) | (static_cast<std::uint64_t>(ps[i + 3] & 0xffffu) << 32)) == a) nw++;
                        i += l2;
                    }
                }
                std::fprintf(stderr, "[bc5] exp 0451 (tag cz451c):   writes label 0x%llx (dst_sel %u); memory waits on it in this job %zu\n",
                             static_cast<unsigned long long>(a), len >= 2 ? (s[off + 1] >> 8) & 0xfu : 0u, nw);
            }
        }
    }
}
// true when every difference between the title's words s and the filter's d is of an accepted kind
''')

# ---- the summary: (class, rule) counts and the u52 comparison ----
sub('''        std::fprintf(stderr, "[bc5] exp 0451 (tag cz451):   first block of %llu pieces  %s\\n", static_cast<unsigned long long>(vb[i].first), name(vb[i].second).c_str());
''', '''        std::fprintf(stderr, "[bc5] exp 0451 (tag cz451):   first block of %llu pieces  %s\\n", static_cast<unsigned long long>(vb[i].first), name(vb[i].second).c_str());
    { // exp 0451 (tag cz451c)
        std::vector<std::pair<std::uint64_t, std::pair<std::uint32_t, std::string>>> vr;
        { std::lock_guard<std::mutex> lk(g_mu); for (const auto &[kk, v] : g_rule) vr.emplace_back(v, kk); }
        std::sort(vr.begin(), vr.end(), [](const auto &x, const auto &y) { return x.first > y.first; });
        std::fprintf(stderr, "[bc5] exp 0451 (tag cz451c): pieces blocked under u52's root options %llu: only under them %llu, only under the piece options %llu; blocking packets ruled %llu\\n",
                     static_cast<unsigned long long>(g_old_blocked.load()), static_cast<unsigned long long>(g_old_only.load()),
                     static_cast<unsigned long long>(g_new_only.load()), static_cast<unsigned long long>(std::min<std::uint64_t>(g_ruled.load(), 6000)));
        for (std::size_t i = 0; i < vr.size() && i < 24; ++i)
            std::fprintf(stderr, "[bc5] exp 0451 (tag cz451c):   %llu  %s  rule %s\\n", static_cast<unsigned long long>(vr[i].first), name(vr[i].second.first).c_str(), vr[i].second.second.c_str());
    }
''')

# ---- the pre-pass: the piece filter's own options ----
sub('''        policy::FilterOptions ix_o = fopt;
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
''', '''        policy::FilterOptions ix_root = fopt; // u52's census options (the root's), kept for the comparison (cz451c)
        ix_root.stat_sample_va = 0;
        ix_root.mapped = opt.mapped; // the same answers, without fopt's record of touched ranges
        std::vector<std::uint32_t> ix_buf, ix_old;
        const bool ix_rec = ix451::census_on();
        for (std::size_t k = 1; k < pieces.size(); ++k) {
            const Piece &pc = pieces[k];
            ix451::g_pieces++;
            policy::FilterOptions ix_o = ix_root; // exp 0451 (tag cz451c): the options of the real piece filter below
            {
                static const int ix_pw = [] { const char *e = std::getenv("BC5_0439_PIECE_WAITS"); return e != nullptr && e[0] >= '1' && e[0] <= '2' && e[1] == 0 ? e[0] - '0' : 0; }();
                static const bool ix_xg = [] { const char *e = std::getenv("BC5_0439_XQ_GFX"); return e != nullptr && e[0] == '1' && e[1] == 0; }();
                static const bool ix_xa = [] { const char *e = std::getenv("BC5_0439_XQ_ACB"); return e != nullptr && e[0] == '1' && e[1] == 0; }();
                if (ix_pw >= 1) { ix_o.drop_offsets.clear(); ix_o.keep_wait_offsets.clear(); }
                if (ix_pw == 2) ix_o.self_waits_only = false;
                if ((ix_xg && ring == kGfxRing) || (ix_xa && ring != kGfxRing)) {
                    ix_o.drop_offsets.clear();
                    ix_o.keep_wait_offsets.clear();
                    if (xq448_wait_ahead()) ix_o.keep_wait_offsets = xq448_kept(pc.src, pc.n, ring);
                    else ix_o.self_waits_only = false;
                }
            }
            ix_buf.assign(pc.n, 0);
            policy::FilterStats ix_st;
            policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(pc.src, pc.n), std::span<std::uint32_t>(ix_buf), ix_o, ix_st);
            std::uint32_t ix_blk = 0;
            ix451::t_blk.clear();
            const bool ix_good = ix451::piece_ok(pc.src, pc.n, ix_buf.data(), ix_blk, ix_rec);
            if (ix_rec) { // exp 0451 (tag cz451c)
                ix_old.assign(pc.n, 0);
                policy::FilterStats ix_so;
                policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(pc.src, pc.n), std::span<std::uint32_t>(ix_old), ix_root, ix_so);
                std::uint32_t ix_ob = 0;
                const bool old_good = ix451::piece_ok(pc.src, pc.n, ix_old.data(), ix_ob, false);
                if (!old_good) ix451::g_old_blocked++;
                if (!old_good && ix_good) ix451::g_old_only++;
                if (old_good && !ix_good) ix451::g_new_only++;
                ix451::explain(pieces, k, ix_o, ring, ring == kGfxRing, opt.mapped);
            }
            if (!ix_good) {
''')

open(out, "wb").write(t.encode("utf-8"))
print("cz451c: the census with the piece filter's own options, each blocking packet's rule and body, the waits' writer search")
