// SPDX-License-Identifier: GPL-2.0
// BC5 experiment 0439 (priv115): the replay rule's decisions with the positive flag (include/bc5/replay_rule.hpp).
#include <bc5/replay_rule.hpp>

#include <catch2/catch_test_macros.hpp>

using bc5::replay_rule::Replay;
using bc5::replay_rule::skip_wait;
using bc5::replay_rule::skip_write;

// Replay {dcb, gpu_marks, gpu_ran, host_only}

TEST_CASE("empty marks, not GPU-run: the replay executes everything", "[replay_rule]") {
    // the case bake 0439t got wrong: a buffer the GPU never took (failed, refused, timed out, never submitted)
    for (const bool host_only: {true, false}) {
        const Replay r {true, false, false, host_only};
        CHECK_FALSE(skip_wait(r));
        CHECK_FALSE(skip_write(r, true));     // a guest write
        CHECK_FALSE(skip_write(r, true, 1));  // a release's data into guest memory
        CHECK_FALSE(skip_write(r, true, 3));  // a timestamp: the CPU is its only writer here
        CHECK_FALSE(skip_write(r, false, 3));
        CHECK_FALSE(skip_write(r, false));
    }
}

TEST_CASE("a dcb replay with GPU marks keeps every side effect", "[replay_rule]") {
    for (const bool ran: {true, false}) {
        const Replay r {true, true, ran, true};
        CHECK_FALSE(skip_wait(r));
        CHECK_FALSE(skip_write(r, true));
        CHECK_FALSE(skip_write(r, true, 3));
        CHECK_FALSE(skip_write(r, false, 2));
    }
}

TEST_CASE("other kinds are never touched", "[replay_rule]") {
    const Replay acb {false, false, true, true};
    CHECK_FALSE(skip_wait(acb));
    CHECK_FALSE(skip_write(acb, true, 3));
    CHECK_FALSE(skip_write(acb, true));
}

TEST_CASE("GPU-run without marks: rule 2 on", "[replay_rule]") {
    const Replay r {true, false, true, true};
    CHECK(skip_wait(r));
    CHECK(skip_write(r, true));         // a guest write
    CHECK(skip_write(r, true, 1));      // a release's 32-bit data into guest memory
    CHECK(skip_write(r, false, 3));     // a timestamp, even into a host word
    CHECK_FALSE(skip_write(r, false));  // a host word (BC5's own) stays
    CHECK_FALSE(skip_write(r, false, 2));
}

TEST_CASE("GPU-run without marks: rule 2 off, rule 1 stays", "[replay_rule]") {
    const Replay r {true, false, true, false};
    CHECK_FALSE(skip_wait(r));
    CHECK_FALSE(skip_write(r, true));
    CHECK_FALSE(skip_write(r, true, 2));
    CHECK(skip_write(r, true, 3));      // the GPU's timestamp is never overwritten
    CHECK(skip_write(r, false, 3));
}

TEST_CASE("the flag is positive: a default Replay is not observed", "[replay_rule]") {
    const Replay r {};
    CHECK_FALSE(bc5::replay_rule::observed(r));
    Replay d;
    d.dcb = true; // a dcb with nothing else known: not GPU-run
    CHECK_FALSE(bc5::replay_rule::observed(d));
    CHECK_FALSE(skip_wait(d));
}
