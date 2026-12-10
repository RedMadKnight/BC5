# BC5 exp 0451 (tag os451): u73's backend part, backend/direct.cpp (after mkoa451b.py, applied last).
# usage: python3 -I mkos451b.py <direct.cpp> <out>
#
# u72a: the five CPU writes of the watched label were allow-listed RELEASE_MEMs ("filtered off the GPU there").
# Nothing in policy::filter NOPs a RELEASE_MEM to a mapped label: the table rewrites it (INT_SEL), it is not
# gfx-only, the continuation's options clear the drop offsets, and lm451's pre-scan (the same opt.mapped, every
# label operand of the IB and its pieces) made 0 mapping calls, so no label was unmapped. But the same guest address
# is run by continuations of 18 and of 49 dwords at different times (pm451): the title reuses its command memory.
# The replay runs after the job's fence and reads the guest buffer as it is then; the allow-list is by offset. So a
# packet the filter took off the GPU (say a marker WRITE_DATA to a register) can be replaced, at the same offset, by
# the title's next RELEASE_MEM, which the CPU then performs early. On u72a's first step-back the CPU wrote 0x4107,
# then the GPU released the older 0x402e, then the later job's in-place piece released 0x4107 again.
# os451 (catcher, on with oa451): every allow-listed packet keeps the reason the filter dropped it (one letter, as
# policy::filter's order: t truncated, T the table, d drop_draws, g gfx-only on a compute ring, o a root drop
# offset, w a dropped wait, G GDS, r a register WRITE_DATA, x extra_drop, m MEC indirect, u an unmapped operand,
# ? none of these) and a hash of its words at filter time. The host compares the hash with the guest's words at the
# replay (mkos451h.py). Fix BC5_0451_REPLAY_SAME_WORDS=1 (off in code): a packet whose words changed is not this
# job's packet and is not performed.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


sub("struct Rec { int kind = 0; const std::uint32_t *src = nullptr; std::uint32_t n = 0; std::vector<std::uint32_t> offs; std::uint32_t from = 0; };\n",
    "struct Rec { int kind = 0; const std::uint32_t *src = nullptr; std::uint32_t n = 0; std::vector<std::uint32_t> offs; std::uint32_t from = 0;\n"
    "             std::vector<std::uint32_t> hash; std::vector<std::uint8_t> why; }; // os451: per offset\n"
    "// exp 0451 (tag os451): see mkos451b.py\n"
    "inline std::uint32_t pk_len(const std::uint32_t *s, std::size_t i) {\n"
    "    const std::uint32_t h = s[i], type = h >> 30;\n"
    "    if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; return c == 0x3fff ? 1u : c + 2u; }\n"
    "    return 1u;\n"
    "}\n"
    "inline std::uint32_t pk_hash(const std::uint32_t *p, std::size_t len) {\n"
    "    std::uint32_t x = 2166136261u;\n"
    "    for (std::size_t k = 0; k < len; ++k) x = (x ^ p[k]) * 16777619u;\n"
    "    return x;\n"
    "}\n"
    "// why the filter dropped the packet at s[i] (n dwords in all), in policy::filter's order; '?' when no rule applies now\n"
    "inline std::uint8_t why(const std::uint32_t *s, std::size_t i, std::size_t n, const policy::FilterOptions &o) {\n"
    "    const std::uint32_t len = pk_len(s, i);\n"
    "    if (i + len > n) return 't';\n"
    "    const std::uint32_t h = s[i];\n"
    "    if ((h >> 30) != 3) return 'T';\n"
    "    const auto op = static_cast<std::uint8_t>((h >> 8) & 0xff);\n"
    "    if (policy::Policy::builtin().packet(&s[i], len) == policy::Verdict::Drop && op != 0x51 && op != 0x4a) return 'T';\n"
    "    if (o.drop_draws && policy::is_draw_or_dispatch(op)) return 'd';\n"
    "    if (o.compute_ring && policy::is_graphics_only(op, len)) return 'g';\n"
    "    if (std::find(o.drop_offsets.begin(), o.drop_offsets.end(), static_cast<std::uint32_t>(i)) != o.drop_offsets.end()) return 'o';\n"
    "    if (o.self_waits_only && (op == 0x3c || op == 0x93) && len >= 4) return 'w';\n"
    "    if (o.gds_shadow_va == 0 && o.drop_gds && policy::is_gds_access(&s[i], len)) return 'G';\n"
    "    if (op == 0x37 && len >= 2 && ((s[i + 1] >> 8) & 0xf) == 0) return 'r';\n"
    "    if (std::find(o.extra_drop.begin(), o.extra_drop.end(), op) != o.extra_drop.end()) return 'x';\n"
    "    if (o.mec_indirect_base != 0 && op == 0x16 && len == 4) return 'm';\n"
    "    if (o.mapped)\n"
    "        for (const auto &[a, bytes] : policy::memory_operands(&s[i], len))\n"
    "            if (!o.mapped(a, bytes == 0 ? 4 : bytes)) return 'u';\n"
    "    return '?';\n"
    "}\n"
    "inline std::atomic<std::uint64_t> g_why[128];\n"
    "inline std::atomic<std::uint64_t> g_why_n{0};\n"
    "inline void fill(Rec &r, const std::uint32_t *s, std::size_t n, const policy::FilterOptions &o) { // s: the words the filter read\n"
    "    r.hash.clear(), r.why.clear();\n"
    "    for (const std::uint32_t off : r.offs) {\n"
    "        const std::uint32_t len = off < n ? pk_len(s, off) : 1u;\n"
    "        const std::uint8_t w = off < n ? why(s, off, n, o) : static_cast<std::uint8_t>('t');\n"
    "        r.hash.push_back(off < n ? pk_hash(s + off, std::min<std::size_t>(len, n - off)) : 0u);\n"
    "        r.why.push_back(w);\n"
    "        g_why[w & 0x7f]++;\n"
    "        const std::uint32_t op = off < n ? (s[off] >> 8) & 0xffu : 0u;\n"
    "        const bool wr = off < n && (s[off] >> 30) == 3 && (op == 0x49 || op == 0x47 || op == 0x37 || op == 0x40 || op == 0x1e);\n"
    "        if (!wr) continue;\n"
    "        const std::uint64_t k = ++g_why_n;\n"
    "        if (k <= 16 || (k & (k - 1)) == 0) {\n"
    "            std::string c;\n"
    "            for (int q = 0; q < 128; ++q) if (g_why[q].load() != 0) { char b[32]; std::snprintf(b, sizeof b, \" %c:%llu\", q, static_cast<unsigned long long>(g_why[q].load())); c += b; }\n"
    "            std::fprintf(stderr, \"[bc5] exp 0451 (tag os451): the filter took a write op 0x%02x off the GPU at +%u of %p (kind %d), reason '%c', words [%08x %08x %08x %08x] (write #%llu; all reasons:%s)\\n\",\n"
    "                         op, off, static_cast<const void *>(s), r.kind, w, s[off], off + 1 < n ? s[off + 1] : 0u, off + 2 < n ? s[off + 2] : 0u, off + 3 < n ? s[off + 3] : 0u,\n"
    "                         static_cast<unsigned long long>(k), c.c_str());\n"
    "        }\n"
    "    }\n"
    "}\n")

# the continuation registry keeps the reason and the words' hash too
sub("struct C { std::size_t n = 0; std::vector<std::uint8_t> off; std::uint64_t gen = 0; };\n",
    "struct C { std::size_t n = 0; std::vector<std::uint8_t> off; std::uint64_t gen = 0; std::vector<std::uint32_t> hash; }; // os451: off holds the reason letter\n")
sub("inline void cont_reg(const std::uint32_t *gsrc, const std::uint32_t *live, const std::uint32_t *img, std::size_t n) {\n"
    "    C c;\n"
    "    c.n = n;\n"
    "    c.off.assign(n, 0);\n",
    "inline void cont_reg(const std::uint32_t *gsrc, const std::uint32_t *live, const std::uint32_t *img, std::size_t n, const policy::FilterOptions &o) {\n"
    "    C c;\n"
    "    c.n = n;\n"
    "    c.off.assign(n, 0);\n"
    "    c.hash.assign(n, 0);\n")
sub("        if (type == 3 && ((h >> 8) & 0xff) != 0x10 && !((img[i] >> 30) == 3 && ((img[i] >> 8) & 0xff) != 0x10)) c.off[i] = 1, ++k;\n",
    "        if (type == 3 && ((h >> 8) & 0xff) != 0x10 && !((img[i] >> 30) == 3 && ((img[i] >> 8) & 0xff) != 0x10)) {\n"
    "            Rec one; // os451: the reason and the words, as for a job's packet\n"
    "            one.kind = 2, one.offs.push_back(static_cast<std::uint32_t>(i));\n"
    "            fill(one, live, n, o);\n"
    "            c.off[i] = static_cast<std::uint8_t>(one.why[0] != 0 ? one.why[0] : 1), c.hash[i] = one.hash[0], ++k;\n"
    "        }\n")
sub("        if (oa451::on()) oa451::cont_reg(pc.src, live.data(), img.data() + (off[j] - kD), pc.n); // exp 0451 (tag oa451): what this continuation's filter took off the GPU\n",
    "        if (oa451::on()) oa451::cont_reg(pc.src, live.data(), img.data() + (off[j] - kD), pc.n, o); // exp 0451 (tag oa451): what this continuation's filter took off the GPU\n")
sub("extern \"C\" int bc5_oa451_cont(const std::uint32_t *p) {\n",
    "// exp 0451 (tag os451): as bc5_oa451_cont, with the reason and the words' hash at the continuation's filter\n"
    "extern \"C\" int bc5_os451_cont(const std::uint32_t *p, std::uint32_t *hash, std::uint8_t *why) {\n"
    "    if (!oa451::on()) return -1;\n"
    "    std::lock_guard<std::mutex> lk(oa451::g_mu);\n"
    "    auto it = oa451::g_c.upper_bound(p);\n"
    "    if (it == oa451::g_c.begin()) return -1;\n"
    "    --it;\n"
    "    if (p < it->first || p >= it->first + it->second.n) return -1;\n"
    "    const std::size_t i = static_cast<std::size_t>(p - it->first);\n"
    "    if (it->second.off[i] == 0) return 0;\n"
    "    *hash = it->second.hash[i], *why = it->second.off[i];\n"
    "    return 1;\n"
    "}\n"
    "extern \"C\" int bc5_oa451_cont(const std::uint32_t *p) {\n")

# the IB's own: reasons and hashes from the words the filter read (the flat copy when flattened)
sub("                if (s == 0 || !rc.offs.empty()) oa451::t_recs.push_back(std::move(rc));\n            }\n        }\n",
    "                if (s == 0 || !rc.offs.empty()) oa451::t_recs.push_back(std::move(rc));\n            }\n        }\n"
    "        for (auto &rc : oa451::t_recs) { // exp 0451 (tag os451)\n"
    "            std::size_t base = 0;\n"
    "            if (!flat_segs.empty())\n"
    "                for (const auto &fs : flat_segs) if ((rc.kind == 0 && fs.off == flat_segs[0].off) || (rc.kind == 1 && fs.src == rc.src)) { base = fs.off; break; }\n"
    "            if (base < ib.size()) oa451::fill(rc, ib.data() + base, std::min<std::size_t>(rc.n, ib.size() - base), fopt);\n"
    "        }\n")

# pieces: reasons and hashes with the piece's own options, kept until the list is final
sub("inline thread_local std::vector<std::vector<std::uint32_t>> t_piece; // per piece: what the filter NOP-ed in its copy\n",
    "inline thread_local std::vector<std::vector<std::uint32_t>> t_piece; // per piece: what the filter NOP-ed in its copy\n"
    "inline thread_local std::vector<Rec> t_piece_os; // os451: the same with reasons and hashes\n")
sub("            oa451::complement(pc.src, pc.n, ex, oa451::t_piece[k]);\n",
    "            oa451::complement(pc.src, pc.n, ex, oa451::t_piece[k]);\n"
    "            if (oa451::t_piece_os.size() < pieces.size()) oa451::t_piece_os.resize(pieces.size());\n"
    "            oa451::t_piece_os[k].offs = oa451::t_piece[k];\n"
    "            oa451::fill(oa451::t_piece_os[k], pc.src, pc.n, nested_opt); // exp 0451 (tag os451)\n")
sub("            for (const std::uint32_t o : oa451::t_piece[k])\n"
    "                if (o < cut) rc.offs.push_back(o);\n",
    "            for (std::size_t q = 0; q < oa451::t_piece[k].size(); ++q) {\n"
    "                const std::uint32_t o = oa451::t_piece[k][q];\n"
    "                if (o >= cut) continue;\n"
    "                rc.offs.push_back(o);\n"
    "                const bool have = k < oa451::t_piece_os.size() && q < oa451::t_piece_os[k].hash.size(); // os451\n"
    "                rc.hash.push_back(have ? oa451::t_piece_os[k].hash[q] : 0u);\n"
    "                rc.why.push_back(have ? oa451::t_piece_os[k].why[q] : static_cast<std::uint8_t>('?'));\n"
    "            }\n")
sub("        oa451::t_piece.clear();\n    }\n    if (lt451::on()) {",
    "        oa451::t_piece.clear();\n        oa451::t_piece_os.clear();\n    }\n    if (lt451::on()) {")

# the host takes hashes and reasons before the list is cleared
sub("    for (const auto &r : oa451::t_recs) cb(ctx, r.kind, r.src, r.n, r.offs.data(), r.offs.size(), r.from);\n    oa451::t_recs.clear();\n",
    "    for (const auto &r : oa451::t_recs) cb(ctx, r.kind, r.src, r.n, r.offs.data(), r.offs.size(), r.from);\n")
sub("namespace rk451 { // exp 0451 (tag rk451): see mkrk451b.py\n",
    "// exp 0451 (tag os451): the same records' hashes and reasons, in the same order (after bc5_oa451_take), then cleared\n"
    "extern \"C\" void bc5_os451_take(void (*cb)(void *, std::size_t, const std::uint32_t *, const std::uint8_t *, std::size_t), void *ctx) {\n"
    "    for (std::size_t q = 0; q < oa451::t_recs.size(); ++q) {\n"
    "        const auto &r = oa451::t_recs[q];\n"
    "        cb(ctx, q, r.hash.data(), r.why.data(), std::min(r.hash.size(), r.why.size()));\n"
    "    }\n"
    "    oa451::t_recs.clear();\n"
    "}\n"
    "namespace rk451 { // exp 0451 (tag rk451): see mkrk451b.py\n")

open(out, "wb").write(t.encode("utf-8"))
print("os451b: each allow-listed packet's reason and words at filter time")
