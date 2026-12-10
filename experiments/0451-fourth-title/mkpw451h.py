# BC5 exp 0451 (u83, tag pw451): the host part, src/libs/bc5LleAgc.cpp after mkwk451h.py. Normal only.
# usage: python3 -I mkpw451h.py <bc5LleAgc.cpp> <out>
#
# pw451, BC5_0451_CP_WHERE=1 (catcher, off in code): the CP's position at the stop.
# - Why (u82b, 2026-12-09): wg451's record at BC5's submission timeout read CP_IB1_BASE as 0: the helper's quick dump had
#   its fences and header history but no register line (its parallel umr reads, 1 s each, all timed out; 4 of 20 wh451
#   dumps on the box lack them). The gpu-watch dump 7 s later, at the kernel's first line, held the position.
# - With the word:
#   - at the kernel's first line (bc5_wv451_kernel, after its waves) the quick dump again, retried once without the CP
#     registers, then wg451's record from it (CP_STAT, CP_BUSY_STAT, CP_STALLED_STAT1/3, CP_CPF_STALLED_STAT1 and
#     GRBM_STATUS decoded with the bit names wg451 takes from umr's gc_10_1_0.reg; the IB1/IB2 named and walked; with
#     mkpw451b.py an IB1 in the title's memory too, with 16 dwords now and as submitted);
#   - at BC5's record, when its quick dump has no CP registers, the same once more.
#   - bp451's view skips user-data values with bits above 48 set: in u82b all 45 such values were buffer descriptors
#     (stride 1 or 4 in the high word), not pointers. Their count is printed.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")
T = "\t"


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


# 1. wg451's record passes a second time for pw451
sub("static void wg451_at_record(const std::string& quick) {\n",
    "static std::atomic<bool> g_pw451_force {false}; // exp 0451 (u83, tag pw451): its records pass wg451's once\n"
    "static void wg451_at_record(const std::string& quick) {\n")
sub("\tstatic std::atomic<bool> once {false}; // exp 0451 (tag wh451): one record, the watcher's or fr412's\n\tif (once.exchange(true)) return;\n",
    "\tstatic std::atomic<bool> once {false}; // exp 0451 (tag wh451): one record, the watcher's or fr412's\n\tif (!g_pw451_force.load() && once.exchange(true)) return;\n")

# 2. pw451_at, before the watcher's fire
PW = r'''// exp 0451 (u83, tag pw451): see mkpw451h.py
static bool pw451_on() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_CP_WHERE");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
		std::fprintf(stderr, "[bc5] exp 0451 (u83, tag pw451): BC5_0451_CP_WHERE=%d (1: the CP's position named at the kernel's first line, and again at BC5's record when its quick dump had no CP registers; bp451 skips descriptor values)\n", v ? 1 : 0);
		return v;
	}();
	return b;
}
static bool pw451_has_regs(const std::string& q) {
	FILE* f = q.empty() ? nullptr : std::fopen(q.c_str(), "r");
	if (f == nullptr) return false;
	char line[512];
	bool have = false;
	while (std::fgets(line, sizeof line, f) != nullptr)
		if (std::strstr(line, "mmCP_IB1_BUFSZ") != nullptr) have = true;
	std::fclose(f);
	return have;
}
static void pw451_at(const char* why, char tag) {
	static std::atomic<int> done {0}; // one record per trigger: 1 the kernel's first line, 2 BC5's record
	const int   bit  = tag == 'k' ? 1 : 2;
	const char* home = std::getenv("HOME");
	if (!pw451_on() || home == nullptr || (done.fetch_or(bit) & bit) != 0) return;
	std::string q;
	for (int i = 0; i < 2 && q.empty(); i++) { // the helper's register reads can all time out under load: one more try
		const std::string p   = std::string(home) + "/bc5-data/captures/faults/quick-pw451-" + std::to_string(getpid()) + "-" + tag + std::to_string(i) + ".txt";
		const std::string cmd = "sudo -n /usr/local/bin/bc5-gpu-hang-quick > " + p + " 2>&1";
		const double      t0  = timing_now();
		const int         rc  = qk439_run(cmd.c_str(), 6.0);
		const bool        ok  = pw451_has_regs(p);
		std::fprintf(stderr, "[bc5] exp 0451 (u83, tag pw451): at %s: quick dump %d to %s (spawner rc %d, %.1f s): %s\n", why, i, p.c_str(), rc, timing_now() - t0, ok ? "the CP registers read" : "NO CP registers");
		std::fflush(stderr);
		if (ok) q = p;
		else std::this_thread::sleep_for(std::chrono::milliseconds(500));
	}
	if (q.empty()) return;
	g_pw451_force.store(true);
	wg451_at_record(q);
	g_pw451_force.store(false);
	std::fprintf(stderr, "[bc5] exp 0451 (u83, tag pw451): at %s: wg451's record above is this trigger's\n", why);
	std::fflush(stderr);
}
extern "C" void bc5_wg451_fire(const char* why) { // exp 0451 (tag wh451): the backend's watcher or a job timeout
'''
sub("extern \"C\" void bc5_wg451_fire(const char* why) { // exp 0451 (tag wh451): the backend's watcher or a job timeout\n", PW)
sub("\twg451_at_record(wj451_quick(q, rc)); // exp 0451 (tag wj451)\n",
    "\twg451_at_record(wj451_quick(q, rc)); // exp 0451 (tag wj451)\n"
    "\tif (pw451_on() && !pw451_has_regs(q)) pw451_at(\"BC5's record (its quick dump had no CP registers)\", 'r'); // exp 0451 (u83, tag pw451)\n")

# 3. at the kernel's first line, after the waves
sub("// exp 0451 (u82, tag wk451): the backend's kr451 calls this first at the first amdgpu timeout or page fault\n",
    "static void pw451_at(const char* why, char tag); // exp 0451 (u83, tag pw451): defined before bc5_wg451_fire\n"
    "// exp 0451 (u82, tag wk451): the backend's kr451 calls this first at the first amdgpu timeout or page fault\n")
sub("\tcx451_after_waves(path, 9);\n",
    "\tcx451_after_waves(path, 9);\n"
    "\tpw451_at(\"the kernel's first line\", 'k'); // exp 0451 (u83, tag pw451): the CP's position, after the waves\n")

# 4. bp451's view: descriptor values skipped
sub("\tint shown = 0, bad = 0, entries = 0;\n\tfor (const uint64_t p: ptrs) {\n",
    "\tint shown = 0, bad = 0, entries = 0, desc = 0;\n\tfor (const uint64_t p: ptrs) {\n"
    "\t\tif (pw451_on() && (p >> 48u) != 0) { // exp 0451 (u83, tag pw451): a buffer descriptor's dword pair, not a pointer\n"
    "\t\t\tdesc++;\n"
    "\t\t\tcontinue;\n"
    "\t\t}\n")
sub("\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag bp451): view at %s: %zu user-data pointers, %d table entries in the direct range, %d pages whose GPU backing is not the CPU's\\n\", when, ptrs.size(), entries, bad);\n",
    "\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag bp451): view at %s: %zu user-data values (%d descriptors skipped), %d table entries in the direct range, %d pages whose GPU backing is not the CPU's\\n\", when, ptrs.size(), desc, entries, bad);\n")
# pw451_on is used by bp451v above its definition: declare it first
sub("namespace bp451v {\n", "static bool pw451_on(); // exp 0451 (u83, tag pw451)\nnamespace bp451v {\n")

open(out, "wb").write(t.encode("utf-8"))
print("pw451h: the CP's position at the kernel's first line and at BC5's record without CP registers; bp451 skips descriptors (BC5_0451_CP_WHERE)")
