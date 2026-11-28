// SPDX-License-Identifier: GPL-2.0
// BC5 experiment 0439 (bake 0439t): what a soft-CP replay of a command buffer does with the memory side effects of a
// packet the real GPU already executed. The host replays every submitted buffer after the GPU; for a buffer with no GPU
// marks (every packet counted as not run on the GPU) the replay used to execute every packet on the CPU, behind the GPU,
// over words the GPU owns. Two rules (exp 0439 README, 11-27; BAKE-PLAN.md):
//   1. timestamps: such a replay never writes the GPU clock (RELEASE_MEM / EVENT_WRITE_EOP with DATA_SEL 3) from the
//      CPU; the GPU's own values stay (on the console the GPU is the only writer of those words).
//   2. guest memory: such a replay neither waits on memory (WAIT_REG_MEM, WAIT_REG_MEM64) nor writes guest memory
//      (WRITE_DATA, COPY_DATA to memory, ATOMIC_MEM, the data of RELEASE_MEM / EVENT_WRITE_EOP); writes to host
//      addresses (BC5's own words outside every guest range) stay, and the EOP events still fire. On unless
//      BC5_0439_REPLAY_HOST_ONLY=0 (one round, then the word goes).
// The host's guest-range table decides "guest" (LibKernel's Bc5GuestRangesIn: reserved or mapped ranges); this header
// only decides from its answer, so it is testable without the host.
#pragma once

#include <cstdint>

namespace bc5::replay_rule {

struct Replay {
    bool dcb       = false; // the buffer is a draw command buffer (kind "dcb")
    bool gpu_marks = false; // the GPU's executed-packet marks are known for this buffer
    bool host_only = true;  // rule 2 is on (BC5_0439_REPLAY_HOST_ONLY not "0")
};

// The replay of a buffer the GPU ran in full, without marks: the case both rules are about.
constexpr bool observed(const Replay& r) { return r.dcb && !r.gpu_marks; }

// Rule 2: a memory wait of the replay is skipped.
constexpr bool skip_wait(const Replay& r) { return observed(r) && r.host_only; }

// A data write of the replay to `guest` memory (true: the address lies in a guest range) with RELEASE_MEM's DATA_SEL
// (0 for packets that are not a release): skipped by rule 1 (DATA_SEL 3) or rule 2 (a guest address).
constexpr bool skip_write(const Replay& r, bool guest, uint32_t data_sel = 0) {
    if (!observed(r)) return false;
    if (data_sel == 3) return true;      // rule 1, whatever rule 2's word says
    return r.host_only && guest;         // rule 2
}

} // namespace bc5::replay_rule
