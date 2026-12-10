# BC5 exp 0451 (tag nr451, per job): u56's backend part, backend/direct.cpp (after mklm451b.py; in place of
# mknr451b.py). Switch BC5_0451_INPLACE_NOREPLAY, off in code.
# usage: python3 -I mknr451c.py <direct.cpp> <out>
# u55's nr451 (mknr451b.py) kept an address registry of in-place pieces. The top's order: per job instead.
# Every piece of a job already goes back to the host in the submit's result (r.nested: source, dwords, executed
# offsets), and the host turns each entry into a GPU mark carried with THAT job's CPU replay (set_gpu_executed).
# The offsets are those of the piece's filtered copy: a packet the filter changed or dropped is "not executed", so
# the replay performs it (u54: the late RELEASE_MEMs, "changed by the filter"). For a piece that ran in place the
# GPU ran the title's own words, every packet. So once ip448's decision is final, each in-place piece's entry in
# r.nested is marked whole. No registry, no address reuse across jobs; the marks die with the job's replay.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("        ip_in += now_in;\n",
    "        ip_in += now_in;\n"
    "        { // exp 0451 (tag nr451, per job): see mknr451c.py; an in-place piece ran whole, in this job\n"
    "            static const bool nr = [] {\n"
    "                const char *e = std::getenv(\"BC5_0451_INPLACE_NOREPLAY\");\n"
    "                const bool b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "                std::fprintf(stderr, \"[bc5] exp 0451 (tag nr451): BC5_0451_INPLACE_NOREPLAY=%d (per job: in-place pieces marked whole in the job's result, not replayed on the CPU)\\n\", b ? 1 : 0);\n"
    "                return b;\n"
    "            }();\n"
    "            static std::atomic<std::uint64_t> nr_pieces{0}, nr_missing{0}, nr_jobs{0};\n"
    "            if (nr && now_in != 0) {\n"
    "                for (std::size_t k = 1; k < pieces.size(); ++k) {\n"
    "                    if (!inplace[k]) continue;\n"
    "                    const auto a = reinterpret_cast<std::uint64_t>(pieces[k].src);\n"
    "                    const auto n = static_cast<std::uint32_t>(pieces[k].n);\n"
    "                    bool found = false;\n"
    "                    for (auto &nb : r.nested) {\n"
    "                        if (nb.cpu_addr != a || nb.num_dwords != n) continue;\n"
    "                        nb.executed_offsets.resize(n);\n"
    "                        for (std::uint32_t o = 0; o < n; ++o) nb.executed_offsets[o] = o;\n"
    "                        found = true;\n"
    "                    }\n"
    "                    if (found) nr_pieces++;\n"
    "                    else nr_missing++;\n"
    "                }\n"
    "                const std::uint64_t j = ++nr_jobs;\n"
    "                if ((j & (j - 1)) == 0)\n"
    "                    std::fprintf(stderr, \"[bc5] exp 0451 (tag nr451): %llu jobs: %llu in-place pieces marked whole in their job's result, %llu not found in it\\n\",\n"
    "                                 static_cast<unsigned long long>(j), static_cast<unsigned long long>(nr_pieces.load()), static_cast<unsigned long long>(nr_missing.load()));\n"
    "            }\n"
    "        }\n")

open(out, "wb").write(t.encode("utf-8"))
print("nr451c: in-place pieces marked whole in their job's result (per job)")
