// Kit mca2, part p8: the packet index and its readers against word-for-word copies of the old walks' extraction
// (each with ITS OWN length rule), over random and hostile streams. Prints "mca2 p8 test: PASS" and exits 0 only
// with no difference.
//   build: clang++ -std=c++20 -O2 -Wall -Wextra -Werror -I <dir holding bc5/mca2_p8.hpp> test_p8.cpp
// Every buffer has 8 dwords of random padding behind its end: the unit's ib_cond_past_end reads one dword of a
// 5-dword COND_EXEC that overruns the buffer, and its copy here does the same.
#include <cinttypes>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>

#include "bc5/mca2_p8.hpp"

using namespace bc5::mca2p8;

static std::mt19937_64 rng(0x70386b6974ull);
static uint32_t rnd(uint32_t n) { return static_cast<uint32_t>(rng() % n); }

static const uint32_t kOps[] = {0x37, 0x49, 0x47, 0x1e, 0x3c, 0x93, 0x22, 0x24, 0x25, 0x27, 0x2c, 0x2d, 0x35, 0x38,
                                0x10, 0x69, 0x76, 0x15, 0x16, 0x3f, 0x33, 0x11, 0x63, 0x46};

static void packet(std::vector<uint32_t>& b, uint32_t op, uint32_t body) { // body = dwords behind the header (>= 1)
	b.push_back(0xC0000000u | ((body - 1) << 16u) | (op << 8u));
	for (uint32_t k = 0; k < body; k++) b.push_back(static_cast<uint32_t>(rng()));
}

// One stream. shape: 0 well formed, 1 hostile (odd types, 0x3fff counts, junk, cut tails), 2 many waits and writes
// (for the pieces), 3 COND_EXEC heavy with a cut tail.
static std::vector<uint32_t> stream(int shape) {
	std::vector<uint32_t> b;
	const uint32_t packets = shape == 2 ? 4 + rnd(40) : rnd(30);
	for (uint32_t k = 0; k < packets; k++) {
		const uint32_t r = rnd(100);
		if (shape == 1 && r < 6) { b.push_back(static_cast<uint32_t>(rng())); continue; }               // junk dword
		if (shape == 1 && r < 10) { b.push_back(0x40000000u | static_cast<uint32_t>(rng() & 0x3fffffffu)); continue; } // type 1
		if (r < 14) { b.push_back(0x80000000u | (shape == 1 ? static_cast<uint32_t>(rng() & 0x3fffffffu) : 0u)); continue; } // type 2
		if (r < 18) { // type 0, sometimes with the count 0x3fff
			const uint32_t c = shape == 1 && rnd(4) == 0 ? 0x3fffu : rnd(4);
			b.push_back((c << 16u) | rnd(0x10000));
			if (c != 0x3fffu) for (uint32_t j = 0; j < c + 1; j++) b.push_back(static_cast<uint32_t>(rng()));
			continue;
		}
		if (shape == 1 && r < 21) { b.push_back(0xC0000000u | (0x3fffu << 16u) | (kOps[rnd(sizeof(kOps) / 4)] << 8u)); continue; } // header-only type 3
		uint32_t op = kOps[rnd(sizeof(kOps) / 4)];
		if (shape == 2 && rnd(2) == 0) op = kOps[rnd(6)];
		if (shape == 3 && rnd(2) == 0) op = 0x22;
		uint32_t body = 1 + rnd(9);
		if (op == 0x22 && rnd(3) != 0) body = 4; // the 5-dword form
		const size_t at = b.size();
		packet(b, op, body);
		if (at + 1 < b.size()) { // shape the operands the readers test
			if (op == 0x3c || op == 0x93) b[at + 1] = (b[at + 1] & ~0x10u) | (rnd(4) != 0 ? 0x10u : 0u); // MEM_SPACE
			if (op == 0x37) b[at + 1] = (b[at + 1] & ~0xf00u) | (rnd(8) << 8u);                            // DST_SEL
			if (op == 0x22 && body == 4) b[at + 4] = rnd(3) == 0 ? rnd(0x4000) : rnd(12);                  // skip count
		}
		if ((op == 0x37 || op == 0x49 || op == 0x47 || op == 0x1e || op == 0x3c || op == 0x93) && body >= 3) { // few labels, so that waits meet earlier writes
			const uint32_t lo = op == 0x49 ? 3 : 2;
			if (at + lo + 1 < b.size()) {
				b[at + lo]     = 0x1000u * (1 + rnd(6));
				b[at + lo + 1] = rnd(3);
			}
		}
	}
	if ((shape == 1 || shape == 3) && !b.empty() && rnd(2) == 0) { // a last packet that runs past the end
		const uint32_t op = shape == 3 || rnd(3) == 0 ? 0x22u : kOps[rnd(sizeof(kOps) / 4)];
		const uint32_t body = op == 0x22 && rnd(4) != 0 ? 4 : 2 + rnd(9);
		b.push_back(0xC0000000u | ((body - 1) << 16u) | (op << 8u));
		const uint32_t keep = rnd(body); // fewer than body dwords follow
		for (uint32_t k = 0; k < keep; k++) b.push_back(static_cast<uint32_t>(rng()));
	}
	return b;
}

static uint64_t fails = 0;
static void fail(const char* what, uint32_t n) {
	if (fails++ < 20) std::printf("FAIL: %s (buffer of %u dwords)\n", what, n);
}

int main() {
	uint64_t streams = 0, overruns = 0, events = 0, pieces = 0, refused = 0, refused_would_differ = 0, with_waits = 0, with_draw = 0, cond_tail = 0, split_events = 0;
	Index x;
	for (int round = 0; round < 400000; round++) {
		const int             shape = round % 4;
		std::vector<uint32_t> buf   = stream(shape);
		const auto            n     = static_cast<uint32_t>(buf.size());
		for (int k = 0; k < 8; k++) buf.push_back(static_cast<uint32_t>(rng())); // the padding behind the end
		const uint32_t* ib = buf.data();
		build(x, ib, n);
		streams++;
		events += x.ev.size();
		if (x.end < n) overruns++;
		if (x.end > n) fail("the index walk ran past the end", n);

		{ // 1. piece_check's wait list
			std::vector<size_t> a, b;
			ix_waits(x, ib, n, a);
			old_waits(ib, n, b);
			if (a != b) fail("waits", n);
			if (!b.empty()) with_waits++;
		}
		{ // 2. ib_has_draw
			const bool b = old_has_draw(ib, n);
			if (ix_has_draw(x) != b) fail("has_draw", n);
			if (b) with_draw++;
		}
		{ // 3. submit_split's loop, stepped through the index, against the old loop
			std::vector<SplitEv> a, b;
			split_trace(ib, n, &x, a);
			split_trace(ib, n, nullptr, b);
			if (!(a == b)) fail("split trace", n);
			split_events += b.size();
		}
		// 4. ib_cond_past_end and f10_note on the whole buffer and on every kind of piece submit_split can cut:
		//    from 0 or a wait packet, to a wait packet or the end
		std::vector<uint32_t> cuts = {0};
		for (const Ev& e: x.ev)
			if ((e.kind & kWait) != 0 && e.off != 0) cuts.push_back(e.off);
		cuts.push_back(n);
		for (int t = 0; t < 6 && n != 0; t++) {
			size_t ia = t == 0 ? 0 : rnd(static_cast<uint32_t>(cuts.size() - 1));
			size_t ib2 = t == 0 ? cuts.size() - 1 : ia + 1 + rnd(static_cast<uint32_t>(cuts.size() - 1 - ia));
			const uint32_t lo = cuts[ia], hi = cuts[ib2];
			if (hi <= lo) continue;
			uint32_t got = ~0u;
			if (!covers(x, ib + lo, hi - lo, &got) || got != lo) {
				fail("covers() refused a piece submit_split can cut", n);
				continue;
			}
			pieces++;
			bool       any_a = false, any_b = false;
			const bool pa = ix_cond_past_end(x, ib + lo, lo, hi - lo, &any_a);
			const bool pb = old_cond_past_end(ib + lo, hi - lo, &any_b);
			if (pa != pb || any_a != any_b) fail("cond_past_end", n);
			if (hi == n && x.end < n && (ib[x.end] >> 30u) == 3 && ((ib[x.end] >> 8u) & 0xffu) == 0x22) cond_tail++;
			std::vector<uint64_t> oa, ob;
			if (rnd(2) == 0) oa = ob = {0x1000u, 0x2000u | (1ull << 32u)}; // addresses the slot already holds
			ix_f10_note(x, oa, ib + lo, lo, hi - lo);
			old_f10_note(ob, ib + lo, hi - lo);
			if (oa != ob) fail("f10_note", n);
		}
		// 5. pieces that are NOT such cuts (any start, any length): covers() must say "not usable" unless the piece
		//    happens to be a valid cut, and the reader with its fallback gives the old result. How often the index
		//    WOULD have been wrong on a refused piece is counted: that is what the refusal is for.
		for (int t = 0; t < 4 && n > 1; t++) {
			const uint32_t lo = rnd(n), len = 1 + rnd(n - lo);
			uint32_t       got = ~0u;
			const bool     ok = covers(x, ib + lo, len, &got);
			const bool     valid = (lo == 0 || is_wait_at(x, lo)) && (lo + len == n || is_wait_at(x, lo + len));
			if (ok != valid) fail("covers() and the cut rule disagree", n);
			bool       any_o = false, any_r = false;
			const bool po = old_cond_past_end(ib + lo, len, &any_o);
			bool       pr = false;
			if (ok) pr = ix_cond_past_end(x, ib + lo, got, len, &any_r);
			else pr = old_cond_past_end(ib + lo, len, &any_r); // the fallback: the old walk
			if (po != pr || any_o != any_r) fail("cond_past_end with fallback", n);
			std::vector<uint64_t> oo, orr;
			old_f10_note(oo, ib + lo, len);
			if (ok) ix_f10_note(x, orr, ib + lo, got, len);
			else old_f10_note(orr, ib + lo, len);
			if (oo != orr) fail("f10_note with fallback", n);
			if (!ok) {
				refused++;
				bool       any_w = false;
				const bool pw = ix_cond_past_end(x, ib + lo, lo, len, &any_w);
				std::vector<uint64_t> ow;
				ix_f10_note(x, ow, ib + lo, lo, len);
				if (pw != po || any_w != any_o || ow != oo) refused_would_differ++;
			}
		}
		// 6. a buffer that is not the indexed one at all (a host-built prefix): never covered
		{
			static const uint32_t other[4] = {0x80000000u, 0x80000000u, 0x80000000u, 0x80000000u};
			uint32_t              got      = 0;
			if (covers(x, other, 4, &got)) fail("covers() accepted a foreign buffer", n);
			if (n != 0 && covers(x, ib, 0, &got)) fail("covers() accepted an empty piece", n);
		}
	}
	std::printf("mca2 p8 test: %" PRIu64 " streams (%" PRIu64 " ending in a packet that overruns), %" PRIu64 " indexed packets, %" PRIu64 " with waits, %" PRIu64
	            " with a draw, %" PRIu64 " split events; %" PRIu64 " pieces compared (%" PRIu64 " with an overrunning COND_EXEC at their end); %" PRIu64
	            " arbitrary pieces refused, on %" PRIu64 " of them the index would have differed from the old walk\n",
	            streams, overruns, events, with_waits, with_draw, split_events, pieces, cond_tail, refused, refused_would_differ);
	if (fails != 0) {
		std::printf("mca2 p8 test: FAIL (%" PRIu64 " differences)\n", fails);
		return 1;
	}
	if (overruns == 0 || cond_tail == 0 || refused_would_differ == 0 || pieces == 0) {
		std::printf("mca2 p8 test: FAIL (a case the test must meet was never generated)\n");
		return 1;
	}
	std::printf("mca2 p8 test: PASS\n");
	return 0;
}
