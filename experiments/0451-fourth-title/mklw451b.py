# BC5 exp 0451 (tag lw451): u29p's backend catcher, after mkrp451b.py (direct.cpp, normal and lean; off by default).
# usage: python3 -I mklw451b.py <direct.cpp after mkrp451b.py> <out>
# BC5_0451_LATE_WRITE=1 (needs BC5_0451_PIECE_DETECT=1): late writes to the commands of the hung job.
#   - pi451 also keeps the job's root (piece 0, the title's own buffer) as BC5 read it, not only the copied pieces.
#   - Each ring's last finished job is kept with its copies (the predecessor), not dropped at its end.
#   - At a job timeout and at a stall: the timed-out job and its ring's predecessor are compared with the guest's words
#     now, and every dword that changed after BC5 read it is listed (up to 48 a piece) with its packet.
# Why: the PS5's CP reads the title's commands when it executes them; BC5 copies them earlier. u29o showed one kind
# of late write (the chain after a REWIND, which rc451 covers). The one-short F956 hangs without rc451's pool-empty
# line (u29e, u29j, u29n) may have another kind; this lists them all for the job that holds the hung wait.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# the switch, inside pi451 after want()
sub("inline bool want() { return detect_on() || inplace_on(); }\n",
    "inline bool want() { return detect_on() || inplace_on(); }\n"
    "inline bool lw_on() { // exp 0451 (tag lw451): BC5_0451_LATE_WRITE, see mklw451b.py\n"
    "    static const bool b = [] {\n"
    "        const bool v = env1(\"BC5_0451_LATE_WRITE\") && detect_on();\n"
    "        if (v) std::fprintf(stderr, \"[bc5] exp 0451 (tag lw451): BC5_0451_LATE_WRITE=1 (the root kept too; each ring's last finished job kept; at a timeout or stall every dword written after BC5 read it, in the hung job and its predecessor)\\n\");\n"
    "        return v;\n"
    "    }();\n"
    "    return b;\n"
    "}\n")

# the full comparison and the predecessors, after stall_all is declared? put before record()
LW = r"""inline std::map<int, Job> g_prev; // exp 0451 (tag lw451): each ring's last finished job, under g_mu
inline std::atomic<std::uint64_t> g_lw_lines{0};
inline void lw_check(const Job &j, const char *when) { // exp 0451 (tag lw451); callers hold g_mu
    std::vector<std::uint32_t> live;
    std::size_t changed = 0, unread = 0, dws = 0, root = 0;
    for (const Snap &s : j.s) {
        root += s.k == 0 ? 1 : 0;
        live.resize(s.n);
        if (!read_safe(s.src, s.n, live.data())) { unread++; continue; }
        if (fnv(live.data(), s.n) == s.hash) continue;
        changed++;
        const double ms = static_cast<double>(now_ns() - s.t_ns) / 1e6;
        if (s.copy.empty()) {
            if (g_lw_lines++ < 3000)
                std::fprintf(stderr, "[bc5] exp 0451 (tag lw451): %s: ring %d seq %llu: piece %u%s depth %d at %p, %zu dwords: changed after BC5 read it (hash only, over the budget), %.3f ms after\n",
                             when, j.ring, static_cast<unsigned long long>(j.seq), s.k, s.k == 0 ? " (root)" : "", s.depth, static_cast<const void *>(s.src), s.n, ms);
            continue;
        }
        std::size_t nd = 0;
        for (std::size_t i = 0; i < s.n; ++i) nd += live[i] != s.copy[i] ? 1 : 0;
        dws += nd;
        if (g_lw_lines++ < 3000)
            std::fprintf(stderr, "[bc5] exp 0451 (tag lw451): %s: ring %d seq %llu: piece %u%s depth %d at %p, %zu dwords: %zu dwords changed after BC5 read it, %.3f ms after%s\n",
                         when, j.ring, static_cast<unsigned long long>(j.seq), s.k, s.k == 0 ? " (root)" : "", s.depth, static_cast<const void *>(s.src), s.n, nd, ms,
                         s.late ? " (copied again late)" : "");
        std::size_t shown = 0;
        for (std::size_t i = 0; i < s.n && shown < 48; ++i) {
            if (live[i] == s.copy[i]) continue;
            shown++;
            std::size_t pkt = 0;
            const std::uint32_t op = op_at(s.copy.data(), s.n, i, pkt);
            if (g_lw_lines++ < 3000)
                std::fprintf(stderr, "[bc5] exp 0451 (tag lw451):   +%zu: 0x%08x -> 0x%08x (packet op 0x%02x at +%zu, its dword %zu)\n", i, s.copy[i], live[i], op, pkt, i - pkt);
        }
    }
    std::fprintf(stderr, "[bc5] exp 0451 (tag lw451): %s: ring %d seq %llu: %zu pieces kept (root %s), %zu changed after BC5 read them (%zu dwords), %zu unreadable\n",
                 when, j.ring, static_cast<unsigned long long>(j.seq), j.s.size(), root != 0 ? "included" : "not kept", changed, dws, unread);
}
inline void lw_hung(const Job &j, const char *when) { // the job and its ring's predecessor
    if (!lw_on()) return;
    char w[160];
    std::snprintf(w, sizeof w, "%s, the job", when);
    lw_check(j, w);
    auto it = g_prev.find(j.ring);
    if (it == g_prev.end() || it->second.s.empty()) {
        std::fprintf(stderr, "[bc5] exp 0451 (tag lw451): %s: ring %d: no finished predecessor kept\n", when, j.ring);
        return;
    }
    std::snprintf(w, sizeof w, "%s, its ring's predecessor", when);
    lw_check(it->second, w);
}
inline void record(int slot, int ring, std::uint64_t seq, std::vector<Snap> &&s) {
"""
sub("inline void record(int slot, int ring, std::uint64_t seq, std::vector<Snap> &&s) {\n", LW)

# at the job's end: a timeout lists in full; a finished job is kept as its ring's predecessor
sub("""    check_job(static_cast<int>(slot), j, timed_out ? "job timed out" : "job done");
    j.live = false;
    j.s.clear();
""", """    check_job(static_cast<int>(slot), j, timed_out ? "job timed out" : "job done");
    if (timed_out) lw_hung(j, "job timed out"); // exp 0451 (tag lw451)
    j.live = false;
    if (lw_on() && !timed_out) { // exp 0451 (tag lw451): kept as its ring's predecessor
        Job &p = g_prev[j.ring];
        p.ring = j.ring, p.seq = j.seq, p.live = false, p.s = std::move(j.s);
    }
    j.s.clear();
""")
sub("""        if (g_jobs[i].live) check_job(static_cast<int>(i), g_jobs[i], "stall");
""", """        if (g_jobs[i].live) {
            check_job(static_cast<int>(i), g_jobs[i], "stall");
            lw_hung(g_jobs[i], "stall"); // exp 0451 (tag lw451)
        }
""")
# the root kept too
sub("        if (k != 0 && pi451::want()) pi_snaps.push_back(pi451::snap(k, pc.depth, pc.src, pc.n)); // exp 0451 (tags pi451, pk451): the chained and called pieces\n",
    "        if ((k != 0 || pi451::lw_on()) && pi451::want()) pi_snaps.push_back(pi451::snap(k, pc.depth, pc.src, pc.n)); // exp 0451 (tags pi451, pk451): the chained and called pieces; lw451: the root too\n")
open(out, "wb").write(t.encode("utf-8"))
print("lw451b: late writes of the hung job and its predecessor listed (BC5_0451_LATE_WRITE=1)")
