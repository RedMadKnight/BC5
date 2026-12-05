# BC5 exp 0451 (tag ap451), the direct path's half: GPU PRT pages over each AMM PRT range, when the title makes one.
# usage: python3 -I mkr451d.py <src/libs/bc5LleAgc.cpp in> <out>   (after mkr451a.py)
# libAmpr's MapAsPrt (mkr451c.py) calls bc5_0451_prt_gpu(va, size). With the device open, the range is mapped as PRT
# pages (Device::map_prt_window, exp 0102: inside a PRT window later imports REPLACE the PRT pages and unmaps put them
# back, as RADV binds sparse memory); before the device opens, the range waits and mr412_prt_open maps it. A range
# already inside one this function mapped is not mapped again (a second MAP over the same VA fails in the kernel).
# A run-time rule in place of the fixed window of BC5_DIRECT_AMM_PRT (exp 0102, a per-title row until exp 0448):
# nothing is mapped for a title that never makes a PRT range. Switch: BC5_0451_AMM_PRT (read in libAmpr.cpp; off,
# MapAsPrt is never registered and this is never called).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""	const bool amm_prt = bc5::env_on(std::getenv("BC5_DIRECT_AMM_PRT")); // exp 0419: "=0" is off; // experiment 0102
	if (amm_prt) g_dev->map_prt_window(0x8000000000ull, 0x1000000000ull);
}""", """	const bool amm_prt = bc5::env_on(std::getenv("BC5_DIRECT_AMM_PRT")); // exp 0419: "=0" is off; // experiment 0102
	if (amm_prt) g_dev->map_prt_window(0x8000000000ull, 0x1000000000ull);
	ap451_open(); // exp 0451 (tag ap451): the PRT ranges made before the device opened
}""")

sub("""static void mr412_prt_open() {""", """// exp 0451 (tag ap451): see mkr451d.py. The AMM PRT ranges the title has made (mapped: on the GPU as PRT pages).
struct Ap451Range {
	uint64_t va, size;
	bool     mapped;
};
static std::mutex              g_ap451_mu;
static std::vector<Ap451Range> g_ap451_ranges;
static void ap451_map_locked(Ap451Range& r) {
	r.mapped = g_dev->map_prt_window(r.va, r.size);
	std::fprintf(stderr, "[bc5] exp 0451 (tag ap451): GPU PRT pages for the AMM PRT range 0x%016" PRIx64 " + 0x%" PRIx64 ": %s\\n",
	             r.va, r.size, r.mapped ? "mapped" : "REFUSED");
}
static void ap451_open() {
	std::lock_guard lock(g_ap451_mu);
	for (auto& r : g_ap451_ranges)
		if (!r.mapped) ap451_map_locked(r);
}
extern "C" void bc5_0451_prt_gpu(uint64_t va, uint64_t size) {
	std::lock_guard lock(g_ap451_mu);
	for (const auto& r : g_ap451_ranges)
		if (va >= r.va && va + size <= r.va + r.size) return; // inside a range already taken
	g_ap451_ranges.push_back(Ap451Range {va, size, false});
	if (g_dev) ap451_map_locked(g_ap451_ranges.back());
}
static void mr412_prt_open() {""")
open(out, "wb").write(t.encode("utf-8"))
print("ap451: GPU PRT pages for the AMM PRT ranges")
