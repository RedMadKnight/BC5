# BC5 exp 0451 (u82, tag bp451): src/libs/bc5LleAgc.cpp, after mksd451h.py (and the rs454 scripts).
# usage: python3 -I mkbp451h.py <bc5LleAgc.cpp> <out>
#
# Catcher BC5_0451_BUILD_PRODUCERS_LOG=1 (normal only, compiled out of lean, off in code). At the submit of a compute
# job that carries a WRITE_DATA destination set (sd451's key: the acceleration-structure builds), its producers' state:
# - each memory WAIT_REG_MEM of the root: label, function, reference, mask, the label's value now, and the label's
#   pending registered writers (g_plw: jobs submitted, not yet completed): count, the newest one's ring, seq and value;
# - its DISPATCH_INDIRECT argument blocks as memory holds them now: how many, how many read (0,*,*) and how many hold a
#   dimension over 2^20 (garbage), and the first block's address and three words.
# The first 64 such jobs, then every 64th. Nothing is changed.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")
T = "\t"


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


NS = r'''#ifndef BC5_LEAN
// exp 0451 (u82, tag bp451): BC5_0451_BUILD_PRODUCERS_LOG=1, see mkbp451h.py
namespace bp451 {
static bool on() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_BUILD_PRODUCERS_LOG");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
		std::fprintf(stderr, "[bc5] exp 0451 (tag bp451): BC5_0451_BUILD_PRODUCERS_LOG=%d (1: at a build acb's submit, its waits' labels and pending writers, its indirect arguments now)\n", v ? 1 : 0);
		return v;
	}();
	return b;
}
static std::atomic<uint64_t> g_n {0};
static void note(const uint32_t* ib, uint32_t n, const char* kind, uint64_t seq, int ring) {
	if (!on() || ib == nullptr || kind == nullptr || std::strncmp(kind, "acb", 3) != 0) return;
	uint32_t cnt = 0;
	if (sd451::key(ib, n, &cnt) == 0) return;
	const uint64_t k = g_n.fetch_add(1, std::memory_order_relaxed) + 1;
	const bool pr = k <= 64 || (k & 63u) == 0; // the lines: the first 64, then every 64th
	uint32_t ind = 0, zero = 0, huge = 0, first_at = 0;
	uint64_t first_a = 0;
	uint32_t first_w[3] = {};
	for (uint32_t i = 0; i < n;) {
		const uint32_t h = ib[i];
		if ((h >> 30u) != 3) {
			i++;
			continue;
		}
		const uint32_t c = (h >> 16u) & 0x3fffu, len = c == 0x3fffu ? 1 : c + 2, op = (h >> 8u) & 0xffu;
		if (i + len > n) break;
		const uint32_t* p = ib + i;
		if (op == 0x3cu && len >= 7 && ((p[1] >> 4u) & 1u) != 0) {
			const uint64_t label = (p[2] & ~3ull) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
			const uint32_t now   = label != 0 ? *reinterpret_cast<const volatile uint32_t*>(label) : 0u;
			uint32_t       pend  = 0;
			int            wr    = -2;
			uint64_t       ws = 0, wv = 0, wo = 0;
			{
				std::lock_guard lk(g_plw_mutex);
				for (const PendingLabelWrite& w: g_plw) {
					if (w.label != label) continue;
					pend++;
					if (w.order >= wo) wo = w.order, wr = w.ring, ws = w.seq, wv = w.value;
				}
			}
			if (pr) std::fprintf(stderr, "[bc5] exp 0451 (tag bp451): build #%llu (%u dwords, ring %d seq %llu): wait at %u: label 0x%llx function %u reference 0x%x mask 0x%x, now 0x%x; %u pending writers%s",
			             static_cast<unsigned long long>(k), n, ring, static_cast<unsigned long long>(seq), i, static_cast<unsigned long long>(label), p[1] & 7u, p[4], p[5], now, pend, pend != 0 ? ", the newest" : "\n");
			if (pr && pend != 0) std::fprintf(stderr, " ring %d seq %llu value 0x%llx\n", wr, static_cast<unsigned long long>(ws), static_cast<unsigned long long>(wv));
		} else if (op == 0x16u && len == 4) {
			const uint64_t a = p[1] | (static_cast<uint64_t>(p[2] & 0xffffu) << 32u);
			if (a != 0) {
				const volatile uint32_t* g = reinterpret_cast<const volatile uint32_t*>(a);
				const uint32_t x = g[0], y = g[1], z = g[2];
				if (ind == 0) first_at = i, first_a = a, first_w[0] = x, first_w[1] = y, first_w[2] = z;
				if (x == 0) zero++;
				if (x > (1u << 20) || y > (1u << 20) || z > (1u << 20)) huge++;
			}
			ind++;
		}
		i += len;
	}
	if (pr) std::fprintf(stderr, "[bc5] exp 0451 (tag bp451): build #%llu (%u dwords, %u WRITE_DATA destinations, ring %d seq %llu): %u indirect dispatches, %u with x 0 now, %u with a dimension over 2^20; the first at %u: 0x%llx = %u %u %u\n",
	             static_cast<unsigned long long>(k), n, cnt, ring, static_cast<unsigned long long>(seq), ind, zero, huge, first_at, static_cast<unsigned long long>(first_a), first_w[0], first_w[1], first_w[2]);
}
} // namespace bp451
#endif
'''

sub("} // namespace sd451\n", "} // namespace sd451\n" + NS)
sub("\t\tsd451::note(ib, num_dwords, kind, r.seq_no, r.ring); // exp 0451 (tags sd451, wo451)\n",
    "\t\tsd451::note(ib, num_dwords, kind, r.seq_no, r.ring); // exp 0451 (tags sd451, wo451)\n"
    "#ifndef BC5_LEAN\n"
    "\t\tbp451::note(ib, num_dwords, kind, r.seq_no, r.ring); // exp 0451 (u82, tag bp451)\n"
    "#endif\n")

open(out, "wb").write(t.encode("utf-8"))
print("bp451h: build acbs' producers at submit (BC5_0451_BUILD_PRODUCERS_LOG)")
