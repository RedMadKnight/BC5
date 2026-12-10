# BC5 exp 0451 (u89, tag sd451d): the stuck draw, third form, backend direct.cpp (after mksd451c.py). Catchers only.
# usage: python3 -I mksd451d.py <direct.cpp after mksd451c.py> <out> [gfx10.json]
#   gfx10.json: Mesa's src/amd/registers/gfx10.json (default ~/src/mesa/src/amd/registers/gfx10.json, Mesa 0866ae7);
#   the DB_RENDER_CONTROL, DB_DEPTH_SIZE_XY and DB_Z_INFO field positions below come from it.
#
# Why (RUNS.md, u88 and the offline answers A1-A3): u88's record had the filter's changes as counts only, the indirect
# arguments as memory holds them at the stop (not as the GPU read them), no depth-surface contents, and its state walk
# does not know CLEAR_STATE: BC5's filter turns the title's cmd 1 (push) and cmd 2 (pop) into cmd 0 (policy.cpp, rule
# clear_state; bc5/state_stack.hpp), and inside pieces nothing restores the state (BC5_0439_PIECE_STATE_STACK unset), so
# on the GPU every context register set before the last CLEAR_STATE holds the kernel's clear state.
#
# Under BC5_0451_STUCK_DRAW=1 (sd451's word, normal only; sd451::on() is false under BC5_LEAN):
#  At each gfx submit (with wg451's slot record, BC5_0451_ME_WHERE):
#   - each indirect draw's arguments (5 dwords at SET_BASE 1 + offset) are copied into the piece's record;
#   - every DMA_DATA and CLEAR_STATE goes into a run-wide ring (16 Ki): the title's words and the words the GPU got
#     (the slot image for a copied piece; the title's memory for a piece run in place);
#   - every draw whose DB_RENDER_CONTROL asks for a depth/stencil clear, copy, resummarize or decompress goes into a
#     second ring (8 Ki) with the Z, stencil and HTILE bases in force (state walked from the job's start, as sd451c,
#     with the GPU's view of CLEAR_STATE: a cmd 0 drops the context registers set before it).
#  At the stop, after sd451c's record, into the same private file:
#   1. CLEAR_STATE in the job up to the stuck draw (title cmd, GPU cmd), and the context registers in force at the stuck
#      draw that were set before the last one (on the GPU: the kernel's clear state).
#   2. The job's DMA_DATA and CLEAR_STATE from the ring, decoded as the title wrote them and as the GPU got them.
#   3. The window's indirect arguments at the submit against now.
#   4. Z (read, write), stencil (read, write) and HTILE at the stop: estimated size, first and last 4 KiB, an FNV-1a
#      hash, zero words, words equal to the first word.
#   5. Whether each surface was a DMA_DATA destination or the base of a clearing draw this run (the rings).
#   6. The finished twin: in another kept gfx slot whose fence passed, the first draw with the stuck draw's op, index
#      base, VGT_SHADER_STAGES_EN, DB_SHADER_CONTROL and DB_DEPTH_CONTROL; its state against the stuck draw's.
#   7. Every EVENT_WRITE with an address in the job (ZPASS_DONE, PIXEL_PIPE_STAT_DUMP, ...): position against the CP's
#      fetch point, draws since the one before, the address (mapped?) and 8 dwords there now.
# Not here: GPU-clock marks per draw inside a piece run in place. A mark is a packet; a piece run in place is the title's
# own memory, so a mark there means copying that piece, which changes what is under test. The ZPASS_DONE results of
# item 7 are written by the DB per draw group and show how far the depth block got.
import json
import os
import sys

src, out = sys.argv[1], sys.argv[2]
jpath = sys.argv[3] if len(sys.argv) > 3 else os.path.expanduser("~/src/mesa/src/amd/registers/gfx10.json")
t = open(src, "rb").read().decode("utf-8")
J = json.load(open(jpath, "rb"))


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once (%d): %s" % (t.count(old), old[:90])
    t = t.replace(old, new)


def field(reg, name):
    r = [x for x in J["register_mappings"] if x["name"] == reg][0]
    for fl in J["register_types"][r["type_ref"]]["fields"]:
        if fl["name"] == name:
            return fl["bits"][0], fl["bits"][1]
    raise KeyError(reg + "." + name)


def mask(reg, name):
    lo, hi = field(reg, name)
    return ((1 << (hi - lo + 1)) - 1) << lo


RCOPS = 0
for n in ("DEPTH_CLEAR_ENABLE", "STENCIL_CLEAR_ENABLE", "DEPTH_COPY", "STENCIL_COPY", "RESUMMARIZE_ENABLE", "DECOMPRESS_ENABLE"):
    RCOPS |= mask("DB_RENDER_CONTROL", n)
XLO, XHI = field("DB_DEPTH_SIZE_XY", "X_MAX")
YLO, YHI = field("DB_DEPTH_SIZE_XY", "Y_MAX")
FLO, FHI = field("DB_Z_INFO", "FORMAT")

SUBMIT = r"""// exp 0451 (u89, tag sd451d): see mksd451d.py
namespace sd451d {
struct Pk { std::uint64_t gp = 0, t_ns = 0; std::uint32_t piece = 0, dw = 0, n = 0; bool inplace = false, gpu_ok = false; std::uint32_t title[8] = {}, gpu[8] = {}; };
struct Sv { std::uint64_t gp = 0, t_ns = 0, zw = 0, ht = 0, sw = 0; std::uint32_t piece = 0, dw = 0, rc = 0, dc = 0; };
constexpr std::size_t kPk = 16384, kSv = 8192, kArgs = 4096;
constexpr std::uint32_t kRcOps = @RCOPS@u; // DB_RENDER_CONTROL: DEPTH/STENCIL_CLEAR_ENABLE, DEPTH/STENCIL_COPY, RESUMMARIZE_ENABLE, DECOMPRESS_ENABLE (gfx10.json)
inline std::mutex g_mu;
inline std::deque<Pk> g_pk; // under g_mu
inline std::deque<Sv> g_sv; // under g_mu
inline std::uint64_t g_pk_all = 0, g_sv_all = 0; // under g_mu
inline std::uint32_t key_of(const char *n) {
    int sp = 0;
    std::uint32_t off = 0;
    return sd451c::rfind(n, &sp, &off) ? sd451c::key(sp, off) : 0xffffffffu;
}
struct K { std::uint32_t rc, dc, zr, zrh, zw, zwh, sr, srh, sw, swh, ht, hth, xy, zi, vs, dsc; };
inline const K &keys() {
    static const K k{key_of("DB_RENDER_CONTROL"), key_of("DB_DEPTH_CONTROL"), key_of("DB_Z_READ_BASE"), key_of("DB_Z_READ_BASE_HI"),
                     key_of("DB_Z_WRITE_BASE"), key_of("DB_Z_WRITE_BASE_HI"), key_of("DB_STENCIL_READ_BASE"), key_of("DB_STENCIL_READ_BASE_HI"),
                     key_of("DB_STENCIL_WRITE_BASE"), key_of("DB_STENCIL_WRITE_BASE_HI"), key_of("DB_HTILE_DATA_BASE"), key_of("DB_HTILE_DATA_BASE_HI"),
                     key_of("DB_DEPTH_SIZE_XY"), key_of("DB_Z_INFO"), key_of("VGT_SHADER_STAGES_EN"), key_of("DB_SHADER_CONTROL")};
    return k;
}
inline bool has(const sd451c::State &s, std::uint32_t k) { return s.find(k) != s.end(); }
inline std::uint32_t val(const sd451c::State &s, std::uint32_t k) {
    auto it = s.find(k);
    return it == s.end() ? 0u : it->second.v;
}
// a 256-byte base with its _HI byte (the sd451c rule)
inline std::uint64_t base(const sd451c::State &s, std::uint32_t lo, std::uint32_t hi) {
    return (static_cast<std::uint64_t>(val(s, lo)) << 8) | (static_cast<std::uint64_t>(val(s, hi) & 0xffu) << 40);
}
inline bool indirect(std::uint32_t op) { return op == 0x24 || op == 0x25 || op == 0x2c || op == 0x38; }
// a CLEAR_STATE the GPU runs (BC5's filter leaves only cmd 0): the context registers go back to the kernel's clear state
inline void clear_ctx(sd451c::State &s) {
    for (auto it = s.begin(); it != s.end();) it = (it->first >> 16) == 0 ? s.erase(it) : std::next(it);
}
// the gfx job's words as the GPU gets them, piece by piece; under the submit (wg451's slot not yet kept)
inline void at_submit(wg451::Slot &ws) {
    const K &k = keys();
    sd451c::State st;
    sd451c::Misc m;
    std::vector<Pk> pk;
    std::vector<Sv> sv;
    const std::uint64_t now = pi451::now_ns();
    for (std::size_t j = 0; j < ws.pcs.size(); ++j) {
        wg451::Pc &p = ws.pcs[j];
        if (p.src == nullptr || p.n == 0 || p.n > 0x40000) continue;
        const std::size_t pn = wg451::piece_len(ws, j);
        const std::uint32_t *g = p.src;
        std::size_t gn = p.n;
        if (!p.inplace) {
            if (ws.cpu == nullptr || (p.off + pn) * 4 > ws.size) continue;
            g = ws.cpu + p.off, gn = pn;
        }
        // DMA_DATA and CLEAR_STATE as the title wrote them; the GPU's words at the same offset
        for (std::size_t i = 0; i < p.n;) {
            const std::uint32_t h = p.src[i];
            const std::size_t len = tj451::plen(h);
            if (i + len > p.n) break;
            const std::uint32_t op = (h >> 30) == 3 ? (h >> 8) & 0xffu : 0x100u;
            if (op == 0x50 || op == 0x12) {
                Pk q;
                q.gp = ws.gp, q.t_ns = now, q.piece = static_cast<std::uint32_t>(j), q.dw = static_cast<std::uint32_t>(i), q.n = static_cast<std::uint32_t>(std::min<std::size_t>(len, 8));
                q.inplace = p.inplace;
                for (std::size_t z = 0; z < q.n; ++z) q.title[z] = p.src[i + z];
                if (i + q.n <= gn) {
                    q.gpu_ok = true;
                    for (std::size_t z = 0; z < q.n; ++z) q.gpu[z] = g[i + z];
                }
                pk.push_back(q);
            }
            i += len;
        }
        // the state as the GPU gets it; the indirect arguments; the draws that write a depth surface
        for (std::size_t i = 0; i < gn;) {
            const std::uint32_t h = g[i];
            const std::size_t len = tj451::plen(h);
            if (i + len > gn) break;
            if ((h >> 30) == 3) {
                const std::uint32_t op = (h >> 8) & 0xffu;
                sd451c::apply(st, m, g + i, len, static_cast<std::uint32_t>(j), static_cast<std::uint32_t>(i));
                if (op == 0x12 && len >= 2 && (g[i + 1] & 0xfu) == 0) clear_ctx(st);
                if (sd451c::is_draw(op)) {
                    if (indirect(op) && len >= 2 && p.args.size() < kArgs) {
                        std::array<std::uint32_t, 7> a{};
                        a[0] = static_cast<std::uint32_t>(i);
                        const std::uint64_t at = m.base[1] + g[i + 1];
                        a[1] = m.base[1] != 0 && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(at), 5, a.data() + 2) ? 1u : 0u;
                        p.args.push_back(a);
                    }
                    const std::uint32_t rc = val(st, k.rc);
                    if ((rc & kRcOps) != 0) {
                        Sv v;
                        v.gp = ws.gp, v.t_ns = now, v.piece = static_cast<std::uint32_t>(j), v.dw = static_cast<std::uint32_t>(i), v.rc = rc, v.dc = val(st, k.dc);
                        v.zw = base(st, k.zw, k.zwh), v.ht = base(st, k.ht, k.hth), v.sw = base(st, k.sw, k.swh);
                        sv.push_back(v);
                    }
                }
            }
            i += len;
        }
    }
    std::lock_guard<std::mutex> lk(g_mu);
    for (const Pk &q : pk) g_pk.push_back(q);
    for (const Sv &v : sv) g_sv.push_back(v);
    g_pk_all += pk.size(), g_sv_all += sv.size();
    while (g_pk.size() > kPk) g_pk.pop_front();
    while (g_sv.size() > kSv) g_sv.pop_front();
}
} // namespace sd451d
"""

DUMP = r"""// exp 0451 (u89, tag sd451d): after sd451c's record; see mksd451d.py. Under wg451::g_mu.
inline const char *sel_src(std::uint32_t s) { return s == 0 ? "SRC_ADDR" : s == 1 ? "GDS" : s == 2 ? "DATA" : "SRC_ADDR_TC_L2"; }
inline const char *sel_dst(std::uint32_t s) { return s == 0 ? "DST_ADDR" : s == 1 ? "GDS" : s == 2 ? "NOWHERE" : "DST_ADDR_TC_L2"; }
struct Surf { const char *name; std::uint64_t a = 0, bytes = 0; };
inline const char *surf_of(const std::vector<Surf> &sf, std::uint64_t a, std::uint64_t n) {
    for (const Surf &x : sf)
        if (x.a != 0 && a < x.a + x.bytes && x.a < a + (n != 0 ? n : 1)) return x.name;
    return nullptr;
}
// DMA_DATA (Mesa sid.h PKT3_DMA_DATA, as policy.cpp reads it): dword 1 CP_SYNC bit 31, SRC_SEL 30:29, DST_SEL 21:20,
// ENGINE_SEL bit 0; src 2-3, dst 4-5; dword 6 BYTE_COUNT 25:0, SAS bit 26 (the other bits printed raw).
inline void dma(FILE *f, const char *who, const std::uint32_t *w, std::uint32_t n, const std::vector<Surf> &sf) {
    std::fprintf(f, "    %-12s", who);
    for (std::uint32_t q = 0; q < n; ++q) std::fprintf(f, " %08x", w[q]);
    if (n < 7) { std::fputc('\n', f); return; }
    const std::uint32_t ss = (w[1] >> 29) & 3u, ds = (w[1] >> 20) & 3u;
    const std::uint64_t sa = (static_cast<std::uint64_t>(w[3]) << 32) | w[2], da = (static_cast<std::uint64_t>(w[5]) << 32) | w[4];
    const std::uint32_t bytes = w[6] & 0x3ffffffu;
    const char *dsurf = ds == 0 || ds == 3 ? surf_of(sf, da, bytes) : nullptr, *ssurf = ss == 0 || ss == 3 ? surf_of(sf, sa, bytes) : nullptr;
    std::fprintf(f, ": CP_SYNC %u, ENGINE %u, SRC_SEL %u %s", w[1] >> 31, w[1] & 1u, ss, sel_src(ss));
    if (ss == 2) std::fprintf(f, " (fill 0x%08x)", w[2]);
    else std::fprintf(f, " 0x%llx%s%s", static_cast<unsigned long long>(sa), ssurf != nullptr ? " IN " : "", ssurf != nullptr ? ssurf : "");
    std::fprintf(f, ", DST_SEL %u %s 0x%llx%s%s, BYTE_COUNT %u, SAS %u, dword 6 bits 31:27 0x%x\n", ds, sel_dst(ds), static_cast<unsigned long long>(da),
                 dsurf != nullptr ? " IN " : "", dsurf != nullptr ? dsurf : "", bytes, (w[6] >> 26) & 1u, w[6] >> 27);
}
inline void hexdump(FILE *f, std::uint64_t a, std::uint64_t bytes) {
    std::vector<std::uint32_t> b(static_cast<std::size_t>(bytes / 4));
    if (b.empty()) return;
    if (!pi451::read_safe(reinterpret_cast<const std::uint32_t *>(a), b.size(), b.data())) { std::fprintf(f, "      0x%llx: unreadable\n", static_cast<unsigned long long>(a)); return; }
    for (std::size_t q = 0; q < b.size(); q += 8) {
        std::fprintf(f, "      0x%llx:", static_cast<unsigned long long>(a + q * 4));
        for (std::size_t z = q; z < q + 8 && z < b.size(); ++z) std::fprintf(f, " %08x", b[z]);
        std::fputc('\n', f);
    }
}
inline void sample(FILE *f, const Surf &x) {
    if (x.a == 0) { std::fprintf(f, "  %s: base zero or not set in the job\n", x.name); return; }
    std::uint64_t bytes = std::min<std::uint64_t>(x.bytes & ~3ull, 256ull << 20);
    std::uint64_t h = 1469598103934665603ull, zero = 0, same = 0, words = 0, bad = 0;
    std::uint32_t first = 0;
    bool have = false;
    std::vector<std::uint32_t> b(16384);
    for (std::uint64_t o = 0; o < bytes; o += 65536) {
        const std::size_t n = static_cast<std::size_t>(std::min<std::uint64_t>(65536, bytes - o) / 4);
        if (!pi451::read_safe(reinterpret_cast<const std::uint32_t *>(x.a + o), n, b.data())) { bad += n; continue; }
        for (std::size_t q = 0; q < n; ++q) {
            const std::uint32_t v = b[q];
            if (!have) first = v, have = true;
            zero += v == 0, same += v == first, words++;
            for (int s = 0; s < 4; ++s) h = (h ^ ((v >> (8 * s)) & 0xffu)) * 1099511628211ull;
        }
    }
    std::fprintf(f, "  %s 0x%llx, %llu bytes (estimated: no swizzle padding), %s: FNV-1a %016llx over %llu words; zero words %llu, words equal to the first (0x%08x) %llu, unreadable words %llu\n",
                 x.name, static_cast<unsigned long long>(x.a), static_cast<unsigned long long>(bytes), where(x.a), static_cast<unsigned long long>(h), static_cast<unsigned long long>(words),
                 static_cast<unsigned long long>(zero), first, static_cast<unsigned long long>(same), static_cast<unsigned long long>(bad));
    const std::uint64_t e = std::min<std::uint64_t>(4096, bytes);
    std::fprintf(f, "    first %llu bytes:\n", static_cast<unsigned long long>(e));
    hexdump(f, x.a, e);
    if (bytes > 4096) {
        std::fprintf(f, "    last %llu bytes:\n", static_cast<unsigned long long>(e));
        hexdump(f, x.a + bytes - e, e);
    }
}
inline void more(FILE *f, const wg451::Slot &S, const std::vector<Pw> &P, std::size_t kc, long start, std::uint32_t left) {
    namespace w = wg451;
    namespace d = sd451d;
    const d::K &k = d::keys();
    const std::size_t pl = w::piece_len(S, kc);
    const long fetch = left <= pl ? static_cast<long>(pl - left) : -1;
    std::fprintf(f, "=== sd451d (u89): the CP's fetch point in piece %zu: %s%ld (piece length %zu, BUFSZ %u left)\n", kc, fetch < 0 ? "unknown " : "+", fetch, pl, left);
    // the walk to the stuck draw: the last draw before the fetch point (or the last draw of the CP's piece)
    State s, st;
    Misc m, mst;
    std::uint32_t sop = 0, sj = 0, si = 0;
    bool got = false;
    struct Cs { std::uint32_t j, i, tcmd, gcmd; bool inplace, tok; };
    std::vector<Cs> cs;
    for (std::size_t j = 0; j <= kc && j < P.size(); ++j) {
        const auto &g = P[j].g;
        const std::vector<std::uint32_t> &tw = P[j].inplace ? (P[j].snap.empty() ? P[j].live : P[j].snap) : P[j].live;
        for (std::size_t i = 0; i < g.size();) {
            const std::uint32_t h = g[i];
            const std::size_t len = tj451::plen(h);
            if (i + len > g.size()) break;
            if (j == kc && fetch >= 0 && static_cast<long>(i) >= fetch) break;
            if ((h >> 30) == 3) {
                const std::uint32_t op = (h >> 8) & 0xffu;
                apply(s, m, g.data() + i, len, static_cast<std::uint32_t>(j), static_cast<std::uint32_t>(i));
                if (op == 0x12 && len >= 2) cs.push_back({static_cast<std::uint32_t>(j), static_cast<std::uint32_t>(i), i + 1 < tw.size() ? tw[i + 1] : 0u, g[i + 1], P[j].inplace, i + 1 < tw.size()});
                if (is_draw(op) && (j == kc || fetch < 0)) st = s, mst = m, sop = op, sj = static_cast<std::uint32_t>(j), si = static_cast<std::uint32_t>(i), got = true;
            }
            i += len;
        }
    }
    if (!got) { std::fprintf(f, "=== sd451d: no draw before the fetch point in piece %zu\n", kc); return; }
    std::fprintf(f, "=== sd451d: the stuck draw (the last draw fetched before the CP's point): piece %u +%u, %s\n", sj, si, sd451::op_name(sop) != nullptr ? sd451::op_name(sop) : "?");
    // 1. CLEAR_STATE
    std::fprintf(f, "=== sd451d 1: CLEAR_STATE in the job up to the stuck draw: %zu (cmd: 0 clear, 1 push, 2 pop, 3 push_clear; bc5/state_stack.hpp)\n", cs.size());
    for (std::size_t q = 0; q < cs.size() && q < 64; ++q)
        std::fprintf(f, "  piece %u +%u (%s): the title's cmd %s%u, the GPU's cmd %u\n", cs[q].j, cs[q].i, cs[q].inplace ? "in place" : "copied", cs[q].tok ? "" : "(unread) ", cs[q].tcmd & 0xfu, cs[q].gcmd & 0xfu);
    if (!cs.empty()) {
        const Cs &L = cs.back();
        std::size_t nctx = 0, noth = 0;
        for (const auto &[kk, x] : st)
            if (x.piece < L.j || (x.piece == L.j && x.dw < L.i)) ((kk >> 16) == 0 ? nctx : noth)++;
        std::fprintf(f, "  in force at the stuck draw and set before the last CLEAR_STATE (piece %u +%u): %zu context registers (on the GPU: the kernel's clear state since then), %zu SH/uconfig (TODO(verify) whether CLEAR_STATE touches them):\n",
                     L.j, L.i, nctx, noth);
        std::size_t shown = 0;
        for (const auto &[kk, x] : st)
            if ((kk >> 16) == 0 && (x.piece < L.j || (x.piece == L.j && x.dw < L.i)) && shown++ < 160) print_reg(f, kk, x);
    }
    // the surfaces at the stuck draw
    const std::uint32_t xy = val_or0(st, k.xy), zi = val_or0(st, k.zi);
    const std::uint64_t W = ((xy >> @XLO@) & @XM@u) + 1ull, H = ((xy >> @YLO@) & @YM@u) + 1ull;
    const std::uint32_t zf = (zi >> @FLO@) & @FM@u;
    const std::uint64_t zb = zf == 1 ? 2 : 4; // DB_Z_INFO FORMAT 1 Z_16, 2 Z_24, 3 Z_32_FLOAT; TODO(verify) the bytes per sample of each
    const bool sized = d::has(st, k.xy);
    const std::uint64_t zbytes = sized ? W * H * zb : 4096, sbytes = sized ? W * H : 4096, hbytes = sized ? ((W + 7) / 8) * ((H + 7) / 8) * 4 : 4096; // HTILE: 4 bytes per 8x8 tile, TODO(verify)
    std::vector<Surf> sf = {{"Z read", d::base(st, k.zr, k.zrh), zbytes}, {"Z write", d::base(st, k.zw, k.zwh), zbytes}, {"stencil read", d::base(st, k.sr, k.srh), sbytes},
                            {"stencil write", d::base(st, k.sw, k.swh), sbytes}, {"HTILE", d::base(st, k.ht, k.hth), hbytes}};
    // 2. the job's DMA_DATA and CLEAR_STATE from the ring
    std::vector<d::Pk> pk;
    std::vector<d::Sv> sv;
    std::uint64_t pk_all = 0, sv_all = 0;
    {
        std::unique_lock<std::mutex> lk(d::g_mu, std::defer_lock);
        for (int i = 0; i < 500 && !lk.try_lock(); ++i) std::this_thread::sleep_for(std::chrono::milliseconds(1));
        if (lk.owns_lock()) pk.assign(d::g_pk.begin(), d::g_pk.end()), sv.assign(d::g_sv.begin(), d::g_sv.end()), pk_all = d::g_pk_all, sv_all = d::g_sv_all;
        else std::fprintf(f, "=== sd451d: the rings' lock not free\n");
    }
    std::fprintf(f, "=== sd451d 2: DMA_DATA and CLEAR_STATE of job gp #%llu at its submit, as the title wrote them and as the GPU got them:\n", static_cast<unsigned long long>(S.gp));
    std::size_t nj = 0;
    for (const d::Pk &q : pk) {
        if (q.gp != S.gp) continue;
        nj++;
        const std::uint32_t op = (q.title[0] >> 8) & 0xffu;
        const bool same = q.gpu_ok && std::memcmp(q.title, q.gpu, q.n * 4) == 0;
        std::fprintf(f, "  piece %u +%u (%s) %s%s:\n", q.piece, q.dw, q.inplace ? "in place" : "copied", op == 0x50 ? "DMA_DATA" : "CLEAR_STATE", same ? ", unchanged" : !q.gpu_ok ? ", the GPU's words not read" : ", CHANGED by BC5");
        if (op == 0x50) {
            dma(f, "title:", q.title, q.n, sf);
            if (q.gpu_ok && !same) dma(f, "GPU got:", q.gpu, q.n, sf);
        } else {
            std::fprintf(f, "    title cmd %u, GPU cmd %u\n", q.n >= 2 ? q.title[1] & 0xfu : 0u, q.gpu_ok && q.n >= 2 ? q.gpu[1] & 0xfu : 0u);
        }
    }
    if (nj == 0) std::fprintf(f, "  none in the ring (ring: %zu kept of %llu)\n", pk.size(), static_cast<unsigned long long>(pk_all));
    // 3. the window's indirect arguments
    std::fprintf(f, "=== sd451d 3: indirect arguments at the submit and now (pieces %ld..%zu):\n", start, kc);
    std::map<std::uint64_t, std::uint64_t> b1at; // (piece << 32 | dw) of each draw -> SET_BASE 1 in force there
    {
        std::uint64_t b1 = 0;
        for (std::size_t j = 0; j <= kc && j < P.size(); ++j) {
            const auto &g = P[j].g;
            for (std::size_t q = 0; q < g.size();) {
                const std::size_t len = tj451::plen(g[q]);
                if (q + len > g.size()) break;
                if ((g[q] >> 30) == 3) {
                    const std::uint32_t op = (g[q] >> 8) & 0xffu;
                    if (op == 0x11 && len >= 4 && (g[q + 1] & 3u) == 1) b1 = (static_cast<std::uint64_t>(g[q + 3] & 0xffffu) << 32) | (g[q + 2] & ~7u);
                    if (is_draw(op)) b1at[(static_cast<std::uint64_t>(j) << 32) | q] = b1;
                }
                q += len;
            }
        }
    }
    std::size_t nsame = 0;
    for (std::size_t j = start < 0 ? 0 : static_cast<std::size_t>(start); j <= kc && j < S.pcs.size(); ++j)
        for (const auto &a : S.pcs[j].args) {
            const std::uint32_t i = a[0];
            if (j >= P.size() || i + 1 >= P[j].g.size()) continue;
            std::uint32_t now[5] = {};
            const bool stuck = j == sj && i == si;
            const auto bt = b1at.find((static_cast<std::uint64_t>(j) << 32) | i);
            const std::uint64_t at = bt != b1at.end() && bt->second != 0 ? bt->second + P[j].g[i + 1] : 0;
            const bool rok = at != 0 && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(at), 5, now);
            const bool eq = rok && a[1] != 0 && std::memcmp(now, a.data() + 2, 20) == 0;
            if (eq && !stuck) { nsame++; continue; }
            std::fprintf(f, "  piece %zu +%u%s at 0x%llx: at the submit %s%u %u %u %u %u; now %s%u %u %u %u %u%s\n", j, i, stuck ? " (THE STUCK DRAW)" : "", static_cast<unsigned long long>(at), a[1] != 0 ? "" : "(unread) ",
                         a[2], a[3], a[4], a[5], a[6], rok ? "" : "(unread) ", now[0], now[1], now[2], now[3], now[4], eq ? " (same)" : rok && a[1] != 0 ? " CHANGED" : "");
        }
    std::fprintf(f, "  %zu more draws: the same at the submit and now\n", nsame);
    // 4. the surfaces
    std::fprintf(f, "=== sd451d 4: the depth surfaces at the stuck draw (DB_DEPTH_SIZE_XY %s0x%08x: %llux%llu; DB_Z_INFO FORMAT %u):\n", sized ? "" : "(not set in the job) ", xy,
                 static_cast<unsigned long long>(W), static_cast<unsigned long long>(H), zf);
    for (std::size_t q = 0; q < sf.size(); ++q) {
        bool dup = false;
        for (std::size_t r = 0; r < q; ++r) dup = dup || (sf[r].a == sf[q].a && sf[q].a != 0);
        if (dup) { std::fprintf(f, "  %s 0x%llx: the same base as above\n", sf[q].name, static_cast<unsigned long long>(sf[q].a)); continue; }
        sample(f, sf[q]);
    }
    // 5. written this run?
    std::fprintf(f, "=== sd451d 5: DMA_DATA writes and depth-op draws on these surfaces this run (rings: DMA_DATA/CLEAR_STATE %zu kept of %llu, depth-op draws %zu kept of %llu; oldest kept job gp #%llu):\n", pk.size(),
                 static_cast<unsigned long long>(pk_all), sv.size(), static_cast<unsigned long long>(sv_all), static_cast<unsigned long long>(pk.empty() ? 0 : pk.front().gp));
    const std::uint64_t tnow = pi451::now_ns();
    std::size_t nw = 0;
    for (const d::Pk &q : pk) {
        if (((q.title[0] >> 8) & 0xffu) != 0x50 || q.n < 7) continue;
        const std::uint32_t *g = q.gpu_ok ? q.gpu : q.title;
        const std::uint32_t ds = (g[1] >> 20) & 3u;
        if (ds != 0 && ds != 3) continue;
        const char *x = surf_of(sf, (static_cast<std::uint64_t>(g[5]) << 32) | g[4], g[6] & 0x3ffffffu);
        if (x == nullptr) continue;
        if (nw++ < 48) {
            std::fprintf(f, "  DMA_DATA into %s: job gp #%llu piece %u +%u (%s), %.1f ms before the stop:\n", x, static_cast<unsigned long long>(q.gp), q.piece, q.dw, q.inplace ? "in place" : "copied", static_cast<double>(tnow - q.t_ns) / 1e6);
            dma(f, "GPU got:", g, q.n, sf);
        }
    }
    std::size_t nd = 0;
    for (const d::Sv &v : sv) {
        const char *x = v.zw != 0 && v.zw == sf[1].a ? "Z write" : v.ht != 0 && v.ht == sf[4].a ? "HTILE" : v.sw != 0 && v.sw == sf[3].a ? "stencil write" : nullptr;
        if (x == nullptr) continue;
        if (nd++ < 48)
            std::fprintf(f, "  depth-op draw on %s: job gp #%llu piece %u +%u, %.1f ms before the stop: DB_RENDER_CONTROL 0x%08x, DB_DEPTH_CONTROL 0x%08x, Z write 0x%llx, HTILE 0x%llx, stencil write 0x%llx\n", x,
                         static_cast<unsigned long long>(v.gp), v.piece, v.dw, static_cast<double>(tnow - v.t_ns) / 1e6, v.rc, v.dc, static_cast<unsigned long long>(v.zw), static_cast<unsigned long long>(v.ht),
                         static_cast<unsigned long long>(v.sw));
    }
    std::fprintf(f, "  %zu DMA_DATA writes and %zu depth-op draws on them in the rings\n", nw, nd);
    // 6. the finished twin
    std::fprintf(f, "=== sd451d 6: the finished twin (another kept gfx slot, fence passed; same op, index base, VGT_SHADER_STAGES_EN, DB_SHADER_CONTROL, DB_DEPTH_CONTROL):\n");
    std::size_t ntw = 0;
    for (const auto &[si2, x] : w::g_slot) {
        if (&x == &S || x.comp || !x.passed || ntw >= 2) continue;
        State t2;
        Misc m2;
        bool done = false;
        for (std::size_t j = 0; j < x.pcs.size() && !done; ++j) {
            const w::Pc &c = x.pcs[j];
            const std::size_t pn = w::piece_len(x, j);
            std::vector<std::uint32_t> g;
            if (c.inplace) {
                if (c.n == 0 || c.n > 0x20000) continue;
                g = c.snap;
                if (g.size() != c.n) {
                    g.assign(c.n, 0);
                    if (!pi451::read_safe(c.src, c.n, g.data())) continue;
                }
            } else if (x.cpu != nullptr && pn <= 0x20000 && (c.off + pn) * 4 <= x.size) g.assign(x.cpu + c.off, x.cpu + c.off + pn);
            for (std::size_t q = 0; q < g.size() && !done;) {
                const std::size_t len = tj451::plen(g[q]);
                if (q + len > g.size()) break;
                if ((g[q] >> 30) == 3) {
                    const std::uint32_t op = (g[q] >> 8) & 0xffu;
                    apply(t2, m2, g.data() + q, len, static_cast<std::uint32_t>(j), static_cast<std::uint32_t>(q));
                    if (op == sop && m2.index_base == mst.index_base && d::val(t2, k.vs) == d::val(st, k.vs) && d::val(t2, k.dsc) == d::val(st, k.dsc) && d::val(t2, k.dc) == d::val(st, k.dc)) {
                        done = true;
                        ntw++;
                        std::fprintf(f, "  slot %d job gp #%llu (kernel seq %llu) piece %zu +%zu (%s): its state against the stuck draw's (registers set in each job):\n", si2, static_cast<unsigned long long>(x.gp),
                                     static_cast<unsigned long long>(x.seq), j, q, c.inplace ? "in place" : "copied");
                        draw(f, m2, g.data() + q, len);
                        std::size_t nd2 = 0, nsm = 0;
                        for (const auto &[kk, v] : st) {
                            auto it = t2.find(kk);
                            if (it != t2.end() && it->second.v == v.v) { nsm++; continue; }
                            if (nd2++ >= 120) continue;
                            const char *n = rname(static_cast<int>(kk >> 16), kk & 0xffffu);
                            std::fprintf(f, "    %s 0x%x %s: stuck 0x%08x (piece %u +%u), twin %s0x%08x\n", kSp[kk >> 16], kk & 0xffffu, n != nullptr ? n : "?", v.v, v.piece, v.dw, it == t2.end() ? "not set " : "",
                                         it == t2.end() ? 0u : it->second.v);
                        }
                        for (const auto &[kk, v] : t2)
                            if (st.find(kk) == st.end() && nd2++ < 120) {
                                const char *n = rname(static_cast<int>(kk >> 16), kk & 0xffffu);
                                std::fprintf(f, "    %s 0x%x %s: stuck not set, twin 0x%08x\n", kSp[kk >> 16], kk & 0xffffu, n != nullptr ? n : "?", v.v);
                            }
                        std::fprintf(f, "    %zu registers differ (120 shown at most), %zu the same\n", nd2, nsm);
                    }
                }
                q += len;
            }
        }
    }
    if (ntw == 0) std::fprintf(f, "  none among the kept slots\n");
    // 7. EVENT_WRITE with an address
    std::fprintf(f, "=== sd451d 7: EVENT_WRITE with an address in the job (the CP's fetch point: piece %zu +%ld):\n", kc, fetch);
    std::size_t draws = 0, ne = 0;
    for (std::size_t j = 0; j < P.size(); ++j) {
        const auto &g = P[j].g;
        for (std::size_t i = 0; i < g.size();) {
            const std::size_t len = tj451::plen(g[i]);
            if (i + len > g.size()) break;
            if ((g[i] >> 30) == 3) {
                const std::uint32_t op = (g[i] >> 8) & 0xffu;
                if (is_draw(op)) draws++;
                if (op == 0x46 && len >= 4) {
                    const std::uint64_t a = (static_cast<std::uint64_t>(g[i + 3] & 0xffffu) << 32) | (g[i + 2] & ~7u);
                    const bool before = j < kc || (j == kc && (fetch < 0 || static_cast<long>(i) < fetch));
                    if (ne++ < 200) {
                        std::uint32_t v[8] = {};
                        const bool ok = a != 0 && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(a), 8, v);
                        std::fprintf(f, "  piece %zu +%zu %s %s (index %u), %zu draws since the one before: 0x%llx (%s)", j, i, before ? "before" : "AFTER", ev_name(g[i + 1]), (g[i + 1] >> 8) & 0xfu, draws,
                                     static_cast<unsigned long long>(a), where(a));
                        if (ok)
                            for (int z = 0; z < 8; ++z) std::fprintf(f, " %08x", v[z]);
                        std::fputc('\n', f);
                    }
                    draws = 0;
                }
            }
            i += len;
        }
    }
    std::fprintf(f, "  %zu EVENT_WRITE with an address in the job; %zu draws after the last\n", ne, draws);
}
"""

SUBMIT = SUBMIT.replace("@RCOPS@", "0x%x" % RCOPS)
DUMP = (DUMP.replace("@XLO@", str(XLO)).replace("@XM@", "0x%x" % ((1 << (XHI - XLO + 1)) - 1))
        .replace("@YLO@", str(YLO)).replace("@YM@", "0x%x" % ((1 << (YHI - YLO + 1)) - 1))
        .replace("@FLO@", str(FLO)).replace("@FM@", "0x%x" % ((1 << (FHI - FLO + 1)) - 1)))
DUMP = DUMP.replace("val_or0(", "sd451d::val(")

t = "#include <array> // exp 0451 (u89, tag sd451d)\n" + t

# the indirect arguments at the submit, per piece
sub("std::vector<std::uint32_t> snap = {}; }; // sum: exp 0451 (tag cs451); snap: pw451 (u83)",
    "std::vector<std::uint32_t> snap = {}; std::vector<std::array<std::uint32_t, 7>> args = {}; }; // sum: exp 0451 (tag cs451); snap: pw451 (u83); args: sd451d (u89: dw, read ok, 5 words)")

# the submit-side namespace after pw451's
sub("} // namespace pw451\n", "} // namespace pw451\n" + SUBMIT)

# the submit: before wg451 keeps the slot
sub("        wg451::at_submit(static_cast<int>(cur), ws);\n",
    "        if (sd451::on() && !comp) sd451d::at_submit(ws); // exp 0451 (u89, tag sd451d)\n"
    "        wg451::at_submit(static_cast<int>(cur), ws);\n")

# the dump: more() before sd451c's dump, called at its end
sub("// under wg451::g_mu\ninline void dump(std::uint64_t ib1, std::uint32_t left) {\n",
    DUMP + "// under wg451::g_mu\ninline void dump(std::uint64_t ib1, std::uint32_t left) {\n")
sub("    std::fclose(f);\n    std::fprintf(stderr, \"[bc5] exp 0451 (u88, tag sd451c): job gp",
    "    more(f, *S, P, kc, start, left); // exp 0451 (u89, tag sd451d)\n"
    "    std::fclose(f);\n    std::fprintf(stderr, \"[bc5] exp 0451 (u88, tag sd451c): job gp")

open(out, "wb").write(t.encode("utf-8"))
print("sd451d: indirect arguments at the submit, DMA_DATA/CLEAR_STATE and depth-op rings, CLEAR_STATE in the walk, surface samples, twin, addressed events")
