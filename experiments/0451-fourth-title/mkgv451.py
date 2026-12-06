# BC5 exp 0451 (tag gv451): catchers for the fourth title's wrong-data crash, libAmpr side (normal only, off unless
# BC5_0451_GV=1). Build u12 = u11 + this + mkgv451g.py (bc5LleAgc.cpp) + mkgv451l.py (runtimeLinker.cpp).
# usage: python3 -I mkgv451.py <src/libs/libAmpr.cpp after mkrw451.py> <out>
#
# What it logs (stderr, "[bc5] exp 0451 (tag gv451):"):
#  1. Submit-side watch. Every read and AMM command whose target overlaps BC5_0451_WATCH_RANGE (lo-hi, hex; default
#     8600000000-8610000000) is logged when it is SUBMITTED (seq, kind, file id, offset, size, thread) and kept in a
#     ring. When it runs it is marked; a failed one is logged. At the crash: the ones submitted and never run, and
#     the ones that failed.
#  2. Ignored or refused. Counts, with the first lines of each: every non-OK result written back to the title
#     (SetSubmissionResult, WriteResult), and the values of every argument BC5's recorders take and do not use
#     (the read family's two words after the buffer, the submit calls' flags, a write-address flag word, the time
#     counter writes that write 0). The counts are listed at the crash.
#  3. The crash's pointer chain. BC5_0451_CHAIN=<a>,<b>,<c> (hex; no default, nothing is read without it): obj is
#     [rdx+a], and also rsi-c; its field +b holds the array that becomes r8, with a u16 count at +c and a u16
#     capacity at +c+2. The offsets come from our own reading of the title's code, kept outside git. At the crash:
#     obj, the field, the count, the array's first entries, and which logged read or AMM command last covered each.
#  4. The watched VAs over time. A thread reads BC5_0451_WATCH_VA's words (rw451's list) every millisecond and logs
#     each change with the time and the newest read that covers it, and each read that covers a watched VA logs the
#     word just before it runs. Together: whether the title's array was there before the read that put the file's
#     bytes in its place, or never written at all.
#  5. The GPU side of the watched VAs (bc5_gv451_gpu_map, mkgv451g.py) at each AMM command over one and at the crash.
# Reads guest memory only through process_vm_readv on this process (an unmapped address is an error, not a fault).
import re
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub('#include "bc5/env_rule.hpp" // exp 0419: the one reading rule\n',
    '#include "bc5/env_rule.hpp" // exp 0419: the one reading rule\n#include <sys/uio.h> // exp 0451 (tag gv451): process_vm_readv\n')

# --- AprShared: the switch, the counts, the results written back
sub("""#endif
static int ResolveOnePath(const char* guest_path, uint32_t* id, uint64_t* size) {""", """#endif
#ifndef BC5_LEAN // exp 0451 (tag gv451): BC5_0451_GV=1, see mkgv451.py
static bool Gv451On() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_GV");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag gv451): BC5_0451_GV=1 (submit-side watch, ignored arguments and refused results, the crash's pointer chain, the watched VAs over time, their GPU side)\\n");
		return b;
	}();
	return v;
}
static std::mutex                      g_gv451_count_mu;
static std::map<std::string, uint64_t> g_gv451_counts;
static void Gv451Count(const std::string& what) { // the first 8 of each kind are logged, all are counted
	uint64_t n = 0;
	{
		std::lock_guard lk(g_gv451_count_mu);
		if (g_gv451_counts.size() >= 512 && g_gv451_counts.find(what) == g_gv451_counts.end()) {
			n = ++g_gv451_counts["(more kinds than 512)"];
			return;
		}
		n = ++g_gv451_counts[what];
	}
	if (n <= 8) std::fprintf(stderr, "[bc5] exp 0451 (tag gv451): %s (#%" PRIu64 ")\\n", what.c_str(), n);
}
static void Gv451Result(const char* where, int32_t rc, uint32_t off) {
	if (!Gv451On() || rc == 0) return;
	char b[160];
	std::snprintf(b, sizeof b, "non-OK result 0x%08x written back by %s (error offset 0x%x)", static_cast<unsigned>(rc), where, off);
	Gv451Count(b);
}
static void Gv451Args(const char* fn, std::initializer_list<uint64_t> a) {
	if (!Gv451On()) return;
	std::string s = std::string(fn) + " takes and does not use:";
	for (const auto v: a) {
		char b[24];
		std::snprintf(b, sizeof b, " 0x%" PRIx64, v);
		s += b;
	}
	if (a.size() == 0) s += " (the value it should write; it writes 0)";
	Gv451Count(s);
}
static void Gv451DumpCounts() {
	std::lock_guard lk(g_gv451_count_mu);
	std::fprintf(stderr, "[bc5] exp 0451 (tag gv451): %zu kinds of ignored arguments and refused results:\\n", g_gv451_counts.size());
	for (const auto& [k, n]: g_gv451_counts) std::fprintf(stderr, "[bc5] exp 0451 (tag gv451):   %8" PRIu64 " x %s\\n", n, k.c_str());
}
#endif
static int ResolveOnePath(const char* guest_path, uint32_t* id, uint64_t* size) {""")
sub("""static void SetSubmissionResult(uint32_t submission_id, int32_t execution_result,
                                uint32_t error_offset) {
""", """static void SetSubmissionResult(uint32_t submission_id, int32_t execution_result,
                                uint32_t error_offset) {
#ifndef BC5_LEAN
	Gv451Result("SetSubmissionResult", execution_result, error_offset); // exp 0451 (tag gv451)
#endif
""")
sub("""static int WriteResult(void* result, int32_t execution_result = 0, uint32_t error_offset = 0) {
	if (result == nullptr) {
		return OK;
	}
""", """static int WriteResult(void* result, int32_t execution_result = 0, uint32_t error_offset = 0) {
	if (result == nullptr) {
		return OK;
	}
#ifndef BC5_LEAN
	Gv451Result("WriteResult", execution_result, error_offset); // exp 0451 (tag gv451)
#endif
""")

# --- the recorders' unused arguments: name them and count their values
ARGS = ["AprCommandBufferReadFile", "AprCommandBufferReadFileGather", "AprCommandBufferReadFileScatter",
        "AprCommandBufferReadFileGatherScatter", "AprCommandBufferResetGatherScatterState", "CommandBufferWriteAddress",
        "CommandBufferWriteCounterOnCompletion", "CommandBufferWriteAddressFromTimeCounter",
        "CommandBufferWriteAddressFromTimeCounterOnCompletion", "CommandBufferWriteKernelEventQueue",
        "AmmSubmitCommandBuffer", "AmmSubmitCommandBufferAndGetId", "AmmSubmitCommandBufferAndGetResult"]
for fn in ARGS:
    m = re.search(r"KYTY_SYSV_ABI " + fn + r"\(([^)]*)\)\s*\{", t)
    assert m and len(re.findall(r"KYTY_SYSV_ABI " + fn + r"\(", t)) == 1, fn
    params = m.group(1).split(",")
    names, k = [], 0
    for i, p in enumerate(params):
        q = p.strip()
        if re.fullmatch(r"(const )?(u?int(8|16|32|64)_t|void\s*\*)", q):
            params[i] = p.rstrip() + " gv451_a%d" % k
            names.append("static_cast<uint64_t>(reinterpret_cast<uintptr_t>(gv451_a%d))" % k if "*" in q else "static_cast<uint64_t>(gv451_a%d)" % k)
            k += 1
    timecounter = "TimeCounter" in fn
    assert names or timecounter, fn
    head = m.group(0).replace(m.group(1), ",".join(params), 1)
    body_start = t.index("PRINT_NAME();", m.end())
    assert body_start - m.end() < 40, fn
    unused = " ".join("(void)gv451_a%d;" % i for i in range(k)) or "// (no named argument)"
    call = "\n#ifndef BC5_LEAN\n\tAprShared::Gv451Args(\"%s\", {%s}); // exp 0451 (tag gv451)\n#else\n\t%s\n#endif" % (
        fn, ", ".join(names), unused)
    t = t[:m.start()] + head + t[m.end():body_start] + "PRINT_NAME();" + call + t[body_start + len("PRINT_NAME();"):]

# --- forward declarations (defined after rw451's block)
sub("""extern "C" void bc5_rw451_crash(unsigned long r8, unsigned long fault);
#endif
""", """extern "C" void bc5_rw451_crash(unsigned long r8, unsigned long fault);
static void Gv451Submit(uint64_t cb, const CommandBufferState& state); // exp 0451 (tag gv451)
static void Gv451BeforeRead(uint64_t destination, uint64_t size);
static void Gv451Ran(uint64_t record_offset, uint64_t destination, uint64_t size, uint32_t kind, int rc, bool submitted);
static void Gv451RanAmm(const CommandBufferState::AmmMapCommand& c, int result, bool submitted);
#endif
""")
sub("""	Ex451Submit(command_buffer, state, submission_id, result_ptr, amm_only); // exp 0451 (tag ex451)
""", """	Ex451Submit(command_buffer, state, submission_id, result_ptr, amm_only); // exp 0451 (tag ex451)
	Gv451Submit(command_buffer, state);                                       // exp 0451 (tag gv451)
""")
# the parallel reads
sub("""			uint64_t bytes_read = 0;
			results[k]          = ReadHostFileToGuest(""", """			uint64_t bytes_read = 0;
#ifndef BC5_LEAN
			Gv451BeforeRead(command.destination, command.size); // exp 0451 (tag gv451)
#endif
			results[k]          = ReadHostFileToGuest(""")
sub("""			Rw451Read(command.file_id, command.file_offset, command.size, command.destination, "parallel"); // exp 0451 (tag rw451)
""", """			Rw451Read(command.file_id, command.file_offset, command.size, command.destination, "parallel"); // exp 0451 (tag rw451)
			Gv451Ran(command.record_offset, command.destination, command.size, 0xffffu, results[k], true);   // exp 0451 (tag gv451)
""")
# the ordered reads
sub("""				int result = OK;
				if (prefetched) {""", """#ifndef BC5_LEAN
				Gv451BeforeRead(command.destination, command.size); // exp 0451 (tag gv451)
#endif
				int result = OK;
				if (prefetched) {""")
sub("""				Rw451Read(command.file_id, command.file_offset, command.size, command.destination, ""); // exp 0451 (tag rw451)
""", """				Rw451Read(command.file_id, command.file_offset, command.size, command.destination, ""); // exp 0451 (tag rw451)
				Gv451Ran(command.record_offset, command.destination, command.size, 0xffffu, result, true);  // exp 0451 (tag gv451)
""")
# the AMM commands: the runner's, and the set-buffer map's (not a submitted command)
sub("""				Rw451Amm(command, result); // exp 0451 (tag rw451)
""", """				Rw451Amm(command, result); // exp 0451 (tag rw451)
				Gv451RanAmm(command, result, true); // exp 0451 (tag gv451)
""")
sub("""\n		Rw451Amm(command, result); // exp 0451 (tag rw451)
""", """\n		Rw451Amm(command, result); // exp 0451 (tag rw451)
		Gv451RanAmm(command, result, false); // exp 0451 (tag gv451)
""")

# --- the definitions, after rw451's block
sub("""	std::fflush(stderr);
}
#endif

} // namespace Ampr
""", """	std::fflush(stderr);
}
// exp 0451 (tag gv451): see mkgv451.py
extern "C" void bc5_gv451_gpu_map(unsigned long long va, char* out, unsigned long n); // bc5LleAgc.cpp
static bool Gv451Safe(uint64_t va, void* out, size_t n) { // an unmapped address is an error here, not a fault
	struct iovec l {out, n}, r {reinterpret_cast<void*>(va), n};
	return process_vm_readv(getpid(), &l, 1, &r, 1, 0) == static_cast<ssize_t>(n);
}
static uint64_t Gv451Q(uint64_t va) {
	uint64_t v = ~0ull;
	if (!Gv451Safe(va, &v, sizeof v)) v = ~1ull; // ~1: unreadable
	return v;
}
static double Gv451T() {
	static const auto t0 = std::chrono::steady_clock::now();
	return std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
}
struct Gv451Range {
	uint64_t lo = 0x8600000000ull, hi = 0x8610000000ull;
};
static const Gv451Range& Gv451Rng() {
	static const Gv451Range v = [] {
		Gv451Range  r;
		const char* e = std::getenv("BC5_0451_WATCH_RANGE");
		if (e != nullptr && e[0] != 0) {
			char* end = nullptr;
			r.lo      = std::strtoull(e, &end, 16);
			if (end != nullptr && *end == '-') r.hi = std::strtoull(end + 1, nullptr, 16);
		}
		std::fprintf(stderr, "[bc5] exp 0451 (tag gv451): submit-side watch 0x%" PRIx64 "-0x%" PRIx64 "\\n", r.lo, r.hi);
		return r;
	}();
	return v;
}
struct Gv451Ent {
	uint64_t seq = 0, cb = 0, rec = 0, dest = 0, size = 0, foff = 0;
	double   t = 0, t_ran = 0;
	uint32_t file = 0, kind = 0; // kind 0xffff: a read, else the AMM kind
	int32_t  rc  = 0;
	uint8_t  st  = 0; // 0 submitted, not run; 1 ran; 2 ran and failed
	char     thr[16] = {};
};
constexpr size_t             GV451_N = size_t {1} << 17u;
static std::mutex            g_gv451_mu;
static std::vector<Gv451Ent> g_gv451_ring(GV451_N);
static uint64_t              g_gv451_n = 0, g_gv451_lines = 0;
static bool Gv451In(uint64_t a, uint64_t s) {
	const auto& r = Gv451Rng();
	return a < r.hi && a + (s == 0 ? 1 : s) > r.lo;
}
static const char* Gv451Kind(uint32_t k) {
	static const char* n[] = {"MapAuto", "MapDirect", "Unmap", "MapAsPrt", "UnmapToPrt", "AllocatePaForPrt", "RemapIntoPrt", "Remap", "MultiMap", "ModifyProtect", "ModifyMtypeProtect"};
	return k == 0xffffu ? "read" : (k < 11 ? n[k] : "AMM?");
}
static bool Gv451Line() { return ++g_gv451_lines <= 20000 || (g_gv451_lines & (g_gv451_lines - 1)) == 0; } // under g_gv451_mu
static void Gv451Poller();
static void Gv451Submit(uint64_t cb, const CommandBufferState& state) {
	if (!AprShared::Gv451On()) return;
	static std::once_flag once;
	std::call_once(once, [] { std::thread(Gv451Poller).detach(); });
	char thr[16] = "?";
	pthread_getname_np(pthread_self(), thr, sizeof thr);
	const double now = Gv451T();
	std::lock_guard lk(g_gv451_mu);
	auto add = [&](uint64_t rec, uint64_t dest, uint64_t size, uint64_t foff, uint32_t file, uint32_t kind) {
		Gv451Ent& e = g_gv451_ring[g_gv451_n++ % GV451_N];
		e           = Gv451Ent {g_gv451_n, cb, rec, dest, size, foff, now, 0, file, kind, 0, 0, {}};
		std::memcpy(e.thr, thr, sizeof thr);
		if (Gv451Line())
			std::fprintf(stderr, "[bc5] exp 0451 (tag gv451): t %.6f submit #%" PRIu64 " %s file 0x%08x +0x%" PRIx64 " size 0x%" PRIx64 " -> 0x%016" PRIx64 " (cb 0x%" PRIx64 " rec 0x%" PRIx64 ") on '%s'\\n", now,
			             e.seq, Gv451Kind(kind), file, foff, size, dest, cb, rec, thr);
	};
	for (const auto& c: state.read_file_commands)
		if (c.record_offset < state.write_offset && Gv451In(c.destination, c.size)) add(c.record_offset, c.destination, c.size, c.file_offset, c.file_id, 0xffffu);
	for (const auto& m: state.amm_map_commands)
		if (m.record_offset < state.write_offset && Gv451In(m.va, m.size)) add(m.record_offset, m.va, m.size, m.dmem_offset, 0, static_cast<uint32_t>(m.kind));
}
static void Gv451Ran(uint64_t rec, uint64_t dest, uint64_t size, uint32_t kind, int rc, bool submitted) {
	if (!AprShared::Gv451On() || !Gv451In(dest, size)) return;
	const double now = Gv451T();
	std::lock_guard lk(g_gv451_mu);
	const uint64_t  span = std::min<uint64_t>(g_gv451_n, GV451_N);
	Gv451Ent*       hit  = nullptr;
	for (uint64_t i = 0; i < span && submitted; i++) { // the oldest unrun entry with the same command
		Gv451Ent& e = g_gv451_ring[(g_gv451_n - 1 - i) % GV451_N];
		if (e.st == 0 && e.rec == rec && e.dest == dest && e.size == size && e.kind == kind) hit = &e;
	}
	if (hit != nullptr) hit->st = rc == 0 ? 1 : 2, hit->rc = rc, hit->t_ran = now;
	if ((rc != 0 || (hit == nullptr && submitted)) && Gv451Line())
		std::fprintf(stderr, "[bc5] exp 0451 (tag gv451): t %.6f ran %s -> 0x%016" PRIx64 " size 0x%" PRIx64 " rec 0x%" PRIx64 " = 0x%08x; %s\\n", now, Gv451Kind(kind), dest, size, rec,
		             static_cast<unsigned>(rc), hit != nullptr ? "its submit is logged" : "NO SUBMIT ENTRY for it");
}
static void Gv451RanAmm(const CommandBufferState::AmmMapCommand& c, int result, bool submitted) {
	if (!AprShared::Gv451On()) return;
	Gv451Ran(c.record_offset, c.va, c.size, static_cast<uint32_t>(c.kind), result, submitted);
	for (const auto w: Rw451Watch()) {
		if (w < c.va || w - c.va >= c.size) continue;
		char g[320];
		bc5_gv451_gpu_map(w, g, sizeof g);
		std::fprintf(stderr, "[bc5] exp 0451 (tag gv451): t %.6f after AMM %s va 0x%016" PRIx64 " size 0x%" PRIx64 " (%s) -> 0x%08x: 0x%" PRIx64 ": %s\\n", Gv451T(), Gv451Kind(static_cast<uint32_t>(c.kind)), c.va,
		             c.size, submitted ? "submitted" : "set-buffer map", static_cast<unsigned>(result), w, g);
	}
}
static void Gv451BeforeRead(uint64_t dest, uint64_t size) {
	if (!AprShared::Gv451On()) return;
	for (const auto w: Rw451Watch()) {
		if (w < dest || w - dest >= size) continue;
		std::fprintf(stderr, "[bc5] exp 0451 (tag gv451): t %.6f before the read -> 0x%016" PRIx64 " size 0x%" PRIx64 " on '%s': 0x%" PRIx64 " holds 0x%016" PRIx64 "\\n", Gv451T(), dest, size, Rw451Thread().c_str(), w,
		             Gv451Q(w));
	}
}
static std::string Gv451Cover(uint64_t a) { // the newest logged commands over a, newest first (under g_gv451_mu)
	std::string    s;
	int            k    = 0;
	const uint64_t span = std::min<uint64_t>(g_gv451_n, GV451_N);
	for (uint64_t i = 0; i < span && k < 4; i++) {
		const Gv451Ent& e = g_gv451_ring[(g_gv451_n - 1 - i) % GV451_N];
		if (a < e.dest || a - e.dest >= e.size) continue;
		char b[256];
		std::snprintf(b, sizeof b, "\\n[bc5] exp 0451 (tag gv451):       #%" PRIu64 " %s file 0x%08x +0x%" PRIx64 " (byte +0x%" PRIx64 ") -> 0x%" PRIx64 " size 0x%" PRIx64 " submitted t %.6f %s t %.6f rc 0x%x on '%s'", e.seq,
		              Gv451Kind(e.kind), e.file, e.foff, e.kind == 0xffffu ? e.foff + (a - e.dest) : 0, e.dest, e.size, e.t, e.st == 0 ? "NOT RUN" : (e.st == 1 ? "ran" : "FAILED"), e.t_ran,
		              static_cast<unsigned>(e.rc), e.thr);
		s += b, k++;
	}
	return s.empty() ? std::string(" none logged") : s;
}
static void Gv451Poller() { // the watched words every millisecond: each change with its time
	std::vector<uint64_t> w = Rw451Watch(), last(w.size(), ~3ull);
	for (uint64_t lines = 0;; std::this_thread::sleep_for(std::chrono::milliseconds(1))) {
		for (size_t i = 0; i < w.size(); i++) {
			const uint64_t v = Gv451Q(w[i]);
			if (v == last[i]) continue;
			if (++lines <= 4000) {
				std::lock_guard lk(g_gv451_mu);
				std::fprintf(stderr, "[bc5] exp 0451 (tag gv451): t %.6f watched 0x%" PRIx64 " 0x%016" PRIx64 " -> 0x%016" PRIx64 "; newest commands over it:%s\\n", Gv451T(), w[i], last[i], v, Gv451Cover(w[i]).c_str());
			}
			last[i] = v;
		}
	}
}
extern "C" void bc5_gv451_crash(unsigned long rdx, unsigned long rsi, unsigned long r8, unsigned long fault) {
	if (!AprShared::Gv451On()) return;
	std::fprintf(stderr, "[bc5] exp 0451 (tag gv451): crash t %.6f on '%s': rdx 0x%lx rsi 0x%lx r8 0x%lx fault 0x%lx\\n", Gv451T(), Rw451Thread().c_str(), rdx, rsi, r8, fault);
	std::unique_lock lk(g_gv451_mu, std::defer_lock);
	for (int i = 0; i < 100 && !lk.try_lock(); i++) std::this_thread::sleep_for(std::chrono::milliseconds(5));
	const bool locked = lk.owns_lock();
	auto       place  = [&](const char* what, uint64_t a) {
        char b[160], g[320];
        Rw451Backing(a, b, sizeof b);
        bc5_gv451_gpu_map(a, g, sizeof g);
        std::fprintf(stderr, "[bc5] exp 0451 (tag gv451):   %s 0x%016" PRIx64 " holds 0x%016" PRIx64 "; %s; %s; commands over it:%s\\n", what, a, Gv451Q(a), b, g,
                     locked ? Gv451Cover(a).c_str() : " (the ring's lock stayed busy)");
	};
	uint64_t    ca = 0, cb = 0, cc = 0; // BC5_0451_CHAIN, see mkgv451.py
	const char* ce = std::getenv("BC5_0451_CHAIN");
	if (ce != nullptr && std::sscanf(ce, "%" SCNx64 ",%" SCNx64 ",%" SCNx64, &ca, &cb, &cc) != 3) ca = cb = cc = 0;
	const bool     chain   = cc != 0;
	const uint64_t objs[2] = {chain && rdx != 0 ? Gv451Q(rdx + ca) : 0, chain && rsi >= cc ? rsi - cc : 0};
	for (int k = 0; k < 2; k++) {
		const uint64_t obj = objs[k];
		if (obj == 0 || obj == ~1ull || (k == 1 && obj == objs[0])) continue;
		uint16_t cnt = 0, cap = 0;
		const bool ok = Gv451Safe(obj + cc, &cnt, 2) && Gv451Safe(obj + cc + 2u, &cap, 2);
		const uint64_t arr = Gv451Q(obj + cb);
		std::fprintf(stderr, "[bc5] exp 0451 (tag gv451):  obj 0x%016" PRIx64 " (%s): array 0x%016" PRIx64 " count %u capacity %u%s\\n", obj, k == 0 ? "[rdx+a]" : "rsi-c", arr,
		             static_cast<unsigned>(cnt), static_cast<unsigned>(cap), ok ? "" : " (unreadable)");
		place("obj", obj);
		place("its field +b", obj + cb);
		if (arr != ~1ull && arr != 0) {
			place("the array", arr);
			for (unsigned i = 0; i < std::min<unsigned>(cnt, 8u); i++) {
				const uint64_t e = Gv451Q(arr + 8u * i);
				std::fprintf(stderr, "[bc5] exp 0451 (tag gv451):    [%u] 0x%016" PRIx64 " -> +0x10 holds 0x%016" PRIx64 "\\n", i, e, e == ~1ull ? ~1ull : Gv451Q(e + 0x10u));
			}
		}
	}
	if (r8 != 0) place("r8", r8);
	for (const auto w: Rw451Watch()) place("watched", w);
	if (locked) {
		uint64_t       pend = 0, fail = 0;
		const uint64_t span = std::min<uint64_t>(g_gv451_n, GV451_N);
		for (uint64_t i = span; i-- > 0;) {
			const Gv451Ent& e = g_gv451_ring[(g_gv451_n - 1 - i) % GV451_N];
			if (e.st == 1) continue;
			const bool p = e.st == 0;
			if ((p ? ++pend : ++fail) <= 64)
				std::fprintf(stderr, "[bc5] exp 0451 (tag gv451):  %s #%" PRIu64 " %s file 0x%08x +0x%" PRIx64 " -> 0x%016" PRIx64 " size 0x%" PRIx64 " submitted t %.6f on '%s' rc 0x%x\\n",
				             p ? "SUBMITTED, NEVER RAN" : "FAILED", e.seq, Gv451Kind(e.kind), e.file, e.foff, e.dest, e.size, e.t, e.thr, static_cast<unsigned>(e.rc));
		}
		std::fprintf(stderr, "[bc5] exp 0451 (tag gv451):  %" PRIu64 " commands in the watch range logged (ring %zu): %" PRIu64 " submitted and never ran, %" PRIu64 " failed\\n", g_gv451_n, GV451_N, pend, fail);
	}
	AprShared::Gv451DumpCounts();
	std::fflush(stderr);
}
#endif

} // namespace Ampr
""")
open(out, "wb").write(t.encode("utf-8"))
print("gv451: submit-side watch, ignored arguments and results, the crash chain, the watched VAs over time (off unless BC5_0451_GV=1)")
