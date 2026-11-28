// SPDX-License-Identifier: GPL-2.0
// BC5 experiment 0439 (bake 0439t): the replay rule's decisions (include/bc5/replay_rule.hpp).
#include <bc5/replay_rule.hpp>

#include <catch2/catch_test_macros.hpp>

using bc5::replay_rule::Replay;
using bc5::replay_rule::skip_wait;
using bc5::replay_rule::skip_write;

TEST_CASE("a dcb replay with GPU marks keeps every side effect", "[replay_rule]") {
    const Replay r {true, true, true};
    CHECK_FALSE(skip_wait(r));
    CHECK_FALSE(skip_write(r, true));
    CHECK_FALSE(skip_write(r, true, 3));
    CHECK_FALSE(skip_write(r, false, 2));
}

TEST_CASE("other kinds are never touched", "[replay_rule]") {
    const Replay acb {false, false, true};
    CHECK_FALSE(skip_wait(acb));
    CHECK_FALSE(skip_write(acb, true, 3));
    CHECK_FALSE(skip_write(acb, true));
}

TEST_CASE("a dcb replay without marks: rule 2 on", "[replay_rule]") {
    const Replay r {true, false, true};
    CHECK(skip_wait(r));
    CHECK(skip_write(r, true));         // a guest write
    CHECK(skip_write(r, true, 1));      // a release's 32-bit data into guest memory
    CHECK(skip_write(r, false, 3));     // a timestamp, even into a host word
    CHECK_FALSE(skip_write(r, false));  // a host word (BC5's own) stays
    CHECK_FALSE(skip_write(r, false, 2));
}

TEST_CASE("a dcb replay without marks: rule 2 off, rule 1 stays", "[replay_rule]") {
    const Replay r {true, false, false};
    CHECK_FALSE(skip_wait(r));
    CHECK_FALSE(skip_write(r, true));
    CHECK_FALSE(skip_write(r, true, 2));
    CHECK(skip_write(r, true, 3));      // the GPU's timestamp is never overwritten
    CHECK(skip_write(r, false, 3));
}
