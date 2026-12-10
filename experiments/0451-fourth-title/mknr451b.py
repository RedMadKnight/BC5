# BC5 exp 0451 (tag nr451): u55's backend part, backend/direct.cpp (after mklm451b.py). Switch BC5_0451_INPLACE_NOREPLAY,
# off in code.
# usage: python3 -I mknr451b.py <direct.cpp> <out>
# u54: the host soft CP replayed in-place pieces on the CPU after the GPU had run them, because its "already ran"
# check (rk451) only applies when the submit left GPU marks. The late replay wrote flip labels again (67 writes,
# 5 steps back) and the title stopped at 43 s. On the console a packet runs once, on the GPU.
# Here, once ip448 has decided which pieces run in place, each piece's command range is recorded (or dropped when it
# is copied this time); bc5_nr451_inplace(p) tells the host's replay that the packet at p ran in place, so it is not
# executed again. With the switch unset the function returns 0 and nothing changes.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("namespace rk451 { // exp 0451 (tag rk451): see mkrk451b.py\n",
    "namespace nr451 { // exp 0451 (tag nr451): see mknr451b.py; the pieces that ran in place, by command range\n"
    "inline bool on() {\n"
    "    static const bool v = [] {\n"
    "        const char *e = std::getenv(\"BC5_0451_INPLACE_NOREPLAY\");\n"
    "        const bool b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag nr451): BC5_0451_INPLACE_NOREPLAY=%d (in-place pieces are not replayed on the CPU)\\n\", b ? 1 : 0);\n"
    "        return b;\n"
    "    }();\n"
    "    return v;\n"
    "}\n"
    "inline std::mutex g_mu;\n"
    "inline std::map<const std::uint32_t *, std::size_t> g_in; // piece start -> dwords, under g_mu\n"
    "inline std::atomic<std::uint64_t> g_set{0}, g_drop{0}, g_hits{0};\n"
    "inline void note(const std::uint32_t *src, std::size_t n, bool in) {\n"
    "    std::lock_guard lk(g_mu);\n"
    "    if (in) { g_in[src] = n; g_set++; }\n"
    "    else if (g_in.erase(src) != 0) g_drop++;\n"
    "}\n"
    "} // namespace nr451\n"
    "extern \"C\" int bc5_nr451_inplace(const std::uint32_t *p) { // exp 0451 (tag nr451): the host's replay asks\n"
    "    if (!nr451::on()) return 0;\n"
    "    std::lock_guard lk(nr451::g_mu);\n"
    "    auto it = nr451::g_in.upper_bound(p);\n"
    "    if (it == nr451::g_in.begin()) return 0;\n"
    "    --it;\n"
    "    if (p >= it->first + it->second) return 0;\n"
    "    const std::uint64_t h = ++nr451::g_hits;\n"
    "    if ((h & (h - 1)) == 0)\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag nr451): %llu packets skipped by the CPU replay (ran in place); pieces recorded %llu, dropped %llu, held %zu\\n\",\n"
    "                     static_cast<unsigned long long>(h), static_cast<unsigned long long>(nr451::g_set.load()),\n"
    "                     static_cast<unsigned long long>(nr451::g_drop.load()), nr451::g_in.size());\n"
    "    return 1;\n"
    "}\n"
    "namespace rk451 { // exp 0451 (tag rk451): see mkrk451b.py\n")
sub("        ip_in += now_in;\n",
    "        ip_in += now_in;\n"
    "        if (nr451::on()) // exp 0451 (tag nr451): the decision is final here\n"
    "            for (std::size_t k = 1; k < pieces.size(); ++k) nr451::note(pieces[k].src, pieces[k].n, inplace[k] != 0);\n")

open(out, "wb").write(t.encode("utf-8"))
print("nr451b: in-place pieces recorded for the host's replay")
