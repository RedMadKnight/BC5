// SPDX-License-Identifier: GPL-2.0-only
// BC5 exp 0442 D28 (GC_FAST): det test of indirect_check::apply's fast path against
//   OLD  the pre-change apply() (backend/src/indirect_check.cpp at the commit given to gcfast0442.sh, compiled in
//        namespace bc5::indirect_check_old),
//   SLOW the new apply() without pre-scan or bulk (BC5_DIRECT_0442_GC_FAST=0),
//   FAST the new apply() with the caller's scan and bulk copying (the default),
// comparing the returned IB, flag_refs and every Stats field word for word.
//   usage: gcfast0442 synth <cases> <seed>
//          gcfast0442 files <option sets per file> <file.bin>...   (raw little-endian dwords, e.g. ib-timeout-*-dcb-*.bin;
//                                                                   the files are private captures and stay out of git)
#include "bc5/indirect_check.hpp"
#include "indirect_check_fast_gen.hpp"
#define indirect_check indirect_check_old
#include "old/indirect_check_old.hpp"
#undef indirect_check

#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>
#include <vector>

namespace ic = bc5::indirect_check;
namespace io = bc5::indirect_check_old;
using bc5::gcfast_gen::Options;

namespace {
constexpr std::uint32_t kMax[3] = {1u << 20, 1u << 10, 1u << 10};
constexpr std::uint32_t kDrawMax[2] = {1u << 22, 1024};

struct R {
    std::vector<std::uint32_t> out;
    std::vector<std::size_t> refs;
    std::uint32_t st[10];
};

template <class S> void put(const S &s, std::uint32_t (&a)[10]) {
    const std::uint32_t v[10] = {s.checked, s.product_checked, s.zero_checked, s.start_forced, s.args_copied,
                                 s.args_written_back, s.args_flushed, s.unbased, s.conditional, s.inserted_dwords};
    for (int k = 0; k < 10; ++k) a[k] = v[k];
}

R run_old(const std::vector<std::uint32_t> &ib, const Options &o) {
    R r; r.refs = {3};
    io::Stats st; st.checked = 2;
    io::ProductLimit p; p.count = o.product == 2;
    r.out = io::apply(ib, o.base, kMax, kDrawMax, r.refs, st, o.compute_ring, o.product ? &p : nullptr, o.zero_dims,
                      o.force_start, o.args_copy, static_cast<io::ArgsWb>(o.args_wb), o.copy_va,
                      static_cast<io::ArgsFlush>(o.args_flush), o.flush_draws);
    put(st, r.st);
    return r;
}

R run_new(const std::vector<std::uint32_t> &ib, const Options &o, bool fast) {
    R r; r.refs = {3};
    ic::Stats st; st.checked = 2;
    ic::ProductLimit p; p.count = o.product == 2;
    const ic::Scan s = ic::scan(ib, o.compute_ring);
    r.out = ic::apply(ib, o.base, kMax, kDrawMax, r.refs, st, o.compute_ring, o.product ? &p : nullptr, o.zero_dims,
                      o.force_start, o.args_copy, static_cast<ic::ArgsWb>(o.args_wb), o.copy_va,
                      static_cast<ic::ArgsFlush>(o.args_flush), o.flush_draws, fast ? &s : nullptr, fast);
    put(st, r.st);
    return r;
}

bool eq(const R &a, const R &b) {
    if (a.out != b.out || a.refs != b.refs) return false;
    for (int k = 0; k < 10; ++k) if (a.st[k] != b.st[k]) return false;
    return true;
}

struct Tally { long cases = 0, bad = 0, with_cond = 0, with_checked = 0, overflow = 0, dwords = 0; };

void one(const std::vector<std::uint32_t> &ib, const Options &o, Tally &t, const char *what) {
    const R a = run_old(ib, o), b = run_new(ib, o, false), c = run_new(ib, o, true);
    t.cases++;
    t.dwords += static_cast<long>(ib.size());
    const ic::Scan s = ic::scan(ib, o.compute_ring);
    t.with_cond += s.cond_exec;
    t.with_checked += s.checked != 0;
    t.overflow += a.st[8] != 0;
    if (!eq(a, b) || !eq(a, c)) {
        if (t.bad++ < 5)
            std::printf("MISMATCH %s: old/slow %s, old/fast %s (sizes %zu %zu %zu)\n", what, eq(a, b) ? "same" : "DIFFER",
                        eq(a, c) ? "same" : "DIFFER", a.out.size(), b.out.size(), c.out.size());
    }
}

void report(const char *what, const Tally &t) {
    std::printf("%s: %ld cases, %ld dwords, %ld with a checked packet, %ld with COND_EXEC, %ld through the overflow path; "
                "mismatches %ld -> %s\n", what, t.cases, t.dwords, t.with_checked, t.with_cond, t.overflow, t.bad,
                t.bad == 0 ? "PASS" : "FAIL");
}
} // namespace

int main(int argc, char **argv) {
    if (argc >= 4 && std::string(argv[1]) == "synth") {
        bc5::gcfast_gen::Rng r{std::strtoull(argv[3], nullptr, 0)};
        Tally t;
        const long n = std::atol(argv[2]);
        for (long k = 0; k < n; ++k) {
            const auto ib = bc5::gcfast_gen::ib(r, bc5::gcfast_gen::packets(r, k), k % 2 == 1);
            one(ib, bc5::gcfast_gen::options(r), t, "synth");
        }
        report("synth", t);
        return t.bad == 0 ? 0 : 1;
    }
    if (argc >= 4 && std::string(argv[1]) == "files") {
        const int sets = std::atoi(argv[2]);
        bc5::gcfast_gen::Rng r{0x0442f11eull};
        Tally t;
        for (int f = 3; f < argc; ++f) {
            std::ifstream in(argv[f], std::ios::binary);
            std::vector<char> raw((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
            std::vector<std::uint32_t> ib(raw.size() / 4);
            for (std::size_t i = 0; i < ib.size(); ++i)
                ib[i] = static_cast<std::uint8_t>(raw[4 * i]) | static_cast<std::uint8_t>(raw[4 * i + 1]) << 8 |
                        static_cast<std::uint8_t>(raw[4 * i + 2]) << 16 | static_cast<std::uint32_t>(static_cast<std::uint8_t>(raw[4 * i + 3])) << 24;
            Options plain; // the shared builds' setting: no extra switch, a known base
            plain.base = 0x1200000000ull;
            one(ib, plain, t, argv[f]);
            Options mec = plain; mec.compute_ring = true;
            one(ib, mec, t, argv[f]);
            for (int k = 0; k < sets; ++k)
                one(ib, bc5::gcfast_gen::options(r), t, argv[f]);
        }
        report("files", t);
        return t.bad == 0 ? 0 : 1;
    }
    std::fprintf(stderr, "usage: gcfast0442 synth <cases> <seed> | files <sets> <file.bin>...\n");
    return 2;
}
