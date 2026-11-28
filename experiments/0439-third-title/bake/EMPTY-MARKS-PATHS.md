# Where a dcb replay gets empty marks (11-28 night): exp 0448's five claims, read against the code

This is a code reading only; nothing was run for it. I read the live tree's unit `src/libs/bc5LleAgc.cpp` (md5
`b479b513`, KytyPlus f266548 + series 0001-0003; line numbers below are its own) and priv113's copy (md5 `9f7ec3c3`).
The claims are exp 0448's, relayed by the top session.

| # | Claim | Live tree | priv113 |
|---|---|---|---|
| 1 | Refused and timed-out submissions end the game with a record | **confirmed.** A refused submission ends at 15843: `d432::refused_ends()` is `BC5_LEAN_OR(true, word_on(...))`, and `word_on` is on unless the word is "0" (2031-2034); no run sets it. A fence timeout goes to `recover_after_timeout`, whose fault path calls `fr412_record_and_exit` (11389-11390) | same code: the refused check at 22550 |
| 2 | A fence that fails without a timeout takes no fault path, and the next replay runs with empty marks | **confirmed.** The completion thread sets `failed = true` for any `!r.ok` (14289-14290). Only `r.timed_out` goes to the recovery (14300). The next post gets `failed` (14311), and the replay's lambda sets `t_gpu_done = {}` (7223-7224). The journal line "replayed in full after a failed submission" is the only trace | **confirmed.** `failed = true` at 20507 lies outside every `#ifndef BC5_LEAN` (20430-20435, 20514-20521, 20531-20542), so it holds in the lean build too |
| 3 | `failed` covers only the first replay after a failed job | **confirmed.** `failed = false` after each post (14323). A chain posts one replay per held buffer (7220-7229, one `post()` each). So the later buffers of a failed chain are replayed with the chain's marks, as if the GPU had run their marked packets, and those packets' writes happen nowhere | **confirmed** (20558; the same chain code at 10935-10953) |
| 4 | Marks are lost when the chain slot's guard posts the held replays | **confirmed by reading.** At the end of `Direct::submit`, `~ChainInSubmit` (7509-7520) moves `t_gpu_done` into `s.marks`. If the chain is empty, it calls `chain_post_soft_locked`. With an earlier replay still held in `s.soft`, that call posts it with a copy of the marks and clears `s.marks` (7228). The caller then pushes the current buffer's replay (16217, `chain_soft_push`) and, with the chain empty, posts it with the now empty marks. The GPU ran that buffer, and the CPU then re-runs every packet behind it. With `s.soft` empty, the guard returns before clearing (7218), so the marks survive | same code (10935-10953, 11228-11246) |
| 5 | Early returns before the device leave no marks and no line | **confirmed:** `g_stage == Stage::Off \|\| !g_dev \|\| ib == nullptr \|\| num_dwords == 0` at 10974 (submit), 14809 (submit_one) and 14836 (submit_now), with no journal line | not read line by line |

## What follows

- **Two populations of empty-mark dcb replays on the live builds:**
  - buffers the GPU never ran: claims 2 and 5;
  - buffers the GPU ran whose marks the slot guard dropped: claim 4.
  The census in the second title's priv113 normal run (23-31 per 10 s; "3 found 0" for its timestamps) does not separate
  them. A third hole, claim 3, gives later buffers of a failed chain marks they should not have.
- **Withdrawn bake 0439t:**
  - On population 2 the rule's skip would have been right: the GPU ran those buffers.
  - On population 1 it removes the buffer's only execution.
  - The positive flag belongs exactly at claim 4's spot. Its fix at the source is to clear only the marks of the replays
    being posted, or to push the current buffer's replay before the guard posts.
- **The seventh candidate for the black screen** (priv113 lean, test shortcut, `BC5_0439_REPLAY_HOST_ONLY=1`):
  - A fence that returns an error without a timeout (claim 2) leaves no record and no kernel line. The lean build
    keeps no journal line of it. Its replay runs with empty marks, the rule skips every wait and guest write, and the EOP
    event fires with its label never written.
  - The black-screen play of 11-27 20:36 (`runs/fix-1127-2036`) left only its start lines: the boot ended at 21:08:55
    with the unit still running, and no amdgpu fault line after the start. That fits, and proves nothing.

## priv115's census (exp 0448's discriminator ii), with the positive flag

- Counters at each dcb replay's start:
  - empty marks after a failed job (claim 2);
  - empty marks although this buffer's own submit ended ok or pending (claim 4);
  - an early return before the device (claim 5);
  - a replay with chain marks behind a failed job (claim 3).
  Each is a counter plus a sampled journal line, in the normal build only.
- **The flag `gpu_ran`:** set where claim 4's guard drops the marks of a buffer whose own submit ended ok or pending. It
  is never set from empty marks.
- **The fix of claim 4 itself:** keep the marks of the buffer just submitted. This is a candidate behind its own switch,
  by the fixes-first rule, with the census showing that the second population goes to zero.
