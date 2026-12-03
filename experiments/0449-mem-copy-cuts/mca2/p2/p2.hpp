// SPDX-License-Identifier: GPL-2.0-only
// Kit mca2, part p2 (the memory-copy audit of 2026-11-30, notes/mem-copy-audit/PLAN.md proposal 2): the light-buffer
// probe of submit_now answered by one operand walk, without filtering the buffer into a vector that is thrown away.
// Installed as src/bc5/mca2_p2.hpp by mkp2.py (test form: this whole file) and by mkp2_final.py (after acceptance:
// the file without the section between the two "test form only" marks). No device, no emulator: it needs only the
// backend's bc5/policy.hpp, so it compiles and is tested on any machine (test_p2.cpp, with the real policy.cpp).
//
// The question the probe asks: would policy::filter(policy, src, <out>, opt, st) leave st.unmapped_drops != 0?
// Read from backend src/policy.cpp (md5 e8541e0a7f5b090b3a867a0549ae5040, and again 85aa4072dc6a40e1eedd15d91ef5f6fa of
// bake 0448f, whose one change, exp 0439's RELEASE_MEM rewrite at lines 723-731, edits the output copy of a packet
// already passed and so cannot change the count), the filter counts one unmapped drop for a packet exactly when ALL
// of these hold:
//   1. the packet is type 3 and lies whole inside the buffer (a packet running past the end ends the walk);
//   2. Policy::packet() does not give Drop for it (a packet the table drops is not an unmapped drop);
//   3. none of the option tests that stand BEFORE the mapped test in the filter's chain takes it:
//      drop_draws, compute_ring, drop_offsets, self_waits_only (EVERY WAIT_REG_MEM / WAIT_REG_MEM64 of 4 dwords or
//      more goes into that branch and never reaches the mapped test, kept or dropped), gds_shadow_va, drop_gds (a
//      DMA_DATA or WRITE_DATA that touches GDS), WRITE_DATA with a register destination, extra_drop,
//      mec_indirect_base;
//   4. opt.mapped is set and says "no" for one of memory_operands(packet), asked with (address, bytes == 0 ? 4 :
//      bytes), an address of 0 included (the filter stops at the packet's first "no"; the probe does not use the
//      count, only whether it is zero).
// The plain-SET fast path (policy.cpp:500) never matters: the SET opcodes have no memory operand.
// So `memory_operands + mapped` alone is NOT the filter's predicate: it would also count waits and GDS copies.
// The walk below applies 2 and 3 as the filter does, for every option set in which the tests of 3 that it does not
// model are off (usable()); for any other option set it does not answer and the caller keeps the forced sync.
#pragma once

#include "bc5/policy.hpp"

#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace bc5::mca2p2 {

// The option sets the walk answers for. The probe's own set (only `mapped` given, everything else as the struct's
// defaults: self_waits_only and drop_gds true) is one of them; should a default change, the walk stops answering
// instead of answering another question.
inline bool usable(const policy::FilterOptions &o) {
    return static_cast<bool>(o.mapped) && !o.drop_draws && !o.compute_ring && o.drop_offsets.empty() && o.gds_shadow_va == 0 &&
           o.extra_drop.empty() && o.mec_indirect_base == 0;
}

// Does the filter's chain reach the mapped test for this type-3 packet? Rules 2 and 3 above, for a usable() set.
inline bool reaches_mapped_test(const policy::Policy &pol, const std::uint32_t *p, std::uint32_t len, const policy::FilterOptions &o) {
    if (pol.packet(p, len) == policy::Verdict::Drop) return false;
    const auto op = static_cast<std::uint8_t>((p[0] >> 8) & 0xff);
    if (o.self_waits_only && (op == 0x3c || op == 0x93) && len >= 4) return false;
    if (o.drop_gds && policy::is_gds_access(p, len)) return false;
    // WRITE_DATA to a register: memory_operands gives it no operand today, so this line decides nothing (the test
    // cannot tell it from its absence); it stands here so that the function reads as the filter's chain does.
    if (op == policy::kOpWriteData && len >= 2 && ((p[1] >> 8) & 0xf) == 0) return false;
    return true;
}

// One walk over `src`. Returns what `st.unmapped_drops != 0` is after policy::filter with the same policy and options
// (which must be usable()). With `pages` set it also appends, for every operand of every whole type-3 packet that
// opt.mapped refuses, the operand's page: the list the old second walk (BC5_DIRECT_REMEMBER_UNMAPPED) built, in its
// order, with its duplicates. That list is wider than the filter's predicate on purpose (it names the operands of
// waits and GDS copies too); it is what the old code remembered, so it is kept as it was. Without `pages` the walk
// ends at the first packet that answers "yes".
inline bool any_unmapped(const policy::Policy &pol, std::span<const std::uint32_t> src, const policy::FilterOptions &opt,
                         std::vector<std::uint64_t> *pages) {
    bool any = false;
    const std::size_t n = src.size();
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = src[i];
        const std::uint32_t type = h >> 30;
        std::uint32_t len = 1;
        if (type == 0 || type == 3) {
            const std::uint32_t count = (h >> 16) & 0x3fff;
            len = count == 0x3fff ? 1 : count + 2;
        }
        if (i + len > n) break; // the filter NOPs the rest and stops; the old second walk stops too
        if (type == 3) {
            int reaches = -1; // not asked yet: asked only once an operand is refused
            for (const auto &[a, bytes] : policy::memory_operands(&src[i], len)) {
                if (opt.mapped(a, bytes == 0 ? 4 : bytes)) continue;
                if (pages != nullptr) pages->push_back(a & ~0xfffull);
                if (!any) {
                    if (reaches < 0) reaches = reaches_mapped_test(pol, &src[i], len, opt) ? 1 : 0;
                    any = reaches == 1;
                }
                if (pages == nullptr) break; // this packet has answered, yes or no
            }
            if (any && pages == nullptr) return true;
        }
        i += len;
    }
    return any;
}

// The probe as submit_now uses it after acceptance: the answer, and in `pages` (when given; it must come in empty)
// the pages to remember, left empty when the answer is "no". An option set the walk does not answer for gives "yes"
// with no pages: the forced, urgent sync, which is what a buffer with an unmapped operand gets.
inline bool probe(const policy::Policy &pol, std::span<const std::uint32_t> src, const policy::FilterOptions &opt, std::vector<std::uint64_t> *pages) {
    if (!usable(opt)) return true;
    const bool any = any_unmapped(pol, src, opt, pages);
    if (!any && pages != nullptr) pages->clear();
    return any;
}

} // namespace bc5::mca2p2

// ---- test form only: begin (mkp2_final.py removes everything from this line to the "end" mark) ----
// The word and the compare word. Both are read once with plain std::getenv (the lean and the normal build read
// them alike), are ON only when exactly "1", mean the same for every title and keep nothing between runs.
//   BC5_MCA_PROBE_WALK=1  the walk answers the probe; the filter probe and the second walk are not run.
//   BC5_MCA_CHECK=1       with the word on: the old filter probe and the old second walk run as well, the two
//                         results are compared, the OLD ones are used. Differences are counted per kind (the yes/no
//                         answer, the page list), the first 16 are printed. Never set it in a measured run.
// The walk is not used, and the old probe runs alone, when the option set is not usable() or when the register
// catcher (BC5_REG_CATCH) is on: the catcher reports, and with "fatal" ends the process, from inside the filter, so
// the probe's filter pass is then a place where that happens and is left as it is.
// Summary line "bc5-direct: mca2 p2 ..." on stderr at the first probe, every 4,096 probes and from summary(), which
// the unit may call where it likes (mkp2.py adds no such call: the unit has no single end-of-run place this part
// read); the printing is compiled out of the lean build (BC5_LEAN), the counting and the comparison are not.
#include "bc5/reg_catch.hpp"

#include <atomic>
#include <cstdio>
#include <cstdlib>

namespace bc5::mca2p2 {

inline bool env_is_1(const char *name) {
    const char *e = std::getenv(name);
    return e != nullptr && e[0] == '1' && e[1] == 0;
}
inline bool walk_on() {
    static const bool v = env_is_1("BC5_MCA_PROBE_WALK");
    return v;
}
inline bool check_on() {
    static const bool v = env_is_1("BC5_MCA_CHECK");
    return v;
}

struct Counters {
    std::atomic<std::uint64_t> probes{0};    // light buffers probed with the word on
    std::atomic<std::uint64_t> took{0};      // answered by the walk alone
    std::atomic<std::uint64_t> compared{0};  // answered by the old probe with the walk run beside it
    std::atomic<std::uint64_t> fallback{0};  // the old probe alone: options not usable, or the register catcher on
    std::atomic<std::uint64_t> said_yes{0};  // probes whose used answer was "an operand is unmapped"
    std::atomic<std::uint64_t> page_lists{0}; // page lists compared
    std::atomic<std::uint64_t> bad_answer{0}, bad_pages{0};
    std::atomic<std::uint64_t> lines{0};
};
inline Counters &counters() {
    static Counters c;
    return c;
}
inline std::uint64_t differences() { return counters().bad_answer.load() + counters().bad_pages.load(); }
inline bool may_print() { return counters().lines.fetch_add(1) < 16; }

inline void summary(const char *when) {
    if (!walk_on()) return;
#ifndef BC5_LEAN
    const Counters &c = counters();
    std::fprintf(stderr,
                 "bc5-direct: mca2 p2 %s: words PROBE_WALK 1 CHECK %d; %llu light buffers probed: the walk took %llu, compared with the old probe %llu, "
                 "fell back to the old probe %llu; answered \"unmapped\" %llu; page lists compared %llu; DIFFERENCES %llu (answer %llu, pages %llu)\n",
                 when, check_on() ? 1 : 0, static_cast<unsigned long long>(c.probes.load()), static_cast<unsigned long long>(c.took.load()),
                 static_cast<unsigned long long>(c.compared.load()), static_cast<unsigned long long>(c.fallback.load()),
                 static_cast<unsigned long long>(c.said_yes.load()), static_cast<unsigned long long>(c.page_lists.load()),
                 static_cast<unsigned long long>(differences()), static_cast<unsigned long long>(c.bad_answer.load()),
                 static_cast<unsigned long long>(c.bad_pages.load()));
#else
    (void)when;
#endif
}

// How this probe is answered: 0 the old probe alone (the word is off, or a fallback), 1 the walk alone, 2 both, the
// old result used (the compare word).
inline int mode(const policy::FilterOptions &opt) {
    if (!walk_on()) return 0;
    Counters &c = counters();
    const std::uint64_t k = c.probes.fetch_add(1) + 1;
    if (k == 1) summary("first probe"); // says that the word is read as on, also in a run of under 4,096 probes
    if ((k & 0xfffu) == 0) summary("periodic");
    if (!usable(opt) || reg_catch::mode() != reg_catch::Mode::Off) {
        c.fallback++;
        return 0;
    }
    if (check_on()) {
        c.compared++;
        return 2;
    }
    c.took++;
    return 1;
}

// Mode 1: counts the answer. (Mode 2 counts it in compare_answer.)
inline bool took(bool walk_answer) {
    if (walk_answer) counters().said_yes++;
    return walk_answer;
}

// Mode 2 only: the old probe's answer against the walk's.
inline void compare_answer(int mode_now, bool old_answer, bool walk_answer, std::size_t dwords) {
    if (mode_now != 2) return;
    Counters &c = counters();
    if (old_answer) c.said_yes++;
    if (old_answer == walk_answer) return;
    c.bad_answer++;
#ifndef BC5_LEAN
    if (may_print())
        std::fprintf(stderr, "bc5-direct: mca2 p2 DIFFERENCE: answer: the filter probe says %d, the walk says %d (%zu dwords); the filter's is used\n",
                     old_answer ? 1 : 0, walk_answer ? 1 : 0, dwords);
#else
    (void)dwords;
#endif
}

// Mode 2 only: the old second walk's page list against the walk's (compared before the 2-second memory reads it).
inline void compare_pages(int mode_now, const std::vector<std::uint64_t> &old_pages, const std::vector<std::uint64_t> &walk_pages) {
    if (mode_now != 2) return;
    Counters &c = counters();
    c.page_lists++;
    if (old_pages == walk_pages) return;
    c.bad_pages++;
#ifndef BC5_LEAN
    if (may_print()) {
        std::size_t at = 0;
        while (at < old_pages.size() && at < walk_pages.size() && old_pages[at] == walk_pages[at]) at++;
        std::fprintf(stderr, "bc5-direct: mca2 p2 DIFFERENCE: pages: %zu by the old second walk, %zu by the walk, first unequal at %zu (0x%llx / 0x%llx); the old list is used\n",
                     old_pages.size(), walk_pages.size(), at, static_cast<unsigned long long>(at < old_pages.size() ? old_pages[at] : 0),
                     static_cast<unsigned long long>(at < walk_pages.size() ? walk_pages[at] : 0));
    }
#endif
}

} // namespace bc5::mca2p2
// ---- test form only: end ----
