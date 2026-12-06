# BC5 exp 0451 (tag pm451): u29s's backend catcher, after mkvw451b.py (direct.cpp, normal and lean; off by default).
# usage: python3 -I mkpm451b.py <direct.cpp after mkvw451b.py> <out>
# BC5_0451_PIECE_MARK=1 (needs BC5_0451_REWIND_CONT=1): a mark before every copied piece, and the title's order at a timeout.
#   - Each piece BC5 copies (a job's pieces after the root, and every piece of an rc451 continuation) gets an 8-dword
#     gap in front of it. The gap holds COPY_DATA of the GPU clock (SRC_SEL TIMESTAMP, 64 bits, WR_CONFIRM; the ME
#     engine, as radv_query.c:2832 writes its timestamps; u29s's PFP-engine form hung the PFP on its first mark) into
#     its own entry of a reserved rc451 pool buffer, then two NOPs. An
#     INDIRECT_BUFFER (not _CNST) that BC5 points at the piece enters at the gap, 8 dwords longer. The host keeps for
#     each mark its job, continuation, piece, guest address and ring. Packet fields: Mesa 0866ae7
#     src/amd/common/sid.h lines 98-115 and src/amd/common/ac_cmdbuf_cp.c ac_emit_cp_copy_data.
#   - At a job timeout: the newest mark each ring ran; then each recent gfx job with some of its marks run and some not
#     (and the timed-out one) is walked from its root as BC5 read it, in the title's chain order (calls followed,
#     chains followed, a REWIND's tail followed as a new segment), reading the guest's memory now. For each segment:
#     which BC5 copy holds it and whether its mark ran; its memory waits (engine, fn, reference, value now) and its
#     writes (RELEASE_MEM, WRITE_DATA, COPY_DATA, ATOMIC_MEM), the trace label's only counted. Then the job's marks in
#     the order the GPU clock shows they ran, with their title-order segments, and for every unmet wait the writers of
#     its address in this job, before or after it in the title's order.
# Why (top, 2026-12-06): u29r showed dcb #2370 waiting (continuation #123) for compute labels that compute writes only
# after waiting for labels the same dcb writes later. If that is the title's own order the PS5 would deadlock too; this
# tells which of three it is: BC5 runs pieces in another order, the writers are on another queue, or a wait is decoded
# differently.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


CORE = r"""} // namespace lt451
namespace pm451 { // exp 0451 (tag pm451): BC5_0451_PIECE_MARK, see mkpm451b.py
inline bool on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_PIECE_MARK") && pi451::env1("BC5_0451_REWIND_CONT");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag pm451): BC5_0451_PIECE_MARK=1 (a GPU-clock mark (ME) before every copied piece; at a job timeout the hung gfx jobs walked in the title's chain order next to the order their marks ran)\n");
        return v;
    }();
    return b;
}
constexpr std::size_t kN = (1u << 20) / 8; // 8-byte entries in the reserved 1 MiB pool buffer
constexpr std::size_t kGap = 8;
struct M { std::uint64_t id = 0, jid = 0, seq = 0, cont = 0; const std::uint32_t *src = nullptr; std::uint32_t n = 0, piece = 0; int ring = -1; bool comp = false; };
struct Root { std::uint64_t jid = 0, seq = 0, t_ns = 0; int ring = -1; const std::uint32_t *src = nullptr; std::vector<std::uint32_t> copy; };
inline std::mutex g_mu;
inline M g_m[kN];                 // under g_mu
inline std::uint64_t g_next = 1;  // under g_mu
inline Root g_root[16];           // the last gfx roots, under g_mu
inline std::uint64_t g_root_n = 0;
inline std::atomic<long> g_buf{-1};
inline bool g_failed = false;     // under rc451::g_mu
inline std::uint64_t g_va = 0;
inline std::uint32_t *g_cpu = nullptr;
inline thread_local std::vector<std::uint64_t> t_ids;
inline thread_local std::uint64_t t_root = 0; // g_root_n + 1 of this submit's root, 0: none
inline bool ready() { return on() && g_buf.load(std::memory_order_acquire) >= 0; }
inline void set_buf(long b, std::uint64_t va, std::uint32_t *cpu) {
    g_va = va, g_cpu = cpu;
    for (std::size_t i = 0; i < kN; ++i) reinterpret_cast<volatile std::uint64_t *>(cpu)[i] = 0;
    g_buf.store(b, std::memory_order_release);
    std::fprintf(stderr, "[bc5] exp 0451 (tag pm451): the marks' buffer is rc451 pool buffer %ld at 0x%llx (%zu entries), kept busy\n", b, static_cast<unsigned long long>(va), kN);
}
inline std::uint64_t assign(std::uint64_t jid, std::uint64_t seq, std::uint64_t cont, const std::uint32_t *src, std::size_t n, std::size_t piece, int ring, bool comp) {
    std::lock_guard<std::mutex> lk(g_mu);
    const std::uint64_t id = g_next++;
    M &m = g_m[id % kN];
    m.id = id, m.jid = jid, m.seq = seq, m.cont = cont, m.src = src, m.n = static_cast<std::uint32_t>(n), m.piece = static_cast<std::uint32_t>(piece), m.ring = ring, m.comp = comp;
    reinterpret_cast<volatile std::uint64_t *>(g_cpu)[id % kN] = 0;
    return id;
}
inline void emit(std::uint32_t *d, std::uint64_t id, bool) { // 8 dwords, the same on gfx and compute
    const std::uint64_t a = g_va + (id % kN) * 8;
    d[0] = 0xC0044000u;                                                         // PKT3(COPY_DATA, 4)
    d[1] = 9u | (5u << 8) | (1u << 16) | (1u << 20); // SRC TIMESTAMP, DST MEM, COUNT_SEL, WR_CONFIRM; the ME as radv (u29s: the PFP hung on it)
    d[2] = 0, d[3] = 0;
    d[4] = static_cast<std::uint32_t>(a), d[5] = static_cast<std::uint32_t>(a >> 32);
    d[6] = policy::kNop, d[7] = policy::kNop;
}
inline std::uint64_t ts(std::uint64_t id) {
    const volatile std::uint64_t *p = reinterpret_cast<const volatile std::uint64_t *>(g_cpu) + id % kN;
    __builtin_ia32_mfence();
    __builtin_ia32_clflush(const_cast<const void *>(static_cast<const volatile void *>(p)));
    __builtin_ia32_mfence();
    return *p;
}
inline void keep_root(std::uint64_t jid, int ring, const std::uint32_t *src, std::size_t n) {
    std::lock_guard<std::mutex> lk(g_mu);
    Root &r = g_root[g_root_n % 16];
    r.jid = jid, r.seq = 0, r.ring = ring, r.src = src, r.t_ns = pi451::now_ns();
    r.copy.assign(src, src + n);
    t_root = ++g_root_n;
}
inline void note_seq(std::uint64_t seq) {
    std::lock_guard<std::mutex> lk(g_mu);
    for (const std::uint64_t id : t_ids)
        if (g_m[id % kN].id == id) g_m[id % kN].seq = seq;
    if (t_root != 0 && g_root_n - t_root < 16) g_root[(t_root - 1) % 16].seq = seq;
    t_ids.clear();
    t_root = 0;
}
} // namespace pm451
namespace rc451 {
inline bool on() {"""
sub("} // namespace lt451\nnamespace rc451 {\ninline bool on() {", CORE)

# the continuation: a gap before each piece, its mark, IBs and the trampoline entering at the gap
sub("    std::size_t at = kD;\n", "    std::size_t at = kD;\n    const bool pm_c = pm451::ready(); // exp 0451 (tag pm451)\n")
sub("""        off[j] = at;
        at += (room[j] + 7) & ~std::size_t{7};
""", """        if (pm_c) at += pm451::kGap; // exp 0451 (tag pm451): its mark's gap
        off[j] = at;
        at += (room[j] + 7) & ~std::size_t{7};
""")
sub("""                        const std::uint64_t va = B.va + off[q] * 4;
                        d[i + 1] = static_cast<std::uint32_t>(va);
                        d[i + 2] = static_cast<std::uint32_t>(va >> 32) & 0xffffu;
                        d[i + 3] = (d[i + 3] & ~0xfffffu) | static_cast<std::uint32_t>(room[q]);
""", """                        const std::uint64_t va = B.va + off[q] * 4;
                        d[i + 1] = static_cast<std::uint32_t>(va);
                        d[i + 2] = static_cast<std::uint32_t>(va >> 32) & 0xffffu;
                        d[i + 3] = (d[i + 3] & ~0xfffffu) | static_cast<std::uint32_t>(room[q]);
                        if (pm_c && op == 0x3f) { // exp 0451 (tag pm451): enter at the mark
                            const std::uint64_t vm = va - pm451::kGap * 4;
                            d[i + 1] = static_cast<std::uint32_t>(vm);
                            d[i + 2] = static_cast<std::uint32_t>(vm >> 32) & 0xffffu;
                            d[i + 3] = (d[i + 3] & ~0xfffffu) | static_cast<std::uint32_t>(room[q] + pm451::kGap);
                        }
""")
sub("""    if (lt451::on()) // exp 0451 (tag lt451)
        for (std::size_t j = 0; j < np; ++j)
            lt451::scan(img.data()""", """    if (pm_c) // exp 0451 (tag pm451): each piece's mark
        for (std::size_t j = 0; j < np; ++j)
            pm451::emit(img.data() + (off[j] - kD - pm451::kGap),
                        pm451::assign(0, rec.seq_set ? rec.seq : 0, rec.id, cr.pieces[j].src, cr.pieces[j].n, j, rec.ring, rec.comp), rec.comp);
    if (lt451::on()) // exp 0451 (tag lt451)
        for (std::size_t j = 0; j < np; ++j)
            lt451::scan(img.data()""")
sub("    const std::uint64_t va = B.va + off[0] * 4;\n",
    "    const std::uint64_t va = B.va + (off[0] - (pm_c ? pm451::kGap : 0)) * 4; // exp 0451 (tag pm451): at the mark\n")
sub("    c[3] = static_cast<std::uint32_t>(room[0]) | (1u << 20) | (1u << 23);\n",
    "    c[3] = static_cast<std::uint32_t>(room[0] + (pm_c ? pm451::kGap : 0)) | (1u << 20) | (1u << 23);\n")

# the submit: the buffer (once), the gaps after every other layout pass
sub("""    const Piece &last = pieces.back();
    const std::size_t flag_off = last.off + last.padded; // experiment 0052: 8 dwords
""", """    bool pm_mark = false; // exp 0451 (tag pm451): an 8-dword gap before every piece after the root
    if (pm451::on()) {
        if (!pm451::ready()) {
            std::lock_guard<std::mutex> lk(rc451::g_mu);
            if (!pm451::ready() && !pm451::g_failed) {
                if (rc451::alloc_one(impl_->dev)) {
                    const std::size_t b = rc451::g_pool_n - 1;
                    rc451::g_pool[b].busy = true;
                    pm451::set_buf(static_cast<long>(b), rc451::g_pool[b].va, rc451::g_pool[b].cpu);
                    impl_->list_gen++;
                } else {
                    pm451::g_failed = true;
                    std::fprintf(stderr, "[bc5] exp 0451 (tag pm451): no pool buffer for the marks: no marks\\n");
                }
            }
        }
        pm_mark = pm451::ready();
        if (pm_mark)
            for (std::size_t k = 1; k < pieces.size(); ++k) pieces[k].off = pieces[k - 1].off + pieces[k - 1].padded + pm451::kGap;
    }
    const Piece &last = pieces.back();
    const std::size_t flag_off = last.off + last.padded; // experiment 0052: 8 dwords
""")
# the found loop: enter at the mark
sub("""                        if (const std::size_t ext = sc439_pb[static_cast<std::size_t>(&q - pieces.data())].size(); ext != 0) // exp 0439 (tag sr439c)
                            d[i + 3] = (d[i + 3] & ~0xfffffu) | static_cast<std::uint32_t>(q.n + ext);
""", """                        if (const std::size_t ext = sc439_pb[static_cast<std::size_t>(&q - pieces.data())].size(); ext != 0) // exp 0439 (tag sr439c)
                            d[i + 3] = (d[i + 3] & ~0xfffffu) | static_cast<std::uint32_t>(q.n + ext);
                        if (pm_mark && op == 0x3f && &q != pieces.data()) { // exp 0451 (tag pm451): enter at the mark
                            const std::uint64_t vm = va - pm451::kGap * 4;
                            d[i + 1] = static_cast<std::uint32_t>(vm & 0xffffffffu);
                            d[i + 2] = static_cast<std::uint32_t>((vm >> 32) & 0xffffu);
                            d[i + 3] = (d[i + 3] & ~0xfffffu) | ((d[i + 3] + static_cast<std::uint32_t>(pm451::kGap)) & 0xfffffu);
                        }
""")
# the late copy (pk451) points IBs the same way
sub("""                        if (const std::size_t ext = sc439_pb[q].size(); ext != 0) fo[i + 3] = (fo[i + 3] & ~0xfffffu) | static_cast<std::uint32_t>(pieces[q].n + ext);
""", """                        if (const std::size_t ext = sc439_pb[q].size(); ext != 0) fo[i + 3] = (fo[i + 3] & ~0xfffffu) | static_cast<std::uint32_t>(pieces[q].n + ext);
                        if (pm_mark && op == 0x3f && q != 0) { // exp 0451 (tag pm451): enter at the mark
                            const std::uint64_t vm = va - pm451::kGap * 4;
                            fo[i + 1] = static_cast<std::uint32_t>(vm & 0xffffffffu);
                            fo[i + 2] = static_cast<std::uint32_t>((vm >> 32) & 0xffffu);
                            fo[i + 3] = (fo[i + 3] & ~0xfffffu) | ((fo[i + 3] + static_cast<std::uint32_t>(pm451::kGap)) & 0xfffffu);
                        }
""")
# the marks written into the gaps, the gfx root kept
sub("    const std::size_t padded = pro_padded + pieces[0].padded; // the CP runs prologue then IB\n",
    """    if (pm_mark) { // exp 0451 (tag pm451): each copied piece's mark, in its gap
        pm451::t_ids.clear();
        pm451::t_root = 0;
        const std::uint64_t jid = lt451::on() ? lt451::t_jid : 0;
        for (std::size_t k = 1; k < pieces.size(); ++k) {
            if (k < inplace.size() && inplace[k] != 0) continue;
            const std::uint64_t id = pm451::assign(jid, 0, 0, pieces[k].src, pieces[k].n, k, static_cast<int>(ring), comp);
            pm451::emit(dst + pieces[k].off - pm451::kGap, id, comp);
            pm451::t_ids.push_back(id);
        }
        if (!comp) pm451::keep_root(jid, static_cast<int>(ring), ib.data(), ib.size());
    }
    const std::size_t padded = pro_padded + pieces[0].padded; // the CP runs prologue then IB
""")
sub("    if (r.rc == 0 && lt451::on()) lt451::note_seq(lt451::t_jid, ring, req.seq_no); // exp 0451 (tag lt451)\n",
    "    if (r.rc == 0 && lt451::on()) lt451::note_seq(lt451::t_jid, ring, req.seq_no); // exp 0451 (tag lt451)\n"
    "    if (pm451::ready()) { if (r.rc == 0) pm451::note_seq(req.seq_no); else pm451::t_ids.clear(), pm451::t_root = 0; } // exp 0451 (tag pm451)\n")

WALK = r"""} // namespace vw451
namespace pm451 { // exp 0451 (tag pm451): the title's chain order at a timeout
struct Ctx {
    std::map<const std::uint32_t *, std::vector<const M *>> by_src; // this job's marks
    std::map<const std::uint32_t *, std::vector<std::size_t>> segs_of; // guest address -> title-order segments
    struct W { std::size_t seg, off; std::uint64_t a; std::uint32_t fn, ref, mask, now; bool ok, pfp; };
    struct X { std::size_t seg, off; std::uint64_t a; std::uint32_t data; char what; };
    std::vector<W> waits;
    std::vector<X> writes;
    std::size_t segs = 0, lines = 0;
    bool capped = false;
    std::uint64_t t0 = 0;
};
inline bool met(std::uint32_t fn, std::uint32_t v, std::uint32_t ref, std::uint32_t mask) { // WAIT_REG_MEM functions: Mesa 0866ae7 src/amd/common/sid.h:91-93
    const std::uint32_t x = v & mask;
    switch (fn) {
    case 0: return true;
    case 1: return x < ref;
    case 2: return x <= ref;
    case 3: return x == ref;
    case 4: return x != ref;
    case 5: return x >= ref;
    case 6: return x > ref;
    default: return false;
    }
}
inline void line(Ctx &c, const char *fmt, ...) __attribute__((format(printf, 2, 3)));
inline void line(Ctx &c, const char *fmt, ...) {
    if (c.lines++ >= 3000) return;
    char b[512];
    va_list ap;
    va_start(ap, fmt);
    std::vsnprintf(b, sizeof b, fmt, ap);
    va_end(ap);
    std::fprintf(stderr, "[bc5] exp 0451 (tag pm451): %s\n", b);
}
inline void where(Ctx &c, char *o, std::size_t on, const std::uint32_t *src, std::size_t n) {
    auto it = c.by_src.find(src);
    if (it == c.by_src.end()) { std::snprintf(o, on, "no BC5 copy of its own (inside the copy before it, or not copied)"); return; }
    std::size_t at = 0;
    o[0] = 0;
    for (const M *m : it->second) {
        if (at + 96 >= on) break;
        const std::uint64_t t = ts(m->id);
        at += static_cast<std::size_t>(std::snprintf(o + at, on - at, "%s%s %llu piece %u (%u dw%s): %s", at == 0 ? "" : "; ", m->cont != 0 ? "continuation" : "job",
                                                     static_cast<unsigned long long>(m->cont != 0 ? m->cont : m->jid), m->piece, m->n, m->n == n ? "" : ", another size",
                                                     t == 0 ? "mark NOT run" : "mark ran"));
        if (t != 0 && at + 32 < on) at += static_cast<std::size_t>(std::snprintf(o + at, on - at, " +%llu", static_cast<unsigned long long>(t - c.t0)));
    }
}
inline void walk(Ctx &c, const std::uint32_t *src, std::size_t n, const std::uint32_t *given, int depth, const char *how) {
    std::vector<std::uint32_t> buf;
    for (int hop = 0;; ++hop) {
        if (c.segs >= 800 || depth > 8 || hop > 4096) {
            if (!c.capped) line(c, "walk capped (800 segments, depth 8 or 4096 chains)");
            c.capped = true;
            return;
        }
        const std::uint32_t *d = given;
        if (d == nullptr) {
            buf.assign(n, 0);
            if (n == 0 || n > 0xfffffu || !pi451::read_safe(src, n, buf.data())) { line(c, "  (%s to %p, %zu dwords: unreadable)", how, static_cast<const void *>(src), n); return; }
            d = buf.data();
        }
        const std::size_t seg = c.segs++;
        c.segs_of[src].push_back(seg);
        char w[640];
        where(c, w, sizeof w, src, n);
        line(c, "order #%zu: depth %d, %s, guest %p, %zu dwords; BC5: %s", seg, depth, how, static_cast<const void *>(src), n, w);
        std::size_t tw = 0, tr = 0;
        std::uint32_t tw_lo = ~0u, tw_hi = 0, tr_lo = ~0u, tr_hi = 0;
        const std::uint64_t tl = lt451::addr();
        const std::uint32_t *next = nullptr, *next_given = nullptr;
        std::size_t next_n = 0;
        const char *next_how = nullptr;
        for (std::size_t i = 0; i < n;) {
            const std::uint32_t h = d[i], type = h >> 30;
            std::size_t len = 1;
            if (type == 3 || type == 0) { const std::uint32_t k = (h >> 16) & 0x3fff; len = k == 0x3fff ? 1 : k + 2; }
            if (i + len > n) break;
            const std::uint32_t op = type == 3 ? (h >> 8) & 0xff : 0x100u;
            if (op == 0x3c && len >= 7 && (d[i + 1] & 0x10u) != 0) {
                const std::uint64_t a = (static_cast<std::uint64_t>(d[i + 2]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 3] & 0xffffu) << 32);
                if (a == tl) { tw++, tw_lo = std::min(tw_lo, d[i + 4]), tw_hi = std::max(tw_hi, d[i + 4]); }
                else {
                    bool ok = false;
                    const std::uint32_t v = vw451::now_at(a, ok);
                    const bool pfp = (d[i + 1] & 0x100u) != 0;
                    c.waits.push_back({seg, i, a, d[i + 1] & 7u, d[i + 4], d[i + 5], v, ok, pfp});
                    line(c, "  #%zu +%zu: WAIT_REG_MEM %s 0x%llx fn %u ref 0x%x mask 0x%x (dword 1 0x%08x); now %s0x%x: %s", seg, i, pfp ? "PFP" : "ME", static_cast<unsigned long long>(a),
                         d[i + 1] & 7u, d[i + 4], d[i + 5], d[i + 1], ok ? "" : "(unreadable) ", v, !ok ? "?" : met(d[i + 1] & 7u, v, d[i + 4], d[i + 5]) ? "met" : "NOT met");
                }
            } else if (op == 0x49 && len >= 8) {
                const std::uint64_t a = (static_cast<std::uint64_t>(d[i + 3]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 4] & 0xffffu) << 32);
                if (a == tl) { tr++, tr_lo = std::min(tr_lo, d[i + 5]), tr_hi = std::max(tr_hi, d[i + 5]); }
                else {
                    c.writes.push_back({seg, i, a, d[i + 5], 'R'});
                    line(c, "  #%zu +%zu: RELEASE_MEM event 0x%x to 0x%llx data 0x%x (dword 2 0x%08x)", seg, i, d[i + 1] & 0x3fu, static_cast<unsigned long long>(a), d[i + 5], d[i + 2]);
                }
            } else if (op == 0x37 && len >= 5) {
                const std::uint32_t ds = (d[i + 1] >> 8) & 0xfu;
                const std::uint64_t a = static_cast<std::uint64_t>(d[i + 2]) | (static_cast<std::uint64_t>(d[i + 3]) << 32);
                if (ds == 5 || ds == 2) {
                    c.writes.push_back({seg, i, a, d[i + 4], 'W'});
                    line(c, "  #%zu +%zu: WRITE_DATA to 0x%llx data 0x%x (%zu dwords, dword 1 0x%08x)", seg, i, static_cast<unsigned long long>(a), d[i + 4], len - 4, d[i + 1]);
                }
            } else if (op == 0x40 && len >= 6) {
                const std::uint32_t ds = (d[i + 1] >> 8) & 0xfu;
                const std::uint64_t a = static_cast<std::uint64_t>(d[i + 4]) | (static_cast<std::uint64_t>(d[i + 5]) << 32);
                if (ds == 5 || ds == 2) {
                    c.writes.push_back({seg, i, a, d[i + 2], 'C'});
                    line(c, "  #%zu +%zu: COPY_DATA to 0x%llx (dword 1 0x%08x, source 0x%08x%08x)", seg, i, static_cast<unsigned long long>(a), d[i + 1], d[i + 3], d[i + 2]);
                }
            } else if (op == 0x1e && len >= 4) {
                const std::uint64_t a = static_cast<std::uint64_t>(d[i + 2]) | (static_cast<std::uint64_t>(d[i + 3]) << 32);
                c.writes.push_back({seg, i, a, len >= 5 ? d[i + 4] : 0, 'A'});
                line(c, "  #%zu +%zu: ATOMIC_MEM 0x%llx (dword 1 0x%08x)", seg, i, static_cast<unsigned long long>(a), d[i + 1]);
            } else if (op == 0x59 && len >= 2) {
                std::uint32_t now = 0;
                const bool rv = pi451::read_safe(src + i + 1, 1, &now);
                line(c, "  #%zu +%zu: REWIND (VALID %s as read, %s now); its tail is the next segment", seg, i, (d[i + 1] & 0x80000000u) != 0 ? "set" : "clear",
                     !rv ? "unreadable" : (now & 0x80000000u) != 0 ? "set" : "clear");
                next = src + i + 2, next_n = n - i - 2, next_given = given != nullptr ? given + i + 2 : nullptr, next_how = "after a REWIND";
                break;
            } else if ((op == 0x3f || op == 0x33) && len >= 4) {
                const std::uint64_t a = (static_cast<std::uint64_t>(d[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 2] & 0xffffu) << 32);
                const std::size_t tn = d[i + 3] & 0xfffffu;
                const bool chain = (d[i + 3] & (1u << 20)) != 0;
                line(c, "  #%zu +%zu: %s %s to 0x%llx, %zu dwords", seg, i, op == 0x33 ? "INDIRECT_BUFFER_CNST" : "INDIRECT_BUFFER", chain ? "chain" : "call", static_cast<unsigned long long>(a), tn);
                if (op == 0x3f && chain) {
                    next = reinterpret_cast<const std::uint32_t *>(a), next_n = tn, next_given = nullptr, next_how = "chained";
                    break;
                }
                if (op == 0x3f) walk(c, reinterpret_cast<const std::uint32_t *>(a), tn, nullptr, depth + 1, "called");
            }
            i += len;
        }
        if (tw + tr != 0)
            line(c, "  #%zu: the trace label: %zu waits (refs 0x%x..0x%x), %zu releases (data 0x%x..0x%x)", seg, tw, tw == 0 ? 0 : tw_lo, tw_hi, tr, tr == 0 ? 0 : tr_lo, tr_hi);
        if (next == nullptr) return;
        src = next, n = next_n, given = next_given, how = next_how;
    }
}
inline void at_timeout(std::uint64_t seq_to) {
    if (!ready()) return;
    static std::atomic<int> said{0};
    if (said.fetch_add(1) >= 1) return;
    std::vector<M> ms;
    std::vector<Root> roots;
    {
        std::lock_guard<std::mutex> lk(g_mu);
        const std::uint64_t last = g_next - 1, first = last >= kN ? last - kN + 1 : 1;
        for (std::uint64_t id = first; id <= last; ++id)
            if (g_m[id % kN].id == id) ms.push_back(g_m[id % kN]);
        for (std::uint64_t k = g_root_n, m = 0; k > 0 && m < 16; --k, ++m) roots.push_back(g_root[(k - 1) % 16]);
    }
    std::vector<std::uint64_t> tv(ms.size());
    std::map<std::pair<int, bool>, std::size_t> newest;
    for (std::size_t i = 0; i < ms.size(); ++i) {
        tv[i] = ts(ms[i].id);
        if (tv[i] == 0) continue;
        auto [it, fresh] = newest.try_emplace(std::make_pair(ms[i].ring, ms[i].comp), i);
        if (!fresh && tv[i] > tv[it->second]) it->second = i;
    }
    std::fprintf(stderr, "[bc5] exp 0451 (tag pm451): a job timed out (seq %llu): %zu marks kept, %zu gfx roots; the newest mark each ring ran:\n", static_cast<unsigned long long>(seq_to), ms.size(), roots.size());
    for (const auto &[k, i] : newest) {
        const M &m = ms[i];
        std::fprintf(stderr, "[bc5] exp 0451 (tag pm451):   %s ring %d: mark %llu at %llu: %s %llu piece %u, guest %p, %u dwords, job seq %llu\n", k.second ? "compute" : "gfx", k.first,
                     static_cast<unsigned long long>(m.id), static_cast<unsigned long long>(tv[i]), m.cont != 0 ? "continuation" : "job",
                     static_cast<unsigned long long>(m.cont != 0 ? m.cont : m.jid), m.piece, static_cast<const void *>(m.src), m.n, static_cast<unsigned long long>(m.seq));
    }
    int walked = 0;
    for (const Root &r : roots) {
        std::size_t total = 0, ran = 0;
        for (std::size_t i = 0; i < ms.size(); ++i)
            if (!ms[i].comp && ms[i].ring == r.ring && ms[i].seq == r.seq && r.seq != 0) total++, ran += tv[i] != 0 ? 1 : 0;
        const bool want = r.seq != 0 && ((ran != 0 && ran < total) || r.seq == seq_to);
        std::fprintf(stderr, "[bc5] exp 0451 (tag pm451): gfx job %llu (seq %llu, ring %d, root %p, %zu dwords, %.1f ms ago): %zu of its %zu marks ran%s\n", static_cast<unsigned long long>(r.jid),
                     static_cast<unsigned long long>(r.seq), r.ring, static_cast<const void *>(r.src), r.copy.size(), static_cast<double>(pi451::now_ns() - r.t_ns) / 1e6, ran, total,
                     want && walked < 2 ? ": walked in the title's order" : "");
        if (!want || walked >= 2) continue;
        walked++;
        Ctx c;
        c.t0 = ~0ull;
        std::vector<std::size_t> mine;
        for (std::size_t i = 0; i < ms.size(); ++i)
            if (!ms[i].comp && ms[i].ring == r.ring && ms[i].seq == r.seq) {
                c.by_src[ms[i].src].push_back(&ms[i]);
                mine.push_back(i);
                if (tv[i] != 0) c.t0 = std::min(c.t0, tv[i]);
            }
        if (c.t0 == ~0ull) c.t0 = 0;
        walk(c, r.src, r.copy.size(), r.copy.data(), 0, "the root as BC5 read it");
        std::sort(mine.begin(), mine.end(), [&](std::size_t a, std::size_t b) {
            const std::uint64_t x = tv[a] == 0 ? ~0ull : tv[a], y = tv[b] == 0 ? ~0ull : tv[b];
            return x != y ? x < y : ms[a].id < ms[b].id;
        });
        std::fprintf(stderr, "[bc5] exp 0451 (tag pm451): gfx job %llu: its %zu marks in the order the GPU clock shows they ran (then those not run, in BC5's order):\n", static_cast<unsigned long long>(r.jid), mine.size());
        std::size_t shown = 0;
        for (const std::size_t i : mine) {
            if (shown++ >= 600) break;
            const M &m = ms[i];
            std::string so;
            auto it = c.segs_of.find(m.src);
            if (it == c.segs_of.end()) so = "none";
            else for (std::size_t s : it->second) so += (so.empty() ? "#" : ", #") + std::to_string(s);
            std::fprintf(stderr, "[bc5] exp 0451 (tag pm451):   %s %llu: %s %llu piece %u, guest %p, %u dwords; title order %s\n", tv[i] != 0 ? "ran" : "NOT run",
                         static_cast<unsigned long long>(tv[i] != 0 ? tv[i] - c.t0 : m.id), m.cont != 0 ? "continuation" : "job", static_cast<unsigned long long>(m.cont != 0 ? m.cont : m.jid),
                         m.piece, static_cast<const void *>(m.src), m.n, so.c_str());
        }
        std::fprintf(stderr, "[bc5] exp 0451 (tag pm451): gfx job %llu: its waits not met now, and the writes to their addresses in this job (title order):\n", static_cast<unsigned long long>(r.jid));
        std::size_t wl = 0;
        for (const Ctx::W &w : c.waits) {
            if (!w.ok || met(w.fn, w.now, w.ref, w.mask)) continue;
            if (wl++ >= 64) break;
            std::string ws;
            std::size_t nw = 0;
            for (const Ctx::X &x : c.writes)
                if (x.a == w.a && nw++ < 12) ws += std::string(ws.empty() ? "" : "; ") + (x.seg < w.seg || (x.seg == w.seg && x.off < w.off) ? "before" : "AFTER") + " #" + std::to_string(x.seg) + " +" +
                                                  std::to_string(x.off) + " " + x.what + " 0x" + [](std::uint32_t v) { char b[16]; std::snprintf(b, sizeof b, "%x", v); return std::string(b); }(x.data);
            std::fprintf(stderr, "[bc5] exp 0451 (tag pm451):   #%zu +%zu %s 0x%llx fn %u ref 0x%x now 0x%x: %zu writes in this job%s%s\n", w.seg, w.off, w.pfp ? "PFP" : "ME",
                         static_cast<unsigned long long>(w.a), w.fn, w.ref, w.now, nw, nw == 0 ? " (its writer is on another queue)" : ": ", ws.c_str());
        }
    }
}
} // namespace pm451
"""
sub("} // namespace vw451\n", WALK)
sub("#include <map> // exp 0448 (tag va448s)\n", "#include <map> // exp 0448 (tag va448s)\n#include <cstdarg> // exp 0451 (tag pm451)\n")
sub("    if (r.timed_out) vw451::at_timeout(); // exp 0451 (tags vw451, vc451)\n",
    "    if (r.timed_out) vw451::at_timeout(); // exp 0451 (tags vw451, vc451)\n"
    "    if (r.timed_out && pm451::on()) pm451::at_timeout(seq_no); // exp 0451 (tag pm451)\n")
open(out, "wb").write(t.encode("utf-8"))
print("pm451b: marks before every copied piece; the title's chain order at a timeout (BC5_0451_PIECE_MARK=1)")
