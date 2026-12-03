// SPDX-License-Identifier: GPL-2.0-only
// Kit mca1: proposal 7 on the real, patched src/full_state.cpp (no stand-in). Random trackers are built through
// Tracker::apply from SET packets in all four register spaces (inside the flat arrays, across their ends into the
// overflow maps, runs longer than one packet may carry), CLEAR_STATE and the index packets; every prefix is hashed.
//   clang++ -std=c++20 -O2 -Wall -Wextra -Werror -I <patched backend>/include test_prefix_real.cpp \
//           <patched backend>/src/full_state.cpp -o test_prefix_real
// Run it three times (dryrun.sh): no word; BC5_MCA_PREFIX_FAST=1; BC5_MCA_PREFIX_FAST=1 BC5_MCA_CHECK=1. The printed
// hash must be the same in all three, the fast runs must count their prefixes, and DIFFERENCES must be 0.
#include "bc5/full_state.hpp"
#include "bc5/mca.hpp"

#include <cinttypes>
#include <random>

int main() {
    using namespace bc5;
    std::mt19937_64 rng(0x70667831ull);
    const auto rnd = [&](std::uint32_t n) { return static_cast<std::uint32_t>(rng() % n); };
    static const std::uint8_t set_op[4] = {0x68, 0x69, 0x76, 0x79};         // full_state.cpp:62
    static const std::uint32_t sizes[4] = {0xc00, 0x2000, 0x400, 0x4000};   // full_state.hpp:112
    std::uint64_t h = 0xcbf29ce484222325ull, dwords = 0, prefixes = 0;
    full_state::Tracker t;
    for (int round = 0; round < 3000; ++round) {
        std::vector<std::uint32_t> ib;
        const std::uint32_t packets = 1 + rnd(30);
        for (std::uint32_t p = 0; p < packets; ++p) {
            const std::uint32_t kind = rnd(20);
            if (kind == 0) {
                ib.insert(ib.end(), {0xC0001200u, 0u}); // CLEAR_STATE
            } else if (kind == 1) {
                ib.insert(ib.end(), {0xC0002f00u, 1u + rnd(8)}); // NUM_INSTANCES
            } else if (kind == 2) {
                ib.insert(ib.end(), {0xC0002a00u, rnd(2)}); // INDEX_TYPE
            } else {
                const int s = static_cast<int>(rnd(4));
                const std::uint32_t n = 1 + rnd(round % 13 == 0 ? 600 : 24);
                const std::uint32_t first = rnd(sizes[s] + 48);
                ib.push_back(0xC0000000u | (n << 16) | (static_cast<std::uint32_t>(set_op[s]) << 8));
                ib.push_back(first);
                for (std::uint32_t k = 0; k < n; ++k) ib.push_back(static_cast<std::uint32_t>(rng()));
            }
        }
        full_state::Stats st;
        t.apply(ib, nullptr, st);
        const std::vector<std::uint32_t> prefix = t.emit_prefix();
        h = mca::fnv(h, prefix.data(), prefix.size() * 4);
        dwords += prefix.size();
        prefixes++;
        if (round % 97 == 96) t = full_state::Tracker(); // a fresh tracker now and then
    }
    mca::summary("at close");
    std::printf("prefix: %" PRIu64 " prefixes, %" PRIu64 " dwords, hash %016" PRIx64 ", fast %" PRIu64 ", differences %" PRIu64 "\n", prefixes, dwords, h,
                mca::counters().prefixes.load(), mca::bad_total());
    return mca::bad_total() == 0 ? 0 : 1;
}
