// SPDX-License-Identifier: GPL-2.0-only
// Kit mca2, part p2: the walk of bc5/mca2_p2.hpp held against the REAL policy::filter (backend src/policy.cpp is
// linked) and against a word-for-word copy of submit_now's old probe and second walk.
// Build (dryrun_p2.sh does it): -I <dir with bc5/mca2_p2.hpp> -I <backend>/include -I <dir with policy_tsv.hpp>
//                               test_p2.cpp <backend>/src/policy.cpp <backend>/src/reg_catch.cpp
// It uses only the header's core (usable, any_unmapped, probe), so it also builds against the after-acceptance
// header. Usage: test_p2 [streams, default 240000]. With P2_NO_INDEX_LOADS=1 in the environment the streams carry no
// LOAD_*_REG_INDEX (so that the run can be repeated with BC5_REG_CATCH=log, whose check reads those lists).
// Prints "mca2 p2 test: PASS" and exits 0 only when nothing differs.
//
// Per stream, three comparisons:
//   A  the probe as submit_now makes it (builtin table, only `mapped` set): old answer and old page list against
//      any_unmapped with pages, any_unmapped without pages, and probe() with and without pages;
//   B  a random table and a random usable() option set: st.unmapped_drops != 0 against any_unmapped;
//   C  an option set that is not usable(): probe() must say "yes" and give no page.
// And once, D: fixed buffers in the shapes the new callers of submit_now (bake 0448f (b)) build, as in A.
#include "bc5/mca2_p2.hpp"
#include "bc5/policy.hpp"
#include "gen_p2.hpp"

#include <cinttypes>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <span>
#include <string>
#include <vector>

using std::uint32_t;
using std::uint64_t;
using std::uint8_t;

// ---- stand-ins for what the old code names ----
struct Maps {
    p2gen::Mapped m;
};
static bool covered_sorted(const Maps &maps, uint64_t a, uint64_t bytes) { return maps.m(a, bytes); }
struct Dev {
    const Maps *cur = nullptr;
    const Maps *sorted_mappings() const { return cur; }
};
static Dev g_dev_obj;
static Dev *g_dev = &g_dev_obj;

static void old_probe(const uint32_t *ib, uint32_t num_dwords, bool remember_unmapped, bool &force_sync, std::vector<uint64_t> &lazy_pages) {
// ---- old code, unit 14647-14666, word for word: begin ----
			const auto                 have_p = g_dev->sorted_mappings(); // experiment 0037
			bc5::policy::FilterOptions probe;
			probe.mapped = [&have_p](uint64_t a, uint64_t bytes) { return covered_sorted(*have_p, a, bytes); };
			std::vector<uint32_t> scratch(num_dwords);
			bc5::policy::FilterStats st;
			bc5::policy::filter(bc5::policy::Policy::builtin(), std::span<const uint32_t>(ib, num_dwords), scratch, probe, st);
			force_sync = st.unmapped_drops != 0;
			if (force_sync && remember_unmapped) {
				for (uint32_t q = 0; q < num_dwords;) {
					const uint32_t h   = ib[q];
					uint32_t       len = 1;
					if ((h >> 30u) == 3 || (h >> 30u) == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
					if (q + len > num_dwords) break;
					if ((h >> 30u) == 3) {
						for (const auto& [a, bytes]: bc5::policy::memory_operands(ib + q, len)) {
							if (!covered_sorted(*have_p, a, bytes == 0 ? 4 : bytes)) lazy_pages.push_back(a & ~0xfffull);
						}
					}
					q += len;
				}
// ---- old code: end ----
			}
}

// The predicate the audit first proposed, memory_operands + mapped with no policy: counted to show that the test
// tells it from the filter's.
static bool naive(const uint32_t *ib, uint32_t n, const p2gen::Mapped &m) {
    for (uint32_t q = 0; q < n;) {
        const uint32_t h = ib[q];
        uint32_t len = 1;
        if ((h >> 30u) == 3 || (h >> 30u) == 0) {
            const uint32_t c = (h >> 16u) & 0x3fffu;
            len = c == 0x3fffu ? 1 : c + 2;
        }
        if (q + len > n) break;
        if ((h >> 30u) == 3)
            for (const auto &[a, bytes] : bc5::policy::memory_operands(ib + q, len))
                if (!m(a, bytes == 0 ? 4 : bytes)) return true;
        q += len;
    }
    return false;
}

static std::string random_table(p2gen::Gen &g) {
    const char *verdicts[] = {"pass", "pass", "pass", "pass", "rewrite", "drop"};
    std::string t;
    t += std::string("default-op\t") + verdicts[g.rnd(6)] + "\n";
    t += std::string("default-reg\t") + verdicts[g.rnd(6)] + "\n";
    t += std::string("type0\t") + (g.rnd(2) ? "drop" : "pass") + "\n";
    char line[64];
    for (const uint8_t op : g.ops) {
        if (g.rnd(8) == 0) continue; // left to default-op
        std::snprintf(line, sizeof(line), "op\t0x%02x\t%s\n", static_cast<unsigned>(op), verdicts[g.rnd(6)]);
        t += line;
    }
    for (uint32_t k = g.rnd(6); k > 0; --k) {
        const uint32_t a = 0x2000u + g.rnd(0xb000);
        std::snprintf(line, sizeof(line), "reg\t0x%x-0x%x\t%s\n", a, a + g.rnd(64), verdicts[g.rnd(6)]);
        t += line;
    }
    return t;
}

int main(int argc, char **argv) {
    const uint64_t streams = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 240000;
    const char *nil = std::getenv("P2_NO_INDEX_LOADS");
    const bool no_index_loads = nil != nullptr && nil[0] == '1';
    p2gen::Gen g(0x70325f74657374ull);
    std::vector<bc5::policy::Policy> tables;
    for (int k = 0; k < 24; ++k) tables.push_back(bc5::policy::Policy::parse(random_table(g)));

    uint64_t fail = 0, lines = 0;
    const auto bad = [&](const char *what, uint64_t s, size_t n) {
        fail++;
        if (lines++ < 20) std::printf("FAIL: %s (stream %" PRIu64 ", %zu dwords)\n", what, s, n);
    };
    uint64_t dwords = 0, a_yes = 0, a_pages = 0, a_remember = 0, b_yes = 0, b_runs = 0, c_runs = 0, naive_differs = 0, truncated = 0, light = 0;
    std::vector<uint32_t> ib, out;
    for (uint64_t s = 0; s < streams; ++s) {
        const bool is_light = g.rnd(3) != 0;
        g.stream(ib, is_light, no_index_loads);
        light += is_light;
        dwords += ib.size();
        const auto n = static_cast<uint32_t>(ib.size());
        const Maps maps{p2gen::mapped_of(g)};
        g_dev_obj.cur = &maps;

        // A: the probe as submit_now makes it
        for (int remember = 0; remember < 2; ++remember) {
            bool old_force = true;
            std::vector<uint64_t> old_pages;
            old_probe(ib.data(), n, remember != 0, old_force, old_pages);
            bc5::policy::FilterOptions probe;
            probe.mapped = [&maps](uint64_t a, uint64_t bytes) { return covered_sorted(maps, a, bytes); };
            if (!bc5::mca2p2::usable(probe)) bad("A: the probe's own option set is not usable", s, n);
            const std::span<const uint32_t> src(ib.data(), n);
            std::vector<uint64_t> raw;
            const bool with_pages = bc5::mca2p2::any_unmapped(bc5::policy::Policy::builtin(), src, probe, &raw);
            const bool without = bc5::mca2p2::any_unmapped(bc5::policy::Policy::builtin(), src, probe, nullptr);
            if (with_pages != old_force) bad("A: answer (walk with pages) against the filter probe", s, n);
            if (without != old_force) bad("A: answer (walk without pages) against the filter probe", s, n);
            if (remember != 0 && old_force && raw != old_pages) bad("A: page list against the old second walk", s, n);
            // the after-acceptance call: pages only asked for with remember on, empty unless the answer is yes
            std::vector<uint64_t> fin;
            const bool p = bc5::mca2p2::probe(bc5::policy::Policy::builtin(), src, probe, remember != 0 ? &fin : nullptr);
            if (p != old_force) bad("A: probe() answer", s, n);
            if (fin != old_pages) bad("A: probe() page list against the old code's lazy_pages", s, n);
            if (remember != 0) {
                a_remember++;
                a_yes += old_force;
                a_pages += old_pages.size();
                if (naive(ib.data(), n, maps.m) != old_force) naive_differs++;
            }
        }

        // B: a random table, a random usable option set
        {
            const bc5::policy::Policy &pol = g.rnd(3) == 0 ? bc5::policy::Policy::builtin() : tables[g.rnd(static_cast<uint32_t>(tables.size()))];
            bc5::policy::FilterOptions o;
            o.mapped = [&maps](uint64_t a, uint64_t bytes) { return maps.m(a, bytes); };
            o.self_waits_only = g.rnd(3) != 0;
            o.drop_gds = g.rnd(3) != 0;
            o.clear_int_sel = g.rnd(2) != 0;
            o.safe_context_control = g.rnd(2) != 0;
            o.cs_done_to_bottom_of_pipe = g.rnd(2) != 0;
            o.ordered_append_enable = g.rnd(2) != 0;
            o.gcr_clear = g.rnd(2) != 0 ? 0x8000u : 0u;
            o.cu_mask = g.rnd(2) != 0 ? 0xffffffffu : 0x0fffffffu;
            for (uint32_t k = g.rnd(4); k > 0 && n != 0; --k) o.keep_wait_offsets.push_back(g.rnd(n));
            if (!bc5::mca2p2::usable(o)) bad("B: a usable option set is refused", s, n);
            out.assign(n, 0);
            bc5::policy::FilterStats st;
            bc5::policy::filter(pol, std::span<const uint32_t>(ib.data(), n), out, o, st);
            const bool ref = st.unmapped_drops != 0;
            std::vector<uint64_t> raw;
            if (bc5::mca2p2::any_unmapped(pol, std::span<const uint32_t>(ib.data(), n), o, nullptr) != ref) bad("B: answer without pages", s, n);
            if (bc5::mca2p2::any_unmapped(pol, std::span<const uint32_t>(ib.data(), n), o, &raw) != ref) bad("B: answer with pages", s, n);
            b_runs++;
            b_yes += ref;
            truncated += st.truncated;
        }

        // C: an option set the walk does not answer for
        if (s % 8 == 0) {
            bc5::policy::FilterOptions o;
            o.mapped = [&maps](uint64_t a, uint64_t bytes) { return maps.m(a, bytes); };
            switch (g.rnd(7)) {
            case 0: o.drop_draws = true; break;
            case 1: o.compute_ring = true; break;
            case 2: o.drop_offsets.push_back(0); break;
            case 3: o.gds_shadow_va = 0x100000; break;
            case 4: o.extra_drop.push_back(0x37); break;
            case 5: o.mec_indirect_base = 1ull << 32; break;
            default: o.mapped = nullptr; break;
            }
            std::vector<uint64_t> pages;
            if (bc5::mca2p2::usable(o)) bad("C: an option set outside the walk's rule is called usable", s, n);
            if (!bc5::mca2p2::probe(bc5::policy::Policy::builtin(), std::span<const uint32_t>(ib.data(), n), o, &pages)) bad("C: probe() must say yes", s, n);
            if (!pages.empty()) bad("C: probe() must give no page", s, n);
            c_runs++;
        }
    }
    // D (bake 0448f (b), unit 3ac8bbf4): the light buffers that the new callers of submit_now build, in their exact
    //   shapes: ex113 and ex448c (WRITE_DATA to a label, memory, confirmed, ME; 32- and 64-bit; several in one buffer)
    //   and the xqproof job (WAIT_REG_MEM on a label, memory space, then a one-dword NOP). Every kind of `mapped`;
    //   the probe as submit_now makes it, as in A.
    uint64_t d_runs = 0, d_yes = 0, d_pages = 0;
    {
        p2gen::Gen gd(0x70325f6430343438ull);
        std::vector<uint32_t> b;
        for (uint64_t k = 0; k < 6000; ++k) {
            b.clear();
            const auto label = [&gd] { return 0x10000000ull + gd.rnd(48) * 0x1000u + gd.rnd(0x400) * 4u + (static_cast<uint64_t>(gd.rnd(3)) << 32); };
            const auto write_data = [&](bool is64) { // ex113 / ex448c: PKT3(WRITE_DATA, 3 or 4), (5 << 8) | (1 << 20)
                const uint64_t l = label();
                b.insert(b.end(), {is64 ? 0xC0043700u : 0xC0033700u, (5u << 8u) | (1u << 20u), static_cast<uint32_t>(l) & ~3u, static_cast<uint32_t>(l >> 32u) & 0xffffu,
                                   static_cast<uint32_t>(gd.rng())});
                if (is64) b.push_back(static_cast<uint32_t>(gd.rng()));
            };
            const auto proof = [&] { // xqproof: WAIT_REG_MEM, 6 body dwords; a one-dword NOP
                const uint64_t l = label();
                b.insert(b.end(), {(3u << 30) | (5u << 16) | (0x3cu << 8), 3u | (1u << 4), static_cast<uint32_t>(l), static_cast<uint32_t>(l >> 32), 0x5a5a1439u, 0xffffffffu, 0x10u,
                                   (3u << 30) | (0x3fffu << 16) | (0x10u << 8)});
            };
            switch (k % 3) {
            case 0: for (uint32_t j = 1 + gd.rnd(6); j > 0; --j) write_data(gd.rnd(2) != 0); break;
            case 1: proof(); break;
            default: for (uint32_t j = 1 + gd.rnd(4); j > 0; --j) { if (gd.rnd(2) != 0) proof(); else write_data(gd.rnd(2) != 0); } break;
            }
            const auto n = static_cast<uint32_t>(b.size());
            const Maps maps{p2gen::Mapped{static_cast<uint32_t>(k % 11), gd.rng()}};
            g_dev_obj.cur = &maps;
            for (int remember = 0; remember < 2; ++remember) {
                bool old_force = true;
                std::vector<uint64_t> old_pages;
                old_probe(b.data(), n, remember != 0, old_force, old_pages);
                bc5::policy::FilterOptions probe;
                probe.mapped = [&maps](uint64_t a, uint64_t bytes) { return covered_sorted(maps, a, bytes); };
                const std::span<const uint32_t> src(b.data(), n);
                std::vector<uint64_t> raw, fin;
                if (bc5::mca2p2::any_unmapped(bc5::policy::Policy::builtin(), src, probe, &raw) != old_force) bad("D: answer (walk with pages)", k, n);
                if (bc5::mca2p2::any_unmapped(bc5::policy::Policy::builtin(), src, probe, nullptr) != old_force) bad("D: answer (walk without pages)", k, n);
                if (remember != 0 && old_force && raw != old_pages) bad("D: page list", k, n);
                if (bc5::mca2p2::probe(bc5::policy::Policy::builtin(), src, probe, remember != 0 ? &fin : nullptr) != old_force) bad("D: probe() answer", k, n);
                if (fin != old_pages) bad("D: probe() page list", k, n);
                if (remember != 0) {
                    d_runs++;
                    d_yes += old_force;
                    d_pages += old_pages.size();
                    if (k % 3 == 1 && old_force) bad("D: the xqproof job alone must never force the sync (its only operand is a wait label)", k, n);
                }
            }
        }
    }
    std::printf("mca2 p2 test: D: %" PRIu64 " buffers in the shapes of the new callers (ex113/ex448c WRITE_DATA, xqproof wait), answer yes %" PRIu64 ", pages %" PRIu64 "\n", d_runs, d_yes, d_pages);
    std::printf("mca2 p2 test: %" PRIu64 " streams (%" PRIu64 " light), %" PRIu64 " dwords, %zu table opcodes; A: %" PRIu64 " probes with remember on, answer yes %" PRIu64 ", pages %" PRIu64
                "; B: %" PRIu64 " filter runs with random tables and options, yes %" PRIu64 ", truncated buffers %" PRIu64 "; C: %" PRIu64 " not-usable sets\n",
                streams, light, dwords, g.ops.size(), a_remember, a_yes, a_pages, b_runs, b_yes, truncated, c_runs);
    std::printf("mca2 p2 test: for the record, memory_operands + mapped without the policy differs from the filter probe in %" PRIu64 " of %" PRIu64 " streams\n", naive_differs, a_remember);
    if (fail != 0) {
        std::printf("mca2 p2 test: FAIL (%" PRIu64 " differences)\n", fail);
        return 1;
    }
    if (a_yes == 0 || a_yes == a_remember || b_yes == 0 || naive_differs == 0 || d_yes == 0 || d_yes == d_runs) {
        std::printf("mca2 p2 test: FAIL (the streams do not exercise both answers)\n");
        return 1;
    }
    std::printf("mca2 p2 test: PASS\n");
    return 0;
}
