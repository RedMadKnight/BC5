// SPDX-License-Identifier: GPL-2.0-only
// Kit mca1: the device-free test of bc5/mca.hpp. Builds anywhere (C++20, no dependency):
//   clang++ -std=c++20 -O2 -Wall -Wextra -Werror -I <dir holding bc5/mca.hpp> test_mca.cpp -o test_mca && ./test_mca
// It holds the new code against the old code, word for word copies of what Device::submit and emit_prefix do today:
//   1. survey() against executed_offsets_of, has_draw_or_dispatch, the re-point pass's IB test and any_checked, over
//      random packet streams with random filter verdicts (kept, NOP-ed, rewritten in place) and hostile shapes;
//   2. write_job() against the old image copy, byte for byte, over random layouts;
//   3. emit_space_fast() against the old for_each loop, over random register files with overflow entries.
// Exit code 0 and the line "mca1 test: PASS" only when no difference was found.
#include "bc5/mca.hpp"

#include <cinttypes>
#include <map>
#include <random>

namespace {

constexpr std::uint32_t kNop = 0xffff1000u; // policy::kNop

// policy::is_draw_or_dispatch's list (backend/src/policy.cpp:282-296), repeated here for the test only
bool is_draw(std::uint8_t op) {
    switch (op) {
    case 0x15: case 0x16: case 0x25: case 0x27: case 0x2d: case 0x35: case 0x38: case 0x24: case 0x2c:
        return true;
    default:
        return false;
    }
}
// indirect_check's checked_dims (backend/src/indirect_check.cpp:47-59) for the GFX ring and the compute ring
bool checked(std::uint32_t h, std::size_t len, bool compute_ring) {
    if (h >> 30 != 3) return false;
    const std::uint32_t op = (h >> 8) & 0xff;
    if (op == 0x16 && len == (compute_ring ? 4u : 3u)) return true;
    if (compute_ring) return false;
    return (op == 0x24 || op == 0x25) && len == 5;
}
std::size_t plen(std::uint32_t h) { // has_draw_or_dispatch's and indirect_check::packet_len's rule
    const std::uint32_t type = h >> 30;
    if (type == 3 || type == 0) {
        const std::uint32_t count = (h >> 16) & 0x3fff;
        return count == 0x3fff ? 1 : count + 2;
    }
    return 1;
}
bool has_draw_old(const std::uint32_t *d, std::size_t n) { // direct.cpp:1153-1166
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = d[i];
        const std::uint32_t type = h >> 30;
        const std::uint32_t count = (h >> 16) & 0x3fff;
        std::size_t len = 1;
        if (type == 3 || type == 0) len = count == 0x3fff ? 1 : count + 2;
        if (type == 3 && count != 0x3fff && is_draw(static_cast<std::uint8_t>((h >> 8) & 0xff))) return true;
        i += len;
    }
    return false;
}
bool any_checked_old(const std::uint32_t *d, std::size_t n, bool comp) { // indirect_check.cpp:72-80
    for (std::size_t i = 0; i < n;) {
        const std::size_t len = plen(d[i]);
        if (checked(d[i], len, comp)) return true;
        i += len;
    }
    return false;
}

std::mt19937_64 rng(0x6d636131ull);
std::uint32_t rnd(std::uint32_t n) { return static_cast<std::uint32_t>(rng() % n); }

std::uint32_t pkt3(std::uint32_t op, std::uint32_t len) { return 0xC0000000u | ((len - 2) << 16) | (op << 8); }

int failures = 0;
void fail(const char *what, int round) {
    if (failures++ < 20) std::fprintf(stderr, "FAIL: %s (round %d)\n", what, round);
}

void test_survey(int rounds) {
    static const std::uint32_t ops[] = {0x10, 0x15, 0x16, 0x24, 0x25, 0x27, 0x2d, 0x3f, 0x33, 0x68, 0x69, 0x76, 0x79, 0x37, 0x40, 0x46, 0x50, 0x3c};
    std::uint64_t valid = 0, with_draw = 0, with_ib = 0, with_checked = 0;
    for (int r = 0; r < rounds; ++r) {
        const bool hostile = rnd(8) == 0;
        std::vector<std::uint32_t> src;
        const std::uint32_t packets = rnd(40);
        for (std::uint32_t p = 0; p < packets; ++p) {
            const std::uint32_t kind = rnd(hostile ? 12 : 9);
            if (kind == 9) { // type 1
                src.push_back(0x40000000u | rnd(0xffff));
            } else if (kind == 10) { // type 0, sometimes with the count 0x3fff
                const std::uint32_t c = rnd(3) == 0 ? 0x3fffu : rnd(4);
                src.push_back((c << 16) | rnd(0xffff));
                for (std::uint32_t k = 0; k < (c == 0x3fffu ? rnd(3) : c + 1); ++k) src.push_back(static_cast<std::uint32_t>(rng()));
            } else if (kind == 11) { // a body that runs past the end
                src.push_back(pkt3(0x37, 2 + rnd(60)));
            } else if (kind == 8) { // type 2
                src.push_back(0x80000000u);
            } else if (kind == 7) { // the one-dword NOP as the title's own
                src.push_back(kNop);
            } else {
                const std::uint32_t op = ops[rnd(sizeof(ops) / sizeof(ops[0]))];
                const std::uint32_t len = 2 + rnd(7);
                src.push_back(pkt3(op, len));
                for (std::uint32_t k = 1; k < len; ++k) src.push_back(static_cast<std::uint32_t>(rng()));
            }
        }
        // the filter's verdicts, in place: kept, NOP-ed whole, an operand NOP-ed inside the packet, or (hostile) a
        // rewrite that changes the packet structure
        std::vector<std::uint32_t> out = src;
        for (std::size_t i = 0; i < src.size();) {
            const std::uint32_t h = src[i];
            const std::uint32_t type = h >> 30;
            std::size_t len = 1;
            if (type == 3) {
                const std::uint32_t c = (h >> 16) & 0x3fff;
                len = c == 0x3fff ? 1 : c + 2;
            } else if (type == 0) {
                len = ((h >> 16) & 0x3fff) + 2;
            } else if (type == 1) {
                break;
            }
            if (i + len > src.size()) break;
            const std::uint32_t v = rnd(hostile ? 10 : 8);
            if (v == 0) {
                for (std::size_t k = 0; k < len; ++k) out[i + k] = kNop;
            } else if (v == 1 && len >= 4) {
                out[i + 3] = kNop; // policy.cpp:698
            } else if (v == 8 && len >= 4) {
                out[i] = pkt3(0x2d, 2); // a shorter packet in the old one's place: its tail is parsed as headers
                out[i + 2] = pkt3(0x3f, 4);
            } else if (v == 9 && len >= 2) {
                out[i] = kNop; // a header NOP-ed, the body left
            }
            i += len;
        }
        for (int comp = 0; comp < 2; ++comp) {
            std::vector<std::uint32_t> ex_old, ex_new;
            bc5::mca::executed_offsets_old(src, out.data(), ex_old);
            const bc5::mca::Survey s = bc5::mca::survey(src, out.data(), kNop, ex_new, is_draw,
                                                        [comp](std::uint32_t h, std::size_t len) { return checked(h, len, comp != 0); });
            if (ex_old != ex_new) fail("executed offsets differ", r);
            if (!s.valid) continue;
            valid++;
            const bool d = has_draw_old(out.data(), out.size());
            const bool b = bc5::mca::any_ib_old(out.data(), out.size());
            const bool c = any_checked_old(out.data(), out.size(), comp != 0);
            with_draw += d;
            with_ib += b;
            with_checked += c;
            if (s.any_draw != d) fail("valid survey: any_draw differs from has_draw_or_dispatch", r);
            if (s.any_ib != b) fail("valid survey: any_ib differs from the re-point pass's test", r);
            if (s.any_checked != c) fail("valid survey: any_checked differs from indirect_check::any_checked", r);
        }
    }
    std::printf("survey: %d streams x 2 rings, %" PRIu64 " valid surveys (%" PRIu64 " with a draw, %" PRIu64 " with an IB, %" PRIu64 " with a checked packet)\n",
                rounds, valid, with_draw, with_ib, with_checked);
    if (valid < static_cast<std::uint64_t>(rounds) / 2) fail("too few valid surveys: the test does not exercise the facts", -1);
}

void test_write(int rounds) {
    for (int r = 0; r < rounds; ++r) {
        const std::size_t pro_padded = 8 * rnd(4);
        const std::size_t main_n = 1 + rnd(300);
        const std::size_t epi = rnd(3) == 0 ? 0 : 1 + rnd(20);
        const std::size_t padded = (main_n + epi + 7) & ~std::size_t{7};
        const std::size_t behind = 8 * rnd(40);
        const std::size_t total = pro_padded + padded + behind;
        std::vector<std::uint32_t> image(total), main(main_n), epi_v(epi);
        for (auto &v : image) v = static_cast<std::uint32_t>(rng()); // prologue, later pieces and stale dwords
        for (auto &v : main) v = static_cast<std::uint32_t>(rng());
        for (auto &v : epi_v) v = static_cast<std::uint32_t>(rng());
        // the new way first (the image's main piece still holds stale dwords, as in Device::submit)
        std::vector<unsigned char> slot_new(total * 4, 0xa5), slot_old(total * 4, 0x5a);
        bc5::mca::Writer w{slot_new.data(), true};
        std::vector<std::uint32_t> tail;
        if (!bc5::mca::write_job(w, image.data(), total * 4, pro_padded, padded, main, epi_v, kNop, tail)) fail("write_job refused a valid layout", r);
        // the old way: direct.cpp:1538-1540, then the one memcpy of 1638
        std::uint32_t *dst = image.data();
        for (std::size_t i = 0; i < main_n; ++i) dst[pro_padded + i] = main[i];
        for (std::size_t i = main_n; i < padded; ++i) dst[pro_padded + i] = kNop;
        for (std::size_t i = 0; i < epi; ++i) dst[pro_padded + main_n + i] = epi_v[i];
        std::memcpy(slot_old.data(), image.data(), total * 4);
        if (slot_old != slot_new) fail("write_job: the scratch bytes differ from the old copy's", r);
        if (bc5::mca::fnv(0xcbf29ce484222325ull, image.data(), total * 4) != w.h) fail("write_job: the hashes differ though the bytes are equal", r);
    }
    { // a layout the rule refuses: the caller then copies the old way
        std::vector<std::uint32_t> image(16), main(10), epi_v(8), tail;
        std::vector<unsigned char> slot(64);
        bc5::mca::Writer w{slot.data(), false};
        if (bc5::mca::write_job(w, image.data(), 64, 0, 16, main, epi_v, kNop, tail) || w.at != 0) fail("write_job accepted an epilogue that does not fit", -1);
    }
    std::printf("write_job: %d layouts, byte for byte against the old image copy\n", rounds);
}

void test_prefix(int rounds) {
    static const std::size_t sizes[4] = {0xc00, 0x2000, 0x400, 0x4000}; // full_state.hpp:112
    static const std::uint8_t set_op[4] = {0x68, 0x69, 0x76, 0x79};      // full_state.cpp:62
    std::uint64_t dwords = 0;
    for (int r = 0; r < rounds; ++r) {
        for (int s = 0; s < 4; ++s) {
            std::vector<std::uint8_t> has(sizes[s], 0);
            std::vector<std::uint32_t> value(sizes[s], 0);
            std::map<std::uint32_t, std::uint32_t> overflow;
            const std::uint32_t runs = rnd(r % 7 == 0 ? 2 : 60);
            for (std::uint32_t k = 0; k < runs; ++k) {
                std::uint32_t off = rnd(static_cast<std::uint32_t>(sizes[s]) + 64);
                const std::uint32_t n = 1 + rnd(r % 11 == 0 ? 0x4100 : 40); // sometimes past the 0x3ffe-value split
                for (std::uint32_t j = 0; j < n; ++j, ++off) {
                    const auto v = static_cast<std::uint32_t>(rng());
                    if (off < sizes[s]) {
                        has[off] = 1;
                        value[off] = v;
                    } else {
                        overflow[off] = v;
                    }
                }
            }
            // the old loop: full_state.cpp:268-286 with RegFile::for_each (full_state.hpp:104-108)
            std::vector<std::uint32_t> a, b;
            {
                std::uint32_t first = 0;
                std::vector<std::uint32_t> values;
                const auto flush = [&] {
                    if (values.empty()) return;
                    a.push_back(0xC0000000u | (static_cast<std::uint32_t>(values.size() + 1 - 1) << 16) | (static_cast<std::uint32_t>(set_op[s]) << 8));
                    a.push_back(first);
                    a.insert(a.end(), values.begin(), values.end());
                    values.clear();
                };
                const auto f = [&](std::uint32_t off, std::uint32_t v) {
                    if (values.empty() || off != first + values.size() || values.size() >= 0x3fff - 1) {
                        flush();
                        first = off;
                    }
                    values.push_back(v);
                };
                for (std::size_t k = 0; k < has.size(); ++k)
                    if (has[k] != 0) f(static_cast<std::uint32_t>(k), value[k]);
                for (const auto &[k, v] : overflow) f(k, v);
                flush();
            }
            bc5::mca::emit_space_fast(b, set_op[s], has, value, overflow);
            dwords += a.size();
            if (a != b) fail("emit_space_fast: the packets differ from the old loop's", r);
        }
    }
    std::printf("emit_space_fast: %d register sets x 4 spaces, %" PRIu64 " dwords compared\n", rounds, dwords);
}

} // namespace

int main() {
    test_survey(200000);
    test_write(20000);
    test_prefix(600);
    if (failures != 0) {
        std::printf("mca1 test: FAIL (%d)\n", failures);
        return 1;
    }
    std::printf("mca1 test: PASS\n");
    return 0;
}
