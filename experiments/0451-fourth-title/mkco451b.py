# BC5 exp 0451 (tag co451): u63's catcher, backend/direct.cpp (after mkcr451b.py). BC5_0451_COHER_DECODE=1.
# usage: python3 -I mkco451b.py <direct.cpp> <out>
#
# Why (u62a, 2026-12-07 19:37): the gfx CP held inside job 3273's title-order segment #157, a 4294-dword segment
# with no packet wait, run from continuation 318's rc451 image (IB1 inside the pool, 982 dwords left to fetch).
# CP_BUSY_STAT had COHER_CNT_NEQ_ZERO with PFP/ME parsing; GRBM showed GE, PA, SC, DB, SPI and SX busy; 0 waves.
# wg451 walks the IB1 only when it starts a BC5 slot's kernel IB, so the pool image was not decoded.
#
# co451 (catcher; normal and lean builds alike, like wg451's backend part; off unless set; the host calls it from
# wg451's record, so it needs BC5_0451_ME_WHERE=1 and acts on the normal build only):
#   - finds the region the CP's IB1 is in: an rc451 pool buffer's continuation image (its length from the newest
#     rc451 record of that buffer) or a BC5 slot's kernel IB;
#   - the fetch point: the IB taken as running from CP_IB1_BASE to the region's end, fetched = that length minus
#     CP_IB1_BUFSZ (CP_IB1_OFFSET from the quick dump printed beside it);
#   - finds pm451's marks in the region (COPY_DATA of the GPU clock into pm451's buffer) and prints one line per
#     marked piece: piece, continuation, guest address, dwords, mark ran or not, and its draws, dispatches,
#     ACQUIRE_MEM, EVENT_WRITE, RELEASE_MEM, waits and register loads counted;
#   - decodes the held piece (the last one whose mark ran) packet by packet: draws with their indirect arguments read
#     now (SET_BASE index 1's base plus the packet's offset), the index buffer's size beside an indexed draw,
#     ACQUIRE_MEM field by field with GCR_CNTL's bits named, EVENT_WRITE and RELEASE_MEM events, WAIT_REG_MEM with the
#     value now, WRITE_DATA, DMA_DATA, register loads; runs of SET_* packets are counted, not listed;
#   - marks the fetch point in that list (and lists 48 packets before it when it is in another piece).
# Output goes into wg451's private fault file (the title's words: never committed).
# Packet numbers and fields: Mesa src/amd/common/sid.h (PKT3_* and the S_586_* GCR_CNTL bits; TODO(verify) the commit
# for gfx10); ACQUIRE_MEM's gfx10 dwords (COHER_CNTL, SIZE, SIZE_HI, BASE, BASE_HI, POLL_INTERVAL, GCR_CNTL) as
# radeonsi's gfx10_emit_cache_flush emits them (TODO(verify) the commit); SET_BASE index 1 as the draw-indirect base
# (radeonsi si_state_draw.cpp, TODO(verify)); indirect argument layouts as Vulkan's VkDrawIndirectCommand and
# VkDrawIndexedIndirectCommand.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


CO = r'''// exp 0451 (tag co451): u63, see mkco451b.py
namespace bc5::direct::co451 {
inline bool on() {
    static const bool b = gp451::said("co451", gp451::env1("BC5_0451_COHER_DECODE"),
                                      "BC5_0451_COHER_DECODE=1 (at BC5's record: the packets at the CP's fetch point decoded; the held piece's draws, indirect arguments, ACQUIRE_MEM and cache events)");
    return b;
}
inline const char *opname(std::uint32_t op) {
    switch (op) {
    case 0x10: return "NOP";
    case 0x11: return "SET_BASE";
    case 0x13: return "INDEX_BUFFER_SIZE";
    case 0x15: return "DISPATCH_DIRECT";
    case 0x16: return "DISPATCH_INDIRECT";
    case 0x1e: return "ATOMIC_MEM";
    case 0x22: return "COND_EXEC";
    case 0x24: return "DRAW_INDIRECT";
    case 0x25: return "DRAW_INDEX_INDIRECT";
    case 0x26: return "INDEX_BASE";
    case 0x27: return "DRAW_INDEX_2";
    case 0x28: return "CONTEXT_CONTROL";
    case 0x2a: return "INDEX_TYPE";
    case 0x2c: return "DRAW_INDIRECT_MULTI";
    case 0x2d: return "DRAW_INDEX_AUTO";
    case 0x2f: return "NUM_INSTANCES";
    case 0x35: return "DRAW_INDEX_OFFSET_2";
    case 0x37: return "WRITE_DATA";
    case 0x38: return "DRAW_INDEX_INDIRECT_MULTI";
    case 0x3c: return "WAIT_REG_MEM";
    case 0x3f: return "INDIRECT_BUFFER";
    case 0x40: return "COPY_DATA";
    case 0x42: return "PFP_SYNC_ME";
    case 0x46: return "EVENT_WRITE";
    case 0x49: return "RELEASE_MEM";
    case 0x50: return "DMA_DATA";
    case 0x58: return "ACQUIRE_MEM";
    case 0x59: return "REWIND";
    case 0x5e: return "LOAD_UCONFIG_REG";
    case 0x5f: return "LOAD_SH_REG";
    case 0x61: return "LOAD_CONTEXT_REG";
    case 0x63: return "LOAD_SH_REG_INDEX";
    case 0x69: return "SET_CONTEXT_REG";
    case 0x6a: return "SET_CONTEXT_REG_INDEX";
    case 0x76: return "SET_SH_REG";
    case 0x79: return "SET_UCONFIG_REG";
    case 0x7a: return "SET_UCONFIG_REG_INDEX";
    case 0x93: return "WAIT_REG_MEM64";
    case 0x9b: return "SET_SH_REG_INDEX";
    case 0x9f: return "LOAD_CONTEXT_REG_INDEX";
    default: return nullptr;
    }
}
inline bool is_set(std::uint32_t op) { return op == 0x69 || op == 0x6a || op == 0x76 || op == 0x79 || op == 0x7a || op == 0x9b || op == 0x10; }
inline bool is_draw(std::uint32_t op) { return op == 0x24 || op == 0x25 || op == 0x27 || op == 0x2c || op == 0x2d || op == 0x35 || op == 0x38; }
inline bool is_load(std::uint32_t op) { return op == 0x5e || op == 0x5f || op == 0x61 || op == 0x63 || op == 0x64 || op == 0x9f; }
// GCR_CNTL (ACQUIRE_MEM's last dword on gfx10; RELEASE_MEM's dword1 12:24 holds its own form): Mesa sid.h S_586_*
inline void gcr(FILE *f, std::uint32_t g) {
    std::fprintf(f, " [GLI_INV %u GL1_RANGE %u%s%s%s%s%s%s GL2_US %u GL2_RANGE %u%s%s%s SEQ %u]", g & 3u, (g >> 2) & 3u, (g >> 4) & 1u ? " GLM_WB" : "", (g >> 5) & 1u ? " GLM_INV" : "",
                 (g >> 6) & 1u ? " GLK_WB" : "", (g >> 7) & 1u ? " GLK_INV" : "", (g >> 8) & 1u ? " GLV_INV" : "", (g >> 9) & 1u ? " GL1_INV" : "", (g >> 10) & 1u, (g >> 11) & 3u,
                 (g >> 13) & 1u ? " GL2_DISCARD" : "", (g >> 14) & 1u ? " GL2_INV" : "", (g >> 15) & 1u ? " GL2_WB" : "", (g >> 16) & 3u);
}
struct Mk { std::size_t at = 0; std::uint64_t id = 0, cont = 0, jid = 0, ts = 0; std::uint32_t piece = 0, n = 0; const std::uint32_t *src = nullptr; bool known = false; };
struct Cnt { std::size_t draws = 0, disp = 0, acq = 0, ev = 0, rel = 0, waits = 0, loads = 0, sets = 0, other = 0, dw = 0; };
template <class M> bool trylock(M &m) {
    for (int i = 0; i < 1000; ++i) {
        if (m.try_lock()) return true;
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    return false;
}
// one packet, in full; base: the draw-indirect base seen so far, ib: INDEX_BASE, ibn: INDEX_BUFFER_SIZE
inline void line(FILE *f, const std::uint32_t *p, std::size_t len, std::size_t at, std::uint64_t base, std::uint64_t ib, std::uint32_t ibn) {
    const std::uint32_t h = p[0], op = (h >> 8) & 0xffu;
    const char *nm = opname(op);
    std::fprintf(f, "  +%zu %s", at, nm != nullptr ? nm : "op");
    if (nm == nullptr) std::fprintf(f, " 0x%02x", op);
    std::fprintf(f, " (%zu dw):", len);
    for (std::size_t k = 1; k < len && k < 10; ++k) std::fprintf(f, " %08x", p[k]);
    if (len > 10) std::fprintf(f, " ...");
    if (op == 0x58 && len >= 8) {
        std::fprintf(f, " | COHER_CNTL 0x%08x SIZE 0x%x_%08x BASE 0x%x_%08x POLL 0x%x GCR_CNTL 0x%x", p[1], p[3], p[2], p[5], p[4], p[6], p[7]);
        gcr(f, p[7]);
    } else if (op == 0x46 && len >= 2) {
        std::fprintf(f, " | event type 0x%x index %u", p[1] & 0x3fu, (p[1] >> 8) & 0xfu);
    } else if (op == 0x49 && len >= 7) {
        std::fprintf(f, " | event type 0x%x index %u GCR 0x%x DST_SEL %u INT_SEL %u DATA_SEL %u address 0x%llx", p[1] & 0x3fu, (p[1] >> 8) & 0xfu, (p[1] >> 12) & 0x1fffu, (p[2] >> 16) & 3u,
                     (p[2] >> 24) & 7u, p[2] >> 29, static_cast<unsigned long long>(gp451::a64(p[3], p[4])));
    } else if ((op == 0x3c && len >= 7) || (op == 0x93 && len >= 9)) {
        const bool mem = ((p[1] >> 4) & 1u) != 0;
        std::fprintf(f, " | fn %u %s %s ref 0x%x mask 0x%x", p[1] & 7u, mem ? "memory" : "register", ((p[1] >> 8) & 1u) != 0 ? "PFP" : "ME", p[4], p[5]);
        if (mem) {
            std::uint32_t v = 0;
            const std::uint64_t a = gp451::a64(p[2], p[3]);
            if (gp451::read_safe(a, &v, 4)) std::fprintf(f, " at 0x%llx, now 0x%x", static_cast<unsigned long long>(a), v);
            else std::fprintf(f, " at 0x%llx (unread)", static_cast<unsigned long long>(a));
        }
    } else if ((op == 0x24 || op == 0x25) && len >= 5) {
        const std::uint64_t a = base + p[1];
        std::uint32_t g[5] = {};
        const std::size_t gn = op == 0x24 ? 4 : 5;
        if (base != 0 && gp451::read_safe(a, g, gn * 4)) {
            if (op == 0x24) std::fprintf(f, " | args at 0x%llx now: vertices %u instances %u first vertex %u first instance %u", static_cast<unsigned long long>(a), g[0], g[1], g[2], g[3]);
            else std::fprintf(f, " | args at 0x%llx now: indices %u instances %u first index %u vertex offset %d first instance %u; index buffer 0x%llx, %u indices", static_cast<unsigned long long>(a), g[0],
                              g[1], g[2], static_cast<int>(g[3]), g[4], static_cast<unsigned long long>(ib), ibn);
            if (op == 0x25 && static_cast<std::uint64_t>(g[0]) + g[2] > ibn) std::fprintf(f, " -- BEYOND THE INDEX BUFFER");
        } else {
            std::fprintf(f, " | args at base 0x%llx + 0x%x: %s", static_cast<unsigned long long>(base), p[1], base == 0 ? "no SET_BASE seen" : "unread");
        }
    } else if (op == 0x11 && len >= 4) {
        std::fprintf(f, " | base index %u, 0x%llx", p[1] & 0xfu, static_cast<unsigned long long>(gp451::a64(p[2], p[3])));
    } else if (op == 0x37 && len >= 4) {
        std::fprintf(f, " | DST_SEL %u address 0x%llx", (p[1] >> 8) & 0xfu, static_cast<unsigned long long>(gp451::a64(p[2], p[3])));
    }
    std::fputc('\n', f);
}
} // namespace bc5::direct::co451
extern "C" void bc5_co451_decode(std::uint64_t ib1, std::uint32_t left, std::uint32_t off_reg, bool off_ok, FILE *f) {
    namespace c = bc5::direct::co451;
    namespace w = bc5::direct::wg451;
    namespace r = bc5::direct::rc451;
    namespace p = bc5::direct::pm451;
    namespace gp451 = bc5::direct::gp451;
    if (f == nullptr || !c::on()) return;
    std::fprintf(f, "=== co451: the packets at the CP's fetch point (CP_IB1_BASE 0x%llx, BUFSZ %u left; CP_IB1_OFFSET %s0x%x)\n", static_cast<unsigned long long>(ib1), left, off_ok ? "" : "(not read) ", off_reg);
    std::uint64_t base = 0;
    std::size_t n = 0;
    char what[200] = "";
    const std::uint64_t span = static_cast<std::uint64_t>(r::kBufDw) * 4;
    if (ib1 >= r::kPoolVa && ib1 < r::kPoolVa + r::kPoolMax * span) {
        const std::size_t pb = static_cast<std::size_t>((ib1 - r::kPoolVa) / span);
        base = r::kPoolVa + pb * span + r::kD * 4;
        if (!c::trylock(r::g_mu)) {
            std::fprintf(f, "co451: rc451's lock not free in 1 s\n");
            return;
        }
        {
            std::lock_guard<std::remove_reference_t<decltype(r::g_mu)>> lk(r::g_mu, std::adopt_lock);
            std::uint64_t id = 0;
            for (const auto &q : r::g_recs)
                if (q->buf == pb && q->id >= id) id = q->id, n = q->img_n;
            std::snprintf(what, sizeof what, "rc451 pool buffer %zu's continuation image (record #%llu, %zu dwords)", pb, static_cast<unsigned long long>(id), n);
        }
    } else {
        if (!c::trylock(w::g_mu)) {
            std::fprintf(f, "co451: wg451's lock not free in 1 s\n");
            return;
        }
        std::lock_guard<std::remove_reference_t<decltype(w::g_mu)>> lk(w::g_mu, std::adopt_lock);
        for (const auto &[k, s] : w::g_slot)
            for (const auto &[va, dw] : s.ibs)
                if (ib1 >= va && ib1 < va + static_cast<std::uint64_t>(dw) * 4) {
                    base = va, n = dw;
                    std::snprintf(what, sizeof what, "BC5 slot %d's kernel IB at 0x%llx (%u dwords), job gp #%llu", k, static_cast<unsigned long long>(va), dw, static_cast<unsigned long long>(s.gp));
                }
    }
    if (n == 0 || ib1 < base || ib1 >= base + n * 4) {
        std::fprintf(f, "co451: the IB1 is in no region BC5 knows the length of (%s): not decoded\n", what[0] != 0 ? what : "not the pool, not a kept slot IB");
        return;
    }
    std::vector<std::uint32_t> v(n);
    bool ok = false;
    if (c::trylock(w::g_mu)) {
        std::lock_guard<std::remove_reference_t<decltype(w::g_mu)>> lk(w::g_mu, std::adopt_lock);
        ok = w::rd(base, n, v.data());
    }
    if (!ok) {
        std::fprintf(f, "co451: %s: not readable\n", what);
        return;
    }
    const std::size_t ib_at = static_cast<std::size_t>((ib1 - base) / 4), ib_n = n - ib_at;
    const std::size_t fetch = left <= ib_n ? ib_at + (ib_n - left) : static_cast<std::size_t>(-1);
    std::fprintf(f, "region: %s; the IB1 starts at its dword %zu; ", what, ib_at);
    if (fetch != static_cast<std::size_t>(-1)) std::fprintf(f, "taken to run to the region's end (%zu dwords), the fetch point is dword %zu\n", ib_n, fetch);
    else std::fprintf(f, "BUFSZ %u is more than the %zu dwords to the region's end: the IB is not the region's tail, no fetch point\n", left, ib_n);
    // pass 1: pm451's marks and the packet counts per marked piece
    std::vector<c::Mk> mk;
    std::vector<c::Cnt> cn(1);
    const std::uint64_t mva = p::g_va;
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = v[i];
        const std::size_t len = gp451::plen(h);
        if (i + len > n) break;
        const std::uint32_t op = (h >> 30) == 3 ? (h >> 8) & 0xffu : 0x100u;
        if (op == 0x40 && len >= 6 && mva != 0) {
            const std::uint64_t a = gp451::a64(v[i + 4], v[i + 5]);
            if (a >= mva && a < mva + p::kN * 8) {
                c::Mk m;
                m.at = i;
                const std::size_t e = static_cast<std::size_t>((a - mva) / 8);
                if (c::trylock(p::g_mu)) {
                    std::lock_guard<std::remove_reference_t<decltype(p::g_mu)>> lk(p::g_mu, std::adopt_lock);
                    const p::M &q = p::g_m[e];
                    m.id = q.id, m.cont = q.cont, m.jid = q.jid, m.piece = q.piece, m.n = q.n, m.src = q.src, m.known = q.id % p::kN == e;
                }
                m.ts = p::ts(m.id);
                mk.push_back(m);
                cn.emplace_back();
            }
        }
        c::Cnt &k = cn.back();
        k.dw += len;
        if (op == 0x15 || op == 0x16) k.disp++;
        else if (c::is_draw(op)) k.draws++;
        else if (op == 0x58) k.acq++;
        else if (op == 0x46) k.ev++;
        else if (op == 0x49) k.rel++;
        else if (op == 0x3c || op == 0x93) k.waits++;
        else if (c::is_load(op)) k.loads++;
        else if (op <= 0xff && c::is_set(op)) k.sets++;
        else k.other++;
        i += len;
    }
    std::fprintf(f, "--- %zu pm451 marks in the region (piece order as BC5 laid it out)\n", mk.size());
    std::size_t held = static_cast<std::size_t>(-1);
    for (std::size_t j = 0; j <= mk.size(); ++j) {
        const c::Cnt &k = cn[j];
        const std::size_t from = j == 0 ? 0 : mk[j - 1].at, to = j < mk.size() ? mk[j].at : n;
        if (j == 0) std::fprintf(f, "before the first mark:");
        else {
            const c::Mk &m = mk[j - 1];
            if (m.ts != 0) held = j - 1;
            std::fprintf(f, "mark id %llu%s: job %llu cont %llu piece %u, guest %p, %u dwords; %s;", static_cast<unsigned long long>(m.id), m.known ? "" : " (entry reused)", static_cast<unsigned long long>(m.jid),
                         static_cast<unsigned long long>(m.cont), m.piece, static_cast<const void *>(m.src), m.n, m.ts != 0 ? "RAN" : "not run");
        }
        std::fprintf(f, " dwords %zu-%zu: %zu draws, %zu dispatches, %zu ACQUIRE_MEM, %zu EVENT_WRITE, %zu RELEASE_MEM, %zu waits, %zu loads, %zu sets, %zu other%s\n", from, to, k.draws, k.disp, k.acq, k.ev, k.rel,
                     k.waits, k.loads, k.sets, k.other, fetch >= from && fetch < to ? "  <<< the fetch point is in here" : "");
    }
    // pass 2: the held piece in full (the last mark that ran), else the 400 dwords before the fetch point
    std::size_t from = 0, to = n;
    if (held != static_cast<std::size_t>(-1)) {
        from = mk[held].at, to = held + 1 < mk.size() ? mk[held + 1].at : n;
        std::fprintf(f, "--- the held piece: mark id %llu, piece %u (the last mark that ran), dwords %zu-%zu, packet by packet\n", static_cast<unsigned long long>(mk[held].id), mk[held].piece, from, to);
    } else {
        if (fetch != static_cast<std::size_t>(-1)) from = fetch > 400 ? fetch - 400 : 0, to = std::min(n, fetch + 64);
        std::fprintf(f, "--- no mark ran in the region: dwords %zu-%zu around the fetch point, packet by packet (the region is decoded from its start)\n", from, to);
    }
    std::uint64_t dbase = 0, ibase = 0;
    std::uint32_t ibn = 0;
    std::size_t lines = 0, setrun = 0, said_fetch = 0;
    std::vector<std::size_t> starts;
    for (std::size_t i = 0; i < n && lines < 3000;) {
        const std::uint32_t h = v[i];
        const std::size_t len = gp451::plen(h);
        if (i + len > n) break;
        const std::uint32_t op = (h >> 30) == 3 ? (h >> 8) & 0xffu : 0x100u;
        if (op == 0x11 && len >= 4 && (v[i + 1] & 0xfu) == 1) dbase = gp451::a64(v[i + 2], v[i + 3]);
        if (op == 0x26 && len >= 3) ibase = gp451::a64(v[i + 1], v[i + 2]);
        if (op == 0x13 && len >= 2) ibn = v[i + 1];
        starts.push_back(i);
        if (i >= from && i < to) {
            if (fetch != static_cast<std::size_t>(-1) && !said_fetch && i + len > fetch) {
                if (setrun != 0) std::fprintf(f, "  (%zu SET_*/NOP packets)\n", setrun), setrun = 0;
                std::fprintf(f, "  <<< the CP's fetch point (dword %zu) >>>\n", fetch), said_fetch = 1, lines++;
            }
            if (op <= 0xff && c::is_set(op)) setrun++;
            else {
                if (setrun != 0) std::fprintf(f, "  (%zu SET_*/NOP packets)\n", setrun), setrun = 0, lines++;
                c::line(f, v.data() + i, len, i, dbase, ibase, ibn);
                lines++;
            }
        }
        i += len;
    }
    if (setrun != 0) std::fprintf(f, "  (%zu SET_*/NOP packets)\n", setrun);
    // the fetch point in another piece: the 48 packets before it
    if (fetch != static_cast<std::size_t>(-1) && (fetch < from || fetch >= to)) {
        std::size_t k = 0;
        while (k < starts.size() && starts[k] <= fetch) ++k;
        const std::size_t k0 = k > 48 ? k - 48 : 0;
        std::fprintf(f, "--- the 48 packets before the fetch point (dword %zu), outside the held piece\n", fetch);
        for (std::size_t q = k0; q < k && q < starts.size(); ++q) {
            const std::size_t i = starts[q];
            c::line(f, v.data() + i, gp451::plen(v[i]), i, 0, 0, 0);
        }
    }
    std::fprintf(f, "=== co451 end\n");
    std::fprintf(stderr, "[bc5] exp 0451 (tag co451): at BC5's record: %s, fetch point %zd, %zu marks, held piece %s; the decode is in wg451's file\n", what,
                 fetch == static_cast<std::size_t>(-1) ? static_cast<ssize_t>(-1) : static_cast<ssize_t>(fetch), mk.size(),
                 held == static_cast<std::size_t>(-1) ? "none (no mark ran)" : std::to_string(mk[held].piece).c_str());
    std::fflush(stderr);
}
'''
sub('// exp 0451 (tag wg451): u29f (see mkwg451b.py)\nextern "C" void bc5_wg451_where(', CO + '// exp 0451 (tag wg451): u29f (see mkwg451b.py)\nextern "C" void bc5_wg451_where(')
open(out, "wb").write(t.encode("utf-8"))
print("co451b: at BC5's record the CP's fetch-point region decoded: pm451's marked pieces counted, the held piece's draws, indirect arguments, ACQUIRE_MEM and cache events (BC5_0451_COHER_DECODE=1)")
