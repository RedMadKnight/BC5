# BC5 exp 0451 (tag tf451): a GPU VM fault below 0x100000 names the dispatches and draws in flight whose buffer
# descriptors have a base there (normal only; lean has none of it).
# usage: python -I mktf451.py <src/libs/bc5LleAgc.cpp after mkvf451.py and mkr451w.py> <out>
#
# BC5_0451_LOW_FAULT=1 (normal only, off unless "1"); needs vf451 (BC5_0451_VM_FAULT=1), which reads the faults.
# Why: run u23b's hang (F956) began with gfxhub write faults from TCP at pages 0x0-0x6000, in the same second the
# hung dcb was submitted; u20b had TCP faults before its hang too. A shader writing through a zero or near-zero base
# would hold the bottom-of-pipe release. Which dispatch or draw it was is not recorded anywhere yet.
# What it does, once per second of faults, at the first fault page below 0x100000:
#  - copies the jobs in flight from the job record (g_pl_jobs, the copy sw451 uses);
#  - walks each one's command buffer as the GPU would (INDIRECT_BUFFER and chains, COND_EXEC as pl439_walk does),
#    reading guest memory NOW (the title may have rewritten it since the submit);
#  - tracks SET_SH_REG / SET_SH_REG_INDEX writes of the user-data registers and the program addresses;
#  - at each dispatch (DISPATCH_DIRECT 0x15, DISPATCH_INDIRECT 0x16) and draw (0x24 0x25 0x27 0x2c 0x2d 0x35 0x38),
#    looks for buffer (V#) and image (T#) descriptors with a base below 0x100000: inline in the stage's user data, and
#    in the first 64 dwords behind each 64-bit user-data pair that points into GPU-mapped memory;
#  - logs each dispatch or draw that has one: job, ring, the packet's place, the program address, the user data, the
#    descriptor and where it was found. At most 24 such lines per record, then counts.
# Register offsets (SH space, dword offset from 0x2c00): Mesa src/amd/common/sid.h, R_00B900_COMPUTE_USER_DATA_0
# (0x240), R_00B830_COMPUTE_PGM_LO (0x20c), R_00B030/B130/B230/B330/B430/B530_SPI_SHADER_USER_DATA_PS/VS/GS/ES/HS/LS_0
# (0x00c 0x04c 0x08c 0x0cc 0x10c 0x14c), R_00B020/B120/B220/B320/B420/B520_SPI_SHADER_PGM_LO_PS/VS/GS/ES/HS/LS.
# TODO(verify): the Mesa commit of those offsets; gfx10's 32 user-data registers per graphics stage.
# Descriptor bases: V# base = dw0 | (dw1 & 0xffff) << 32 (Mesa sid.h S_008F04_BASE_ADDRESS_HI, 16 bits); T# base =
# (dw0 | (dw1 & 0xff) << 32) << 8 (gfx10 S_00A004_BASE_ADDRESS_HI, 256-byte units). A V# is counted only with a
# nonzero NUM_RECORDS (dw2) and dw3; a T# only with a nonzero dw1 high part (format/size bits) and dw3. These are
# shapes, not proof: a line names a candidate. TODO(verify): the T# shape test against a captured T#.
# It reads only.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""static void report(const Fault& f, unsigned* shown, uint64_t* more, std::set<uint64_t>* seen) {
	if (!f.have_addr) return;
""", """extern "C" void bc5_tf451_attr(uint64_t page); // exp 0451 (tag tf451), with sw451
static void report(const Fault& f, unsigned* shown, uint64_t* more, std::set<uint64_t>* seen) {
	if (!f.have_addr) return;
	if (f.addr < 0x100000ull) bc5_tf451_attr(f.addr); // exp 0451 (tag tf451): once per second of faults
""")

sub("""static void sw451_start() {""", r"""// exp 0451 (tag tf451): BC5_0451_LOW_FAULT=1, see mktf451.py
namespace tf451 {
static bool on() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_LOW_FAULT");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
		if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag tf451): BC5_0451_LOW_FAULT=1 (a GPU fault below 0x100000 names the dispatches and draws in flight with a descriptor based there)\n");
		return v;
	}();
	return b;
}
struct St {
	uint32_t sh[0x400] = {};
	bool     shs[0x400] = {};
	uint64_t job = 0;
	int      ring = 0;
	int      lines = 0, hits = 0, disp = 0, draws = 0;
};
constexpr uint64_t kLow = 0x100000ull;
static bool read_gpu(uint64_t a, uint32_t n, const bc5::direct::MappingIndex* pm, uint32_t* out) {
	if (a == 0 || pm == nullptr || !covered_sorted(*pm, a, static_cast<uint64_t>(n) * 4u)) return false;
	const auto* p = reinterpret_cast<const volatile uint32_t*>(a);
	for (uint32_t k = 0; k < n; k++) out[k] = p[k];
	return true;
}
// a V# or T# candidate with a low base in d[0..n), `where` names the place; returns the count found
static int scan(const uint32_t* d, uint32_t n, const char* where, std::string& note) {
	int found = 0;
	char b[192];
	for (uint32_t k = 0; k + 4 <= n; k++) {
		const uint64_t vb = d[k] | (static_cast<uint64_t>(d[k + 1] & 0xffffu) << 32);
		if (vb < kLow && d[k + 2] != 0 && d[k + 3] != 0 && found < 4) {
			std::snprintf(b, sizeof b, " V#?%s+%u base 0x%" PRIx64 " [%08x %08x %08x %08x]", where, k, vb, d[k], d[k + 1], d[k + 2], d[k + 3]);
			note += b, found++;
		}
		if (k + 8 <= n) {
			const uint64_t tb = (d[k] | (static_cast<uint64_t>(d[k + 1] & 0xffu) << 32)) << 8;
			if (tb < kLow && (d[k + 1] >> 8) != 0 && d[k + 3] != 0 && found < 4) {
				std::snprintf(b, sizeof b, " T#?%s+%u base 0x%" PRIx64 " [%08x %08x %08x %08x]", where, k, tb, d[k], d[k + 1], d[k + 2], d[k + 3]);
				note += b, found++;
			}
		}
	}
	return found;
}
static void at(St& s, const bc5::direct::MappingIndex* pm, uint32_t op, uint32_t depth, uint32_t pos, bool compute) {
	struct Stage { const char* name; uint32_t ud, n, pgm; };
	static const Stage cs[] = {{"CS", 0x240, 16, 0x20c}};
	static const Stage gs[] = {{"PS", 0x00c, 32, 0x008}, {"VS", 0x04c, 32, 0x048}, {"GS", 0x08c, 32, 0x088}, {"ES", 0x0cc, 32, 0x0c8}, {"HS", 0x10c, 32, 0x108}, {"LS", 0x14c, 32, 0x148}};
	const Stage* st = compute ? cs : gs;
	const size_t ns = compute ? 1 : 6;
	if (compute) s.disp++;
	else s.draws++;
	for (size_t q = 0; q < ns; q++) {
		const Stage& g = st[q];
		bool any = false;
		for (uint32_t k = 0; k < g.n; k++) any = any || s.shs[g.ud + k];
		if (!any) continue;
		uint32_t ud[32] = {};
		for (uint32_t k = 0; k < g.n; k++) ud[k] = s.sh[g.ud + k];
		std::string note;
		int found = scan(ud, g.n, "ud", note);
		for (uint32_t k = 0; k + 1 < g.n && found < 4; k++) { // 64-bit pointers in the user data, one level
			const uint64_t a = ud[k] | (static_cast<uint64_t>(ud[k + 1] & 0xffffu) << 32);
			if (a < kLow || (a & 3u) != 0) continue;
			uint32_t d[64];
			if (!read_gpu(a, 64, pm, d)) continue;
			char w[32];
			std::snprintf(w, sizeof w, "[ud%u->0x%" PRIx64 "]", k, a);
			found += scan(d, 64, w, note);
		}
		if (found == 0) continue;
		s.hits++;
		if (s.lines >= 24) continue;
		s.lines++;
		const uint64_t pgm = (static_cast<uint64_t>(s.sh[g.pgm]) << 8) | (static_cast<uint64_t>(s.sh[g.pgm + 1] & 0xffu) << 40);
		std::string uds;
		char        b[16];
		for (uint32_t k = 0; k < g.n; k++) std::snprintf(b, sizeof b, " %08x", ud[k]), uds += b;
		std::fprintf(stderr, "[bc5] exp 0451 (tag tf451):   job #%" PRIu64 " ring %d: %s at IB depth %u dword %u, stage %s program 0x%" PRIx64 ":%s; user data%s\n", s.job, s.ring,
		             compute ? (op == 0x15 ? "DISPATCH_DIRECT" : "DISPATCH_INDIRECT") : "draw", depth, pos, g.name, pgm, note.c_str(), uds.c_str());
	}
}
static int walk(const uint32_t* ib, uint32_t n, const bc5::direct::MappingIndex* pm, uint32_t depth, uint32_t& budget, St& s) {
	for (uint32_t i = 0; i < n;) {
		if (budget == 0) return -1;
		const uint32_t h = ib[i], type = h >> 30u;
		uint32_t       len = 1;
		if (type == 3 || type == 0) { const uint32_t cn = (h >> 16u) & 0x3fffu; len = cn == 0x3fffu ? 1 : cn + 2; }
		else if (type != 2) return 0;
		if (i + len > n) return 0;
		budget = budget > len ? budget - len : 0;
		const uint32_t  op = (h >> 8u) & 0xffu;
		const uint32_t* p  = ib + i;
		if (type == 3 && op == 0x22 && len >= 5) {
			const uint64_t a  = (p[1] & ~3u) | (static_cast<uint64_t>(p[2] & 0xffffu) << 32u);
			const uint64_t ca = a != 0 ? pl439_cpu_of(a, pm) : 0;
			if (ca != 0 && *reinterpret_cast<const volatile uint32_t*>(ca) == 0) len += p[4] & 0x3fffu;
		} else if (type == 3 && (op == 0x3f || op == 0x33) && len >= 4) {
			const uint64_t a     = (p[1] & ~3u) | (static_cast<uint64_t>(p[2] & 0xffu) << 32u);
			const uint32_t sz    = p[3] & 0xfffffu;
			const bool     chain = ((p[3] >> 20u) & 1u) != 0;
			const bool     ok    = sz != 0 && pm != nullptr && covered_sorted(*pm, a, static_cast<uint64_t>(sz) * 4u);
			if (chain) {
				if (!ok) return 2;
				ib = reinterpret_cast<const uint32_t*>(a), n = sz, i = 0;
				continue;
			}
			if (depth < 8 && ok) {
				const int r = walk(reinterpret_cast<const uint32_t*>(a), sz, pm, depth + 1, budget, s);
				if (r == -1) return r;
			}
		} else if (type == 3 && (op == 0x76 || op == 0x9b) && len >= 3) {
			const uint32_t r0 = p[1] & 0xffffu;
			for (uint32_t k = 2; k < len; k++) {
				const uint32_t r = r0 + (k - 2);
				if (r < 0x400) s.sh[r] = p[k], s.shs[r] = true;
			}
		} else if (type == 3 && (op == 0x15 || op == 0x16)) {
			at(s, pm, op, depth, i, true);
		} else if (type == 3 && (op == 0x24 || op == 0x25 || op == 0x27 || op == 0x2c || op == 0x2d || op == 0x35 || op == 0x38)) {
			at(s, pm, op, depth, i, false);
		}
		i += len;
	}
	return 0;
}
} // namespace tf451
extern "C" void bc5_tf451_attr(uint64_t page) {
	if (!tf451::on()) return;
	static std::atomic<uint64_t> last {0};
	const uint64_t now = SoftCp::now_ns(), l = last.load();
	if (l != 0 && now - l < 1'000'000'000ull) return;
	last = now;
	std::vector<Pl439Job> jobs;
	for (int k = 0; k < 50 && jobs.empty(); k++) {
		std::unique_lock lk(g_pl_mu, std::try_to_lock);
		if (!lk.owns_lock()) {
			std::this_thread::sleep_for(std::chrono::milliseconds(1));
			continue;
		}
		for (const Pl439Job& j: g_pl_jobs)
			if (j.id != 0 && !j.done) jobs.push_back(j);
		break;
	}
	const auto pm = g_dev ? g_dev->sorted_mappings() : nullptr;
	std::fprintf(stderr, "[bc5] exp 0451 (tag tf451): fault page 0x%" PRIx64 ": %zu jobs in flight; descriptors with a base below 0x100000 (guest memory read now):\n", page, jobs.size());
	std::sort(jobs.begin(), jobs.end(), [](const Pl439Job& a, const Pl439Job& b) { return a.id < b.id; });
	int lines = 0, hits = 0;
	for (const Pl439Job& j: jobs) {
		auto s  = std::make_unique<tf451::St>();
		s->job = j.id, s->ring = j.ring, s->lines = lines;
		uint32_t budget = 1u << 22;
		const int r = j.ibc.empty() ? 0 : tf451::walk(j.ibc.data(), static_cast<uint32_t>(j.ibc.size()), pm.get(), 0, budget, *s);
		std::fprintf(stderr, "[bc5] exp 0451 (tag tf451):  job #%" PRIu64 " %s ring %d queue %d kseq %" PRIu64 ", in flight %.3f s: %d dispatches, %d draws walked (end %d), %d with a low base\n", j.id,
		             j.kind, j.ring, j.queue, j.kseq, static_cast<double>(now - j.t_sub) / 1e9, s->disp, s->draws, r, s->hits);
		lines = s->lines, hits += s->hits;
	}
	std::fprintf(stderr, "[bc5] exp 0451 (tag tf451): fault page 0x%" PRIx64 ": %d dispatches or draws with a low base, %d shown\n", page, hits, lines);
	std::fflush(stderr);
}
static void sw451_start() {""")

open(out, "wb").write(t.encode("utf-8"))
print("tf451: a GPU fault below 0x100000 names the dispatches and draws in flight with a low descriptor base (off unless BC5_0451_LOW_FAULT=1)")
