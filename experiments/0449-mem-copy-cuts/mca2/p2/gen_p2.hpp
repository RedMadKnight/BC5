// SPDX-License-Identifier: GPL-2.0-only
// Kit mca2, part p2: the generator of packet streams and of "is it mapped" predicates, shared by test_p2.cpp and by
// the stand-in program that standin_p2.py writes. Test code only; it is not installed anywhere.
// The opcodes come from the policy table itself (the `op` rows of pm4-policy.tsv, read from the generated
// policy_tsv.hpp), so a new row is met without a change here; opcodes the table does not know are mixed in.
#pragma once

#include "bc5/policy.hpp"
#include "policy_tsv.hpp"

#include <charconv>
#include <cstdint>
#include <random>
#include <string_view>
#include <vector>

namespace p2gen {

inline std::vector<std::uint8_t> table_ops() {
    std::vector<std::uint8_t> ops;
    std::string_view t = bc5::policy::kPolicyTsv;
    while (!t.empty()) {
        const auto nl = t.find('\n');
        std::string_view line = t.substr(0, nl);
        t = nl == std::string_view::npos ? std::string_view{} : t.substr(nl + 1);
        if (line.substr(0, 5) != "op\t0x") continue;
        line.remove_prefix(5);
        unsigned v = 0;
        const auto r = std::from_chars(line.data(), line.data() + line.size(), v, 16);
        if (r.ec == std::errc{} && v <= 0xff) ops.push_back(static_cast<std::uint8_t>(v));
    }
    return ops;
}

struct Gen {
    std::mt19937_64 rng;
    std::vector<std::uint8_t> ops = table_ops();
    explicit Gen(std::uint64_t seed) : rng(seed) {}
    std::uint32_t rnd(std::uint32_t n) { return static_cast<std::uint32_t>(rng() % n); }

    // One body dword: an address-like low dword from a small pool (so that predicates split them), a small high
    // dword, zero, a small number, or anything.
    std::uint32_t body(std::uint32_t pos) {
        switch (rnd(10)) {
        case 0:
        case 1:
        case 2: return 0x10000000u + rnd(48) * 0x1000u + (rnd(4) == 0 ? rnd(0x1000) : 0u);
        case 3:
        case 4: return rnd(3);
        case 5: return 0;
        case 6: return rnd(0x4000);
        case 7: return (rnd(16) << 8) | rnd(16) | (rnd(2) << 4) | (rnd(4) << 29) | (rnd(4) << 20); // selector-like
        default: return pos == 1 && rnd(3) == 0 ? rnd(0x10000) : static_cast<std::uint32_t>(rng());
        }
    }

    // light: no draw, no dispatch, no INDIRECT_BUFFER (what submit_now probes). no_index_loads: without the three
    // LOAD_*_REG_INDEX opcodes, whose lists the register catcher reads from memory.
    void stream(std::vector<std::uint32_t> &ib, bool light, bool no_index_loads) {
        ib.clear();
        const std::uint32_t packets = 1 + rnd(rnd(8) == 0 ? 60 : 14);
        for (std::uint32_t k = 0; k < packets; ++k) {
            const std::uint32_t kind = rnd(40);
            if (kind == 0) {
                ib.push_back(0x80000000u | rnd(0x1000)); // type 2
            } else if (kind == 1) {
                ib.push_back(0xffff1000u); // the one-dword NOP
            } else if (kind == 2) { // type 0
                const std::uint32_t c = rnd(4);
                ib.push_back((c << 16) | rnd(0xffff));
                for (std::uint32_t j = 0; j <= c; ++j) ib.push_back(body(j + 1));
            } else if (kind == 3) {
                ib.push_back(0x40000000u | static_cast<std::uint32_t>(rng() & 0x3fffffffu)); // type 1
            } else if (kind == 4) {
                ib.push_back(0xC0000000u | (0x3fffu << 16) | (rnd(256) << 8)); // type 3, count 0x3fff: one dword
            } else {
                std::uint32_t op = rnd(12) == 0 ? rnd(256) : ops[rnd(static_cast<std::uint32_t>(ops.size()))];
                if (light && (bc5::policy::is_draw_or_dispatch(static_cast<std::uint8_t>(op)) || op == 0x3f || op == 0x33)) op = 0x37;
                if (no_index_loads && (op == 0x63 || op == 0x64 || op == 0x9f)) op = 0x5f;
                const std::uint32_t len = 2 + rnd(rnd(5) == 0 ? 3 : 11);
                ib.push_back(0xC0000000u | ((len - 2) << 16) | (op << 8) | rnd(4));
                for (std::uint32_t j = 1; j < len; ++j) ib.push_back(body(j));
            }
        }
        if (rnd(16) == 0 && !ib.empty()) { // a last packet that runs past the end
            const std::uint32_t op = ops[rnd(static_cast<std::uint32_t>(ops.size()))];
            ib.push_back(0xC0000000u | ((3 + rnd(9)) << 16) | ((light && (bc5::policy::is_draw_or_dispatch(static_cast<std::uint8_t>(op)) || op == 0x3f || op == 0x33) ? 0x37u : op) << 8));
            for (std::uint32_t j = rnd(3); j > 0; --j) ib.push_back(body(j));
        }
    }
};

// A pure "is [a, a + bytes) mapped" predicate, chosen by (kind, seed): it has no state, so the old code and the new
// may ask it in any order and any number of times.
struct Mapped {
    std::uint32_t kind = 0;
    std::uint64_t seed = 0;
    static std::uint64_t mix(std::uint64_t x) {
        x ^= x >> 33;
        x *= 0xff51afd7ed558ccdull;
        x ^= x >> 33;
        x *= 0xc4ceb9fe1a85ec53ull;
        return x ^ (x >> 33);
    }
    bool page(std::uint64_t pg, std::uint32_t one_in) const { return mix(pg ^ seed) % one_in != 0; }
    bool operator()(std::uint64_t a, std::uint64_t bytes) const {
        const std::uint64_t first = a >> 12, last = (a + (bytes == 0 ? 0 : bytes - 1)) >> 12;
        switch (kind) {
        case 0: return true;
        case 1: return false;
        case 2: return a != 0;
        case 3: return page(first, 2) && page(last, 2);
        case 4: return page(first, 8) && page(last, 8);
        case 5: return page(first, 40) && page(last, 40) && bytes < 0x100000;
        case 6: return (a >> 32) == 0 && page(first, 12);
        case 7: return bytes != 0 && page(first, 8); // tells a question about 0 bytes from one about 4
        case 8: return bytes >= 8 || page(first, 3);  // and a short one from a long one
        default: return page(first, 200) && page(last, 200);
        }
    }
};
inline Mapped mapped_of(Gen &g) { return Mapped{g.rnd(11), g.rng()}; }

} // namespace p2gen
