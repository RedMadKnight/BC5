# BC5 exp 0451 (tags rl451, hp451): u26's backend catchers, applied to direct.cpp after mkgp451b.py.
# usage: python3 -I mkhp451b.py <direct.cpp after mkgp451b.py> <out>
#   rl451, BC5_0451_RC_LOG=1: each rc451 pool buffer keeps its last 8 events (R a hook registered on it, S its job's
#     seq known, V VALID seen, B the continuation built and the word set, F freed at the job's fence, N the fence passed
#     before VALID); a record's polls and times; at sw451's stall every record and every busy buffer is listed with its
#     word and its REWIND's VALID read now (bc5_rc451_stall).
#   hp451, BC5_0451_HELD_SCAN=1 (with the host's mkhp451h.py): the scanner of held parts. Given labels, it lists the
#     packets that write them in a buffer, following INDIRECT_BUFFER to depth 4 (bc5_hp451_scan); rc451's unbuilt
#     tails (the guest's words after the REWIND) and built images (the pool buffer) are scanned the same way at the
#     stall. bc5_hp451_labels gives the first wait the CPU sees unmet of each job BC5 has in flight (wl451's record).
# Packet layouts as mkgp451b.py's scan (Mesa src/amd/common/sid.h; ATOMIC_MEM TODO(verify)).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# rl451: the record's state
sub("    std::uint64_t seq = 0, t_reg = 0, t_valid = 0;\n",
    "    std::uint64_t seq = 0, t_reg = 0, t_valid = 0;\n"
    "    std::uint64_t t_built = 0; std::uint32_t polls = 0; std::size_t img_n = 0; bool valid_at_reg = false; // exp 0451 (tag rl451)\n")
sub("inline thread_local std::vector<Rec *> t_job;", r"""// exp 0451 (tag rl451): each pool buffer's last 8 events, under g_mu
inline bool log_on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_RC_LOG");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag rl451): BC5_0451_RC_LOG=1 (each rc451 hook's state: registered, polls, VALID seen, built, freed; all listed at a stall)\n");
        return v;
    }();
    return b;
}
struct Ev { std::uint64_t rec = 0, t = 0, seq = 0; char what = 0; };
inline Ev g_ev[kPoolMax][8];
inline std::uint32_t g_ev_n[kPoolMax] = {};
inline void ev(std::size_t buf, char what, std::uint64_t rec, std::uint64_t seq) { // caller holds g_mu
    if (!log_on() || buf >= kPoolMax) return;
    Ev &e = g_ev[buf][g_ev_n[buf]++ % 8];
    e.rec = rec, e.t = pi451::now_ns(), e.seq = seq, e.what = what;
}
inline thread_local std::vector<Rec *> t_job;""")
sub("    g_recs.push_back(std::move(r));\n",
    "    if (log_on()) { // exp 0451 (tag rl451)\n"
    "        std::uint32_t v = 0;\n"
    "        p->valid_at_reg = pi451::read_safe(rw + 1, 1, &v) && (v & 0x80000000u) != 0;\n"
    "        ev(buf, 'R', p->id, 0);\n"
    "    }\n"
    "    g_recs.push_back(std::move(r));\n")
sub("    g_pool[r.buf].busy = false;\n",
    "    ev(r.buf, 'F', r.id, r.seq); // exp 0451 (tag rl451)\n"
    "    g_pool[r.buf].busy = false;\n")
sub("                r.finished = true;\n",
    "                r.finished = true;\n"
    "                ev(r.buf, 'N', r.id, r.seq); // exp 0451 (tag rl451)\n")
sub("                if (!pi451::read_safe(p->rw + 1, 1, &v)) {",
    "                p->polls++; // exp 0451 (tag rl451)\n"
    "                if (!pi451::read_safe(p->rw + 1, 1, &v)) {")
sub("            p->done = true;\n",
    "            p->done = true;\n"
    "            p->t_built = pi451::now_ns(); // exp 0451 (tag rl451)\n"
    "            ev(p->buf, 'V', p->id, p->t_valid - p->t_reg);\n"
    "            ev(p->buf, 'B', p->id, p->seq);\n")
sub("    rec.snaps = std::move(snaps);\n",
    "    rec.snaps = std::move(snaps);\n"
    "    rec.img_n = at; // exp 0451 (tag rl451): the buffer's dwords in use, the copy from kD\n")
sub("if (q->root == p->id) q->seq = req.seq_no, q->seq_set = true;",
    "if (q->root == p->id) q->seq = req.seq_no, q->seq_set = true, rc451::ev(q->buf, 'S', q->id, req.seq_no); // exp 0451 (tag rl451)")

HP = r"""
// exp 0451 (tags hp451, rl451): u26, see mkhp451b.py
namespace hp451 {
inline bool on() {
    static const bool b = [] {
        const bool v = gp451::env1("BC5_0451_HELD_SCAN");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag hp451): BC5_0451_HELD_SCAN=1 (at a stall: the writers of each standing label in what BC5 holds unsent: open chains, queued APR buffers, rc451 tails)\n");
        return v;
    }();
    return b;
}
// n dwords at a GPU address: the rc451 pool through its CPU map, else the guest's memory (the same address)
inline bool rd(std::uint64_t a, std::size_t n, std::uint32_t *o) {
    const std::uint64_t span = static_cast<std::uint64_t>(rc451::kBufDw) * 4;
    if (a >= rc451::kPoolVa && a < rc451::kPoolVa + rc451::kPoolMax * span) {
        const std::size_t b = static_cast<std::size_t>((a - rc451::kPoolVa) / span);
        const std::uint64_t off = (a - rc451::kPoolVa) % span;
        if (b >= rc451::g_pool_n || rc451::g_pool[b].cpu == nullptr || off + n * 4 > span) return false;
        std::memcpy(o, reinterpret_cast<const char *>(rc451::g_pool[b].cpu) + off, n * 4);
        return true;
    }
    return gp451::read_safe(a, o, n * 4);
}
struct Hit { std::uint64_t label = 0, at = 0, value = 0; std::uint32_t op = 0, ctl = 0; int depth = 0; };
// the packets in n dwords at a that write one of the labels (the 8 bytes from the packet's destination), IBs followed
inline void walk(std::uint64_t a, std::size_t n, const std::uint64_t *labels, std::size_t nl, int depth, std::size_t &budget, std::vector<Hit> &hits, std::size_t &ibs, std::size_t &bad) {
    if (n == 0 || depth > 4) return;
    if (n > budget) { bad++; return; }
    std::vector<std::uint32_t> v(n);
    if (!rd(a, n, v.data())) { bad++; return; }
    budget -= n;
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = v[i];
        const std::size_t len = gp451::plen(h);
        if (i + len > n) break;
        if ((h >> 30) == 3) {
            const std::uint32_t op = (h >> 8) & 0xffu;
            const std::uint32_t *p = v.data() + i;
            std::uint64_t dst = 0, val = 0;
            std::uint32_t ctl = 0;
            if (op == 0x49 && len >= 7) {
                const std::uint32_t ds = p[2] >> 29;
                if (ds >= 1 && ds <= 3) dst = gp451::a64(p[3], p[4]), ctl = p[2], val = ds == 1 ? p[5] : p[5] | static_cast<std::uint64_t>(p[6]) << 32;
            } else if (op == 0x37 && len >= 5) {
                const std::uint32_t sel = (p[1] >> 8) & 0xfu;
                if (sel == 1 || sel == 2 || sel == 5) dst = gp451::a64(p[2], p[3]), ctl = p[1], val = len >= 6 ? p[4] | static_cast<std::uint64_t>(p[5]) << 32 : p[4];
            } else if (op == 0x40 && len >= 6) {
                const std::uint32_t ds = (p[1] >> 8) & 0xfu;
                if (ds == 1 || ds == 2 || ds == 5) dst = gp451::a64(p[4], p[5]), ctl = p[1], val = (p[1] & 0xfu) == 5 ? p[2] : gp451::a64(p[2], p[3]);
            } else if (op == 0x1e && len >= 6) {
                dst = gp451::a64(p[2], p[3]), ctl = p[1], val = p[4] | static_cast<std::uint64_t>(p[5]) << 32;
            } else if ((op == 0x3f || op == 0x33) && len >= 4) {
                ibs++;
                walk(gp451::a64(p[1], p[2]), p[3] & 0xfffffu, labels, nl, depth + 1, budget, hits, ibs, bad);
            }
            if (dst != 0)
                for (std::size_t j = 0; j < nl; ++j)
                    if (labels[j] >= dst && labels[j] < dst + 8 && hits.size() < 64) hits.push_back({labels[j], a + i * 4, val, op, ctl, depth});
        }
        i += len;
    }
}
inline std::size_t fmt(const std::vector<Hit> &hits, char *out, std::size_t outn) {
    std::size_t at = 0;
    if (outn != 0) out[0] = 0;
    for (const Hit &x : hits) {
        if (at + 160 >= outn) break;
        at += static_cast<std::size_t>(std::snprintf(out + at, outn - at, "; label 0x%llx by %s at 0x%llx (depth %d, ctl 0x%x) value 0x%llx", static_cast<unsigned long long>(x.label),
                                                     gp451::opname(static_cast<std::uint8_t>(x.op)), static_cast<unsigned long long>(x.at), x.depth, x.ctl, static_cast<unsigned long long>(x.value)));
    }
    return at;
}
// rl451 + hp451: every rc451 record and busy buffer, and the writers of the labels in its tail or its image
inline void rc_stall(const std::uint64_t *labels, std::size_t nl) {
    if (!rc451::on() || (!rc451::log_on() && !on())) return;
    static std::atomic<int> n_st {0};
    const int k = ++n_st;
    if (k > 4) return;
    struct R { std::uint64_t id, root, seq, t_reg, t_valid, t_built; std::size_t buf, tail_n, img_n; const std::uint32_t *rw; int ring, slot, nest; std::uint32_t polls; bool seq_set, done, stuck, finished, said, var; };
    std::vector<R> rs;
    std::vector<std::pair<std::size_t, std::vector<rc451::Ev>>> evs;
    std::size_t pool_n = 0, busy = 0;
    bool locked = false;
    for (int i = 0; i < 1000 && !locked; ++i) {
        locked = rc451::g_mu.try_lock();
        if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    if (!locked) {
        std::fprintf(stderr, "[bc5] exp 0451 (tag rl451): stall #%d: rc451's lock not free in 1 s; no list\n", k);
        return;
    }
    {
        std::lock_guard<std::mutex> lk(rc451::g_mu, std::adopt_lock);
        for (const auto &p : rc451::g_recs)
            rs.push_back({p->id, p->root, p->seq, p->t_reg, p->t_valid, p->t_built, p->buf, p->tail_n, p->img_n, p->rw, p->ring, p->slot, p->nest, p->polls, p->seq_set, p->done, p->stuck,
                          p->finished, p->said, p->valid_at_reg});
        pool_n = rc451::g_pool_n;
        for (std::size_t b = 0; b < pool_n; ++b) {
            if (!rc451::g_pool[b].busy) continue;
            busy++;
            std::vector<rc451::Ev> v;
            const std::uint32_t n = rc451::g_ev_n[b];
            for (std::uint32_t j = n > 8 ? n - 8 : 0; j < n; ++j) v.push_back(rc451::g_ev[b][j % 8]);
            evs.emplace_back(b, std::move(v));
        }
    }
    const std::uint64_t now = pi451::now_ns();
    auto age = [&](std::uint64_t t) { return t == 0 ? -1.0 : static_cast<double>(now - t) / 1e6; };
    std::fprintf(stderr, "[bc5] exp 0451 (tag rl451): stall #%d: %zu records, pool %zu buffers (%zu busy), %zu labels to look for\n", k, rs.size(), pool_n, busy, nl);
    int lines = 0;
    for (const R &r : rs) {
        if (lines >= 80) break;
        std::uint32_t valid = 0;
        const bool rv = pi451::read_safe(r.rw + 1, 1, &valid);
        const std::uint32_t word = r.buf < pool_n ? reinterpret_cast<const volatile std::uint32_t *>(rc451::g_pool[r.buf].cpu)[0] : 0xdeadu;
        std::fprintf(stderr, "[bc5] exp 0451 (tag rl451):  #%llu root %llu buf %zu (0x%llx) word %u; REWIND %p VALID now %s (at the copy %d); ring %d slot %d seq %llu%s nest %d; %s%s%s%s; polls %u; registered %.1f ms ago, VALID seen %.1f ms, built %.1f ms ago; tail %zu dw, image %zu dw\n",
                     static_cast<unsigned long long>(r.id), static_cast<unsigned long long>(r.root), r.buf, static_cast<unsigned long long>(rc451::kPoolVa + r.buf * rc451::kBufDw * 4), word,
                     static_cast<const void *>(r.rw), rv ? ((valid & 0x80000000u) != 0 ? "set" : "clear") : "unreadable", r.var ? 1 : 0, r.ring, r.slot, static_cast<unsigned long long>(r.seq),
                     r.seq_set ? "" : " (not set)", r.nest, r.done ? "built" : "not built", r.stuck ? ", stuck" : "", r.finished ? ", its fence passed" : "", r.said ? ", said" : "", r.polls,
                     age(r.t_reg), r.t_valid == 0 ? -1.0 : static_cast<double>(r.t_valid - r.t_reg) / 1e6, age(r.t_built), r.tail_n, r.img_n);
        lines++;
        if (nl == 0 || !on()) continue;
        std::vector<Hit> hits;
        std::size_t budget = 1u << 22, ibs = 0, bad = 0;
        if (r.done && r.img_n > rc451::kD) walk(rc451::kPoolVa + r.buf * rc451::kBufDw * 4 + rc451::kD * 4, r.img_n - rc451::kD, labels, nl, 0, budget, hits, ibs, bad);
        else walk(reinterpret_cast<std::uint64_t>(r.rw + 2), r.tail_n, labels, nl, 0, budget, hits, ibs, bad);
        char s[2048];
        fmt(hits, s, sizeof s);
        std::fprintf(stderr, "[bc5] exp 0451 (tag hp451):   its %s: %zu writes of the labels, %zu IBs followed, %zu unread%s\n", r.done ? "built image" : "unbuilt tail (the guest's)", hits.size(), ibs, bad, s);
        lines++;
    }
    for (const auto &[b, v] : evs) {
        if (lines >= 120) break;
        char s[640];
        std::size_t at = 0;
        for (const rc451::Ev &e : v)
            at += static_cast<std::size_t>(std::snprintf(s + at, sizeof s - at, " %c#%llu(%llu, %.1f ms ago)", e.what, static_cast<unsigned long long>(e.rec), static_cast<unsigned long long>(e.seq),
                                                         age(e.t)));
        std::fprintf(stderr, "[bc5] exp 0451 (tag rl451):  busy buffer %zu word %u, events (R reg, S seq, V valid latency ns, B built, F freed, N fence first):%s\n", b,
                     reinterpret_cast<const volatile std::uint32_t *>(rc451::g_pool[b].cpu)[0], at == 0 ? " none" : s);
        lines++;
    }
    std::fflush(stderr);
}
} // namespace hp451
"""
sub("} // namespace rc451\n", "} // namespace rc451\n" + HP)

sub('extern "C" void bc5_gp451_stall() { bc5::direct::gp451::stall(); }\n',
    'extern "C" void bc5_gp451_stall() { bc5::direct::gp451::stall(); }\n' + r"""// exp 0451 (tags hp451, rl451): u26 (see mkhp451b.py)
extern "C" std::size_t bc5_hp451_labels(std::uint64_t *out, std::size_t max) { // each live job's first wait the CPU sees unmet
    namespace g = bc5::direct::gp451;
    std::vector<g::Job> live;
    bool locked = false;
    for (int i = 0; i < 1000 && !locked; ++i) {
        locked = g::g_mu.try_lock();
        if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    if (!locked) return 0;
    {
        std::lock_guard<std::mutex> lk(g::g_mu, std::adopt_lock);
        for (const g::Job &j : g::g_slots)
            if (j.live) live.push_back(j);
    }
    std::size_t n = 0;
    for (const g::Job &j : live)
        for (const g::Wt &x : j.waits) {
            std::uint64_t v = 0;
            if (g::read_safe(x.addr, &v, x.b64 ? 8 : 4) && g::met(x, v)) continue;
            bool dup = false;
            for (std::size_t i = 0; i < n; ++i) dup = dup || out[i] == x.addr;
            if (!dup && n < max) out[n++] = x.addr;
            break;
        }
    return n;
}
extern "C" std::size_t bc5_hp451_scan(const std::uint32_t *p, std::size_t n, const std::uint64_t *labels, std::size_t nl, char *out, std::size_t outn, std::size_t *ibs_out) {
    std::vector<bc5::direct::hp451::Hit> hits;
    std::size_t budget = 1u << 22, ibs = 0, bad = 0;
    bc5::direct::hp451::walk(reinterpret_cast<std::uint64_t>(p), n, labels, nl, 0, budget, hits, ibs, bad);
    bc5::direct::hp451::fmt(hits, out, outn);
    if (ibs_out != nullptr) *ibs_out = ibs;
    return hits.size();
}
extern "C" void bc5_rc451_stall(const std::uint64_t *labels, std::size_t nl) { bc5::direct::hp451::rc_stall(labels, nl); }
""")
open(out, "wb").write(t.encode("utf-8"))
print("hp451b: rc451 state log, held-part scanner")
