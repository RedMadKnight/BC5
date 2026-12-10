# BC5 exp 0451 (tag jm451): u45's backend part, direct.cpp after mkbw451b.py (applied last). Host part: mkjm451h.py.
# usage: python3 -I mkjm451b.py <direct.cpp after mkbw451b.py> <out>
#
# Why (u44, RUNS.md): with rv451 off, 442 of the replay's 512+ CPU writes of the label were RELEASE_MEMs the GPU had
# run from the job copy, in buffers the job's marks (as the host's slot holds them when the replay runs) do not cover;
# they were the step backs' older values. rk451 (u43) covers only rc451's continuation images.
#
# jm451, BC5_0451_JOB_MARKS_ALL=1 (fix, normal and lean; off unless "1"; needs BC5_0451_REPLAY_GPU_DONE=1, whose
# registry and host query it uses): every piece the job copy carries (the IB's targets and chained segments, as
# collected at the submit) registers its guest address with the offsets that survived the filter into the job copy
# (the same executed_offsets_of as the job's own marks). The soft CP's replay then treats a packet in such a piece as
# GPU-run whatever path copied it and whatever the slot's marks hold. A packet the filter NOP'd stays a host write.
# The newest registration of a guest address wins; a buffer the title reuses is registered again by the job that
# carries it next. The registry keeps the last 65,536 pieces (16,384 before).
# bc5_rk451_where now tells the two kinds apart for lb451: 1/0 a continuation piece run/filtered, 11/10 a job piece.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("struct E { std::size_t n = 0; std::vector<std::uint8_t> done; std::uint64_t gen = 0; };",
    "struct E { std::size_t n = 0; std::vector<std::uint8_t> done; std::uint64_t gen = 0; bool job = false; }; // job: jm451's")
sub("inline void reg(const std::uint32_t *src, std::size_t n, const std::vector<std::uint32_t> &ex) {\n    E e;\n",
    "inline void reg(const std::uint32_t *src, std::size_t n, const std::vector<std::uint32_t> &ex, bool job = false) {\n    E e;\n    e.job = job;\n")
sub("    while (g_order.size() > 16384) {", "    while (g_order.size() > 65536) { // exp 0451 (tag jm451): 16384 before")
sub("    return it->second.done[static_cast<std::size_t>(p - it->first)] != 0 ? 1 : 0;\n}\nnamespace bw451",
    "    return (it->second.done[static_cast<std::size_t>(p - it->first)] != 0 ? 1 : 0) + (it->second.job ? 10 : 0); // jm451: 10/11 a job piece\n}\n"
    "namespace jm451 { // exp 0451 (tag jm451): see mkjm451b.py\n"
    "inline bool on() {\n"
    "    static const bool b = [] {\n"
    "        const bool v = pi451::env1(\"BC5_0451_JOB_MARKS_ALL\") && rk451::on();\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag jm451): BC5_0451_JOB_MARKS_ALL=%d (1: every piece of a job copy registered with what the GPU runs, for the soft CP's replay; needs BC5_0451_REPLAY_GPU_DONE=1)\\n\", v ? 1 : 0);\n"
    "        return v;\n"
    "    }();\n"
    "    return b;\n"
    "}\n"
    "inline std::atomic<std::uint64_t> g_reg{0};\n"
    "} // namespace jm451\n"
    "namespace bw451")
sub("        r.nested.push_back({reinterpret_cast<std::uint64_t>(pc.src),\n                            static_cast<std::uint32_t>(pc.n), std::move(ex)});\n",
    "        if (jm451::on()) { rk451::reg(pc.src, pc.n, ex, true); jm451::g_reg++; } // exp 0451 (tag jm451): what the job copy runs of this piece\n"
    "        r.nested.push_back({reinterpret_cast<std::uint64_t>(pc.src),\n                            static_cast<std::uint32_t>(pc.n), std::move(ex)});\n")
open(out, "wb").write(t.encode("utf-8"))
print("jm451b: every job piece registered with its GPU-run packets for the soft CP (BC5_0451_JOB_MARKS_ALL=1)")
