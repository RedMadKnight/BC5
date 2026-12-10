# BC5 exp 0451 (u87, tag sd451): the stuck draw, backend direct.cpp (after mktl451c.py).
# usage: python3 -I mksd451b.py <direct.cpp after mktl451c.py> <out>
#
# Why (RUNS.md, u86): at the 141.7-s stop the draw pipeline did not drain. GRBM SE0/SE1 had BCI, PA, SX, SPI, SC and DB
# busy with CB clean, and CP_STALLED_STAT2 had EOPD_FIFO_NEEDS_SC_EOP_DONE. #7755's marks ran up to piece 90, piece 91
# never started, and piece 90's release never landed. So a draw in the copied pieces before it never reached end of pipe.
# The title's memory was gone after the reboot, so those pieces' words are in no record.
#
# BC5_0451_STUCK_DRAW=1 (catcher; off unless "1"; normal only: on() is false under BC5_LEAN). At the
# stop records (a job timeout, kr451's full record, the unit's sw451 stall and its first kernel line, through
# bc5_tj451_dump), once. For the oldest gfx job whose fence has not passed (tj451's ring), the record holds:
#  - pm451's marks: the last piece whose mark ran, by the GPU clock;
#  - that piece and the next three, each with every dword as BC5's copy and as the title's memory now, differences
#    marked with '*';
#  - what the filter changed in these pieces: each packet whose copy differs from the live words, dropped (all NOPs) or
#    rewritten, by opcode, with the registers of dropped SET_*_REG packets;
#  - the draws, decoded from the live words in order across the four pieces (Mesa 0866ae7 src/amd/common/sid.h):
#    DRAW_INDEX_AUTO 0x2d, DRAW_INDEX_2 0x27, DRAW_INDEX_OFFSET_2 0x35, DRAW_INDIRECT 0x24, DRAW_INDEX_INDIRECT 0x25,
#    DRAW_INDIRECT_MULTI 0x2c, DRAW_INDEX_INDIRECT_MULTI 0x38, DRAW_INDEX_MULTI_AUTO 0x30. Each comes with its raw
#    dwords and the state set before it in these pieces:
#    - INDEX_BASE 0x26, INDEX_BUFFER_SIZE 0x13, INDEX_TYPE 0x2a, NUM_INSTANCES 0x2f, SET_BASE 0x11;
#    - VGT_PRIMITIVE_TYPE, VGT_INDEX_TYPE, VGT_NUM_INSTANCES and GE_CNTL (uconfig);
#    - the shader programs, SPI_SHADER_PGM_LO/HI_{PS,VS,GS,ES,HS,LS} and COMPUTE_PGM_LO/HI, as addresses with "host
#      readable" or not (a GPU-mapping test is not available at the dump; TODO(verify) against the page map);
#    - every context write in 0x28a00-0x28bff (VGT_*) and GE_MAX_OUTPUT_PER_SUBGROUP.
#    Register addresses are from Mesa 0866ae7 src/amd/registers/gfx10.json. An indirect draw's arguments are read at
#    the base set by SET_BASE plus its offset, at dump time: 5 dwords, and for MULTI the count word and the first two
#    entries by stride.
# The file is private (it holds the title's command words): ~/bc5-data/priv/t4/sd451-<pid>-<ms>.txt, mode 600.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once (%d): %s" % (t.count(old), old[:90])
    t = t.replace(old, new)


# tj451's pieces keep where BC5's copy is
sub("struct Pc { const std::uint32_t *src = nullptr; std::uint32_t n = 0, cut = 0; char how = 'C'; std::uint64_t hh = 0; }; // u86: hh the head's hash as read",
    "struct Pc { const std::uint32_t *src = nullptr; std::uint32_t n = 0, cut = 0; char how = 'C'; std::uint64_t hh = 0; const std::uint32_t *copy = nullptr; std::uint32_t copy_n = 0; }; // u86: hh the head's hash as read; u87 (sd451): BC5's copy")
sub("        if (j.pc.size() < kPc) j.pc.push_back({p.src, static_cast<std::uint32_t>(p.n), cut, p.inplace ? 'I' : 'C'});\n",
    "        if (j.pc.size() < kPc) j.pc.push_back({p.src, static_cast<std::uint32_t>(p.n), cut, p.inplace ? 'I' : 'C'});\n"
    "        if (k < j.pc.size()) j.pc[k].copy = p.copy, j.pc[k].copy_n = static_cast<std::uint32_t>(p.copy_n); // exp 0451 (u87, tag sd451)\n")

# the unit's stall call reaches it too (declared here, defined after pm451)
sub("extern \"C\" void bc5_tj451_dump(const char *why) { tj451::dump(why != nullptr ? why : \"the unit's call\"); }",
    "namespace sd451 { inline bool on(); inline void dump(const char *why); } // exp 0451 (u87, tag sd451): defined after pm451\n"
    "extern \"C\" void bc5_tj451_dump(const char *why) { tj451::dump(why != nullptr ? why : \"the unit's call\"); if (sd451::on()) sd451::dump(why != nullptr ? why : \"the unit's call\"); }")

SD = r"""// exp 0451 (u87, tag sd451): see mksd451b.py
namespace sd451 {
inline bool on() {
#ifdef BC5_LEAN
    return false; // normal only
#endif
    static const bool b = [] {
        const char *e = std::getenv("BC5_0451_STUCK_DRAW");
        const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (u87, tag sd451): BC5_0451_STUCK_DRAW=1 (at a stop record: the oldest unfenced gfx job's last marked piece and the next three, copy and live words, the filter's changes, the draws decoded)\n");
        return v;
    }();
    return b;
}
inline const char *op_name(std::uint32_t op) {
    switch (op) {
    case 0x2d: return "DRAW_INDEX_AUTO";
    case 0x27: return "DRAW_INDEX_2";
    case 0x35: return "DRAW_INDEX_OFFSET_2";
    case 0x24: return "DRAW_INDIRECT";
    case 0x25: return "DRAW_INDEX_INDIRECT";
    case 0x2c: return "DRAW_INDIRECT_MULTI";
    case 0x38: return "DRAW_INDEX_INDIRECT_MULTI";
    case 0x30: return "DRAW_INDEX_MULTI_AUTO";
    default: return nullptr;
    }
}
struct Prog { std::uint32_t lo_off; const char *name; };
// SH offsets = (Mesa gfx10.json address - 0xb000) / 4: PGM_LO; PGM_HI is the next register
inline const Prog kProg[] = {{0x08, "PS"}, {0x48, "VS"}, {0x88, "GS"}, {0xc8, "ES"}, {0x108, "HS"}, {0x148, "LS"}, {0x20c, "CS"}};
struct State {
    std::uint64_t index_base = 0, ind_base = 0;
    std::uint32_t index_size = 0, index_type = 0, num_inst = 0, prim = 0, vgt_index = 0, vgt_inst = 0, ge_cntl = 0;
    bool has_ib = false, has_ind = false, has_ni = false, has_prim = false, has_vi = false, has_vn = false, has_ge = false;
    std::uint32_t lo[7] = {}, hi[7] = {};
    bool has_lo[7] = {};
};
inline std::once_flag g_once;
inline void dump_once(const char *why) {
    tj451::Job j;
    bool found = false;
    {
        std::lock_guard<std::mutex> lk(tj451::g_mu);
        for (std::uint64_t k = tj451::g_n > tj451::kJobs ? tj451::g_n - tj451::kJobs : 0; k < tj451::g_n; ++k) {
            const tj451::Job &x = tj451::g_job[k % tj451::kJobs];
            if (x.seq_set && !x.ended) { j = x; found = true; break; }
        }
    }
    if (!found) { std::fprintf(stderr, "[bc5] exp 0451 (u87, tag sd451): %s: no unfenced gfx job kept\n", why); return; }
    // pm451's marks of this job: the last piece whose mark ran
    struct Mk { std::uint64_t id; std::uint32_t piece; const std::uint32_t *src; };
    std::vector<Mk> ids;
    if (pm451::ready()) {
        std::lock_guard<std::mutex> lk(pm451::g_mu);
        const std::uint64_t last = pm451::g_next - 1, first = last >= pm451::kN ? last - pm451::kN + 1 : 1;
        for (std::uint64_t id = first; id <= last; ++id) {
            const pm451::M &m = pm451::g_m[id % pm451::kN];
            if (m.id == id && !m.comp && m.ring == j.ring && m.seq == j.seq && m.cont == 0) ids.push_back({id, m.piece, m.src});
        }
    }
    std::uint64_t best_t = 0;
    std::size_t P = 0, ran = 0;
    const std::uint32_t *P_src = nullptr;
    for (const Mk &m : ids) {
        const std::uint64_t ts = pm451::ts(m.id);
        if (ts == 0) continue;
        ran++;
        if (ts > best_t) best_t = ts, P = m.piece, P_src = m.src;
    }
    const char *home = std::getenv("HOME");
    char path[512];
    std::snprintf(path, sizeof path, "%s/bc5-data/priv/t4/sd451-%d-%llu.txt", home != nullptr ? home : ".", static_cast<int>(::getpid()), static_cast<unsigned long long>(pi451::now_ns() / 1000000ull));
    std::FILE *f = std::fopen(path, "w");
    if (f == nullptr) { std::fprintf(stderr, "[bc5] exp 0451 (u87, tag sd451): %s: cannot open %s\n", why, path); return; }
    ::chmod(path, 0600);
    std::fprintf(f, "sd451 at %s: gfx job #%llu seq %llu ring %d, %u pieces (%u copied, %u in place); pm451: %zu of %zu marks ran, the last at piece %zu\n", why,
                 static_cast<unsigned long long>(j.jid), static_cast<unsigned long long>(j.seq), j.ring, j.pieces, j.copied, j.inplace, ran, ids.size(), P);
    std::fprintf(f, "the mark's piece %zu is guest %p; tj451's piece %zu is guest %p (%s)\n", P, static_cast<const void *>(P_src), P,
                 static_cast<const void *>(P < j.pc.size() ? j.pc[P].src : nullptr), P < j.pc.size() && j.pc[P].src == P_src ? "the same piece" : "NOT the same: the numbering differs");
    State st;
    std::map<std::string, std::uint32_t> changed; // "op 0x.. dropped|rewritten" -> count
    std::string dropped_regs;
    std::vector<std::uint32_t> L, C;
    for (std::size_t k = P; k < j.pc.size() && k < P + 4; ++k) {
        const tj451::Pc &p = j.pc[k];
        std::fprintf(f, "=== piece %zu: guest %p, %u dwords, %s, copy %p (%u dwords)\n", k, static_cast<const void *>(p.src), p.n, p.how == 'I' ? "run in place" : p.how == 'K' ? "copied, its chain kept" : p.how == 'H' ? "copied, handed off" : "copied",
                     static_cast<const void *>(p.copy), p.copy_n);
        if (p.n == 0 || p.n > 0x10000u) continue;
        L.assign(p.n, 0);
        const bool lok = pi451::read_safe(p.src, p.n, L.data());
        C.assign(p.n, 0);
        const bool cok = p.how != 'I' && p.copy != nullptr && p.copy_n >= p.n && pi451::read_safe(p.copy, p.n, C.data());
        if (!lok) std::fprintf(f, "  (the title's words are unreadable now)\n");
        for (std::size_t i = 0; i < p.n; ++i)
            std::fprintf(f, "  +%04zu %08x %08x%s\n", i, cok ? C[i] : 0u, lok ? L[i] : 0u, cok && lok && C[i] != L[i] ? " *" : "");
        if (!lok) continue;
        for (std::size_t i = 0; i < p.n;) {
            const std::uint32_t h = L[i], type = h >> 30;
            const std::size_t len = tj451::plen(h);
            if (i + len > p.n) break;
            const std::uint32_t op = type == 3 ? (h >> 8) & 0xff : 0x100u;
            if (cok && std::memcmp(C.data() + i, L.data() + i, len * 4) != 0) {
                bool all_nop = true;
                for (std::size_t q = 0; q < len; ++q) all_nop = all_nop && C[i + q] == policy::kNop;
                char key[64];
                std::snprintf(key, sizeof key, "op 0x%02x %s", op, all_nop ? "dropped" : "rewritten");
                changed[key]++;
                if (all_nop && (op == 0x69 || op == 0x76 || op == 0x79 || op == 0x9b) && len >= 3 && dropped_regs.size() < 2000) {
                    char b[64];
                    std::snprintf(b, sizeof b, " op 0x%02x reg 0x%x x%zu (piece %zu +%zu);", op, L[i + 1] & 0xffffu, len - 2, k, i);
                    dropped_regs += b;
                }
            }
            if (type == 3 && len >= 3 && (op == 0x76 || op == 0x9b || op == 0x69 || op == 0x79)) {
                const std::uint32_t base = L[i + 1] & 0xffffu;
                for (std::size_t q = 2; q < len; ++q) {
                    const std::uint32_t r = base + static_cast<std::uint32_t>(q - 2), v = L[i + q];
                    if (op == 0x76 || op == 0x9b)
                        for (int s = 0; s < 7; ++s) {
                            if (r == kProg[s].lo_off) st.lo[s] = v, st.has_lo[s] = true;
                            if (r == kProg[s].lo_off + 1) st.hi[s] = v;
                        }
                    if (op == 0x79) {
                        if (r == 0x242) st.prim = v, st.has_prim = true;     // VGT_PRIMITIVE_TYPE 0x30908
                        if (r == 0x243) st.vgt_index = v, st.has_vi = true;  // VGT_INDEX_TYPE 0x3090c
                        if (r == 0x24d) st.vgt_inst = v, st.has_vn = true;   // VGT_NUM_INSTANCES 0x30934
                        if (r == 0x25b) st.ge_cntl = v, st.has_ge = true;    // GE_CNTL 0x3096c
                    }
                    if (op == 0x69 && ((r >= 0x280 && r <= 0x2ff) || r == 0x1ff))
                        std::fprintf(f, "  context reg 0x%x (0x%x) = 0x%08x: piece %zu +%zu\n", r, 0x28000u + r * 4u, v, k, i);
                }
            }
            if (type == 3 && op == 0x26 && len >= 3) st.index_base = (static_cast<std::uint64_t>(L[i + 2] & 0xffffu) << 32) | (L[i + 1] & ~1u), st.has_ib = true;
            if (type == 3 && op == 0x13 && len >= 2) st.index_size = L[i + 1];
            if (type == 3 && op == 0x2a && len >= 2) st.index_type = L[i + 1];
            if (type == 3 && op == 0x2f && len >= 2) st.num_inst = L[i + 1], st.has_ni = true;
            if (type == 3 && op == 0x11 && len >= 4) st.ind_base = (static_cast<std::uint64_t>(L[i + 3] & 0xffffu) << 32) | (L[i + 2] & ~7u), st.has_ind = true;
            if (const char *dn = type == 3 ? op_name(op) : nullptr; dn != nullptr) {
                std::fprintf(f, "  DRAW piece %zu +%zu %s:", k, i, dn);
                for (std::size_t q = 1; q < len && q < 10; ++q) std::fprintf(f, " %08x", L[i + q]);
                std::fprintf(f, "\n    state in these pieces: index base %s0x%llx size %u type %u; NUM_INSTANCES %s%u; VGT_PRIMITIVE_TYPE %s0x%x VGT_INDEX_TYPE %s0x%x VGT_NUM_INSTANCES %s%u GE_CNTL %s0x%x; indirect base %s0x%llx\n",
                             st.has_ib ? "" : "(not set here) ", static_cast<unsigned long long>(st.index_base), st.index_size, st.index_type, st.has_ni ? "" : "(not set here) ", st.num_inst,
                             st.has_prim ? "" : "(not set here) ", st.prim, st.has_vi ? "" : "(not set here) ", st.vgt_index, st.has_vn ? "" : "(not set here) ", st.vgt_inst,
                             st.has_ge ? "" : "(not set here) ", st.ge_cntl, st.has_ind ? "" : "(not set here) ", static_cast<unsigned long long>(st.ind_base));
                std::fprintf(f, "    programs:");
                for (int s = 0; s < 7; ++s) {
                    if (!st.has_lo[s]) continue;
                    const std::uint64_t pa = (static_cast<std::uint64_t>(st.lo[s]) << 8) | (static_cast<std::uint64_t>(st.hi[s] & 0xffu) << 40);
                    std::uint32_t w0 = 0;
                    std::fprintf(f, " %s 0x%llx (%s)", kProg[s].name, static_cast<unsigned long long>(pa), pi451::read_safe(reinterpret_cast<const std::uint32_t *>(pa), 1, &w0) ? "host readable" : "NOT host readable");
                }
                std::fprintf(f, "\n");
                if ((op == 0x24 || op == 0x25 || op == 0x2c || op == 0x38) && len >= 2 && st.has_ind) {
                    const std::uint64_t a = st.ind_base + L[i + 1];
                    std::uint32_t args[5] = {};
                    if (pi451::read_safe(reinterpret_cast<const std::uint32_t *>(a), 5, args))
                        std::fprintf(f, "    arguments at 0x%llx now: %08x %08x %08x %08x %08x\n", static_cast<unsigned long long>(a), args[0], args[1], args[2], args[3], args[4]);
                    else
                        std::fprintf(f, "    arguments at 0x%llx: unreadable\n", static_cast<unsigned long long>(a));
                    if ((op == 0x2c || op == 0x38) && len >= 10) {
                        const std::uint64_t ca = (static_cast<std::uint64_t>(L[i + 7]) << 32) | (L[i + 6] & ~3u);
                        std::uint32_t cnt = 0;
                        const bool cr = ca != 0 && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(ca), 1, &cnt);
                        std::fprintf(f, "    MULTI: count %u, count word at 0x%llx %s 0x%x, stride %u", L[i + 5], static_cast<unsigned long long>(ca), cr ? "=" : "(none or unreadable)", cnt, L[i + 8]);
                        std::uint32_t e2[5] = {};
                        if (L[i + 8] != 0 && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(a + L[i + 8]), 5, e2))
                            std::fprintf(f, "; entry 1: %08x %08x %08x %08x %08x", e2[0], e2[1], e2[2], e2[3], e2[4]);
                        std::fprintf(f, "\n");
                    }
                }
                if (op == 0x27 && len >= 5) {
                    const std::uint64_t ia = (static_cast<std::uint64_t>(L[i + 3] & 0xffffu) << 32) | L[i + 2];
                    std::uint32_t w0 = 0;
                    std::fprintf(f, "    index buffer 0x%llx (%s), max size %u, count %u\n", static_cast<unsigned long long>(ia), pi451::read_safe(reinterpret_cast<const std::uint32_t *>(ia), 1, &w0) ? "host readable" : "NOT host readable", L[i + 1], L[i + 4]);
                }
                if (op == 0x35 && len >= 4 && st.has_ib) {
                    std::uint32_t w0 = 0;
                    std::fprintf(f, "    index buffer 0x%llx (%s), max size %u, offset %u, count %u\n", static_cast<unsigned long long>(st.index_base),
                                 pi451::read_safe(reinterpret_cast<const std::uint32_t *>(st.index_base), 1, &w0) ? "host readable" : "NOT host readable", L[i + 1], L[i + 2], L[i + 3]);
                }
            }
            i += len;
        }
    }
    std::fprintf(f, "=== the filter's changes in these pieces (copy against the title's words now):");
    for (const auto &[k2, v] : changed) std::fprintf(f, " %s x%u;", k2.c_str(), v);
    std::fprintf(f, "%s\n=== dropped SET_*_REG:%s\n", changed.empty() ? " none" : "", dropped_regs.empty() ? " none" : dropped_regs.c_str());
    std::fclose(f);
    std::fprintf(stderr, "[bc5] exp 0451 (u87, tag sd451): %s: job #%llu seq %llu, pieces %zu..%zu (the last marked first) in %s\n", why, static_cast<unsigned long long>(j.jid),
                 static_cast<unsigned long long>(j.seq), P, std::min<std::size_t>(P + 3, j.pc.empty() ? 0 : j.pc.size() - 1), path);
}
inline void dump(const char *why) {
    if (!on()) return;
    std::call_once(g_once, [&] { dump_once(why); });
}
} // namespace sd451
"""

# after the second pm451 namespace (the one with at_timeout)
a = t.index("inline void at_timeout(std::uint64_t seq_to) {")
b = t.index("} // namespace pm451\n", a) + len("} // namespace pm451\n")
t = t[:b] + SD + t[b:]

sub("    if (tj451::on()) tj451::dump(why); // exp 0451 (u85, tag tj451)\n",
    "    if (tj451::on()) tj451::dump(why); // exp 0451 (u85, tag tj451)\n"
    "    if (sd451::on()) sd451::dump(why); // exp 0451 (u87, tag sd451)\n")
sub("    if (r.timed_out && tj451::on()) tj451::dump(\"a job timed out\"); // exp 0451 (u85, tag tj451): after the quick records\n",
    "    if (r.timed_out && tj451::on()) tj451::dump(\"a job timed out\"); // exp 0451 (u85, tag tj451): after the quick records\n"
    "    if (r.timed_out && sd451::on()) sd451::dump(\"a job timed out\"); // exp 0451 (u87, tag sd451)\n")

# the CP's place against the pieces, called by the unit's wg451 record (mksd451u.py). wg451's own lookup counts a
# piece from its start, but a chain to a copied piece lands on its pm451 mark, kGap dwords before it (u86: CP_IB1_BASE
# at slot 12 dword 11736 was "in no copied piece"); here the gap belongs to the piece after it.
CP = r"""extern "C" void bc5_sd451_cp(std::uint64_t ib1, std::uint32_t left, std::uint32_t off_reg, bool off_ok, FILE *f) { // exp 0451 (u87, tag sd451): see mksd451b.py
    namespace w = bc5::direct::wg451;
    if (f == nullptr || !bc5::direct::sd451::on()) return;
    std::unique_lock<std::mutex> lk(w::g_mu, std::defer_lock);
    for (int i = 0; i < 1000 && !lk.try_lock(); ++i) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    if (!lk.owns_lock()) { std::fprintf(f, "=== sd451: wg451's lock not free: the CP's piece not named\n"); return; }
    char nm[256];
    int s = -1;
    long b = -1;
    w::name(ib1, nm, sizeof nm, &s, &b);
    std::fprintf(f, "=== sd451: CP_IB1_BASE 0x%llx, BUFSZ %u left to fetch, CP_IB1_OFFSET %s0x%x: %s\n", static_cast<unsigned long long>(ib1), left, off_ok ? "" : "(not read) ", off_reg, nm);
    if (s < 0) return;
    const w::Slot &S = w::g_slot[s];
    const std::uint64_t dw = (ib1 - S.va) / 4;
    const std::size_t gap = bc5::direct::pm451::on() ? bc5::direct::pm451::kGap : 0;
    for (std::size_t i = 0; i < S.pcs.size(); ++i) {
        const std::size_t pn = w::piece_len(S, i), start = S.pcs[i].off >= gap ? S.pcs[i].off - gap : 0;
        if (dw < start || dw >= S.pcs[i].off + pn) continue;
        std::fprintf(f, "=== sd451: the IB1 starts in BC5's piece %zu of %zu (gp #%llu seq %llu; guest %p, %zu dwords, %s) at %s+%lld dwords; %zu dwords from there to the piece's end, so the CP %s\n", i,
                     S.pcs.size(), static_cast<unsigned long long>(S.gp), static_cast<unsigned long long>(S.seq), static_cast<const void *>(S.pcs[i].src), S.pcs[i].n,
                     S.pcs[i].inplace ? "run in place" : "copied", dw < S.pcs[i].off ? "its mark " : "its start ", static_cast<long long>(dw) - static_cast<long long>(dw < S.pcs[i].off ? start : S.pcs[i].off),
                     S.pcs[i].off + pn - dw, left == 0 ? "fetched all of it (BUFSZ 0): the ME is in it or at its chain" : "is still fetching it");
        return;
    }
    std::fprintf(f, "=== sd451: the IB1 at slot dword %llu is in no piece of slot %d, marks counted\n", static_cast<unsigned long long>(dw), s);
}
"""
sub("extern \"C\" void bc5_co451_decode(std::uint64_t ib1, std::uint32_t left, std::uint32_t off_reg, bool off_ok, FILE *f) {",
    CP + "extern \"C\" void bc5_co451_decode(std::uint64_t ib1, std::uint32_t left, std::uint32_t off_reg, bool off_ok, FILE *f) {")

open(out, "wb").write(t.encode("utf-8"))
