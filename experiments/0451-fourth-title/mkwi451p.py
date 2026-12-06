# BC5 exp 0451 (tag wi451): u29h's pthread.cpp part, after mkwd451p.py. Normal only (inside ls451's non-lean block).
# usage: python3 -I mkwi451p.py <src/kernel/pthread.cpp after mkwd451p.py> <out>
# ls451 keeps each guest thread's call in flight; wi451 also keeps the kind of its last call, and the host's sampler
# (mkwi451h.py) reads one thread's state by tid: bc5_wi451_ls(tid, out, n).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("\tstd::atomic<uint64_t> calls {0};\n};\nconstexpr int                 kLs451MaxThr = 2048;\n",
    "\tstd::atomic<uint64_t> calls {0};\n"
    "\tstd::atomic<uint32_t> last_kind {0xffffu}; // exp 0451 (tag wi451): the kind of the last call begun\n"
    "};\nconstexpr int                 kLs451MaxThr = 2048;\n")
sub("\ts->calls.fetch_add(1, std::memory_order_relaxed);\n\ts->kind.store(static_cast<uint32_t>(kind), std::memory_order_release);\n}\n",
    "\ts->calls.fetch_add(1, std::memory_order_relaxed);\n"
    "\ts->last_kind.store(static_cast<uint32_t>(kind), std::memory_order_relaxed); // exp 0451 (tag wi451)\n"
    "\ts->kind.store(static_cast<uint32_t>(kind), std::memory_order_release);\n}\n")
sub("extern \"C\" void bc5_ls451_dump_now(const char* why) { // exp 0451 (tag wd451): see mkwd451p.py\n\tLs451Dump(why, Sy451Ns());\n}\n",
    "extern \"C\" void bc5_ls451_dump_now(const char* why) { // exp 0451 (tag wd451): see mkwd451p.py\n\tLs451Dump(why, Sy451Ns());\n}\n"
    "extern \"C\" int bc5_wi451_ls(int tid, char* out, unsigned long n, unsigned long long* calls) { // exp 0451 (tag wi451)\n"
    "\tconst int m = std::min(g_ls451_nthr.load(std::memory_order_acquire), kLs451MaxThr);\n"
    "\tfor (int i = 0; i < m; i++) {\n"
    "\t\tconst Ls451Thr* s = g_ls451_thr[i].load(std::memory_order_acquire);\n"
    "\t\tif (s == nullptr || s->tid != tid) {\n"
    "\t\t\tcontinue;\n"
    "\t\t}\n"
    "\t\tconst uint32_t k = s->kind.load(), lk = s->last_kind.load();\n"
    "\t\tconst uint64_t c = s->calls.load(), t0 = s->t0.load(), now = Sy451Ns();\n"
    "\t\tif (calls != nullptr) {\n"
    "\t\t\t*calls = c;\n"
    "\t\t}\n"
    "\t\tstd::snprintf(out, n, \"%s: %llu calls; in a call: %s; the last call begun: %s on 0x%llx, %.3f ms ago\", s->name, static_cast<unsigned long long>(c),\n"
    "\t\t              k == 0xffffu ? \"no\" : Ls451Kind(k), lk == 0xffffu ? \"none\" : Ls451Kind(lk), static_cast<unsigned long long>(s->addr.load()),\n"
    "\t\t              t0 == 0 ? -1.0 : static_cast<double>(now - t0) / 1e6);\n"
    "\t\treturn 1;\n"
    "\t}\n"
    "\tstd::snprintf(out, n, \"not a thread ls451 has seen\");\n"
    "\treturn 0;\n"
    "}\n")
open(out, "wb").write(t.encode("utf-8"))
print("wi451p: ls451's last call kind kept; bc5_wi451_ls(tid) for the host's sampler")
