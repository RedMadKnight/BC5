// SPDX-License-Identifier: GPL-2.0-only
// Kit mca2, part p5 (the memory-copy audit of 2026-11-30, notes/mem-copy-audit/PLAN.md proposal 5): heap_guards_apply
// reads the device's kept sorted mapping index (Device::sorted_mappings, exp 0438 A2) and no longer copies the whole
// mapping list and sorts the copy on every layout change. Installed as src/bc5/mca2_p5.hpp by the kit's patcher.
// Nothing here needs the device or the emulator: the index type X is any sorted sequence with begin(), end() and
// size() (bc5::direct::MappingIndex in the unit), the mapping type M anything with va and size.
#pragma once

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <utility>
#include <vector>
// ---- kit mca2 (p5) test form only: begin
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <tuple>
// ---- kit mca2 (p5) test form only: end

namespace bc5::mca2p5 {

// What heap_guards_apply's sorted copy was to scratch_fill: one snapshot of the device's mappings in address order,
// plus the zero pieces the pass itself maps while it runs. The snapshot is immutable (a map or unmap on the device
// makes a new index and leaves this one as it was), so it stands for the copy taken at the same moment; the pieces
// added by the pass go into `added`, kept in address order by the rule of exp 0156's have_insert (a new entry after
// the ones with the same address).
template <class X, class M> struct View {
    std::shared_ptr<const X> base;
    std::vector<M> added;

    std::size_t size() const { return (base ? base->size() : 0) + added.size(); }
    void insert(const M &m) {
        added.insert(std::upper_bound(added.begin(), added.end(), m, [](const M &a, const M &b) { return a.va < b.va; }), m);
    }
    // Every entry in address order; at one address the snapshot's entries first, then the added ones: the order the
    // old vector had after have_insert. f returns false to stop.
    template <class F> void for_each(F f) const {
        auto a = added.begin();
        if (base) {
            for (const auto &m : *base) {
                for (; a != added.end() && a->va < m.va; ++a)
                    if (!f(*a)) return;
                if (!f(m)) return;
            }
        }
        for (; a != added.end(); ++a)
            if (!f(*a)) return;
    }
};

// scratch_fill's walk (exp 0156): the holes of [lo, hi) among the mappings, appended to `pieces` as (start, end).
// Statement for statement the unit's loop over its sorted vector. Its result does not depend on the order of
// entries that share an address (each can only raise `cur`, and only the first of them can open a piece), which is
// why the index's order among equals (shared before userptr) may differ from what std::sort left. That holds as
// long as no entry's va + size passes 2^64 (test_p5.cpp shows both sides); the device adds an entry only after the
// kernel mapped it, so its list holds none.
template <class V, class P> inline void holes(std::uint64_t lo, std::uint64_t hi, const V &view, P &pieces) {
    std::uint64_t cur = lo;
    view.for_each([&](const auto &m) {
        if (m.va >= hi) return false;
        if (m.va + m.size <= lo) return true;
        if (m.va > cur) pieces.emplace_back(cur, m.va);
        if (m.va + m.size > cur) cur = m.va + m.size;
        return cur < hi;
    });
    if (cur < hi) pieces.emplace_back(cur, hi);
}

// ---- kit mca2 (p5) test form only: begin
// BC5_MCA_MAPS_INDEX  the cut: OFF unless exactly "1", read once with plain getenv (lean and normal alike), the same
//                     for every title, nothing kept between runs.
// BC5_MCA_CHECK       the compare word (exactly "1"): with the cut on, heap_guards_apply ALSO makes the old sorted
//                     copy, and the OLD copy is the one scratch_fill works from; the snapshot is compared with it
//                     when taken (check_take), scratch_fill's holes are computed both ways for every guard
//                     (check_holes), and the two lists are compared again at the end of the pass with the pieces
//                     the pass added (check_end). Differences are counted per kind, the first 16 printed.
inline bool word(const char *name) {
    const char *e = std::getenv(name);
    return e != nullptr && e[0] == '1' && e[1] == 0;
}
inline bool on() {
    static const bool v = word("BC5_MCA_MAPS_INDEX");
    return v;
}
inline bool check() {
    static const bool v = word("BC5_MCA_CHECK");
    return v;
}

struct Counters {
    std::atomic<std::uint64_t> applies{0};  // passes of heap_guards_apply with the word on
    std::atomic<std::uint64_t> taken{0};    // of them: the snapshot was the list used (no copy, no sort)
    std::atomic<std::uint64_t> old_used{0}; // of them: BC5_MCA_CHECK, the old copy was the list used
    std::atomic<std::uint64_t> fills{0};    // scratch_fill walks compared
    std::atomic<std::uint64_t> moved{0};    // CHECK: the device's list changed between the snapshot and the copy (not compared)
    std::atomic<std::uint64_t> bad_take{0}, bad_holes{0}, bad_end{0};
    std::atomic<std::uint64_t> lines{0};
};
inline Counters &counters() {
    static Counters c;
    return c;
}
inline std::uint64_t bad_total() {
    const Counters &c = counters();
    return c.bad_take + c.bad_holes + c.bad_end;
}
inline bool may_print() { return counters().lines.fetch_add(1) < 16; }

// The caller may invoke it at any time (for instance at close); heap_guards_apply invokes it by itself after the
// 1st, 64th and 1024th pass and then every 4,096 passes (normal build only).
inline void summary(const char *when) {
    if (!on()) return;
    const Counters &c = counters();
    std::fprintf(stderr,
                 "bc5-direct: mca2 p5 %s: words MAPS_INDEX 1 CHECK %d; %llu passes of heap_guards_apply; the kept index was the list used %llu "
                 "(fell back to copy + sort 0: the cut has no fallback), the old copy was the list used %llu (CHECK); hole walks compared %llu; "
                 "list moved under the compare %llu; DIFFERENCES %llu (snapshot %llu, holes %llu, end of pass %llu)\n",
                 when, check() ? 1 : 0, static_cast<unsigned long long>(c.applies.load()), static_cast<unsigned long long>(c.taken.load()),
                 static_cast<unsigned long long>(c.old_used.load()), static_cast<unsigned long long>(c.fills.load()),
                 static_cast<unsigned long long>(c.moved.load()), static_cast<unsigned long long>(bad_total()),
                 static_cast<unsigned long long>(c.bad_take.load()), static_cast<unsigned long long>(c.bad_holes.load()),
                 static_cast<unsigned long long>(c.bad_end.load()));
}
inline void pass_begins() {
    Counters &c = counters();
    const std::uint64_t n = c.applies.fetch_add(1) + 1;
    (check() ? c.old_used : c.taken).fetch_add(1);
#ifndef BC5_LEAN
    if (n == 1 || n == 64 || n == 1024 || (n & 0xfffu) == 0) summary(n == 1 ? "first pass" : "periodic");
#else
    (void)n;
#endif
}

// Is the view, read in its order, the same list as the old sorted vector? Same length, the same address at every
// position, and inside each run of one address the same entries whatever their order (std::sort is not stable and
// the index puts shared before userptr; no reader of the list can tell the two orders apart, see holes()).
// Returns the position of the first difference, or -1.
template <class V, class M> inline long long differs(const V &view, const std::vector<M> &have) {
    if (view.size() != have.size()) return static_cast<long long>(std::min(view.size(), have.size()));
    using Key = std::tuple<std::uint64_t, bool, bool>;
    std::vector<Key> ra, rb;
    std::size_t i = 0, run = 0;
    long long bad = -1;
    const auto close = [&] {
        std::sort(ra.begin(), ra.end());
        std::sort(rb.begin(), rb.end());
        if (ra != rb && bad < 0) bad = static_cast<long long>(run);
        ra.clear();
        rb.clear();
    };
    view.for_each([&](const auto &m) {
        const M &h = have[i];
        if (m.va != h.va) {
            if (bad < 0) bad = static_cast<long long>(i);
            return false;
        }
        if (i != 0 && have[i - 1].va != h.va) {
            close();
            run = i;
        }
        ra.emplace_back(m.size, m.readonly, m.shared);
        rb.emplace_back(h.size, h.readonly, h.shared);
        i++;
        return bad < 0;
    });
    if (bad < 0) close();
    return bad;
}

// CHECK, when the snapshot is taken: `have` is the old copy, sorted. `moved`: the device handed out another index
// after the copy than before it, so a map or unmap ran in between and the two are not the same moment.
// Returns whether the two lists were comparable (CHECK on and nothing moved), for check_end.
template <class V, class M> inline bool check_take(const V &view, const std::vector<M> &have, bool moved) {
    if (!check()) return false;
    Counters &c = counters();
    if (moved) {
        c.moved++;
        return false;
    }
    const long long at = differs(view, have);
    if (at < 0) return true;
    c.bad_take++;
    if (may_print())
        std::fprintf(stderr, "bc5-direct: mca2 p5 DIFFERENCE (snapshot): the kept index (%zu entries) is not the sorted copy (%zu entries), first at entry %lld\n",
                     view.size(), have.size(), at);
    return true;
}
// CHECK, in scratch_fill: `pieces` is what the old walk over the old vector just made.
template <class V, class P> inline void check_holes(std::uint64_t lo, std::uint64_t hi, const V &view, const P &pieces) {
    if (!check()) return;
    Counters &c = counters();
    c.fills++;
    P mine;
    holes(lo, hi, view, mine);
    if (mine == pieces) return;
    c.bad_holes++;
    if (may_print())
        std::fprintf(stderr, "bc5-direct: mca2 p5 DIFFERENCE (holes): window 0x%llx+0x%llx: %zu pieces from the kept index, %zu from the sorted copy\n",
                     static_cast<unsigned long long>(lo), static_cast<unsigned long long>(hi - lo), mine.size(), pieces.size());
}
// CHECK, at the end of the pass: both lists with the zero pieces the pass added.
template <class V, class M> inline void check_end(const V &view, const std::vector<M> &have, bool comparable) {
    if (!comparable) return; // CHECK off, or the snapshot and the copy were not the same moment
    const long long at = differs(view, have);
    if (at < 0) return;
    counters().bad_end++;
    if (may_print())
        std::fprintf(stderr, "bc5-direct: mca2 p5 DIFFERENCE (end of pass): the view (%zu entries) is not the old list (%zu entries), first at entry %lld\n", view.size(),
                     have.size(), at);
}
// ---- kit mca2 (p5) test form only: end

} // namespace bc5::mca2p5
