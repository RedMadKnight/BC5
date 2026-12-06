# BC5 exp 0451 (tags cc451, cn451, ml451): u29v's backend part, after mkml451b.py (direct.cpp, normal and lean; off by default).
# usage: python3 -I mkcc451b.py <direct.cpp after mkml451b.py> <out>
# Why (u29u): the same rc451 continuation image released its labels twice, about 20 ms apart, with another
# continuation's releases between the two (0x831, 0x832, 0x831, 0x832). The PS5 runs each command once. Separately,
# the hang's compute writer of the next frame never reached the kernel: the title not issuing it and BC5 holding it
# look the same in u29u's records.
# BC5_0451_CONT_LIFE=1 (cc451; needs BC5_0451_REWIND_CONT): each continuation's life.
#   - Each pool buffer counts its hand-outs (generation). Each record notes the buffer and generation it got, who
#     chains into it (the job at the submit, or the parent continuation, with the piece and offset of the hook), the
#     REWIND's dword 1 and the 4 tail dwords as the title left them when the continuation is built, and its free.
#   - Logged at once:
#     - a REWIND registered while an earlier record of the same REWIND still lives (the poller would serve it twice);
#     - a buffer handed out while a live record still holds it;
#     - a guest piece that is in a built continuation's image and also in another kept continuation's image, or in a
#       job submitted within 60 ms (the CP could run the same guest commands twice).
#   - At a job timeout: the last 200 events and every kept record.
# ml451 (with BC5_0451_LABEL_MULTI): a release of a value to a listed label built into two images within 200 ms is
#   logged with both images. At the timeout each label also lists its last 8 built releases (run or not).
# BC5_0451_CALLS_AT_HANG=1 (cn451; needs BC5_0451_ME_WATCH for the call ring): at a job timeout, first of all, the
#   title's last 160 submit and flip calls (wh451's ring: D dcb, A acb, F flip; address, dwords, thread, time) and
#   ls451's dump of every guest thread's sync call in flight, to stderr (u29u's wg451 file was never written: the box
#   went down first).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


def after_line(marker, text):
    global t
    assert t.count(marker) == 1, "not exactly once: " + marker[:90]
    i = t.index(marker)
    j = t.index("\n", i) + 1
    t = t[:j] + text + t[j:]


# ---- the record's fields ----
after_line("    int tid = 0; char tn[16] = {};",
           "    std::uint64_t cc_parent = 0, cc_gen = 0; std::uint32_t cc_piece = 0, cc_off = 0, cc_w1 = 0, cc_tl[4] = {}; bool cc_read = false; // exp 0451 (tag cc451)\n"
           "    std::vector<std::pair<const std::uint32_t *, std::size_t>> cc_pcs; // exp 0451 (tag cc451): the guest pieces in its image, under g_mu\n")

# ---- cc451's state and helpers, inside rc451 ----
CC = r"""// exp 0451 (tag cc451): BC5_0451_CONT_LIFE, see mkcc451b.py
inline bool cc_on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_CONT_LIFE") && on();
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag cc451): BC5_0451_CONT_LIFE=1 (each continuation's buffer and generation, who chains into it, the REWIND's words when built, its free; a REWIND registered twice or a guest piece in two kept images logged at once; the last events at a timeout)\n");
        return v;
    }();
    return b;
}
inline std::uint64_t g_gen[kPoolMax] = {}; // under g_mu: each buffer's hand-outs
inline thread_local std::uint64_t t_cc_parent = 0;
inline thread_local std::size_t t_cc_piece = 0, t_cc_off = 0;
struct CEv { std::uint64_t t = 0, rec = 0, parent = 0, gen = 0, seq = 0; const std::uint32_t *rw = nullptr; std::uint32_t buf = 0, piece = 0, off = 0, w1 = 0, np = 0, tl[4] = {}; int ring = 0, slot = 0, nest = 0; char what = 0; };
constexpr std::size_t kCEv = 4096;
inline CEv g_cev[kCEv];
inline std::uint64_t g_cev_n = 0; // under g_mu
inline std::unordered_map<const std::uint32_t *, std::pair<std::uint64_t, int>> g_jobpc; // under g_mu: a submitted job's guest piece -> (time, slot)
inline std::atomic<std::uint64_t> g_cc_twice{0}, g_cc_shared{0}, g_cc_pc{0}, g_cc_cc{0};
inline bool cc_say(std::uint64_t c) { return c <= 64 || (c & (c - 1)) == 0; }
inline void cc_ev(char what, const Rec &r, std::uint64_t seq) { // caller holds g_mu
    CEv &e = g_cev[g_cev_n++ % kCEv];
    e = CEv{};
    e.what = what, e.t = pi451::now_ns(), e.rec = r.id, e.parent = r.cc_parent, e.gen = r.cc_gen, e.seq = seq, e.rw = r.rw;
    e.buf = static_cast<std::uint32_t>(r.buf), e.piece = r.cc_piece, e.off = r.cc_off, e.w1 = r.cc_w1, e.np = static_cast<std::uint32_t>(r.cc_pcs.size());
    for (std::size_t i = 0; i < 4; ++i) e.tl[i] = r.cc_tl[i];
    e.ring = r.ring, e.slot = r.slot, e.nest = r.nest;
}
// after a build (caller holds g_mu): its guest pieces against the other kept continuations and the recent jobs
inline void cc_check_built(const Rec &p) {
    std::unordered_set<const std::uint32_t *> mine;
    for (const auto &a : p.cc_pcs) mine.insert(a.first);
    for (const auto &q : g_recs) {
        if (q.get() == &p || !q->done) continue;
        for (const auto &b : q->cc_pcs)
            if (mine.count(b.first) != 0) {
                const std::uint64_t c = ++g_cc_cc;
                if (cc_say(c))
                    std::fprintf(stderr, "[bc5] exp 0451 (tag cc451): continuation #%llu (buf %zu gen %llu, nest %d, parent #%llu) holds guest piece %p (%zu dwords), also in kept continuation #%llu (buf %zu gen %llu, nest %d, parent #%llu, ring %d slot %d seq %llu, built %.3f ms before) (#%llu)\n",
                                 static_cast<unsigned long long>(p.id), p.buf, static_cast<unsigned long long>(p.cc_gen), p.nest, static_cast<unsigned long long>(p.cc_parent),
                                 static_cast<const void *>(b.first), b.second, static_cast<unsigned long long>(q->id), q->buf, static_cast<unsigned long long>(q->cc_gen), q->nest,
                                 static_cast<unsigned long long>(q->cc_parent), q->ring, q->slot, static_cast<unsigned long long>(q->seq),
                                 static_cast<double>(p.t_built - q->t_built) / 1e6, static_cast<unsigned long long>(c));
                break;
            }
    }
    for (const auto &a : p.cc_pcs) {
        auto it = g_jobpc.find(a.first);
        if (it == g_jobpc.end() || p.t_built - it->second.first > 60'000'000ull) continue;
        const std::uint64_t c = ++g_cc_pc;
        if (cc_say(c))
            std::fprintf(stderr, "[bc5] exp 0451 (tag cc451): continuation #%llu (buf %zu gen %llu, nest %d, ring %d slot %d) holds guest piece %p (%zu dwords), also copied into the job in slot %d submitted %.3f ms before it was built (#%llu)\n",
                         static_cast<unsigned long long>(p.id), p.buf, static_cast<unsigned long long>(p.cc_gen), p.nest, p.ring, p.slot, static_cast<const void *>(a.first), a.second,
                         it->second.second, static_cast<double>(p.t_built - it->second.first) / 1e6, static_cast<unsigned long long>(c));
    }
}
inline void cc_dump() {
    static std::atomic<int> said{0};
    if (!cc_on() || said.fetch_add(1) != 0) return;
    bool locked = false;
    for (int i = 0; i < 1000 && !locked; ++i) {
        locked = g_mu.try_lock();
        if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    if (!locked) {
        std::fprintf(stderr, "[bc5] exp 0451 (tag cc451): rc451's lock not free in 1 s: no list\n");
        return;
    }
    const std::uint64_t now = pi451::now_ns(), n = g_cev_n, from = n > 200 ? n - 200 : 0;
    std::fprintf(stderr, "[bc5] exp 0451 (tag cc451): a job timed out: %llu REWINDs registered again while kept, %llu buffers handed out while held, %llu guest pieces in two kept continuations, %llu in a continuation and a recent job; %zu records kept; the last %llu events (R registered, B built, F freed, N fence before VALID):\n",
                 static_cast<unsigned long long>(g_cc_twice.load()), static_cast<unsigned long long>(g_cc_shared.load()), static_cast<unsigned long long>(g_cc_cc.load()),
                 static_cast<unsigned long long>(g_cc_pc.load()), g_recs.size(), static_cast<unsigned long long>(n - from));
    for (std::uint64_t k = from; k < n; ++k) {
        const CEv &e = g_cev[k % kCEv];
        std::fprintf(stderr, "[bc5] exp 0451 (tag cc451):   -%.3f ms %c #%llu buf %u gen %llu nest %d parent #%llu piece %u +%u, REWIND %p, ring %d slot %d seq %llu; dword 1 0x%08x, tail %08x %08x %08x %08x; %u pieces\n",
                     static_cast<double>(now - e.t) / 1e6, e.what, static_cast<unsigned long long>(e.rec), e.buf, static_cast<unsigned long long>(e.gen), e.nest,
                     static_cast<unsigned long long>(e.parent), e.piece, e.off, static_cast<const void *>(e.rw), e.ring, e.slot, static_cast<unsigned long long>(e.seq), e.w1, e.tl[0], e.tl[1],
                     e.tl[2], e.tl[3], e.np);
    }
    for (const auto &q : g_recs)
        std::fprintf(stderr, "[bc5] exp 0451 (tag cc451): kept #%llu buf %zu gen %llu nest %d parent #%llu piece %u +%u, REWIND %p, ring %d slot %d seq %llu%s, %s%s%s, registered -%.3f ms%s\n",
                     static_cast<unsigned long long>(q->id), q->buf, static_cast<unsigned long long>(q->cc_gen), q->nest, static_cast<unsigned long long>(q->cc_parent), q->cc_piece,
                     q->cc_off, static_cast<const void *>(q->rw), q->ring, q->slot, static_cast<unsigned long long>(q->seq), q->seq_set ? "" : " (not set)", q->done ? "built" : "not built",
                     q->finished ? ", its fence passed" : "", q->stuck ? ", stuck" : "", static_cast<double>(now - q->t_reg) / 1e6, q->done ? "" : " (the GPU waits at its hook)");
    g_mu.unlock();
}
"""
after_line("inline std::deque<Hist451> g_hist;", CC)

# ---- take: the generation ----
sub("            g_pool[i].busy = true;\n", "            g_pool[i].busy = true;\n            g_gen[i]++; // exp 0451 (tag cc451)\n")

# ---- add: who chains into it; a REWIND or a buffer twice ----
sub("    g_recs.push_back(std::move(r));\n", r"""    if (cc_on()) { // exp 0451 (tag cc451)
        p->cc_parent = t_cc_parent, p->cc_piece = static_cast<std::uint32_t>(t_cc_piece), p->cc_off = static_cast<std::uint32_t>(t_cc_off), p->cc_gen = buf < kPoolMax ? g_gen[buf] : 0;
        for (const auto &q : g_recs) {
            if (q->buf == buf) {
                const std::uint64_t c = ++g_cc_shared;
                if (cc_say(c))
                    std::fprintf(stderr, "[bc5] exp 0451 (tag cc451): buffer %zu (gen %llu) handed to #%llu while #%llu still holds it (nest %d, parent #%llu, %s, seq %llu) (#%llu)\n", buf,
                                 static_cast<unsigned long long>(p->cc_gen), static_cast<unsigned long long>(p->id), static_cast<unsigned long long>(q->id), q->nest,
                                 static_cast<unsigned long long>(q->cc_parent), q->done ? "built" : "not built", static_cast<unsigned long long>(q->seq), static_cast<unsigned long long>(c));
            }
            if (q->rw == rw) {
                const std::uint64_t c = ++g_cc_twice;
                if (cc_say(c))
                    std::fprintf(stderr, "[bc5] exp 0451 (tag cc451): the REWIND at %p registered again: #%llu (buf %zu gen %llu, nest %d, parent #%llu piece %u +%u, ring %d slot %d) while #%llu still lives (buf %zu gen %llu, nest %d, parent #%llu piece %u +%u, ring %d slot %d seq %llu%s, %s%s, registered %.3f ms before) (#%llu)\n",
                                 static_cast<const void *>(rw), static_cast<unsigned long long>(p->id), buf, static_cast<unsigned long long>(p->cc_gen), nest,
                                 static_cast<unsigned long long>(p->cc_parent), p->cc_piece, p->cc_off, ring, slot, static_cast<unsigned long long>(q->id), q->buf,
                                 static_cast<unsigned long long>(q->cc_gen), q->nest, static_cast<unsigned long long>(q->cc_parent), q->cc_piece, q->cc_off, q->ring, q->slot,
                                 static_cast<unsigned long long>(q->seq), q->seq_set ? "" : " (not set)", q->done ? "built" : "not built", q->finished ? ", its fence passed" : "",
                                 static_cast<double>(p->t_reg - q->t_reg) / 1e6, static_cast<unsigned long long>(c));
            }
        }
        cc_ev('R', *p, 0);
    }
    g_recs.push_back(std::move(r));
""")

# ---- build: the REWIND's words as the title left them, and the image's guest pieces ----
sub("    Buf &B = g_pool[rec.buf];\n    const std::uint32_t *tail = rec.rw + 2;\n",
    "    Buf &B = g_pool[rec.buf];\n    const std::uint32_t *tail = rec.rw + 2;\n"
    "    if (cc_on()) { // exp 0451 (tag cc451): the REWIND's words as the title left them\n"
    "        std::uint32_t w[6] = {};\n"
    "        rec.cc_read = pi451::read_safe(rec.rw, 6, w);\n"
    "        rec.cc_w1 = w[1];\n"
    "        for (std::size_t i = 0; i < 4; ++i) rec.cc_tl[i] = w[2 + i];\n"
    "    }\n")
sub("    const std::size_t np = cr.pieces.size();\n    std::vector<std::size_t> off(np), room(np), rwo(np, ~std::size_t{0});\n",
    "    const std::size_t np = cr.pieces.size();\n    std::vector<std::size_t> off(np), room(np), rwo(np, ~std::size_t{0});\n"
    "    if (cc_on()) { // exp 0451 (tag cc451)\n"
    "        std::lock_guard<std::mutex> lk(g_mu);\n"
    "        rec.cc_pcs.clear();\n"
    "        for (std::size_t j = 0; j < np; ++j) rec.cc_pcs.push_back({cr.pieces[j].src, cr.pieces[j].n});\n"
    "    }\n")
sub("        Rec *n2 = add(static_cast<std::size_t>(b2), rec.pool_lim, cr.pieces[j].src + rwo[j], cr.pieces[j].n - rwo[j] - 2, rec.opt, rec.ring, rec.comp, rec.slot, rec.nest + 1, rec.root);\n",
    "        t_cc_parent = rec.id, t_cc_piece = j, t_cc_off = rwo[j]; // exp 0451 (tag cc451): who chains into it\n"
    "        Rec *n2 = add(static_cast<std::size_t>(b2), rec.pool_lim, cr.pieces[j].src + rwo[j], cr.pieces[j].n - rwo[j] - 2, rec.opt, rec.ring, rec.comp, rec.slot, rec.nest + 1, rec.root);\n"
    "        t_cc_parent = 0;\n")

# ---- free, fence-before-VALID, built ----
sub("    ev(r.buf, 'F', r.id, r.seq); // exp 0451 (tag rl451)\n",
    "    ev(r.buf, 'F', r.id, r.seq); // exp 0451 (tag rl451)\n    if (cc_on()) cc_ev('F', r, r.seq); // exp 0451 (tag cc451)\n")
sub("                ev(r.buf, 'N', r.id, r.seq); // exp 0451 (tag rl451)\n",
    "                ev(r.buf, 'N', r.id, r.seq); // exp 0451 (tag rl451)\n                if (cc_on()) cc_ev('N', r, r.seq); // exp 0451 (tag cc451)\n")
sub("            ev(p->buf, 'B', p->id, p->seq);\n",
    "            ev(p->buf, 'B', p->id, p->seq);\n"
    "            if (cc_on()) { // exp 0451 (tag cc451)\n"
    "                cc_ev('B', *p, p->seq);\n"
    "                cc_check_built(*p);\n"
    "            }\n")

# ---- the submit: who chains into each record; the job's guest pieces against the kept continuations ----
sub("            rc451::t_job.push_back(rc451::add(",
    "            rc451::t_cc_parent = 0, rc451::t_cc_piece = k, rc451::t_cc_off = rc_r[k]; // exp 0451 (tag cc451)\n"
    "            rc451::t_job.push_back(rc451::add(")
sub("        if (!rc451::t_job.empty()) rc451::start();\n", r"""        if (rc451::cc_on()) { // exp 0451 (tag cc451): this job's guest pieces
            const std::uint64_t tn = pi451::now_ns();
            if (rc451::g_jobpc.size() > 65536) rc451::g_jobpc.clear();
            std::unordered_set<const std::uint32_t *> mine;
            for (std::size_t k = 1; k < pieces.size(); ++k) mine.insert(pieces[k].src), rc451::g_jobpc[pieces[k].src] = {tn, static_cast<int>(impl_->cur)};
            for (const auto &q : rc451::g_recs) {
                if (!q->done) continue;
                for (const auto &b : q->cc_pcs)
                    if (mine.count(b.first) != 0) {
                        const std::uint64_t c = ++rc451::g_cc_pc;
                        if (rc451::cc_say(c))
                            std::fprintf(stderr, "[bc5] exp 0451 (tag cc451): the job in slot %d copies guest piece %p (%zu dwords), also in kept continuation #%llu (buf %zu gen %llu, nest %d, ring %d slot %d seq %llu, built %.3f ms before) (#%llu)\n",
                                         static_cast<int>(impl_->cur), static_cast<const void *>(b.first), b.second, static_cast<unsigned long long>(q->id), q->buf,
                                         static_cast<unsigned long long>(q->cc_gen), q->nest, q->ring, q->slot, static_cast<unsigned long long>(q->seq),
                                         static_cast<double>(tn - q->t_built) / 1e6, static_cast<unsigned long long>(c));
                        break;
                    }
            }
        }
        if (!rc451::t_job.empty()) rc451::start();
""")

# ---- ml451: one release built into two images; each label's last built releases at the timeout ----
sub("inline std::atomic<std::uint64_t> g_tr_n{0}, g_drop{0}, g_back_all{0};",
    "inline std::atomic<std::uint64_t> g_tr_n{0}, g_drop{0}, g_back_all{0}, g_dup{0}; // g_dup: exp 0451 (tag cc451)")
sub("                if (op != 0x3c) {\n                    g_rel[static_cast<std::size_t>(lab)][val] = g_site_n;\n", r"""                if (op != 0x3c) {
                    { // exp 0451 (tag cc451): the same release already built into another image
                        auto it = g_rel[static_cast<std::size_t>(lab)].find(val);
                        if (it != g_rel[static_cast<std::size_t>(lab)].end() && g_site_n - it->second <= kSites) {
                            const Site &o = g_site[it->second % kSites];
                            if ((o.kind != kind || o.id != id) && tn - o.t < 200'000'000ull) {
                                const std::uint64_t c = ++g_dup;
                                if (c <= 200 || (c & (c - 1)) == 0)
                                    std::fprintf(stderr, "[bc5] exp 0451 (tag cc451): the release of 0x%x to 0x%llx is built into two images: %s #%llu (%s ring %d) piece %u +%u, built %.3f ms before; and now %s #%llu (%s ring %d) piece %zu +%zu (#%llu)\n",
                                                 val, static_cast<unsigned long long>(cfg().a[static_cast<std::size_t>(lab)]), o.kind == 'j' ? "job" : "continuation",
                                                 static_cast<unsigned long long>(o.id), o.comp ? "compute" : "gfx", o.ring, o.piece, o.off, static_cast<double>(tn - o.t) / 1e6,
                                                 kind == 'j' ? "job" : "continuation", static_cast<unsigned long long>(id), comp ? "compute" : "gfx", ring, piece, i,
                                                 static_cast<unsigned long long>(c));
                            }
                        }
                    }
                    g_rel[static_cast<std::size_t>(lab)][val] = g_site_n;
""")
sub("""            std::fprintf(stderr, "[bc5] exp 0451 (tag ml451):   0x%x at -%.3f ms: %s\\n", x.v, static_cast<double>(t_end - x.t) / 1e6, w.c_str());
        }
""", """            std::fprintf(stderr, "[bc5] exp 0451 (tag ml451):   0x%x at -%.3f ms: %s\\n", x.v, static_cast<double>(t_end - x.t) / 1e6, w.c_str());
        }
        std::size_t built = 0; // exp 0451 (tag cc451): its last releases built, run or not
        for (std::uint64_t k = g_site_n, m = 0; k > 0 && m < kSites && built < 8; --k, ++m) {
            const Site &s = g_site[(k - 1) % kSites];
            if (s.lab != static_cast<int>(l) || s.op == 0x3c) continue;
            built++;
            std::fprintf(stderr, "[bc5] exp 0451 (tag cc451):   built: 0x%x by %s #%llu (%s ring %d, seq %llu) piece %u +%u, built -%.3f ms\\n", s.val, s.kind == 'j' ? "job" : "continuation",
                         static_cast<unsigned long long>(s.id), s.comp ? "compute" : "gfx", s.ring, static_cast<unsigned long long>(s.seq), s.piece, s.off,
                         static_cast<double>(t_end - s.t) / 1e6);
        }
        std::fprintf(stderr, "[bc5] exp 0451 (tag cc451): %llu releases built into two images within 200 ms\\n", static_cast<unsigned long long>(g_dup.load()));
""")

# ---- cn451: the title's calls and every guest thread's wait, first at a timeout ----
sub("} // namespace wg451\n", r"""} // namespace wg451
extern "C" __attribute__((weak)) void bc5_ls451_dump_now(const char *why); // exp 0451 (tag cn451): the host's (kernel/pthread.cpp)
namespace cn451 { // exp 0451 (tag cn451): BC5_0451_CALLS_AT_HANG, see mkcc451b.py
inline bool on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_CALLS_AT_HANG");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag cn451): BC5_0451_CALLS_AT_HANG=1 (at a job timeout, first: the title's last 160 submit and flip calls and every guest thread's sync call in flight)\n");
        return v;
    }();
    return b;
}
inline void dump() {
    static std::atomic<int> said{0};
    if (!on() || said.fetch_add(1) != 0) return;
    const std::uint64_t now = pi451::now_ns();
    std::vector<wg451::Ev> v;
    {
        std::lock_guard<std::mutex> lk(wg451::g_ev_mu);
        const std::uint64_t n = wg451::g_ev_n;
        for (std::uint64_t k = n > 160 ? n - 160 : 0; k < n; ++k) v.push_back(wg451::g_ev[k % 8192]);
    }
    std::fprintf(stderr, "[bc5] exp 0451 (tag cn451): a job timed out: the title's last %zu submit and flip calls (D dcb, A acb, F flip, V video out; address or index, dwords or mode, thread):\n", v.size());
    for (const auto &e : v) {
        char comm[40] = "?", path[64];
        std::snprintf(path, sizeof path, "/proc/self/task/%d/comm", e.tid);
        if (FILE *f = std::fopen(path, "r")) {
            if (std::fgets(comm, sizeof comm, f) == nullptr) comm[0] = 0;
            std::fclose(f);
            for (char *c = comm; *c != 0; ++c) if (*c == '\n') *c = 0;
        }
        std::fprintf(stderr, "[bc5] exp 0451 (tag cn451):   -%.3f ms %c 0x%llx %u, thread %d %s\n", static_cast<double>(now - e.t) / 1e6, e.k, static_cast<unsigned long long>(e.a), e.n, e.tid,
                     comm);
    }
    std::fflush(stderr);
    if (bc5_ls451_dump_now != nullptr) bc5_ls451_dump_now("a job timeout (cn451)");
    else std::fprintf(stderr, "[bc5] exp 0451 (tag cn451): no ls451 in this build: no guest thread list\n");
    std::fflush(stderr);
}
} // namespace cn451
""")
sub("    if (r.timed_out) lt451::dump(\"job timed out\"); // exp 0451 (tag lt451)\n",
    "    if (r.timed_out && cn451::on()) cn451::dump(); // exp 0451 (tag cn451): first, the box may go down soon\n"
    "    if (r.timed_out && rc451::cc_on()) rc451::cc_dump(); // exp 0451 (tag cc451)\n"
    "    if (r.timed_out) lt451::dump(\"job timed out\"); // exp 0451 (tag lt451)\n")

for inc in ("#include <unordered_set>\n", "#include <unordered_map>\n"):
    if inc not in t:
        sub("#include <time.h>\n#include <vector>\n", "#include <time.h>\n#include <vector>\n" + inc)
open(out, "wb").write(t.encode("utf-8"))
print("cc451b: each rc451 continuation's life, a REWIND or guest piece served twice (BC5_0451_CONT_LIFE=1); a release built twice and each label's last builds (ml451); the title's calls and guest waits first at a timeout (BC5_0451_CALLS_AT_HANG=1)")
