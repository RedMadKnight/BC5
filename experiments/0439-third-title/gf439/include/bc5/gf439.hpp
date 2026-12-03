// SPDX-License-Identifier: GPL-2.0
// BC5 experiment 0439 (tag gf439, 11-28, second form "arming"): direct memory imported by the GPU's first write, the run-time
// rule that replaces BC5_DIRECT_EAGER_GPU_WRITE's whole-view import at the map call (promotion-design.md; PM1 of 11-26; the
// top session's decisions of 11-28, decision (a) withdrawn after x439gf: the first title's wide spans promoted nine views,
// +3.6 GiB GTT, with no GPU-first write anywhere). This header holds only the decisions, unit-tested without the host;
// bc5LleAgc.cpp (mkgf439.py) calls them.
//   1. Named targets are imported when a job names them, before the job runs: the descriptors behind a command buffer's
//      user data (dt412, with dt439's image descriptors, its strict test and one table deeper) and the colour/depth
//      targets of the shared tree's hint. A named range narrower than kWide is imported as it is.
//   2. A named range of kWide or more (a descriptor's span capped at 256 MiB: on the first title raw buffers with an
//      unbounded record count) imports NOTHING: it arms its view, which the detector then scans every 0.1 s
//      (BC5_0439_GF_WIDE, on unless "0"; with "0" a wide range is only counted). After the run's promotion it promotes
//      its view like any name.
//   3. Detection: the process's soft-dirty bits are cleared at its start, before the title's code runs. A 2 MiB chunk of a
//      direct view that holds data while none of its pages is soft-dirty was written by the GPU first. Armed views are
//      scanned every 0.1 s, the others every 0.5 s.
//   4. Promotion only on a detected GPU-first chunk: every view a job has named or armed so far is imported whole; from
//      then on a view is imported whole when a job first names a range in it. A title that never writes first by the
//      GPU never promotes and pays only its narrow named ranges.
//   5. If the soft-dirty bit cannot be used (the probe at start fails), the run is promoted at once.
//   Every promotion and the fallback print one line on stderr in both builds.
#pragma once

#include <algorithm>
#include <cstdint>

namespace bc5::gf439 {

// 11-29 (tag sl439): the view in [b, e) holding va, or e. `sorted`: the views are in address order and do not overlap
// (the host's DViews::sorted); then a binary search finds the one view a linear walk finds. Otherwise the linear walk,
// first match. A view type has members va and size.
template <class It> It find_view(It b, It e, uint64_t va, bool sorted) {
    if (sorted) {
        const It it = std::partition_point(b, e, [va](const auto &v) { return v.va + v.size <= va; });
        return it != e && va >= it->va ? it : e;
    }
    for (It it = b; it != e; ++it)
        if (va >= it->va && va < it->va + it->size) return it;
    return e;
}

constexpr uint64_t kWide       = 64ull << 20u; // a named range this wide or wider is a capped descriptor span, not a target
constexpr uint64_t kChunk      = 2ull << 20u;  // BC5's import granule of direct memory
constexpr uint32_t kArmedMs    = 100;          // the scan interval of an armed view
constexpr uint32_t kUnarmedMs  = 500;          // of every other view

enum class State { armed, asked, promoted };    // detection running; promotion asked by the detector; promoted
enum class Name { import, arm, promote_view, count_only };

// What a named range [lo, lo + bytes) does. wide_arms: BC5_0439_GF_WIDE.
constexpr Name on_name(uint64_t bytes, State st, bool wide_arms) {
    if (st == State::promoted) return (bytes >= kWide && !wide_arms) ? Name::count_only : Name::promote_view;
    if (bytes >= kWide) return wide_arms ? Name::arm : Name::count_only;
    return Name::import;
}

// The detector's test for one chunk: data in it and no soft-dirty page means the GPU wrote it first.
constexpr bool gpu_first(bool has_data, bool any_soft_dirty) { return has_data && !any_soft_dirty; }

// The detector's next state after a scan found (or not) a GPU-first chunk; the probe's failure asks at once.
constexpr State after_scan(State st, bool found_gpu_first, bool soft_dirty_ok) {
    if (st != State::armed) return st;
    if (!soft_dirty_ok || found_gpu_first) return State::asked;
    return State::armed;
}

// Whether a view is scanned at the detector's tick t (in units of kArmedMs from its start): armed views every tick, the
// others every kUnarmedMs / kArmedMs ticks.
constexpr bool scanned_at(uint64_t tick, bool view_armed) { return view_armed || tick % (kUnarmedMs / kArmedMs) == 0; }

} // namespace bc5::gf439
