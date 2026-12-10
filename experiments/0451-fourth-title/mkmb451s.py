# BC5 exp 0451 (tag mb451): for the SHARED tree, src/libs/bc5LleAgc.cpp. A run-time rule, no per-title word.
# usage: python3 -I mkmb451s.py <bc5LleAgc.cpp> <out>
#
# Why. Module 0011 (backend/kernel-patches/0011-amdgpu-bc5-sh-mem-bases.patch) can program the graphics VMIDs' flat
# apertures to the console's own (bc5_sh_mem_bases=0x80007000: private 0x7000, shared 0x8000). Experiment 0190's
# flat-aperture rewrite (flat_aperture_fix, reached by fp439's piece walk and the top-level scan) turns the console's
# 0x70000000 literal into 0x10000000 and s_brev_b32 1 into 4, i.e. amdgpu's 0x1000/0x2000. On a 0011 boot that sends
# the rewritten programs' stack pushes OUT of the apertures the hardware now has: the waves fault and the job hangs.
#
# What. At the first use, read /sys/module/amdgpu/parameters/bc5_sh_mem_bases:
#   absent or 0          -> amdgpu's apertures: today's behaviour (BC5_DIRECT_FLAT_APERTURE decides);
#   0x20001000           -> amdgpu's apertures set explicitly: today's behaviour;
#   0x80007000           -> the console's apertures: the rewrite's target is the code as it is, so the rewrite is
#                           off (fp439's walk and flat_aperture_fix), whatever BC5_DIRECT_FLAT_APERTURE says;
#   any other value      -> the rewrite cannot target it (s_brev_b32 takes an inline constant): off as well.
# One line on stderr names the choice (normal build only, as every BC5 diagnostic line).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


head = "static void flat_aperture_fix(uint64_t pgm, const bc5::direct::MappingIndex& maps, const char* via = \"the top level\") { // exp 0439 (tag fp439): via\n"
sub(head,
    "// exp 0451 (tag mb451): true when amdgpu's graphics VMIDs do not have amdgpu's own flat apertures (module 0011,\n"
    "// bc5_sh_mem_bases != 0 and != 0x20001000): experiment 0190's rewrite to 0x1000/0x2000 must then stay off; see mkmb451s.py\n"
    "static bool mb451_module_apertures() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tunsigned long long x    = 0;\n"
    "\t\tbool               read = false;\n"
    "\t\tif (FILE* f = std::fopen(\"/sys/module/amdgpu/parameters/bc5_sh_mem_bases\", \"r\"); f != nullptr) {\n"
    "\t\t\tread = std::fscanf(f, \"%llu\", &x) == 1;\n"
    "\t\t\tstd::fclose(f);\n"
    "\t\t}\n"
    "\t\tconst bool off = read && x != 0 && x != 0x20001000ull;\n"
    "#ifndef BC5_LEAN\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag mb451): amdgpu bc5_sh_mem_bases %s0x%llx: %s\\n\", read ? \"\" : \"(absent) \", x,\n"
    "\t\t             !off ? \"amdgpu's apertures, the flat-aperture rewrite as BC5_DIRECT_FLAT_APERTURE says\"\n"
    "\t\t             : x == 0x80007000ull ? \"the console's apertures, the flat-aperture rewrite is off (the programs run unchanged)\"\n"
    "\t\t                                  : \"apertures the rewrite cannot target, the flat-aperture rewrite is off\");\n"
    "#endif\n"
    "\t\treturn off;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "[[maybe_unused]] static const bool g_mb451_logged = mb451_module_apertures(); // exp 0451 (tag mb451): the choice, once at start\n" + head)

sub("\t\tconst char* e = std::getenv(\"BC5_DIRECT_FLAT_APERTURE\");\n"
    "\t\tif (e == nullptr || *e == 0 || std::strcmp(e, \"0\") == 0) return c;\n",
    "\t\tconst char* e = std::getenv(\"BC5_DIRECT_FLAT_APERTURE\");\n"
    "\t\tif (e == nullptr || *e == 0 || std::strcmp(e, \"0\") == 0) return c;\n"
    "\t\tif (mb451_module_apertures()) return c; // exp 0451 (tag mb451): the module's apertures, nothing to rewrite\n")

sub("\t\t\tconst bool  v  = fa != nullptr && *fa != 0 && std::strcmp(fa, \"0\") != 0 && !(e != nullptr && std::strcmp(e, \"0\") == 0);\n",
    "\t\t\tconst bool  v  = fa != nullptr && *fa != 0 && std::strcmp(fa, \"0\") != 0 && !(e != nullptr && std::strcmp(e, \"0\") == 0) &&\n"
    "\t\t\t                 !mb451_module_apertures(); // exp 0451 (tag mb451)\n")

open(out, "wb").write(t.encode("utf-8"))
print("mb451s: the flat-aperture rewrite follows amdgpu's bc5_sh_mem_bases (off on the console's apertures)")
