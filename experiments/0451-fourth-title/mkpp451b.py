# BC5 exp 0451 (u90, tag pp451): CLEAR_STATE push/pop as the title wrote them, backend direct.cpp (after mksd451d.py).
# usage: python3 -I mkpp451b.py <direct.cpp after mksd451d.py> <out>
#
# Why (RUNS.md, "u88 offline" and the top's decision of 2026-12-09): the title brackets its driver's internal draws with
# CLEAR_STATE cmd 1 (push_state) and cmd 2 (pop_state) (PAL PFP_CLEAR_STATE_cmd_enum, bc5/state_stack.hpp). BC5's filter
# turns both into cmd 0 (policy.cpp, rule clear_state), so after each bracket the GPU holds the kernel's clear state
# where the console holds the title's saved context. The rewrite dates from F27 (exp 0016 runs 16-20: a cmd 2 executed,
# the CP finished that submission and stopped 5-100 ms later on the next one, even an IB of NOPs). That test ran with
# CONTEXT_CONTROL forced to 0x80000000/0x80000000 (register shadowing off); the two were never isolated (F926). Today the
# guest's CONTEXT_CONTROL passes (BC5_0439_PASS_CONTEXT_CONTROL=1, shadowing on), and cmd 1/2 with shadowing on has
# never been tried.
#
# pp451, BC5_0451_PUSHPOP_PASS=1 (off in code; normal and lean): on the GFX ring, when the guest's CONTEXT_CONTROL passes
# (BC5_0439_PASS_CONTEXT_CONTROL set and not "0", or cs439's pass_cc), every CLEAR_STATE whose title cmd is 1 or 2 keeps
# the title's dword 1 after the filter. cmd 0 and 3 stay as today (the filter leaves 0, makes 3 a 0). Applied after
# each filter of GFX words: the root IB, ix451's in-place trial (so the piece no longer fails piece_ok for this packet:
# such a piece may then run in place, if nothing else blocks it), the piece copy, rc451's continuation image and pk451's
# re-filter. The root's state-stack tracker (pops turned into SET_CONTEXT_REG restores, F35) is skipped while pp451 is
# active, since the CP's own stack does that job.
#
# Catcher (normal only, compiled out under BC5_LEAN): per GFX job at wg451's slot record, the CLEAR_STATE cmds in the
# title's words of all pieces (pushes cmd 1/3, pops cmd 2, clears cmd 0), the job's net (pushes - pops) and the run's
# running depth (max, min), jobs whose net is not 0 (a pair split across submissions), and the cmd 1/2 the filter
# passes. Printed for the first 16 jobs with any push or pop, then at powers of two, and every job with net != 0 up to
# 64. At sd451c's record (the stop) one more line: the totals, the last job that carried a passed push/pop and how long
# before the stop, and whether the stuck job is that one or a later one (F27's form: the job with the pop completes,
# the next submission stops 5-100 ms later, no VM fault).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


NS = r"""namespace pp451 { // exp 0451 (u90, tag pp451): see mkpp451b.py
inline bool on() {
    static const bool b = [] {
        const char *e = std::getenv("BC5_0451_PUSHPOP_PASS");
        const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
        std::fprintf(stderr, "[bc5] exp 0451 (u90, tag pp451): BC5_0451_PUSHPOP_PASS=%d (CLEAR_STATE cmd 1/2 pass as the title wrote them when the guest's CONTEXT_CONTROL passes)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
inline bool cc_passes() {
    static const bool b = [] {
        const char *e = std::getenv("BC5_0439_PASS_CONTEXT_CONTROL");
        return (e != nullptr && e[0] != 0 && !(e[0] == '0' && e[1] == 0)) || cs439::env().pass_cc;
    }();
    return b;
}
inline bool active(bool comp) { return !comp && on() && cc_passes(); }
inline std::atomic<std::uint64_t> g_passed{0}; // cmd 1/2 kept, since the last job record
// after the filter: the title's cmd 1/2 back where the filter left the header; returns how many
inline std::size_t pass(const std::uint32_t *src, std::uint32_t *o, std::size_t n) {
    std::size_t k = 0;
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = src[i];
        const std::size_t len = tj451::plen(h);
        if (len == 0 || i + len > n) break;
        if ((h >> 30) == 3 && ((h >> 8) & 0xffu) == 0x12 && len >= 2 && o[i] == h) {
            const std::uint32_t cmd = src[i + 1] & 0xfu;
            if ((cmd == 1 || cmd == 2) && o[i + 1] != src[i + 1]) o[i + 1] = src[i + 1], k++;
        }
        i += len;
    }
    return k;
}
inline void counted(std::size_t k) { g_passed += k; }
#ifndef BC5_LEAN
inline std::mutex g_mu;
inline std::int64_t g_depth = 0, g_max = 0, g_min = 0; // under g_mu
inline std::uint64_t g_jobs = 0, g_pp_jobs = 0, g_split = 0, g_push = 0, g_pop = 0, g_clear = 0, g_pass_all = 0, g_last_gp = 0, g_last_t = 0; // under g_mu
// one GFX job's pieces (anything with .src and .n), at wg451's slot record
template <class Pcs> inline void at_job(std::uint64_t gp, const Pcs &pcs) {
    if (!on()) return;
    std::uint64_t push = 0, pop = 0, clr = 0;
    for (const auto &p : pcs) {
        if (p.src == nullptr || p.n == 0 || p.n > 0x40000) continue;
        for (std::size_t i = 0; i < p.n;) {
            const std::uint32_t h = p.src[i];
            const std::size_t len = tj451::plen(h);
            if (len == 0 || i + len > p.n) break;
            if ((h >> 30) == 3 && ((h >> 8) & 0xffu) == 0x12 && len >= 2) {
                const std::uint32_t cmd = p.src[i + 1] & 0xfu;
                if (cmd == 1 || cmd == 3) push++;
                else if (cmd == 2) pop++;
                else if (cmd == 0) clr++;
            }
            i += len;
        }
    }
    const std::uint64_t passed = g_passed.exchange(0);
    std::lock_guard<std::mutex> lk(g_mu);
    g_jobs++, g_push += push, g_pop += pop, g_clear += clr, g_pass_all += passed;
    const std::int64_t net = static_cast<std::int64_t>(push) - static_cast<std::int64_t>(pop);
    g_depth += net, g_max = std::max(g_max, g_depth), g_min = std::min(g_min, g_depth);
    if (push + pop != 0) {
        g_pp_jobs++;
        if (passed != 0) g_last_gp = gp, g_last_t = pi451::now_ns();
    }
    if (net != 0) g_split++;
    const bool say = (push + pop != 0 && (g_pp_jobs <= 16 || (g_pp_jobs & (g_pp_jobs - 1)) == 0)) || (net != 0 && g_split <= 64);
    if (say)
        std::fprintf(stderr, "[bc5] exp 0451 (u90, tag pp451): job gp #%llu: CLEAR_STATE push %llu, pop %llu, clear %llu, net %lld; passed cmd 1/2 %llu; run: depth %lld (max %lld, min %lld), jobs with push/pop %llu, with net != 0 %llu of %llu\n",
                     static_cast<unsigned long long>(gp), static_cast<unsigned long long>(push), static_cast<unsigned long long>(pop), static_cast<unsigned long long>(clr), static_cast<long long>(net),
                     static_cast<unsigned long long>(passed), static_cast<long long>(g_depth), static_cast<long long>(g_max), static_cast<long long>(g_min), static_cast<unsigned long long>(g_pp_jobs),
                     static_cast<unsigned long long>(g_split), static_cast<unsigned long long>(g_jobs));
}
inline void stop_line(FILE *f, std::uint64_t stuck_gp) {
    std::unique_lock<std::mutex> lk(g_mu, std::defer_lock);
    for (int i = 0; i < 500 && !lk.try_lock(); ++i) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    if (!lk.owns_lock()) { std::fprintf(f, "=== pp451: the lock not free\n"); return; }
    std::fprintf(f, "=== pp451 (u90): BC5_0451_PUSHPOP_PASS %d, CONTEXT_CONTROL passes %d; %llu GFX jobs, %llu with push/pop, %llu with net != 0; push %llu, pop %llu, clear %llu; passed cmd 1/2 %llu; depth now %lld (max %lld, min %lld)\n",
                 on() ? 1 : 0, cc_passes() ? 1 : 0, static_cast<unsigned long long>(g_jobs), static_cast<unsigned long long>(g_pp_jobs), static_cast<unsigned long long>(g_split),
                 static_cast<unsigned long long>(g_push), static_cast<unsigned long long>(g_pop), static_cast<unsigned long long>(g_clear), static_cast<unsigned long long>(g_pass_all),
                 static_cast<long long>(g_depth), static_cast<long long>(g_max), static_cast<long long>(g_min));
    if (g_last_gp != 0)
        std::fprintf(f, "  the last job with a passed push/pop: gp #%llu, %.1f ms before this record; the stuck job gp #%llu is %s (F27's form: the job with the pop completes, the next submission stops 5-100 ms later, no VM fault)\n",
                     static_cast<unsigned long long>(g_last_gp), static_cast<double>(pi451::now_ns() - g_last_t) / 1e6, static_cast<unsigned long long>(stuck_gp),
                     stuck_gp == g_last_gp ? "that job" : stuck_gp > g_last_gp ? "a later one" : "an earlier one");
}
#else
template <class Pcs> inline void at_job(std::uint64_t, const Pcs &) {}
inline void stop_line(FILE *, std::uint64_t) {}
#endif
} // namespace pp451
"""

# the namespace before rc451's continuation filter (it follows tj451 and the sd451 declaration)
A = "namespace sd451 { inline bool on(); inline void dump(const char *why); } // exp 0451 (u87, tag sd451): defined after pm451\n"
sub(A, A + NS)

# 1. rc451's continuation image
sub("        policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(live.data(), pc.n), std::span<std::uint32_t>(img.data() + (off[j] - kD), pc.n), o, st);\n",
    "        policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(live.data(), pc.n), std::span<std::uint32_t>(img.data() + (off[j] - kD), pc.n), o, st);\n"
    "        if (pp451::active(rec.comp)) pp451::pass(live.data(), img.data() + (off[j] - kD), pc.n); // exp 0451 (u90, tag pp451)\n")
# 2. the root IB; its tracker skipped while pp451 is active
sub("    policy::filter(policy::Policy::builtin(), ib, main_out, fopt, r.filter);\n",
    "    policy::filter(policy::Policy::builtin(), ib, main_out, fopt, r.filter);\n"
    "    if (pp451::active(comp)) pp451::counted(pp451::pass(ib.data(), main_out.data(), std::min(ib.size(), main_out.size()))); // exp 0451 (u90, tag pp451)\n")
sub("    if (state_stack_ && opt.mapped && !comp) { // the context registers are the GFX ring's\n",
    "    if (state_stack_ && opt.mapped && !comp && !pp451::active(comp)) { // the context registers are the GFX ring's; exp 0451 (u90, tag pp451): the CP's own stack\n")
# 3. ix451's in-place trial
sub("            policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(pc.src, pc.n), std::span<std::uint32_t>(ix_buf), ix_o, ix_st);\n",
    "            policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(pc.src, pc.n), std::span<std::uint32_t>(ix_buf), ix_o, ix_st);\n"
    "            if (pp451::active(comp)) pp451::pass(pc.src, ix_buf.data(), pc.n); // exp 0451 (u90, tag pp451)\n")
# 4. the piece copy
sub("        policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(pc.src, pc.n),\n"
    "                       std::span<std::uint32_t>(dst + pc.off, pc.n), nested_opt, st);\n",
    "        policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(pc.src, pc.n),\n"
    "                       std::span<std::uint32_t>(dst + pc.off, pc.n), nested_opt, st);\n"
    "        if (pp451::active(comp)) pp451::counted(pp451::pass(pc.src, dst + pc.off, pc.n)); // exp 0451 (u90, tag pp451)\n")
# 5. pk451's re-filter
sub("            policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(live.data(), s.n), std::span<std::uint32_t>(fo), pk_opts[k], st);\n",
    "            policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(live.data(), s.n), std::span<std::uint32_t>(fo), pk_opts[k], st);\n"
    "            if (pp451::active(comp)) pp451::pass(live.data(), fo.data(), s.n); // exp 0451 (u90, tag pp451)\n")
# the catcher: at wg451's slot record (gfx), and one line at the stop
sub("        if (sd451::on() && !comp) sd451d::at_submit(ws); // exp 0451 (u89, tag sd451d)\n",
    "        if (sd451::on() && !comp) sd451d::at_submit(ws); // exp 0451 (u89, tag sd451d)\n"
    "        if (!comp) pp451::at_job(ws.gp, ws.pcs); // exp 0451 (u90, tag pp451)\n")
sub("    more(f, *S, P, kc, start, left); // exp 0451 (u89, tag sd451d)\n",
    "    more(f, *S, P, kc, start, left); // exp 0451 (u89, tag sd451d)\n"
    "    pp451::stop_line(f, S->gp); // exp 0451 (u90, tag pp451)\n")

# u89's records were written and lost: the box froze after BC5's record, before the page cache reached the disk
sub("    bc5::direct::sd451c::dump(ib1, left);\n",
    "    bc5::direct::sd451c::dump(ib1, left);\n"
    "    ::sync(); // exp 0451 (u90, tag pp451): the records reach the disk before a box drop (u89 lost them)\n")

open(out, "wb").write(t.encode("utf-8"))
print("pp451: CLEAR_STATE cmd 1/2 pass as the title wrote them (BC5_0451_PUSHPOP_PASS, with the guest's CONTEXT_CONTROL); catcher of the stack depth")
