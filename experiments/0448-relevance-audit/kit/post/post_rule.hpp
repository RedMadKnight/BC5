// SPDX-License-Identifier: GPL-2.0-only
// BC5 experiment 0448 (tag paf448): when a chain slot's pending soft-CP replays may be posted.
//
// A game thread's chain slot holds the replays of the buffers whose segments wait in its chain, and the marks of
// what the GPU ran of them. A replay must be posted with its buffer's marks, behind the job that carries the buffer.
// The chain can be submitted by another thread (a flip, the hold watchdog): it takes the segments out under the
// slot's lock, submits without the lock, and adds the marks when the submission has returned. Until then the chain
// looks empty. The owner's push of the next replay, its chain_end and the guard at the end of its submit used to
// read "empty" as "nothing of the buffer is held back" and posted at once: without the marks, and possibly ahead of
// the job. The census of 2026-11-29 counted 35 such replays per 10 s on the second title; they repeat the buffer's
// waits and memory writes on the CPU and are the only source of CPU-written GPU timestamps on any title.
//
// The rule: while a submit of the slot's chain is in flight, nothing is posted from outside it; the submit's own
// tail posts when it returns, with the marks. This header only decides; the unit keeps the count of submits in
// flight under the slot's lock.
#pragma once

#include <cstdint>

namespace bc5::post_rule {

// chain_empty: the slot's chain holds no segment. in_submit: the owner is inside its submit (a buffer may be split
// at a wait, so its replay is not complete). submits_in_flight: chain submits of this slot between taking the
// segments and adding the marks. rule_on: false gives the behaviour before the rule (one round, then the word goes).
constexpr bool posts_now(bool chain_empty, bool in_submit, std::uint32_t submits_in_flight, bool rule_on = true) {
    return chain_empty && !in_submit && !(rule_on && submits_in_flight != 0);
}

} // namespace bc5::post_rule
