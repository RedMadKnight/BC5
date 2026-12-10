# BC5 exp 0451 (u82, tags wk451, bp451 view): src/libs/bc5LleAgc.cpp, after mkbp451h.py. Normal only.
# usage: python3 -I mkwk451h.py <bc5LleAgc.cpp> <out>
#
# wk451, BC5_0451_WAVES_KERNEL=1 (catcher, off in code): the waves first at the stop.
# - Why: every wave capture (wv451 at sw451's stall, we451 at the watchdog / wh451 / fr412 records) shares one "once" flag
#   (g_we451_done). In u79b the recovered 5-s gap at t ~41 s spent it with 0 waves, so the shader faults at t 97 had none.
# - With the word: the shared flag allows 3 captures, and bc5_wv451_kernel(why), which the backend's kr451 calls FIRST at
#   the first amdgpu ring timeout or page fault (mkbv451b.py), takes one more of its own (its own once).
# bp451 view (BC5_0451_BUILD_PRODUCERS_LOG=1, the u82 catcher): for the build's user-data pointers (SET_SH_REG to
#   COMPUTE_USER_DATA_0/1, SH 0x240/0x241) and the 64-bit entries of each table that point into the 0x10'0000'0000 to
#   0x11'0000'0000 direct range (the build's buffers live there), each page's GPU backing against its CPU backing
#   (bc5_bv451_backing, mkbv451b.py: BC5's import of the page against /proc/self/maps), the first mismatching page, and
#   the flat aperture each pointer takes under the module's bc5_sh_mem_bases (shared base bits 31:16, private 15:0 as
#   the top 16 address bits; TODO(verify) the field layout against Mesa gfx10.json SH_MEM_BASES). At the first 4 builds,
#   then every 256th, and at the stop (bc5_bp451_stall, called by kr451 after its waves).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")
T = "\t"


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


# 1. the shared once flag: 3 captures with the word
sub("static std::atomic<bool> g_we451_done {false};\n",
    "static std::atomic<bool> g_we451_done {false};\n"
    "static bool wk451_on() { // exp 0451 (u82, tag wk451): BC5_0451_WAVES_KERNEL\n"
    + T + "static const bool v = [] {\n"
    + T + T + "const char* e = std::getenv(\"BC5_0451_WAVES_KERNEL\");\n"
    + T + T + "const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    + T + T + "std::fprintf(stderr, \"[bc5] exp 0451 (tag wk451): BC5_0451_WAVES_KERNEL=%d (1: 3 wave captures at stalls instead of 1, and one first at the first amdgpu timeout or page fault)\\n\", b ? 1 : 0);\n"
    + T + T + "return b;\n"
    + T + "}();\n"
    + T + "return v;\n"
    "}\n"
    "static std::atomic<int> g_wk451_n {0};\n"
    "static bool we451_spent() { return wk451_on() ? g_wk451_n.fetch_add(1) >= 3 : g_we451_done.exchange(true); } // exp 0451 (u82, tag wk451)\n")
sub("if (wv && home != nullptr && !g_we451_done.exchange(true)) { // exp 0451 (tag we451): once\n",
    "if (wv && home != nullptr && !we451_spent()) { // exp 0451 (tag we451): once; u82 (tag wk451): 3 with BC5_0451_WAVES_KERNEL=1\n")
sub("\tif (!wv || home == nullptr || g_we451_done.exchange(true)) return;\n",
    "\tif (!wv || home == nullptr || we451_spent()) return; // exp 0451 (u82, tag wk451)\n")

# 2. the kernel record's own capture, after wf451_waves
sub("\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag we451): at %s: waves to %s (spawner rc %d, %.1f s)\\n\", why, path, rc, timing_now() - t0);\n"
    "\tstd::fflush(stderr);\n"
    "\tcx451_after_waves(path, 0);\n"
    "}\n",
    "\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag we451): at %s: waves to %s (spawner rc %d, %.1f s)\\n\", why, path, rc, timing_now() - t0);\n"
    "\tstd::fflush(stderr);\n"
    "\tcx451_after_waves(path, 0);\n"
    "}\n"
    "// exp 0451 (u82, tag wk451): the backend's kr451 calls this first at the first amdgpu timeout or page fault\n"
    "extern \"C\" void bc5_wv451_kernel(const char* why) {\n"
    + T + "static std::atomic<bool> once {false};\n"
    + T + "const char* home = std::getenv(\"HOME\");\n"
    + T + "if (!wk451_on() || home == nullptr || once.exchange(true)) return;\n"
    + T + "char              path[256];\n"
    + T + "const std::time_t tt = std::time(nullptr);\n"
    + T + "std::tm           tmv {};\n"
    + T + "localtime_r(&tt, &tmv);\n"
    + T + "std::snprintf(path, sizeof path, \"%s/bc5-data/captures/faults/wv451-%04d%02d%02d-%02d%02d%02d-%d-k.txt\", home, tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday, tmv.tm_hour, tmv.tm_min,\n"
    + T + "              tmv.tm_sec, static_cast<int>(getpid()));\n"
    + T + "const std::string f   = path;\n"
    + T + "const std::string cmd = \"date +%H:%M:%S.%N > \" + f + \"; sudo -n /usr/bin/umr -O halt_waves bits -wa gfx_0.0.0 >> \" + f + \" 2>&1; date +%H:%M:%S.%N >> \" + f;\n"
    + T + "const double t0 = timing_now();\n"
    + T + "const int    rc = qk439_run(cmd.c_str(), 15.0);\n"
    + T + "std::fprintf(stderr, \"[bc5] exp 0451 (tag wk451): at %s: waves to %s (spawner rc %d, %.1f s)\\n\", why != nullptr ? why : \"?\", path, rc, timing_now() - t0);\n"
    + T + "std::fflush(stderr);\n"
    + T + "cx451_after_waves(path, 9);\n"
    "}\n")

# 3. bp451's view check of the build's user-data pointers
VIEW = r'''extern "C" __attribute__((weak)) int bc5_bv451_backing(uint64_t a, char* out, size_t n); // exp 0451 (u82, tag bv451): mkbv451b.py
namespace bp451v {
static std::mutex            g_mu;
static std::vector<uint64_t> g_last; // the last build's user-data pointers
static bool read8(uint64_t a, uint64_t* v) {
	struct iovec l {v, 8}, r {reinterpret_cast<void*>(a), 8};
	return process_vm_readv(getpid(), &l, 1, &r, 1, 0) == 8;
}
static const char* aperture(uint64_t a) {
	static const unsigned long long b = [] {
		unsigned long long x = 0;
		if (FILE* f = std::fopen("/sys/module/amdgpu/parameters/bc5_sh_mem_bases", "r"); f != nullptr) {
			if (std::fscanf(f, "%llu", &x) != 1) x = 0;
			std::fclose(f);
		}
		return x;
	}();
	const uint64_t top = a >> 48u;
	if (b != 0 && top == ((b >> 16u) & 0xffffu)) return "the shared (LDS) aperture";
	if (b != 0 && top == (b & 0xffffu)) return "the private aperture";
	return "global memory";
}
static void page(uint64_t a, const char* what, int* shown, int* bad) {
	char s[600] = "";
	const int r = bc5_bv451_backing != nullptr ? bc5_bv451_backing(a & ~0xfffull, s, sizeof s) : -1;
	if (r == 0) (*bad)++;
	if ((*shown)++ < 24 || r == 0)
		std::fprintf(stderr, "[bc5] exp 0451 (tag bp451): view: %s 0x%llx (%s): %s\n", what, static_cast<unsigned long long>(a), aperture(a), r < 0 ? "no backing check (bc5_bv451_backing absent)" : s);
}
static void check(const std::vector<uint64_t>& ptrs, const char* when) {
	int shown = 0, bad = 0, entries = 0;
	for (const uint64_t p: ptrs) {
		page(p, "user-data pointer", &shown, &bad);
		for (int k = 0; k < 32; k++) {
			uint64_t v = 0;
			if (!read8(p + 8ull * k, &v)) break;
			if (v < 0x1000000000ull || v >= 0x1100000000ull) continue;
			entries++;
			page(v, "table entry", &shown, &bad);
		}
	}
	std::fprintf(stderr, "[bc5] exp 0451 (tag bp451): view at %s: %zu user-data pointers, %d table entries in the direct range, %d pages whose GPU backing is not the CPU's\n", when, ptrs.size(), entries, bad);
	std::fflush(stderr);
}
} // namespace bp451v
extern "C" void bc5_bp451_stall(const char* why) { // exp 0451 (u82, tag bp451): the backend's kr451, after its waves
	std::vector<uint64_t> v;
	{
		std::lock_guard lk(bp451v::g_mu);
		v = bp451v::g_last;
	}
	if (!v.empty()) bp451v::check(v, why != nullptr ? why : "the stop");
}
namespace bp451 {
'''
sub("namespace bp451 {\n", VIEW)
sub("\tuint32_t ind = 0, zero = 0, huge = 0, first_at = 0;\n",
    "\tuint32_t ind = 0, zero = 0, huge = 0, first_at = 0;\n"
    "\tstd::vector<uint64_t> ud; // exp 0451 (u82, tag bp451): COMPUTE_USER_DATA_0/1 pointers\n"
    "\tuint32_t ud_hi = 0;\n")
sub("\t\tif (op == 0x3cu && len >= 7 && ((p[1] >> 4u) & 1u) != 0) {\n",
    "\t\tif (op == 0x76u && len >= 3 && (p[1] & 0xffffu) == 0x240u) { // SET_SH_REG COMPUTE_USER_DATA_0 (and _1)\n"
    "\t\t\tif (len >= 4) ud_hi = p[3];\n"
    "\t\t\tconst uint64_t a = p[2] | (static_cast<uint64_t>(ud_hi) << 32u);\n"
    "\t\t\tif (a != 0 && ud.size() < 16 && std::find(ud.begin(), ud.end(), a & ~1ull) == ud.end()) ud.push_back(a & ~1ull);\n"
    "\t\t}\n"
    "\t\tif (op == 0x3cu && len >= 7 && ((p[1] >> 4u) & 1u) != 0) {\n")
sub("\tif (pr) std::fprintf(stderr, \"[bc5] exp 0451 (tag bp451): build #%llu (%u dwords, %u WRITE_DATA destinations, ring %d seq %llu): %u indirect dispatches",
    "\t{\n"
    "\t\tstd::lock_guard lk(bp451v::g_mu);\n"
    "\t\tbp451v::g_last = ud;\n"
    "\t}\n"
    "\tif (k <= 4 || (k & 255u) == 0) {\n"
    "\t\tchar when[96];\n"
    "\t\tstd::snprintf(when, sizeof when, \"build #%llu's submit\", static_cast<unsigned long long>(k));\n"
    "\t\tstd::thread([ud, w = std::string(when)] { bp451v::check(ud, w.c_str()); }).detach(); // off the submit thread: the device lock is not this thread's\n"
    "\t}\n"
    "\tif (pr) std::fprintf(stderr, \"[bc5] exp 0451 (tag bp451): build #%llu (%u dwords, %u WRITE_DATA destinations, ring %d seq %llu): %u indirect dispatches")

open(out, "wb").write(t.encode("utf-8"))
print("wk451h: waves first at the kernel's stop (BC5_0451_WAVES_KERNEL); bp451's GPU/CPU view of the build's pointers")
