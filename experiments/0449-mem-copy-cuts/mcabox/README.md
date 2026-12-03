# mcabox: the box side of kits mca1 + mca2 (chain, bake kit)

Prepared 2026-12-01 on the laptop, re-based the same day for the TITLE-FREE shared tree (after bake 0448b and exp
0448's tf448: unit de213e4e, switch_defaults.hpp 34d9977f, backend export unchanged; section 0 below). Nothing here was run on the box. Everything was dry-run on the laptop against stand-ins.

Acceptance (the maintainer, 12-01): the GPU receives the same bytes, no fault, no lean regression beyond noise, fewer
reads and writes. the cuts need not shrink the code, they must lower the reads and writes: line count is not a
criterion; all eight cuts are candidates, p6 included.

## 00000. Bake 0448f (b) (the order of 12-02 11:35): unit 3ac8bbf4 — THE CURRENT BASE

- Made on the laptop from the series 0001-0006 at main `84de93bf` plus `notes/e448/bake0448fb-kit/0007-bc5-bake0448f-b.patch`
  (4c8e57b6): unit **3ac8bbf4** (23,539 lines, was 17,224), switch_defaults.hpp **34d9977f** (unchanged); the backend
  is main's with the kit's `be-changed/` (`direct.cpp` **2fb13fe4**, `policy.cpp` 85aa4072, `state_stack.cpp` 9a6010af,
  `direct.hpp` 5dcd5164) and `be-new/` (cs0439, dk0439, sr0439c). All match the kit's pins.
- **Which cuts apply as they are:** cut 1 (mca1's unit compile-outs: unit -> c8bc5ca4), cut 7 (`full_state.cpp` is
  unchanged), p5 (`heap_guards_apply` and `scratch_fill` unchanged in text).
- **Re-anchored (done, in this kit):** cuts 3 and 4 in `direct.cpp` 2fb13fe4:
  - the re-point loop's `pc_n` line has a new tail (exp 0439's sr439c piece blocks): the anchor is now the loop's head
    up to `pc.n`, whatever follows;
  - a piece with its own state stack (exp 0439 cs439) has a third `executed_offsets_of` call: the final form gives it
    the survey too;
  - **two new guards, because 0448f's code touches the main buffer after the filter:** (a) exp 0439's census
    (`bc5_sr439c_block`, always linked) inserts a block into the main buffer in an armed frame: the survey's facts are
    then dropped for that job and the old walks decide; (b) exp 0439's dk439 (`BC5_0439_DCC_UNCOMPRESSED=1`, off by
    default) rewrites the main piece in the image: with it on, cut 3 keeps the old copy.
  - The stand-in proves it: `direct.cpp`'s changed regions on 2fb13fe4 (now with the census block and the new piece
    loop, a stand-in census that returns a block holding a draw every 7th job) give one hash `a702dbdd26832c8d` for the
    original, the switch form (off, on, on + compare word: DIFFERENCES 0) and the final form; **with guard (a) removed
    the hash changes** (`ba6a2bea01516059`), so the guard is needed and the test sees it.
- **p6 and p8 re-anchored too (12-02 afternoon; batch 2 is ready).** Details in each part's `NOTES-p6.md` /
  `NOTES-p8.md`, section "Bake 0448f (b)":
  - p6: the failing anchor (`acb_ready`'s loop head) now also occurs in exp 0439's `rr439_waits`; re-anchored with
    the two lines before it. New on the path: `acb_ring` first asks exp 0439's placement (`pl439_ring_for`), which
    depends on each call (job table, clock, live mappings) and is NOT kept; `w428_queue_ring` still runs on exactly
    the calls it ran on. The patchers accept `acb_ring` in either of its two forms. Nothing changed in the cut.
    Dry run on 3ac8bbf4: one hash per setting (e66dbce76959203b / 25ab7b175347791f), DIFFERENCES 0, CHANGED 0.
  - p8: the third `start = i;` is exp 0439's tail split (tsp439, normal build, `BC5_0439_DCB_TAIL_SPLIT=1`) at a CHAIN
    packet. **A real defect, not only an anchor:** with the index on, `submit_split`'s loop would step over that
    packet and the tail split would silently not happen. New guard: while a tail split is armed for the buffer, the
    loop walks packet by packet (one line inside the existing `#ifndef BC5_LEAN`; lean unchanged). The mutation check
    shows the guard is needed (without it the hash changes and 0 tail splits happen). The piece and prefix paths are
    byte-identical to 0448d; no reader became obsolete. Dry run on 3ac8bbf4: `3080894994b387e8`, DIFFERENCES 0.
  - Together on 3ac8bbf4 with mca1's unit patcher (batch 2): test form **eaee86bf**, final form **3ca5b0e7**; the
    chain holds batch 2 against these.
- **p2 re-anchored too (12-02 afternoon; batch 3 is ready).** Details in `NOTES-p2.md`, section "Bake 0448f (b)":
  the only failing fact was the probe's distance from the head of `submit_now` (exp 0439's holds before the mutex
  pushed it ~160 lines down); replaced by three direct checks (no function ends in between; mutex, then the wedged
  check, then the probe; the code between them equals the code read). `policy.cpp`'s change (uc439, lines 723-731)
  sits after the verdict and the `unmapped_drops` count and cannot move them: p2's predicate is still exactly the
  filter's; `p2.hpp` changed only in its comment. The test passes against the new and the old filter with identical
  counts, also with `BC5_0439_REL_DST_MEM=1`; a new section covers the new light-buffer callers (one of them, a wait
  plus a NOP, is exactly the shape the bare operand check gets wrong). Block hash `f1fee98a5147e7e5` on 3ac8bbf4 and
  9102ff4e, DIFFERENCES 0.
  - Every cut together on 3ac8bbf4 (batch 3): test form **18af984f**, final form **9ce4a2c7**; the chain holds batch 3
    against these.
- **The chain on 0448f:** default unit 3ac8bbf4; the tree's 27 files and the export's three new headers as
  `f4chainF.sh` takes them; in the test form only the mca2 parts named in `MCA_CUTS` are applied (batch 1 needs none);
  batch 1 holds the unit against c8bc5ca4. The compare word, the 60 MiB floor and the ten-ring module support are
  unchanged. `top-mca.sh` now takes `BASE_PINS` from the caller (the swap's values are not known here).

## 0000. The ten-ring module (the order of 12-02 08:35)

- Since 2026-12-02 07:05 the box boots the ten-ring amdgpu module for good (`compute_pin=1 num_kcq=11
  bc5_vm_nohole=3`), and the runners `za114t.sh` / `zs114t.sh` refuse it ("the pinned module: this series is for
  stock").
- The chain no longer refuses the module; it reads it and names it in its start line ("module ten-ring
  (compute_pin 1)" or "stock").
- On the ten-ring module it runs private copies of the two runners, `<work>/za114t-pinned.sh` and `zs114t-pinned.sh`,
  made exactly as exp 0448's `f4chainF.sh` does: the one refusal line taken out by `grep -v` of its exact text; the
  chain stops unless at most that one line differs and the copy passes `bash -n`. The originals are not touched.
- Checked on the laptop: the filter takes out exactly that one line from the repo's `zs114.sh` (the runner the
  t-runner is made from); the stand-in runs with a stand-in module file at 1, says "module ten-ring", replaces both
  runners and runs its steps with the copies.
- Nothing else changed: the base is still bake 0448d (below), the cuts and their hashes are as below. The run
  validates DIFFERENCES 0 and the lean arms on 0448d; before their bake the cuts need a rebase onto bake 0448f (the
  ten-ring path merged into the unit and `direct.cpp`).

## 000. Bake 0448d (the order of 12-01 18:35): unit 9102ff4e, switch_defaults.hpp 34d9977f — THE CURRENT BASE

- Made on the laptop from the repo's own series at main `84de93bf` (0001-0006, `git apply` of the unit and
  `src/bc5/`): unit **9102ff4e**, switch_defaults.hpp **34d9977f**, the values you named. (videoOut.cpp 91519858 is
  not rebuilt here: no kit touches it, and the chain copies the tree's own.)
- **Nothing in the cuts changed because of the new tree.** Bake 0448d changes the unit only inside `dc439`
  (the display surface's record and `dc439_flip`, lines 15701-15823 and 17180-17223 of the new unit: the flip mark,
  fm448). No cut touches `dc439`; the nearest anchor (mca1's LOAD_SH_REG_INDEX read, line 14959) is about 740 lines
  above. Every patcher applied unchanged.
- Both kits' dry runs pass on 9102ff4e (`mca1/out/dryrun-laptop-9102ff4e.txt`, `mca2/dryrun-all-laptop-9102ff4e.txt`).
  Unit md5 with every cut and mca1's unit patcher: test forms **f61c7972**, final forms **9c537fc2**. The test-form
  unit is the same for every batch (every cut compiled in), so the chain holds every batch's build against f61c7972.
- What changed in the chain:
  - defaults `MCA_UNIT=9102ff4e`, `MCA_SWD=34d9977f`;
  - **the memory floor** as `dmchain448.sh`'s: `MCA_FLOOR_KB` (default 61440, 60 MiB). A run is ended when
    MemAvailable falls under it and the step is "not clean: THE MEMORY FLOOR ended a run";
  - **batches** `MCA_BATCH=1|2|3` in the agreed order: 1 = cuts 1 3 4 7; 2 = + p6 p8; 3 = + p2 p5 (cumulative,
    each on a batch that passed; batches 2 and 3 reuse batch 1's build);
  - the runners' default place is now `~/bc5-work/exp0448/tf448c/` (where `top-dm2.sh` takes them).
- The start script `top-mca.sh` (the run line is in it) and `FILES.md5` are in the tarball. Stand-in dry runs of
  the chain (with the floor, the batches and the new runner place) and of swap/undo pass on 9102ff4e.

## 00. The tree of 12:48 (the order of 12-01 13:00): unit 882f1d04, switch_defaults.hpp 18d34b7d

- Made on the laptop from `notes/e448/tf448a/mktf448.py` (31ff8988) on top of 787ab0d3: unit **882f1d04**,
  switch_defaults.hpp **18d34b7d**, the two values you named. Against 787ab0d3 it changes lines 2264-2304, 2340-2372
  and 3854-3858; `dc439_flip` is untouched now.
- Both kits apply and their dry runs pass on it (`mca1/out/dryrun-laptop-882f1d04.txt`,
  `mca2/dryrun-all-laptop-882f1d04.txt`). Unit md5 with every cut and mca1's unit patcher: test forms **aabdfea7**,
  final forms **e824e293**.
- The chain's defaults are this tree (`MCA_UNIT=882f1d04`, `MCA_SWD=18d34b7d`). It was a hash line: no patcher
  changed. The chain knows three units (882f1d04, de213e4e, 787ab0d3) and holds the patched unit against the laptop's
  result for each; for any other unit it says so and lets the anchors decide.
- The settings file must still not set `BC5_DIRECT_FLIP_DEFER` (it is a default row of the build now), as in
  `tfchain448.sh`; the chain's refusal and its per-step proof already read that word.
- Order on the box as you set it: 1, 3, 4, 7, then p6, p8, then p2, p5 only if the unified steps slip. In the switch
  build all eight are compiled in; `MCA_CUTS` picks which words the "on" runs set and which cuts the final form
  bakes. The stand-ins below were run again on this tree.

## 0. Re-based on the title-free tree (the order of 12-01 12:40; the form before 12:48, kept as the record)

- I made that unit on the laptop from the kit's own patchers (`notes/e448/tf448a/mktf448.py`, `mkdf448.py`) on top
  of 787ab0d3: **de213e4e**, switch_defaults.hpp **34d9977f**, the two values you named.
- Both kits apply to it and their dry runs pass (`mca1/out/dryrun-laptop-de213e4e.txt`,
  `mca2/dryrun-all-laptop-de213e4e.txt`). Unit md5 with every cut and mca1's unit patcher: test forms
  **e0363ef9**, final forms **d0fecaff**. The chain checks these when it runs with every cut on de213e4e.
- **None of the kits' anchors falls inside or next to the changed regions.** The title-free kit changes, by line
  of 787ab0d3: 2264-2304 and 2340-2372 (the two name readers), **3854-3858** (lines in `direct_sync_one` that used
  the name class: a third place, not in your message), 15814 and 15851 (`dc439_flip`). The kits' anchors, by line of
  787ab0d3: p6 at 1, 1495, 1502, 6628-6630, 6813-6907, 10805-10806; p2 at 46, 14660-14677; p8 at 51, 7113-7119, 7360,
  8358, 9335, 9457, 10153; p5 at 58, 4800-4857, 5570-5599; mca1 at 10771 and 15026. Nearest to the name readers: 1502
  (about 760 lines above); nearest to 3854-3858: p5's 4800 (about 940 below); nearest to `dc439_flip`: mca1's 15026
  (about 790 above). Every anchor is exact text asserted to occur once, so a moved line changes nothing.
- **The chain is on the new launchers:** runners `k439/za114t.sh` and `k439/zs114t.sh` (exp 0448's `mkrun448.py`),
  the ONE settings file given as the word `BC5_RUN_ENV=<file>` at the head of the runner's word list (never in the
  runner's own environment), the settings-file proof after every step, the freeze guard, the memory lines and the
  second title's load line as in `tfchain448.sh`. `MCA_ENV` (default `~/bc5-work/bc5-run.env`), `MCA_ZA`, `MCA_ZS`
  name them. The first title's steps need `ZA_IMAGE` in the unit's environment when its runner starts it from an
  image; the chain refuses at once without it.
- **One memory:** `notes/mem-copy-audit/PLAN.md`, "Marking against the one-memory plan". Six cuts touch code that
  stays (1, 3, 4, 7, p6, p8); **p2 and p5 touch code that leaves** (the probe exists only for the sync before a
  submission; the scratch fill and the guard block). They stay in the switch build, where their compare runs cost
  nothing extra; for the bake take `MCA_CUTS="1 3 4 7 p6 p8"` first.

## 1. Both kits on the unit after bake 0448b (the earlier base; kept as the record)

- I made the bake's unit on the laptop from its own patchers (`notes/e448/bake0448b2/mkun448.py`, `mkrow448.py --cc`):
  49237a33 -> **787ab0d3**, switch_defaults.hpp 716a58d0 -> **5e725a22**, the two values you named.
- Both kits apply to it and their dry runs pass (`mca1/out/dryrun-laptop-787ab0d3.txt`, seven steps;
  `mca2/dryrun-all-laptop-787ab0d3.txt`). Unit md5 with every cut: test forms **edffffe1**, final forms **b98b98a4**
  (both with mca1's unit patcher). The chain checks these two when it runs with every cut on 787ab0d3.
- No unit patcher depends on the unit's hash: mca1's and the four mca2 parts' go by anchors and asserted facts (p2
  prints a note when the md5 is not the one it was written against and goes on). Only the BACKEND patchers pin md5s
  (the export's, unchanged by the bake); `--anchors-only` / `MCA_ANCHORS_ONLY=1` lets the anchors decide there.
- **Anchors near the bake's block (unit lines 2389-2409 before the bake): none.** The kits' anchors, by line of
  49237a33: p6 at 1, 1495, 1502, 6617-6619, 6802-6896, 10794-10795; p2 at 46, 14649-14666; p8 at 51, 7102-7108, 7349,
  8347, 9324, 9446, 10142; p5 at 58, 4789-4846, 5559-5588; mca1 at 10760 and 15015. The nearest are 1502 (about 890
  lines above the block) and 4789 (about 2,380 below). The bake adds 11 lines, so everything from 4789 on moves down
  by 11 and nothing else changes.

## 2. The chain: `mcachain.sh`

One private build of the shared tree with mca1 + mca2, built by exp 0439's `box439b3.sh` (the chain's own copy with
`fixbox448c.py`'s two lines, as `t3chain448.sh` does) and run by `za114t.sh` / `zs114t.sh`, each run started with the one settings file. Its header says everything;
in short:

| Form | Build | Then |
|---|---|---|
| `MCA_FORM=test` (default) | every cut in its switch form, all words OFF by default, plus the compare word | the backend's tests three ways (no word / words / words + `BC5_MCA_CHECK=1`); the kits' own dry runs with the host compiler (reported, not a stop); per title: `<t>-cmp` one normal run with every cut on and the compare word, then `<t>-off1 <t>-on1 <t>-off2 <t>-on2` lean |
| `MCA_FORM=final` | the after-acceptance forms of the cuts in `MCA_CUTS` | the backend's tests; per title `<t>-n`: one lean and one normal run with no word; writes `raw-final/mca-pins.inc` for the swap |

- **The pass of a compare run:** every summary line the kits printed (`bc5-direct: mca1 ...`, `mca2 p2|p5|p6|p8 ...`)
  says `DIFFERENCES 0`, p6's says `BUFFERS CHANGED 0`, no `DIFFERENCE` or `CHANGED:` line exists, and at least one
  line says `CHECK 1`. A part with no summary line in a run is listed as "no line" (its code did not report in that
  run: p5 reports from its first layout change, p2 from its first light buffer, p6 every 4,096 ring questions, p8
  periodically): that is not a pass for that part on that title, and not a stop. You decide whether a longer run is
  needed for it.
- **Freeze guard** (normal runs): the play log's last `fps counter: t` line against the run's end; when the log has
  none (first and third title), the capture's last `frame profile: t` line. More than 30 s short is a stop.
- **Lean runs:** the frame line is `mhstat439.py`'s `flips/s`; the memory line is sampled every 5 s (lowest
  MemAvailable, highest gtt_used, highest Shmem). The end table gives mean off, mean on, and how far the two off runs
  are apart; "ON IS LOWER" is printed only when on is below off by more than the two off runs differ AND by more than
  0.5 %.
- **Stops:** a GPU kernel line, a new fault record, a run not ended with exit 0, too few frames, no frame line, a
  freeze, a difference. Nothing is repeated.
- **Refuses** while BOX-LOCK holds a line, an emulator runs, a unit `x448*`, `x439*` or `bc5-z*` is active, the
  pinned module is loaded, a GPU line is on this boot, under 80 GB free, or the tree unit / switch_defaults.hpp are
  not `MCA_UNIT` / `MCA_SWD` (defaults 882f1d04 / 18d34b7d), the settings file still has a name list, the library pack, the flip deferral or a kit word, a runner is missing, or the first title has no `ZA_IMAGE`.
- **Third title:** from its installed directory (`exp0439/t3-game-dir.txt`) with `ZA_GAME_DIR`, `ZA_PLAIN=1`,
  `ZA_NOKEYS=1`, 180 s, as `t3chain448.sh` starts it.
- The chain's unit is named `mca-chain` / `mca-final`: none of the patterns above.

### Files on the box

Unpack `mca-box.tar.gz` (md5 in `MD5S.txt`) into `~/bc5-work/`: it makes `~/bc5-work/mca/` with `mcachain.sh`,
`fixbox448c.py` (7a8caa76, the copy of `bake0448b2`), `swapmca.sh`, `undomca.sh`, `shared-pins.inc`, `mca1/` (the kit
files of `notes/mca1/kit`) and `mca2/` (`notes/mca2`).

### Start lines

```
# the switch build, the compare runs and the lean runs (about 2 h 15 min to 2 h 45 min)
systemd-run --user --unit=mca-chain --collect -p RuntimeMaxSec=14400 --working-directory=$HOME/bc5-work/mca \
  --setenv=BASE_PINS="<the shared state after the title-free swap, as the shared function of box439b3.sh prints it>" \
  bash $HOME/bc5-work/mca/mcachain.sh

# after it: the candidate of the final forms (about 1 h 10 min); leave a failed cut out of MCA_CUTS
systemd-run --user --unit=mca-final --collect -p RuntimeMaxSec=9000 --working-directory=$HOME/bc5-work/mca \
  --setenv=BASE_PINS="<the same>" --setenv=MCA_FORM=final --setenv=MCA_CUTS="1 3 4 7 p6 p8" \
  bash $HOME/bc5-work/mca/mcachain.sh
```

Both lines also need `--setenv=ZA_IMAGE=<the first title image file>` when its runner starts it from an image, and, before part B of the title-free kit is installed, `--setenv=ZA_TITLE_SCRIPT=`, `--setenv=ZS_TITLE_SCRIPT=` (the kit copy of `play-title.sh`) and `--setenv=MCA_ENV=` (the clean settings file), as for `tfchain448.sh`. Useful words: `MCA_STEPS="t3-cmp"` (pick steps), `MCA_TITLES="t1 t3"`, `MCA_REUSE=1` (no rebuild when the private
directory holds this unit and backend), `MCA_SKIP_TESTS=1`, `MCA_ANCHORS_ONLY=1`, `MCA_NOFLOOR=1`.

### Expected time (estimates; nothing was timed on the box)

| Part | Test form | Final form |
|---|---|---|
| prep, patchers | 1 min | 1 min |
| build, normal + lean (as `t3chain448.sh`'s, plus three backend units more) | 20-30 min | 20-30 min |
| backend tests (three runs / one run) | 5 min | 3 min |
| the kits' dry runs with the host compiler | 5-10 min | - |
| first title: 5 runs of 200 s / 2 runs | 25 min | 10 min |
| second title: 5 runs of 480 s / 2 runs | 50 min | 20 min |
| third title: 5 runs of 180 s / 2 runs | 23 min | 10 min |
| total | about 2 h 15 min - 2 h 45 min | about 1 h 10 min |

Per run I counted the run's length plus about 90-120 s (start, stop, the runner's 10 s pause, the wait for a new
minute).

### What two lean pairs can show

Second title lean, his scene: "runs differ by up to 2.5 flips/s" within an arm at about 35 (exp 0438). Two off runs
and two on runs cannot show a difference under that; the chain's verdict line compares against the two off runs of the
same unit, which is the honest bound, not a measurement of the saving. First title: the earlier pairs were within
about 1 flip/s at 58.

## 3. The bake kit: `swapmca.sh`, `undomca.sh`

In the style of `bake0448b2/uc/` with two differences, both because this bake's content depends on which cuts passed:

- **No static patch file.** The swap makes the new sources itself, from the live files, by running the kits' final
  patchers for exactly the cuts the candidate was built with, and holds every result against the candidate's pins
  (`mca-pins.inc`, written by the chain's final form: `CUTS`, `OLD_U`/`NEW_U`, `BE_PINS`, `NEW_HDRS`, the binaries,
  `CAND`). **Leaving a cut out** = run the final chain with `MCA_CUTS` without it, copy its `raw-final/mca-pins.inc`
  beside `swapmca.sh`. Nothing is regenerated by hand; `mkmca_final_backend.py --cuts=` writes the lines of
  `direct.cpp` that cuts 3 and 4 share for the one that stays (all seven choices are in mca1's dry run, step 7).
- **It changes the backend export** (`src/direct.cpp`, `src/full_state.cpp`, `src/indirect_check.cpp`,
  `include/bc5/indirect_check.hpp`, as the baked cuts need) and **adds headers to the tree** (`src/bc5/mca2_p2.hpp`,
  `mca2_p5.hpp`, `acb_once.hpp`, `mca2_p8.hpp`, intent-to-add, so the tree diff shows them). Both are kept and undone.

Steps on the box, after the final chain passed:

```
cp ~/bc5-work/mca/raw-final/mca-pins.inc ~/bc5-work/mca/mca-pins.inc
# fill shared-pins.inc: OLD_T (the tree diff now), OLD_N / OLD_L / OLD_A (the shared binaries now)
bash ~/bc5-work/mca/swapmca.sh check      # writes nothing
bash ~/bc5-work/mca/swapmca.sh newt       # prints the tree diff the swapped tree will read (for TREE-DIFF)
DRY_PATHS="<one path per line, as for swap0448b.sh>" bash ~/bc5-work/mca/swapmca.sh swap    # the maintainer's word
bash ~/bc5-work/mca/undomca.sh [--dry]    # back to the state before
```

Not done by the swap (the repository's side): patch 0001 and `TREE-DIFF` regenerated from the swapped tree, main's
`backend/` brought to the export's, the HANDOFF and README rows.

## 4. Dry runs made on the laptop (stand-ins; `standin/`)

`standin/dry_mcachain.sh <unit dir> <backend dir> <repo dir> <new work dir>`, then
`standin/dry_swapmca.sh <that work dir>`. A fake home with the real kits, the real unit (787ab0d3) and backend, and
stand-ins for `box439b3.sh`, the two runners and the box's commands. Outputs: `dry-mcachain-laptop.txt`,
`dry-swapmca-laptop.txt`. Both end in PASS.

| Checked | Result |
|---|---|
| the repo's real `box439b3.sh` still takes `fixbox448c.py`'s two lines | yes |
| test form, every cut, three titles: 15 steps to the end | unit 882f1d04 -> aabdfea7; the settings file proven in each of the 15 steps; 15 compare summary lines read (5 parts x 3 titles); the capture's frame lines read for the first and third title |
| the chain stops on: a part's `DIFFERENCES 3`; p6 `BUFFERS CHANGED 2`; a `DIFFERENCE` line; a freeze read from a capture; a freeze read from the fps counter; no frame line; a record without `BC5_RUN_ENV`; a launcher header with a name list; a settings file with a name list; no `ZA_IMAGE`; a GPU line; a held lock; a wrong tree unit; a test-form step in the final form | each stopped with its own reason |
| final form, every cut; and with p6 and 4 left out | unit -> e824e293, and another unit for the smaller set; `mca-pins.inc` written with the cuts and the headers of those cuts only |
| `swapmca.sh check` and `newt` | write nothing; `newt`'s predicted tree diff equals what the tree read after the swap |
| a foreign lock line, a wrong pin | stop the swap with nothing written |
| a failing shortcut check after the copies | the swap undoes itself, every file as before |
| swap, then undo | the candidate's unit, headers, export files and binaries in place; after the undo every file of the tree, the export and the shared binaries is byte for byte as before, and git shows no change |

**What the stand-ins cannot show:** the real build (headers found on the include path, GCC warnings, the words in
the binaries), any run, and whether the kits' summary lines really land in the play log or the capture (the chain
reads both; if they land elsewhere a compare step ends with "no summary line says the compare word was on", which is
a stop, not a false pass).

## 5. What I assumed about the box's tools (from their sources in the repo, not run)

- `box439b3.sh`: `EXTRA_HDR` copies each named header from `be/include/bc5` to both include places of the private
  tree (through `fixbox448c.py`'s line); `EXTRA_GAINED` are the words the strings check accepts; the output lines
  `normal <md5>: words N -> M, +[..] -[..]`, `private normal .., lean .., archive ..`, `shared after: ..: unchanged`.
- The unit-side headers of mca2 go through `be/include/bc5` + `EXTRA_HDR` so that the unit finds them as
  `"bc5/<name>.hpp"`. In the baked tree they live in `src/bc5/`.
- `za114t.sh` / `zs114t.sh` (and the runners they are made from): each run directory has a `meta.txt` with the word list; arms `SW` (lean) and `NW` (normal) run the binaries of `Z?_SL_SRC` / `Z?_SN_SRC` with
  `Z?_ON_WORDS`; one `== ` line per run; normal play logs at `exp0439/runs/za-NW*/play.log` and
  `exp0439/zs114/runs/zs-NW*/play-pkg.log`.
- The test build of the backend: `cmake -DBC5_BUILD_TESTS=ON`, target `bc5_backend_tests`, as `t3chain448.sh`.
