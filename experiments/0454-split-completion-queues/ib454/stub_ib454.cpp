// exp 0454 (tag ib454): stub test of mkib454.py. Build: extract r1.inc (kIb454Floor .. the end of indirect_buffer) and r2.inc (the IB case) from the patched unit, then clang++ -std=c++20 -Wall -Wextra -Werror -Wno-unused-function [-DBC5_LEAN] stub_ib454.cpp; 6 cases, PASS on both.
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <vector>
static inline uint64_t addr64(uint32_t lo, uint32_t hi, uint32_t hi_mask = 0xffffu) { return lo | (static_cast<uint64_t>(hi & hi_mask) << 32u); }
namespace bc5::ib_chain { inline bool enabled() { return true; } inline bool is_chain(uint32_t) { return false; } constexpr int kMaxChainPieces = 64, kMaxCallPieces = 64; inline int child_depth(int d, uint32_t, bool) { return d + 1; } }
static thread_local uint32_t t_ib439_budget = 0; static thread_local int t_ib439_nest = 0;
static void dump_cb(const char*, const uint32_t*, uint32_t) {}
static std::vector<uint64_t> g_followed;
static void execute(const uint32_t* buf, uint32_t, int) { g_followed.push_back(reinterpret_cast<uint64_t>(buf)); }
#ifndef BC5_LEAN
static std::atomic<uint64_t> g_ib454_refused {0}, g_ib454_guest {0}; // R3 of mkib454.py
#endif
enum { IT_INDIRECT_BUFFER = 0x3f, IT_INDIRECT_BUFFER_CNST = 0x33 };
#include "r1.inc"
// the IB case of execute, with `p` the copy's packet and `buf + i` the guest's
static void ib_case(const uint32_t* buf, uint32_t i, const uint32_t* p, int depth) {
	switch (0x3f) {
#include "r2.inc"
	}
}
int main() {
	// a guest-like address (40 bits, as addr64 masks); the stub execute does not read it
	const uint64_t good = 0x1200004000ull;
	uint32_t guest[4] = {0xc0023f00u, static_cast<uint32_t>(good), static_cast<uint32_t>(good >> 32), 4};
	uint32_t copy_low[4] = {0xc0023f00u, 0x300, 0, 4};
	int bad = 0;
	g_followed.clear(); ib_case(guest, 0, copy_low, 0); bad += !(g_followed.size() == 1 && g_followed[0] == good); // copy low -> guest's
	uint32_t guest_low[4] = {0xc0023f00u, 0x340, 0, 4};
	g_followed.clear(); ib_case(guest_low, 0, copy_low, 0); bad += !g_followed.empty(); // both low -> not followed
	g_followed.clear(); ib_case(guest_low, 0, guest_low, 0); bad += !g_followed.empty(); // guest path low -> not followed
	g_followed.clear(); ib_case(guest_low, 0, guest, 0); bad += !(g_followed.size() == 1 && g_followed[0] == good); // copy good -> copy's (rs454 unchanged)
	uint32_t zero[4] = {0xc0023f00u, 0, 0, 4};
	g_followed.clear(); ib_case(guest, 0, zero, 0); bad += !g_followed.empty(); // address 0 in the copy: as before, not followed, no fallback
	uint32_t edge[4] = {0xc0023f00u, 0x10000, 0, 4};
	g_followed.clear(); ib_case(guest, 0, edge, 0); bad += !(g_followed.size() == 1 && g_followed[0] == 0x10000); // the floor itself is followed
	std::printf("%s (%d failed)\n", bad ? "FAIL" : "PASS", bad);
	return bad;
}
