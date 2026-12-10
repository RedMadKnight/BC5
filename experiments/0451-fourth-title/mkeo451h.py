# BC5 exp 0451 (tag eo451): u84's host part, src/libs/bc5LleAgc.cpp (after mkpw451h.py).
# usage: python3 -I mkeo451h.py <bc5LleAgc.cpp> <out>
#
# eo451 (BC5_0451_EOP_COUNT=1, catcher, normal only, compiled out of lean): counts the EOP events BC5 delivers to the
# title, counted where every release-driven EOP enters (eo448_deliver; u84 hooked fire_eop, which the AGC-ident path
# never calls, so it printed nothing). It prints the counts at powers of two and at most once a second while
# they grow. The soft CP knows only compute or gfx (t_compute_ring), not the guest queue.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


# eo451: the EOP events BC5 delivers
sub("static void fire_eop(uint64_t data) {\n\tif (t_compute_ring) {\n",
    "#ifndef BC5_LEAN\n"
    "// exp 0451 (u84, tag eo451): see mkeo451h.py\n"
    "static void eo451_count(bool compute) {\n"
    "\tstatic const bool on = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_EOP_COUNT\");\n"
    "\t\tconst bool  v = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (u84, tag eo451): BC5_0451_EOP_COUNT=%d (1: the EOP events BC5 delivers to the title, compute and gfx, counted)\\n\", v ? 1 : 0);\n"
    "\t\treturn v;\n"
    "\t}();\n"
    "\tif (!on) return;\n"
    "\tstatic std::atomic<uint64_t> n_c {0}, n_g {0}, last_ns {0};\n"
    "\tconst uint64_t k = compute ? ++n_c : ++n_g;\n"
    "\tconst uint64_t ns = static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());\n"
    "\tuint64_t       l  = last_ns.load();\n"
    "\tconst bool     p2 = (k & (k - 1)) == 0;\n"
    "\tif (p2 || (ns - l > 1000000000ull && last_ns.compare_exchange_strong(l, ns)))\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (u84, tag eo451): EOP events delivered: compute %\" PRIu64 \" (each fires A and B), gfx %\" PRIu64 \"; this one %s on thread %d\\n\",\n"
    "\t\t             n_c.load(), n_g.load(), compute ? \"compute\" : \"gfx\", static_cast<int>(gettid()));\n"
    "}\n"
    "#else\n"
    "static inline void eo451_count(bool) {}\n"
    "#endif\n"
    "static void fire_eop(uint64_t data) {\n"
    "\tif (t_compute_ring) {\n")
# u85: count where every release-driven EOP enters (eo448_deliver), not in fire_eop: with the AGC idents (dc439, the
# default) the events go to ae439_fire and fire_eop is never called, so u84's counter printed nothing.
sub("static void eo448_deliver(bool write, uint32_t data_sel, uint64_t a, uint32_t lo, uint32_t hi, std::function<void()> fire) {\n",
    "static void eo448_deliver(bool write, uint32_t data_sel, uint64_t a, uint32_t lo, uint32_t hi, std::function<void()> fire) {\n"
    "\teo451_count(t_compute_ring); // exp 0451 (u85, tag eo451): every release-driven EOP, both delivery paths\n")

open(out, "wb").write(t.encode("utf-8"))
print("eo451h: the EOP events BC5 delivers counted (BC5_0451_EOP_COUNT)")
