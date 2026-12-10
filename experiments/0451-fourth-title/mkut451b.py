# BC5 exp 0451 (tags ut451, rv451): u40's backend part, direct.cpp after mksb451b.py (applied last).
# usage: python3 -I mkut451b.py <direct.cpp after mksb451b.py> <out>
#
# Why (u39, RUNS.md): with a hook value per pool hand-out (gh451) the gfx label still steps back. The older values
# return when the next gfx job runs and are not in that job's scanned image (ml451 still names the freed
# continuation as their last releaser). So the CP runs commands that BC5 neither copied nor scanned.
#
# ut451, BC5_0451_UNSCANNED=1 (catcher, normal only, with BC5_0451_LABEL_MULTI): in ml451's scan of every image BC5
#   runs (job pieces, continuation images), each INDIRECT_BUFFER / INDIRECT_BUFFER_CNST whose target is below BC5's
#   job-slot range (0x1000_0000_0000; the rc451 pool is above it) points into the title's memory, which the CP runs as
#   it is. Each such target is logged (first 64, then at powers of two: the image, piece, offset, target, size, chain
#   or call) and its words, read now, are scanned as kind 'u' (depth up to 3, 64 Ki dwords each): its releases to the
#   listed labels become ml451 sites. A step back whose older value comes from such a target then names it ("title
#   memory reached from") instead of the freed continuation. A count at a job timeout.
# rv451, BC5_0451_REWIND_ALL=1 (fix candidate, the top's): rc451 handles every REWIND, VALID or not, at the submit and
#   in its builds: no REWIND tail is taken from the early copy. Its tail is read when rc451's poller sees VALID (at
#   once when it is already set), the same path as a late VALID.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# ---- switches, before ml451 (after sb451's namespace) ----
sub("} // namespace sb451\n", r"""} // namespace sb451
namespace ut451 { // exp 0451 (tags ut451, rv451): see mkut451b.py
inline bool on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_UNSCANNED");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag ut451): BC5_0451_UNSCANNED=1 (IB targets in the title's memory that the CP runs as they are: logged and scanned for label releases)\n");
        return v;
    }();
    return b;
}
inline bool rv() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_REWIND_ALL");
        std::fprintf(stderr, "[bc5] exp 0451 (tag rv451): BC5_0451_REWIND_ALL=%d (1: every REWIND's tail is read when rc451 sees VALID, none from the early copy)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
struct Tg { std::uint64_t a; std::size_t n, off; bool chain; };
inline std::atomic<std::uint64_t> g_n{0}, g_rel{0};
inline thread_local int t_depth = 0;
} // namespace ut451
""")

# ---- ml451::scan: collect the targets, then scan them after the lock ----
sub("""inline void scan(const std::uint32_t *d, std::size_t n, const std::uint32_t *src, std::size_t src_n, char kind, std::uint64_t id, int ring, bool comp, std::size_t piece) {
    if (!on() || d == nullptr) return;
    start();
    const std::uint64_t tn = lt451::now();
    {
""", """inline void scan(const std::uint32_t *d, std::size_t n, const std::uint32_t *src, std::size_t src_n, char kind, std::uint64_t id, int ring, bool comp, std::size_t piece) {
    if (!on() || d == nullptr) return;
    start();
    const std::uint64_t tn = lt451::now();
    std::vector<ut451::Tg> ut_tg; // exp 0451 (tag ut451): IB targets in the title's memory
    {
""")
sub("""            if (lab >= 0) {
                Site &s = g_site[g_site_n % kSites];
                s.t = tn, s.id = id, s.seq = 0,""", """            if (ut451::on() && type == 3 && (op == 0x3f || op == 0x33) && len >= 4) { // exp 0451 (tag ut451)
                const std::uint64_t ta = (static_cast<std::uint64_t>(d[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 2] & 0xffffu) << 32);
                if (ta != 0 && ta < 0x1000'0000'0000ull) ut_tg.push_back({ta, static_cast<std::size_t>(d[i + 3] & 0xfffffu), i, ((d[i + 3] >> 20) & 1u) != 0});
            }
            if (lab >= 0) {
                if (kind == 'u' && op != 0x3c) ut451::g_rel++; // ut451: a label release found in the title's memory
                Site &s = g_site[g_site_n % kSites];
                s.t = tn, s.id = id, s.seq = 0,""")
sub("    if (src == nullptr || src_n == 0 || src_n > 0xfffffu) return;\n", """    if (!ut_tg.empty() && ut451::t_depth < 3) { // exp 0451 (tag ut451): each target as the CP will run it, now
        ++ut451::t_depth;
        for (const ut451::Tg &u : ut_tg) {
            const std::uint64_t c = ++ut451::g_n;
            const std::size_t m = std::min<std::size_t>(u.n, 65536);
            std::vector<std::uint32_t> g(m);
            const bool ok = m != 0 && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(u.a), m, g.data());
            if (c <= 64 || (c & (c - 1)) == 0)
                std::fprintf(stderr, "[bc5] exp 0451 (tag ut451): %s #%llu (%s ring %d) piece %zu +%zu: %s to the title's memory 0x%llx, %zu dwords, depth %d: %s; the CP runs it as it is (#%llu)\\n",
                             kind == 'j' ? "job" : kind == 'i' ? "in-place piece of job" : kind == 'u' ? "title memory reached from" : "continuation", static_cast<unsigned long long>(id),
                             comp ? "compute" : "gfx", ring, piece, u.off, u.chain ? "a chain" : "a call", static_cast<unsigned long long>(u.a), u.n, ut451::t_depth, ok ? "scanned" : "unreadable",
                             static_cast<unsigned long long>(c));
            if (ok) scan(g.data(), m, nullptr, 0, 'u', id, ring, comp, piece);
        }
        --ut451::t_depth;
    }
    if (src == nullptr || src_n == 0 || src_n > 0xfffffu) return;
""")
# who() and sb451 name kind 'u'
sub("""(s.kind == 'j' ? "job" : s.kind == 'i' ? "in-place piece of job" : "continuation"), static_cast<unsigned long long>(s.id),""",
    """(s.kind == 'j' ? "job" : s.kind == 'i' ? "in-place piece of job" : s.kind == 'u' ? "TITLE MEMORY run as it is, reached from image" : "continuation"), static_cast<unsigned long long>(s.id),""")
sub("""ko == 'j' ? "job" : ko == 'c' ? "continuation" : ko == 'i' ? "in-place piece of job" : "(none kept)",""",
    """ko == 'j' ? "job" : ko == 'c' ? "continuation" : ko == 'i' ? "in-place piece of job" : ko == 'u' ? "TITLE MEMORY run as it is, reached from image" : "(none kept)",""")
sub("""kn == 'j' ? "job" : kn == 'c' ? "continuation" : kn == 'i' ? "in-place piece of job" : "(none kept)",""",
    """kn == 'j' ? "job" : kn == 'c' ? "continuation" : kn == 'i' ? "in-place piece of job" : kn == 'u' ? "TITLE MEMORY run as it is, reached from image" : "(none kept)",""")
# the count at a timeout
sub("    if (r.timed_out && ml451::on()) ml451::dump(); // exp 0451 (tag ml451)\n",
    "    if (r.timed_out && ml451::on()) ml451::dump(); // exp 0451 (tag ml451)\n"
    "    if (r.timed_out && ut451::on())\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag ut451): a job timed out: %llu IB targets in the title's memory met in BC5's images; %llu label releases found in them\\n\",\n"
    "                     static_cast<unsigned long long>(ut451::g_n.load()), static_cast<unsigned long long>(ut451::g_rel.load())); // exp 0451 (tag ut451)\n")

# ---- rv451: every REWIND handled by rc451 ----
sub("        if (type == 3 && ((h >> 8) & 0xff) == 0x59 && len >= 2 && (reinterpret_cast<const volatile std::uint32_t *>(s)[i + 1] & 0x80000000u) == 0) return i;\n",
    "        if (type == 3 && ((h >> 8) & 0xff) == 0x59 && len >= 2 && (ut451::rv() || (reinterpret_cast<const volatile std::uint32_t *>(s)[i + 1] & 0x80000000u) == 0)) return i; // rv451\n")
open(out, "wb").write(t.encode("utf-8"))
print("ut451b/rv451b: IB targets in the title's memory scanned (BC5_0451_UNSCANNED=1); every REWIND through rc451 (BC5_0451_REWIND_ALL=1)")
