# Bake 0439t: the check record (candidate against the live shared builds, stock)

## Withdrawn (11-28 00:00, the top session's decision): no swap

**The reason:** on the shared tree a dcb replay with empty marks is a buffer the GPU never took. Marks are recorded only
when a submission succeeded or is pending; they stay empty after an early return, a failed submission, a refused one or
a timed-out one. The rule (`mkbake439.py`, patch 0004) read empty marks as "the GPU ran it". On exactly those buffers it
then drops every wait and guest write, which removes the buffer's only execution: its end-of-pipe event fires, and the
data it announces is never written. The reading is in `SECOND-TITLE-RULE-NOTE.md`.

**The second title showed it** (NAS package on a warm cache, 480 s, slot 4, RT on as the save copy has it, the 60-fps
mode; MangoHud 260-460 s; order C S S C; boot 470a1351):

| Run | Build | flips/s | median ms | p95 | p99 | max ms | over 50 ms | dropped | NAS read (fixed sampler) |
|---|---|---|---|---|---|---|---|---|---|
| PL1 | candidate lean 8ba5cb8e | 31.26 | 33.24 | 50.94 | 100.80 | 733.4 | 5 | 0.0 GB | 240 MB (from 23:26 only: 170 s of the run) |
| SL2 | shared lean 17cfa2a2 | 32.84 | 33.19 | 50.14 | 99.63 | 749.6 | 50 | 0.0 GB | 238 MB |
| SL3 | shared lean | 32.70 | 33.19 | 50.16 | 85.26 | 631.3 | 51 | 0.0 GB | 161 MB |
| PL4 | candidate lean | 32.27 | 33.21 | 50.12 | 99.68 | 2071.5 | 4 | 0.0 GB | 118 MB |

The candidate is 1.0 flips/s (3 %) lower on the mean and has a tenth of the frames over 50 ms: a pacing change, not
noise. The series' own NAS sampler wrote nothing (an awk syntax error in `nfs439.sh`, fixed in git); the column comes
from a fixed copy started beside the series at 23:26.

**What stays:** patch 0004, `replay_rule.hpp` and its test stay in this experiment directory and do not go to main's
series. The rule returns with a positive flag (set by a submit path that ran the buffer on the GPU without per-packet
marks, never inferred from empty marks) in priv115, first as a private build.

The plan is `../BAKE-PLAN.md`. The runner is `ck0439t.sh` (on the box as `ck0439t3.sh`), one series per boot. Each run
has its own working directory and its own save copy, and a GPU line stops the series (R55).

## Builds and boots

| What | md5 |
|---|---|
| shared lean / normal (live: KytyPlus f266548 + main's series 0001-0003) | `17cfa2a2` / `36e5233f` |
| candidate priv439t lean / normal / archive (live tree + patch 0004, the replay rule) | `8ba5cb8e` / `04ff16fd` / `992f7d10` |

- **Kernel:** 7.3.5-ogc3.1.fc45 on stock; `compute_pin` is absent, so the ten-ring module is not loaded.
- **Boot f4ece255** (21:25-22:13): the first title's series. Its last run (an old setting, `ZLB_LW=""`, without
  EAGER_GPU_WRITE) faulted at 3 s; R55 stopped the series, and the top rebooted the box.
- **Boot 470a1351** (from 22:13): the third title's series, x439ck3. The runner's "GPU kernel lines 4 -> 4" are this
  boot's four display init lines at 22:13:32 (`dal_irq_service_dummy_*`, `Failed to clear hpd(rx)`). The R55 grep counts 0.

## The first title (installed image, scripted route, save copy; 200 s, MangoHud 40-170 s; boot f4ece255)

| Run | Build | flips/s | median ms | over 50 ms | exit |
|---|---|---|---|---|---|
| SL1 | shared lean 17cfa2a2 | 55.68 | 16.67 | 11 | 0 |
| PL2 | candidate lean 8ba5cb8e | 57.15 | 16.67 | 15 | 0 |
| SN3 | shared normal 36e5233f | - | - | - | 0 |
| PN4 | candidate normal 04ff16fd | - | - | - | 0 |
| SL5 | shared lean | 57.87 | 16.67 | 7 | 0 |
| PL6 | candidate lean | 56.93 | 16.67 | 5 | 0 |

- **Window-close exits:** 2 of 2 clean (candidate lean, KWin closeWindow at 92 s, exit 0).
- **Result:** the two builds are equal within the spread, and the first title's 60-fps cap holds in both.

## The third title, Performance (fn439-mode-p; stock; the kit's default words; boot 470a1351)

| Run | Build | flips/s | median ms | 1 % low | exit |
|---|---|---|---|---|---|
| LUsp1 | shared lean 17cfa2a2 | 25.99 | 33.35 | 19.86 | 0 |
| LUsp2 | shared lean | 25.93 | 33.35 | 19.86 | 0 |
| LUcp1 | candidate lean 8ba5cb8e | 25.34 | 33.37 | 19.86 | 0 |
| LUcp2 | candidate lean | 26.38 | 33.35 | 19.89 | 0 |
| ckp1U | candidate normal 04ff16fd, 180 s | - | - | - | 0 stalls, 0 faults; 273 soft-CP timeouts, all in replays with marks set |

## The third title, Quality and Ray Tracing (fn439-mode-q / -r; stock; the kit's default words; boot 470a1351)

| Mode | Run | Build | flips/s | median ms | 1 % low |
|---|---|---|---|---|---|
| Quality | LUsq1 / LUsq2 | shared lean 17cfa2a2 | 18.78 / 19.04 | 66.57 / 66.57 | - |
| Quality | LUcq1 / LUcq2 | candidate lean 8ba5cb8e | 18.97 / 18.53 | 66.57 / 66.60 | - |
| Ray Tracing | LUsr1 / LUsr2 | shared lean | 18.49 / 18.38 | 66.61 / 66.61 | 14.94 / 14.94 |
| Ray Tracing | LUcr1 / LUcr2 | candidate lean | 18.23 / 18.65 | 66.61 / 66.60 | 14.93 / 14.94 |

- **Candidate normal, 180 s each:** Quality (ckq1U) 0 stalls, 0 faults, 283 soft-CP timeouts; Ray Tracing (ckr1U) 0 stalls,
  0 faults, 299 timeouts. All 855 timeouts of the three modes are in replays with marks set, and 0 are "marks empty".
- **Exits** (zx113, candidate lean, Ray Tracing, at 60 s): 2 window closes and 2 SIGTERMs, 4 of 4 clean (exit 0, no
  drain line), GPU lines 0.
- **The Ray Tracing fault class:** on priv113 normal it showed as 387 "marks empty" timeouts and then a fault at 108 s. It
  did not show on the candidate (no fault, no empty-marks timeout; but the rule is on there). Whether the shared normal
  build has that class stays open: it needs the shared normal run named below.

The second title's runs are still in x439ck3 (its warming pass: cache cap 32,013 MiB, 0 dropped lines).

## Why 26 flips/s on both shared builds, where the private pair gave 15.9 against 20.1

The two figures are the same measure. Both come from zlb439.sh with the same save copy (fn439-mode-p), on stock, with
the kit's words, using MangoHud's frames over 40-170 s of a 180-s run. The window and the load are therefore the same.
What differs is the code base:

- **The private pair:** priv111 built on shared patch `8a9ed0cf` (11-24) plus the experiment's kit.
- **This pair:** the live shared tree, with and without patch 0004.

**Reading: the shared layout makes few or no no-marks dcb replays, so the rule has little or nothing to act on there.**
The gain of 11-27 was the private kit undoing a cost that its own paths had created.

- **The private kit makes no-marks replays on stock.** The priv111 normal census (c109, zp111, stock, Performance):
  - **dcb:** 126 replays per 10 s, 63 of them with no marks. Every packet of those 63 ran again on the CPU: about 8,300
    waits, 13,700 WRITE_DATA and 9,000 RELEASEs per 10 s.
  - **Timestamps:** ts110 counted 63 of those replays per 10 s rewriting the GPU's timestamps. The GPU's 27-31 ms became
    the host clock's 6-8 ms.
  - **Speed:** with the rewrite (TS_KEEP=0) the lean build sat at the title's 15-fps step: 15.91 flips/s, median 66.63 ms.
    With TS_KEEP=1 it gave 20.11 flips/s, median 49.98 ms.
- **The shared tree shows no sign of them.**
  - Both shared-tree builds sit at the 30-fps step (median 33.35 ms). The private stock builds never reached that step,
    with or without the rule; only the pinned layout did (33.34 ms).
  - Adding the rule (the candidate) changes nothing: 25.34 / 26.38 against 25.99 / 25.93. If the shared tree had the
    private kit's 63 no-marks replays per 10 s, the rule would have moved both the CPU cost and the title's timing, as it
    did on priv111.
  - In the candidate's normal run, all 273 soft-CP timeouts were in replays with marks set, and the rule does not touch
    those. With the rule on, a no-marks replay cannot time out, so this count does not by itself say how many no-marks
    replays the shared tree makes.
- **Unproven, and the one measure that settles it:**
  - The shared builds have no census of no-marks replays. One shared normal run in Performance and one in Ray Tracing
    (`36e5233f`, 180 s each, the same words) would settle it from the journal alone: every soft-CP timeout line names
    "marks empty" or "marks set". On priv113 normal (Ray Tracing, default arm) all 387 timeouts were "marks empty".
  - The run is about 8 minutes of box time, after x439ck3. It is not run yet.
  - Which private path makes the empty-mark replays on stock is not traced either. The private kit adds queue, ring and
    record paths over an older base. Not needed for the bake.

## What the bake buys on the shared builds today

- **Measured so far:** nothing beyond the spread.
  - The first title: equal.
  - The third title in Performance: equal in speed. The candidate normal had 0 stalls and 0 faults in 180 s; its 273
    timeouts are of the class the rule leaves alone.
- **What it guards:** the class it closed on the private builds, should the shared layout ever replay a submitted dcb with
  no marks (a failed submission replays the buffer in full with empty marks, `submit_raw` and `soft_posts_end`). That
  class covers:
  - the frame labels rolled back by a late replay (the mid-run stall: 0 in 18 pinned runs with the rule, against about
    1 in 6 without);
  - the Ray Tracing page fault after 387 timed-out no-marks waits (0 timeouts and no fault in 3 runs with the rule);
  - the title's timestamps rewritten from the host clock.
- **Whether that class occurs on the shared builds at all** is for the Ray Tracing rows below and the shared normal run
  named above.
- **The 273 marks-set timeouts per 180 s** (six frame labels, compute-queue ring replays, mw113) stay open on both
  builds. They are the follow-up with priv115's census.

## Like for like: the test shortcut's build in the same harness (11-28 00:00, boot 470a1351, stock, Performance)

The same harness, window and save as the mode-p arms above (zlb439.sh stock, fn439-mode-p, MangoHud 40-170 s). priv113
lean 1fcd9d27 ran with the test shortcut's stock words: its layout words plus `BC5_0439_REPLAY_HOST_ONLY=1`.

| Run | Build | flips/s | median ms | over 50 ms | 1 % low | game-main user / system |
|---|---|---|---|---|---|---|
| LUsp1, LUsp2 | shared lean 17cfa2a2 | 25.99, 25.93 | 33.35, 33.35 | 811, 878 | 19.86, 19.86 | 90.8 / 6.9, 90.2 / 6.8 % |
| LUcp1, LUcp2 | candidate lean 8ba5cb8e | 25.34, 26.38 | 33.37, 33.35 | 893, 753 | 19.86, 19.89 | 89.1 / 7.0, 90.8 / 6.7 % |
| LUsp1131, LUsp1132 | priv113 lean 1fcd9d27 | 20.65, 20.79 | 49.99, 49.99 | 1124, 1121 | 14.98, 14.98 | 55.7 / 6.9, 55.6 / 7.1 % |

- **The private kit costs about a fifth on stock.** In the same boot, harness and words, priv113 gives 20.7 flips/s
  against the shared builds' 26.0, and the title sits on its 20-fps step (median 50 ms) instead of the 30-fps step.
- **Where the time goes:** the title's main thread is busy 56 % of the time on priv113 against 90 % on the shared builds.
  On the private build it waits for the host about a third of the time.
- **Same measure as before:** priv113 gave 21.47 in the same harness on 11-27 afternoon.
- **Render resolution:** not measurable here. The lean builds log no render size, and the shared builds have no render
  census in either flavour. sc113 (priv113 normal) read 2432x1368-2560x1440, dynamic, with the GPU's own timestamps.
  A higher frame rate here is therefore not shown to come at the same resolution.
