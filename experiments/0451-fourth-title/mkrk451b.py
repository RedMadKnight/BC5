# BC5 exp 0451 (tag rk451): u43's backend part, direct.cpp after mkhw451b.py (applied last). The host part is
# mkrk451h.py (src/libs/bc5LleAgc.cpp).
# usage: python3 -I mkrk451b.py <direct.cpp after mkhw451b.py> <out>
#
# Why (u42b, RUNS.md): every CPU write of the gfx label came from bc5-cq0, the soft CP's host replay of the job's dcb,
# behind the GPU; each step back's older value was one of them. The soft CP replays each buffer after its job's fence
# and skips the packets the GPU ran (the marks: the job's executed offsets, executed_offsets_of over the job copy, per
# piece). rc451 takes a REWIND tail out of the job copy (a hook and NOPs stand there) and runs it on the GPU from a
# continuation image. The job's marks therefore say "not run" for every tail packet, and the replay performs the tail's
# RELEASE_MEM, WRITE_DATA and waits again on the CPU, after the GPU already wrote newer values. The console has one CP:
# every write happens once, in order.
#
# rk451, BC5_0451_REPLAY_GPU_DONE=1 (fix, normal and lean; off unless "1"): each piece rc451 filters into a
# continuation image registers its guest words and the offsets of its packets that survived the filter
# (executed_offsets_of, the same rule as the job's marks), keyed by the piece's guest address. The host's soft CP asks
# bc5_rk451_done(packet) for a packet its job marks call not run: a packet in a continuation image that the GPU runs
# is not performed again. A packet the filter took off the GPU (NOP'd in the image) stays a host write, as before.
# The last 16,384 pieces are kept (a newer build of the same guest address replaces the older).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("namespace rc451 {\ninline bool on() {", r"""namespace rk451 { // exp 0451 (tag rk451): see mkrk451b.py
inline bool on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_REPLAY_GPU_DONE");
        std::fprintf(stderr, "[bc5] exp 0451 (tag rk451): BC5_0451_REPLAY_GPU_DONE=%d (1: the soft CP's replay does not perform again the packets rc451's continuation images run on the GPU)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
struct E { std::size_t n = 0; std::vector<std::uint8_t> done; std::uint64_t gen = 0; };
inline std::mutex g_mu;
inline std::map<const std::uint32_t *, E> g_e; // under g_mu
inline std::deque<std::pair<const std::uint32_t *, std::uint64_t>> g_order; // under g_mu
inline std::uint64_t g_gen = 0;
inline std::atomic<std::uint64_t> g_reg{0}, g_hit{0};
inline void reg(const std::uint32_t *src, std::size_t n, const std::vector<std::uint32_t> &ex) {
    E e;
    e.n = n, e.done.assign(n, 0);
    for (const std::uint32_t o : ex) if (o < n) e.done[o] = 1;
    std::lock_guard<std::mutex> lk(g_mu);
    e.gen = ++g_gen;
    g_e[src] = std::move(e);
    g_order.push_back({src, g_gen});
    while (g_order.size() > 16384) {
        const auto [s, g] = g_order.front();
        g_order.pop_front();
        auto it = g_e.find(s);
        if (it != g_e.end() && it->second.gen == g) g_e.erase(it);
    }
    g_reg++;
}
} // namespace rk451
// the host's soft CP: 1 when the packet at p is in a continuation image the GPU runs (it must not run again on the CPU)
extern "C" int bc5_rk451_done(const std::uint32_t *p) {
    if (!rk451::on()) return 0;
    std::lock_guard<std::mutex> lk(rk451::g_mu);
    auto it = rk451::g_e.upper_bound(p);
    if (it == rk451::g_e.begin()) return 0;
    --it;
    if (p < it->first || p >= it->first + it->second.n) return 0;
    const int d = it->second.done[static_cast<std::size_t>(p - it->first)] != 0 ? 1 : 0;
    if (d) {
        const std::uint64_t k = ++rk451::g_hit;
        if (k <= 8 || (k & (k - 1)) == 0)
            std::fprintf(stderr, "[bc5] exp 0451 (tag rk451): replay packet at %p (op 0x%x) ran in a continuation image on the GPU: not performed again (#%llu; %llu pieces registered)\n",
                         static_cast<const void *>(p), (*p >> 8) & 0xffu, static_cast<unsigned long long>(k), static_cast<unsigned long long>(rk451::g_reg.load()));
    }
    return d;
}
namespace rc451 {
inline bool on() {""")
sub("""        policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(live.data(), pc.n), std::span<std::uint32_t>(img.data() + (off[j] - kD), pc.n), o, st);
    }
""", """        policy::filter(policy::Policy::builtin(), std::span<const std::uint32_t>(live.data(), pc.n), std::span<std::uint32_t>(img.data() + (off[j] - kD), pc.n), o, st);
        if (rk451::on()) { // exp 0451 (tag rk451): what of this piece the GPU runs, for the soft CP's replay
            std::vector<std::uint32_t> ex;
            executed_offsets_of(std::span<const std::uint32_t>(live.data(), pc.n), img.data() + (off[j] - kD), ex);
            rk451::reg(pc.src, pc.n, ex);
        }
    }
""")
open(out, "wb").write(t.encode("utf-8"))
print("rk451b: continuation pieces registered with their GPU-run packets for the soft CP (BC5_0451_REPLAY_GPU_DONE=1)")
