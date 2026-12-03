// SPDX-License-Identifier: GPL-2.0
// BC5 experiment 0439 (tag sf439, 11-28, second form after exp 0448's review): two fixes to how the shared tree's soft CP
// gets the GPU's marks for a replay (bake/EMPTY-MARKS-PATHS.md, claims 2 and 4). This header holds only the decisions, so
// that they are unit-tested without the host; bc5LleAgc.cpp (mksf439.py) calls them.
//   claim 4, the slot's marks: chain_post_soft_locked cleared the slot's marks after posting the held replays, wherever
//     it was called: the owner's guard at the end of Direct::submit, a foreign thread's submit of the open chain (the
//     hold watchdog, a flush of all chains), an end-of-submit flush. When that happened between the owner's submit and
//     the owner's push of the buffer's own replay, that replay went out with empty marks although the GPU ran the
//     buffer. Now the slot itself records that a push is pending (a field set at the guard and cleared by the push,
//     both under the slot's mutex), and the clear waits for that push. The condition lives where the clear is, so every
//     caller of the clear sees it (the first form's thread-local flag covered the owner's guard only).
//   claim 2, a fence that fails without a timeout: the game ends with a fault record (as a refused submission does),
//     not a silent CPU stand-in behind `failed`. A timeout keeps its own path (the recovery and its record).
//   (claim 3, `failed` covering only the first post behind a failed job, is not changed: with claim 2's fix a failed
//    fence ends the game, so that branch no longer runs; a "sticky" form marked later jobs' replays as failed too.)
#pragma once

#include <cstdint>

namespace bc5::sf439 {

// claim 4: does chain_post_soft_locked clear the slot's marks after posting the held replays?
//   in_submit: the owner is inside Direct::submit (cleared as before only outside it)
//   push_pending: the owner's push of the buffer just submitted is still to come
//   fix: the word BC5_0439_SF_GUARD (on unless "0")
constexpr bool clears_marks(bool in_submit, bool push_pending, bool fix) { return !in_submit && !(fix && push_pending); }

// claim 2: what the completion thread does with a fence's result. fence_ends: the word BC5_0439_SF_FENCE.
enum class FenceAction { none, record_exit };
constexpr FenceAction fence_action(bool ok, bool timed_out, bool fence_ends) {
    return (!ok && !timed_out && fence_ends) ? FenceAction::record_exit : FenceAction::none;
}

// The census's causes of a dcb replay whose marks do not cover its own buffer (normal build only).
enum class Why : uint8_t {
    none = 0,
    failed = 1, // behind a failed job: the GPU did not complete it
    chain = 2,  // a post of the chain slot not behind a failed job: the GPU ran it (claim 4's population)
    direct = 3, // a replay outside the chain slot (synchronous or posted on its own)
};

} // namespace bc5::sf439
