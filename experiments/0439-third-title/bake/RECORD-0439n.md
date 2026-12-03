# Bake 0439n: the check record (x439nb, 11-28 00:22-04:28, boot 470a1351, stock; no swap made)

The chain is `nbchain439.sh`: onoff on the shared binaries, then the verdict, the prep, the build and accept. It ran in
one box-side unit with 0 GPU kernel lines and every run ending with exit 0. No new fault record appeared
(`captures/faults`: none newer than the series' first file).

- **Shared builds:** lean `17cfa2a2`, normal `36e5233f`.
- **0439n build** (`d2/priv439n`, live tree + `mknb439.py`, no `--soft` rows): normal `e2649890`, lean `b423de22`, archive
  `2771e195`. Words: lean 523 -> 524 and normal 661 -> 662 (+`BC5_0439_PIECE_WAITS`, none lost). The shared state was
  unchanged after the build.
- **Prep:** `switch_defaults.hpp` 0a56895c -> e573c907 (+10 -120), `settingsOverlay.cpp` b7757f72 -> 1949caf5 (+8 -9),
  backend `direct.cpp` d2c84495 -> bfa1f2d1 (+10). The id grep found none in the build's inputs.
- **Window:** lean figures are MangoHud's frames: 40-170 s for the first and third titles, 260-460 s for the second.
- **The second title:** NAS package, warm cache copy, slot 4, RT on as its save copy has it, the 60-fps mode.
- **The third title:** run from the mode saves `fn439-mode-p/q/r` (Performance, Quality, Ray Tracing).

## Verdict: not ready to swap

The third title now runs from the plain shortcut's path in all three modes, clean. But the two universal rows that make
that possible cost the first title about 4.3 GiB of GTT: free memory sat under 500 MiB for ~145 s of each run, at the
memory wall. The second title loses about 2 flips/s with them. By the rule of 11-22, that cost has to be explained and
removed before the swap; the rows are not to be dropped or made per title.

## Onoff part a: the words `BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_0439_PASS_CONTEXT_CONTROL=1` on the shared builds

The first title (installed image, the scripted route, 200 s) with the black box (`raw/nb-bb1/blackbox.txt`, one sample a second):

| Run | Build, words | flips/s | free memory: mean / s under 500 MiB / min | GTT max | emulator RSS max |
|---|---|---|---|---|---|
| SL1 | shared lean, off | 51.61 | 3993 MiB / 0 s / 2681 MiB | 9032 MiB | 6116 MiB |
| SW2 | shared lean, on | 56.91 | 1463 MiB / 148 s / 153 MiB | 12990 MiB | 908 MiB |
| SW3 | shared lean, on | 59.01 | 1735 MiB / 145 s / 135 MiB | 12996 MiB | 985 MiB |
| SL4 | shared lean, off | 58.52 | 4533 MiB / 0 s / 2778 MiB | 8660 MiB | 6201 MiB |
| NW5 | shared normal, on | - | 1630 MiB / 132 s / 144 MiB | 12990 MiB | 984 MiB |
| SN6 | shared normal, off | - | 4853 MiB / 0 s / 2522 MiB | 8629 MiB | 6710 MiB |

- **Reading:** with the words, about 4.3 GiB moves from the emulator's own memory (RSS 6.1 -> 0.9-1.0 GiB) into GTT
  (8.6-9.0 -> 13.0 GiB). That fits `EAGER_GPU_WRITE` importing the first title's GPU-writable direct views whole.
- **Not separated:** the two words ran together, so how much of the cost is each word's is not measured.
  `PASS_CONTEXT_CONTROL` imports nothing, so the memory is very likely `EAGER_GPU_WRITE`'s.
- **Further signs:** the black box wrote fewer samples in the on runs (165-167 against 190-207), and PSI memory "some"
  reached 7-11 %.

The second title (one warming run, then 480 s each):

| Run | Build, words | flips/s | median ms | over 50 ms |
|---|---|---|---|---|
| SL1 (warming) | shared lean, off | 32.29 | 33.19 | 570 |
| SL2 | shared lean, off | 31.25 | 33.25 | 560 |
| SW3 | shared lean, on | 29.33 | 33.20 | 565 |
| SW4 | shared lean, on | 30.51 | 33.12 | 512 |
| SL5 | shared lean, off | 32.46 | 33.24 | 543 |
| NW6 | shared normal, on | 28.99 | 33.34 | 169 |

- **Reading:** 31.25 and 32.46 off against 29.33 and 30.51 on. The off run after the on pair is the highest, so this is
  not drift. The second title loses about 1.9 flips/s with the words.

## Onoff part b: the three exp 0442 words (verdict file `raw/nb-verdict.txt`)

Every run ended with exit 0, no fault record and no GPU line.

| Title | Runs | flips/s (lean) |
|---|---|---|
| first, each =1 | AMM_PRT, SHADOW_LABELS, GPU_CHECK_PRODUCT | 58.59, 58.64, 57.97 |
| third (Performance, the kit's stock words), each =1 | the same | 24.14, 24.88, 25.26 |
| second, each =0 (lean) | the same | 33.38, 29.01, 29.48 |
| second, all three =0 | lean, then normal | 30.71 (lean), 31.37 (normal 36e5233f) |

- **Verdict:** all three words are off for every title. Their rows go, with no kSoft row, as the build already has it.

## Accept: 0439n on the plain shortcut's path (no extra words)

| Title, mode | lean b423de22 flips/s (median ms) | normal e2649890 |
|---|---|---|
| third, Performance | 24.73 (33.39), 24.80 (33.38) | exit 0 |
| third, Quality | 19.01 (66.57), 18.79 (66.57) | exit 0 |
| third, Ray Tracing | 18.28 (66.62), 18.59 (66.61) | exit 0 |
| first (route) | 57.28, 54.58 | - |
| second (slot 4) | 29.73, 29.91 | - |

- **The third title:** it starts and plays from the plain path with only its own words in the build.
  - The game's own `fakelib/` is found by the emulator itself: the log lines read "libSceAgc: the game's own copy at
    <game>/fakelib/...", and the same for AgcDriver and Psml.
  - `bc5-run.env`'s pack word still points every title at the first title's `fakelib/`; see the launcher proposal,
    item 3.
  - 10 screen shots are in `~/bc5-data/priv/shots-439/nb-1128-0239` (private); not yet looked at.
- **Against the like-for-like figures:** Performance 24.7-24.8 here against 25.9-26.4 for the shared builds with the
  kit's words (11-27 evening).
  - That is about 1.2 flips/s lower. It is the same build with fewer words, so the kit's stock words still change
    something there.
  - TODO(verify): which word.

## PIECE_WAITS on the 0439n build (SW = `BC5_0439_PIECE_WAITS=0`, SL = the default on)

| Title | SW (off) | SL (on) | normal |
|---|---|---|---|
| first | 57.73, 54.67 | 52.69, 55.16 | SN5 (on): exit 0 |
| second | 29.57, 28.95 | 30.73, 33.91 | not run: `zs114.sh` has no SN arm (my error in `cknb439.sh`) |
| third, Performance | 25.74 (one run, off) | - | - |

- **Reading:** no difference measured on the first title (the runs overlap). The second title is noisy, with the on
  runs higher. The third title with it off gives 25.74, within the accept runs' spread.
- **Long single frames:** SL2 had 5165 ms and SW4 7167 ms (first title). Where in the run they fall is not read yet.

## What follows (not done)

1. **Separate the two words' memory on the first title:** `EAGER_GPU_WRITE` alone and `PASS_CONTEXT_CONTROL` alone,
   lean, with the black box.
   - Then, for the rule itself: which of the first title's GPU-writable views the GPU actually binds. "Import whole
     what the title maps GPU-writable" is too wide for the first title.
   - A narrower run-time rule is needed, for example: import a view whole only when the GPU first binds it.
2. **The second title's ~1.9 flips/s:** the same separation.
3. **`cknb439.sh`:** the second title's normal arm must be `NW` with `ZS_SL_SRC`/`ZS_SN_SRC` pointing at the build (fix).
4. **The fakelib pack word in `bc5-run.env`:** his decision, as in the launcher proposal.
