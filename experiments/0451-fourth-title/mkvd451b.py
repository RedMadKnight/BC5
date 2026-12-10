# BC5 exp 0451 (tag vd451): u37's catcher, direct.cpp after mkvw451b.py (normal only; rides on BC5_0451_LABEL_WINDOW=1).
# usage: python3 -I mkvd451b.py <direct.cpp after mkvw451b.py> <out>
#
# Why (u36, module 0010): gfx job #2815 never saw its own end-of-pipe release land; the devcoredump showed no
# pipeline block busy and the PFP stalled on an atomic's return data, with CP_IB1 inside an rc451 pool buffer.
# vw451 printed packets only as "op, dwords". vd451 adds, at the same job timeout:
#   - every decoded packet line now carries its raw dwords (up to 12) and its GPU address where known;
#   - RELEASE_MEM decoded field by field (EVENT_TYPE, EVENT_INDEX, GCR_CNTL and its bits, CACHE_POLICY, EXECUTE,
#     DST_SEL, INT_SEL, DATA_SEL); ATOMIC_MEM (op, command, address, source, compare, loop interval); COPY_DATA
#     (src/dst sel, count sel, write confirm, engine); LOAD_SH_REG_INDEX (index, address, register, format, count);
#     ACQUIRE_MEM (coher/GCR fields raw);
#   - for the label's two releases (V and V+1): BC5's packet and the title's original at the same piece offset,
#     side by side;
#   - every held rc451 record's image walked whole (not only its PFP waits), with offsets from the pool buffer's start
#     and the buffer's GPU address, so CP_IB1 from the devcoredump points at a line.
# Field positions: Mesa src/amd/common/sid.h (PKT3_RELEASE_MEM, S_490_*, PKT3_ATOMIC_MEM, PKT3_COPY_DATA,
# PKT3_LOAD_SH_REG_INDEX). TODO(verify): GCR_CNTL bit layout of RELEASE_MEM on gfx10.1 is taken from sid.h's
# S_490_GLM_WB..S_490_SEQ (bits 12-24); confirm against gfx1013 if a decision rests on one bit.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# raw dwords and full decodes in packet()
sub("""    } else if (op == 0x49 && len >= 8) {
        std::snprintf(s, sizeof s, "RELEASE_MEM event 0x%x to 0x%llx data 0x%x (dword 2 0x%08x)", d[i + 1] & 0x3fu,
                      static_cast<unsigned long long>((static_cast<std::uint64_t>(d[i + 3]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 4] & 0xffffu) << 32)), d[i + 5], d[i + 2]);
    } else {""", """    } else if (op == 0x49 && len >= 8) { // exp 0451 (tag vd451): field by field
        const std::uint32_t w1 = d[i + 1], w2 = d[i + 2], g = (w1 >> 12) & 0x1fffu;
        std::snprintf(s, sizeof s, "RELEASE_MEM event_type 0x%x event_index %u gcr_cntl 0x%x (glm_wb %u glm_inv %u glv_inv %u gl1_inv %u gl2_us %u gl2_range %u gl2_discard %u gl2_inv %u gl2_wb %u seq %u) "
                      "cache_policy %u execute %u; dst_sel %u int_sel %u data_sel %u; to 0x%llx data 0x%x:0x%x",
                      w1 & 0x3fu, (w1 >> 8) & 0xfu, g, g & 1u, (g >> 1) & 1u, (g >> 2) & 1u, (g >> 3) & 1u, (g >> 4) & 1u, (g >> 5) & 3u, (g >> 7) & 1u, (g >> 8) & 1u, (g >> 9) & 1u, (g >> 10) & 3u,
                      (w1 >> 25) & 3u, (w1 >> 28) & 1u, (w2 >> 16) & 3u, (w2 >> 24) & 7u, (w2 >> 29) & 7u,
                      static_cast<unsigned long long>((static_cast<std::uint64_t>(d[i + 3]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 4] & 0xffffu) << 32)), d[i + 6], d[i + 5]);
    } else if (op == 0x1e && len >= 9) { // vd451: ATOMIC_MEM
        const std::uint64_t a = (static_cast<std::uint64_t>(d[i + 2]) & ~7ull) | (static_cast<std::uint64_t>(d[i + 3]) << 32);
        const std::uint32_t v = now_at(a, ok);
        std::snprintf(s, sizeof s, "ATOMIC_MEM atomic 0x%x command %u cache_policy %u engine %u at 0x%llx src 0x%x:0x%x cmp 0x%x:0x%x loop_interval %u; now %s0x%x",
                      d[i + 1] & 0x7fu, (d[i + 1] >> 8) & 0xfu, (d[i + 1] >> 25) & 3u, (d[i + 1] >> 30) & 3u, static_cast<unsigned long long>(a), d[i + 5], d[i + 4], d[i + 7], d[i + 6],
                      len >= 10 ? d[i + 8] & 0x1fffu : 0u, ok ? "" : "(unreadable) ", v);
    } else if (op == 0x40 && len >= 6) { // vd451: COPY_DATA
        std::snprintf(s, sizeof s, "COPY_DATA src_sel %u dst_sel %u count_sel %u wr_confirm %u engine %u src 0x%x:0x%x dst 0x%x:0x%x",
                      d[i + 1] & 0xfu, (d[i + 1] >> 8) & 0xfu, (d[i + 1] >> 16) & 1u, (d[i + 1] >> 20) & 1u, (d[i + 1] >> 30) & 3u, d[i + 3], d[i + 2], d[i + 5], d[i + 4]);
    } else if (op == 0x63 && len >= 5) { // vd451: LOAD_SH_REG_INDEX
        std::snprintf(s, sizeof s, "LOAD_SH_REG_INDEX index %u address 0x%llx register 0x%x data_format %u count %u",
                      d[i + 1] & 3u, static_cast<unsigned long long>((static_cast<std::uint64_t>(d[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 2] & 0xffffu) << 32)),
                      d[i + 3] & 0xffffu, d[i + 3] >> 31, d[i + 4] & 0x3fffu);
    } else if (op == 0x58 && len >= 7) { // vd451: ACQUIRE_MEM, fields raw
        std::snprintf(s, sizeof s, "ACQUIRE_MEM coher_cntl 0x%x size 0x%x:0x%x base 0x%x:0x%x poll %u gcr_cntl 0x%x", d[i + 1], d[i + 3], d[i + 2], d[i + 5], d[i + 4], d[i + 6],
                      len >= 8 ? d[i + 7] : 0u);
    } else if (op == 0x15 && len >= 5) { // vd451: DISPATCH_DIRECT
        std::snprintf(s, sizeof s, "DISPATCH_DIRECT %u x %u x %u initiator 0x%x", d[i + 1], d[i + 2], d[i + 3], d[i + 4]);
    } else {""")
sub("""    std::fprintf(stderr, "[bc5] exp 0451 (tag vw451): %s +%zu: %s\\n", pre, base + i, s);
}""", """    char raw[140]; // exp 0451 (tag vd451): the packet's dwords
    std::size_t at = 0;
    for (std::size_t k = 0; k < len && k < 12 && at + 12 < sizeof raw; ++k) at += static_cast<std::size_t>(std::snprintf(raw + at, sizeof raw - at, " %08x", d[i + k]));
    raw[at] = 0;
    std::fprintf(stderr, "[bc5] exp 0451 (tag vw451): %s +%zu: %s [%s%s ]\\n", pre, base + i, s, raw, len > 12 ? " ..." : "");
}
// vd451: one release, BC5's against the title's original at the same piece offset
inline void release_pair(const char *what, const lt451::Site &s) {
    if (s.img == nullptr) return;
    const std::uint32_t *b = s.img + s.pbase + s.off;
    std::uint32_t g[8] = {};
    const bool gok = s.src != nullptr && pi451::read_safe(s.src + s.off, 8, g);
    char pre[96];
    std::snprintf(pre, sizeof pre, "%s, BC5's (piece %u +%u)", what, s.piece, s.off);
    packet(pre, b, 0, ((b[0] >> 16) & 0x3fffu) + 2u > 16u ? 8u : ((b[0] >> 16) & 0x3fffu) + 2u, 0);
    if (!gok) { std::fprintf(stderr, "[bc5] exp 0451 (tag vd451): %s, the title's original: not readable\\n", what); return; }
    std::snprintf(pre, sizeof pre, "%s, the title's original", what);
    packet(pre, g, 0, ((g[0] >> 16) & 0x3fffu) + 2u > 8u ? 8u : ((g[0] >> 16) & 0x3fffu) + 2u, 0);
    for (int k = 0; k < 8; ++k)
        if (b[k] != g[k]) std::fprintf(stderr, "[bc5] exp 0451 (tag vd451): %s: dword %d differs, BC5 0x%08x, original 0x%08x\\n", what, k, b[k], g[k]);
}""")
# the two releases side by side, after the window walks
sub("""    std::lock_guard<std::mutex> lk(rc451::g_mu); // the held records: PFP waits and REWINDs in their images
""", """    if (fa) release_pair("the release of the label's value now", a); // exp 0451 (tag vd451)
    if (fb) release_pair("the release of the next value", b);
    std::lock_guard<std::mutex> lk(rc451::g_mu); // the held records: PFP waits and REWINDs in their images
""")
# held records walked whole, offsets from the buffer's start, with the buffer's GPU address
sub("""        std::fprintf(stderr, "[bc5] exp 0451 (tag vw451): %s: its PFP-engine waits and REWINDs, and its last packets:\\n", pre);
        const std::uint32_t *d = rc451::g_pool[p->buf].cpu + rc451::kD;
        const std::size_t n = p->img_n - rc451::kD;
        walk(pre, d, n, 0, n, 64, true, true);
        walk(pre, d, n, n > 48 ? n - 48 : 0, n, 24, false);
""", """        std::fprintf(stderr, "[bc5] exp 0451 (tag vd451): %s: buffer at GPU 0x%llx, its image from dword %zu; every packet, +dwords from the image's start:\\n", pre,
                     static_cast<unsigned long long>(rc451::g_pool[p->buf].va), static_cast<std::size_t>(rc451::kD));
        const std::uint32_t *d = rc451::g_pool[p->buf].cpu + rc451::kD;
        const std::size_t n = p->img_n - rc451::kD;
        walk(pre, d, n, 0, n, 4000, false);
""")
open(out, "wb").write(t.encode("utf-8"))
print("vd451b: raw dwords and full decodes in vw451's window; the label's releases against the title's originals; held pool images walked whole")
