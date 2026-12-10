# BC5 exp 0451 (u85, tag tj451): the tail of every gfx job, backend direct.cpp (after mkbk451b.py).
# usage: python3 -I mktj451b.py <direct.cpp after mkbk451b.py> <out>
#
# BC5_0451_TAIL_JOB=1 (catcher; off unless "1"; the backend archive is one for both builds, the unit calls it from
# normal only). Why (RUNS.md, u84 try 3): gfx frames whose stream writes a label (block offsets 0x780, 0xba0) ran all
# their marks and the write never landed. Where in BC5's image the write was, or that it was not in the image at all,
# is not in any record.
#  - At each gfx submit the job's image is kept (a ring of the last 256 gfx jobs): every piece (copied or run in place,
#    the dwords before a rc451 hook), every REWIND met with its VALID bit as read and its path, and every label write
#    (RELEASE_MEM with DATA_SEL 1 or 2, WRITE_DATA to memory) with its fate in the image:
#      G  left to the GPU in BC5's copy (the copy holds the packet's header as the guest's);
#      I  run in place (the GPU reads the title's words);
#      T  after the piece's handled REWIND (goes to the rc451 continuation);
#      N  the copy holds another header there (NOP-ed or changed by the filter);
#      ?  the root's copy or a piece whose layout the filter changed (not judged).
#    REWIND paths: H handled by rc451 (the GPU waits on a BC5 word); L after a handled one in the same piece (its
#    continuation handles it); I in place with VALID clear (the CP waits at it itself, ix451); v in place, VALID set;
#    V VALID set, copied as is; n VALID set, NOP-ed in the copy (the tail runs as copied); N VALID clear, NOP-ed, not
#    handled (the tail runs as copied: the previous use of that memory); B VALID clear, not handled, kept.
#  - At the job's fence: the time, ok, and each REWIND's VALID again.
#  - rc451's events into the same record (R registered, V VALID seen, B built with its pieces, F freed at the fence,
#    N given up), each with its record, its submit record (root), the REWIND, ring and seq.
#  - At the stop record (a job timeout, kr451's full stop record, the unit's sw451 stall through bc5_tj451_dump): a
#    file faults/tj451-<pid>-<ms>.txt with every kept job: its pieces, REWINDs (VALID at read, at the fence, now),
#    label writes and their fate, the rc451 events of its records; then the mirror: its stream walked from its root in
#    the guest's memory now (chains, calls and REWIND tails followed; 1024 segments, depth 8), and every label write in
#    a segment that neither its image nor its continuations hold, with the place where the image left the stream.
#  - pm451's gfx roots widened from 16 to 64.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once (%d): %s" % (t.count(old), old[:90])
    t = t.replace(old, new)


TJ = r"""// exp 0451 (u85, tag tj451): see mktj451b.py
namespace tj451 {
inline bool on() {
    static const bool b = [] {
        const char *e = std::getenv("BC5_0451_TAIL_JOB");
        const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (u85, tag tj451): BC5_0451_TAIL_JOB=1 (the last 256 gfx jobs' images kept: pieces, REWINDs, label writes and their fate, rc451's events; at a stop record with the writes their streams hold past their images)\n");
        return v;
    }();
    return b;
}
constexpr std::size_t kJobs = 256, kPc = 1024, kRw = 256, kWr = 1024, kEv = 8192, kCont = 2048;
struct Pc { const std::uint32_t *src = nullptr; std::uint32_t n = 0, cut = 0; char how = 'C'; };
struct Rw { const std::uint32_t *at = nullptr; std::uint32_t piece = 0, off = 0, w_read = 0, w_end = 0; char path = '?'; bool end_ok = false; };
struct Wr { std::uint64_t a = 0; std::uint32_t v = 0, piece = 0, off = 0; char op = 0, disp = 0; };
struct Job {
    std::uint64_t jid = 0, seq = 0, t_sub = 0, t_end = 0;
    int ring = 0, slot = -1;
    bool seq_set = false, ended = false, ok = false;
    std::uint32_t pieces = 0, inplace = 0, copied = 0;
    std::vector<Pc> pc;
    std::vector<Rw> rw;
    std::vector<Wr> wr;
    std::vector<std::uint64_t> rc; // this submit's rc451 records
    const std::uint32_t *root = nullptr;
    std::vector<std::uint32_t> root_copy;
};
struct In { const std::uint32_t *src; std::size_t n; bool inplace; std::size_t rr; const std::uint32_t *copy; std::size_t copy_n; };
inline std::mutex g_mu;
inline Job g_job[kJobs];
inline std::uint64_t g_n = 0;
inline thread_local Job t_pend;
inline thread_local bool t_has = false;
struct Ev { std::uint64_t t = 0, rec = 0, root = 0, seq = 0; const std::uint32_t *rw = nullptr; int ring = 0; std::uint32_t np = 0, w1 = 0; char what = 0; };
inline Ev g_ev[kEv];
inline std::uint64_t g_ev_n = 0;
struct Cont { std::uint64_t rec = 0, root = 0; std::vector<std::pair<const std::uint32_t *, std::size_t>> pcs; };
inline Cont g_cont[kCont];
inline std::uint64_t g_cont_n = 0;
inline std::atomic<int> g_dumps{0};
inline std::size_t plen(std::uint32_t h) {
    const std::uint32_t type = h >> 30;
    if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; return c == 0x3fff ? 1 : c + 2; }
    return 1;
}
// a label write (RELEASE_MEM DATA_SEL 1 or 2, WRITE_DATA to memory): Mesa 0866ae7 src/amd/common/sid.h; the same
// fields as pm451's walk reads
inline bool label_write(const std::uint32_t *d, std::size_t i, std::size_t len, std::uint64_t &a, std::uint32_t &v, char &op) {
    const std::uint32_t h = d[i];
    if ((h >> 30) != 3) return false;
    const std::uint32_t o = (h >> 8) & 0xff;
    if (o == 0x49 && len >= 8) {
        const std::uint32_t ds = (d[i + 2] >> 29) & 7u;
        if (ds != 1 && ds != 2) return false;
        a = (static_cast<std::uint64_t>(d[i + 3]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 4] & 0xffffu) << 32), v = d[i + 5], op = 'R';
        return a != 0;
    }
    if (o == 0x37 && len >= 5) {
        const std::uint32_t ds = (d[i + 1] >> 8) & 0xfu;
        if (ds != 5 && ds != 2) return false;
        a = static_cast<std::uint64_t>(d[i + 2]) | (static_cast<std::uint64_t>(d[i + 3]) << 32), v = d[i + 4], op = 'W';
        return a != 0;
    }
    return false;
}
inline void rc_ev(char what, std::uint64_t rec, std::uint64_t root, const std::uint32_t *rw, int ring, std::uint64_t seq,
                  const std::vector<std::pair<const std::uint32_t *, std::size_t>> *pcs) {
    if (!on()) return;
    std::uint32_t w1 = 0;
    if (rw != nullptr) pi451::read_safe(rw + 1, 1, &w1);
    std::lock_guard<std::mutex> lk(g_mu);
    g_ev[g_ev_n++ % kEv] = Ev{pi451::now_ns(), rec, root, seq, rw, ring, static_cast<std::uint32_t>(pcs != nullptr ? pcs->size() : 0), w1, what};
    if (pcs != nullptr && !pcs->empty()) {
        Cont &c = g_cont[g_cont_n++ % kCont];
        c.rec = rec, c.root = root, c.pcs = *pcs;
    }
}
// at the submit, before the kernel call: the gfx job's image
inline void record(std::uint64_t jid, int ring, int slot, const std::vector<In> &in, const std::vector<std::uint64_t> &rc, const std::uint32_t *root, std::size_t root_n) {
    if (!on()) return;
    Job j;
    j.jid = jid, j.ring = ring, j.slot = slot, j.t_sub = pi451::now_ns(), j.pieces = static_cast<std::uint32_t>(in.size()), j.rc = rc, j.root = root;
    if (root_n != 0 && root_n <= 8192) {
        j.root_copy.assign(root_n, 0);
        if (!pi451::read_safe(root, root_n, j.root_copy.data())) j.root_copy.clear();
    }
    std::vector<std::uint32_t> w;
    for (std::size_t k = 0; k < in.size(); ++k) {
        const In &p = in[k];
        if (p.inplace) j.inplace++;
        else j.copied++;
        const bool hooked = !p.inplace && p.rr != ~std::size_t{0} && p.rr < p.n;
        const std::uint32_t cut = static_cast<std::uint32_t>(hooked ? p.rr : p.n);
        if (j.pc.size() < kPc) j.pc.push_back({p.src, static_cast<std::uint32_t>(p.n), cut, p.inplace ? 'I' : 'C'});
        if (p.n == 0 || p.n > 0xfffffu) continue;
        w.assign(p.n, 0);
        if (!pi451::read_safe(p.src, p.n, w.data())) continue;
        for (std::size_t i = 0; i < p.n;) {
            const std::uint32_t h = w[i];
            const std::size_t len = plen(h);
            if (i + len > p.n) break;
            if ((h >> 30) == 3 && ((h >> 8) & 0xff) == 0x59 && len >= 2 && j.rw.size() < kRw) {
                Rw r;
                r.at = p.src + i, r.piece = static_cast<std::uint32_t>(k), r.off = static_cast<std::uint32_t>(i), r.w_read = w[i + 1];
                const bool valid = (w[i + 1] & 0x80000000u) != 0;
                if (p.inplace) r.path = valid ? 'v' : 'I';
                else if (hooked && i == p.rr) r.path = 'H';
                else if (hooked && i > p.rr) r.path = 'L';
                else if (p.copy != nullptr && i < p.copy_n && p.copy[i] == policy::kNop) r.path = valid ? 'n' : 'N';
                else r.path = valid ? 'V' : 'B';
                j.rw.push_back(r);
            }
            std::uint64_t a = 0;
            std::uint32_t v = 0;
            char op = 0;
            if (j.wr.size() < kWr && label_write(w.data(), i, len, a, v, op)) {
                char disp = 'G';
                if (p.inplace) disp = 'I';
                else if (hooked && i >= cut) disp = 'T';
                else if (k == 0 || p.copy == nullptr || i >= p.copy_n) disp = '?';
                else if (p.copy[i] != h) disp = 'N';
                j.wr.push_back({a, v, static_cast<std::uint32_t>(k), static_cast<std::uint32_t>(i), op, disp});
            }
            i += len;
        }
    }
    t_pend = std::move(j);
    t_has = true;
}
// after the kernel call
inline void commit(bool ok, std::uint64_t seq) {
    if (!on() || !t_has) return;
    t_has = false;
    if (!ok) return;
    t_pend.seq = seq, t_pend.seq_set = true;
    std::lock_guard<std::mutex> lk(g_mu);
    g_job[g_n++ % kJobs] = std::move(t_pend);
}
// at the job's fence
inline void finish(int ring, std::uint64_t seq, bool ok) {
    if (!on()) return;
    std::lock_guard<std::mutex> lk(g_mu);
    for (std::uint64_t k = g_n, m = 0; k > 0 && m < kJobs; --k, ++m) {
        Job &j = g_job[(k - 1) % kJobs];
        if (!j.seq_set || j.seq != seq || j.ring != ring || j.ended) continue;
        j.ended = true, j.ok = ok, j.t_end = pi451::now_ns();
        for (Rw &r : j.rw) r.end_ok = pi451::read_safe(r.at + 1, 1, &r.w_end);
        return;
    }
}
struct Span { const std::uint32_t *a, *b; };
inline bool inside(const std::vector<Span> &s, const std::uint32_t *p, std::size_t n) {
    for (const Span &x : s)
        if (p >= x.a && p + n <= x.b) return true;
    return false;
}
struct Walk {
    std::FILE *f = nullptr;
    const std::vector<Span> *img = nullptr;
    std::size_t segs = 0, lines = 0, dw = 0, past_w = 0;
    bool cut_said = false, capped = false;
};
inline void walk(Walk &c, const std::uint32_t *src, std::size_t n, const std::uint32_t *given, int depth, const char *how, std::size_t parent) {
    std::vector<std::uint32_t> buf;
    for (int hop = 0;; ++hop) {
        if (c.segs >= 1024 || depth > 8 || hop > 4096 || c.dw > (1u << 22)) {
            if (!c.capped) std::fprintf(c.f, "    walk capped (1024 segments, depth 8, 4096 chains or 4M dwords)\n");
            c.capped = true;
            return;
        }
        const std::uint32_t *d = given;
        if (d == nullptr) {
            buf.assign(n, 0);
            if (n == 0 || n > 0xfffffu || !pi451::read_safe(src, n, buf.data())) {
                std::fprintf(c.f, "    (%s to %p, %zu dwords from order #%zu: unreadable)\n", how, static_cast<const void *>(src), n, parent);
                return;
            }
            d = buf.data();
        }
        c.dw += n;
        const std::size_t seg = c.segs++;
        const bool in = given != nullptr || inside(*c.img, src, n);
        if (!in && !c.cut_said) {
            std::fprintf(c.f, "    the image leaves the stream at order #%zu: %s from order #%zu, guest %p, %zu dwords\n", seg, how, parent, static_cast<const void *>(src), n);
            c.cut_said = true;
        }
        const std::uint32_t *next = nullptr, *next_given = nullptr;
        std::size_t next_n = 0;
        const char *next_how = nullptr;
        for (std::size_t i = 0; i < n;) {
            const std::uint32_t h = d[i], type = h >> 30;
            const std::size_t len = plen(h);
            if (i + len > n) break;
            const std::uint32_t op = type == 3 ? (h >> 8) & 0xff : 0x100u;
            std::uint64_t a = 0;
            std::uint32_t v = 0;
            char wop = 0;
            if (!in && label_write(d, i, len, a, v, wop) && c.lines < 256) {
                c.lines++, c.past_w++;
                std::fprintf(c.f, "    PAST order #%zu +%zu (%s, guest %p): %s 0x%llx (page offset 0x%llx) = 0x%x\n", seg, i, how, static_cast<const void *>(src), wop == 'R' ? "RELEASE_MEM" : "WRITE_DATA",
                             static_cast<unsigned long long>(a), static_cast<unsigned long long>(a & 0xfffu), v);
            }
            if (op == 0x59 && len >= 2) {
                std::uint32_t now = 0;
                const bool rv = pi451::read_safe(src + i + 1, 1, &now);
                next = src + i + 2, next_n = n - i - 2, next_given = given != nullptr ? given + i + 2 : nullptr;
                next_how = !rv ? "after a REWIND (VALID unreadable now)" : (now & 0x80000000u) != 0 ? "after a REWIND (VALID set now)" : "after a REWIND (VALID clear now)";
                break;
            }
            if ((op == 0x3f || op == 0x33) && len >= 4) {
                const std::uint64_t ta = (static_cast<std::uint64_t>(d[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 2] & 0xffffu) << 32);
                const std::size_t tn = d[i + 3] & 0xfffffu;
                if (op == 0x3f && (d[i + 3] & (1u << 20)) != 0) {
                    next = reinterpret_cast<const std::uint32_t *>(ta), next_n = tn, next_given = nullptr, next_how = "chained";
                    break;
                }
                if (op == 0x3f) walk(c, reinterpret_cast<const std::uint32_t *>(ta), tn, nullptr, depth + 1, "called", seg);
            }
            i += len;
        }
        if (next == nullptr) return;
        src = next, n = next_n, given = next_given, how = next_how, parent = seg;
    }
}
inline void dump(const char *why) {
    if (!on() || g_dumps.fetch_add(1) >= 4) return;
    std::vector<Job> js;
    std::vector<Ev> evs;
    std::vector<Cont> cs;
    {
        std::lock_guard<std::mutex> lk(g_mu);
        for (std::uint64_t k = g_n > kJobs ? g_n - kJobs : 0; k < g_n; ++k) js.push_back(g_job[k % kJobs]);
        for (std::uint64_t k = g_ev_n > kEv ? g_ev_n - kEv : 0; k < g_ev_n; ++k) evs.push_back(g_ev[k % kEv]);
        for (std::uint64_t k = g_cont_n > kCont ? g_cont_n - kCont : 0; k < g_cont_n; ++k) cs.push_back(g_cont[k % kCont]);
    }
    const char *home = std::getenv("HOME");
    char path[512];
    std::snprintf(path, sizeof path, "%s/bc5-data/captures/faults/tj451-%d-%llu.txt", home != nullptr ? home : ".", static_cast<int>(::getpid()),
                  static_cast<unsigned long long>(pi451::now_ns() / 1000000ull));
    std::FILE *f = std::fopen(path, "w");
    if (f == nullptr) {
        std::fprintf(stderr, "[bc5] exp 0451 (u85, tag tj451): %s: cannot open %s\n", why, path);
        return;
    }
    const std::uint64_t now = pi451::now_ns();
    auto ago = [&](std::uint64_t t) { return t == 0 ? -1.0 : static_cast<double>(now - t) / 1e6; };
    std::fprintf(f, "tj451 at %s: %zu gfx jobs, %zu rc451 events, %zu continuations with pieces\n", why, js.size(), evs.size(), cs.size());
    std::fprintf(f, "write fate: G left to the GPU in BC5's copy, I run in place, T after the piece's handled REWIND (continuation), N the copy holds another header, ? not judged\n");
    std::fprintf(f, "REWIND path: H handled by rc451, L after a handled one, I in place VALID clear (the CP waits), v in place VALID set, V VALID set copied, n VALID set NOP-ed, N VALID clear NOP-ed not handled, B VALID clear kept not handled\n");
    std::size_t total_past = 0, jobs_past = 0;
    for (const Job &j : js) {
        std::fprintf(f, "job #%llu seq %llu ring %d slot %d: submitted %.3f ms ago, %s; %u pieces (%u copied, %u in place); rc451 records:", static_cast<unsigned long long>(j.jid),
                     static_cast<unsigned long long>(j.seq), j.ring, j.slot, ago(j.t_sub), !j.ended ? "fence NOT passed" : j.ok ? "fence passed" : "fence failed", j.pieces, j.copied, j.inplace);
        for (const std::uint64_t r : j.rc) std::fprintf(f, " #%llu", static_cast<unsigned long long>(r));
        std::fprintf(f, "%s\n", j.rc.empty() ? " none" : "");
        if (j.ended) std::fprintf(f, "  fence at %.3f ms ago (%.3f ms after the submit)\n", ago(j.t_end), static_cast<double>(j.t_end - j.t_sub) / 1e6);
        for (const Rw &r : j.rw) {
            std::uint32_t nw = 0;
            const bool nok = pi451::read_safe(r.at + 1, 1, &nw);
            std::fprintf(f, "  REWIND piece %u +%u at %p: path %c; VALID at read %d, at the fence %s, now %s\n", r.piece, r.off, static_cast<const void *>(r.at), r.path,
                         (r.w_read >> 31) & 1u, !j.ended ? "-" : !r.end_ok ? "?" : (r.w_end & 0x80000000u) != 0 ? "1" : "0", !nok ? "?" : (nw & 0x80000000u) != 0 ? "1" : "0");
        }
        for (const Wr &w : j.wr)
            std::fprintf(f, "  write %c 0x%llx (page offset 0x%llx) = 0x%x: piece %u +%u, fate %c\n", w.op, static_cast<unsigned long long>(w.a), static_cast<unsigned long long>(w.a & 0xfffu), w.v,
                         w.piece, w.off, w.disp);
        std::vector<Span> img;
        for (const Pc &p : j.pc) img.push_back({p.src, p.src + p.cut});
        for (const Ev &e : evs) {
            bool mine = false;
            for (const std::uint64_t r : j.rc) mine = mine || e.root == r || e.rec == r;
            if (!mine) continue;
            std::fprintf(f, "  rc451 %c #%llu (root #%llu) REWIND %p ring %d seq %llu: %.3f ms ago, VALID word now 0x%08x as seen, %u pieces\n", e.what, static_cast<unsigned long long>(e.rec),
                         static_cast<unsigned long long>(e.root), static_cast<const void *>(e.rw), e.ring, static_cast<unsigned long long>(e.seq), ago(e.t), e.w1, e.np);
        }
        for (const Cont &c : cs) {
            bool mine = false;
            for (const std::uint64_t r : j.rc) mine = mine || c.root == r || c.rec == r;
            if (!mine) continue;
            for (const auto &q : c.pcs) img.push_back({q.first, q.first + q.second});
        }
        if (j.root == nullptr || j.root_copy.empty()) {
            std::fprintf(f, "  its stream: the root is not kept\n");
            continue;
        }
        Walk c;
        c.f = f, c.img = &img;
        std::fprintf(f, "  its stream now, walked from its root (writes in segments outside its image and its continuations):\n");
        walk(c, j.root, j.root_copy.size(), j.root_copy.data(), 0, "the root as BC5 read it", 0);
        std::fprintf(f, "  %zu segments walked, %zu label writes past the image%s\n", c.segs, c.past_w, c.cut_said ? "" : "; the image holds the whole stream");
        total_past += c.past_w;
        jobs_past += c.past_w != 0 ? 1 : 0;
    }
    std::fprintf(f, "=== rc451 events (oldest first): ms ago, what, record, root, REWIND, ring, seq, VALID word, pieces\n");
    for (const Ev &e : evs)
        std::fprintf(f, "%.3f %c #%llu root #%llu %p ring %d seq %llu w1 0x%08x np %u\n", ago(e.t), e.what, static_cast<unsigned long long>(e.rec), static_cast<unsigned long long>(e.root),
                     static_cast<const void *>(e.rw), e.ring, static_cast<unsigned long long>(e.seq), e.w1, e.np);
    std::fclose(f);
    std::fprintf(stderr, "[bc5] exp 0451 (u85, tag tj451): %s: %zu gfx jobs kept, %zu of them with label writes past their image (%zu writes), %zu rc451 events; in %s\n", why, js.size(), jobs_past,
                 total_past, evs.size(), path);
}
} // namespace tj451
extern "C" void bc5_tj451_dump(const char *why) { tj451::dump(why != nullptr ? why : "the unit's call"); } // exp 0451 (u85, tag tj451): the unit's stop records
"""

sub("} // namespace og451\nnamespace rc451 {\n", "} // namespace og451\n" + TJ + "namespace rc451 {\n")

# rc451's events
sub("    g_recs.push_back(std::move(r));\n    g_cv.notify_all();\n    return p;\n",
    "    if (tj451::on()) tj451::rc_ev('R', p->id, p->root, p->rw, p->ring, p->seq, nullptr); // exp 0451 (u85, tag tj451)\n"
    "    g_recs.push_back(std::move(r));\n    g_cv.notify_all();\n    return p;\n")
sub("    ev(p->buf, 'V', p->id, p->t_valid - p->t_reg);\n",
    "    ev(p->buf, 'V', p->id, p->t_valid - p->t_reg);\n"
    "    if (tj451::on()) tj451::rc_ev('V', p->id, p->root, p->rw, p->ring, p->seq, nullptr); // exp 0451 (u85, tag tj451)\n")
sub("    ev(p->buf, 'B', p->id, p->seq);\n",
    "    ev(p->buf, 'B', p->id, p->seq);\n"
    "    if (tj451::on()) { // exp 0451 (u85, tag tj451): built, with the guest pieces its image holds\n"
    "        std::vector<std::pair<const std::uint32_t *, std::size_t>> tjp;\n"
    "        for (const auto &q : p->rs_lay) tjp.push_back({q.first, q.second.first});\n"
    "        if (tjp.empty()) tjp = p->cc_pcs;\n"
    "        tj451::rc_ev('B', p->id, p->root, p->rw, p->ring, p->seq, &tjp);\n"
    "    }\n")
sub("    if (cc_on()) cc_ev('F', r, r.seq); // exp 0451 (tag cc451)\n",
    "    if (cc_on()) cc_ev('F', r, r.seq); // exp 0451 (tag cc451)\n"
    "    if (tj451::on()) tj451::rc_ev('F', r.id, r.root, r.rw, r.ring, r.seq, nullptr); // exp 0451 (u85, tag tj451)\n")
sub("                if (cc_on()) cc_ev('N', r, r.seq); // exp 0451 (tag cc451)\n",
    "                if (cc_on()) cc_ev('N', r, r.seq); // exp 0451 (tag cc451)\n"
    "                if (tj451::on()) tj451::rc_ev('N', r.id, r.root, r.rw, r.ring, r.seq, nullptr); // exp 0451 (u85, tag tj451)\n")

# the gfx job's image, at the submit (rc451's records of this submit are in t_job)
sub("    gp451::t_kmark.clear(); // exp 0451 (tag wr451)\n",
    "    if (tj451::on() && !comp) { // exp 0451 (u85, tag tj451): the gfx job's image\n"
    "        std::vector<tj451::In> tj_in;\n"
    "        for (std::size_t k = 0; k < pieces.size(); ++k)\n"
    "            tj_in.push_back({pieces[k].src, pieces[k].n, k < inplace.size() && inplace[k] != 0, k < rc_r.size() ? rc_r[k] : ~std::size_t{0}, dst + pieces[k].off,\n"
    "                             k == 0 ? main_n : pieces[k].padded});\n"
    "        std::vector<std::uint64_t> tj_rc;\n"
    "        for (const auto *q : rc451::t_job) tj_rc.push_back(q->id);\n"
    "        tj451::record(lt451::on() ? lt451::t_jid : 0, static_cast<int>(ring), static_cast<int>(impl_->cur), tj_in, tj_rc, ib.data(), ib.size());\n"
    "    }\n"
    "    gp451::t_kmark.clear(); // exp 0451 (tag wr451)\n")
sub("    if (pm451::ready()) { if (r.rc == 0) pm451::note_seq(req.seq_no); else pm451::t_ids.clear(), pm451::t_root = 0; } // exp 0451 (tag pm451)\n",
    "    if (pm451::ready()) { if (r.rc == 0) pm451::note_seq(req.seq_no); else pm451::t_ids.clear(), pm451::t_root = 0; } // exp 0451 (tag pm451)\n"
    "    if (tj451::on()) tj451::commit(r.rc == 0, req.seq_no); // exp 0451 (u85, tag tj451)\n")
# the fence; a timed-out job; kr451's full stop record
sub("    if (bc5_bk451_job_end != nullptr) bc5_bk451_job_end(slot, seq_no, r.ok ? 1 : 0); // exp 0451 (u84, tag bk451)\n",
    "    if (bc5_bk451_job_end != nullptr) bc5_bk451_job_end(slot, seq_no, r.ok ? 1 : 0); // exp 0451 (u84, tag bk451)\n"
    "    if (tj451::on()) tj451::finish(static_cast<int>(r.ring), seq_no, r.ok); // exp 0451 (u85, tag tj451)\n")
sub("    if (r.timed_out && rc451::cc_on()) rc451::cc_dump(); // exp 0451 (tag cc451)\n",
    "    if (r.timed_out && rc451::cc_on()) rc451::cc_dump(); // exp 0451 (tag cc451)\n"
    "    if (r.timed_out && tj451::on()) tj451::dump(\"a job timed out\"); // exp 0451 (u85, tag tj451): after the quick records\n")
sub("    if (pm451::on()) pm451::at_timeout(0);\n",
    "    if (pm451::on()) pm451::at_timeout(0);\n"
    "    if (tj451::on()) tj451::dump(why); // exp 0451 (u85, tag tj451)\n")

# pm451's gfx roots: 16 -> 64
sub("inline Root g_root[16];", "inline Root g_root[64]; // exp 0451 (u85): was 16")
sub("    Root &r = g_root[g_root_n % 16];\n", "    Root &r = g_root[g_root_n % 64];\n")
sub("if (t_root != 0 && g_root_n - t_root < 16) g_root[(t_root - 1) % 16].seq = seq;", "if (t_root != 0 && g_root_n - t_root < 64) g_root[(t_root - 1) % 64].seq = seq;")
sub("for (std::uint64_t k = g_root_n, m = 0; k > 0 && m < 16; --k, ++m) roots.push_back(g_root[(k - 1) % 16]);",
    "for (std::uint64_t k = g_root_n, m = 0; k > 0 && m < 64; --k, ++m) roots.push_back(g_root[(k - 1) % 64]);")
sub("for (std::uint64_t k = pm451::g_root_n, m = 0; k > 0 && m < 16; --k, ++m) {\n        const pm451::Root &r = pm451::g_root[(k - 1) % 16];",
    "for (std::uint64_t k = pm451::g_root_n, m = 0; k > 0 && m < 64; --k, ++m) {\n        const pm451::Root &r = pm451::g_root[(k - 1) % 64];")

open(out, "wb").write(t.encode("utf-8"))
print("tj451b: every gfx job's image and tail kept, dumped at a stop record (BC5_0451_TAIL_JOB); pm451's roots 16 -> 64")
