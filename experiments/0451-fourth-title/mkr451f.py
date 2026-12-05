# BC5 exp 0451 (tag lw451): a catcher, normal build only: who writes one label.
# usage: python3 -I mkr451f.py <src/libs/bc5LleAgc.cpp in> <out>   (after mkr451a/d/e.py)
# BC5_0451_LW=<hex address>: every write the CPU replay makes there (write_timestamp_or_data), and every packet of a
# kernel submission (submit_now, its pieces too) that targets it (RELEASE_MEM 0x49, EVENT_WRITE_EOP 0x47, WRITE_DATA
# 0x37), with the value, the buffer kind, the ring, the submitting thread, the time and the label's value at that
# moment; the first 3000 lines on stderr. Found for F954: the fourth title's render thread waits in a MONITORX/MWAITX
# loop for a 64-bit counter at a GPU address to reach a target, and in the stalled runs it never does.
# Unset: nothing runs. Lean: compiled out.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


BS = chr(92)
NL = BS + "n"
helperA = """#ifndef BC5_LEAN // exp 0451 (tag lw451): who writes one label (BC5_0451_LW=<hex address>), normal only
static uint64_t lw451_addr() {
	static const uint64_t v = [] {
		const char* e = std::getenv("BC5_0451_LW");
		const uint64_t a = (e != nullptr && e[0] != 0) ? (std::strtoull(e, nullptr, 16) & ~7ull) : 0;
		if (a != 0) std::fprintf(stderr, "[bc5] exp 0451 (tag lw451): watching label 0x%" PRIx64 "@NL@", a);
		return a;
	}();
	return v;
}
static std::atomic<uint32_t> g_lw451_n {0};
static void lw451_line(const char* what, uint64_t a, uint64_t v, const char* kind, int ring, uint32_t off) {
	if (g_lw451_n.fetch_add(1) >= 3000) return;
	char tn[32] = {};
	pthread_getname_np(pthread_self(), tn, sizeof tn);
	const uint64_t cur = *reinterpret_cast<const volatile uint64_t*>(a);
	std::fprintf(stderr, "[bc5] exp 0451 (tag lw451): %.6f %s 0x%" PRIx64 " <- 0x%" PRIx64 " (now 0x%" PRIx64 ") %s ring %d at %u, thread %s@NL@",
	             static_cast<double>(now_ns()) / 1e9, what, a, v, cur, kind != nullptr ? kind : "?", ring, off, tn);
}
#endif
""".replace("@NL@", NL)
helper = """#ifndef BC5_LEAN // exp 0451 (tag lw451): the submission scan and a watcher
static void lw451_submit(const uint32_t* ib, uint32_t n, const char* kind, int ring) {
	const uint64_t want = SoftCp::lw451_addr();
	if (want == 0 || ib == nullptr || !g_dev) return;
	static std::once_flag once; // once a second for 60 s: the label, the jobs in flight (all, GFX, compute)
	std::call_once(once, [want] {
		std::thread([want] {
			for (int s = 0; s < 60; s++) {
				std::this_thread::sleep_for(std::chrono::seconds(1));
				std::fprintf(stderr, "[bc5] exp 0451 (tag lw451): %.6f watch 0x%" PRIx64 " = 0x%" PRIx64 ", jobs in flight %u (GFX %u, compute %u)@NL@",
				             static_cast<double>(SoftCp::now_ns()) / 1e9, want, *reinterpret_cast<const volatile uint64_t*>(want), g_cq_items.load(), g_x439_inf[1].load(), g_x439_inf[2].load());
			}
		}).detach();
	});
	size_t npieces = 0;
	auto one = [&](const uint32_t* src, uint32_t len, bool piece, int pi, int parent, bool chained) {
		for (uint32_t i = 0; i < len;) {
			const uint32_t h = src[i], type = h >> 30u;
			uint32_t       l = 1;
			if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
			if (i + l > len) break;
			if (type == 3) {
				const uint32_t  op = (h >> 8u) & 0xffu;
				const uint32_t* w  = src + i;
				auto addr = [w](int lo, int hi) { return (static_cast<uint64_t>(w[lo]) & ~3ull) | (static_cast<uint64_t>(w[hi] & 0xffffu) << 32u); };
				uint64_t a = 0, v = 0;
				if (op == 0x49 && l >= 8) { const uint32_t ds = w[2] >> 29u; a = addr(3, 4); v = ds == 1 ? w[5] : (w[5] | (static_cast<uint64_t>(w[6]) << 32u)); }
				else if (op == 0x47 && l >= 6) { const uint32_t ds = w[3] >> 29u; a = addr(2, 3); v = ds == 1 ? w[4] : (w[4] | (static_cast<uint64_t>(w[5]) << 32u)); }
				else if (op == 0x37 && l >= 5) { a = addr(2, 3); v = w[4] | (l >= 6 ? static_cast<uint64_t>(w[5]) << 32u : 0); }
				if (a == want) {
					SoftCp::lw451_line(piece ? "gpu packet (piece)" : "gpu packet", a, v, kind, ring, i);
					char d[160] = {};
					int  k = 0;
					for (uint32_t j = 0; j < l && j < 8; j++) k += std::snprintf(d + k, sizeof d - static_cast<size_t>(k), " %08x", w[j]);
					std::fprintf(stderr, "[bc5] exp 0451 (tag lw451):   piece %d of %zu (parent %d, %s) at %p, %u dwords, top %p %u dwords; packet%s@NL@",
					             pi, npieces, parent, chained ? "chained" : "called", static_cast<const void*>(src), len, static_cast<const void*>(ib), n, d);
				}
			}
			i += l;
		}
	};
	const auto pm = g_dev->sorted_mappings();
	if (pm == nullptr) { one(ib, n, false, -1, -1, false); return; }
	const auto cr = c105_collect(ib, n, *pm);
	npieces = cr.pieces.size();
	bool top_seen = false;
	for (size_t qi = 0; qi < cr.pieces.size(); qi++) {
		const auto& q = cr.pieces[qi];
		if (q.src == ib) top_seen = true;
		one(q.src, static_cast<uint32_t>(q.n), q.src != ib, static_cast<int>(qi), q.parent, q.chained);
	}
	if (!top_seen) one(ib, n, false, -1, -1, false);
}
#endif
""".replace("@NL@", NL)

# the helper goes before submit_now (it needs g_dev, c105_collect, SoftCp)
sub("""static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {
""", helper + """static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {
""")
sub("""	zw448_submit(ib, num_dwords, kind, ring); // exp 0448 (tag zw448)
#endif""", """	zw448_submit(ib, num_dwords, kind, ring); // exp 0448 (tag zw448)
	lw451_submit(ib, num_dwords, kind, ring); // exp 0451 (tag lw451)
#endif""")
# the CPU replay's writes: the address and line helpers go inside namespace SoftCp, before write_timestamp_or_data
sub("""static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {
	if (address == 0) {
		return;
	}
""", helperA + """static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {
	if (address == 0) {
		return;
	}
#ifndef BC5_LEAN // exp 0451 (tag lw451)
	if (address == lw451_addr()) lw451_line("cpu replay", address, lo | (static_cast<uint64_t>(hi) << 32u), "replay", -1, data_sel);
#endif
""")
open(out, "wb").write(t.encode("utf-8"))
print("lw451: the label-writer catcher added")
