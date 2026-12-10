# BC5 exp 0451 (tags wr451, kr451, kc451): u68's catchers, backend/direct.cpp (after mkfb451b.py).
# usage: python3 -I mkwr451b.py <direct.cpp> <out>
#
# Why (u67a, 2026-12-08 10:48): COPY_OFF_GFX removed the flip-label cycle, but the run still stopped at about 93 s.
# The kernel timed out comp_1.1.0. Its devcoredump stands at the job's first packet wait, WAIT_REG_MEM >= 0x65f on
# 0x1004278d20, whose writer never ran. BC5's own 2-s job timeout did not fire, so no wg451/gp451/cr451 record was
# taken, and nothing names that writer.
#
# wr451 (BC5_0451_WRITERS=1; needs gp451's ledger, BC5_0451_LEDGER=1, and pm451's marks for the mark states):
#   - each writer in gp451's ledger (the last 8 RELEASE_MEM / WRITE_DATA / COPY_DATA / ATOMIC_MEM writers of each
#     address in BC5's copies, job roots and pieces at submit) now carries its piece's pm451 mark id;
#   - rc451 continuation images are added to the ledger at their build (writes and memory waits), with their marks;
#   - at submit, each memory WAIT_REG_MEM address is logged once, at its first wait: the job, ring, seq and piece,
#     with how many kept writers it has on its own ring and on others. The first writer of an address after its
#     first wait is logged once too;
#   - gp451 keeps a finished job's waits until its slot is reused, so a fence that the kernel's reset signalled
#     still leaves the wait to report;
#   - at a stop (BC5's job timeout, or kr451/kc451 below), for each wait of the last 60 s that is unmet now (job
#     roots and continuations), print:
#       - its newest writers (up to 8): value and whether it meets the wait;
#       - whether each writer's job was submitted (its kernel seq) and its fence state;
#       - whether its piece's mark ran, and where the CP of the writer's ring stands by pm451 marks (the newest mark
#         run, and how many marks given out after it have not run);
#     then name the write that would meet the wait, or say that no job BC5 has seen holds one.
# kr451 (BC5_0451_KERNEL_RECORD=1): a thread follows the kernel log (journalctl -k -f; the user can read it). Any of
#   the following takes BC5's full stop record once:
#     - an amdgpu ring timeout, a ring reset, a GPU reset or a page fault;
#     - also BC5's own job timeout, through the same functions.
#   The record: cn451, lt451, vw451/vc451 (gp451's GPU view), pm451 with cr451, ml451, wr451, and wg451's walk
#   (wh451's fire, with the host's walk and pc451).
# kc451 (BC5_0451_COMP_WATCH=1): wh451's watcher (BC5_0451_ME_WATCH=1) also watches compute jobs. One that has been
#   5 s in flight without its fence takes the same full record. This comes before the kernel's 10-s ring timeout,
#   while the CP still stands where it held. (Gfx stays at 2.5 s and keeps wg451's walk alone.)
# Normal and lean alike (one backend archive); all off unless set.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


sub("#include <sys/uio.h> // exp 0451 (tag lp451)\n", "#include <spawn.h> // exp 0451 (tag kr451)\n#include <tuple> // exp 0451 (tag wr451)\n#include <sys/uio.h> // exp 0451 (tag lp451)\n")

# gp451: a writer's mark and continuation
sub("    bool changed = false, known = false, inplace = false; // known: the guest's words were compared\n",
    "    bool changed = false, known = false, inplace = false; // known: the guest's words were compared\n"
    "    std::uint64_t mark = 0, cont = 0; // exp 0451 (tag wr451): its piece's pm451 mark id (0 none); the rc451 continuation it is in (0: the job's own copy)\n")

sub("inline thread_local Pend t_pend;\n", r'''inline thread_local Pend t_pend;
// exp 0451 (tag wr451): see mkwr451b.py
inline bool wr451_on() {
    static const bool b = said("wr451", env1("BC5_0451_WRITERS"),
                               "BC5_0451_WRITERS=1 (each memory WAIT_REG_MEM address logged once at its first wait, with its job, ring and piece and the writers kept; at a stop each unmet wait with its newest writers, their submit, fence and mark state, and where each writer's ring stands by pm451 marks)");
    return b;
}
inline thread_local std::vector<std::uint64_t> t_kmark; // this submit's piece -> its pm451 mark id (0: none)
inline std::unordered_set<std::uint64_t> g_wseen, g_wfirst; // addresses waited on; addresses whose first writer after the first wait was logged; under g_mu
inline std::uint64_t g_wlines = 0;                          // under g_mu
struct Cw { Wt x; std::uint64_t cont = 0, seq = 0, t_ns = 0, mark = 0; int ring = 0; std::uint32_t piece = 0; }; // a wait in an rc451 continuation
inline Cw g_cw[1024];                                       // under g_mu
inline std::uint64_t g_cw_n = 0;                            // under g_mu
inline const char *wr_op(std::uint8_t op) { return op == 0x49 ? "RELEASE_MEM" : op == 0x37 ? "WRITE_DATA" : op == 0x40 ? "COPY_DATA" : op == 0x1e ? "ATOMIC_MEM" : "?"; }
inline void wr_line(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
inline void wr_line(const char *fmt, ...) { // under g_mu
    if (g_wlines++ >= 8000) return;
    char b[700];
    va_list ap;
    va_start(ap, fmt);
    std::vsnprintf(b, sizeof b, fmt, ap);
    va_end(ap);
    std::fprintf(stderr, "[bc5] exp 0451 (tag wr451): %s\n", b);
}
inline std::string wr_ring(int r) { return r < 0 ? std::string("gfx") : "compute " + std::to_string(r); }
inline std::string wr_w(const W &w) { // one writer, at submit
    char b[300];
    if (w.cont != 0)
        std::snprintf(b, sizeof b, "%s value 0x%llx, continuation #%llu on %s, piece %u +%u, mark %llu", wr_op(w.op), static_cast<unsigned long long>(w.value),
                      static_cast<unsigned long long>(w.cont), wr_ring(w.ring).c_str(), w.piece, w.dw, static_cast<unsigned long long>(w.mark));
    else
        std::snprintf(b, sizeof b, "%s value 0x%llx, job gp #%llu on %s, piece %u +%u%s, mark %llu", wr_op(w.op), static_cast<unsigned long long>(w.value), static_cast<unsigned long long>(w.job),
                      wr_ring(w.ring).c_str(), w.piece, w.dw, w.inplace ? " (in place)" : "", static_cast<unsigned long long>(w.mark));
    return b;
}
inline void wr_first_wait(const Wt &x, const char *who, int ring, std::uint64_t seq); // under g_mu, after g_led
''')

sub("            w.job = job, w.t_ns = t, w.ring = ring, w.slot = slot, w.piece = k, w.dw = static_cast<std::uint32_t>(i), w.op = static_cast<std::uint8_t>(op), w.inplace = inplace;\n",
    "            w.job = job, w.t_ns = t, w.ring = ring, w.slot = slot, w.piece = k, w.dw = static_cast<std::uint32_t>(i), w.op = static_cast<std::uint8_t>(op), w.inplace = inplace;\n"
    "            if (k < t_kmark.size()) w.mark = t_kmark[k]; // exp 0451 (tag wr451)\n")

sub("    Pend p;\n    std::swap(p, t_pend);\n", "    Pend p;\n    std::swap(p, t_pend);\n    t_kmark.clear(); // exp 0451 (tag wr451)\n")

sub("            h.w[h.n % 8] = w;\n            h.n++;\n",
    "            h.w[h.n % 8] = w;\n            h.n++;\n"
    "            if (wr451_on() && g_wseen.count(a) != 0 && g_wfirst.size() < (1u << 16) && g_wfirst.insert(a).second) // exp 0451 (tag wr451)\n"
    "                wr_line(\"0x%llx: its first writer after its first wait: %s\", static_cast<unsigned long long>(a), wr_w(w).c_str());\n")

sub("            page(x.addr, 1);\n",
    "            page(x.addr, 1);\n"
    "            if (wr451_on()) { // exp 0451 (tag wr451)\n"
    "                char who[96];\n"
    "                std::snprintf(who, sizeof who, \"job gp #%llu\", static_cast<unsigned long long>(p.id));\n"
    "                wr_first_wait(x, who, ring, seq);\n"
    "            }\n")

sub("    if (slot < g_slots.size() && g_slots[slot].live && g_slots[slot].seq == seq) g_slots[slot].live = false, g_slots[slot].waits.clear(), g_slots[slot].refs.clear();\n",
    "    if (slot < g_slots.size() && g_slots[slot].live && g_slots[slot].seq == seq) {\n"
    "        g_slots[slot].live = false, g_slots[slot].refs.clear();\n"
    "        if (!wr451_on()) g_slots[slot].waits.clear(); // exp 0451 (tag wr451): kept until the slot is reused (a reset signals the hung fence)\n"
    "    }\n")

# the first-wait line and the continuation scan, after at_finish (g_led and g_seen are above)
sub("// gp451/al451: the probe, made by Device::Impl (it needs the device, its context and its mappings)\n", r'''inline void wr_first_wait(const Wt &x, const char *who, int ring, std::uint64_t seq) { // exp 0451 (tag wr451), under g_mu
    if (g_wseen.size() >= (1u << 16) || !g_wseen.insert(x.addr).second) return;
    std::size_t same = 0, other = 0;
    std::string nw = "none";
    auto it = g_led.find(x.addr);
    if (it != g_led.end() && it->second.n != 0) {
        const Hist &h = it->second;
        for (std::uint32_t k = 0; k < std::min<std::uint32_t>(h.n, 8); ++k) (h.w[k].ring == ring ? same : other)++;
        nw = wr_w(h.w[(h.n - 1) % 8]);
    }
    wr_line("first wait on 0x%llx: fn %u ref 0x%llx mask 0x%llx%s; %s on %s, seq %llu, piece %u +%u; writers kept: %zu on its ring, %zu on others; the newest: %s", static_cast<unsigned long long>(x.addr), x.fn,
            static_cast<unsigned long long>(x.ref), static_cast<unsigned long long>(x.mask), x.b64 ? " (64-bit)" : "", who, wr_ring(ring).c_str(), static_cast<unsigned long long>(seq), x.piece, x.dw, same,
            other, nw.c_str());
}
inline void wr_cont(const std::uint32_t *d, std::size_t n, std::uint64_t cont, std::uint64_t mark, int ring, std::uint32_t piece, std::uint64_t seq) { // exp 0451 (tag wr451): an rc451 continuation's piece at its build
    std::vector<std::pair<std::uint64_t, W>> ws;
    std::vector<Wt> wt;
    const std::uint64_t t = now_ns();
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = d[i];
        const std::size_t len = plen(h);
        if (i + len > n) break;
        if ((h >> 30) == 3) {
            const std::uint32_t op = (h >> 8) & 0xffu;
            const std::uint32_t *p = d + i;
            W w;
            w.t_ns = t, w.ring = ring, w.piece = piece, w.dw = static_cast<std::uint32_t>(i), w.op = static_cast<std::uint8_t>(op), w.mark = mark, w.cont = cont;
            std::uint64_t dst = 0;
            if (op == 0x3c && len >= 7 && ((p[1] >> 4) & 1u) != 0) {
                Wt x;
                x.addr = a64(p[2], p[3]), x.fn = p[1] & 7u, x.ref = p[4], x.mask = p[5], x.piece = piece, x.dw = static_cast<std::uint32_t>(i);
                wt.push_back(x);
            } else if (op == 0x49 && len >= 7) {
                const std::uint32_t ds = p[2] >> 29;
                if (ds >= 1 && ds <= 3) dst = a64(p[3], p[4]), w.ctl = p[2], w.value = ds == 1 ? p[5] : p[5] | static_cast<std::uint64_t>(p[6]) << 32;
            } else if (op == 0x37 && (len == 5 || len == 6)) {
                const std::uint32_t sel = (p[1] >> 8) & 0xfu;
                if (sel == 1 || sel == 2 || sel == 5) dst = a64(p[2], p[3]), w.ctl = p[1], w.value = len == 6 ? p[4] | static_cast<std::uint64_t>(p[5]) << 32 : p[4];
            }
            if (dst != 0) ws.emplace_back(dst, w);
        }
        i += len;
    }
    if (ws.empty() && wt.empty()) return;
    std::lock_guard<std::mutex> lk(g_mu);
    for (auto &[a, w] : ws) {
        auto it = g_led.find(a);
        if (it == g_led.end()) {
            if (g_led.size() >= (1u << 17)) { g_led_skip++; continue; }
            it = g_led.emplace(a, Hist {}).first;
        }
        Hist &hh = it->second;
        hh.w[hh.n % 8] = w;
        hh.n++;
        if (g_wseen.count(a) != 0 && g_wfirst.size() < (1u << 16) && g_wfirst.insert(a).second)
            wr_line("0x%llx: its first writer after its first wait: %s", static_cast<unsigned long long>(a), wr_w(w).c_str());
    }
    for (const Wt &x : wt) {
        Cw &c = g_cw[g_cw_n++ % 1024];
        c.x = x, c.cont = cont, c.seq = seq, c.t_ns = t, c.mark = mark, c.ring = ring, c.piece = piece;
        char who[96];
        std::snprintf(who, sizeof who, "continuation #%llu", static_cast<unsigned long long>(cont));
        wr_first_wait(x, who, ring, seq);
    }
}
// gp451/al451: the probe, made by Device::Impl (it needs the device, its context and its mappings)
''')

# continuation pieces into the ledger, beside their marks
sub("                pm451::emit(img.data() + (off[j] - kD - pm451::kGap), ws_id, rec.comp);\n",
    "                pm451::emit(img.data() + (off[j] - kD - pm451::kGap), ws_id, rec.comp);\n"
    "                if (gp451::wr451_on()) // exp 0451 (tag wr451)\n"
    "                    gp451::wr_cont(img.data() + (off[j] - kD), room[j], rec.id, ws_id, rec.comp ? rec.ring : -1, static_cast<std::uint32_t>(j), rec.seq_set ? rec.seq : 0);\n")

# the submit: each copied piece's mark id for the ledger; the kernel-log thread
sub("    if (pm_mark) { // exp 0451 (tag pm451): each copied piece's mark, in its gap\n",
    "    gp451::t_kmark.clear(); // exp 0451 (tag wr451)\n"
    "    kr451::start();         // exp 0451 (tag kr451)\n"
    "    if (pm_mark) { // exp 0451 (tag pm451): each copied piece's mark, in its gap\n")
sub("            pm451::t_ids.push_back(id);\n",
    "            pm451::t_ids.push_back(id);\n"
    "            if (gp451::wr451_on()) { // exp 0451 (tag wr451)\n"
    "                if (gp451::t_kmark.size() < pieces.size()) gp451::t_kmark.resize(pieces.size(), 0);\n"
    "                gp451::t_kmark[k] = id;\n"
    "            }\n")

# kc451: wh451's watcher also watches compute jobs
sub("// exp 0451 (tag wg451): u29f, see mkwg451b.py\n",
    "namespace kr451 { inline bool comp_on(); inline void record(const char *why); inline void start(); } // exp 0451 (tags kr451, kc451): defined before Device::finish\n"
    "// exp 0451 (tag wg451): u29f, see mkwg451b.py\n")
sub("        struct C { int slot; amdgpu_cs_fence fe; std::uint64_t t, seq, gp; };\n", "        struct C { int slot; amdgpu_cs_fence fe; std::uint64_t t, seq, gp; bool comp; };\n")
sub("                if (s.sent && !s.passed && !s.comp && s.fence.context != nullptr) cs.push_back({k, s.fence, s.t_ns, s.seq, s.gp});\n",
    "                if (s.sent && !s.passed && (!s.comp || kr451::comp_on()) && s.fence.context != nullptr) cs.push_back({k, s.fence, s.t_ns, s.seq, s.gp, s.comp}); // exp 0451 (tag kc451): compute too\n")
sub("            } else if (rc == 0 && now - c.t >= 2'500'000'000ull) {\n",
    "            } else if (rc == 0 && now - c.t >= (c.comp ? 5'000'000'000ull : 2'500'000'000ull)) { // exp 0451 (tag kc451): compute at 5 s\n")
sub("                std::snprintf(why, sizeof why, \"the watcher: gfx job gp #%llu (slot %d, seq %llu) %.2f s in flight without its fence\", static_cast<unsigned long long>(c.gp), c.slot,\n",
    "                std::snprintf(why, sizeof why, \"the watcher: %s job gp #%llu (slot %d, seq %llu) %.2f s in flight without its fence\", c.comp ? \"compute\" : \"gfx\", static_cast<unsigned long long>(c.gp), c.slot,\n")
sub("                fire(why);\n                return;\n",
    "                if (c.comp) kr451::record(why); // exp 0451 (tag kc451): the full record\n"
    "                else fire(why);\n"
    "                return;\n")

# BC5's own timeout also reports wr451
sub("    if (r.timed_out && pm451::on()) pm451::at_timeout(seq_no); // exp 0451 (tag pm451)\n",
    "    if (r.timed_out && pm451::on()) pm451::at_timeout(seq_no); // exp 0451 (tag pm451)\n"
    "    if (r.timed_out) wr451::report(\"a job timeout in Device::finish\"); // exp 0451 (tag wr451)\n")

# the report and the record, before Device::finish
sub("SubmitResult Device::finish(std::uint64_t seq_no, std::uint32_t slot, std::uint64_t timeout_ns) {\n", r'''namespace { // exp 0451 (tags wr451, kr451): the unnamed namespace of their declarations before wg451
namespace wr451 { // exp 0451 (tag wr451): the stop report, see mkwr451b.py
struct Cp { std::uint64_t ran_id = 0, ran_t = 0, last_id = 0, after = 0; pm451::M ran {}, last {}; };
inline std::map<int, Cp> cps(std::uint64_t &tmax) { // each ring's CP by pm451 marks (gfx -1)
    std::map<int, Cp> o;
    tmax = 0;
    if (!pm451::ready()) return o;
    std::vector<pm451::M> ms;
    {
        std::lock_guard<std::mutex> lk(pm451::g_mu);
        const std::uint64_t last = pm451::g_next - 1, first = last >= pm451::kN ? last - pm451::kN + 1 : 1;
        for (std::uint64_t id = first; id <= last; ++id)
            if (pm451::g_m[id % pm451::kN].id == id) ms.push_back(pm451::g_m[id % pm451::kN]);
    }
    for (const pm451::M &m : ms) {
        Cp &c = o[m.comp ? m.ring : -1];
        if (m.id > c.last_id) c.last_id = m.id, c.last = m;
        const std::uint64_t t = pm451::ts(m.id);
        if (t != 0 && t > c.ran_t) c.ran_t = t, c.ran_id = m.id, c.ran = m;
        tmax = std::max(tmax, t);
    }
    for (const pm451::M &m : ms) {
        Cp &c = o[m.comp ? m.ring : -1];
        if (m.id > c.ran_id) c.after++;
    }
    return o;
}
inline std::string mdesc(const pm451::M &m) {
    char b[200];
    std::snprintf(b, sizeof b, "mark %llu: %s %llu piece %u (guest %p, %u dw, job seq %llu)", static_cast<unsigned long long>(m.id), m.cont != 0 ? "continuation" : "job",
                  static_cast<unsigned long long>(m.cont != 0 ? m.cont : m.jid), m.piece, static_cast<const void *>(m.src), m.n, static_cast<unsigned long long>(m.seq));
    return b;
}
inline const char *mstate(std::uint64_t id) {
    if (id == 0) return "no mark (the job's root or an in-place piece)";
    if (!pm451::ready()) return "no marks";
    {
        std::lock_guard<std::mutex> lk(pm451::g_mu);
        if (pm451::g_m[id % pm451::kN].id != id) return "its mark recycled";
    }
    return pm451::ts(id) != 0 ? "its mark ran" : "its mark NOT run";
}
inline const char *fstate(int ring, std::uint64_t seq) { // the kernel fence of (ring, seq), by wg451's slots
    if (seq == 0) return "no kernel seq";
    amdgpu_cs_fence fe {};
    bool have = false;
    {
        std::lock_guard<std::mutex> lk(wg451::g_mu);
        for (const auto &[k, s] : wg451::g_slot)
            if (s.sent && s.seq == seq && s.comp == (ring >= 0) && (ring < 0 || s.ring == ring) && s.fence.context != nullptr) fe = s.fence, have = true;
    }
    if (!have) return "fence not kept (slot reused)";
    std::uint32_t expired = 0;
    const int rc = amdgpu_cs_query_fence_status(&fe, 0, 0, &expired);
    return rc != 0 ? "fence query failed" : expired != 0 ? "fence passed" : "fence IN FLIGHT";
}
inline void report(const char *why) {
    if (!gp451::wr451_on()) return;
    static std::atomic<bool> once {false};
    if (once.exchange(true)) return;
    namespace g = gp451;
    struct Wq { g::Wt x; std::uint64_t job = 0, seq = 0, t_ns = 0, cont = 0; int ring = 0; bool live = false; };
    std::vector<Wq> ws;
    std::unordered_map<std::uint64_t, g::Hist> led;
    std::vector<g::Seen> seen(4096);
    bool locked = false;
    for (int i = 0; i < 2000 && !locked; ++i) {
        locked = g::g_mu.try_lock();
        if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    if (!locked) { std::fprintf(stderr, "[bc5] exp 0451 (tag wr451): %s: the ledger's lock stayed busy for 2 s: no report\n", why); return; }
    {
        std::lock_guard<std::mutex> lk(g::g_mu, std::adopt_lock);
        for (const g::Job &j : g::g_slots)
            for (const g::Wt &x : j.waits) ws.push_back({x, j.id, j.seq, j.t_ns, 0, j.ring, j.live});
        for (std::uint64_t k = g::g_cw_n, m = 0; k > 0 && m < 1024; --k, ++m) {
            const g::Cw &c = g::g_cw[(k - 1) % 1024];
            ws.push_back({c.x, 0, c.seq, c.t_ns, c.cont, c.ring, true});
        }
        for (const Wq &w : ws) {
            auto it = g::g_led.find(w.x.addr);
            if (it != g::g_led.end()) led.emplace(it->first, it->second);
        }
        std::copy(g::g_seen, g::g_seen + 4096, seen.begin());
    }
    const std::uint64_t now = g::now_ns();
    std::uint64_t tmax = 0;
    const std::map<int, Cp> cp = cps(tmax);
    std::fprintf(stderr, "[bc5] exp 0451 (tag wr451): %s: %zu waits kept (job roots and continuations); where each ring's CP stands by pm451 marks (GPU clock ticks before the newest mark run on any ring):\n", why, ws.size());
    for (const auto &[r, c] : cp)
        std::fprintf(stderr, "[bc5] exp 0451 (tag wr451):   %s: the newest mark run: %s (%llu ticks before); %llu marks given out after it NOT run; the newest given out: %s\n", g::wr_ring(r).c_str(),
                     c.ran_id == 0 ? "none" : mdesc(c.ran).c_str(), static_cast<unsigned long long>(c.ran_id == 0 ? 0 : tmax - c.ran_t), static_cast<unsigned long long>(c.after),
                     c.last_id == 0 ? "none" : mdesc(c.last).c_str());
    std::set<std::tuple<std::uint64_t, std::uint64_t, std::uint32_t, int>> done;
    std::size_t nu = 0, nm = 0, nold = 0, npass = 0;
    std::stable_sort(ws.begin(), ws.end(), [](const Wq &a, const Wq &b) { return (a.ring >= 0) > (b.ring >= 0); }); // u68a: compute waiters first
    for (const Wq &w : ws) {
        if (w.t_ns == 0 || now - w.t_ns > 60'000'000'000ull) { nold++; continue; }
        std::uint64_t v = 0;
        const bool ok = g::read_safe(w.x.addr, &v, w.x.b64 ? 8 : 4);
        if (ok && g::met(w.x, v)) { nm++; continue; }
        if (std::strcmp(fstate(w.ring, w.seq), "fence passed") == 0) { npass++; continue; } // u68a: a finished job's old frame-counter waits are not the stop
        if (!done.insert({w.x.addr, w.x.ref, w.x.fn, w.ring}).second) continue;
        if (nu++ >= 64) continue;
        char who[96];
        if (w.cont != 0) std::snprintf(who, sizeof who, "continuation #%llu", static_cast<unsigned long long>(w.cont));
        else std::snprintf(who, sizeof who, "job gp #%llu", static_cast<unsigned long long>(w.job));
        std::fprintf(stderr, "[bc5] exp 0451 (tag wr451): UNMET: %s on %s (seq %llu, %s, %s, submitted %.1f s ago) piece %u +%u: WAIT_REG_MEM 0x%llx fn %u ref 0x%llx mask 0x%llx, now %s0x%llx\n", who,
                     g::wr_ring(w.ring).c_str(), static_cast<unsigned long long>(w.seq), w.live ? "live" : "finished as BC5 saw it", fstate(w.ring, w.seq), static_cast<double>(now - w.t_ns) / 1e9,
                     w.x.piece, w.x.dw, static_cast<unsigned long long>(w.x.addr), w.x.fn, static_cast<unsigned long long>(w.x.ref), static_cast<unsigned long long>(w.x.mask), ok ? "" : "(unreadable) ",
                     static_cast<unsigned long long>(v));
        auto it = led.find(w.x.addr);
        if (it == led.end() || it->second.n == 0) {
            std::fprintf(stderr, "[bc5] exp 0451 (tag wr451):   => no writer of 0x%llx in any job BC5 has seen (job copies at submit, continuations at their build): its producer was not submitted to BC5, or it is a shader store, SDMA or the CPU\n",
                         static_cast<unsigned long long>(w.x.addr));
            continue;
        }
        const g::Hist &h = it->second;
        const std::uint32_t nk = std::min<std::uint32_t>(h.n, 8);
        int meet = -1;
        for (std::uint32_t q = 0; q < nk; ++q) {
            const g::W &x = h.w[(h.n - 1 - q) % 8];
            std::uint64_t seq = 0;
            if (x.cont == 0 && seen[x.job % 4096].id == x.job) seq = seen[x.job % 4096].seq;
            const bool m = g::met(w.x, x.value);
            if (m && meet < 0) meet = static_cast<int>(q);
            std::string st;
            auto ci = cp.find(x.ring);
            if (ci == cp.end() || ci->second.ran_id == 0) st = "no mark run on its ring";
            else if (x.mark == 0) st = "its ring's CP: the newest mark run is " + mdesc(ci->second.ran);
            else if (x.mark > ci->second.ran_id) st = "its ring's CP has NOT reached it: " + std::to_string(x.mark - ci->second.ran_id) + " marks after the newest run, " + mdesc(ci->second.ran);
            else st = "its mark is not after the newest run on its ring";
            std::fprintf(stderr, "[bc5] exp 0451 (tag wr451):   writer %u (newest first): %s; %s; %s; job %s (%s); %s, %.1f s ago\n", q, g::wr_w(x).c_str(), m ? "MEETS the wait" : "does not meet it",
                         mstate(x.mark), x.cont != 0 ? "of a continuation" : seq != 0 ? ("submitted, seq " + std::to_string(seq)).c_str() : "seq not kept", x.cont != 0 ? "-" : fstate(x.ring, seq),
                         st.c_str(), static_cast<double>(now - x.t_ns) / 1e9);
        }
        if (meet >= 0) std::fprintf(stderr, "[bc5] exp 0451 (tag wr451):   => the write that meets it: writer %d above\n", meet);
        else
            std::fprintf(stderr, "[bc5] exp 0451 (tag wr451):   => none of the %u kept writers meets it (the newest writes 0x%llx): the meeting release is in no job BC5 has seen in the last %u writes of the address (not submitted yet), or it is a shader store, SDMA or the CPU\n",
                         nk, static_cast<unsigned long long>(h.w[(h.n - 1) % 8].value), nk);
    }
    std::fprintf(stderr, "[bc5] exp 0451 (tag wr451): %zu unmet waits of jobs not known finished (%zu printed), %zu met now, %zu unmet in jobs whose fence passed, %zu older than 60 s\n", nu, std::min<std::size_t>(nu, 64), nm, npass, nold);
    std::fflush(stderr);
}
} // namespace wr451
namespace kr451 { // exp 0451 (tags kr451, kc451): see mkwr451b.py
inline bool on() {
    static const bool b = gp451::said("kr451", gp451::env1("BC5_0451_KERNEL_RECORD"),
                                      "BC5_0451_KERNEL_RECORD=1 (a thread follows the kernel log; an amdgpu ring timeout, ring reset, GPU reset or page fault takes BC5's full stop record: cn451, lt451, vw451/vc451, pm451 with cr451, ml451, wr451, wg451's walk)");
    return b;
}
inline bool comp_on() {
    static const bool b = gp451::said("kc451", gp451::env1("BC5_0451_COMP_WATCH"),
                                      "BC5_0451_COMP_WATCH=1 (wh451's watcher also watches compute jobs: one 5 s in flight without its fence takes the full stop record, before the kernel's 10-s ring timeout)");
    return b;
}
inline std::atomic<bool> g_done {false};
inline void record(const char *why) {
    if (g_done.exchange(true)) return;
    std::fprintf(stderr, "[bc5] exp 0451 (tag kr451): the full stop record is taken now: %s\n", why);
    std::fflush(stderr);
    if (cn451::on()) cn451::dump();
    lt451::dump(why);
    vw451::at_timeout();
    if (pm451::on()) pm451::at_timeout(0);
    if (ml451::on()) ml451::dump();
    wr451::report(why);
    wg451::fire(why);
    std::fprintf(stderr, "[bc5] exp 0451 (tag kr451): the stop record is done\n");
    std::fflush(stderr);
}
inline void follow() {
    pthread_setname_np(pthread_self(), "bc5-kr451");
    int fd[2];
    if (pipe2(fd, O_CLOEXEC) != 0) { std::fprintf(stderr, "[bc5] exp 0451 (tag kr451): no pipe (errno %d): the kernel log is not followed\n", errno); return; }
    posix_spawn_file_actions_t fa;
    posix_spawn_file_actions_init(&fa);
    posix_spawn_file_actions_adddup2(&fa, fd[1], 1);
    posix_spawn_file_actions_addopen(&fa, 2, "/dev/null", O_WRONLY, 0);
    char a0[] = "journalctl", a1[] = "-k", a2[] = "-f", a3[] = "-n", a4[] = "0", a5[] = "--no-pager", a6[] = "-o", a7[] = "cat";
    char *argv[] = {a0, a1, a2, a3, a4, a5, a6, a7, nullptr};
    pid_t pid = 0;
    const int rc = posix_spawn(&pid, "/usr/bin/journalctl", &fa, nullptr, argv, ::environ);
    posix_spawn_file_actions_destroy(&fa);
    ::close(fd[1]);
    if (rc != 0) {
        std::fprintf(stderr, "[bc5] exp 0451 (tag kr451): journalctl not started (%d): the kernel log is not followed\n", rc);
        ::close(fd[0]);
        return;
    }
    std::fprintf(stderr, "[bc5] exp 0451 (tag kr451): following the kernel log (journalctl -k -f, pid %d)\n", static_cast<int>(pid));
    FILE *f = fdopen(fd[0], "r");
    if (f == nullptr) return;
    char line[1024];
    int echoed = 0;
    while (std::fgets(line, sizeof line, f) != nullptr) {
        if (std::strstr(line, "amdgpu") == nullptr) continue;
        const bool hit = std::strstr(line, "page fault") != nullptr || (std::strstr(line, "ring ") != nullptr && std::strstr(line, " timeout") != nullptr) ||
                         std::strstr(line, "reset failed") != nullptr || std::strstr(line, "reset succeeded") != nullptr || std::strstr(line, "GPU reset") != nullptr;
        if (!hit) continue;
        line[std::strcspn(line, "\n")] = 0;
        if (echoed++ < 40) std::fprintf(stderr, "[bc5] exp 0451 (tag kr451): kernel: %s\n", line);
        char why[1100];
        std::snprintf(why, sizeof why, "the kernel log: %s", line);
        record(why);
    }
}
inline void start() {
    if (!on()) return;
    static std::once_flag once;
    std::call_once(once, [] { std::thread(follow).detach(); });
}
} // namespace kr451
} // namespace
SubmitResult Device::finish(std::uint64_t seq_no, std::uint32_t slot, std::uint64_t timeout_ns) {
''')

open(out, "wb").write(t.encode("utf-8"))
print("wr451b: the writers of each waited label and the stop report (BC5_0451_WRITERS); the full record on a kernel ring timeout (BC5_0451_KERNEL_RECORD) and on a compute job 5 s in flight (BC5_0451_COMP_WATCH)")
