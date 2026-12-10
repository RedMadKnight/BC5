# BC5 exp 0451 (tag jt451): u49's backend catcher, direct.cpp after mkms451b.py (applied last). No host part.
# usage: python3 -I mkjt451b.py <direct.cpp after mkms451b.py> <out>
#
# Why (u48, RUNS.md): the ftrace ring showed every job BC5 still held "in flight" at its stall completed in the kernel,
# 0.2-0.3 s after BC5's own 2-s job timeout fired on them (gfx seq 2077 ran 2.06 s on the GPU; an acb queued at
# 597.06 was done at 599.365). BC5 never took them in afterwards. The question for u49: where each job's time goes.
#
# jt451, BC5_0451_JOB_TIMES=1 (catcher, normal and lean builds share the archive; off unless "1"):
#   per job (ring, kernel seq): t_in (Device::submit_impl entered), t_call (just before amdgpu_cs_submit), t_ret (it
#   returned), t_sig (a watcher thread, bc5-jt451, sees the kernel fence signalled; polled every 1 ms with a zero
#   timeout), t_f0 (Device::finish began its wait), t_fin (finish returned: ok or timed out).
#   - A line per job when it is slow: in->ret over 50 ms, ret->sig over 500 ms, or sig->fin over 50 ms (BC5 saw the
#     end late), and for every timed-out job. The first 300 such lines, then powers of two.
#   - A job BC5 timed out stays watched for 60 s: a line when its kernel fence signals after BC5's timeout (how late),
#     or that it did not signal in 60 s.
#   - Every 10 s: jobs, the maxima of each segment and the completion lag (sig->fin).
#   All times are CLOCK_MONOTONIC seconds (steady_clock), the ftrace ring's clock, so lines line up with trace.txt.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("#include <string> // exp 0451 (tags pi451, pk451)\n",
    "#include <string> // exp 0451 (tags pi451, pk451)\n#include <thread> // exp 0451 (tag jt451)\n#include <deque> // exp 0451 (tag jt451)\n")

sub("SubmitResult Device::submit_impl(std::span<const std::uint32_t> ib, const policy::FilterOptions &opt,\n",
    r'''namespace jt451 { // exp 0451 (tag jt451): see mkjt451b.py
inline bool on() {
    static const bool b = [] { const char *e = std::getenv("BC5_0451_JOB_TIMES"); const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
        std::fprintf(stderr, "[bc5] exp 0451 (tag jt451): BC5_0451_JOB_TIMES=%d (per job: submit entered, kernel call, its return, the kernel fence seen by a 1-ms watcher, BC5's finish; slow jobs and timed-out ones logged)\n", v ? 1 : 0);
        return v; }();
    return b;
}
inline double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
struct J { int ring = 0; std::uint64_t seq = 0; std::uint32_t slot = 0; amdgpu_cs_fence f{}; double in = 0, call = 0, ret = 0, sig = 0, f0 = 0, fin = 0; bool ok = false, to = false, said = false; };
inline std::mutex g_m;
inline std::deque<J> g_j; // the last 4096 jobs, under g_m
inline std::atomic<std::uint64_t> g_lines{0};
inline double g_mx_prep = 0, g_mx_call = 0, g_mx_gpu = 0, g_mx_lag = 0, g_mx_wait0 = 0; inline std::uint64_t g_n = 0, g_n_to = 0, g_n_late = 0; // under g_m
inline bool say_ok() { const std::uint64_t c = ++g_lines; return c <= 300 || (c & (c - 1)) == 0; }
inline void line(const J &j, const char *why) { // caller holds g_m
    if (!say_ok()) return;
    auto d = [](double a, double b) { return a > 0 && b > 0 ? (b - a) * 1e3 : -1.0; };
    std::fprintf(stderr, "[bc5] exp 0451 (tag jt451): %s: ring %d seq %llu slot %u: in %.3f, prep %.1f ms, call %.1f ms, kernel fence %.1f ms after the call's return%s, finish began %.1f ms after the return, ended %.1f ms after the fence (%s)\n",
                 why, j.ring, static_cast<unsigned long long>(j.seq), j.slot, j.in, d(j.in, j.call), d(j.call, j.ret), d(j.ret, j.sig), j.sig > 0 ? "" : " (not yet)",
                 d(j.ret, j.f0), d(j.sig, j.fin), j.to ? "BC5 TIMED IT OUT" : j.ok ? "ok" : "open");
}
inline void watcher() {
    pthread_setname_np(pthread_self(), "bc5-jt451");
    double next_sum = now() + 10;
    for (;;) {
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
        std::vector<std::pair<std::uint64_t, amdgpu_cs_fence>> open; // (index key = seq ^ ring) to poll
        std::vector<std::pair<int, std::uint64_t>> keys;
        const double tn = now();
        {
            std::lock_guard<std::mutex> lk(g_m);
            for (const J &j : g_j)
                if (j.sig == 0 && j.ret > 0 && tn - j.ret < 60.0) open.emplace_back(j.seq, j.f), keys.emplace_back(j.ring, j.seq);
                else if (j.sig == 0 && j.to && !j.said && tn - j.ret >= 60.0) {
                    J &w = const_cast<J &>(j); w.said = true;
                    std::fprintf(stderr, "[bc5] exp 0451 (tag jt451): ring %d seq %llu: BC5 timed it out and its kernel fence did not signal in 60 s\n", j.ring, static_cast<unsigned long long>(j.seq));
                }
        }
        std::vector<char> done(open.size(), 0);
        for (std::size_t i = 0; i < open.size(); ++i) {
            std::uint32_t expired = 0;
            if (amdgpu_cs_query_fence_status(&open[i].second, 0, 0, &expired) == 0 && expired != 0) done[i] = 1;
        }
        const double ts = now();
        std::lock_guard<std::mutex> lk(g_m);
        for (std::size_t i = 0; i < open.size(); ++i) {
            if (!done[i]) continue;
            for (auto it = g_j.rbegin(); it != g_j.rend(); ++it)
                if (it->ring == keys[i].first && it->seq == keys[i].second) {
                    if (it->sig == 0) {
                        it->sig = ts;
                        if (it->to) { g_n_late++; line(*it, "a job BC5 timed out: its kernel fence signalled AFTER BC5's timeout"); }
                    }
                    break;
                }
        }
        if (ts >= next_sum) {
            next_sum = ts + 10;
            std::fprintf(stderr, "[bc5] exp 0451 (tag jt451): %.3f: %llu jobs; max prep %.1f ms, max call %.1f ms, max GPU (return to fence) %.1f ms, max finish start after return %.1f ms, max completion lag (fence to finish) %.1f ms; %llu timed out by BC5, %llu of them signalled later\n",
                         ts, static_cast<unsigned long long>(g_n), g_mx_prep, g_mx_call, g_mx_gpu, g_mx_wait0, g_mx_lag, static_cast<unsigned long long>(g_n_to), static_cast<unsigned long long>(g_n_late));
            g_mx_prep = g_mx_call = g_mx_gpu = g_mx_lag = g_mx_wait0 = 0;
        }
    }
}
inline void start() { static std::once_flag o; std::call_once(o, [] { std::thread(watcher).detach(); }); }
inline void sub(int ring, std::uint64_t seq, std::uint32_t slot, const amdgpu_cs_fence &f, double in, double call, double ret) {
    start();
    std::lock_guard<std::mutex> lk(g_m);
    J j; j.ring = ring; j.seq = seq; j.slot = slot; j.f = f; j.in = in; j.call = call; j.ret = ret;
    g_j.push_back(j);
    if (g_j.size() > 4096) g_j.pop_front();
    g_n++;
    g_mx_prep = std::max(g_mx_prep, (call - in) * 1e3), g_mx_call = std::max(g_mx_call, (ret - call) * 1e3);
    if ((ret - in) * 1e3 > 50) line(j, "slow submit (entered to return over 50 ms)");
}
inline void fin(int ring, std::uint64_t seq, double f0, double t_fin, bool ok, bool to) {
    std::lock_guard<std::mutex> lk(g_m);
    for (auto it = g_j.rbegin(); it != g_j.rend(); ++it)
        if (it->ring == ring && it->seq == seq) {
            if (it->f0 == 0) it->f0 = f0;
            it->fin = t_fin, it->ok = ok, it->to = it->to || to;
            if (to) g_n_to++;
            if (it->sig > 0) g_mx_gpu = std::max(g_mx_gpu, (it->sig - it->ret) * 1e3), g_mx_lag = std::max(g_mx_lag, (t_fin - it->sig) * 1e3);
            g_mx_wait0 = std::max(g_mx_wait0, (it->f0 - it->ret) * 1e3);
            if (to) line(*it, "BC5's finish timed out");
            else if (ok && it->sig > 0 && (t_fin - it->sig) * 1e3 > 50) line(*it, "BC5 saw the end late (fence to finish over 50 ms)");
            else if (ok && it->sig > 0 && (it->sig - it->ret) * 1e3 > 500) line(*it, "a long job (over 500 ms on the GPU)");
            return;
        }
}
} // namespace jt451
SubmitResult Device::submit_impl(std::span<const std::uint32_t> ib, const policy::FilterOptions &opt,
''')
sub("                                 const std::function<void()> *before_call) {\n    SubmitResult r;\n",
    "                                 const std::function<void()> *before_call) {\n    SubmitResult r;\n    const double jt_in = jt451::on() ? jt451::now() : 0.0; // exp 0451 (tag jt451)\n")
sub("    const double t0 = now_ms();\n    r.rc = amdgpu_cs_submit(impl_->ctx, 0, &req, 1);\n",
    "    const double t0 = now_ms();\n    const double jt_call = jt451::on() ? jt451::now() : 0.0; // exp 0451 (tag jt451)\n    r.rc = amdgpu_cs_submit(impl_->ctx, 0, &req, 1);\n    const double jt_ret = jt451::on() ? jt451::now() : 0.0; // exp 0451 (tag jt451)\n")
sub("    if (wg451::on()) wg451::at_seq(static_cast<int>(cur), req.seq_no, r.rc == 0); // exp 0451 (tag wg451)\n",
    "    if (wg451::on()) wg451::at_seq(static_cast<int>(cur), req.seq_no, r.rc == 0); // exp 0451 (tag wg451)\n"
    "    if (jt451::on() && r.rc == 0) jt451::sub(ring, req.seq_no, static_cast<std::uint32_t>(cur), impl_->fence_of(ring, req.seq_no), jt_in, jt_call, jt_ret); // exp 0451 (tag jt451)\n")
sub("    amdgpu_cs_fence fence = impl_->fence_of(r.ring, seq_no);\n",
    "    amdgpu_cs_fence fence = impl_->fence_of(r.ring, seq_no);\n    const double jt_f0 = jt451::on() ? jt451::now() : 0.0; // exp 0451 (tag jt451)\n")
sub("    r.fence_ms = now_ms() - t0;\n    r.ok = r.rc == 0 && expired != 0;\n",
    "    r.fence_ms = now_ms() - t0;\n    r.ok = r.rc == 0 && expired != 0;\n    if (jt451::on()) jt451::fin(r.ring, seq_no, jt_f0, jt451::now(), r.ok, r.timed_out); // exp 0451 (tag jt451)\n")
open(out, "wb").write(t.encode("utf-8"))
print("jt451b: per-job times (BC5_0451_JOB_TIMES=1)")
