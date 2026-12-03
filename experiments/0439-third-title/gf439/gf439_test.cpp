// SPDX-License-Identifier: GPL-2.0
// BC5 experiment 0439 (tag gf439, the arming form): the decisions of include/bc5/gf439.hpp, with a small model of a run.
#include <bc5/gf439.hpp>

#include <catch2/catch_test_macros.hpp>

#include <map>
#include <set>
#include <vector>

using namespace bc5::gf439;

namespace {
// A run as the host sees it: views (va -> size), the named and armed views, the imported bytes, the detector's state.
struct Run {
    std::map<uint64_t, uint64_t> views; // va -> size
    std::set<uint64_t>           named_views, armed_views, whole_views;
    uint64_t                     imported = 0;
    State                        st = State::armed;
    bool                         wide_word = true;
    uint64_t view_of(uint64_t a) const {
        for (const auto& [va, sz]: views)
            if (a >= va && a < va + sz) return va;
        return 0;
    }
    void promote(uint64_t va) {
        if (va != 0 && whole_views.insert(va).second) imported += views.at(va);
    }
    void name(uint64_t lo, uint64_t bytes) { // a job names [lo, lo + bytes)
        switch (on_name(bytes, st, wide_word)) {
        case Name::import: named_views.insert(view_of(lo)); imported += bytes; break;
        case Name::arm: armed_views.insert(view_of(lo)); break;
        case Name::promote_view: promote(view_of(lo)); break;
        case Name::count_only: break;
        }
    }
    void scan(bool found, bool sd_ok = true) { // a detector pass; an asked promotion is carried out at the next submit
        st = after_scan(st, found, sd_ok);
        if (st == State::asked) {
            for (const uint64_t v: named_views) promote(v);
            for (const uint64_t v: armed_views) promote(v);
            st = State::promoted;
        }
    }
};
constexpr uint64_t MiB = 1ull << 20u;
} // namespace

TEST_CASE("before the promotion: a narrow range is imported, a wide one only arms its view", "[gf439]") {
    CHECK(on_name(2 * MiB, State::armed, true) == Name::import);
    CHECK(on_name(63 * MiB, State::armed, true) == Name::import);
    CHECK(on_name(64 * MiB, State::armed, true) == Name::arm);
    CHECK(on_name(256 * MiB, State::armed, false) == Name::count_only);
    CHECK(on_name(2 * MiB, State::promoted, true) == Name::promote_view);
    CHECK(on_name(256 * MiB, State::promoted, true) == Name::promote_view);
    CHECK(on_name(256 * MiB, State::promoted, false) == Name::count_only);
}

TEST_CASE("the detector: data and no soft-dirty page is the GPU's first write", "[gf439]") {
    CHECK(gpu_first(true, false));
    CHECK_FALSE(gpu_first(true, true));
    CHECK_FALSE(gpu_first(false, false));
    CHECK(after_scan(State::armed, false, true) == State::armed);
    CHECK(after_scan(State::armed, true, true) == State::asked);
    CHECK(after_scan(State::armed, false, false) == State::asked);
    CHECK(after_scan(State::promoted, true, true) == State::promoted);
}

TEST_CASE("armed views are scanned every tick, the others every fifth", "[gf439]") {
    int armed = 0, other = 0;
    for (uint64_t t = 0; t < 50; t++) {
        armed += scanned_at(t, true) ? 1 : 0;
        other += scanned_at(t, false) ? 1 : 0;
    }
    CHECK(armed == 50);
    CHECK(other == 10);
}

TEST_CASE("x439gf's first title: wide spans in nine views import nothing without a GPU-first write", "[gf439]") {
    Run r;
    r.views = {{0x1000000000ull, 3232 * MiB}, {0x10ca000000ull, 4608 * MiB}, {0x500000000ull, 2172 * MiB}};
    r.name(0x1000000000ull + 16 * MiB, 256 * MiB); // the capped raw-buffer spans of 11-28
    r.name(0x10ca000000ull, 256 * MiB);
    r.name(0x500000000ull + 4 * MiB, 74 * MiB);
    r.name(0x1000000000ull + 900 * MiB, 2 * MiB); // and a narrow one
    for (int k = 0; k < 2000; k++) r.scan(false); // 200 s at 0.1 s, never a GPU-first chunk
    CHECK(r.whole_views.empty());
    CHECK(r.imported == 2 * MiB);
}

TEST_CASE("a GPU-first chunk promotes the named and the armed views; later names promote theirs", "[gf439]") {
    Run r;
    r.views = {{0x5000000000ull, 3400 * MiB}, {0x2000000000ull, 618 * MiB}, {0x3000000000ull, 100 * MiB}};
    r.name(0x50bf87a000ull, 256 * MiB); // PM1's span: arms the view, imports nothing
    CHECK(r.imported == 0);
    r.name(0x2000000000ull + 2 * MiB, 2 * MiB);
    r.scan(true);
    CHECK(r.st == State::promoted);
    CHECK((r.whole_views == std::set<uint64_t> {0x5000000000ull, 0x2000000000ull}));
    r.name(0x3000000000ull, 2 * MiB);
    CHECK(r.whole_views.count(0x3000000000ull) == 1);
}

TEST_CASE("sl439: the binary search finds the view the linear walk finds", "[gf439]") {
    struct V {
        uint64_t va, size;
    };
    // sorted, non-overlapping views with gaps, of mixed sizes (the second title has about 26,000)
    std::vector<V> views;
    uint64_t       x = 0x1000000000ull, seed = 12345;
    for (int k = 0; k < 3000; k++) {
        seed = seed * 6364136223846793005ull + 1442695040888963407ull;
        const uint64_t size = (1 + (seed >> 40) % 64) * 0x4000ull, gap = ((seed >> 20) % 3) * 0x4000ull;
        views.push_back({x, size});
        x += size + gap;
    }
    int checked = 0, mismatch = 0;
    for (uint64_t a = 0x1000000000ull - 0x8000ull; a < x + 0x8000ull; a += 0x1d37ull) {
        const auto s = find_view(views.begin(), views.end(), a, true);
        const auto l = find_view(views.begin(), views.end(), a, false);
        if (s != l) mismatch++;
        checked++;
    }
    CHECK(checked > 100000);
    CHECK(mismatch == 0);
    // the edges: the first byte, the last byte, one past a view, an empty list
    CHECK(find_view(views.begin(), views.end(), views[5].va, true) == views.begin() + 5);
    CHECK(find_view(views.begin(), views.end(), views[5].va + views[5].size - 1, true) == views.begin() + 5);
    const auto past = find_view(views.begin(), views.end(), views[5].va + views[5].size, true);
    CHECK((past == views.end() || past == views.begin() + 6));
    std::vector<V> none;
    CHECK(find_view(none.begin(), none.end(), 0x1000ull, true) == none.end());
}
