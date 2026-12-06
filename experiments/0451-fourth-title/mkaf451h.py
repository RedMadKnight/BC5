# BC5 exp 0451 (tag af451): u29j's bc5LleAgc part, after mkwj451h.py. Normal only, under BC5_0451_AMM_FAIL=1.
# usage: python3 -I mkaf451h.py <src/libs/bc5LleAgc.cpp after mkwj451h.py> <out>
# fw451's deferral delay: when the title's end-of-call flush leaves a chain open (fw451), the slot keeps the time; the
# next submit of that slot that takes the flush lock reports how long the chain stayed open (count, average, longest;
# the first 16 and every power of two, and a line every 64).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("\tuint32_t                     paf448_flight = 0; // exp 0448 (tag paf448): chain submits of this slot between taking the segments and adding the marks (under mu)\n",
    "\tuint32_t                     paf448_flight = 0; // exp 0448 (tag paf448): chain submits of this slot between taking the segments and adding the marks (under mu)\n"
    "#ifndef BC5_LEAN\n"
    "\tstd::atomic<int64_t>         af451_open_ns {0}; // exp 0451 (tag af451): when fw451 left this slot's chain open (0: not open)\n"
    "#endif\n")

sub("static std::atomic<uint64_t> g_fw451_skips {0}; // exp 0451 (tag fw451)\n",
    "static std::atomic<uint64_t> g_fw451_skips {0}; // exp 0451 (tag fw451)\n"
    "#ifndef BC5_LEAN\n"
    "static bool af451_on() { // exp 0451 (tag af451): BC5_0451_AMM_FAIL (also libAmpr's catcher)\n"
    "\tstatic const bool b = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_AMM_FAIL\");\n"
    "\t\treturn e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t}();\n"
    "\treturn b;\n"
    "}\n"
    "static int64_t af451_ns() {\n"
    "\treturn std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();\n"
    "}\n"
    "static std::atomic<uint64_t> g_af451_dn {0}, g_af451_dsum {0}, g_af451_dmax {0};\n"
    "static void af451_delay(int64_t ns, int why, bool foreign) { // the chain fw451 left open is submitted now\n"
    "\tconst uint64_t d = static_cast<uint64_t>(ns > 0 ? ns : 0), k = ++g_af451_dn;\n"
    "\tg_af451_dsum += d;\n"
    "\tfor (uint64_t o = g_af451_dmax.load(); d > o && !g_af451_dmax.compare_exchange_weak(o, d);) {}\n"
    "\tif (k <= 16 || (k & (k - 1)) == 0 || k % 64 == 0)\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag af451): a chain fw451 left open was submitted after %.3f ms (by %s, why %d); %\" PRIu64 \" so far, average %.3f ms, longest %.3f ms\\n\",\n"
    "\t\t             static_cast<double>(d) / 1e6, foreign ? \"another thread\" : \"the title's call\", why, k, static_cast<double>(g_af451_dsum.load()) / 1e6 / static_cast<double>(k),\n"
    "\t\t             static_cast<double>(g_af451_dmax.load()) / 1e6);\n"
    "}\n"
    "#endif\n")

# the skip keeps the time (the first skip of an open chain only)
sub("\t\t\tchainwd_wake();\n\t\t\treturn;\n\t\t}\n\t} else {\n\t\torder.lock();\n\t}\n",
    "#ifndef BC5_LEAN\n"
    "\t\t\tif (af451_on()) { int64_t z = 0; s.af451_open_ns.compare_exchange_strong(z, af451_ns()); } // exp 0451 (tag af451)\n"
    "#endif\n"
    "\t\t\tchainwd_wake();\n\t\t\treturn;\n\t\t}\n\t} else {\n\t\torder.lock();\n\t}\n"
    "#ifndef BC5_LEAN\n"
    "\tif (const int64_t af451_t0 = s.af451_open_ns.exchange(0); af451_t0 != 0) af451_delay(af451_ns() - af451_t0, why, foreign); // exp 0451 (tag af451)\n"
    "#endif\n")
open(out, "wb").write(t.encode("utf-8"))
print("af451h: fw451's deferral delay (an open chain's time to its submit)")
