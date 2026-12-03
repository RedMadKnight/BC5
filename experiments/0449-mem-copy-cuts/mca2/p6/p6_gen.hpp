// Kit mca2 (p6): generated compute buffers for test_p6.cpp and the stand-in. Random and hostile shapes: label writes
// of every form the two walks know (and the forms only one of them counts), waits with and without an own write in
// front, short packets, type-0 / type-1 / type-2 dwords, the 0x3fff count, a last packet running past the end,
// dispatches of every refusal kind.
#pragma once
#include <cstdint>
#include <random>
#include <vector>

namespace p6gen {

inline uint32_t rnd(std::mt19937_64& g, uint32_t n) { return static_cast<uint32_t>(g() % n); }
inline uint32_t hdr(uint32_t op, uint32_t len) { return 0xC0000000u | ((len - 2) << 16u) | (op << 8u); }

// `labels`: the address of label 0; label k is at labels + 8 * k. `flavour`: 0 mixed, 1 no dispatch at all,
// 2 indirect dispatches as the only refusal reason. `safe`: every wait names a real label.
inline void buffer(std::mt19937_64& g, std::vector<uint32_t>& b, uint64_t labels, uint32_t nlabels, uint32_t max_dwords, uint32_t flavour, bool safe = false) {
	b.clear();
	const uint32_t packets = 1 + rnd(g, 24);
	const auto     lab     = [&] { return labels + 8ull * rnd(g, nlabels); };
	const auto     lo      = [](uint64_t a) { return static_cast<uint32_t>(a) | 0u; };
	const auto     hi      = [](uint64_t a) { return static_cast<uint32_t>(a >> 32u) & 0xffffu; };
	for (uint32_t k = 0; k < packets && b.size() + 12 < max_dwords; k++) {
		const uint32_t kind = rnd(g, 100);
		if (kind < 18) { // SET_SH_REG
			const uint32_t n = 1 + rnd(g, 5);
			b.push_back(hdr(0x76, n + 2));
			b.push_back(0x200u + rnd(g, 0x80));
			for (uint32_t i = 0; i < n; i++) b.push_back(static_cast<uint32_t>(g()));
		} else if (kind < 24) { // NOP with a body
			const uint32_t n = 2 + rnd(g, 4);
			b.push_back(hdr(0x10, n));
			for (uint32_t i = 1; i < n; i++) b.push_back(static_cast<uint32_t>(g()));
		} else if (kind < 28) {
			b.push_back(0x80000000u); // type 2
		} else if (kind < 40) { // WRITE_DATA: the destination decides whether acb_ready counts it; the tail walk counts all
			static const uint32_t dst[] = {0, 1, 2, 5, 4, 1, 5};
			const uint64_t        a     = lab();
			const uint32_t        len   = rnd(g, 8) == 0 ? 3 : 5;
			b.push_back(hdr(0x37, len));
			b.push_back(dst[rnd(g, 7)] << 8u);
			b.push_back(lo(a) | rnd(g, 4));
			if (len == 5) {
				b.push_back(hi(a));
				b.push_back(rnd(g, 4));
			}
		} else if (kind < 46) { // 0x49: label in dwords 3 and 4, six dwords or more
			const uint64_t a   = lab();
			const uint32_t len = rnd(g, 5) == 0 ? 5 : 6 + rnd(g, 2);
			b.push_back(hdr(0x49, len));
			b.push_back(rnd(g, 16));
			b.push_back(static_cast<uint32_t>(g()));
			b.push_back(lo(a));
			b.push_back(hi(a));
			for (uint32_t i = 5; i < len; i++) b.push_back(rnd(g, 4));
		} else if (kind < 52) { // 0x47 / 0x1e
			const uint64_t a   = lab();
			const uint32_t len = rnd(g, 6) == 0 ? 3 : 4 + rnd(g, 3);
			b.push_back(hdr(rnd(g, 2) != 0 ? 0x47 : 0x1e, len));
			b.push_back(rnd(g, 16));
			b.push_back(lo(a));
			if (len >= 4) b.push_back(hi(a));
			for (uint32_t i = 4; i < len; i++) b.push_back(rnd(g, 4));
		} else if (kind < 66) { // WAIT_REG_MEM
			const uint64_t a   = lab();
			const uint32_t len = rnd(g, 10) == 0 ? 3 : 7;
			b.push_back(hdr(0x3c, len));
			b.push_back((rnd(g, 8) == 0 ? 0u : 0x10u) | (1 + rnd(g, 6))); // memory space mostly; function
			b.push_back(lo(a));
			if (len == 7) {
				b.push_back(hi(a));
				b.push_back(rnd(g, 3)); // reference
				b.push_back(0xffffffffu);
				b.push_back(10);
			}
		} else if (kind < 72) { // WAIT_REG_MEM64
			const uint64_t a = lab();
			b.push_back(hdr(0x93, 9));
			b.push_back(0x10u | (1 + rnd(g, 6)));
			b.push_back(lo(a));
			b.push_back(hi(a));
			b.push_back(rnd(g, 3));
			b.push_back(0);
			b.push_back(0xffffffffu);
			b.push_back(0xffffffffu);
			b.push_back(10);
		} else if (kind < 80) { // DISPATCH_DIRECT
			if (flavour == 1) continue;
			b.push_back(hdr(0x15, 5));
			b.push_back(1 + rnd(g, 8));
			b.push_back(1 + rnd(g, 8));
			b.push_back(1);
			b.push_back(flavour == 0 && rnd(g, 12) == 0 ? 0x3u : (rnd(g, 2) != 0 ? 0x1u : 0x23u));
		} else if (kind < 88) { // DISPATCH_INDIRECT, the MEC form (rarely the GFX form or PARTIAL_TG_EN)
			if (flavour == 1) continue;
			const uint64_t a   = lab();
			const uint32_t len = flavour == 0 && rnd(g, 10) == 0 ? 3 : 4;
			b.push_back(hdr(0x16, len));
			b.push_back(lo(a));
			if (len == 4) b.push_back(hi(a));
			b.push_back(flavour == 0 && rnd(g, 10) == 0 ? 0x3u : 0x1u);
		} else if (kind < 90) { // a draw
			if (flavour != 0) continue;
			b.push_back(hdr(0x2d, 3));
			b.push_back(3);
			b.push_back(2);
		} else if (kind < 93) { // type 0
			const uint32_t n = 1 + rnd(g, 3);
			b.push_back(((n - 1) << 16u) | (0x2000u + rnd(g, 0x100)));
			for (uint32_t i = 0; i < n; i++) b.push_back(static_cast<uint32_t>(g()));
		} else if (kind < 95) { // the 0x3fff count: one dword
			b.push_back(0xC0000000u | (0x3fffu << 16u) | ((rnd(g, 2) != 0 ? 0x3cu : 0x10u) << 8u));
		} else if (kind < 96) {
			b.push_back(0x40000000u | rnd(g, 0x1000)); // type 1
		} else if (kind < 98) { // random dwords (not for the stand-in: a random wait would name a random address, which is read)
			b.push_back(safe ? 0x80000000u : static_cast<uint32_t>(g()));
		} else { // a packet that runs past the end of the buffer
			b.push_back(hdr(rnd(g, 2) != 0 ? 0x3c : 0x37, 40 + rnd(g, 100)));
			b.push_back(0x110u);
			break;
		}
	}
	if (b.empty()) b.push_back(0x80000000u);
}

} // namespace p6gen
