// SPDX-License-Identifier: GPL-2.0
// BC5 experiment 0439 (tag sf439, second form): the decisions of include/bc5/sf439.hpp, with a model of the chain slot.
#include <bc5/sf439.hpp>

#include <catch2/catch_test_macros.hpp>

#include <set>
#include <utility>
#include <vector>

using namespace bc5::sf439;

namespace {
// The chain slot as bc5LleAgc.cpp keeps it (every step below runs under the slot's mutex there).
struct Slot {
    bool                              fix = true;
    bool                              in_submit = false;
    bool                              pending = false; // the owner's push is still to come
    bool                              open = false;    // the chain holds segments
    std::vector<int>                  soft;            // held replays
    std::set<int>                     marks;           // buffers the marks cover
    std::vector<std::pair<int, bool>> posted;          // (buffer, its replay had its own marks)
    void post_locked() { // chain_post_soft_locked
        if (soft.empty()) return;
        for (const int b: soft) posted.push_back({b, marks.count(b) != 0});
        soft.clear();
        if (clears_marks(in_submit, pending, fix)) marks.clear();
    }
    void guard(int b, bool chain_open) { // ~ChainInSubmit at the end of the owner's Direct::submit of buffer b
        in_submit = false;
        pending   = true; // the caller's push follows (submit_ib_packet, submit_raw)
        open      = chain_open;
        if (!open) marks.insert(b); // a buffer the GPU took: its marks reach the slot
        if (!open) post_locked();
    }
    void foreign_submit(int b) { // another thread submits the open chain holding b, then posts the held replays
        open = false;
        marks.insert(b);
        post_locked();
    }
    void push(int b) { // chain_soft_push of buffer b's replay
        soft.push_back(b);
        pending = false;
        if (!open && !in_submit) post_locked();
    }
    bool last_had_marks(int b) const {
        for (auto it = posted.rbegin(); it != posted.rend(); ++it)
            if (it->first == b) return it->second;
        return false;
    }
};
} // namespace

TEST_CASE("claim 4, the owner's guard: a held replay no longer takes the current buffer's marks away", "[sf439]") {
    for (const bool fix: {false, true}) {
        Slot s;
        s.fix   = fix;
        s.soft  = {1};
        s.marks = {1};
        s.guard(2, false);
        s.push(2);
        CHECK(s.last_had_marks(1));
        CHECK(s.last_had_marks(2) == fix); // without the fix: buffer 2 replayed with empty marks (the live tree)
        CHECK(s.marks.empty());            // the push's post clears them in both forms
    }
}

TEST_CASE("claim 4, a foreign thread submits the open chain between the owner's return and its push", "[sf439]") {
    for (const bool fix: {false, true}) {
        Slot s;
        s.fix   = fix;
        s.soft  = {1};
        s.marks = {1};
        s.guard(2, true);     // the chain is still open at the guard: nothing posted
        s.foreign_submit(2);  // the hold watchdog or a flush of all chains
        s.push(2);
        CHECK(s.last_had_marks(1));
        CHECK(s.last_had_marks(2) == fix); // the window a thread-local flag could not close
    }
}

TEST_CASE("claim 4, an end-of-submit flush on the owner's thread (the EOP flip's chain_flush)", "[sf439]") {
    Slot s;
    s.soft  = {1};
    s.marks = {1};
    s.guard(2, true);
    s.foreign_submit(2); // the same clear, reached from the owner's own flush after the guard
    s.push(2);
    CHECK(s.last_had_marks(2));
}

TEST_CASE("claim 4: the clear itself", "[sf439]") {
    CHECK_FALSE(clears_marks(true, false, true)); // inside the owner's submit: never (as before)
    CHECK(clears_marks(false, false, true));      // no push pending: as before
    CHECK_FALSE(clears_marks(false, true, true)); // a push pending: kept for it
    CHECK(clears_marks(false, true, false));      // the word off: as before
}

TEST_CASE("claim 2: a fence that fails without a timeout ends with a record", "[sf439]") {
    CHECK(fence_action(false, false, true) == FenceAction::record_exit);
    CHECK(fence_action(false, true, true) == FenceAction::none);  // a timeout: the recovery's own record
    CHECK(fence_action(true, false, true) == FenceAction::none);
    CHECK(fence_action(false, false, false) == FenceAction::none); // the word off: as before
}
