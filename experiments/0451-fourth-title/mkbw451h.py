# BC5 exp 0451 (tag lb451): u44's host part, src/libs/bc5LleAgc.cpp after mkrk451h.py. The backend part: mkbw451b.py.
# usage: python3 -I mkbw451h.py <src/libs/bc5LleAgc.cpp after mkrk451h.py> <out>
#
# Why (u43, RUNS.md): with rk451 the step backs are gone, but bc5-cq0's replays still wrote the gfx label 131 times
# (p109: about 190 WRITE_DATA, releases and 64-bit waits per 10 s on the CPU). The top: name them; they should only be
# the filter's off-GPU cases.
#
# lb451, BC5_0451_LABEL_WRITERS=1 (catcher, normal only; the addresses are BC5_0451_HOST_WATCH's): in the soft CP's
# execute(), each packet the replay performs on the CPU (not GPU-run by the job's marks or rk451) that writes one of
# the watched words (WRITE_DATA, RELEASE_MEM, COPY_DATA, ATOMIC_MEM) is logged with:
#   - the replay's kind (dcb, hib, cc) and whether it has marks;
#   - where the packet sits: in a buffer the job's marks cover (so the filter took it off the GPU there), in a piece
#     rc451 registered (bc5_rk451_where: 0 filtered off, 1 run on the GPU, which rk451 should have skipped), or in
#     neither (a buffer no GPU image carries);
#   - the packet's fields (RELEASE_MEM event, data/int/dst sel; WRITE_DATA dst sel, engine) and dwords.
# First 64, then powers of two; a count per class at the powers of two.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("static void atomic_mem(const uint32_t* p) {\n", r"""#ifndef BC5_LEAN // exp 0451 (tag lb451): see mkbw451h.py
extern "C" __attribute__((weak)) int bc5_rk451_where(const uint32_t* p);
struct Lb451 { uint64_t a[4] = {}; size_t n = 0; bool on = false; };
static const Lb451& lb451_cfg() {
	static const Lb451 c = [] {
		Lb451 x;
		const char* w = std::getenv("BC5_0451_LABEL_WRITERS");
		if (w == nullptr || std::strcmp(w, "1") != 0) return x;
		const char* p = std::getenv("BC5_0451_HOST_WATCH");
		while (p != nullptr && *p != 0 && x.n < 4) {
			char* end = nullptr;
			const uint64_t v = std::strtoull(p, &end, 16) & ~3ull;
			if (end == p) break;
			if (v != 0) x.a[x.n++] = v;
			if (*end != ',') break;
			p = end + 1;
		}
		x.on = x.n != 0;
		std::fprintf(stderr, "[bc5] exp 0451 (tag lb451): BC5_0451_LABEL_WRITERS=1: %zu watched words; every replay packet performed on the CPU that writes one is named\n", x.n);
		return x;
	}();
	return c;
}
static std::atomic<uint64_t> g_lb451_n {0};
static std::mutex            g_lb451_mu;
static std::map<std::string, uint64_t> g_lb451_cls;
static void lb451_note(const uint32_t* buf, uint32_t i, uint32_t op, const uint32_t* p, uint32_t len) {
	const Lb451& c = lb451_cfg();
	if (!c.on) return;
	uint64_t a = 0;
	if (op == 0x37 && len >= 4) a = (p[2] | (static_cast<uint64_t>(p[3]) << 32u)) & ~3ull;
	else if (op == 0x49 && len >= 6) a = (p[3] | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u)) & ~3ull;
	else if (op == 0x40 && len >= 6) a = (p[4] | (static_cast<uint64_t>(p[5]) << 32u)) & ~3ull;
	else if (op == 0x1e && len >= 4) a = (p[2] | (static_cast<uint64_t>(p[3]) << 32u)) & ~7ull;
	else return;
	bool hit = false;
	for (size_t k = 0; k < c.n; k++) hit = hit || c.a[k] == a;
	if (!hit) return;
	const char* jm = "in no buffer the job's marks cover";
	for (const auto& g: t_gpu_done)
		if (p >= g.buf && p < g.buf + g.done.size()) { jm = "in a buffer the job's marks cover, filtered off the GPU there"; break; }
	const int wh = bc5_rk451_where != nullptr ? bc5_rk451_where(p) : -2;
	const char* rk = wh == 1 ? "in an rc451 piece the GPU RUNS (rk451 missed it)" : wh == 0 ? "in an rc451 piece, filtered off the GPU there" : wh == -1 ? "in no rc451 piece" : "rc451 not asked";
	const char* kind = t_kind113 != nullptr ? t_kind113 : "?";
	char f[160] = "";
	if (op == 0x49) std::snprintf(f, sizeof f, "RELEASE_MEM event 0x%x int_sel %u data_sel %u dst_sel %u data 0x%x", p[1] & 0x3fu, (p[2] >> 24) & 7u, (p[2] >> 29) & 7u, (p[2] >> 16) & 3u, len > 5 ? p[5] : 0u);
	else if (op == 0x37) std::snprintf(f, sizeof f, "WRITE_DATA dst_sel %u engine %u wr_confirm %u data 0x%x", (p[1] >> 8) & 0xfu, (p[1] >> 30) & 3u, (p[1] >> 20) & 1u, len > 4 ? p[4] : 0u);
	else if (op == 0x40) std::snprintf(f, sizeof f, "COPY_DATA src_sel %u dst_sel %u", p[1] & 0xfu, (p[1] >> 8) & 0xfu);
	else std::snprintf(f, sizeof f, "ATOMIC_MEM op 0x%x", p[1] & 0x7fu);
	std::string cls = std::string(kind) + (t_gpu_done.empty() ? " (no marks)" : "") + ", op 0x" + [&] { char b[8]; std::snprintf(b, sizeof b, "%x", op); return std::string(b); }() + ", " + jm + ", " + rk;
	const uint64_t k = ++g_lb451_n;
	{
		std::lock_guard lk(g_lb451_mu);
		g_lb451_cls[cls]++;
	}
	if (k <= 64 || (k & (k - 1)) == 0) {
		char raw[120];
		size_t at = 0;
		for (uint32_t q = 0; q < len && q < 8 && at + 12 < sizeof raw; q++) at += static_cast<size_t>(std::snprintf(raw + at, sizeof raw - at, " %08x", p[q]));
		raw[at] = 0;
		std::fprintf(stderr, "[bc5] exp 0451 (tag lb451): #%llu: a %s replay%s writes 0x%llx on the CPU: %s at %p (+%u of the buffer at %p), %s; %s; [%s ]\n", static_cast<unsigned long long>(k), kind,
		             t_gpu_done.empty() ? " WITHOUT marks" : "", static_cast<unsigned long long>(a), f, static_cast<const void*>(p), i, static_cast<const void*>(buf), jm, rk, raw);
		if ((k & (k - 1)) == 0 && k >= 64) {
			std::lock_guard lk(g_lb451_mu);
			for (const auto& [s, v]: g_lb451_cls) std::fprintf(stderr, "[bc5] exp 0451 (tag lb451):   %llu x %s\n", static_cast<unsigned long long>(v), s.c_str());
		}
	}
}
#endif
static void atomic_mem(const uint32_t* p) {
""")
sub("\t\t\tif (r3gpu().drop) r3gpu_drop_note(buf, i, header, op); // experiment 0405 G8 (BC5_R3_DROP_CATCH): a catcher, nothing executed\n",
    "\t\t\tif (r3gpu().drop) r3gpu_drop_note(buf, i, header, op); // experiment 0405 G8 (BC5_R3_DROP_CATCH): a catcher, nothing executed\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\tif (!done) lb451_note(buf, i, op, p, len); // exp 0451 (tag lb451)\n"
    "#endif\n")
open(out, "wb").write(t.encode("utf-8"))
print("lb451h: every replay packet the CPU performs on a watched word named (BC5_0451_LABEL_WRITERS=1)")
