# BC5 exp 0451 (tags rb451, rh451, rv451, rq451, wb451): u69's continuation fixes and catchers, backend/direct.cpp
# (after mkwr451b.py).
# usage: python3 -I mkrb451b.py <direct.cpp> <out>
#
# Why (u68a, read offline 2026-12-08): the gfx CP held on a PFP WAIT_REG_MEM >= 0x660 inside continuation #133 (job
# seq 1627). rc451 built #133 130 ms after its registration (up to 264 ms in the run), although its REWIND already had
# VALID at registration: the poller builds about 2.5 ms per record and fell behind. By then the title had reused the
# guest command memory for seq 1629, so #133 carried seq 1629's wait, which compute frame 0x660 meets only after gfx
# seq 1629 runs, queued behind 1627: a cycle BC5 made.
#
# rb451 (BC5_0451_RC_BUILD_AT_REG=1): a record whose REWIND has VALID at its registration is built by the submitting
#   thread right after Device::submit's kernel call (no BC5 lock held then), and so are the nested records that build
#   registers with VALID set. The poller and the submitting thread claim a record under g_mu (rb_claim) before they
#   build it, so a record is built once; rf451 never frees a claimed record. Records without VALID stay the poller's.
#   (rt451's settle delay is not applied to these builds.)
# rh451 (BC5_0451_RC_SNAP_TAIL=1): at registration (under g_mu) the tail's IB chain is collected and each piece is
#   copied; the build then uses that chain and those words (find_rewind, cond_over, the nested VALID reads, the filter
#   input). Nested records still point at the guest's REWIND, so a nested one without VALID reads live memory later.
# rv451 (BC5_0451_RC_RECYCLE=1): the same registration copy; at the build the live chain and words are compared with
#   it. A change logs the record, its age and the first changed packet (registration words and live words).
# rq451 (BC5_0451_RC_BACKLOG=1): once a second (from the poller's round), the builds of that second: how many, how
#   many by the submitting thread, registration-to-build age mean and max, VALID-seen-to-build mean and max; and the
#   records still waiting (how many have VALID set, the oldest's age).
# wb451 (BC5_0451_WG_BASE_WALK=1): wg451's record walks a fully fetched IB1 from its base. CP_IB1_BASE is the fetch
#   point, so an IB1 the CP has fetched to its end was walked from its end ("0 waits"). A slot IB1 is walked from the
#   IB that holds the fetch point (end inclusive); an IB1 in an rc451 pool buffer from the buffer's image (+0x40) to
#   the fetch point.
# Normal and lean alike (one backend archive); all off unless set.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


# --- Rec: the claim and the registration copy
sub("    std::vector<std::uint64_t> ws_ids; // exp 0451 (tag ws451): pm451 mark ids of its pieces, under g_mu\n",
    "    std::vector<std::uint64_t> ws_ids; // exp 0451 (tag ws451): pm451 mark ids of its pieces, under g_mu\n"
    "    bool rb_claim = false, rb_sub = false; // exp 0451 (tag rb451): being built (poller or submitting thread), under g_mu; built by the submitting thread\n"
    "    bool rh_ok = false; std::uint64_t rh_t = 0; ib_chain::Result rh_cr; std::vector<std::uint32_t> rh_w; std::vector<std::size_t> rh_off; // exp 0451 (tags rh451, rv451): the tail at registration\n")

# --- build(): rv451's compare, rh451's copy in place of live guest memory (before the rh_take helper exists in the text)
sub("    const std::size_t np = cr.pieces.size();\n    std::vector<std::size_t> off(np), room(np), rwo(np, ~std::size_t{0});\n",
    "    if (rv_on()) rv_check(rec, cr); // exp 0451 (tag rv451): the live chain against the registration's\n"
    "    const bool rh_use = rh_on() && rec.rh_ok; // exp 0451 (tag rh451): built from the registration's copy\n"
    "    if (rh_use) cr = rec.rh_cr;\n"
    "    auto RD = [&](std::size_t j) -> const std::uint32_t * { return rh_use ? rec.rh_w.data() + rec.rh_off[j] : cr.pieces[j].src; }; // rh451: where piece j's words are read\n"
    "    const std::size_t np = cr.pieces.size();\n    std::vector<std::size_t> off(np), room(np), rwo(np, ~std::size_t{0});\n")
sub("rwo[j] = find_rewind(cr.pieces[j].src, cr.pieces[j].n);", "rwo[j] = find_rewind(RD(j), cr.pieces[j].n); // rh451: RD")
sub("cond_over(cr.pieces[j].src, cr.pieces[j].n, rwo[j])", "cond_over(RD(j), cr.pieces[j].n, rwo[j])")
sub("(reinterpret_cast<const volatile std::uint32_t *>(cr.pieces[j].src)[rwo[j] + 1] & 0x80000000u)",
    "(reinterpret_cast<const volatile std::uint32_t *>(RD(j))[rwo[j] + 1] & 0x80000000u)", 2)
sub("        if (!pi451::read_safe(pc.src, pc.n, live.data())) {\n",
    "        if (rh_use ? (std::memcpy(live.data(), RD(j), pc.n * sizeof(std::uint32_t)), false) : !pi451::read_safe(pc.src, pc.n, live.data())) { // rh451: the copy\n")

# --- the helpers, after rl451's log_on
sub("struct Ev { std::uint64_t rec = 0, t = 0, seq = 0; char what = 0; };\n", r'''// exp 0451 (tags rb451, rh451, rv451, rq451): see mkrb451b.py
inline bool rb_on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_RC_BUILD_AT_REG");
        std::fprintf(stderr, "[bc5] exp 0451 (tag rb451): BC5_0451_RC_BUILD_AT_REG=%d (1: a continuation whose REWIND has VALID at registration is built by the submitting thread right after its submit)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
inline bool rh_on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_RC_SNAP_TAIL");
        std::fprintf(stderr, "[bc5] exp 0451 (tag rh451): BC5_0451_RC_SNAP_TAIL=%d (1: the tail and its IB pieces are copied at registration; the continuation is built from that copy)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
inline bool rv_on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_RC_RECYCLE");
        std::fprintf(stderr, "[bc5] exp 0451 (tag rv451): BC5_0451_RC_RECYCLE=%d (1: at the build, the tail and its pieces are compared with their registration copy; the first changed packet is logged)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
inline bool rq_on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_RC_BACKLOG");
        std::fprintf(stderr, "[bc5] exp 0451 (tag rq451): BC5_0451_RC_BACKLOG=%d (1: once a second, rc451's builds: registration-to-build age, mean and max, and the records still waiting)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
inline thread_local bool t_poller = false;            // rb451: this thread is bc5-rc451
inline thread_local std::vector<std::uint64_t> t_rb;  // rb451: ids this submitting thread registered
inline std::atomic<std::uint64_t> g_rb_built{0}, g_rb_left{0}, g_rh_bad{0}, g_rv_n{0}, g_rv_chg{0};
inline void rh_take(Rec &r) { // rh451/rv451: the tail and its pieces now, at registration; caller holds g_mu
    r.rh_t = pi451::now_ns();
    ib_chain::Result cr;
    if (ib_chain::enabled()) cr = ib_chain::collect(r.rw + 2, r.tail_n, if451::mapped_or_readable(r.opt->mapped), true);
    else cr.pieces.push_back({r.rw + 2, r.tail_n, 0, -1, false});
    if (cr.cycle || cr.chain_cap) cr.pieces.resize(1);
    std::size_t tot = 0;
    for (const auto &pc : cr.pieces) tot += pc.n;
    if (tot > kBufDw) { g_rh_bad++; return; }
    r.rh_w.resize(tot);
    r.rh_off.clear();
    std::size_t at = 0;
    for (const auto &pc : cr.pieces) {
        r.rh_off.push_back(at);
        if (pc.n != 0 && !pi451::read_safe(pc.src, pc.n, r.rh_w.data() + at)) { g_rh_bad++; r.rh_w.clear(); r.rh_off.clear(); return; }
        at += pc.n;
    }
    r.rh_cr = std::move(cr);
    r.rh_ok = true;
}
inline void rv_check(const Rec &rec, const ib_chain::Result &cr) { // rv451: at the build (no g_mu), the live chain against the registration copy
    if (!rec.rh_ok) return;
    const std::uint64_t kn = ++g_rv_n;
    const auto &a = rec.rh_cr.pieces;
    char what[640] = "";
    if (a.size() != cr.pieces.size()) {
        std::snprintf(what, sizeof what, "its chain has %zu pieces now, %zu at registration", cr.pieces.size(), a.size());
    } else {
        for (std::size_t j = 0; j < a.size() && what[0] == 0; ++j) {
            if (a[j].src != cr.pieces[j].src || a[j].n != cr.pieces[j].n) {
                std::snprintf(what, sizeof what, "piece %zu is %p (%zu dwords) now, %p (%zu dwords) at registration", j, static_cast<const void *>(cr.pieces[j].src), cr.pieces[j].n,
                              static_cast<const void *>(a[j].src), a[j].n);
                break;
            }
            const std::size_t n = a[j].n;
            std::vector<std::uint32_t> live(n);
            if (n != 0 && !pi451::read_safe(a[j].src, n, live.data())) {
                std::snprintf(what, sizeof what, "piece %zu at %p (%zu dwords) is unreadable now", j, static_cast<const void *>(a[j].src), n);
                break;
            }
            const std::uint32_t *o = rec.rh_w.data() + rec.rh_off[j];
            std::size_t i = 0;
            while (i < n && o[i] == live[i]) ++i;
            if (i == n) continue;
            std::size_t nchg = 0;
            for (std::size_t q = i; q < n; ++q) nchg += o[q] != live[q] ? 1 : 0;
            std::size_t p = i; // the packet that holds dword i, by the registration's words
            for (std::size_t s = 0; s < n;) {
                const std::uint32_t h = o[s], ty = h >> 30;
                std::size_t len = 1;
                if (ty == 3 || ty == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
                if (i < s + len) { p = s; break; }
                s += len;
            }
            auto W = [n](const std::uint32_t *x, std::size_t q) { return q < n ? x[q] : 0u; };
            std::snprintf(what, sizeof what, "piece %zu (%p, %zu dwords): %zu dwords differ from +%zu; the packet at +%zu was op 0x%02x (%08x %08x %08x %08x %08x), now op 0x%02x (%08x %08x %08x %08x %08x)", j,
                          static_cast<const void *>(a[j].src), n, nchg, i, p, (W(o, p) >> 8) & 0xffu, W(o, p), W(o, p + 1), W(o, p + 2), W(o, p + 3), W(o, p + 4),
                          (W(live.data(), p) >> 8) & 0xffu, W(live.data(), p), W(live.data(), p + 1), W(live.data(), p + 2), W(live.data(), p + 3), W(live.data(), p + 4));
        }
    }
    if (what[0] == 0) return;
    const std::uint64_t k = ++g_rv_chg;
    if (k <= 32 || (k & (k - 1)) == 0)
        std::fprintf(stderr, "[bc5] exp 0451 (tag rv451): continuation #%llu (REWIND at %p, ring %d %s, seq %llu%s, nest %d, slot %d) built %.3f ms after registration: %s (#%llu changed of %llu checked)\n",
                     static_cast<unsigned long long>(rec.id), static_cast<const void *>(rec.rw), rec.ring, rec.comp ? "compute" : "gfx", static_cast<unsigned long long>(rec.seq),
                     rec.seq_set ? "" : " (not set)", rec.nest, rec.slot, static_cast<double>(pi451::now_ns() - rec.rh_t) / 1e6, what, static_cast<unsigned long long>(k),
                     static_cast<unsigned long long>(kn));
}
struct Rq { std::uint64_t t0 = 0, n = 0, sub = 0, sum = 0, mx = 0, mx_id = 0, vsum = 0, vmx = 0; };
inline Rq g_rq; // rq451: under g_mu
inline void rq_note(const Rec &p) { // rq451: at a build; caller holds g_mu
    if (!rq_on()) return;
    const std::uint64_t age = p.t_built - p.t_reg, va = p.t_built - p.t_valid;
    g_rq.n++, g_rq.sub += p.rb_sub ? 1 : 0, g_rq.sum += age, g_rq.vsum += va;
    if (age > g_rq.mx) g_rq.mx = age, g_rq.mx_id = p.id;
    if (va > g_rq.vmx) g_rq.vmx = va;
}
inline void rq_tick() { // rq451: from the poller's round, once a second; caller holds g_mu
    if (!rq_on()) return;
    const std::uint64_t now = pi451::now_ns();
    if (g_rq.t0 == 0) { g_rq.t0 = now; return; }
    if (now - g_rq.t0 < 1'000'000'000ull) return;
    std::size_t wait = 0, wv = 0;
    std::uint64_t old = 0, old_id = 0;
    for (const auto &q : g_recs) {
        if (q->done || q->stuck) continue;
        wait++;
        std::uint32_t v = 0;
        if (pi451::read_safe(q->rw + 1, 1, &v) && (v & 0x80000000u) != 0) wv++;
        if (now - q->t_reg > old) old = now - q->t_reg, old_id = q->id;
    }
    const double nn = g_rq.n != 0 ? static_cast<double>(g_rq.n) : 1.0;
    std::fprintf(stderr, "[bc5] exp 0451 (tag rq451): %.2f s: %llu built (%llu by the submitting thread); registration to build mean %.3f ms, max %.3f ms (#%llu); VALID seen to built mean %.3f ms, max %.3f ms; waiting now %zu (%zu with VALID), the oldest #%llu %.1f ms; rb451 %llu built, %llu left to the poller\n",
                 static_cast<double>(now - g_rq.t0) / 1e9, static_cast<unsigned long long>(g_rq.n), static_cast<unsigned long long>(g_rq.sub), static_cast<double>(g_rq.sum) / nn / 1e6,
                 static_cast<double>(g_rq.mx) / 1e6, static_cast<unsigned long long>(g_rq.mx_id), static_cast<double>(g_rq.vsum) / nn / 1e6, static_cast<double>(g_rq.vmx) / 1e6, wait, wv,
                 static_cast<unsigned long long>(old_id), static_cast<double>(old) / 1e6, static_cast<unsigned long long>(g_rb_built.load()), static_cast<unsigned long long>(g_rb_left.load()));
    g_rq = Rq{};
    g_rq.t0 = now;
}
struct Ev { std::uint64_t rec = 0, t = 0, seq = 0; char what = 0; };
''')

# --- add(): the registration copy and rb451's list
sub("    Rec *p = r.get();\n",
    "    Rec *p = r.get();\n"
    "    if (rh_on() || rv_on()) rh_take(*p); // exp 0451 (tags rh451, rv451)\n"
    "    if (rb_on() && !t_poller) t_rb.push_back(p->id); // exp 0451 (tag rb451)\n")

# --- the poller: claims, rq451's tick, the build moved to build_one
sub("    pthread_setname_np(pthread_self(), \"bc5-rc451\");\n",
    "    pthread_setname_np(pthread_self(), \"bc5-rc451\");\n    t_poller = true; // exp 0451 (tag rb451)\n")
sub("if ((*it)->finished && !(*it)->done) {", "if ((*it)->finished && !(*it)->done && !(*it)->rb_claim) { // rb451: not while a thread builds it")
sub("            bool pending = false;\n", "            rq_tick(); // exp 0451 (tag rq451)\n            bool pending = false;\n")
sub("pending = pending || (!p->done && !p->stuck);", "pending = pending || (!p->done && !p->stuck && !p->rb_claim);")
sub("                if (p->done || p->stuck) continue;\n", "                if (p->done || p->stuck || p->rb_claim) continue; // rb451: claimed by a submitting thread\n")
sub("                    due.push_back(p.get());\n", "                    p->rb_claim = true; // exp 0451 (tag rb451): this round builds it\n                    due.push_back(p.get());\n")

start = "        for (Rec *p : due) { // records are erased only when done, so p stays valid while not done\n"
end = "        if (due.empty()) {\n"
assert t.count(start) == 1 and t.count(end) == 1
i0 = t.index(start)
i1 = t.index(end, i0)
body = t[i0 + len(start):i1]
assert body.endswith("        }\n")
body = body[:-len("        }\n")]
lines = []
for ln in body.splitlines(True):
    assert ln.startswith("        ") or ln.strip() == "", ln
    lines.append(ln[8:] if ln.startswith("        ") else ln)
fn = "".join(lines)
old_retry = "if (!ok && bw451::t_retry) { bw451::t_retry = false; continue; } // exp 0451 (tag bw451): due again next round"
assert fn.count(old_retry) == 1
fn = fn.replace(old_retry, "if (!ok && bw451::t_retry) { bw451::t_retry = false; p->rb_claim = false; g_cv.notify_all(); return; } // exp 0451 (tag bw451): due again next round")
assert fn.count("if (!ok) { p->stuck = true; continue; }") == 1
fn = fn.replace("if (!ok) { p->stuck = true; continue; }", "if (!ok) { p->stuck = true; return; }")
assert "continue;" not in fn, "a continue left in the build body"
assert fn.count("    lat_report();\n") == 1
fn = fn.replace("    lat_report();\n", "    lat_report();\n    rq_note(*p); // exp 0451 (tag rq451)\n")
t = t[:i0] + "        for (Rec *p : due) build_one(p); // records are erased only when done, so p stays valid while not done (exp 0451, tag rb451: claimed)\n" + t[i1:]
sub("inline void poller() {\n",
    "inline void build_one(Rec *p) { // exp 0451 (tag rb451): the poller's build of a claimed record; also the submitting thread's\n" + fn + "}\ninline void poller() {\n")

# --- rb451's drain, and its call after the submit
sub("inline const char *ph_name(int p) {\n", r'''inline void rb_drain() { // exp 0451 (tag rb451): after the submit, no BC5 lock held: build this thread's records with VALID, and the nested ones those builds register
    if (!rb_on() || t_rb.empty()) return;
    std::vector<std::uint64_t> ids;
    ids.swap(t_rb);
    for (std::size_t i = 0; i < ids.size(); ++i) {
        Rec *p = nullptr;
        {
            std::lock_guard<Mu451> lk(g_mu);
            for (auto &q : g_recs)
                if (q->id == ids[i]) {
                    std::uint32_t v = 0;
                    if (!q->done && !q->stuck && !q->rb_claim && !q->finished && pi451::read_safe(q->rw + 1, 1, &v) && (v & 0x80000000u) != 0) q->rb_claim = true, q->rb_sub = true, p = q.get();
                    break;
                }
        }
        if (p == nullptr) { g_rb_left++; continue; }
        build_one(p);
        g_rb_built++;
        if (!t_rb.empty()) { ids.insert(ids.end(), t_rb.begin(), t_rb.end()); t_rb.clear(); } // the nested records this build registered
    }
}
inline const char *ph_name(int p) {
''')
sub("    return submit_impl(ib, opt, timeout_ns, with_gds, ring, nullptr);\n",
    "    SubmitResult r = submit_impl(ib, opt, timeout_ns, with_gds, ring, nullptr);\n    rc451::rb_drain(); // exp 0451 (tag rb451)\n    return r;\n")
sub("    return submit_impl(ib, opt, timeout_ns, with_gds, ring, &before_call);\n",
    "    SubmitResult r = submit_impl(ib, opt, timeout_ns, with_gds, ring, &before_call);\n    rc451::rb_drain(); // exp 0451 (tag rb451)\n    return r;\n")

# --- wb451: wg451's walk of a fetched IB1 from its base
sub("""    if (s1 >= 0)
        for (const auto &[va, dw] : w::g_slot[s1].ibs) if (va == ib1) n = dw;
""", """    if (s1 >= 0)
        for (const auto &[va, dw] : w::g_slot[s1].ibs) if (va == ib1) n = dw;
    static const bool wb = [] { // exp 0451 (tag wb451): see mkrb451b.py
        const bool v = bc5::direct::pi451::env1("BC5_0451_WG_BASE_WALK");
        std::fprintf(stderr, "[bc5] exp 0451 (tag wb451): BC5_0451_WG_BASE_WALK=%d (1: wg451 walks a fetched IB1 from its base; CP_IB1_BASE is the fetch point)\\n", v ? 1 : 0);
        return v;
    }();
    std::uint64_t wb_base = 0;
    if (wb && n == 0 && s1 >= 0)
        for (const auto &[va, dw] : w::g_slot[s1].ibs)
            if (ib1 > va && ib1 <= va + static_cast<std::uint64_t>(dw) * 4) n = dw, wb_base = va;
    if (wb && n == 0 && b1 >= 0) { // in an rc451 pool buffer: its image from the start to the fetch point
        namespace rc = bc5::direct::rc451;
        const std::uint64_t img = rc::kPoolVa + static_cast<std::uint64_t>(b1) * rc::kBufDw * 4 + rc::kD * 4;
        if (ib1 > img && ib1 - img <= static_cast<std::uint64_t>(rc::kBufDw) * 4) n = static_cast<std::size_t>((ib1 - img) / 4), wb_base = img;
    }
    if (wb_base != 0)
        std::fprintf(f, "=== wb451: CP_IB1_BASE 0x%llx is the fetch point; walked from 0x%llx, %zu dwords\\n", static_cast<unsigned long long>(ib1), static_cast<unsigned long long>(wb_base), n);
""")
sub("            if (dw >= S.pcs[i].off && dw < S.pcs[i].off + w::piece_len(S, i)) k = i;\n",
    "            if (dw >= S.pcs[i].off && (dw < S.pcs[i].off + w::piece_len(S, i) || (wb && k == S.pcs.size() && dw == S.pcs[i].off + w::piece_len(S, i)))) k = i; // wb451: a piece's end too\n")
sub("        w::walk(f, ib1, n, 0, st);\n", "        w::walk(f, wb_base != 0 ? wb_base : ib1, n, 0, st); // wb451: from its base\n")

open(out, "wb").write(t.encode("utf-8"))
print("rb451b: continuations built by the submitting thread when VALID is set at registration (BC5_0451_RC_BUILD_AT_REG), built from a registration copy (BC5_0451_RC_SNAP_TAIL), compared with it (BC5_0451_RC_RECYCLE), the build backlog per second (BC5_0451_RC_BACKLOG); wg451 walks a fetched IB1 from its base (BC5_0451_WG_BASE_WALK)")
