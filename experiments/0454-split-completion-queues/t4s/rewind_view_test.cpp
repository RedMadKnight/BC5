// SPDX-License-Identifier: GPL-2.0-only
// Experiment 0454 (tag rc454d): bc5::ib_chain::RewindView, the REWIND rule of one graphics submit. Stand-alone (no Catch2,
// no libdrm): clang++ -std=c++20 -I backend/include -o t rewind_view_test.cpp backend/src/full_state.cpp ...
// Run with BC5_DIRECT_IB_CHAIN=1 (set below).
#include "bc5/full_state.hpp"
#include "bc5/ib_chain.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <new>
#include <vector>
#ifdef _WIN32
extern "C" __declspec(dllimport) void *__stdcall VirtualAlloc(void *, std::size_t, unsigned long, unsigned long);
#else
#include <sys/mman.h>
#endif
using namespace bc5::ib_chain;
using u32 = std::uint32_t;
using u64 = std::uint64_t;
// guest memory: an INDIRECT_BUFFER address has 40 bits, so the buffers lie low
static unsigned char *guest(std::size_t n) {
    static unsigned char *at = [] {
        void *const want = reinterpret_cast<void *>(0x1000000000ull);
#ifdef _WIN32
        void *p = VirtualAlloc(want, 1u << 20, 0x3000, 4);
#else
        void *p = mmap(want, 1u << 20, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
#endif
        if (p != want) std::printf("no low memory\n"), std::exit(2);
        return static_cast<unsigned char *>(p);
    }();
    unsigned char *const r = at;
    at += (n + 255) & ~std::size_t{255};
    return r;
}
template <class T> struct Low {
    using value_type = T;
    Low() = default;
    template <class U> Low(const Low<U> &) {}
    T *allocate(std::size_t n) { return reinterpret_cast<T *>(guest(n * sizeof(T))); }
    void deallocate(T *, std::size_t) {}
    template <class U> bool operator==(const Low<U> &) const { return true; }
};
using Buf = std::vector<u32, Low<u32>>;
static int bad = 0;
#define CHECK(x) do { if (!(x)) { std::printf("FAILED line %d: %s\n", __LINE__, #x); ++bad; } } while (0)
static auto all = [](u64, u64) { return true; };

static void nop(Buf &b, u32 tag) { b.insert(b.end(), {0xc0001000u, tag}); }
static void reg(Buf &b, u32 v) { b.insert(b.end(), {0xc0016900u, 0x200u, v}); } // SET_CONTEXT_REG
static std::size_t rewind(Buf &b, bool valid) { b.insert(b.end(), {0xc0005900u, valid ? 0x80000000u : 0u}); return b.size() - 2; }
static std::size_t link(Buf &b, const Buf *t, bool chain = true) {
    const u64 a = t ? reinterpret_cast<u64>(t->data()) : 0;
    b.insert(b.end(), {0xc0023f00u, static_cast<u32>(a), static_cast<u32>(a >> 32), (chain ? kChainBit : 0u) | static_cast<u32>(t ? t->size() : 0)});
    return b.size() - 4;
}
static bool same(const Result &a, const Result &b) {
    if (a.pieces.size() != b.pieces.size() || a.chains != b.chains || a.over_cap != b.over_cap || a.cycle != b.cycle) return false;
    for (std::size_t k = 0; k < a.pieces.size(); ++k)
        if (a.pieces[k].src != b.pieces[k].src || a.pieces[k].n != b.pieces[k].n || a.pieces[k].depth != b.pieces[k].depth || a.pieces[k].chained != b.pieces[k].chained) return false;
    return true;
}

int main() {
#ifdef _WIN32
    _putenv("BC5_DIRECT_IB_CHAIN=1");
#else
    setenv("BC5_DIRECT_IB_CHAIN", "1", 1);
#endif
    Buf p0, p1, p2;
    nop(p2, 3), reg(p2, 33);
    nop(p1, 2), reg(p1, 22);
    const std::size_t r1 = rewind(p1, false);
    link(p1, &p2);
    nop(p0, 1), reg(p0, 11);
    const std::size_t r0 = rewind(p0, false);
    link(p0, &p1);
    {   // 1. VALID clear, the link already filled (the case of the order "link first, VALID last"): the stream ends at the REWIND
        RewindView v(true);
        const std::size_t n = v.root(p0.data(), p0.size());
        CHECK(n == r0 + 2 && v.root_stop().open() && v.root_stop().rewind() == p0.data() + r0);
        CHECK(v.root_stop().rest() == p0.data() + r0 + 2 && v.root_stop().rest_n() == 4);
        const std::vector<u32> copy(p0.begin(), p0.begin() + static_cast<std::ptrdiff_t>(n)); // the host's chain buffer or a split
        for (const u32 *root : {static_cast<const u32 *>(p0.data()), copy.data()}) {
            const Result r = collect(root, n, all, true);
            CHECK(r.pieces.size() == 1 && r.chains == 0 && r.stop.open() && r.stop.rewind() == p0.data() + r0);
        }
        // 2. VALID set while the submit runs: this submit keeps its answer, in every walk
        p0[r0 + 1] = 0x80000000u;
        CHECK(v.root(p0.data(), p0.size()) == n);
        CHECK(collect(p0.data(), n, all, true).stop.open());
    }
    {   // 3. the next submit sees it, follows the link, and stops at the next REWIND (its link is filled too)
        RewindView v(true);
        const std::size_t n = v.root(p0.data(), p0.size());
        CHECK(n == p0.size() && !v.root_stop().open());
        Result r = collect(p0.data(), n, all, true);
        CHECK(r.pieces.size() == 2 && r.pieces[1].src == p1.data() && r.pieces[1].n == r1 + 2 && r.pieces[1].link_n == p1.size());
        CHECK(r.stop.open() && r.stop.rewind() == p1.data() + r1 && r.stop.n == p1.size());
        p1[r1 + 1] = 0x80000000u;
        const Result again = collect(p0.data(), n, all, true);
        CHECK(same(r, again) && again.stop.rewind() == p1.data() + r1);
        // the flat copy stops there as well
        std::vector<u32> out;
        std::vector<FlatSeg> segs;
        RewindStop stop;
        CHECK(flatten({p0.data(), n}, all, out, segs, nullptr, &stop) == FlatResult::Flattened);
        CHECK(stop.rewind() == p1.data() + r1 && out.size() == p0.size() + r1 + 2);
        // and the state tracker's walk
        bc5::full_state::Tracker t;
        (void)t;
        CHECK(rewind_piece(p1.data(), p1.size(), true) == r1 + 2 && rewind_piece(p1.data(), p1.size(), false) == p1.size());
        {   // a compute job sent from inside: not its stream
            RewindView::Suspend s(true);
            CHECK(RewindView::current_id() == 0 && collect(p0.data(), p0.size(), all, true).pieces.size() == 3);
        }
        CHECK(RewindView::current() == &v);
    }
    CHECK(RewindView::current() == nullptr);
    {   // 4. all VALID set: the same pieces with a view and without, no stop
        const Result plain = collect(p0.data(), p0.size(), all, true);
        RewindView v(true);
        CHECK(v.root(p0.data(), p0.size()) == p0.size());
        const Result r = collect(p0.data(), p0.size(), all, true);
        CHECK(same(plain, r) && r.pieces.size() == 3 && !r.stop.open());
    }
    {   // 5. the switch off: VALID clear changes nothing
        p1[r1 + 1] = 0;
        RewindView v(false);
        CHECK(RewindView::current_id() == 0);
        const Result r = collect(p0.data(), p0.size(), all, true);
        CHECK(r.pieces.size() == 3 && !r.stop.open() && r.pieces[1].n == p1.size());
        p1[r1 + 1] = 0x80000000u;
    }
    {   // 6. a REWIND that is not in front of a link: the rest of the piece is what comes after it; VALID set and OFFLOAD bits do not stop
        Buf q;
        nop(q, 1);
        rewind(q, true);
        const std::size_t at = rewind(q, false);
        q[at + 1] = 0x01000000u; // OFFLOAD_ENABLE alone is not VALID
        nop(q, 5), reg(q, 6);
        RewindView v(true);
        CHECK(v.root(q.data(), q.size()) == at + 2 && v.root_stop().rest_n() == 5);
    }
    {   // 7. inside a COND_EXEC range: left as before, counted
        Buf q;
        q.insert(q.end(), {0xc0032200u, 0x1000u, 0u, 0u, 2u});
        rewind(q, false);
        nop(q, 5);
        RewindView v(true);
        CHECK(v.root(q.data(), q.size()) == q.size() && !v.root_stop().open() && v.conditional() == 1);
    }
    {   // 8. in a called IB: left as before
        Buf c, q;
        rewind(c, false), nop(c, 1);
        link(q, &c, false), nop(q, 2);
        RewindView v(true);
        const std::size_t n = v.root(q.data(), q.size());
        const Result r = collect(q.data(), n, all, true);
        CHECK(n == q.size() && r.pieces.size() == 2 && r.pieces[1].n == c.size() && !r.stop.open());
    }
    {   // 9. a data dword that looks like a REWIND header, and one behind a filled chain, are not stops
        Buf q;
        q.insert(q.end(), {0xc0021000u, 0xc0005900u, 0u, 0u});
        link(q, &p2);
        rewind(q, false);
        RewindView v(true);
        CHECK(v.root(q.data(), q.size()) == q.size() && !v.root_stop().open());
    }
    std::printf("%s (%d failed checks)\n", bad ? "FAIL" : "PASS", bad);
    return bad != 0;
}
