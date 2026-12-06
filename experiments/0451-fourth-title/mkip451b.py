# BC5 exp 0451 (tags ip451, ml451, cn451): u29w's backend part, after mkcc451b.py (direct.cpp, normal and lean; off by default).
# usage: python3 -I mkip451b.py <direct.cpp after mkcc451b.py> <out>
# Why (u29v): labels still stepped back to values whose only known release was in a continuation freed tens of ms before,
# with no second record, buffer or built image carrying them. Pieces that ip448 runs in place from the title's memory
# are the one path no catcher scanned. A second reading: at the submit BC5 reads ahead past REWINDs whose VALID is
# already set; if that VALID is left from the memory's previous use, BC5 follows a stale tail into old segments (copied
# or in place), and the CP runs old commands. The PS5's CP reads a REWIND only when it gets there.
# BC5_0451_INPLACE_WATCH=1 (ip451): catcher.
#   - At each submit: every piece run in place is kept as the title's words then; every REWIND with VALID set in any
#     piece (copied or in place) is kept with its next 4 words (the tail's chain), and whether that chain reaches one
#     of the job's pieces.
#   - At the job's fence (or its timeout): each kept piece and REWIND compared with the title's memory now. A piece the
#     title rewrote before the fence (the CP may have run either version) and a REWIND the title rewrote (BC5 followed
#     its tail before the title had armed it for this use) are logged with the packets touched. All of the hung job's.
#   - Counts at powers of two and at a timeout.
# ml451 (with BC5_0451_LABEL_MULTI):
#   - The releases in pieces run in place are recorded too (kind "in-place piece of job"), so a step back or a release
#     built twice names them.
#   - A guest wait on a listed label counts as held when BC5's image has the same WAIT_REG_MEM anywhere (u29v: BC5
#     inserts packets into the root, so a same-offset compare named 4 waits that gp451 shows held at +84).
# cn451: the title's last dcb submitter and last flip caller (not BC5's own threads) are sampled through the host's
#   wi451 sampler (bc5_cn451_sample, mkcn451h.py) before ls451's dump: what the render thread polls at the hang.
import re
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# ---- ml451: kind names with the in-place pieces ----
a = t.index("namespace ml451 { // exp 0451 (tag ml451)")
b = t.index("} // namespace ml451", a)
seg = t[a:b]
seg, nrep = re.subn(r"(\b(?:s|o)\.kind|\bkind) == 'j' \? \"job\" : \"continuation\"",
                    lambda m: "(%s == 'j' ? \"job\" : %s == 'i' ? \"in-place piece of job\" : \"continuation\")" % (m.group(1), m.group(1)), seg)
assert nrep >= 5, nrep
# a guest wait is held when BC5's image has the same wait anywhere
old_same = """            bool same = i + len <= n;
            for (std::size_t q = 0; same && q < 6; ++q) same = d[i + q] == g[i + q];
"""
assert seg.count(old_same) == 1
seg = seg.replace(old_same, """            bool same = false; // exp 0451 (tag ml451, u29w): the same WAIT_REG_MEM anywhere in BC5's image (BC5 inserts packets)
            for (std::size_t j = 0; j < n && !same;) {
                const std::uint32_t hj = d[j], tj = hj >> 30;
                std::size_t lj = 1;
                if (tj == 3 || tj == 0) { const std::uint32_t c = (hj >> 16) & 0x3fff; lj = c == 0x3fff ? 1 : c + 2; }
                if (j + lj > n) break;
                if (tj == 3 && ((hj >> 8) & 0xff) == 0x3c && lj >= 7)
                    same = d[j + 1] == g[i + 1] && d[j + 2] == g[i + 2] && d[j + 3] == g[i + 3] && d[j + 4] == g[i + 4] && d[j + 5] == g[i + 5];
                j += lj;
            }
""")
t = t[:a] + seg + t[b:]

# ---- ip451 ----
IP = r"""} // namespace ml451
namespace ip451 { // exp 0451 (tag ip451): BC5_0451_INPLACE_WATCH, see mkip451b.py
inline bool on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_INPLACE_WATCH");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag ip451): BC5_0451_INPLACE_WATCH=1 (pieces run in place and REWINDs with VALID set at the submit kept, compared with the title's memory at the job's fence)\n");
        return v;
    }();
    return b;
}
struct Snap { const std::uint32_t *src = nullptr; std::vector<std::uint32_t> w; std::size_t k = 0; };
struct Rw { const std::uint32_t *at = nullptr; std::uint32_t w[6] = {}; std::size_t k = 0, off = 0; bool inplace = false, in_job = false; };
struct Job { std::uint64_t jid = 0, t = 0; int ring = 0; bool comp = false; std::vector<Snap> snaps; std::vector<Rw> rws; };
struct In { const std::uint32_t *src; std::size_t n; bool inplace; };
inline std::mutex g_mu;
inline std::unordered_map<int, Job> g_jobs; // slot -> its job, under g_mu
inline std::atomic<std::uint64_t> g_n{0}, g_pc{0}, g_pc_changed{0}, g_rw{0}, g_rw_changed{0}, g_rw_clear_in{0};
inline bool say(std::uint64_t c) { return c <= 64 || (c & (c - 1)) == 0; }
inline std::size_t plen(std::uint32_t h) {
    const std::uint32_t type = h >> 30;
    if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; return c == 0x3fff ? 1 : c + 2; }
    return 1;
}
inline void note(int slot, std::uint64_t jid, int ring, bool comp, const std::vector<In> &pcs) {
    if (!on()) return;
    Job j;
    j.jid = jid, j.t = pi451::now_ns(), j.ring = ring, j.comp = comp;
    std::size_t kept = 0;
    for (std::size_t k = 1; k < pcs.size(); ++k) {
        const In &p = pcs[k];
        if (p.src == nullptr || p.n == 0 || p.n > 0xfffffu || kept + p.n > (1u << 21)) continue;
        std::vector<std::uint32_t> w(p.n);
        if (!pi451::read_safe(p.src, p.n, w.data())) continue;
        for (std::size_t i = 0; i < p.n;) {
            const std::size_t len = plen(w[i]);
            if (i + len > p.n) break;
            if ((w[i] >> 30) == 3 && ((w[i] >> 8) & 0xff) == 0x59 && len >= 2) {
                Rw r;
                r.at = p.src + i, r.k = k, r.off = i, r.inplace = p.inplace;
                (void)pi451::read_safe(p.src + i, 6, r.w);
                if ((r.w[1] & 0x80000000u) != 0) {
                    g_rw++;
                    if ((r.w[2] >> 30) == 3 && ((r.w[2] >> 8) & 0xff) == 0x3f) {
                        const std::uint64_t ta = (static_cast<std::uint64_t>(r.w[3]) & ~3ull) | (static_cast<std::uint64_t>(r.w[4] & 0xffffu) << 32);
                        for (const In &q : pcs) if (reinterpret_cast<std::uint64_t>(q.src) == ta) { r.in_job = true; break; }
                    }
                    j.rws.push_back(r);
                } else if (p.inplace) {
                    const std::uint64_t c = ++g_rw_clear_in;
                    if (say(c))
                        std::fprintf(stderr, "[bc5] exp 0451 (tag ip451): job #%llu (%s ring %d) piece %zu runs in place with a REWIND whose VALID is clear at +%zu (%p): the CP itself meets it (#%llu)\n",
                                     static_cast<unsigned long long>(jid), comp ? "compute" : "gfx", ring, k, i, static_cast<const void *>(p.src + i), static_cast<unsigned long long>(c));
                }
            }
            i += len;
        }
        if (p.inplace) {
            g_pc++;
            kept += p.n;
            j.snaps.push_back({p.src, std::move(w), k});
        }
    }
    const std::uint64_t c = ++g_n;
    if ((c & (c - 1)) == 0)
        std::fprintf(stderr, "[bc5] exp 0451 (tag ip451): %llu jobs: %llu pieces run in place kept, %llu changed before the fence; %llu REWINDs with VALID set at the submit, %llu rewritten before the fence; %llu REWINDs with VALID clear in pieces run in place\n",
                     static_cast<unsigned long long>(c), static_cast<unsigned long long>(g_pc.load()), static_cast<unsigned long long>(g_pc_changed.load()),
                     static_cast<unsigned long long>(g_rw.load()), static_cast<unsigned long long>(g_rw_changed.load()), static_cast<unsigned long long>(g_rw_clear_in.load()));
    std::lock_guard<std::mutex> lk(g_mu);
    g_jobs[slot] = std::move(j);
}
inline void at_finish(int slot, std::uint64_t seq, bool ok, bool timed_out) {
    if (!on() || (!ok && !timed_out)) return;
    Job j;
    {
        std::lock_guard<std::mutex> lk(g_mu);
        auto it = g_jobs.find(slot);
        if (it == g_jobs.end()) return;
        j = std::move(it->second);
        g_jobs.erase(it);
    }
    const double age = static_cast<double>(pi451::now_ns() - j.t) / 1e6;
    for (const Snap &s : j.snaps) {
        std::vector<std::uint32_t> now(s.w.size());
        if (!pi451::read_safe(s.src, s.w.size(), now.data())) continue;
        std::size_t nd = 0, first = ~std::size_t{0}, n_ib = 0, n_rw = 0, n_rel = 0, n_wait = 0, n_other = 0;
        for (std::size_t i = 0; i < s.w.size();) {
            const std::size_t len = std::min(plen(s.w[i]), s.w.size() - i);
            bool ch = false;
            for (std::size_t q = i; q < i + len; ++q)
                if (s.w[q] != now[q]) { ch = true, nd++; if (first == ~std::size_t{0}) first = q; }
            if (ch) {
                const std::uint32_t op = (s.w[i] >> 30) == 3 ? (s.w[i] >> 8) & 0xff : 0x100u;
                if (op == 0x3f || op == 0x33) n_ib++;
                else if (op == 0x59) n_rw++;
                else if (op == 0x49 || op == 0x37) n_rel++;
                else if (op == 0x3c) n_wait++;
                else n_other++;
            }
            i += len;
        }
        if (nd == 0) continue;
        const std::uint64_t c = ++g_pc_changed;
        if (timed_out || say(c))
            std::fprintf(stderr, "[bc5] exp 0451 (tag ip451): %sjob #%llu (%s ring %d, seq %llu) piece %zu run in place at %p (%zu dwords): the title changed %zu dwords before the fence (%.3f ms after the submit); first at +%zu: 0x%08x -> 0x%08x; packets touched: %zu IB/chain, %zu REWIND, %zu release, %zu wait, %zu other (#%llu)\n",
                         timed_out ? "the TIMED-OUT " : "", static_cast<unsigned long long>(j.jid), j.comp ? "compute" : "gfx", j.ring, static_cast<unsigned long long>(seq), s.k,
                         static_cast<const void *>(s.src), s.w.size(), nd, age, first, s.w[first], now[first], n_ib, n_rw, n_rel, n_wait, n_other, static_cast<unsigned long long>(c));
    }
    for (const Rw &r : j.rws) {
        std::uint32_t now[6] = {};
        if (!pi451::read_safe(r.at, 6, now)) continue;
        if (std::memcmp(now, r.w, sizeof now) == 0) continue;
        const std::uint64_t c = ++g_rw_changed;
        if (timed_out || say(c))
            std::fprintf(stderr, "[bc5] exp 0451 (tag ip451): %sjob #%llu (%s ring %d, seq %llu): the REWIND at %p (piece %zu +%zu, %s) had VALID set at the submit (dword 1 0x%08x, tail %08x %08x %08x %08x; its chain %s) and now reads dword 1 0x%08x, tail %08x %08x %08x %08x, %.3f ms after the submit: BC5 followed a REWIND the title rewrote (#%llu)\n",
                         timed_out ? "the TIMED-OUT " : "", static_cast<unsigned long long>(j.jid), j.comp ? "compute" : "gfx", j.ring, static_cast<unsigned long long>(seq),
                         static_cast<const void *>(r.at), r.k, r.off, r.inplace ? "run in place" : "copied", r.w[1], r.w[2], r.w[3], r.w[4], r.w[5],
                         r.in_job ? "reaches a piece of this job" : "reaches no piece of this job", now[1], now[2], now[3], now[4], now[5], age, static_cast<unsigned long long>(c));
    }
    if (timed_out)
        std::fprintf(stderr, "[bc5] exp 0451 (tag ip451): a job timed out: %llu jobs, %llu pieces run in place kept, %llu changed before the fence; %llu REWINDs with VALID set at the submit, %llu rewritten before the fence; %llu REWINDs with VALID clear in pieces run in place\n",
                     static_cast<unsigned long long>(g_n.load()), static_cast<unsigned long long>(g_pc.load()), static_cast<unsigned long long>(g_pc_changed.load()),
                     static_cast<unsigned long long>(g_rw.load()), static_cast<unsigned long long>(g_rw_changed.load()), static_cast<unsigned long long>(g_rw_clear_in.load()));
}
} // namespace ip451
"""
sub("} // namespace ml451\n", IP)

# ---- the submit: in-place pieces' releases into ml451, and ip451's snapshot ----
sub("""        if (ml451::on()) // exp 0451 (tag ml451)
            for (std::size_t k = 0; k < pieces.size(); ++k)
                if (k >= inplace.size() || inplace[k] == 0)
                    ml451::scan(dst + pieces[k].off, k == 0 ? main_n : pieces[k].padded, k == 0 ? ib.data() : pieces[k].src, k == 0 ? ib.size() : pieces[k].n, 'j', jid,
                                static_cast<int>(ring), comp, k);
""", """        if (ml451::on()) // exp 0451 (tag ml451)
            for (std::size_t k = 0; k < pieces.size(); ++k) {
                if (k >= inplace.size() || inplace[k] == 0) {
                    ml451::scan(dst + pieces[k].off, k == 0 ? main_n : pieces[k].padded, k == 0 ? ib.data() : pieces[k].src, k == 0 ? ib.size() : pieces[k].n, 'j', jid,
                                static_cast<int>(ring), comp, k);
                } else if (ip451::on()) { // exp 0451 (tag ip451): the title's words, as the CP will read them in place
                    std::vector<std::uint32_t> gw(pieces[k].n);
                    if (pieces[k].n <= 0xfffffu && pi451::read_safe(pieces[k].src, pieces[k].n, gw.data()))
                        ml451::scan(gw.data(), gw.size(), nullptr, 0, 'i', jid, static_cast<int>(ring), comp, k);
                }
            }
        if (ip451::on()) { // exp 0451 (tag ip451)
            std::vector<ip451::In> in;
            for (std::size_t k = 0; k < pieces.size(); ++k) in.push_back({pieces[k].src, pieces[k].n, k < inplace.size() && inplace[k] != 0});
            ip451::note(static_cast<int>(impl_->cur), jid, static_cast<int>(ring), comp, in);
        }
""")
sub("    pi451::at_finish(slot, seq_no, r.ok, r.timed_out); // exp 0451 (tag pi451)\n",
    "    pi451::at_finish(slot, seq_no, r.ok, r.timed_out); // exp 0451 (tag pi451)\n"
    "    ip451::at_finish(static_cast<int>(slot), seq_no, r.ok, r.timed_out); // exp 0451 (tag ip451)\n")

# ---- cn451: sample the title's last dcb submitter and flip caller ----
sub("""    std::fprintf(stderr, "[bc5] exp 0451 (tag cn451): a job timed out: the title's last %zu submit and flip calls""",
    """    int last_d = 0, last_f = 0; // exp 0451 (tag cn451, u29w): the title's own threads (not bc5-*)
    std::fprintf(stderr, "[bc5] exp 0451 (tag cn451): a job timed out: the title's last %zu submit and flip calls""")
sub("""        std::fprintf(stderr, "[bc5] exp 0451 (tag cn451):   -%.3f ms %c 0x%llx %u, thread %d %s\\n", static_cast<double>(now - e.t) / 1e6, e.k, static_cast<unsigned long long>(e.a), e.n, e.tid,
                     comm);
""", """        std::fprintf(stderr, "[bc5] exp 0451 (tag cn451):   -%.3f ms %c 0x%llx %u, thread %d %s\\n", static_cast<double>(now - e.t) / 1e6, e.k, static_cast<unsigned long long>(e.a), e.n, e.tid,
                     comm);
        if (std::strncmp(comm, "bc5-", 4) != 0) {
            if (e.k == 'D') last_d = e.tid;
            if (e.k == 'F') last_f = e.tid;
        }
""")
sub("""    std::fflush(stderr);
    if (bc5_ls451_dump_now != nullptr) bc5_ls451_dump_now("a job timeout (cn451)");""",
    """    std::fflush(stderr);
    if (bc5_cn451_sample != nullptr) { // exp 0451 (tag cn451, u29w): what they poll
        if (last_d != 0) bc5_cn451_sample(last_d, "the title's last dcb submitter (cn451)");
        if (last_f != 0 && last_f != last_d) bc5_cn451_sample(last_f, "the title's last flip caller (cn451)");
    } else {
        std::fprintf(stderr, "[bc5] exp 0451 (tag cn451): no host sampler (bc5_cn451_sample): no thread samples\\n");
    }
    std::fflush(stderr);
    if (bc5_ls451_dump_now != nullptr) bc5_ls451_dump_now("a job timeout (cn451)");""")
sub("extern \"C\" __attribute__((weak)) void bc5_ls451_dump_now(const char *why); // exp 0451 (tag cn451): the host's (kernel/pthread.cpp)\n",
    "extern \"C\" __attribute__((weak)) void bc5_ls451_dump_now(const char *why); // exp 0451 (tag cn451): the host's (kernel/pthread.cpp)\n"
    "extern \"C\" __attribute__((weak)) void bc5_cn451_sample(int tid, const char *role); // exp 0451 (tag cn451): the host's wi451 sampler (mkcn451h.py)\n")
open(out, "wb").write(t.encode("utf-8"))
print("ip451b: pieces run in place and REWINDs read with VALID set kept and compared at the fence (BC5_0451_INPLACE_WATCH=1); ml451 scans the in-place pieces and matches waits anywhere; cn451 samples the title's submitters")
