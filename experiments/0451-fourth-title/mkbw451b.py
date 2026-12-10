# BC5 exp 0451 (tags bw451, lb451): u44's backend part, direct.cpp after mkrk451b.py (applied last). The host part is
# mkbw451h.py.
# usage: python3 -I mkbw451b.py <direct.cpp after mkrk451b.py> <out>
#
# Why (u43, RUNS.md): with rv451 on (u40-u43) rc451's 64-buffer pool ran dry thousands of times a run, and each REWIND
# without VALID that found no buffer had "its tail runs as copied": the GPU ran the tail as BC5 copied it before the
# title set VALID, that is an unresolved tail. 0 such cases in u37-u39 (rv451 off).
#
# bw451, BC5_0451_POOL_WAIT=1 (fix, normal and lean; off unless "1"): no unresolved tail runs from a copy.
#   - In a continuation build: before any buffer is taken, the build counts the nested REWINDs that need a buffer
#     and the free buffers below its limit. When they are short, the build is not done now: the record stays due and
#     rc451's poller tries it again on its next round (the GPU keeps waiting at the record's hook). Other records
#     build meanwhile. If a buffer is still taken away between the count and the take (a submit's take), the old path
#     runs and is counted apart ("raced").
#   - At a submit: a REWIND without VALID that finds no buffer waits, rc451's lock let go, until a buffer is free
#     (freed at a job's fence), instead of leaving the tail as copied. A tail copied before VALID is not made right by a
#     later VALID, so the wait is for a buffer only.
#   - Counts and lines: each wait at the submit with its length (first 16, then powers of two, and at 100 ms, 1 s and
#     every 10 s of one wait); each build put back (the same), a total at a job timeout.
# lb451 (catcher, the host's; see mkbw451h.py): bc5_rk451_where(p) tells the host whether a packet is in a piece rc451
# registered (-1 no, 0 yes and the filter took it off the GPU, 1 yes and the GPU runs it). Answers with rk451 off too.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# rk451's registry also with rk451 off when lb451's host catcher asks (BC5_0451_LABEL_WRITERS): register then too
sub("        if (rk451::on()) { // exp 0451 (tag rk451): what of this piece the GPU runs, for the soft CP's replay\n",
    "        if (rk451::on() || pi451::env1(\"BC5_0451_LABEL_WRITERS\")) { // exp 0451 (tag rk451): what of this piece the GPU runs, for the soft CP's replay (lb451 too)\n")

sub("namespace rc451 {\ninline bool on() {", r"""extern "C" int bc5_rk451_where(const std::uint32_t *p) { // exp 0451 (tag lb451): -1 in no registered piece, 0 filtered off the GPU, 1 run on the GPU
    std::lock_guard<std::mutex> lk(rk451::g_mu);
    auto it = rk451::g_e.upper_bound(p);
    if (it == rk451::g_e.begin()) return -1;
    --it;
    if (p < it->first || p >= it->first + it->second.n) return -1;
    return it->second.done[static_cast<std::size_t>(p - it->first)] != 0 ? 1 : 0;
}
namespace bw451 { // exp 0451 (tag bw451): see mkbw451b.py
inline bool on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_POOL_WAIT");
        std::fprintf(stderr, "[bc5] exp 0451 (tag bw451): BC5_0451_POOL_WAIT=%d (1: a REWIND without VALID never runs its tail as copied: a build waits for free pool buffers, a submit waits for one)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
inline thread_local bool t_retry = false;
inline std::atomic<std::uint64_t> g_put_back{0}, g_raced{0}, g_sub_waits{0}, g_sub_ns{0};
inline bool say(std::uint64_t k) { return k <= 16 || (k & (k - 1)) == 0; }
} // namespace bw451
namespace rc451 {
inline bool on() {""")

# build: count before any take
sub("    if (at > kBufDw) {\n        g_np_big++;", """    if (bw451::on()) { // exp 0451 (tag bw451): enough free buffers for this build's nested REWINDs, or not now
        std::size_t need = 0, free_n = 0;
        for (std::size_t j = 0; j < np; ++j) need += rwo[j] != ~std::size_t{0} ? 1 : 0;
        if (need != 0) {
            std::lock_guard<std::mutex> lk(g_mu);
            for (std::size_t i = 0; i < rec.pool_lim && i < g_pool_n; ++i) free_n += g_pool[i].busy ? 0 : 1;
            if (free_n < need) {
                const std::uint64_t k = ++bw451::g_put_back;
                if (bw451::say(k))
                    std::fprintf(stderr, "[bc5] exp 0451 (tag bw451): continuation #%llu needs %zu pool buffers for its nested REWINDs, %zu free: not built now, tried again (#%llu)\\n",
                                 static_cast<unsigned long long>(rec.id), need, free_n, static_cast<unsigned long long>(k));
                bw451::t_retry = true;
                return false;
            }
        }
    }
    if (at > kBufDw) {
        g_np_big++;""")
sub("""            g_np_pool++;
            std::fprintf(stderr, "[bc5] exp 0451 (tag rc451): continuation #%llu: a REWIND without VALID at %p +%zu, no pool buffer free: its tail runs as copied\\n",""",
    """            g_np_pool++;
            if (bw451::on()) bw451::g_raced++; // exp 0451 (tag bw451): taken between the count and the take
            std::fprintf(stderr, "[bc5] exp 0451 (tag rc451): continuation #%llu: a REWIND without VALID at %p +%zu, no pool buffer free: its tail runs as copied\\n",""")
sub("            if (!ok) { p->stuck = true; continue; }\n",
    "            if (!ok && bw451::t_retry) { bw451::t_retry = false; continue; } // exp 0451 (tag bw451): due again next round\n"
    "            if (!ok) { p->stuck = true; continue; }\n")

# submit: wait for a buffer
sub("""    if (!rc_r.empty()) { // exp 0451 (tag rc451)
        std::lock_guard<std::mutex> lk(rc451::g_mu);""", """    if (!rc_r.empty()) { // exp 0451 (tag rc451)
        std::unique_lock<std::mutex> lk(rc451::g_mu); // exp 0451 (tag bw451): let go while waiting for a buffer""")
sub("""            const long b = rc451::take(rc451::g_pool_n);
            if (b < 0) { // no buffer: the piece stays as filtered (the old way), its size as it was""", """            long b = rc451::take(rc451::g_pool_n);
            if (b < 0 && bw451::on()) { // exp 0451 (tag bw451): wait for a buffer freed at a job's fence
                const std::uint64_t t0 = pi451::now_ns(), wk = ++bw451::g_sub_waits;
                std::uint64_t next = 100'000'000ull; // lines at 100 ms, 1 s, then every 10 s
                while (b < 0) {
                    lk.unlock();
                    std::this_thread::sleep_for(std::chrono::microseconds(50));
                    lk.lock();
                    b = rc451::take(rc451::g_pool_n);
                    const std::uint64_t w = pi451::now_ns() - t0;
                    if (b < 0 && w >= next) {
                        next = next < 1'000'000'000ull ? 1'000'000'000ull : next + 10'000'000'000ull;
                        std::fprintf(stderr, "[bc5] exp 0451 (tag bw451): a submit waits %.1f ms for a pool buffer (REWIND without VALID at %p +%zu, piece %zu, pool %zu all busy; wait #%llu)\\n",
                                     static_cast<double>(w) / 1e6, static_cast<const void *>(pieces[k].src), rc_r[k], k, rc451::g_pool_n, static_cast<unsigned long long>(wk));
                    }
                }
                const std::uint64_t w = pi451::now_ns() - t0;
                bw451::g_sub_ns += w;
                if (bw451::say(wk))
                    std::fprintf(stderr, "[bc5] exp 0451 (tag bw451): a submit waited %.3f ms for a pool buffer (wait #%llu, %.1f ms in all)\\n", static_cast<double>(w) / 1e6,
                                 static_cast<unsigned long long>(wk), static_cast<double>(bw451::g_sub_ns.load()) / 1e6);
            }
            if (b < 0) { // no buffer: the piece stays as filtered (the old way), its size as it was""")
# a total at a job timeout
sub("    if (r.timed_out && ml451::on()) ml451::dump(); // exp 0451 (tag ml451)\n",
    "    if (r.timed_out && ml451::on()) ml451::dump(); // exp 0451 (tag ml451)\n"
    "    if (r.timed_out && bw451::on())\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag bw451): a job timed out: %llu builds put back for buffers, %llu raced, %llu submit waits (%.1f ms in all); rc451 no-buffer cases %llu\\n\",\n"
    "                     static_cast<unsigned long long>(bw451::g_put_back.load()), static_cast<unsigned long long>(bw451::g_raced.load()), static_cast<unsigned long long>(bw451::g_sub_waits.load()),\n"
    "                     static_cast<double>(bw451::g_sub_ns.load()) / 1e6, static_cast<unsigned long long>(rc451::g_np_pool.load())); // exp 0451 (tag bw451)\n")
open(out, "wb").write(t.encode("utf-8"))
print("bw451b/lb451b: no tail runs as copied (BC5_0451_POOL_WAIT=1); bc5_rk451_where for the host's label-writer catcher")
