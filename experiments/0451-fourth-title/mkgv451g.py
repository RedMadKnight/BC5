# BC5 exp 0451 (tag gv451): the GPU side of the fourth title's wrong-data catchers (normal only, off unless
# BC5_0451_GV=1). See mkgv451.py (libAmpr.cpp), which calls bc5_gv451_gpu_map.
# usage: python3 -I mkgv451g.py <src/libs/bc5LleAgc.cpp after mkr451w.py> <out>
#
#  - bc5_gv451_gpu_map(va): the backend's GPU mapping that covers va (sorted_mappings: its range, readonly, shared)
#    and the host's view there (direct or private memory, the view's name, the file offset the GPU's import of va
#    uses). libAmpr compares that offset with the AMM page table's dmem for the same VA.
#  - At every submit (beside zw448's hook): every packet of the job and of its chained pieces whose write lands in
#    BC5_0451_GPU_RANGE (base,size hex; default 860b000000,880000: the 0x860b000000 blob that holds the crash's
#    array) is logged with the submission and ring. The packets are those zw448 (exp 0448) already decodes:
#    WRITE_DATA, RELEASE_MEM, EVENT_WRITE_EOP, with the same field reading, and two more, COPY_DATA and DMA_DATA.
#    TODO(verify): COPY_DATA's dst_sel (control bits 8-11) and address (dwords 4-5) and DMA_DATA's dst_sel (control
#    bits 20-21), address (dwords 4-5) and byte count (dword 6, bits 0-25) are as in Mesa src/amd/common/sid.h
#    (PKT3_COPY_DATA, PKT3_DMA_DATA); not re-read for this catcher. Bound render and storage targets are not
#    checked: a shader's store into the range is not seen here.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""#ifndef BC5_LEAN // exp 0448 (tag zw448): see mkr448k.py
struct Zw448Ev {""", """#ifndef BC5_LEAN // exp 0451 (tag gv451): see mkgv451g.py
static bool gv451_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_GV");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
struct Gv451GpuRange {
	uint64_t base = 0x860b000000ull, size = 0x880000ull;
};
static const Gv451GpuRange& gv451_gpu_range() {
	static const Gv451GpuRange v = [] {
		Gv451GpuRange r;
		const char*   e = std::getenv("BC5_0451_GPU_RANGE");
		if (e != nullptr && e[0] != 0) {
			char* end = nullptr;
			r.base    = std::strtoull(e, &end, 16);
			if (end != nullptr && *end == ',') r.size = std::strtoull(end + 1, nullptr, 16);
		}
		if (gv451_on()) std::fprintf(stderr, "[bc5] exp 0451 (tag gv451): GPU writer watch 0x%" PRIx64 " + 0x%" PRIx64 "\\n", r.base, r.size);
		return r;
	}();
	return v;
}
extern "C" void bc5_gv451_gpu_map(unsigned long long va, char* out, unsigned long n) {
	const uint64_t page = va & ~0xfffull;
	char           gm[128] = "none";
	if (g_dev) {
		const auto pm = g_dev->sorted_mappings();
		if (pm != nullptr)
			for (const auto& m: *pm)
				if (page >= m.va && page < m.va + m.size) {
					std::snprintf(gm, sizeof gm, "0x%" PRIx64 "+0x%" PRIx64 "%s%s", m.va, m.size, m.readonly ? " readonly" : "", m.shared ? " shared" : " userptr");
					break;
				}
	}
	char hv[200] = "none";
	for (auto& S: g_d) {
		if (dstate_fd(S) < 0) continue;
		const auto views_p = direct_views(S);
		bool       found   = false;
		for (const auto& v: views_p->v) {
			if (page < v.va || page >= v.va + v.size) continue;
			std::snprintf(hv, sizeof hv, "%s view '%s' 0x%" PRIx64 "+0x%" PRIx64 ", file offset of the byte 0x%" PRIx64 "%s", S.label, v.name.c_str(), v.va, v.size, v.off + (va - v.va),
			              v.lazy ? " lazy" : (v.eager ? " eager" : ""));
			found = true;
			break;
		}
		if (found) break;
	}
	std::snprintf(out, n, "GPU mapping %s; host view %s", gm, hv);
}
static void gv451_submit(const uint32_t* ib, uint32_t n, const char* kind, int ring) {
	if (!gv451_on() || !g_dev || ib == nullptr) return;
	static std::atomic<uint64_t> subs {0}, hits {0};
	const Gv451GpuRange&         r = gv451_gpu_range();
	const uint64_t               s = ++subs;
	auto one = [&](const uint32_t* src, uint32_t len) {
		for (uint32_t i = 0; i < len;) {
			const uint32_t h = src[i], type = h >> 30u;
			uint32_t       l = 1;
			if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
			if (i + l > len) break;
			if (type == 3) {
				const uint32_t  op = (h >> 8u) & 0xffu;
				const uint32_t* w  = src + i;
				auto addr = [w](int lo, int hi) { return (static_cast<uint64_t>(w[lo]) & ~3ull) | (static_cast<uint64_t>(w[hi] & 0xffffu) << 32u); };
				uint64_t    a = 0, bytes = 8;
				const char* what = nullptr;
				if (op == 0x37 && l >= 5) { const uint32_t d = (w[1] >> 8u) & 0xfu; if (d == 1 || d == 2 || d == 5) { a = addr(2, 3); bytes = 4ull * (l - 4); what = "WRITE_DATA"; } }
				else if (op == 0x49 && l >= 8) { a = addr(3, 4); what = "RELEASE_MEM"; }
				else if (op == 0x47 && l >= 6) { a = addr(2, 3); what = "EVENT_WRITE_EOP"; }
				else if (op == 0x40 && l >= 6) { const uint32_t d = (w[1] >> 8u) & 0xfu; if (d == 1 || d == 2 || d == 5) { a = addr(4, 5); what = "COPY_DATA"; } }
				else if (op == 0x50 && l >= 7) { const uint32_t d = (w[1] >> 20u) & 3u; if (d == 0 || d == 3) { a = addr(4, 5); bytes = w[6] & 0x3ffffffu; what = "DMA_DATA"; } }
				if (what != nullptr && a != 0 && a < r.base + r.size && a + (bytes == 0 ? 1 : bytes) > r.base) {
					const uint64_t k = ++hits;
					if (k <= 2000 || (k & (k - 1)) == 0)
						std::fprintf(stderr, "[bc5] exp 0451 (tag gv451): t %.6f GPU %s writes 0x%" PRIx64 " + 0x%" PRIx64 " in submission %" PRIu64 " (%s, ring %d, at %s%u; hit %" PRIu64 ")\\n",
						             static_cast<double>(SoftCp::now_ns()) / 1e9, what, a, bytes, s, kind != nullptr ? kind : "?", ring, src == ib ? "" : "a piece's ", i, k);
				}
			}
			i += l;
		}
	};
	one(ib, n);
	const auto pm = g_dev->sorted_mappings();
	if (pm != nullptr) {
		const auto cr = c105_collect(ib, n, *pm);
		for (const auto& q: cr.pieces)
			if (q.src != ib) one(q.src, static_cast<uint32_t>(q.n));
	}
}
#endif
#ifndef BC5_LEAN // exp 0448 (tag zw448): see mkr448k.py
struct Zw448Ev {""")
sub("""	zw448_submit(ib, num_dwords, kind, ring); // exp 0448 (tag zw448)
""", """	zw448_submit(ib, num_dwords, kind, ring); // exp 0448 (tag zw448)
	gv451_submit(ib, num_dwords, kind, ring); // exp 0451 (tag gv451)
""")
open(out, "wb").write(t.encode("utf-8"))
print("gv451g: the GPU mapping of a VA, and GPU packets writing into BC5_0451_GPU_RANGE (off unless BC5_0451_GV=1)")
