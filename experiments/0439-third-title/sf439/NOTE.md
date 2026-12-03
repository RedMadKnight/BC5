# sf439: the shared tree's marks fixes (11-28; the next candidate after 0439n). Second form, after exp 0448's review

This is a private build of the SHARED tree alone (the live tree, no kit path), carrying the fixes that
`bake/EMPTY-MARKS-PATHS.md` points to and a census in the normal build.

- **`include/bc5/sf439.hpp`:** the decisions. Unit-tested by `sf439_test.cpp` (5 cases, 19 checks, 0 failed; laptop, VS
  clang++ -std=c++20 -Werror, the bake's Catch2 shim).
  - The model of the chain slot covers three ways to the clear: the owner's guard, a foreign thread's submit of the open
    chain, and an end-of-submit flush on the owner's thread.
  - It shows the current buffer's marks lost in all three without the fix, and kept with it.
- **`mksf439.py`:** the edits to `bc5LleAgc.cpp` (live `b479b513`: +78 lines, 1 changed; every anchor found once).
  - **claim 4**, word `BC5_0439_SF_GUARD`:
    - a slot field `ChainSlot::sf439_push_pending`. The guard sets it when submit_ib_packet or submit_raw push next;
      `chain_soft_push` clears it; both under the slot's mutex.
    - `chain_post_soft_locked` does not clear the slot's marks while the field is set, whoever calls it.
    - The first form, a thread-local flag that only changed the owner's guard, left the foreign-thread window open
      (exp 0448's remarks 1 and 2).
  - **claim 2**, word `BC5_0439_SF_FENCE`: a fence that fails without a timeout ends the game with the fault record.
    The -ECANCELED exemption was unreachable and is gone (remark 6).
  - **claim 3 is not changed.** With claim 2's fix its branch no longer runs, and the first form's "sticky" `failed`
    marked later jobs too (remark 3).
  - **census**, normal build only (the counters and every store into them sit under the normal build's guard: remark 5).
    Every 10 s it prints:
    - the dcb replays;
    - those whose marks do not cover their own buffer, by cause, plus how many of those still held another buffer's entry
      (remark 4);
    - the submit early returns;
    - the main 3D pass size (exp 0047's tracker). That size may read "not seen" for the third title. TODO(verify) on the
      first normal run.
  - Both words are on unless "0"; the lean words go up by 2.
- **Expected in the census if the reading holds:** on the second title, "chain posts of GPU-run buffers" near 23-31 per
  10 s with `BC5_0439_SF_GUARD=0`, and 0 with the fix.
- **`prepsf439.sh`, `sfchain439.sh`:** the inputs, the build into `d2/privsf` and the bake checks again, as one box-side
  unit that waits for the top session's xtopn1. About 2 h 15 min.
- **Not done yet:** compiled only as the header and its test. The unit itself is built by the chain's first step.
