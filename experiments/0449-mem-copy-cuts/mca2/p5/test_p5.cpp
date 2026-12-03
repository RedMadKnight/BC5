// Kit mca2, part p5: the header's view of the kept mapping index against word-for-word copies of the old code
// (Device::mappings, the copy + std::sort of heap_guards_apply, scratch_fill's walk, have_insert), over random and
// hostile mapping sets. The index is the backend's real one (include/bc5/mapping_index.hpp: index_insert,
// index_erase, chunks of 1,024), driven by a model of the device's two lists with the backend's own statements.
// Build: clang++ -std=c++20 -Wall -Wextra -Werror -I <dir with bc5/mca2_p5.hpp> -I <backend>/include test_p5.cpp
// Prints "mca2 p5 test: PASS" and exits 0 only when nothing differs.
#include <algorithm>
#include <cinttypes>
#include <cstdint>
#include <cstdio>
#include <memory>
#include <random>
#include <utility>
#include <vector>

namespace bc5::direct {
struct Mapping { // backend/include/bc5/direct.hpp:75-80, word for word
    std::uint64_t va = 0;
    std::uint64_t size = 0;
    bool readonly = false; // GPU read/execute only (r-- / r-x guest pages: shader code, rodata)
    bool shared = false;   // a mapping of an imported memfd range (map_shared), not a userptr BO
};
} // namespace bc5::direct
#include "bc5/mapping_index.hpp"
#include "bc5/mca2_p5.hpp"

using bc5::direct::Mapping;
using bc5::direct::MappingIndex;
using Pieces = std::vector<std::pair<uint64_t, uint64_t>>;
using View = bc5::mca2p5::View<MappingIndex, Mapping>;

// ---- the device's lists, with the statements of backend/src/direct.cpp ------------------------------------------
struct Dev {
    struct Userptr { std::uint64_t va, size; bool readonly; };
    struct SharedMap { std::uint64_t va, size; bool readonly; };
    std::vector<Userptr> userptrs;
    std::vector<SharedMap> shared_maps;
    std::shared_ptr<const MappingIndex> sorted;
    std::uint64_t sorted_gen = ~0ull, list_gen = 0;
    bool a2 = true;
    void a2_insert(const Mapping &m) { if (a2 && sorted) sorted = index_insert(sorted, m); } // direct.cpp:243
    void a2_erase(const Mapping &m) { if (a2 && sorted) sorted = index_erase(sorted, m); }   // direct.cpp:244

    void map_userptr(std::uint64_t va, std::uint64_t size, bool readonly) { // direct.cpp:902-904
        userptrs.push_back({va, size, readonly});
        a2_insert({va, size, readonly, false});
        list_gen++;
    }
    bool unmap_userptr(std::uint64_t cpu_va) { // direct.cpp:911-921
        for (auto it = userptrs.begin(); it != userptrs.end(); ++it) {
            if (it->va == cpu_va) {
                a2_erase({it->va, it->size, it->readonly, false});
                userptrs.erase(it);
                list_gen++;
                return true;
            }
        }
        return false;
    }
    void map_shared(std::uint64_t gpu_va, std::uint64_t size, bool readonly) { // direct.cpp:1054-1059
        const auto at = std::upper_bound(shared_maps.begin(), shared_maps.end(), gpu_va, [](std::uint64_t va, const SharedMap &m) { return va < m.va; });
        shared_maps.insert(at, SharedMap{gpu_va, size, readonly});
        a2_insert({gpu_va, size, readonly, true});
        list_gen++;
    }
    bool unmap_shared(std::uint64_t gpu_va) { // direct.cpp:1079-1087
        const auto it = std::lower_bound(shared_maps.begin(), shared_maps.end(), gpu_va, [](const SharedMap &m, std::uint64_t va) { return m.va < va; });
        if (it == shared_maps.end() || it->va != gpu_va) return false;
        a2_erase({it->va, it->size, it->readonly, true});
        shared_maps.erase(it);
        list_gen++;
        return true;
    }
    void free_some(std::uint64_t mask) { // direct.cpp:1096-1119 (free_shared): many maps go, the index is dropped
        std::size_t w = 0;
        for (std::size_t r = 0; r < shared_maps.size(); ++r) {
            if ((shared_maps[r].va & mask) == 0) continue;
            if (w != r) shared_maps[w] = shared_maps[r];
            ++w;
        }
        shared_maps.resize(w);
        sorted = nullptr;
        list_gen++;
    }
    std::vector<Mapping> mappings() const { // direct.cpp:929-935
        std::vector<Mapping> out;
        for (const auto &u : userptrs) out.push_back({u.va, u.size, u.readonly, false});
        for (const auto &m : shared_maps) out.push_back({m.va, m.size, m.readonly, true});
        return out;
    }
    std::shared_ptr<const MappingIndex> sorted_mappings() { // direct.cpp:937-995 without the check build's lines
        if (a2 && sorted != nullptr) return sorted;
        if (sorted == nullptr || sorted_gen != list_gen) {
            std::vector<Mapping> users;
            users.reserve(userptrs.size());
            for (const auto &u : userptrs) users.push_back({u.va, u.size, u.readonly, false});
            const auto by_va = [](const Mapping &x, const Mapping &y) { return x.va < y.va; };
            std::sort(users.begin(), users.end(), by_va);
            auto out = std::make_shared<std::vector<Mapping>>();
            out->reserve(users.size() + shared_maps.size());
            auto u = users.begin();
            for (const auto &m : shared_maps) {
                while (u != users.end() && u->va < m.va) out->push_back(*u++);
                out->push_back({m.va, m.size, m.readonly, true});
            }
            out->insert(out->end(), u, users.end());
            sorted = std::make_shared<const MappingIndex>(std::move(*out));
            sorted_gen = list_gen;
        }
        return sorted;
    }
};

// ---- the unit's old code, word for word (bc5LleAgc.cpp 4751-4753, 4801-4809, 5559-5560) -------------------------
static void have_insert(std::vector<bc5::direct::Mapping>& have, bc5::direct::Mapping m) {
	have.insert(std::upper_bound(have.begin(), have.end(), m, [](const bc5::direct::Mapping& a, const bc5::direct::Mapping& b) { return a.va < b.va; }), m);
}
static void holes_old(uint64_t lo, uint64_t hi, const std::vector<bc5::direct::Mapping>& have, Pieces& pieces) {
	{
		uint64_t cur = lo; // `have` is sorted by address (have_insert)
		for (const auto& m: have) {
			if (m.va >= hi) break;
			if (m.va + m.size <= lo) continue;
			if (m.va > cur) pieces.emplace_back(cur, m.va);
			if (m.va + m.size > cur) cur = m.va + m.size;
			if (cur >= hi) break;
		}
		if (cur < hi) pieces.emplace_back(cur, hi);
	}
}
static std::vector<bc5::direct::Mapping> old_copy_sorted(const Dev& dev) {
	std::vector<bc5::direct::Mapping> have = dev.mappings();
	std::sort(have.begin(), have.end(), [](const bc5::direct::Mapping& a, const bc5::direct::Mapping& b) { return a.va < b.va; });
	return have;
}

static std::uint64_t g_fail = 0;
static void fail(const char *what, int round) {
    if (g_fail++ < 20) std::fprintf(stderr, "FAIL round %d: %s\n", round, what);
}
static bool same(const Mapping &a, const Mapping &b) { return a.va == b.va && a.size == b.size && a.readonly == b.readonly && a.shared == b.shared; }

int main() {
    std::mt19937_64 rng(0x70356d6361ull);
    const auto rnd = [&](std::uint64_t n) { return rng() % n; };
    std::uint64_t entries = 0, walks = 0, equal_runs = 0, multi_chunk = 0, rebuilt = 0, inserted = 0, pieces_total = 0, detected = 0, wrap_rounds = 0, order_seen = 0;
    const int rounds = 3000;
    for (int round = 0; round < rounds; round++) {
        Dev dev;
        dev.a2 = rnd(4) != 0; // one round in four with BC5_DIRECT_0438_A2=0: the rebuild by merge
        // the address pool: small, so that equal addresses and overlaps are met; some rounds disjoint; some hostile
        const int shape = static_cast<int>(rnd(5));
        const std::uint64_t slots = shape == 0 ? 40 : (shape == 1 ? 300 : 20000);
        const std::uint64_t grain = 0x1000ull << rnd(6);
        const std::uint64_t base = shape == 4 ? ~0ull - slots * grain - grain * 3 : (rnd(3) == 0 ? 0 : 0x200000000ull);
        const auto addr = [&] { return base + rnd(slots) * grain; };
        const auto len = [&]() -> std::uint64_t {
            const std::uint64_t k = rnd(20);
            if (k == 0) return 0;                       // an empty mapping
            if (k == 1) return grain * (1 + rnd(200));  // a long one over many others
            if (k == 2 && shape == 4) return ~0ull - rnd(grain * 4); // va + size wraps
            return shape == 3 ? grain : grain * (1 + rnd(3));
        };
        const std::uint64_t target = rnd(8) == 0 ? 2200 + rnd(2500) : rnd(600);
        if (rnd(3) == 0) (void)dev.sorted_mappings(); // an index from the start (edited in place from here on)
        for (std::uint64_t k = 0; k < target; k++) {
            const std::uint64_t op = rnd(16);
            if (op < 9) dev.map_shared(addr(), len(), rnd(5) == 0);
            else if (op < 12) dev.map_userptr(addr(), len(), rnd(4) == 0);
            else if (op < 14) (void)dev.unmap_shared(addr());
            else if (op < 15) (void)dev.unmap_userptr(addr());
            else if (rnd(40) == 0) { dev.free_some(grain << rnd(4)); rebuilt++; }
            if (rnd(50) == 0) (void)dev.sorted_mappings(); // a reader in between, as every submission is
        }

        // ---- one pass of heap_guards_apply, old and new
        std::vector<Mapping> have = old_copy_sorted(dev);                     // old: copy + sort
        View view{dev.sorted_mappings(), {}};                                 // new: the kept snapshot, once
        std::vector<Mapping> stable(view.base->begin(), view.base->end());    // the snapshot as a vector (order kept)
        std::vector<Mapping> shuffled = have;                                 // another outcome of an unstable sort
        for (std::size_t i = 0; i < shuffled.size();) {
            std::size_t j = i;
            while (j < shuffled.size() && shuffled[j].va == shuffled[i].va) j++;
            if (j - i > 1) {
                std::shuffle(shuffled.begin() + static_cast<std::ptrdiff_t>(i), shuffled.begin() + static_cast<std::ptrdiff_t>(j), rng);
                equal_runs++;
            }
            i = j;
        }
        // A mapping whose va + size passes 2^64 makes the old walk depend on the order among equal addresses (its
        // "end" lies below its start, so a later entry at the same address can open a second piece). The device
        // cannot hold one: map_shared and map_userptr add an entry only after the kernel mapped it (direct.cpp
        // 1045-1056, 882-902). In such a round only the comparison that does not involve std::sort's order is made.
        bool wraps = false;
        for (const auto &m : have) wraps = wraps || m.va + m.size < m.va;
        wrap_rounds += wraps;
        entries += have.size();
        multi_chunk += view.base->chunks().size() > 1;
        if (view.size() != have.size()) fail("size of the snapshot against the copy", round);
        if (bc5::mca2p5::differs(view, have) >= 0) fail("snapshot is not the sorted copy", round);
        if (bc5::mca2p5::differs(view, shuffled) >= 0) fail("snapshot is not the shuffled copy", round);
        for (std::size_t i = 1; i < stable.size(); i++)
            if (stable[i - 1].va > stable[i].va) fail("snapshot not in address order", round);

        const int windows = 1 + static_cast<int>(rnd(8));
        for (int w = 0; w < windows; w++) {
            std::uint64_t lo = addr() + (rnd(4) == 0 ? rnd(grain) : 0), hi = lo + (rnd(6) == 0 ? rnd(grain * 600) : 2048ull << 10);
            if (rnd(30) == 0) hi = lo;              // empty window
            if (rnd(30) == 0) std::swap(lo, hi);    // reversed
            if (rnd(30) == 0) lo = 0;
            Pieces p_old, p_shuf, p_stable, p_new;
            holes_old(lo, hi, have, p_old);
            holes_old(lo, hi, shuffled, p_shuf);
            holes_old(lo, hi, stable, p_stable);
            bc5::mca2p5::holes(lo, hi, view, p_new);
            walks++;
            pieces_total += p_old.size();
            if (p_new != p_stable) fail("holes: the view against the old walk over the snapshot as a vector", round);
            if (!wraps) { // see `wraps` above: only then is the order among equal addresses without effect
                if (p_new != p_old) fail("holes: the view against the old walk over copy + sort", round);
                if (p_shuf != p_old) fail("holes: an order among equal addresses changes the old walk", round);
                if (p_stable != p_old) fail("holes: the snapshot as a vector against copy + sort", round);
            } else if (p_shuf != p_old || p_new != p_old) {
                order_seen++; // the hostile case shows that the condition is needed: counted, not a failure
            }
            // scratch_fill then maps zero pieces into the holes: the device's list changes, the pass's list gets them
            for (auto [pa, pb] : p_old) {
                pa = (pa + 0xfffull) & ~0xfffull;
                pb &= ~0xfffull;
                int n_here = 0;
                while (pa < pb && n_here < 6) {
                    const std::uint64_t n = pb - pa < (2ull << 20) ? pb - pa : (2ull << 20);
                    if (rnd(5) != 0) { // map_shared succeeded
                        dev.map_shared(pa, n, false);
                        have_insert(have, {pa, n});
                        have_insert(shuffled, {pa, n});
                        have_insert(stable, {pa, n});
                        view.insert({pa, n});
                        inserted++;
                    }
                    pa += n;
                    n_here++;
                }
            }
            if (rnd(4) == 0) (void)dev.sorted_mappings(); // another reader takes the newer index meanwhile
        }
        // the end of the pass: the two lists hold the same entries
        if (view.size() != have.size()) fail("size at the end of the pass", round);
        if (bc5::mca2p5::differs(view, have) >= 0) fail("end of pass: the view is not the old list", round);
        {
            std::size_t i = 0;
            bool ok = view.size() == stable.size();
            view.for_each([&](const Mapping &m) {
                if (!ok || !same(m, stable[i])) ok = false;
                i++;
                return ok;
            });
            if (!ok) fail("end of pass: the view's order is not the vector's (snapshot order + have_insert)", round);
        }
        // the compare itself must see a difference when there is one
        if (!have.empty()) {
            std::vector<Mapping> wrong = have;
            const std::size_t k = static_cast<std::size_t>(rnd(wrong.size()));
            const int how = static_cast<int>(rnd(4));
            if (how == 0) wrong[k].size += 0x1000;
            else if (how == 1) wrong[k].shared = !wrong[k].shared;
            else if (how == 2) wrong.erase(wrong.begin() + static_cast<std::ptrdiff_t>(k));
            else wrong[k].readonly = !wrong[k].readonly;
            if (bc5::mca2p5::differs(view, wrong) < 0) fail("the compare missed a planted difference", round);
            else detected++;
        }
    }
    std::printf("mca2 p5 test: %d rounds, %" PRIu64 " mappings in all, %" PRIu64 " rounds with an index of several chunks, %" PRIu64
                " index drops (rebuild), %" PRIu64 " runs of equal addresses, %" PRIu64 " hole walks (%" PRIu64 " pieces), %" PRIu64
                " zero pieces inserted, %" PRIu64 " planted differences seen; %" PRIu64 " rounds with a mapping passing 2^64 (the order among equal addresses mattered in %" PRIu64
                " walks there)\n",
                rounds, entries, multi_chunk, rebuilt, equal_runs, walks, pieces_total, inserted, detected, wrap_rounds, order_seen);
    if (g_fail != 0) {
        std::printf("mca2 p5 test: FAIL (%" PRIu64 ")\n", g_fail);
        return 1;
    }
    std::printf("mca2 p5 test: PASS\n");
    return 0;
}
