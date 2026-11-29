// SPDX-License-Identifier: GPL-2.0-only
#include <catch2/catch_test_macros.hpp>

#include "bc5/post_rule.hpp"

using bc5::post_rule::posts_now;

TEST_CASE("post rule: an empty chain with nothing in flight posts", "[post_rule]") {
    REQUIRE(posts_now(true, false, 0));
}

TEST_CASE("post rule: a held segment or the owner's own submit holds the post, as before", "[post_rule]") {
    REQUIRE_FALSE(posts_now(false, false, 0));
    REQUIRE_FALSE(posts_now(true, true, 0));
    REQUIRE_FALSE(posts_now(false, true, 0));
}

TEST_CASE("post rule: a submit of the slot's chain in flight holds the post until its tail", "[post_rule]") {
    // the chain looks empty because another thread took its segments; the marks are not in the slot yet
    REQUIRE_FALSE(posts_now(true, false, 1));
    REQUIRE_FALSE(posts_now(true, false, 2)); // a nested submit: the outer tail posts
    // the tail itself has counted its own submit out before it asks
    REQUIRE(posts_now(true, false, 0));
}

TEST_CASE("post rule: with the rule off the flight count is not read", "[post_rule]") {
    REQUIRE(posts_now(true, false, 1, false));
    REQUIRE_FALSE(posts_now(false, false, 1, false));
    REQUIRE_FALSE(posts_now(true, true, 1, false));
}

static_assert(posts_now(true, false, 0) && !posts_now(true, false, 1), "the rule is a constant expression");
