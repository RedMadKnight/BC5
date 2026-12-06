# BC5 exp 0451 (tag wi451): u29h's backend, applied to direct.cpp after mkwh451b.py. BC5_0451_LOOP_WHY=1.
# usage: python3 -I mkwi451b.py <direct.cpp after mkwh451b.py> <out>
# Why (u29g): the CP stood in rc451's hook in BC5's copy of the job's last piece; wg451's walk skipped it (CP_IB1 was a
# copied piece, not a kernel IB start), and the hooks were all registered by bc5-chainwd, so "the registering thread's
# next submit" named no title thread.
#   - wg451's walk (a fix, no switch): when CP_IB1 lies in a copied piece, that piece and the two before it are walked.
#   - BC5_0451_LOOP_WHY=1: every label the last nine pieces up to CP_IB1's write (RELEASE_MEM with data, WRITE_DATA to
#     memory), with the value each writes, read as the CPU sees it now and as the GPU sees it (gp451's probe job on a
#     compute ring: through L2 and from memory).
#   - the hook timeline names the ring's owner: the title's last dcb submitter before the hook's registration, by its
#     thread name, with its submits and flip calls since.
#   - bc5_wi451_owner(&flip_tid): that thread for the host's sampler (mkwi451h.py), and the last EOP flip caller.
# Packet fields: RELEASE_MEM as wg451 reads them (Mesa src/amd/common/sid.h; DATA_SEL 1 low 32 bits, 2 64 bits,
# TODO(verify) the commit for gfx10); WRITE_DATA: DST_SEL in dword 1 bits 11:8 (sid.h), 0 a register (skipped).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


WI = r"""// exp 0451 (tag wi451): u29h, see mkwi451b.py
inline bool why_on() {
    static const bool b = gp451::said("wi451", gp451::env1("BC5_0451_LOOP_WHY"),
                                      "BC5_0451_LOOP_WHY=1 (at the record: the labels the last pieces write, CPU and GPU views; the ring owner's loop sampled by the host)");
    return b;
}
inline std::size_t piece_len(const Slot &s, std::size_t i) { return s.pcs[i].out_n != 0 ? s.pcs[i].out_n : (i == 0 ? s.main_n : s.pcs[i].n); }
inline void comm(int tid, char *o, std::size_t on) {
    std::snprintf(o, on, "?");
    char p[64];
    std::snprintf(p, sizeof p, "/proc/self/task/%d/comm", tid);
    if (FILE *c = std::fopen(p, "r")) {
        if (std::fgets(o, static_cast<int>(on), c) != nullptr) {
            const std::size_t n = std::strlen(o);
            if (n != 0 && o[n - 1] == '\n') o[n - 1] = 0;
        }
        std::fclose(c);
    }
}
struct Lb { std::uint64_t a = 0, v = 0; std::size_t piece = 0, at = 0; const char *what = ""; unsigned sel = 0; bool known = false, b64 = false; };
// g_mu held: the labels pieces k-8..k of slot sl write
inline std::vector<Lb> labels_of(int sl, std::size_t k) {
    const Slot &S = g_slot[sl];
    std::vector<Lb> ls;
    for (std::size_t j = k >= 8 ? k - 8 : 0; j <= k && j < S.pcs.size(); ++j) {
        const std::size_t n = piece_len(S, j);
        if (n == 0 || n > (1u << 20)) continue;
        std::vector<std::uint32_t> v(n);
        if (!rd(S.va + S.pcs[j].off * 4, n, v.data())) continue;
        for (std::size_t i = 0; i < n;) {
            const std::uint32_t h = v[i];
            const std::size_t len = gp451::plen(h);
            if (len == 0 || i + len > n) break;
            const std::uint32_t *p = v.data() + i;
            if ((h >> 30) == 3) {
                const std::uint32_t op = (h >> 8) & 0xffu;
                if (op == 0x49 && len >= 7 && (p[2] >> 29) != 0) {
                    Lb l;
                    l.a = gp451::a64(p[3], p[4]), l.piece = j, l.at = i, l.what = "RELEASE_MEM", l.sel = p[2] >> 29, l.known = l.sel == 1 || l.sel == 2, l.b64 = l.sel != 1;
                    l.v = l.sel == 1 ? p[5] : (p[5] | static_cast<std::uint64_t>(p[6]) << 32);
                    ls.push_back(l);
                } else if (op == 0x37 && len >= 5 && ((p[1] >> 8) & 0xfu) != 0) {
                    Lb l;
                    l.a = gp451::a64(p[2], p[3]), l.piece = j, l.at = i, l.what = "WRITE_DATA", l.sel = (p[1] >> 8) & 0xfu, l.known = true, l.b64 = len >= 6, l.v = p[4] | (len >= 6 ? static_cast<std::uint64_t>(p[5]) << 32 : 0);
                    ls.push_back(l);
                }
            }
            i += len;
        }
    }
    return ls;
}
// g_mu NOT held (gp451's probe takes the device lock, and a submit holding it may wait for g_mu): each label read by
// the CPU and by gp451's probe job
inline void labels(FILE *f, const std::vector<Lb> &ls, int sl, std::size_t k) {
    gp451::Req q;
    for (const Lb &l : ls) {
        const std::uint64_t pg = l.a & ~0xfffull;
        if (l.a >= 0x10'0000'0000ull && l.a < 0x100'0000'0000ull && std::find(q.pages.begin(), q.pages.end(), pg) == q.pages.end() && q.pages.size() < 8) q.pages.push_back(pg);
    }
    gp451::Res o;
    if (gp451::g_probe && !q.pages.empty()) gp451::g_probe(q, o);
    std::fprintf(f, "=== wi451: %zu label writes in pieces %zu..%zu of slot %d (BC5's copy); GPU views by gp451's probe job: %s%s (ring %d, %.2f ms)\n", ls.size(), k >= 8 ? k - 8 : 0, k, sl,
                 o.done ? "done" : "NOT DONE: ", o.done ? "" : (gp451::g_probe ? o.err.c_str() : "no probe (BC5_0451_GPU_VIEW or ALIAS off)"), o.ring, o.ms);
    if (!o.backing.empty()) std::fputs(o.backing.c_str(), f);
    for (const Lb &l : ls) {
        std::uint64_t c = 0;
        const bool cr = gp451::read_safe(l.a, &c, l.b64 ? 8 : 4);
        std::uint64_t g2 = 0, gm = 0;
        bool gv = false;
        for (std::size_t i = 0; i < q.pages.size() && i < o.l2.size() && i < o.mem.size(); ++i)
            if (o.done && q.pages[i] == (l.a & ~0xfffull) && i < o.page_ok.size() && o.page_ok[i] && o.l2[i].size() == 1024 && o.mem[i].size() == 1024) {
                const std::size_t w = (l.a & 0xfffull) / 4;
                g2 = o.l2[i][w], gm = o.mem[i][w];
                if (l.b64 && w + 1 < 1024) g2 |= static_cast<std::uint64_t>(o.l2[i][w + 1]) << 32, gm |= static_cast<std::uint64_t>(o.mem[i][w + 1]) << 32;
                gv = true;
            }
        std::fprintf(f, "piece %zu +%zu %s (sel %u) to 0x%llx writes %s0x%llx: CPU %s0x%llx", l.piece, l.at, l.what, l.sel, static_cast<unsigned long long>(l.a), l.known ? "" : "(not a constant) ",
                     static_cast<unsigned long long>(l.v), cr ? "" : "(unread) ", static_cast<unsigned long long>(c));
        if (gv) std::fprintf(f, ", GPU L2 0x%llx, GPU memory 0x%llx", static_cast<unsigned long long>(g2), static_cast<unsigned long long>(gm));
        else std::fprintf(f, ", GPU view: none");
        if (l.known) std::fprintf(f, "; landed: CPU %s%s", cr && c == l.v ? "yes" : cr && c > l.v ? "past it" : "NO", gv ? (gm == l.v ? ", GPU memory yes" : gm > l.v ? ", GPU memory past it" : ", GPU memory NO") : "");
        std::fputc('\n', f);
    }
}
"""
sub("struct St { std::size_t lines = 0,", WI + "struct St { std::size_t lines = 0,")

# where: IB1 inside a copied piece
sub("""    std::lock_guard<std::mutex> lk(w::g_mu);
    char n1[256], n2[256];
""", """    std::unique_lock<std::mutex> lk(w::g_mu); // exp 0451 (tag wi451): unlocked around gp451's probe
    char n1[256], n2[256];
""")
sub("""    if (n == 0 && s1 >= 0) std::fprintf(f, "IB1 does not start a kernel IB of slot %d's last job: not walked\\n", s1);
""", """    if (n == 0 && s1 >= 0) { // exp 0451 (tag wi451): IB1 in a copied piece: that piece and the two before it
        const w::Slot &S = w::g_slot[s1];
        const std::uint64_t dw = (ib1 - S.va) / 4;
        std::size_t k = S.pcs.size();
        for (std::size_t i = 0; i < S.pcs.size(); ++i)
            if (dw >= S.pcs[i].off && dw < S.pcs[i].off + w::piece_len(S, i)) k = i;
        if (k == S.pcs.size()) std::fprintf(f, "IB1 in slot %d but in no copied piece of its last job: not walked\\n", s1);
        else {
            for (std::size_t j = k >= 2 ? k - 2 : 0; j <= k; ++j) {
                const std::size_t pn = w::piece_len(S, j);
                std::fprintf(f, "=== copied piece %zu of %zu at slot +0x%llx, %zu dwords (the guest's 0x%llx, %zu dwords, %s)%s\\n", j, S.pcs.size(), static_cast<unsigned long long>(S.pcs[j].off * 4), pn,
                             static_cast<unsigned long long>(reinterpret_cast<std::uint64_t>(S.pcs[j].src)), S.pcs[j].n, S.pcs[j].inplace ? "run in place" : "copied", j == k ? ": CP_IB1's piece" : "");
                w::walk(f, S.va + S.pcs[j].off * 4, pn, 0, st);
            }
            if (w::why_on()) {
                const std::vector<w::Lb> ls = w::labels_of(s1, k);
                lk.unlock();
                w::labels(f, ls, s1, k);
                lk.lock();
            }
        }
    }
""")

# the hook timeline: the ring's owner
sub("""static_cast<unsigned long long>(ev[i].a), ev[i].n);
        }
        std::size_t at_next = 0, before_next = 0, with_next = 0;
""", """static_cast<unsigned long long>(ev[i].a), ev[i].n);
            { // exp 0451 (tag wi451): the ring's owner, the title's last dcb submitter before the hook
                int ot = 0;
                std::uint64_t od = 0, lf = 0, ls = 0;
                for (const Ev &e : ev) if (e.k == 'D' && e.t < r.t_reg) ot = e.tid, od = e.t;
                std::size_t d = 0, fl = 0, vv = 0;
                for (const Ev &e : ev)
                    if (e.tid == ot && e.t >= r.t_reg) {
                        if (e.k == 'D' || e.k == 'A') d++, ls = e.t;
                        if (e.k == 'F') fl++, lf = e.t;
                        if (e.k == 'V') vv++;
                    }
                char nm[32];
                comm(ot, nm, sizeof nm);
                std::fprintf(f, "  the ring's owner (the title's last dcb submitter before registration): tid %d %s, its last dcb %.3f ms before registration; since registration: %zu submits%s",
                             ot, nm, od == 0 ? 0.0 : rel(r.t_reg, od), d, ls == 0 ? "" : " (the last");
                if (ls != 0) std::fprintf(f, " %+.3f ms)", rel(ls, r.t_reg));
                std::fprintf(f, ", %zu EOP flip calls%s", fl, lf == 0 ? "" : " (the last");
                if (lf != 0) std::fprintf(f, " %+.3f ms, %.1f ms ago)", rel(lf, r.t_reg), age(lf));
                std::fprintf(f, ", %zu VideoOutSubmitFlip calls\\n", vv);
            }
        }
        std::size_t at_next = 0, before_next = 0, with_next = 0;
""")

EX = r'''// exp 0451 (tag wi451): the ring owner for the host's sampler: the title's last dcb submitter before the oldest
// unbuilt rc451 hook (else the last dcb submitter); *flip_tid the last EOP flip caller
extern "C" int bc5_wi451_owner(int *flip_tid) {
    namespace w = bc5::direct::wg451;
    namespace rc = bc5::direct::rc451;
    if (flip_tid != nullptr) *flip_tid = 0;
    if (!w::watch_on() || !w::why_on()) return 0;
    std::uint64_t treg = 0;
    bool locked = false;
    for (int i = 0; i < 1000 && !locked; ++i) {
        locked = rc::g_mu.try_lock();
        if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    if (locked) {
        std::lock_guard<std::mutex> lk(rc::g_mu, std::adopt_lock);
        for (const auto &p : rc::g_recs)
            if (!p->done && (treg == 0 || p->t_reg < treg)) treg = p->t_reg;
    }
    int ot = 0;
    for (const w::Ev &e : w::events()) {
        if (e.k == 'D' && (treg == 0 || e.t < treg)) ot = e.tid;
        if (e.k == 'F' && flip_tid != nullptr) *flip_tid = e.tid;
    }
    return ot;
}
extern "C" void bc5_wg451_note(char k, std::uint64_t a, std::uint32_t n) {'''
sub('extern "C" void bc5_wg451_note(char k, std::uint64_t a, std::uint32_t n) {', EX)
open(out, "wb").write(t.encode("utf-8"))
print("wi451b: the walk from a copied piece; the last pieces' labels, CPU and GPU views; the ring's owner")
