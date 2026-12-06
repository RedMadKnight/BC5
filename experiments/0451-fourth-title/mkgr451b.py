# BC5 exp 0451 (tag gr451): u29n's backend part, after mkwi451b.py (direct.cpp, normal and lean).
# usage: python3 -I mkgr451b.py <direct.cpp after mkwi451b.py> <out>
# bc5_gr451_waiting_ms(): how long the oldest REWIND that rc451 holds has waited for the title's VALID (0: none).
# The flip gate (fg451, mkgr451h.py) reads it: while the GPU waits for the title, the gate must not hold the title.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("} // namespace rc451\n",
    "} // namespace rc451\n"
    "// exp 0451 (tag gr451): the age in ms of the oldest rc451 record still waiting for the title's VALID (0: none)\n"
    "extern \"C\" unsigned long long bc5_gr451_waiting_ms() {\n"
    "    if (!rc451::on()) return 0;\n"
    "    const std::uint64_t now = pi451::now_ns();\n"
    "    std::uint64_t oldest = 0;\n"
    "    std::lock_guard<std::mutex> lk(rc451::g_mu);\n"
    "    for (const auto &p : rc451::g_recs)\n"
    "        if (!p->done && !p->stuck && p->rt_seen == 0 && p->t_reg != 0 && now > p->t_reg) oldest = std::max(oldest, now - p->t_reg);\n"
    "    return oldest / 1'000'000ull;\n"
    "}\n")
open(out, "wb").write(t.encode("utf-8"))
print("gr451b: bc5_gr451_waiting_ms (rc451's oldest REWIND waiting for VALID)")
