# Bake 0448e (candidate): the third title's picture and film fixes of the old test shortcut, for every title

Written 2026-12-01 22:10 on the laptop, from the top session's order of 22:00. **Not built, not run, not swapped.** The
kit is `kit/bake0448e/`. The patch (`kit/bake0448e/0007-bc5-bake0448e.patch`) and the backend's new `direct.cpp`
(`kit/bake0448e/be-changed/src/direct.cpp`) stay in the kit until the swap, so main's `backend/` and `series` keep
matching the shared builds (D19). The swap's commit adds `0007-bc5-bake0448e.patch` to `backend/kytyplus-patches/` and
`series`, sets `TREE-DIFF` to `f266548 3ac9d7ef` and copies the new `direct.cpp` to `backend/src/`.

## 1. What his clean shortcut actually ran (a correction to `kit/GL448-PICTURE-DIFF.md`)

His test shortcut `t3fix0439.sh` ran priv113's **LEAN** build. In priv113's finished unit (`notes/priv113-src`,
`bc5LleAgc.cpp` `9f7ec3c3`) the arm-c block (`BC5_0439_SERIAL`, lines 21241-21281) lies inside `#ifndef BC5_LEAN`
(21208-21282). So **arm c was compiled out of the build he saw clean**. The `SERIAL=c` word in his launcher did nothing
there (CHECKED with a preprocessor nesting reader). F917's arm-c record (32/58 against 0/58 bad shots) was measured on
normal builds.

The parts of that lean build that are live in lean and absent from the shared tree (CHECKED):
- `REPLAY_HOST_ONLY` (ro112): top level, live in lean.
- `TS_KEEP` (ts111/ts112): top level, on unless "0".
- `PIECE_WAITS=1`, its backend half (pw439 in `direct.cpp`). The backend is the same archive for both builds. The
  unit's PIECE_WAITS paths (f4p439 and pw439 mode 3) sit inside `#ifndef BC5_LEAN` or need mode 3.
- The film fixes vd439 and vf439.
- The EOP flip, only with `FLIP_DEFER=1`, and about 90 other private tags, not ranked here.

## 2. The parts, one word each to turn a part off

| Part | Where | Word (default) | What it does |
|---|---|---|---|
| rt448e, port of ro112 | the unit | `BC5_0439_REPLAY_HOST_ONLY` (on unless "0") | a dcb replay the soft CP runs with NO GPU marks, after a submission that did NOT fail, waits on nothing and writes no guest memory; host-address writes and the title's EOP events stay |
| rt448e, port of ts111/ts112 | the unit | `BC5_0439_TS_KEEP` (on unless "0") | such a replay never writes a DATA_SEL 3 timestamp from the host clock |
| vd439 | `libVideoDec2.cpp` | `KYTY_BC5_VD2_SIZES` (on unless "0") | the decoder's memory answers sized from the stream (exp 0439's script, unchanged) |
| vf439 | `videoDec2Decoder.cpp`, new `bc5/vf0439.hpp` | `KYTY_BC5_VD2_FILL` (on unless "0") | the decode slot written whole: padding columns and the tail neutral (exp 0439's script and header, unchanged) |
| pw448e, port of pw439 mode 1 | backend `src/direct.cpp` | `BC5_0439_PIECE_WAITS` (on unless "0") | a chained or called piece is filtered without the ROOT buffer's offset lists |

New in the port: rt448e does not touch a replay posted after a FAILED submission. That replay runs in full, as
before. priv113 keyed on empty marks alone, but the posting sites hand a failed job's replay empty marks too (exp 0448
README row A0, point 2). Skipping that replay's writes would leave its labels unwritten for ever. The three posting
sites set `SoftCp::t_replay_failed`, and `SoftCp::submit` reads and clears it. No row in `switch_defaults.hpp`: every
default is in the code. No condition names a title: the keys are the buffer kind (`dcb`), its marks, the failed flag,
the stream's sizes and a piece of a chain.

## 3. Faithful or stand-in; cost on the other titles; title conditions

- **rt448e, REPLAY_HOST_ONLY.** The rule is faithful: on the console the GPU is the only executor of a dcb. The soft-CP
  replay is BC5's own stand-in for the packets the filter takes off the GPU, and for a buffer the GPU ran it must
  redo nothing. The KEY is a stand-in: "empty marks after a submission that did not fail" stands for "the GPU ran this
  buffer and its marks were lost". The faithful fix is the marks fix (README row A0, point 4: the slot keeps the marks
  of the buffer just submitted). With it, rt448e has nothing left to do, so rt448e goes when that fix lands.
  - Risk, stated: if empty marks after a good submission ever cover packets the filter took off the GPU, their writes
    are lost. A wait on them would then stall, and it ends in the fault record, not silently.
  - Record: the pinned series with it, twelve runs, no mid-run stall (base rate 1 in 6 before). His visual verdict:
    clean. Normal build 7 → 19 frames/s; lean unchanged (21.4 / 21.1 against 21.6 flips/s).
  - Other titles: the second title had 23-31 no-marks dcb replays per 10 s on the live builds (exp 0439's census), so
    its behaviour changes too. Not measured: the chain's t2 step is the first look.
- **rt448e, TS_KEEP.** Faithful: the GPU is the only writer of its own timestamps.
  - Cost, by design: the third title reads its GPU time and sets its dynamic resolution. With the GPU's own times it
    renders 2432x1368 to 2560x1440 where the host clock held it at 1920x1080 (exp 0439 sc113). Expect fewer flips per
    second on that title: the console's behaviour, not a regression (memory note "console behaviour over fps").
  - Other titles: unknown whether they read these timestamps. The chain's lean figures against bake 0448d's (third
    25.58, first 58.88, second 33.04) show it.
- **vd439.** Faithful in form. The frame size, rounded, plus a fixed tail is the rule shadPS4 implements for the
  console's answer (cited in the script). The 1 MiB host areas are our decoder's need, smaller than before.
  TODO(verify): the console's values. No frame cost. Expected to bring back the third title's opening films (2 slots
  where it needs 4 → the decoder never created).
- **vf439.** Makes a decode slot fully defined: neutral padding and tail. What the console's decoder writes there is
  TODO(verify); the slot's bytes were otherwise left over from earlier use. One memset per picture.
- **pw448e.** A faithful bug fix: offsets into the root buffer do not address a piece. Its effect on what reaches the
  GPU in pieces is unmeasured on the first and second titles. It was on in every run of the old shortcut (stock and
  pinned) with no hang reported.
- **Arm c, left OUT** (not in what he saw clean; a stand-in). The console keeps a GFX piece's waits on compute labels
  on the GPU: the CP stalls the GFX pass until the compute job releases the label, and the compute job runs beside it.
  BC5 drops about 19 of 23 such waits per frame, because the releasing compute jobs are submitted only after the GFX
  job. The faithful form, waits kept for the GPU (mode 2), deadlocked on this kernel's shared rings (F917). Arm c holds
  a compute submit until the in-flight GFX job completes, so GFX reads the previous frame's compute results: one frame
  late, about 0.8 ms per submit. It is acceptable only as a stand-in until the GPU-kept waits are ported, and only if
  the picture on 0448e still shows the defect. Then it comes as its own switch in a test build.

## 4. The freeze path

None of the five parts touches fence processing, which is what the freeze arms named (section 11 of
`kit/freeze/FR448-RESULT-AND-NEXT.md`). rt448e changes the reload's timing. The reload's soft-CP give-ups
(`WAIT_REG_MEM ... TIMED OUT after 8.0 ms`, one behind on the GFX labels) are CPU waits inside replays. Where those
replays have no marks after a good submission, rt448e skips them. That may move the stop or remove it, but it is not
the mechanism the arms found.

**The hold is left OUT of the candidate chain.** A freeze at the end of the third title's step would cost a power
cycle before the first and second titles' steps, and would lose their results and the record of a clean candidate.
The question goes to its own run: `kit/freeze/fr448.sh` with `FR448_EMU=<priv448e normal>`, `QUIET=0`, with his
restart ready.

## 5. The kit (`kit/bake0448e/`)

- `mkbake0448e.py <tree> <backend>`: the patcher.
  - It calls `mkvd439.py` and `mkvf439.py` (exp 0439's, unchanged) and copies `vf0439.hpp` (priv113's, md5
    `6f589325`).
  - Pins: unit `9102ff4e` → `cdadd056`, `libVideoDec2.cpp` `3f9df834` → `a315ac6d` (equal to priv113's),
    `videoDec2Decoder.cpp` `15b3456b` → `c63e3b5c` (priv113's without its vz439 diagnostics), backend `direct.cpp`
    `c666fb63` → `b7216375`.
- `0007-bc5-bake0448e.patch` (`05a54576`): the series 0001-0007 applies to a clean f266548 (`kytyplus-tree.sh apply`),
  tree diff `3ac9d7ef`.
- `e4chain448.sh`: the candidate chain.
  - It builds `d/priv448e`, checks the five pins and that both builds hold the five words, then runs t3-n, t1-n and
    t2-n with no word.
  - During the third title's lean and normal runs it takes screenshots at 30, 60, 90, 120 and 150 s into
    `~/bc5-data/priv/e4448/` (mode 700).
  - No hold.
- `swap0448e.sh newt|check|swap` and `undo0448e.sh`: bake 0448d's, extended.
  - The export's `direct.cpp` is replaced by `be-changed/src/direct.cpp` (the old one is kept).
  - The new tree file `bc5/vf0439.hpp` is copied in and added with `git add -N` (as `kytyplus-tree.sh`), and removed
    again by the undo.
  - `newt` computes the new tree diff with a copy of the tree's index.
- `pins0448e.inc`: `NEW_T`, `NEW_N`, `NEW_L` and `NEW_A` are TO-FILL on the box (newt; the chain's build line).

**Checked on the laptop:**
- The patcher on the shared tree's files.
- The series 0001-0007 on a clean checkout: tree diff `3ac9d7ef`.
- rt448e's code, compiled with stand-ins (clang, normal and lean): host-only and timestamps-kept on for a no-marks dcb
  replay; off with marks, after a failed submission, for another kind, and with each word at "0"; guest addresses
  skipped and host addresses kept.
- On a stand-in home, newt, check, swap and undo end to end: the tree `c1472b2d` → `3ac9d7ef` → `c1472b2d`, `direct.cpp`
  `c666fb63` → `b7216375` → `c666fb63`, `vf0439.hpp` added and removed, the binaries swapped and restored, the shortcut
  check passed.
- The candidate chain on a stand-in home (stub build and runners): build, pins, words, the t3 step, the table.

**Not checked:** a real compile; any run; the screenshots (the stand-in has no emulator); the backend's unit tests with
the change.
