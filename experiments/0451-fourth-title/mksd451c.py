# BC5 exp 0451 (u88, tag sd451c): the stuck draw, second form, backend direct.cpp (after mksd451b.py).
# usage: python3 -I mksd451c.py <direct.cpp after mksd451b.py> <out> [gfx10.json]
#   gfx10.json: Mesa's src/amd/registers/gfx10.json (default ~/src/mesa/src/amd/registers/gfx10.json, Mesa 0866ae7);
#   the register names, fields and the event names below are generated from it.
#
# Why (RUNS.md, u87): the u87 stop has the u86 form. The label shows piece 84's release landed and piece 88's did not,
# the CP is in piece 90, and all of 84-90 run in place. sd451b took the wrong window (the last pm451 mark, which only
# copied pieces carry) and the wrong copy (a staging buffer).
#
# BC5_0451_STUCK_DRAW=1 (the word of sd451b; normal only): at wg451's record, after sd451b's line (bc5_sd451_cp), under
# wg451's lock, into the private file ~/bc5-data/priv/t4/sd451c-<pid>-<ms>.txt (mode 600):
#  1. The job, named as pw451 names it. If CP_IB1 lies in a slot's image, that slot's job and the piece by its mark
#     (sd451b's rule). Otherwise the newest kept slot with a piece starting at CP_IB1. Each piece's words are what the
#     GPU got: for a copied piece, the slot image at its offset; for an in-place piece, the title's memory now and
#     pw451's snapshot at submit, with differences marked.
#  2. The window: from the piece of the last landed release to the CP's piece. A release is a RELEASE_MEM with
#     DATA_SEL 1 or 2, or a WRITE_DATA to memory. For each address written more than once in the job, the release
#     whose value the memory holds now has landed, and the next one to that address has not. The window starts at the
#     latest landed release that has an unlanded one after it. At most 32 pieces; without such a pair, the 8 pieces
#     up to the CP's.
#  3. The state in force, accumulated from the job's first piece to each draw in the window, across copied and in-place
#     pieces, as the GPU got it:
#     - SET_CONTEXT_REG 0x69, SET_SH_REG 0x76 and _INDEX 0x9b, SET_UCONFIG_REG 0x79 and _INDEX 0x7a;
#     - LOAD_SH_REG_INDEX 0x63 and LOAD_CONTEXT_REG_INDEX 0x9f, read from memory at dump time
#       (TODO(verify): DATA_FORMAT 1 read as NUM pairs of offset and value);
#     - SET_BASE, INDEX_BASE, INDEX_BUFFER_SIZE, INDEX_TYPE and NUM_INSTANCES.
#     The first draw of the window gets every register set in the job, by name. Each later draw gets the registers
#     changed since the draw before.
#     - Fields for a short list of depth, raster and geometry registers.
#     - Every *_BASE address (with its _HI/_EXT) and every shader program, checked as host-readable and as GPU-mapped
#       by the host's own test, kept from the last gfx submit.
#     State from before the job (an earlier submit) is not seen: a register not set in this job is "not set in the
#     job".
#  4. Draws in the window with their arguments. Indirect arguments are read through the SET_BASE in force: vertex or
#     index count, instance count, start, base vertex and start instance. Each value is flagged ZERO, HUGE (> 2^24)
#     or UNREADABLE.
#  5. EVENT_WRITE and RELEASE_MEM in the window by event name, and the job's event census.
#  6. The filter's changes in every copied piece from the job's start to the CP: the slot image against the title's
#     words, packet by packet. A packet is dropped when the copy is all NOP, else rewritten. Dropped or rewritten SET_*
#     are listed by register name, and EVENT_WRITE by event name. If the layouts part, that piece is not compared
#     further.
#  7. Were the depth surfaces (DB_Z_WRITE_BASE, DB_HTILE_DATA_BASE in force at the first window draw) written or
#     cleared this run? This covers only the jobs still kept (wg451 keeps each slot's last job). The census counts:
#     - jobs that bind the same Z write base, those that do so with Z_WRITE_ENABLE, and those with DEPTH_CLEAR_ENABLE
#       or DECOMPRESS_ENABLE in DB_RENDER_CONTROL;
#     - jobs, gfx or compute, that name the HTILE address in any dword (as a 256-byte base or a byte address).
# The tables are generated from Mesa's gfx10.json; register addresses follow its "map.at" (SET_CONTEXT_REG offset =
# (at - 0x28000) / 4, SET_SH_REG (at - 0xb000) / 4, SET_UCONFIG_REG (at - 0x30000) / 4).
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


SPACES = [(0x28000, 0x29000), (0xB000, 0xC000), (0x30000, 0x31000)]
names = {}
for r in J["register_mappings"]:
    a = r["map"]["at"]
    for sp, (lo, hi) in enumerate(SPACES):
        if lo <= a < hi:
            names.setdefault((sp, (a - lo) // 4), (r["name"], r.get("type_ref")))
rn = sorted(names.items())
FIELD_REGS = ["DB_Z_INFO", "DB_STENCIL_INFO", "DB_DEPTH_CONTROL", "DB_RENDER_CONTROL", "DB_RENDER_OVERRIDE",
              "DB_RENDER_OVERRIDE2", "DB_COUNT_CONTROL", "DB_HTILE_SURFACE", "DB_SHADER_CONTROL", "DB_DEPTH_VIEW",
              "DB_DEPTH_SIZE_XY", "DB_STENCIL_CONTROL", "DB_EQAA", "PA_SC_MODE_CNTL_0", "PA_SC_MODE_CNTL_1",
              "PA_CL_VTE_CNTL", "PA_CL_CLIP_CNTL", "PA_SU_SC_MODE_CNTL", "PA_SC_AA_CONFIG", "PA_SC_BINNER_CNTL_0",
              "VGT_SHADER_STAGES_EN", "VGT_GS_MODE", "GE_CNTL", "VGT_PRIMITIVE_TYPE", "VGT_INDEX_TYPE",
              "CB_TARGET_MASK", "CB_SHADER_MASK", "CB_COLOR_CONTROL", "SPI_SHADER_Z_FORMAT", "SPI_PS_INPUT_ENA"]
by_name = {v[0]: (k, v[1]) for k, v in names.items()}
fields = []
for n in FIELD_REGS:
    if n not in by_name or by_name[n][1] is None:
        continue
    (sp, off), tr = by_name[n]
    for fl in J["register_types"][tr]["fields"]:
        fields.append((sp, off, fl["bits"][0], fl["bits"][1], fl["name"]))
fields.sort()
ev = {e["value"]: e["name"] for e in J["enums"]["VGT_EVENT_TYPE"]["entries"]}

RN = ",\n".join('    {%d, 0x%x, "%s"}' % (sp, off, nm) for (sp, off), (nm, _) in rn)
RF = ",\n".join('    {%d, 0x%x, %d, %d, "%s"}' % f for f in fields)
EV = ", ".join('"%s"' % ev.get(i, "?") for i in range(64))

CODE = r"""// exp 0451 (u88, tag sd451c): see mksd451c.py; tables from Mesa's gfx10.json
namespace sd451c {
struct RN { std::uint8_t sp; std::uint16_t off; const char *name; };
inline const RN kRN[] = {
@RN@
};
struct RF { std::uint8_t sp; std::uint16_t off; std::uint8_t lo, hi; const char *name; };
inline const RF kRF[] = {
@RF@
};
inline const char *const kEv[64] = {@EV@};
inline const char *ev_name(std::uint32_t e) { return kEv[e & 63]; }
inline const char *const kSp[3] = {"ctx", "sh", "uc"};
inline const char *rname(int sp, std::uint32_t off) {
    std::size_t a = 0, b = sizeof kRN / sizeof kRN[0];
    while (a < b) {
        const std::size_t m = (a + b) / 2;
        if (kRN[m].sp < sp || (kRN[m].sp == sp && kRN[m].off < off)) a = m + 1;
        else b = m;
    }
    return a < sizeof kRN / sizeof kRN[0] && kRN[a].sp == sp && kRN[a].off == off ? kRN[a].name : nullptr;
}
inline bool rfind(const char *name, int *sp, std::uint32_t *off) {
    for (const RN &r : kRN)
        if (std::strcmp(r.name, name) == 0) { *sp = r.sp, *off = r.off; return true; }
    return false;
}
inline std::mutex g_mu;
inline std::function<bool(std::uint64_t, std::uint64_t)> g_mapped; // the host's test, from the last gfx submit
inline void keep_mapped(const std::function<bool(std::uint64_t, std::uint64_t)> &m) {
    if (!m) return;
    std::lock_guard<std::mutex> lk(g_mu);
    g_mapped = m;
}
inline const char *where(std::uint64_t a) {
    if (a == 0) return "zero";
    std::uint32_t w = 0;
    const bool r = pi451::read_safe(reinterpret_cast<const std::uint32_t *>(a), 1, &w);
    std::function<bool(std::uint64_t, std::uint64_t)> m;
    {
        std::lock_guard<std::mutex> lk(g_mu);
        m = g_mapped;
    }
    const int g = m ? (m(a, 4096) ? 1 : 0) : -1;
    if (g < 0) return r ? "host readable, GPU map unknown" : "NOT host readable, GPU map unknown";
    return g ? (r ? "GPU-mapped, host readable" : "GPU-mapped, NOT host readable") : (r ? "NOT GPU-mapped, host readable" : "NOT GPU-mapped, NOT host readable");
}
struct V { std::uint32_t v = 0; std::uint32_t piece = 0, dw = 0; char how = 'S'; }; // how: S set, L loaded from memory now
using State = std::map<std::uint32_t, V>; // (sp << 16) | off
inline std::uint32_t key(int sp, std::uint32_t off) { return (static_cast<std::uint32_t>(sp) << 16) | off; }
struct Misc { std::uint64_t base[4] = {}, index_base = 0; std::uint32_t index_size = 0, index_type = 0, num_inst = 0; bool has_ni = false, has_ib = false; };
inline bool get(const State &s, const char *name, std::uint32_t *v) {
    int sp = 0;
    std::uint32_t off = 0;
    if (!rfind(name, &sp, &off)) return false;
    auto it = s.find(key(sp, off));
    if (it == s.end()) return false;
    *v = it->second.v;
    return true;
}
inline void print_reg(FILE *f, std::uint32_t k, const V &x) {
    const int sp = static_cast<int>(k >> 16);
    const std::uint32_t off = k & 0xffffu;
    const char *n = rname(sp, off);
    std::fprintf(f, "    %s 0x%x %s = 0x%08x (piece %u +%u%s)", kSp[sp], off, n != nullptr ? n : "?", x.v, x.piece, x.dw, x.how == 'L' ? ", loaded from memory, read now" : "");
    bool any = false;
    for (const RF &r : kRF)
        if (r.sp == sp && r.off == off) {
            const std::uint32_t fv = (x.v >> r.lo) & (r.hi - r.lo >= 31 ? 0xffffffffu : ((1u << (r.hi - r.lo + 1)) - 1));
            if (fv != 0) std::fprintf(f, "%s%s=%u", any ? " " : ": ", r.name, fv), any = true;
        }
    std::fputc('\n', f);
}
// the addresses in a state: every *_BASE with its _HI/_EXT, the shader programs
inline void addresses(FILE *f, const State &s) {
    for (const auto &[k, x] : s) {
        const int sp = static_cast<int>(k >> 16);
        const char *n = rname(sp, k & 0xffffu);
        if (n == nullptr || x.v == 0) continue;
        const std::size_t L = std::strlen(n);
        std::uint64_t a = 0;
        if (sp == 0 && L > 5 && std::strcmp(n + L - 5, "_BASE") == 0) {
            char hn[96];
            std::uint32_t hi = 0;
            std::snprintf(hn, sizeof hn, "%s_HI", n);
            if (!get(s, hn, &hi)) {
                std::snprintf(hn, sizeof hn, "%s_EXT", n);
                get(s, hn, &hi);
            }
            a = (static_cast<std::uint64_t>(x.v) << 8) | (static_cast<std::uint64_t>(hi & 0xffu) << 40);
        } else if (sp == 1 && (std::strncmp(n, "SPI_SHADER_PGM_LO_", 18) == 0 || std::strcmp(n, "COMPUTE_PGM_LO") == 0)) {
            const auto h = s.find(k + 1);
            a = (static_cast<std::uint64_t>(x.v) << 8) | (static_cast<std::uint64_t>(h != s.end() ? h->second.v & 0xffu : 0u) << 40);
        } else continue;
        std::fprintf(f, "    address %s 0x%llx: %s\n", n, static_cast<unsigned long long>(a), where(a));
    }
}
inline const char *flag(std::uint32_t v, bool ok) { return !ok ? " UNREADABLE" : v == 0 ? " ZERO" : v > (1u << 24) ? " HUGE" : ""; }
// one packet's state effect; returns true for a draw
inline void apply(State &s, Misc &m, const std::uint32_t *w, std::size_t len, std::uint32_t piece, std::uint32_t dw) {
    const std::uint32_t op = (w[0] >> 8) & 0xff;
    int sp = -1;
    if (op == 0x69) sp = 0;
    if (op == 0x76 || op == 0x9b) sp = 1;
    if (op == 0x79 || op == 0x7a) sp = 2;
    if (sp >= 0 && len >= 3)
        for (std::size_t q = 2; q < len; ++q) s[key(sp, (w[1] & 0xffffu) + static_cast<std::uint32_t>(q - 2))] = {w[q], piece, dw, 'S'};
    if ((op == 0x63 || op == 0x9f) && len >= 5) {
        const int lsp = op == 0x63 ? 1 : 0;
        const std::uint64_t a = (static_cast<std::uint64_t>(w[2] & 0xffffu) << 32) | (w[1] & ~3u);
        const std::uint32_t n = std::min<std::uint32_t>(w[4] & 0x3fffu, 256);
        std::vector<std::uint32_t> b((w[3] >> 31) != 0 ? 2 * n : n);
        if (!b.empty() && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(a), b.size(), b.data())) {
            if ((w[3] >> 31) != 0)
                for (std::uint32_t q = 0; q < n; ++q) s[key(lsp, b[2 * q] & 0xffffu)] = {b[2 * q + 1], piece, dw, 'L'};
            else
                for (std::uint32_t q = 0; q < n; ++q) s[key(lsp, (w[3] & 0xffffu) + q)] = {b[q], piece, dw, 'L'};
        }
    }
    if (op == 0x11 && len >= 4) m.base[w[1] & 3] = (static_cast<std::uint64_t>(w[3] & 0xffffu) << 32) | (w[2] & ~7u);
    if (op == 0x26 && len >= 3) m.index_base = (static_cast<std::uint64_t>(w[2] & 0xffffu) << 32) | (w[1] & ~1u), m.has_ib = true;
    if (op == 0x13 && len >= 2) m.index_size = w[1];
    if (op == 0x2a && len >= 2) m.index_type = w[1];
    if (op == 0x2f && len >= 2) m.num_inst = w[1], m.has_ni = true;
}
inline bool is_draw(std::uint32_t op) { return op == 0x2d || op == 0x27 || op == 0x35 || op == 0x24 || op == 0x25 || op == 0x2c || op == 0x38 || op == 0x30; }
inline void draw(FILE *f, const Misc &m, const std::uint32_t *w, std::size_t len) {
    const std::uint32_t op = (w[0] >> 8) & 0xff;
    std::fprintf(f, "  DRAW %s:", sd451::op_name(op) != nullptr ? sd451::op_name(op) : "?");
    for (std::size_t q = 1; q < len && q < 10; ++q) std::fprintf(f, " %08x", w[q]);
    std::fprintf(f, "\n    NUM_INSTANCES %s%u, index base %s0x%llx (%s) size %u type %u\n", m.has_ni ? "" : "(not set in the job) ", m.num_inst, m.has_ib ? "" : "(not set in the job) ",
                 static_cast<unsigned long long>(m.index_base), where(m.index_base), m.index_size, m.index_type);
    if (op == 0x2d && len >= 2) std::fprintf(f, "    vertex count %u%s\n", w[1], flag(w[1], true));
    if (op == 0x27 && len >= 5) std::fprintf(f, "    index count %u%s, index buffer 0x%llx (%s), max %u\n", w[4], flag(w[4], true),
                                             static_cast<unsigned long long>((static_cast<std::uint64_t>(w[3] & 0xffffu) << 32) | w[2]),
                                             where((static_cast<std::uint64_t>(w[3] & 0xffffu) << 32) | w[2]), w[1]);
    if (op == 0x35 && len >= 4) std::fprintf(f, "    index count %u%s, offset %u, max %u\n", w[3], flag(w[3], true), w[2], w[1]);
    if ((op == 0x24 || op == 0x25 || op == 0x2c || op == 0x38) && len >= 2) {
        const std::uint64_t a = m.base[1] + w[1];
        std::uint32_t g[5] = {};
        const bool ok = m.base[1] != 0 && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(a), 5, g);
        if (op == 0x24 || op == 0x2c)
            std::fprintf(f, "    arguments at 0x%llx (SET_BASE 1 0x%llx + %u, %s): vertex count %u%s, instances %u%s, start vertex %u, start instance %u\n",
                         static_cast<unsigned long long>(a), static_cast<unsigned long long>(m.base[1]), w[1], where(a), g[0], flag(g[0], ok), g[1], flag(g[1], ok), g[2], g[3]);
        else
            std::fprintf(f, "    arguments at 0x%llx (SET_BASE 1 0x%llx + %u, %s): index count %u%s, instances %u%s, start index %u, base vertex %d, start instance %u\n",
                         static_cast<unsigned long long>(a), static_cast<unsigned long long>(m.base[1]), w[1], where(a), g[0], flag(g[0], ok), g[1], flag(g[1], ok), g[2],
                         static_cast<int>(g[3]), g[4]);
        if ((op == 0x2c || op == 0x38) && len >= 10) {
            const std::uint64_t ca = (static_cast<std::uint64_t>(w[7]) << 32) | (w[6] & ~3u);
            std::uint32_t cnt = 0;
            const bool cr = ca != 0 && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(ca), 1, &cnt);
            std::fprintf(f, "    MULTI: max count %u, count word 0x%llx %s %u, stride %u\n", w[5], static_cast<unsigned long long>(ca), cr ? "=" : "(none or unreadable)", cnt, w[8]);
        }
    }
}
} // namespace sd451c
@SPLIT@namespace bc5::direct { namespace { namespace sd451c { // exp 0451 (u88, tag sd451c): the dump, after wg451 (the file's anonymous namespace, as block A)
struct Pw { std::vector<std::uint32_t> g, live, snap; bool inplace = false, live_ok = false; };
// under wg451::g_mu
inline void dump(std::uint64_t ib1, std::uint32_t left) {
    namespace w = wg451;
    const w::Slot *S = nullptr;
    int sl = -1;
    std::size_t kc = 0;
    const std::size_t gap = pm451::on() ? pm451::kGap : 0;
    for (const auto &[i, s] : w::g_slot)
        if (s.cpu != nullptr && ib1 >= s.va && ib1 < s.va + s.size) {
            const std::uint64_t d = (ib1 - s.va) / 4;
            for (std::size_t j = 0; j < s.pcs.size(); ++j) {
                const std::size_t st = s.pcs[j].off >= gap ? s.pcs[j].off - gap : 0;
                if (d >= st && d < s.pcs[j].off + w::piece_len(s, j)) S = &s, sl = i, kc = j;
            }
        }
    if (S == nullptr)
        for (const auto &[i, s] : w::g_slot)
            for (std::size_t j = 0; j < s.pcs.size(); ++j)
                if (reinterpret_cast<std::uint64_t>(s.pcs[j].src) == ib1 && (S == nullptr || s.t_ns > S->t_ns)) S = &s, sl = i, kc = j;
    const char *home = std::getenv("HOME");
    char path[512];
    std::snprintf(path, sizeof path, "%s/bc5-data/priv/t4/sd451c-%d-%llu.txt", home != nullptr ? home : ".", static_cast<int>(::getpid()), static_cast<unsigned long long>(pi451::now_ns() / 1000000ull));
    std::FILE *f = std::fopen(path, "w");
    if (f == nullptr) { std::fprintf(stderr, "[bc5] exp 0451 (u88, tag sd451c): cannot open %s\n", path); return; }
    ::chmod(path, 0600);
    if (S == nullptr) {
        std::fprintf(f, "sd451c: CP_IB1 0x%llx is in no kept slot's image and starts no kept piece\n", static_cast<unsigned long long>(ib1));
        std::fclose(f);
        return;
    }
    std::fprintf(f, "sd451c: CP_IB1 0x%llx (BUFSZ %u left) is piece %zu of %zu of slot %d's job gp #%llu (ring %d, kernel seq %llu, %s)\n", static_cast<unsigned long long>(ib1), left, kc,
                 S->pcs.size(), sl, static_cast<unsigned long long>(S->gp), S->ring, static_cast<unsigned long long>(S->seq), S->comp ? "compute" : "gfx");
    // the words the GPU got
    std::vector<Pw> P(S->pcs.size());
    for (std::size_t j = 0; j < S->pcs.size(); ++j) {
        const w::Pc &c = S->pcs[j];
        Pw &p = P[j];
        p.inplace = c.inplace;
        if (c.n != 0 && c.n <= 0x20000 && c.src != nullptr) {
            p.live.assign(c.n, 0);
            p.live_ok = pi451::read_safe(c.src, c.n, p.live.data());
        }
        p.snap = c.snap;
        const std::size_t pn = w::piece_len(*S, j);
        if (c.inplace) p.g = p.live_ok ? p.live : p.snap;
        else if (S->cpu != nullptr && pn <= 0x20000 && (c.off + pn) * 4 <= S->size) p.g.assign(S->cpu + c.off, S->cpu + c.off + pn);
    }
    // releases: (address, value, piece, dw) in order
    struct Rel { std::uint64_t a; std::uint32_t v, piece, dw; };
    std::vector<Rel> rel;
    std::map<std::uint32_t, std::uint32_t> evc; // the job's event census
    for (std::size_t j = 0; j < P.size(); ++j) {
        const auto &g = P[j].g;
        for (std::size_t i = 0; i < g.size();) {
            const std::uint32_t h = g[i];
            const std::size_t len = tj451::plen(h);
            if (i + len > g.size()) break;
            const std::uint32_t op = (h >> 30) == 3 ? (h >> 8) & 0xff : 0x100u;
            if (op == 0x49 && len >= 7 && ((g[i + 2] >> 29) == 1 || (g[i + 2] >> 29) == 2))
                rel.push_back({(static_cast<std::uint64_t>(g[i + 4] & 0xffffu) << 32) | (g[i + 3] & ~3u), g[i + 5], static_cast<std::uint32_t>(j), static_cast<std::uint32_t>(i)});
            if (op == 0x37 && len >= 5 && ((g[i + 1] >> 8) & 0xf) == 5)
                for (std::size_t q = 4; q < len; ++q)
                    rel.push_back({((static_cast<std::uint64_t>(g[i + 3]) << 32) | (g[i + 2] & ~3u)) + 4 * (q - 4), g[i + q], static_cast<std::uint32_t>(j), static_cast<std::uint32_t>(i)});
            if (op == 0x46 && len >= 2) evc[g[i + 1] & 0x3f]++;
            if (op == 0x49 && len >= 2) evc[0x100u | (g[i + 1] & 0x3f)]++;
            i += len;
        }
    }
    std::map<std::uint64_t, std::vector<std::size_t>> by_a;
    for (std::size_t r = 0; r < rel.size(); ++r) by_a[rel[r].a].push_back(r);
    long start = -1;
    for (const auto &[a, v] : by_a) {
        if (v.size() < 2) continue;
        std::uint32_t now = 0;
        if (!pi451::read_safe(reinterpret_cast<const std::uint32_t *>(a), 1, &now)) continue;
        long landed = -1;
        for (std::size_t q = 0; q < v.size(); ++q)
            if (rel[v[q]].v == now) landed = static_cast<long>(q);
        if (landed < 0 || static_cast<std::size_t>(landed) + 1 >= v.size()) continue;
        const Rel &L = rel[v[static_cast<std::size_t>(landed)]], &N = rel[v[static_cast<std::size_t>(landed) + 1]];
        std::fprintf(f, "release address 0x%llx = 0x%x now: landed at piece %u +%u, the next (0x%x at piece %u +%u) did not\n", static_cast<unsigned long long>(a), now, L.piece, L.dw, N.v, N.piece, N.dw);
        if (static_cast<long>(L.piece) > start && L.piece <= kc) start = static_cast<long>(L.piece);
    }
    if (start < 0) {
        start = static_cast<long>(kc >= 8 ? kc - 8 : 0);
        std::fprintf(f, "no landed/unlanded release pair: the window is the 8 pieces up to the CP's\n");
    }
    if (kc - static_cast<std::size_t>(start) > 31) start = static_cast<long>(kc - 31);
    std::fprintf(f, "=== window: pieces %ld..%zu\n", start, kc);
    std::fprintf(f, "=== the job's events (EVENT_WRITE, RELEASE_MEM):");
    for (const auto &[e, n] : evc) std::fprintf(f, " %s%s x%u;", e >= 0x100 ? "RELEASE_MEM " : "", ev_name(e & 63), n);
    std::fprintf(f, "\n");
    // the walk: state from piece 0, draws and events in the window
    State s, last;
    Misc m;
    bool first = true;
    std::map<std::string, std::uint32_t> fch;
    for (std::size_t j = 0; j <= kc && j < P.size(); ++j) {
        const Pw &p = P[j];
        const bool win = static_cast<long>(j) >= start;
        const w::Pc &c = S->pcs[j];
        if (win) {
            std::fprintf(f, "=== piece %zu: guest %p, %zu dwords, %s%s\n", j, static_cast<const void *>(c.src), c.n, c.inplace ? "run in place" : "copied", j == kc ? ", CP_IB1's piece" : "");
            const std::vector<std::uint32_t> &o = c.inplace ? p.snap : p.live;
            for (std::size_t i = 0; i < p.g.size() && i < 8192; ++i)
                std::fprintf(f, "  +%04zu %08x %s%s\n", i, p.g[i], i < o.size() ? "" : "-", i < o.size() && o[i] != p.g[i] ? (c.inplace ? " * differs from the snapshot at submit" : " * the title's word differs") : "");
        }
        const auto &g = p.g;
        for (std::size_t i = 0; i < g.size();) {
            const std::uint32_t h = g[i];
            const std::size_t len = tj451::plen(h);
            if (i + len > g.size()) break;
            const std::uint32_t op = (h >> 30) == 3 ? (h >> 8) & 0xff : 0x100u;
            if ((h >> 30) == 3) apply(s, m, g.data() + i, len, static_cast<std::uint32_t>(j), static_cast<std::uint32_t>(i));
            if (win && op == 0x46 && len >= 2) std::fprintf(f, "  EVENT_WRITE +%zu %s (index %u)\n", i, ev_name(g[i + 1]), (g[i + 1] >> 8) & 0xf);
            if (win && op == 0x49 && len >= 7) std::fprintf(f, "  RELEASE_MEM +%zu %s, data sel %u, 0x%llx = 0x%x\n", i, ev_name(g[i + 1]), g[i + 2] >> 29,
                                                     static_cast<unsigned long long>((static_cast<std::uint64_t>(g[i + 4] & 0xffffu) << 32) | g[i + 3]), g[i + 5]);
            if (win && is_draw(op)) {
                std::fprintf(f, "  --- piece %zu +%zu:\n", j, i);
                draw(f, m, g.data() + i, len);
                if (first) {
                    std::fprintf(f, "    the state in force (set in this job, %zu registers):\n", s.size());
                    for (const auto &[k, x] : s) print_reg(f, k, x);
                    addresses(f, s);
                    first = false;
                } else {
                    std::fprintf(f, "    changed since the draw before:\n");
                    for (const auto &[k, x] : s) {
                        auto it = last.find(k);
                        if (it == last.end() || it->second.v != x.v) print_reg(f, k, x);
                    }
                }
                last = s;
            }
            i += len;
        }
        // the filter's changes in a copied piece: the slot image against the title's words
        if (!c.inplace && p.live_ok && !g.empty()) {
            const auto &L = p.live;
            std::size_t i = 0;
            while (i < L.size() && i < g.size()) {
                const std::size_t len = tj451::plen(L[i]);
                if (i + len > L.size() || i + len > g.size()) break;
                if (std::memcmp(L.data() + i, g.data() + i, len * 4) != 0) {
                    bool nop = true;
                    for (std::size_t q = 0; q < len; ++q) nop = nop && g[i + q] == policy::kNop;
                    nop = nop || ((g[i] >> 30) == 3 && ((g[i] >> 8) & 0xff) == 0x10 && tj451::plen(g[i]) == len);
                    const bool same_head = g[i] == L[i];
                    if (!nop && !same_head && (g[i] >> 30) == 3 && tj451::plen(g[i]) != len) {
                        std::fprintf(f, "  filter: piece %zu: the layouts part at +%zu (title 0x%08x, copy 0x%08x): not compared further\n", j, i, L[i], g[i]);
                        break;
                    }
                    const std::uint32_t op = (L[i] >> 30) == 3 ? (L[i] >> 8) & 0xff : 0x100u;
                    char b[160];
                    std::snprintf(b, sizeof b, "op 0x%02x %s", op, nop ? "dropped" : "rewritten");
                    fch[b]++;
                    int sp = -1;
                    if (op == 0x69) sp = 0;
                    if (op == 0x76 || op == 0x9b) sp = 1;
                    if (op == 0x79 || op == 0x7a) sp = 2;
                    if (sp >= 0 && len >= 3)
                        for (std::size_t q = 2; q < len; ++q)
                            if (nop || L[i + q] != g[i + q]) {
                                const char *n = rname(sp, (L[i + 1] & 0xffffu) + static_cast<std::uint32_t>(q - 2));
                                std::snprintf(b, sizeof b, "%s %s %s", nop ? "dropped" : "rewritten", kSp[sp], n != nullptr ? n : "?");
                                fch[b]++;
                            }
                    if (op == 0x46 && len >= 2) {
                        std::snprintf(b, sizeof b, "%s EVENT_WRITE %s", nop ? "dropped" : "rewritten", ev_name(L[i + 1]));
                        fch[b]++;
                    }
                }
                i += len;
            }
        }
    }
    std::fprintf(f, "=== the filter's changes in the copied pieces 0..%zu (the slot image against the title's words now):\n", kc);
    for (const auto &[k, n] : fch) std::fprintf(f, "  %s x%u\n", k.c_str(), n);
    if (fch.empty()) std::fprintf(f, "  none\n");
    // the depth surfaces in the kept jobs
    std::uint32_t zw = 0, zhi = 0, ht = 0, hthi = 0;
    const State &T = last.empty() ? s : last;
    const bool hz = get(T, "DB_Z_WRITE_BASE", &zw), hh = get(T, "DB_HTILE_DATA_BASE", &ht);
    get(T, "DB_Z_WRITE_BASE_HI", &zhi);
    get(T, "DB_HTILE_DATA_BASE_HI", &hthi);
    const std::uint64_t za = (static_cast<std::uint64_t>(zw) << 8) | (static_cast<std::uint64_t>(zhi & 0xffu) << 40), ha = (static_cast<std::uint64_t>(ht) << 8) | (static_cast<std::uint64_t>(hthi & 0xffu) << 40);
    std::fprintf(f, "=== the depth surfaces at the last window draw: Z write base %s0x%llx, HTILE %s0x%llx\n", hz ? "" : "(not set in the job) ", static_cast<unsigned long long>(za), hh ? "" : "(not set in the job) ",
                 static_cast<unsigned long long>(ha));
    std::size_t jobs = 0, bind = 0, bind_w = 0, clr = 0, dec = 0, named = 0;
    for (const auto &[i, x] : w::g_slot) {
        jobs++;
        State t2;
        Misc m2;
        bool b1 = false, bw = false, bc = false, bd = false, nm = false;
        for (std::size_t j = 0; j < x.pcs.size(); ++j) {
            const w::Pc &c = x.pcs[j];
            const std::size_t pn = w::piece_len(x, j);
            std::vector<std::uint32_t> g;
            if (c.inplace) {
                if (c.n == 0 || c.n > 0x20000) continue;
                g.assign(c.n, 0);
                if (!pi451::read_safe(c.src, c.n, g.data())) g = c.snap;
            } else if (x.cpu != nullptr && pn <= 0x20000 && (c.off + pn) * 4 <= x.size) g.assign(x.cpu + c.off, x.cpu + c.off + pn);
            for (std::size_t k = 0; k + 1 < g.size(); ++k)
                if (ht != 0 && (g[k] == ht || g[k] == static_cast<std::uint32_t>(ha))) nm = true;
            for (std::size_t q = 0; q < g.size();) {
                const std::size_t len = tj451::plen(g[q]);
                if (q + len > g.size()) break;
                if ((g[q] >> 30) == 3) {
                    apply(t2, m2, g.data() + q, len, static_cast<std::uint32_t>(j), static_cast<std::uint32_t>(q));
                    if (is_draw((g[q] >> 8) & 0xff) && hz) {
                        std::uint32_t z2 = 0, dc = 0, rc = 0;
                        if (get(t2, "DB_Z_WRITE_BASE", &z2) && z2 == zw) {
                            b1 = true;
                            if (get(t2, "DB_DEPTH_CONTROL", &dc) && ((dc >> 2) & 1) != 0) bw = true;
                            if (get(t2, "DB_RENDER_CONTROL", &rc)) bc = bc || (rc & 1) != 0, bd = bd || ((rc >> 12) & 1) != 0;
                        }
                    }
                }
                q += len;
            }
        }
        bind += b1, bind_w += bw, clr += bc, dec += bd, named += nm;
    }
    std::fprintf(f, "    over the %zu kept slots' last jobs: %zu draw with that Z write base, %zu of them with Z_WRITE_ENABLE, %zu with DEPTH_CLEAR_ENABLE, %zu with DECOMPRESS_ENABLE; %zu name the HTILE address in a dword\n",
                 jobs, bind, bind_w, clr, dec, named);
    std::fclose(f);
    std::fprintf(stderr, "[bc5] exp 0451 (u88, tag sd451c): job gp #%llu, CP in piece %zu, window from piece %ld: %s\n", static_cast<unsigned long long>(S->gp), kc, start, path);
}
} } } // namespace bc5::direct::(anonymous)::sd451c
"""
CODE = CODE.replace("@RN@", RN).replace("@RF@", RF).replace("@EV@", EV)
# the tables and the mapped test go after sd451 (used at the submit); the dump after wg451, at file scope
CODE_A, CODE_B = CODE.split("@SPLIT@")

a = t.index("// exp 0451 (u87, tag sd451): see mksd451b.py\nnamespace sd451 {")
b = t.index("} // namespace sd451\n", a) + len("} // namespace sd451\n")
t = t[:b] + CODE_A + t[b:]

# the host's mapped test, kept at each gfx submit
sub("        tl451::after_collect(cr, if451::mapped_or_readable(opt.mapped), tj451::on() && !comp); // exp 0451 (u86, tag tl451)\n",
    "        tl451::after_collect(cr, if451::mapped_or_readable(opt.mapped), tj451::on() && !comp); // exp 0451 (u86, tag tl451)\n"
    "        if (sd451::on() && !comp) sd451c::keep_mapped(opt.mapped); // exp 0451 (u88, tag sd451c)\n")

# the record: sd451b's line, then sd451c under wg451's lock
sub("extern \"C\" void bc5_sd451_cp(std::uint64_t ib1, std::uint32_t left, std::uint32_t off_reg, bool off_ok, FILE *f) { // exp 0451 (u87, tag sd451): see mksd451b.py",
    CODE_B + "static void sd451_cp_b(std::uint64_t ib1, std::uint32_t left, std::uint32_t off_reg, bool off_ok, FILE *f);\n"
    "extern \"C\" void bc5_sd451_cp(std::uint64_t ib1, std::uint32_t left, std::uint32_t off_reg, bool off_ok, FILE *f) { // exp 0451 (u88, tag sd451c): see mksd451c.py\n"
    "    sd451_cp_b(ib1, left, off_reg, off_ok, f);\n"
    "    if (f == nullptr || !bc5::direct::sd451::on()) return;\n"
    "    std::unique_lock<std::mutex> lk(bc5::direct::wg451::g_mu, std::defer_lock);\n"
    "    for (int i = 0; i < 1000 && !lk.try_lock(); ++i) std::this_thread::sleep_for(std::chrono::milliseconds(1));\n"
    "    if (!lk.owns_lock()) { std::fprintf(f, \"=== sd451c: wg451's lock not free: no dump\\n\"); return; }\n"
    "    bc5::direct::sd451c::dump(ib1, left);\n"
    "    std::fprintf(f, \"=== sd451c: written to the private dir (see stderr)\\n\");\n"
    "}\n"
    "static void sd451_cp_b(std::uint64_t ib1, std::uint32_t left, std::uint32_t off_reg, bool off_ok, FILE *f) { // exp 0451 (u87, tag sd451): see mksd451b.py")

open(out, "wb").write(t.encode("utf-8"))
