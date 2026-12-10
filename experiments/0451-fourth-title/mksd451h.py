# BC5 exp 0451 (tags sd451, wo451): u78's unit part, src/libs/bc5LleAgc.cpp (after mksl451h.py).
# usage: python3 -I mksl451h.py ... then python3 -I mksd451h.py <bc5LleAgc.cpp> <out>
#
# u77a's stop (RUNS.md, "u77a: the wait graph"): two compute jobs built from the same command words (the same
# WRITE_DATA destinations, the title's per-frame acceleration-structure build) ran side by side on two kernel rings:
# frame N's on one ring was still in a shader loop when frame N+1's started on another, on the same memory.
# sd451 (BC5_0451_SAME_WRITES_LOG=1, catcher, normal only): at each compute submit, the root's WRITE_DATA destination set
#   (its hash, at least 2 destinations) is compared with the last job of the same set on every other compute ring;
#   each match is printed (rings, seqs, the age of the earlier one), up to 256 lines and then every 4096th.
# wo451 (BC5_0451_SAME_WRITES_ORDER=1, fix, off in code; normal and lean): such a job gets a kernel dependency on that
#   earlier job (the F4 mechanism, add_next_submit_dependency), so the two never run side by side. Run-time state only:
#   the job's own command words and the jobs BC5 submitted; no title id, no address.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


NS = r'''// exp 0451 (tags sd451, wo451): see mksd451h.py
namespace sd451 {
static bool order_on() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_SAME_WRITES_ORDER");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
		std::fprintf(stderr, "[bc5] exp 0451 (tag wo451): BC5_0451_SAME_WRITES_ORDER=%d (1: a compute job whose WRITE_DATA destinations equal another ring's last such job starts after it)\n", v ? 1 : 0);
		return v;
	}();
	return b;
}
#ifndef BC5_LEAN
static bool log_on() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_SAME_WRITES_LOG");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
		std::fprintf(stderr, "[bc5] exp 0451 (tag sd451): BC5_0451_SAME_WRITES_LOG=%d (1: compute jobs with the same WRITE_DATA destinations on two rings printed)\n", v ? 1 : 0);
		return v;
	}();
	return b;
}
#else
static constexpr bool log_on() { return false; }
#endif
struct Last {
	int      ring = -1;
	uint64_t seq  = 0;
	uint64_t t    = 0;
	uint32_t n    = 0;
};
static std::mutex                                g_mu;
static std::unordered_map<uint64_t, Last>        g_last[bc5::direct::kComputeRings]; // per ring: set hash -> its last job
static std::atomic<uint64_t>                     g_hits {0}, g_deps {0};
// the hash of the root's WRITE_DATA destinations (op 0x37), sorted and unique; 0 if fewer than 2
static uint64_t key(const uint32_t* ib, uint32_t n, uint32_t* count) {
	std::vector<uint64_t> d;
	for (uint32_t i = 0; i < n && i < 65536;) {
		const uint32_t h = ib[i];
		if ((h >> 30) != 3) {
			i++;
			continue;
		}
		const uint32_t len = ((h >> 16) & 0x3fffu) + 2;
		if (((h >> 8) & 0xffu) == 0x37 && i + 3 < n) d.push_back(static_cast<uint64_t>(ib[i + 2]) | (static_cast<uint64_t>(ib[i + 3]) << 32));
		i += len;
	}
	std::sort(d.begin(), d.end());
	d.erase(std::unique(d.begin(), d.end()), d.end());
	*count = static_cast<uint32_t>(d.size());
	if (d.size() < 2) return 0;
	uint64_t f = 1469598103934665603ull;
	for (const uint64_t a: d) f = (f ^ a) * 1099511628211ull;
	return f == 0 ? 1 : f;
}
static bool want() { return order_on() || log_on(); }
// before a compute job's submit (and its retry): a dependency on another ring's last job of the same set
static void arm(const uint32_t* ib, uint32_t n, const char* kind, int qring) {
	if (!want() || ib == nullptr || qring < 0 || qring >= bc5::direct::kComputeRings || kind == nullptr || std::strncmp(kind, "acb", 3) != 0) return;
	uint32_t       cnt = 0;
	const uint64_t k   = key(ib, n, &cnt);
	if (k == 0) return;
	const uint64_t now = SoftCp::now_ns();
	std::lock_guard lk(g_mu);
	for (int r = 0; r < bc5::direct::kComputeRings; r++) {
		if (r == qring) continue;
		const auto it = g_last[r].find(k);
		if (it == g_last[r].end()) continue;
		const Last& l = it->second;
		if (order_on()) {
			bc5::direct::Device::add_next_submit_dependency(l.ring, l.seq);
			g_deps++;
		}
		const uint64_t h = g_hits++;
		if (log_on() && (h < 256 || (h & 0xfffu) == 0))
			std::fprintf(stderr, "[bc5] exp 0451 (tag sd451): acb %u dwords for compute ring %d has the same %u WRITE_DATA destinations as ring %d's job seq %" PRIu64 " (%u dwords, submitted %.3f ms ago): %s (%" PRIu64 " so far)\n", n, qring, cnt, l.ring, l.seq, l.n,
			             static_cast<double>(now - l.t) / 1e6, order_on() ? "this job starts after it (wo451)" : "no order (wo451 off)", h + 1);
	}
}
// after a compute job's submit: it is its ring's last job of its set
static void note(const uint32_t* ib, uint32_t n, const char* kind, uint64_t seq, int ring) {
	if (!want() || ib == nullptr || seq == 0 || ring < 0 || ring >= bc5::direct::kComputeRings || kind == nullptr || std::strncmp(kind, "acb", 3) != 0) return;
	uint32_t       cnt = 0;
	const uint64_t k   = key(ib, n, &cnt);
	if (k == 0) return;
	std::lock_guard lk(g_mu);
	if (g_last[ring].size() > 4096) g_last[ring].clear();
	Last& l = g_last[ring][k];
	l.ring = ring, l.seq = seq, l.t = SoftCp::now_ns(), l.n = n;
}
} // namespace sd451
'''

sub("static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {\n",
    NS + "static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {\n")
sub("\trd450::arm(ib, num_dwords, kind, qring);                 // exp 0450 (tag rd450): a GFX-ring job that dispatches starts after the compute rings' last jobs\n",
    "\trd450::arm(ib, num_dwords, kind, qring);                 // exp 0450 (tag rd450): a GFX-ring job that dispatches starts after the compute rings' last jobs\n"
    "\tsd451::arm(ib, num_dwords, kind, qring);                 // exp 0451 (tags sd451, wo451)\n")
sub("\t\trd450::arm(ib, num_dwords, kind, qring); // exp 0450 (tag rd450): the retry keeps the order\n",
    "\t\trd450::arm(ib, num_dwords, kind, qring); // exp 0450 (tag rd450): the retry keeps the order\n"
    "\t\tsd451::arm(ib, num_dwords, kind, qring); // exp 0451 (tag wo451): the retry keeps the order\n")
sub("\t\twf450::inflight(r.seq_no, r.ring); // exp 0450 (tag wf450c)\n",
    "\t\twf450::inflight(r.seq_no, r.ring); // exp 0450 (tag wf450c)\n"
    "\t\tsd451::note(ib, num_dwords, kind, r.seq_no, r.ring); // exp 0451 (tags sd451, wo451)\n")

open(out, "wb").write(t.encode("utf-8"))
print("sd451h: compute jobs with the same WRITE_DATA destinations on two rings logged (BC5_0451_SAME_WRITES_LOG), ordered (BC5_0451_SAME_WRITES_ORDER)")
