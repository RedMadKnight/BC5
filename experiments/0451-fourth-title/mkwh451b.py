# BC5 exp 0451 (tag wh451): u29g's backend, applied to direct.cpp after mkwg451b.py. BC5_0451_ME_WATCH=1.
# usage: python3 -I mkwh451b.py <direct.cpp after mkwg451b.py> <out>
# Why (u29f): the hang came without BC5's 2-s timeout on the game thread, so wg451's walk, hung on fr412, never ran.
#   - A watcher thread (bc5-wh451) checks every 200 ms each gfx job wg451 keeps: its kernel fence, queried with no
#     wait. A job 2.5 s in flight without its fence fires the walk through the host (bc5_wg451_fire). A job whose
#     fence wait timed out in Device::finish (pe451's "job timed out") fires it too, whichever comes first. Once per
#     process. The game thread takes no part.
#   - The title's calls, timed: bc5_wg451_note(kind, address, dwords) from the host's submit_one (D dcb, A acb; the
#     host's own -state buffers not counted), its EOP flip (F) and VideoOutSubmitFlip (V), with the calling thread, in
#     a ring of 8,192.
#   - rc451 keeps its last 64 built hooks (registered, VALID seen, built, submitting thread).
#   - bc5_wg451_hooks also prints, for each hook whose VALID is not set: the submitting thread's last submit before
#     the hook was registered and its submits since, other threads' submits since, flip calls since, submits whose
#     buffer holds the REWIND, and the last 24 calls around it; for the built hooks: VALID seen beside that thread's
#     next submit call and the next flip call after registration, and how many saw VALID within 1 ms after the
#     thread's next submit (the poller sees VALID up to its 0.5-ms nap late).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# rc451: the built hooks' history
sub("inline thread_local std::vector<Rec *> t_job;",
    "inline thread_local std::vector<Rec *> t_job;\n"
    "struct Hist451 { std::uint64_t id = 0, t_reg = 0, t_valid = 0, t_built = 0; const std::uint32_t *rw = nullptr; int tid = 0, slot = 0, nest = 0; char tn[16] = {}; }; // exp 0451 (tag wh451)\n"
    "inline std::deque<Hist451> g_hist; // under g_mu: the last 64 built hooks")
sub("            p->t_built = pi451::now_ns(); // exp 0451 (tag rl451)\n",
    "            p->t_built = pi451::now_ns(); // exp 0451 (tag rl451)\n"
    "            { // exp 0451 (tag wh451)\n"
    "                Hist451 hh;\n"
    "                hh.id = p->id, hh.t_reg = p->t_reg, hh.t_valid = p->t_valid, hh.t_built = p->t_built, hh.rw = p->rw, hh.tid = p->tid, hh.slot = p->slot, hh.nest = p->nest;\n"
    "                std::memcpy(hh.tn, p->tn, sizeof hh.tn);\n"
    "                if (g_hist.size() >= 64) g_hist.pop_front();\n"
    "                g_hist.push_back(hh);\n"
    "            }\n")

# the slot keeps its fence
sub("std::vector<std::pair<std::uint64_t, std::uint32_t>> ibs; std::vector<Pc> pcs; std::size_t main_n = 0; };",
    "std::vector<std::pair<std::uint64_t, std::uint32_t>> ibs; std::vector<Pc> pcs; std::size_t main_n = 0;\n"
    "              amdgpu_cs_fence fence {}; bool passed = false; }; // exp 0451 (tag wh451)")
sub("    if (wg451::on()) wg451::at_seq(static_cast<int>(cur), req.seq_no, r.rc == 0); // exp 0451 (tag wg451)\n",
    "    if (wg451::on()) wg451::at_seq(static_cast<int>(cur), req.seq_no, r.rc == 0); // exp 0451 (tag wg451)\n"
    "    if (wg451::on() && r.rc == 0) wg451::at_fence(static_cast<int>(cur), impl_->fence_of(ring, req.seq_no)); // exp 0451 (tag wh451)\n")

# the hook list: the built history too, and the timeline at its end
sub("            evs.emplace_back(p->buf, std::move(v));\n        }\n    }\n",
    "            evs.emplace_back(p->buf, std::move(v));\n        }\n"
    "        hist.assign(rc451::g_hist.begin(), rc451::g_hist.end()); // exp 0451 (tag wh451)\n    }\n")
sub("    std::vector<std::pair<std::size_t, std::vector<rc451::Ev>>> evs;\n    bool locked = false;\n    for (int i = 0; i < 1000 && !locked; ++i) {\n        locked = rc451::g_mu.try_lock();\n        if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));\n    }\n    if (!locked) {\n        std::fprintf(f, \"rc451's lock not free in 1 s: no hook list\\n\");",
    "    std::vector<std::pair<std::size_t, std::vector<rc451::Ev>>> evs;\n    std::vector<rc451::Hist451> hist; // exp 0451 (tag wh451)\n    bool locked = false;\n    for (int i = 0; i < 1000 && !locked; ++i) {\n        locked = rc451::g_mu.try_lock();\n        if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));\n    }\n    if (!locked) {\n        std::fprintf(f, \"rc451's lock not free in 1 s: no hook list\\n\");")

TL = r"""                for (int i = 0; i < 24; ++i) std::fprintf(f, "%s%08x", i == 8 ? " [" : " ", g[i]);
                std::fputc('\n', f);
            }
        }
    }
    if (watch_on()) { // exp 0451 (tag wh451): the title's submit and flip calls beside each hook
        const std::vector<Ev> ev = events();
        auto rel = [](std::uint64_t t, std::uint64_t base) { return static_cast<double>(static_cast<std::int64_t>(t - base)) / 1e6; };
        std::fprintf(f, "=== the title's calls (wh451): %zu kept (D dcb submit_one, A acb submit_one, F EOP flip, V VideoOutSubmitFlip)\n", ev.size());
        for (const R &r : rs) {
            if (r.done) continue;
            const std::uint64_t rwa = reinterpret_cast<std::uint64_t>(r.rw);
            std::size_t own = 0, other = 0, flips = 0, holds = 0;
            std::uint64_t own_before = 0, own_first = 0, any_last = 0, flip_last = 0;
            for (const Ev &e : ev) {
                const bool s = e.k == 'D' || e.k == 'A', fl = e.k == 'F' || e.k == 'V';
                if (s && e.tid == r.tid) {
                    if (e.t < r.t_reg) own_before = e.t;
                    else { own++; if (own_first == 0) own_first = e.t; }
                }
                if (s && e.tid != r.tid && e.t >= r.t_reg) other++;
                if (fl && e.t >= r.t_reg) flips++;
                if (fl) flip_last = e.t;
                if (s) any_last = e.t;
                if (s && rwa >= e.a && rwa < e.a + static_cast<std::uint64_t>(e.n) * 4) holds++;
            }
            std::fprintf(f, "record #%llu, VALID NOT SET, registered %.1f ms ago by tid %d %s: that thread's last submit %s%.3f ms before registration; its submits since: %zu%s",
                         static_cast<unsigned long long>(r.id), age(r.t_reg), r.tid, r.tn, own_before == 0 ? "(none kept) " : "", own_before == 0 ? 0.0 : rel(r.t_reg, own_before), own,
                         own_first == 0 ? "" : " (the first");
            if (own_first != 0) std::fprintf(f, " +%.3f ms after registration)", rel(own_first, r.t_reg));
            std::fprintf(f, "; other threads' submits since: %zu; flip calls since: %zu (the last flip call %.1f ms ago); the last submit of any thread %.1f ms ago; kept submits whose buffer holds the REWIND: %zu\n",
                         other, flips, age(flip_last), age(any_last), holds);
            std::size_t first = 0;
            for (std::size_t i = 0; i < ev.size(); ++i) if (ev[i].t < r.t_reg) first = i;
            first = first > 12 ? first - 12 : 0;
            for (std::size_t i = first; i < ev.size() && i < first + 40; ++i)
                std::fprintf(f, "    %c tid %d at %+.3f ms from registration: 0x%llx, %u dwords\n", ev[i].k, ev[i].tid, rel(ev[i].t, r.t_reg), static_cast<unsigned long long>(ev[i].a), ev[i].n);
        }
        std::size_t at_next = 0, before_next = 0, with_next = 0;
        std::fprintf(f, "=== the last %zu built hooks: VALID seen, the submitting thread's next submit call and the next flip call, all after registration\n", hist.size());
        for (const rc451::Hist451 &h : hist) {
            std::uint64_t ns = 0, nf = 0;
            for (const Ev &e : ev) {
                if ((e.k == 'D' || e.k == 'A') && e.tid == h.tid && e.t >= h.t_reg && ns == 0) ns = e.t;
                if ((e.k == 'F' || e.k == 'V') && e.t >= h.t_reg && nf == 0) nf = e.t;
            }
            if (ns != 0) {
                with_next++;
                if (h.t_valid >= ns && h.t_valid - ns <= 1'000'000ull) at_next++;
                if (h.t_valid < ns) before_next++;
            }
            std::fprintf(f, "  #%llu tid %d %s slot %d nest %d: VALID seen %+.3f ms; the thread's next submit %s%+.3f ms; the next flip call %s%+.3f ms\n", static_cast<unsigned long long>(h.id), h.tid, h.tn,
                         h.slot, h.nest, rel(h.t_valid, h.t_reg), ns == 0 ? "(none kept) " : "", ns == 0 ? 0.0 : rel(ns, h.t_reg), nf == 0 ? "(none kept) " : "", nf == 0 ? 0.0 : rel(nf, h.t_reg));
        }
        std::fprintf(f, "of %zu built hooks with a next submit of their thread kept: %zu saw VALID within 1 ms after that submit call, %zu before it (VALID is seen up to 0.5 ms late)\n", with_next, at_next,
                     before_next);
    }
}
"""
sub("""                for (int i = 0; i < 24; ++i) std::fprintf(f, "%s%08x", i == 8 ? " [" : " ", g[i]);
                std::fputc('\\n', f);
            }
        }
    }
}
""", TL)

WH1 = r"""inline bool watch_on() {
    static const bool b = gp451::said("wh451", gp451::env1("BC5_0451_ME_WATCH"),
                                      "BC5_0451_ME_WATCH=1 (the title's submit and flip calls timed; a watcher fires wg451's walk when a gfx job is 2.5 s in flight without its fence, or at a job timeout)");
    return b;
}
struct Ev { std::uint64_t t = 0, a = 0; std::uint32_t n = 0; int tid = 0; char k = 0; };
inline std::mutex g_ev_mu;
inline Ev g_ev[8192];
inline std::uint64_t g_ev_n = 0; // under g_ev_mu
inline void note(char k, std::uint64_t a, std::uint32_t n) {
    if (!watch_on()) return;
    const Ev e {pi451::now_ns(), a, n, static_cast<int>(::gettid()), k};
    std::lock_guard<std::mutex> lk(g_ev_mu);
    g_ev[g_ev_n++ % 8192] = e;
}
inline std::vector<Ev> events() {
    std::lock_guard<std::mutex> lk(g_ev_mu);
    std::vector<Ev> v;
    for (std::uint64_t i = g_ev_n > 8192 ? g_ev_n - 8192 : 0; i < g_ev_n; ++i) v.push_back(g_ev[i % 8192]);
    return v;
}
"""
WH = r"""inline void at_fence(int slot, amdgpu_cs_fence fe) {
    std::lock_guard<std::mutex> lk(g_mu);
    auto it = g_slot.find(slot);
    if (it != g_slot.end()) it->second.fence = fe, it->second.passed = false;
}
inline std::atomic<bool> g_fired {false};
inline void fire(const char *why) {
    if (!watch_on() || g_fired.exchange(true)) return;
    std::fprintf(stderr, "[bc5] exp 0451 (tag wh451): the walk fires: %s\n", why);
    std::fflush(stderr);
    if (bc5_wg451_fire != nullptr) bc5_wg451_fire(why);
    else std::fprintf(stderr, "[bc5] exp 0451 (tag wh451): no host part (bc5_wg451_fire): nothing done\n");
}
inline void watcher() {
    pthread_setname_np(pthread_self(), "bc5-wh451");
    while (!g_fired.load()) {
        std::this_thread::sleep_for(std::chrono::milliseconds(200));
        struct C { int slot; amdgpu_cs_fence fe; std::uint64_t t, seq, gp; };
        std::vector<C> cs;
        {
            std::lock_guard<std::mutex> lk(g_mu);
            for (const auto &[k, s] : g_slot)
                if (s.sent && !s.passed && !s.comp && s.fence.context != nullptr) cs.push_back({k, s.fence, s.t_ns, s.seq, s.gp});
        }
        const std::uint64_t now = pi451::now_ns();
        for (const C &c : cs) {
            std::uint32_t expired = 0;
            amdgpu_cs_fence fe = c.fe;
            const int rc = amdgpu_cs_query_fence_status(&fe, 0, 0, &expired);
            if (rc == 0 && expired != 0) {
                std::lock_guard<std::mutex> lk(g_mu);
                auto it = g_slot.find(c.slot);
                if (it != g_slot.end() && it->second.seq == c.seq) it->second.passed = true;
            } else if (rc == 0 && now - c.t >= 2'500'000'000ull) {
                char why[200];
                std::snprintf(why, sizeof why, "the watcher: gfx job gp #%llu (slot %d, seq %llu) %.2f s in flight without its fence", static_cast<unsigned long long>(c.gp), c.slot,
                              static_cast<unsigned long long>(c.seq), static_cast<double>(now - c.t) / 1e9);
                fire(why);
                return;
            }
        }
    }
}
inline void watch_start() {
    if (!watch_on()) return;
    static std::once_flag once;
    std::call_once(once, [] { std::thread(watcher).detach(); });
}
"""
sub("} // namespace wg451\n", WH + "} // namespace wg451\n")
sub("// exp 0451 (tag wg451): u29f, see mkwg451b.py\nnamespace wg451 {\n",
    "// exp 0451 (tag wg451): u29f, see mkwg451b.py\n"
    "extern \"C\" __attribute__((weak)) void bc5_wg451_fire(const char *why); // exp 0451 (tag wh451): the host's\n"
    "namespace wg451 {\n" + WH1)
sub("inline void at_submit(int slot, const Slot &s) {\n    std::lock_guard<std::mutex> lk(g_mu);\n    g_slot[slot] = s;\n}\n",
    "inline void watch_start();\n"
    "inline void at_submit(int slot, const Slot &s) {\n    {\n        std::lock_guard<std::mutex> lk(g_mu);\n        g_slot[slot] = s;\n    }\n    watch_start(); // exp 0451 (tag wh451)\n}\n")
# pe451's job timeout fires too
sub("    rc451::at_finish(slot, seq_no, r.ok); // exp 0451 (tag rc451)\n",
    "    rc451::at_finish(slot, seq_no, r.ok); // exp 0451 (tag rc451)\n"
    "    if (r.timed_out) { // exp 0451 (tag wh451): a job's fence wait timed out (pe451's \"job timed out\")\n"
    "        char why[160];\n"
    "        std::snprintf(why, sizeof why, \"a job timeout in Device::finish (slot %u, seq %llu)\", slot, static_cast<unsigned long long>(seq_no));\n"
    "        wg451::fire(why);\n"
    "    }\n")

EX = r'''extern "C" void bc5_wg451_note(char k, std::uint64_t a, std::uint32_t n) { bc5::direct::wg451::note(k, a, n); } // exp 0451 (tag wh451)
extern "C" void bc5_wg451_hooks(FILE *f) {
'''
sub('extern "C" void bc5_wg451_hooks(FILE *f) {\n', EX)
open(out, "wb").write(t.encode("utf-8"))
print("wh451b: a fence watcher and the job timeout fire wg451's walk; the title's submit and flip calls timed beside each hook")
