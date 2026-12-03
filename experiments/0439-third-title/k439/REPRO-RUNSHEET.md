# Run sheet: the black screen at the touchpad scene switch (third title, 11-27 20:36)

This is for the reproduction with the maintainer, the first box day after his return. Stock first, then the ten-ring
module only if stock does not reproduce. One page.

## What we know (11-27 20:36 play, priv113 lean 1fcd9d27, test shortcut, ten-ring module)

- **The trigger:** Performance mode; he pressed the touchpad to switch the memory scene; the screen went black.
- **The run left only its start lines** (`runs/fix-1127-2036/meta.txt`). The boot ended at 21:08:55 with the game's unit still
  running and no amdgpu fault line after the start. The black box did not exist yet.
- **His answer of 11-28: no mouse cursor after it, and moving the mouse did nothing.**
  - So the emulator had not ended to the bare compositor: KWin would have drawn its cursor. Candidate 2 is out.
  - Left are two classes, and the facts below separate them:
    - **A: a live fullscreen window showing black, the cursor hidden as in play.** Candidates 3, 4 and 7. Candidate 7 is the
      replay rule's skipped CPU work: a fence that fails without a timeout, its replay with empty marks skipped whole, and an
      EOP event whose label is never written (`bake/EMPTY-MARKS-PATHS.md`).
    - **B: a frozen display** (the compositor or the kernel stuck). Candidates 1, 5 and 6, and the kernel-side readings.

## The runs

| # | Build | Module | Input file | Save | Length |
|---|---|---|---|---|---|
| 1 | priv113 lean 1fcd9d27 with the test shortcut's words | stock | `repro-touch-a.cmd` (touchpad 150 ms at 60, 90, 120, 150 s) | `fn439-live-1127-2123` (copied per run) | 240 s |
| 2 | the same | stock | `repro-touch-b.cmd` (the same times, held 600 ms) | the same | 240 s |
| 3 | the same | ten-ring (pin) | `repro-touch-a.cmd` | the same | 240 s |

- **The fallback:** the input file has no touch-position command (KYTY_BC5_INPUT_CMD: `press`, `hold`, `release`,
  `stick`, `trigger`, `wait`). So run 2 varies the press length instead. If neither triggers it, the maintainer presses
  the touchpad by hand at the scene.
- **Each run:** its own working directory, the save copied (LESSONS R83), the black box beside it (bb439.sh), a GPU line
  stopping the series (R55), and stock before the pinned module.

## Shots around each press

`spectacle -b -n -a` into `~/bc5-data/priv/shots-439/repro-<run>/`:
- every 2 s from 5 s before each press to 15 s after it, that is 58-75, 88-105, 118-135 and 148-165 s;
- plus one every 10 s otherwise.
A shot that keeps changing over the black screen means the compositor is alive; identical shots mean nothing changes.

## The three facts to read at a black screen (in this order, from the black box and /proc, over ssh, without touching the box)

1. **Is the black box still ticking?** Its last line in `blackbox.txt` should be within 2 s of now.
   - No: the system is stuck (class B, kernel side).
   - Yes: the system lives; go on to fact 2.
2. **Is the emulator alive, and what is it doing?** Read `emu_rss_kB` and `emu_threads` in the black box, plus a 5-s
   sample of each thread's CPU and its kernel wait channel (the /proc sampler of 11-28).
   - **Process alive, game-main using CPU, RSS changing:** a live window drawing black. Class A: the title or the host
     waiting on something it never gets (candidate 7's label), or drawing black. Then check fact 3 and the GPU.
   - **Process alive, all threads asleep in futex waits:** a deadlock in the host. Class A.
   - **Process gone:** the emulator ended. With no cursor that cannot have been the bare compositor, so look for KWin
     stuck (class B, candidate 1).
3. **What does the kernel say?** `kernel-follow.txt`, fsynced per line.
   - An amdgpu fault or ring line: the GPU path (R55, the record).
   - Nothing at all, with the GPU busy (`gpu_busy`, sclk in the black box) or idle: the GPU idle points at the host
     waiting; the GPU busy at a GPU-side loop.

One thing to check before the run, now that his answer is in: whether the test launcher's fullscreen window hides the
cursor in play. It does as far as he saw. Then "no cursor" fits a live window, and only fact 2 decides between A and B.
