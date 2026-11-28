// SPDX-License-Identifier: GPL-2.0
// BC5 experiment 0439 (priv115, 11-28; after bake 0439t's withdrawal): what a soft-CP replay of a command buffer does with
// the memory side effects of a packet the real GPU already executed.
// The 0439t form read "no GPU marks" as "the GPU ran the buffer in full". On the shared tree empty marks mean the opposite:
// the GPU never took the buffer (an early return, a failed, refused or timed-out submission), and the replay is the
// buffer's only execution (bake/SECOND-TITLE-RULE-NOTE.md). So the rules now act only on a POSITIVE flag, `gpu_ran`, set
// by the submit path that ran the buffer on the GPU without recording per-packet marks; it is never inferred from empty
// marks, and a failed submission's replay never has it.
//   1. timestamps: such a replay never writes the GPU clock (RELEASE_MEM / EVENT_WRITE_EOP with DATA_SEL 3) from the CPU.
//   2. guest memory: such a replay neither waits on memory nor writes guest memory (WRITE_DATA, COPY_DATA to memory,
//      ATOMIC_MEM, the data of RELEASE_MEM / EVENT_WRITE_EOP); host words stay, and the EOP events still fire. On unless
//      BC5_0439_REPLAY_HOST_ONLY=0.
// Any other replay (marks known, or not run on the GPU) executes as before: every packet the marks do not cover, on the CPU.
#pragma once

#include <cstdint>

namespace bc5::replay_rule {

struct Replay {
    bool dcb       = false; // the buffer is a draw command buffer (kind "dcb")
    bool gpu_marks = false; // the GPU's executed-packet marks are known for this buffer
    bool gpu_ran   = false; // the submit path ran the whole buffer on the GPU and recorded no marks (positive, never inferred)
    bool host_only = true;  // rule 2 is on (BC5_0439_REPLAY_HOST_ONLY not "0")
};

// The replay of a buffer the GPU ran in full, without marks: the only case both rules are about.
constexpr bool observed(const Replay& r) { return r.dcb && r.gpu_ran && !r.gpu_marks; }

// Rule 2: a memory wait of the replay is skipped.
constexpr bool skip_wait(const Replay& r) { return observed(r) && r.host_only; }

// A data write of the replay to `guest` memory (true: the address lies in a guest range) with RELEASE_MEM's DATA_SEL
// (0 for packets that are not a release): skipped by rule 1 (DATA_SEL 3) or rule 2 (a guest address).
constexpr bool skip_write(const Replay& r, bool guest, uint32_t data_sel = 0) {
    if (!observed(r)) return false;
    if (data_sel == 3) return true; // rule 1, whatever rule 2's word says
    return r.host_only && guest;    // rule 2
}

} // namespace bc5::replay_rule
