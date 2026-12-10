# BC5 exp 0451 (tag oa451): u72's backend part, backend/direct.cpp (after mkns451b.py, applied last).
# usage: python3 -I mkoa451b.py <direct.cpp> <out>
#
# The order (2026-12-08, third recurrence of the step-backs): invert the soft CP's replay rule. rk451, nr451 and
# ns451 each excluded one more class of GPU-run packets from the CPU replay and each leaked (u71a: 33 step-backs,
# the RELEASE_MEM of an in-place piece performed again by a dcb replay on bc5-cq0). On the PS5 the CPU never performs
# a command buffer's packets; only the CP does. So with BC5_0451_REPLAY_ONLY_OFFGPU=1 (off in code) the replay
# performs a packet ONLY if BC5's filter positively took it off the GPU image of that job. Everything else is the
# GPU's, whatever the marks or registries say.
# This file builds the allow-list at filter time, per job (thread-local, handed to the host with the submit's result
# by bc5_oa451_take, on the submitting thread, before the marks leave it):
#   kind 0: the IB's own packets the filter NOP-ed (policy::filter's drops: table, root drop offsets, unsatisfiable
#           waits, register-destination WRITE_DATA, GDS, unmapped, gfx-only on compute, truncation), in the same
#           offsets as r.executed_offsets (split by fl439's flat segments the same way);
#   kind 1: the same for every job piece copied into the image (the complement of its `ex`, i.e. what the filter
#           NOP-ed); a piece the GPU runs in place (ip448/ix451) has none; a piece whose tail after a REWIND is
#           hooked to a continuation (rc451, dh451) or chained natively (rn451) has none at or past the REWIND;
#   kind 2: that tail range: the continuation's own filter decides (bc5_oa451_cont).
# Continuations are filtered later, on the poller: each piece's NOP-ed packets go into a registry by guest address
# (the latest build of a piece wins), read only for kind-2 ranges.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


sub("namespace rk451 { // exp 0451 (tag rk451): see mkrk451b.py\n",
    "namespace oa451 { // exp 0451 (tag oa451): see mkoa451b.py; the replay's allow-list, built at filter time\n"
    "inline bool on() {\n"
    "    static const bool b = [] {\n"
    "        const char *e = std::getenv(\"BC5_0451_REPLAY_ONLY_OFFGPU\");\n"
    "        const bool v = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag oa451): BC5_0451_REPLAY_ONLY_OFFGPU=%d (1: the host's replay performs only the packets BC5's filter took off the GPU image of the job; every other packet is the GPU's)\\n\", v ? 1 : 0);\n"
    "        return v;\n"
    "    }();\n"
    "    return b;\n"
    "}\n"
    "struct Rec { int kind = 0; const std::uint32_t *src = nullptr; std::uint32_t n = 0; std::vector<std::uint32_t> offs; std::uint32_t from = 0; };\n"
    "inline thread_local std::vector<Rec> t_recs; // this submit's list, taken by the host (bc5_oa451_take)\n"
    "inline thread_local std::vector<std::vector<std::uint32_t>> t_piece; // per piece: what the filter NOP-ed in its copy\n"
    "inline std::atomic<std::uint64_t> g_jobs{0}, g_offs{0}, g_tails{0}, g_inplace{0}, g_c_reg{0}, g_c_off{0}, g_c_hit{0}, g_c_gpu{0}, g_c_miss{0};\n"
    "// the type-3 packets of src (not NOPs) that are not in ex (ascending): what the filter took off the GPU\n"
    "inline void complement(const std::uint32_t *src, std::size_t n, const std::vector<std::uint32_t> &ex, std::vector<std::uint32_t> &offs) {\n"
    "    std::size_t e = 0;\n"
    "    for (std::size_t i = 0; i < n;) {\n"
    "        const std::uint32_t h = src[i], type = h >> 30;\n"
    "        std::size_t len = 1;\n"
    "        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }\n"
    "        else if (type == 1) break;\n"
    "        if (type == 3 && ((h >> 8) & 0xff) != 0x10) {\n"
    "            while (e < ex.size() && ex[e] < i) ++e;\n"
    "            if (e >= ex.size() || ex[e] != i) offs.push_back(static_cast<std::uint32_t>(i));\n"
    "        }\n"
    "        i += len;\n"
    "    }\n"
    "}\n"
    "struct C { std::size_t n = 0; std::vector<std::uint8_t> off; std::uint64_t gen = 0; };\n"
    "inline std::mutex g_mu;\n"
    "inline std::map<const std::uint32_t *, C> g_c; // under g_mu: a continuation piece's guest start -> what its filter NOP-ed\n"
    "inline std::deque<std::pair<const std::uint32_t *, std::uint64_t>> g_order; // under g_mu\n"
    "inline std::uint64_t g_gen = 0; // under g_mu\n"
    "inline void cont_reg(const std::uint32_t *gsrc, const std::uint32_t *live, const std::uint32_t *img, std::size_t n) {\n"
    "    C c;\n"
    "    c.n = n;\n"
    "    c.off.assign(n, 0);\n"
    "    std::uint64_t k = 0;\n"
    "    for (std::size_t i = 0; i < n;) {\n"
    "        const std::uint32_t h = live[i], type = h >> 30;\n"
    "        std::size_t len = 1;\n"
    "        if (type == 3 || type == 0) { const std::uint32_t q = (h >> 16) & 0x3fff; len = q == 0x3fff ? 1 : q + 2; }\n"
    "        else if (type == 1) break;\n"
    "        if (type == 3 && ((h >> 8) & 0xff) != 0x10 && !((img[i] >> 30) == 3 && ((img[i] >> 8) & 0xff) != 0x10)) c.off[i] = 1, ++k;\n"
    "        i += len;\n"
    "    }\n"
    "    g_c_reg++;\n"
    "    g_c_off += k;\n"
    "    std::lock_guard<std::mutex> lk(g_mu);\n"
    "    c.gen = ++g_gen;\n"
    "    g_order.push_back({gsrc, c.gen});\n"
    "    g_c[gsrc] = std::move(c);\n"
    "    while (g_order.size() > 65536) {\n"
    "        const auto [s, g] = g_order.front();\n"
    "        g_order.pop_front();\n"
    "        auto it = g_c.find(s);\n"
    "        if (it != g_c.end() && it->second.gen == g) g_c.erase(it);\n"
    "    }\n"
    "}\n"
    "} // namespace oa451\n"
    "// the host's soft CP, for a packet in a tail hooked to a continuation: 1 the continuation's filter took it off the GPU,\n"
    "// 0 the GPU runs it, -1 in no registered continuation piece\n"
    "extern \"C\" int bc5_oa451_cont(const std::uint32_t *p) {\n"
    "    if (!oa451::on()) return -1;\n"
    "    std::lock_guard<std::mutex> lk(oa451::g_mu);\n"
    "    auto it = oa451::g_c.upper_bound(p);\n"
    "    if (it == oa451::g_c.begin()) return oa451::g_c_miss++, -1;\n"
    "    --it;\n"
    "    if (p < it->first || p >= it->first + it->second.n) return oa451::g_c_miss++, -1;\n"
    "    if (it->second.off[static_cast<std::size_t>(p - it->first)] != 0) return oa451::g_c_hit++, 1;\n"
    "    return oa451::g_c_gpu++, 0;\n"
    "}\n"
    "// the host, on the submitting thread right after the submit: this job's allow-list (then cleared)\n"
    "extern \"C\" void bc5_oa451_take(void (*cb)(void *, int, const std::uint32_t *, std::uint32_t, const std::uint32_t *, std::size_t, std::uint32_t), void *ctx) {\n"
    "    for (const auto &r : oa451::t_recs) cb(ctx, r.kind, r.src, r.n, r.offs.data(), r.offs.size(), r.from);\n"
    "    oa451::t_recs.clear();\n"
    "    const std::uint64_t j = ++oa451::g_jobs;\n"
    "    if (j <= 4 || (j & (j - 1)) == 0)\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag oa451): job #%llu taken: allow-listed packets %llu in all, tails to continuations %llu, in-place pieces %llu; continuation pieces %llu (%llu packets off the GPU), lookups hit %llu, GPU %llu, unregistered %llu\\n\",\n"
    "                     static_cast<unsigned long long>(j), static_cast<unsigned long long>(oa451::g_offs.load()), static_cast<unsigned long long>(oa451::g_tails.load()),\n"
    "                     static_cast<unsigned long long>(oa451::g_inplace.load()), static_cast<unsigned long long>(oa451::g_c_reg.load()), static_cast<unsigned long long>(oa451::g_c_off.load()),\n"
    "                     static_cast<unsigned long long>(oa451::g_c_hit.load()), static_cast<unsigned long long>(oa451::g_c_gpu.load()), static_cast<unsigned long long>(oa451::g_c_miss.load()));\n"
    "}\n"
    "namespace rk451 { // exp 0451 (tag rk451): see mkrk451b.py\n")

# continuations: what each piece's filter NOP-ed, by guest address
sub("        if (rk451::on() || pi451::env1(\"BC5_0451_LABEL_WRITERS\")) { // exp 0451 (tag rk451): what of this piece the GPU runs, for the soft CP's replay (lb451 too)\n",
    "        if (oa451::on()) oa451::cont_reg(pc.src, live.data(), img.data() + (off[j] - kD), pc.n); // exp 0451 (tag oa451): what this continuation's filter took off the GPU\n"
    "        if (rk451::on() || pi451::env1(\"BC5_0451_LABEL_WRITERS\")) { // exp 0451 (tag rk451): what of this piece the GPU runs, for the soft CP's replay (lb451 too)\n")

# the IB's own: right after the survey that makes r.executed_offsets, split as fl439 splits it
sub("    Survey sv = survey(ib, main_out.data(), comp, r.executed_offsets);\n",
    "    Survey sv = survey(ib, main_out.data(), comp, r.executed_offsets);\n"
    "    if (oa451::on()) { // exp 0451 (tag oa451): what the filter took off the GPU in the IB itself, in r.executed_offsets' offsets\n"
    "        oa451::t_recs.clear();\n"
    "        oa451::t_piece.clear();\n"
    "        std::vector<std::uint32_t> all;\n"
    "        oa451::complement(ib.data(), ib.size(), r.executed_offsets, all);\n"
    "        oa451::g_offs += all.size();\n"
    "        if (flat_segs.empty()) {\n"
    "            oa451::Rec rc;\n"
    "            rc.kind = 0, rc.n = static_cast<std::uint32_t>(ib.size()), rc.offs = std::move(all);\n"
    "            oa451::t_recs.push_back(std::move(rc));\n"
    "        } else {\n"
    "            for (std::size_t s = 0; s < flat_segs.size(); ++s) {\n"
    "                oa451::Rec rc;\n"
    "                rc.kind = s == 0 ? 0 : 1, rc.src = s == 0 ? nullptr : flat_segs[s].src, rc.n = static_cast<std::uint32_t>(flat_segs[s].n);\n"
    "                for (const std::uint32_t o : all)\n"
    "                    if (o >= flat_segs[s].off && o < flat_segs[s].off + flat_segs[s].n) rc.offs.push_back(static_cast<std::uint32_t>(o - flat_segs[s].off));\n"
    "                if (s == 0 || !rc.offs.empty()) oa451::t_recs.push_back(std::move(rc));\n"
    "            }\n"
    "        }\n"
    "    }\n")

# every copied piece: the complement of its ex, kept until the in-place and continuation decisions are final
sub("        if (jm451::on()) { rk451::reg(pc.src, pc.n, ex, true); jm451::g_reg++; } // exp 0451 (tag jm451): what the job copy runs of this piece\n",
    "        if (oa451::on()) { // exp 0451 (tag oa451): what the filter took off the GPU in this piece's copy\n"
    "            if (oa451::t_piece.size() < pieces.size()) oa451::t_piece.resize(pieces.size());\n"
    "            oa451::t_piece[k].clear();\n"
    "            oa451::complement(pc.src, pc.n, ex, oa451::t_piece[k]);\n"
    "        }\n"
    "        if (jm451::on()) { rk451::reg(pc.src, pc.n, ex, true); jm451::g_reg++; } // exp 0451 (tag jm451): what the job copy runs of this piece\n")

# final: in place none; a hooked tail is the continuation's
sub("    if (lt451::on()) { // exp 0451 (tag lt451): the job's image as the CP will run it\n",
    "    if (oa451::on()) { // exp 0451 (tag oa451): the pieces' lists, final now\n"
    "        for (std::size_t k = 1; k < pieces.size() && k < oa451::t_piece.size(); ++k) {\n"
    "            if (k < inplace.size() && inplace[k] != 0) { oa451::g_inplace++; continue; } // the GPU runs the title's own words\n"
    "            std::size_t cut = pieces[k].n;\n"
    "            if (k < rc_r.size() && rc_r[k] != ~std::size_t{0} && rc_r[k] < pieces[k].n) {\n"
    "                const std::uint32_t at = dst[pieces[k].off + rc_r[k]];\n"
    "                if (at != policy::kNop && at != pieces[k].src[rc_r[k]]) { // a hook (rc451, dh451) or a native chain (rn451) stands at the REWIND\n"
    "                    cut = rc_r[k];\n"
    "                    oa451::Rec tl;\n"
    "                    tl.kind = 2, tl.src = pieces[k].src, tl.n = static_cast<std::uint32_t>(pieces[k].n), tl.from = static_cast<std::uint32_t>(cut);\n"
    "                    oa451::t_recs.push_back(std::move(tl));\n"
    "                    oa451::g_tails++;\n"
    "                }\n"
    "            }\n"
    "            oa451::Rec rc;\n"
    "            rc.kind = 1, rc.src = pieces[k].src, rc.n = static_cast<std::uint32_t>(pieces[k].n);\n"
    "            for (const std::uint32_t o : oa451::t_piece[k])\n"
    "                if (o < cut) rc.offs.push_back(o);\n"
    "            oa451::g_offs += rc.offs.size();\n"
    "            if (!rc.offs.empty()) oa451::t_recs.push_back(std::move(rc));\n"
    "        }\n"
    "        oa451::t_piece.clear();\n"
    "    }\n"
    "    if (lt451::on()) { // exp 0451 (tag lt451): the job's image as the CP will run it\n")

open(out, "wb").write(t.encode("utf-8"))
print("oa451b: the replay's allow-list built at filter time (IB, pieces, continuation tails)")
