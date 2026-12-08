# 0453 runs

Box boot 93f57211 (2026-12-07 22:06), ten-ring module (compute_pin 1), kernel 7.3.5-ogc3.1. Shared state before and
after: kit u1 (patch 9c696ac7, unit 3996bf6c, normal aa32fc93, lean 94d0f4d0, archive 26d34fd0).

## Build (2026-12-07 23:47-23:54)

Exp 0449's patchers, re-used as written (their anchors decided: `MCA_ANCHORS_ONLY=1`, since the export `direct.cpp`
8b628407 is not the md5 the kit was pinned to), plus `mk453.py` (a6). Cuts `1 3 4 7 p2 p5 a6`.

- **p8 left out:** its patcher refuses unit 3996bf6c (`submit_split` now sets `start = i` at three places, the patcher
  asserts two). p8's guard history (tsp439, exp 0449) makes a blind re-anchor unsafe: it needs a re-anchoring of its
  own on kit u1.
- Unit 3996bf6c → 28fada53; backend `direct.cpp` 8b628407 → 404aee65, `full_state.cpp` c49ae21f → 7aa7ea31,
  `indirect_check.cpp` f07ba4bf → 4f956308; new headers mca.hpp, mca2_p2.hpp, mca2_p5.hpp.
- Private build: normal d5e7ed6b, lean 70ce0038, archive 0e2223db; 0 errors, 0 warnings. Backend tests PASS three ways
  (no word / words / words + compare).
- The chain's fixed file list predates kit u1: a first build lost twelve u1 words. The eleven units u1 changed
  (eventFlag, eventQueue, semaphore, libAudio, libKernel, libNet, libNpCommerceDialog, libPad, libSysmodule, libs,
  network) are now compiled too (`U453` in `mcachain453.sh`); no word lost after that.
- Deviation from the plan: in this test form the compare word `BC5_MCA_CHECK` is readable in lean too (exp 0449's
  kit puts every word in both builds); the lean arms run with it unset. The after-acceptance form has no word.
- The kits' stand-alone dry runs fail on this tree (their stand-in lacks `xq448_wait_ahead`); reported by the chain,
  not a stop: the whole build compiled clean.
- Disk: 79 GiB = 84 GB free at the start. The chain's own check is 80 GiB, so it ran with `MCA_NOFLOOR=1` and
  `start453.sh` checks the rule (80 GB). Freed 1.3 GB first: exp 0449's private build on bake 0448f
  (`mca/d/privmca-test`, rebuildable).

## Runs

Settings file `run453.env` (f58fa490) = `bc5-run.env` + `BC5_DIRECT_FLAT_APERTURE=0`, `BC5_DIRECT_FLAT_APERTURE_PIECES=0`.
Third title from its installed folder, 180 s, no keys (the chain's route), graphics mode as its save (Ray Tracing).

| step | build | words | result | lean flips/s | lowest MemAvailable MiB | GPU lines |
|---|---|---|---|---|---|---|
| t3-cmp | normal | all cuts + `BC5_MCA_CHECK=1` | clean, presented to 179 of 179 s | — | 2789 | 0 |
| t3-off1 | lean | none | clean | 29.15 | 2746 | 0 |
| t3-on1 | lean | all cuts | clean | 28.68 | 2784 | 0 |
| t3-off2 | lean | none | **GPU fault at 181.3 s** (after the 180-s stop; SIGKILL needed) | 29.48 (MangoHud: p99 50.16 ms) | 2842 | 0 → 4 |

**Compare run (t3-cmp), byte identity:** mca1 `DIFFERENCES 0` over 45,056 jobs (image 0, executed 0, checked 0,
re-point 0, draw 0, prefix 0; one copy taken 45,056 times, no fallback); p2 `DIFFERENCES 0` over 4,096 light buffers
(4,095 compared); p5 `DIFFERENCES 0` over 64 passes and 182 hole walks. a6 has no compare: the same code pushes the
same handles into a kept vector.

**The fault (t3-off2, every cut off):** `comp_1.2.0` timed out at 00:09:38, its reset succeeded, no page fault, no
GFX timeout; the record `faults/20261208-000930` says a submission timed out after 2 s with no fault address. It
came 1.3 s after the runner's 180-s stop, in the arm with every cut off (the old code paths). Nearest known classes:
F952 (compute-only ring timeout, resets succeed) and the exit faults of F950. With the flat-aperture rewrite off
(condition (a)), which the shared builds have not run before. Not analysed further here; handed to the top.

Per the rule (a GPU line ends every run on this boot): the series stopped there. Not run: t3's second pair's on arm,
the first and second titles. The off/on reading of the third title from one full pair: 29.15 vs 28.68 (−1.6 %), with the
off runs themselves 29.15 and 29.48 apart: no conclusion from one pair.

**The top's reading (2026-12-08):** a teardown fault of the existing code, F950's exit-fault class (a compute ring,
after the runner's SIGKILL at the stop), see also F952. Not analysed here. The third title's series ends at it (first
failure). How each third-title run ended: t3-cmp, t3-off1, t3-on1 exit 0 at the stop; t3-off2 SIGKILL, then the fault.

## After the reboot (boot of 2026-12-08 00:11, clean kernel log; the same private build, no rebuild)

First title from its image, 200 s normal / 130 s MangoHud window lean; second title from its package, keys at 70 s,
RT on (its save), 478 s normal.

| step | build | words | how it ended | lean flips/s | p99 ms | lowest MemAvailable MiB | GPU lines |
|---|---|---|---|---|---|---|---|
| t1-cmp | normal | all cuts + compare | exit 0, presented 200 of 200 s | — | — | 188 | 0 |
| t1-off1 | lean | none | exit 0 | 56.49 | 28.60 | 177 | 0 |
| t1-on1 | lean | all cuts | exit 0 | 56.20 | 29.03 | 186 | 0 |
| t1-off2 | lean | none | exit 0 | 54.48 | 29.38 | 165 | 0 |
| t1-on2 | lean | all cuts | exit 0 | 57.86 | 42.66 | 200 | 0 |
| t2-cmp | normal | all cuts + compare | exit 0, presented 479 of 478 s (32.17 flips/s, diagnosis) | — | — | 1765 | 0 |
| t2-off1 | lean | none | **GPU fault 5.4 s after the start**, exit 86 | — | — | — | 0 → 4 |

**Byte identity:**
- first title: mca1 `DIFFERENCES 0` over 40,960 jobs; p2 saw one probe; p5 one pass, both `DIFFERENCES 0`;
- second title: mca1 `DIFFERENCES 0` over 274,432 jobs; p2 `DIFFERENCES 0` over 118,784 light buffers (651 answered "unmapped", their page lists compared); p5 `DIFFERENCES 0` over 64 passes, 564 hole walks.

**First title, lean A/B:**
- flips/s: off mean 55.49 (54.48, 56.49), on mean 57.03 (56.20, 57.86), +2.8 %; the off runs alone differ by 2.01 (3.6 %), so no gain or loss is shown;
- p99: off 28.60 and 29.38 ms, on 29.03 and 42.66 ms (the 42.66 is one run's tail, not explained; two runs per arm cannot separate it from noise);
- memory: at the wall in both arms (MemAvailable 165-200 MiB).

**The second fault (t2-off1, every cut off):**
- `comp_1.1.0` timed out at 00:41:12, then `gfx_0.0.0` at 00:41:22; no page fault;
- record `faults/20261208-004103`: 5.4 s after the start, 73 buffers pinned;
- the run started about 10 s after t2-cmp ended;
- an early start-up hang in the old code paths, not yet classed; not analysed here.

The series stopped at it (a GPU line). Not run: the second title's four lean runs.

**The top's reading of both faults (2026-12-08):** faults of the old code, not of the cuts or the flat-aperture words
(exp 0452 ran the second title with the rewrite off several times that day, clean; with the ten-ring module the
rewrite off is the faithful setting). t3: teardown after a SIGKILL, F950 class. t2: a start-up hang 10 s after the
previous run ended. Classing them is the top's.

## Second title's lean pairs (boot of 2026-12-08 00:43; a new short series)

Reason written before it (the top's GO): the bake needs a no-regression check on the second title, and both earlier
faults were in unchanged code. Steps one at a time through `seq453.sh` with 70 s of idle between runs.

| step | build | words | how it ended | lean flips/s | p99 ms | lowest MemAvailable MiB | GPU lines |
|---|---|---|---|---|---|---|---|
| t2-off1 | lean | none | presented to the 480-s SIGTERM, then **GPU fault at 480.5 s**, exit 86 | 33.25 | 116.66 | 1089 | 0 → 2 |

The fault: `gfx_0.0.0` timed out at 00:54:21 (signaled 193648, emitted 193651), no page fault; record
`faults/20261208-005409`, 480.49 s after the start, 0.5 s after the SIGTERM, 122 buffers (11,868 MiB) pinned. Every
cut off. The second title's exit fault (F950's class), as in its earlier records. Stopped there; t2-on1, t2-off2,
t2-on2 not run. The second title has no lean A/B in this experiment.

The top's ruling (2026-12-08 00:56): t2-off1 counts as a measurement (it presented to the stop; the fault came after
the SIGTERM); the exit fault is recorded per run as F950 class and fixed elsewhere; one run per boot, the runner's
stop unchanged so both arms end the same way.

| step | boot | words | how it ended | lean flips/s | p99 ms | lowest MemAvailable MiB | GPU lines |
|---|---|---|---|---|---|---|---|
| t2-on1 | 00:56 | all cuts | SIGTERM at 480 s, exit 0 | 31.69 | 116.93 | 1015 | 0 |

`start453.sh` takes `E453_MIN_GB=60` for run-only steps (the rule while a title runs); 80 stays for a build. Free disk
went from 84 to 75 GB over the series (the second title's package cache), left as it is.
| t2-off2 | 01:08 | none | SIGTERM at 480 s, exit 0 | 32.16 | 116.67 | 1019 | 0 |
| t2-on2 | 01:19 | all cuts | SIGTERM at 480 s, exit 0 | 32.48 | 116.64 | 958 | 0 |

## Final table (lean, MangoHud; off = the private lean with every word off, on = cuts 1 3 4 7 p2 p5 a6)

Acceptance rule (the top's): the cuts pass on a title if "on" is not lower than "off" by more than the two off runs
differ from each other.

| title (mode) | off flips/s | on flips/s | off mean / on mean | off-off spread | p99 ms off / on | MemAvailable min MiB off / on | GPU lines | byte identity (compare run) | verdict |
|---|---|---|---|---|---|---|---|---|---|
| first (its default mode) | 56.49, 54.48 | 56.20, 57.86 | 55.49 / 57.03 (+2.8 %) | 2.01 | 28.60, 29.38 / 29.03, 42.66 | 177, 165 / 186, 200 | 0 | `DIFFERENCES 0` (40,960 jobs) | **accepted** |
| second (RT on) | 33.25, 32.16 | 31.69, 32.48 | 32.71 / 32.09 (−1.9 %) | 1.09 | 116.66, 116.67 / 116.93, 116.64 | 1089, 1019 / 1015, 958 | 2 in off1 (exit fault after the SIGTERM, F950 class) | `DIFFERENCES 0` (274,432 jobs; p2 118,784 buffers) | **accepted** (off − on 0.62 < 1.09) |
| third (Ray Tracing save) | 29.15, 29.48 | 28.68 | 29.32 / 28.68 (−2.2 %) | 0.33 | 50.17, 50.16 / 50.18 | 2746, 2842 / 2784 | 4 in off2 (teardown after SIGKILL, F950 class) | `DIFFERENCES 0` (45,056 jobs) | not settled from this pair (one on run, 0.64 below, spread 0.33); **accepted** after three against three (below) |

The third title's series ended at its first failure (t3-off2), so it has one "on" run. Exp 0449 measured the same
cuts (with p8) on the third title at +0.8 to +1.1 % lean on bake 0448f; one run here cannot overturn or confirm that.
A second third-title pair, one run per boot like the second title's, would settle it.

## Third title settled (one run per boot, each started 60 s or more after the boot; the top's GO 2026-12-08 01:31)

| step | boot | words | how it ended | lean flips/s | p99 ms | lowest MemAvailable MiB | GPU lines |
|---|---|---|---|---|---|---|---|
| t3-on2 | 01:31 | all cuts | exit 0 at the stop | 29.02 | 50.19 | 2820 | 0 |
| t3-off3 | 01:38 | none | exit 0 at the stop | 28.69 | 50.19 | 2745 | 0 |
| t3-on3 | 01:38 (60 s after t3-off3) | all cuts | exit 0 at the stop | 29.37 | 50.12 | 2773 | 0 |

**Third title, final (three against three):** off 29.15, 29.48, 28.69 (mean 29.11, spread 0.79); on 28.68, 29.02,
29.37 (mean 29.02, −0.3 %). On is 0.08 under off, inside the 0.79 spread: **accepted.** p99 off 50.17, 50.16, 50.19 /
on 50.18, 50.19, 50.12 ms; MemAvailable min off 2746, 2842, 2745 / on 2784, 2820, 2773 MiB. This replaces the
"not settled" row of the final table above.

## The bake (2026-12-08, the top's order: cuts on by default, words out, plus mb451)

Final form, built by `mcachain453.sh` with `MCA_FORM=final`. The cuts 1 3 4 7 p2 p5 a6 go in without words. Cut a6
uses `mk453.py --final`. mb451 is exp 0451's `mkmb451s.py` of commit 07cadfbb, applied to the unit last
(`E453_MB451=1`). The settings file is the shared `bc5-run.env` with no extra word (`E453_PLAIN=1`).
- **Pins.** Unit 3996bf6c -> 81e2e825. Export: direct.cpp 8b628407 -> 6b43109a, full_state.cpp c49ae21f -> 1eea23e5,
  indirect_check.cpp f07ba4bf -> 5fd0ce58. New headers: mca2_p2.hpp, mca2_p5.hpp.
- **Binaries.** Normal 32024220, lean b0c8428e, archive b2fc1766. The backend tests passed.
- **Word counts.** Normal 812 before and 812 after, lean 617 before and 617 after. Nothing was gained or lost,
  because the kit words were never in the shared builds.
- **Disk.** The build ran at 68 GB free, with the top's yes; the NAS package cache holds the gap.
- **The module** reads `bc5_sh_mem_bases` = 0x80007000 (the console's apertures).

| run | boot | how it ended | lean flips/s | MemAvailable min MiB | GPU lines |
|---|---|---|---|---|---|
| t1-n (lean, then normal) | d25ce854, 01:38 (the boot of t3-off3 and t3-on3; started 02:03) | both to their end; normal presented to t=200 s of 199 | 58.72 | 185 | 0 |
| t2-l | 02:12 (60 s after boot) | exit 0 at the stop (02:21:40), presenting to the end | 33.41 | 889 | 0 |

- **mb451 in the t1 normal run's log:** "bc5_sh_mem_bases 0x80007000: the console's apertures, the flat-aperture rewrite
  is off (the programs run unchanged)". The line is compiled out of lean.
- **My mistake.** I started the build with an empty step list, and the chain ran its default steps
  (t1-n t2-n t3-n). The first title ran lean and then normal on one boot, without my BOX-LOCK line (the runner's own
  line held the lock). I stopped the chain 1 s after t2-n's step line (02:11:04), before any runner or emulator
  started. From then on every start names its step (t2-l, t3-l: lean only).
| t3-l | 02:23 (60 s after boot) | **GPU lines (4 kernel lines)**: the 180-s stop needed SIGKILL. comp_1.2.0 timeout, then gfx_0.0.0 timeout (thread `bc5-pl-exit`), both rings reset; fault record 20261208-022740 at 181.2 s, exit 86 | 28.48 | 2784 | 4 |

- **t3-l is not clean, so there was no swap.** The fault came at the teardown after the stop, as with t3-off2 of the
  series: comp_1.2.0 after the kill, the F950 exit-fault class. This time it was the baked build, and gfx followed.
  The shared builds are unchanged (kit u1). The class is the top's to read.
- **Swap kit ready, not run:** `swap453.sh` / `undo453.sh` are exp 0449's `swapmca.sh` / `undomca.sh` (a4ff390a /
  ba94d26c), plus a6 (`mk453.py --final`) and mb451 in how they remake the sources. The bake dir is
  `~/bc5-work/bake453`, and the old binaries are kept as `*.before-0453`.

### The swap (2026-12-08 02:30, the top's order on the clean plays)

The top's reason: the exit fault after a kill is the F950 class that also hit the old code tonight (t3-off2, t2-off1).
So the bake does not cause it, and the old shared builds carry it too. The play was clean to the stop on all three
titles.

`swap453.sh swap`, boot 02:29. The check remade the sources from the live files and read every candidate pin. Then
it kept the old files, copied the new ones in, read every pin back, and passed the shortcut check: play-any.sh's dry
mode, lean and normal, for the first title's image, the second title's package and the third title's folder (6 calls).

| | old (kept) | new |
|---|---|---|
| tree diff | 9c696ac7 | 19ebcff4 |
| unit `bc5LleAgc.cpp` | 3996bf6c | 81e2e825 |
| export direct.cpp / full_state.cpp / indirect_check.cpp / indirect_check.hpp | 8b628407 / c49ae21f / f07ba4bf / 389f6add | 6b43109a / 1eea23e5 / 5fd0ce58 / 3560dcdf |
| new tree headers | — | mca2_p2.hpp fb422035, mca2_p5.hpp 9d7f2202 |
| normal `kytyplus-build/src/kyty_emulator` | aa32fc93 (`kyty_emulator.before-0453`) | 32024220 |
| lean `kytyplus-build-lean/src/kyty_emulator` | 94d0f4d0 (`kyty_emulator.before-0453`) | b0c8428e |
| archive `backend-ubuntu/libbc5_backend.a` | 26d34fd0 (`libbc5_backend.a.before-0453`) | b2fc1766 |

- **Where the old ones are.** The old binaries sit beside the new ones as `*.before-0453` (before-0453.md5). The old
  sources are in `~/bc5-work/bake453/orig` (orig.md5).
- **Undo:** `bash ~/bc5-work/exp0453/bake453-kit/undo453.sh`.
- **The shortcuts.** Both shortcuts run `play-any.sh`, then `play-title.sh`, which take `kytyplus-build/src/kyty_emulator`
  and `kytyplus-build-lean/src/kyty_emulator`. Those now read 32024220 and b0c8428e (read after the swap).

### Open bug: the exit fault (F950 class), tonight's four cases

Not fixed in this experiment (the top's order).

| case | build | how the process ended | when | rings | thread named by the kernel |
|---|---|---|---|---|---|
| t3-off2 (00:09) | test build, cuts off | the 180-s stop's SIGTERM did not end it; **SIGKILL** | 181.3 s | comp_1.2.0, then gfx_0.0.0 (2 s later) | `bc5-pl-exit` |
| t2-off1, start (00:41) | test build, cuts off | not at a stop: a start-up hang; the fault record ended it (exit 86) | 5.4 s | comp_1.1.0, then gfx_0.0.0 (10 s later) | `bc5-chainwd` |
| t2-off1, stop (00:54) | test build, cuts off | **SIGTERM** ended it at the 480-s stop; the fault came after it (exit 86) | 480.5 s | gfx_0.0.0 | `bc5-pl-exit` |
| t3-l (02:27) | bake build | the 180-s stop's SIGTERM did not end it; **SIGKILL** | 181.2 s | comp_1.2.0, then gfx_0.0.0 (3 s later) | `bc5-pl-exit` |

- **Three of the four are at the exit**, all with thread `bc5-pl-exit`: two after a SIGKILL and one after a SIGTERM.
- **The start-up case is a different shape** (thread `bc5-chainwd`, 5.4 s after the start). It is listed here as the
  top asked, but it is not an exit fault.
- **Records** under the faults captures: 20261208-000930, 20261208-004103, 20261208-005409, 20261208-022740.
