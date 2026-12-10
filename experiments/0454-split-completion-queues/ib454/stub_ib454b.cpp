// exp 0454 (tag ib454b): stub test of mkib454.py + mkib454b.py. Build: extract b1.inc (kIb454Floor .. the end of
// indirect_buffer) and b2.inc (the IB case) from the patched unit; clang++ -std=c++20 -Wall -Wextra -Werror
// -Wno-unused-function [-DBC5_LEAN] stub_ib454b.cpp.
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <vector>
static inline uint64_t addr64(uint32_t lo, uint32_t hi, uint32_t hi_mask = 0xffffu) { return lo | (static_cast<uint64_t>(hi & hi_mask) << 32u); }
namespace bc5::ib_chain { inline bool enabled() { return true; } inline bool is_chain(uint32_t) { return false; } constexpr int kMaxChainPieces = 64, kMaxCallPieces = 64; inline int child_depth(int d, uint32_t, bool) { return d + 1; } }
namespace Direct { // the fake GPU map: [0x1200000000, 0x1300000000)
static bool lw448_gpu_mapped(uint64_t a, uint64_t bytes) { return a >= 0x1200000000ull && a + bytes <= 0x1300000000ull; }
}
static thread_local uint32_t t_ib439_budget = 0; static thread_local int t_ib439_nest = 0;
static void dump_cb(const char*, const uint32_t*, uint32_t) {}
static std::vector<uint64_t> g_followed;
static void execute(const uint32_t* buf, uint32_t, int) { g_followed.push_back(reinterpret_cast<uint64_t>(buf)); }
#ifndef BC5_LEAN
static std::atomic<uint64_t> g_ib454_refused {0}, g_ib454_guest {0};
#endif
enum { IT_INDIRECT_BUFFER = 0x3f, IT_INDIRECT_BUFFER_CNST = 0x33 };
#include "b1.inc"
static void ib_case(const uint32_t* buf, uint32_t i, const uint32_t* p, int depth) {
	switch (0x3f) {
#include "b2.inc"
	}
}
static int bad = 0;
static void expect(const char* what, const uint32_t* guest, const uint32_t* copy, long long want) {
	g_followed.clear();
	ib_case(guest, 0, copy, 0);
	const bool ok = want < 0 ? g_followed.empty() : (g_followed.size() == 1 && g_followed[0] == static_cast<uint64_t>(want));
	if (!ok) { bad++; std::printf("FAIL %s\n", what); }
}
static void pk(uint32_t* w, uint64_t a) { w[0] = 0xc0023f00u; w[1] = static_cast<uint32_t>(a); w[2] = static_cast<uint32_t>(a >> 32); w[3] = 4; }
int main() {
	uint32_t g_ok[4], c_ok[4], c_hi[4], g_hi[4], c_low[4], c_ok2[4];
	pk(g_ok, 0x1200004000ull); pk(c_ok, 0x1200004000ull); pk(c_ok2, 0x1200008000ull); pk(c_hi, 0x5500000000ull); pk(g_hi, 0x5600000000ull); pk(c_low, 0x340);
	expect("copy equals guest, mapped", g_ok, c_ok, 0x1200004000ll);
	expect("copy differs, copy mapped: the copy (rs454)", g_ok, c_ok2, 0x1200008000ll);
	expect("copy differs, copy unmapped high: the guest's", g_ok, c_hi, 0x1200004000ll);
	expect("copy unmapped, guest unmapped: not followed", g_hi, c_hi, -1);
	expect("copy equals guest, both unmapped high: followed as before (the GPU took the same link)", g_hi, g_hi + 0, 0x5600000000ll); // q == buf + i: no rule, followed
	uint32_t c_same_hi[4]; pk(c_same_hi, 0x5600000000ull);
	expect("copy equals guest (separate words), unmapped high: followed (equal)", g_hi, c_same_hi, 0x5600000000ll);
	expect("copy low: the guest's", g_ok, c_low, 0x1200004000ll);
	expect("copy low, guest low: not followed", c_low, c_low + 0, -1);
	std::printf("%s (%d failed)\n", bad ? "FAIL" : "PASS", bad);
	return bad;
}
