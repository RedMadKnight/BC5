# BC5 exp 0451 (tag ns451): u71's backend part, backend/direct.cpp (after mkrn451b.py).
# usage: python3 -I mkns451b.py <direct.cpp> <out>
#
# u70a/u69a: every step-back of the trace label is a CPU write by bc5-cq0 at SoftCp::write_timestamp_or_data
# (bc5LleAgc.cpp:2155, DATA_SEL 1). That is the soft CP's replay of a dcb performing a RELEASE_MEM that lies in a
# piece which a GPU job ran in place (lb451: "in no buffer the job's marks cover; in no registered piece"). nr451's
# per-job marks only reach the replay of the job that ran the piece. When another job's replay walks the same guest
# words, they are performed a second time on the CPU, earlier or later than the GPU's own write.
# ns451 (BC5_0451_REPLAY_INPLACE_ANY=1, off in code): a registry of the guest pieces whose latest submit decision
# was "in place", by address range, for every job. bc5_ns451_inplace(p) tells the host's replay that the packet at p
# is run by the GPU from the title's memory, so the replay never performs it. The rule is decided by the piece's
# in-place status at post time. The latest decision wins: a later copy of the same piece takes it out of the
# registry, because a copy is covered by that job's own marks.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


sub("namespace rk451 { // exp 0451 (tag rk451): see mkrk451b.py\n",
    "namespace ns451 { // exp 0451 (tag ns451): see mkns451b.py; guest pieces whose latest decision was in place\n"
    "inline bool on() {\n"
    "    static const bool b = [] {\n"
    "        const char *e = std::getenv(\"BC5_0451_REPLAY_INPLACE_ANY\");\n"
    "        const bool v = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag ns451): BC5_0451_REPLAY_INPLACE_ANY=%d (1: no host replay performs a packet of a guest piece the GPU runs in place, whichever job ran it)\\n\", v ? 1 : 0);\n"
    "        return v;\n"
    "    }();\n"
    "    return b;\n"
    "}\n"
    "struct E { std::size_t n = 0; std::uint64_t gen = 0; };\n"
    "inline std::mutex g_mu;\n"
    "inline std::map<const std::uint32_t *, E> g_in; // under g_mu: piece start -> dwords\n"
    "inline std::deque<std::pair<const std::uint32_t *, std::uint64_t>> g_order; // under g_mu\n"
    "inline std::uint64_t g_gen = 0; // under g_mu\n"
    "inline std::atomic<std::uint64_t> g_set{0}, g_out{0}, g_hits{0};\n"
    "inline void note(const std::uint32_t *src, std::size_t n, bool in) {\n"
    "    std::lock_guard<std::mutex> lk(g_mu);\n"
    "    if (!in) { if (g_in.erase(src) != 0) g_out++; return; }\n"
    "    E e; e.n = n, e.gen = ++g_gen;\n"
    "    g_in[src] = e;\n"
    "    g_order.push_back({src, e.gen});\n"
    "    g_set++;\n"
    "    while (g_order.size() > 65536) {\n"
    "        const auto [s, g] = g_order.front();\n"
    "        g_order.pop_front();\n"
    "        auto it = g_in.find(s);\n"
    "        if (it != g_in.end() && it->second.gen == g) g_in.erase(it);\n"
    "    }\n"
    "}\n"
    "} // namespace ns451\n"
    "// the host's soft CP: 1 when the packet at p lies in a guest piece whose latest submit ran it in place on the GPU\n"
    "extern \"C\" int bc5_ns451_inplace(const std::uint32_t *p) {\n"
    "    if (!ns451::on()) return 0;\n"
    "    std::lock_guard<std::mutex> lk(ns451::g_mu);\n"
    "    auto it = ns451::g_in.upper_bound(p);\n"
    "    if (it == ns451::g_in.begin()) return 0;\n"
    "    --it;\n"
    "    if (p < it->first || p >= it->first + it->second.n) return 0;\n"
    "    const std::uint64_t h = ++ns451::g_hits;\n"
    "    if (h <= 8 || (h & (h - 1)) == 0)\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag ns451): replay packet at %p (op 0x%x) is in a piece run in place: not performed on the CPU (#%llu; pieces in %llu, taken out by a copy %llu, held %zu)\\n\",\n"
    "                     static_cast<const void *>(p), (*p >> 8) & 0xffu, static_cast<unsigned long long>(h), static_cast<unsigned long long>(ns451::g_set.load()),\n"
    "                     static_cast<unsigned long long>(ns451::g_out.load()), ns451::g_in.size());\n"
    "    return 1;\n"
    "}\n"
    "namespace rk451 { // exp 0451 (tag rk451): see mkrk451b.py\n")
sub("        ip_in += now_in;\n",
    "        ip_in += now_in;\n"
    "        if (ns451::on()) // exp 0451 (tag ns451): the decision is final here\n"
    "            for (std::size_t k = 1; k < pieces.size(); ++k) ns451::note(pieces[k].src, pieces[k].n, inplace[k] != 0);\n")

open(out, "wb").write(t.encode("utf-8"))
print("ns451b: in-place pieces registered for every replay")
