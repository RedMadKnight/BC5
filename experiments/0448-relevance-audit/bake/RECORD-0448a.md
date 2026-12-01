# Bake 0448a: one bake of four parts (candidate for the shared builds)

**State (2026-11-28): built and smoked as a private build; not swapped.** A change of the shared builds needs the
maintainer's word.

## The bake's parts (since 2026-11-29)

What is swapped is ONE bake. It began as the dead-code cut 1 alone; three parts joined it on the maintainer's word
that the title-keyed code and the fixed bounds the audit named must go, and with the census's finding.

| Part | What | Script | Built and run on the box? |
|---|---|---|---|
| a | The dead-code cut 1 (below) | `kit/mk0448a.py` | Yes, alone: every table of this record up to the export step is of part a alone |
| t | Cut T: no title-keyed code (`kit/CUT-T.md`) | `kit/mk0448t.py` | Queued (with part a; the guards' counts first) |
| w | Cut W: the bounds that waited and went on end the run with the fault record (`kit/CUT-W.md`) | `kit/mk0448w.py` | Not yet |
| p | Cut P: the post race's fix, on unless `BC5_0448_POST_AFTER_FLIGHT=0`, with its unit test (`kit/post/`, `census/RESULTS.md`) | `kit/mk0448p.py` | Not yet; it joins only if the census's second form shows its arm clean (uncovered replays 0, CPU timestamp writes 0) |

- `mkbake0448.sh` makes the kit for any set of parts (`PARTS`, default "a t w p") and writes `pins0448.inc`, which
  the swap and the undo read. The files in `main/` and the pins in git are those of all four parts: patch 0004
  `cf1dd552` (seven tree files, 93 lines in, 480 out), tree diff `9c381f7e`, the unit `c4538380`,
  `switch_defaults.hpp` `716a58d0`, `settingsOverlay.cpp` `403f2915`, the backend patch unchanged (`b43c9ded`), and a
  new backend header `post_rule.hpp` (`49d9ca66`) with its test.
- **The binary pins are not filled in.** They come from the box's build of exactly these parts
  (`chain0448a.sh` with `T448=t W448=eqg P448=p AB448=3`, which builds into `priv448atwp`): the swap refuses to run
  while `pins0448.inc` says `TO-FILL`.
- If a part does not pass its checks, the kit is made again without it (`PARTS="a t"`, and so on): a part is never
  swapped on another part's evidence.
- **The checks the combined build owes before the swap:** the build with 0 errors; the search of the built tree for
  a quoted title id in code; words (lost: cut 1's list and `KYTY_BC5_TITLE_DEFAULTS`; gained:
  `BC5_0448_POST_AFTER_FLIGHT`); three smokes with no fault record (a bound of part w that fires is a fault record
  naming it); the lean A/B on three titles, the third in three modes; the backend tests with the post rule's test;
  then the export step and main's tests.

## What it is (part a)

Code that no path reaches, taken out of the live tree (KytyPlus `f266548` + main's series 0001-0003) and of one backend
unit. No switch is added and no default changes. The cut is `kit/mk0448a.py` with its three groups; why each group is
unreachable is in `kit/DEAD-CODE-BAKE.md`.

| Group | What goes | Why it cannot run |
|---|---|---|
| a | The reopen after a fence timeout, the recovering flag and its two polls, the label-reset family and its test seams | A fence timeout always ends the game with the fault record; the family's gate returns a constant false |
| b | One function nothing references | No caller; its word has no reader |
| c | The readers of the 14 ignored words, the table of those words and its loop | The words were taken out of the environment before any reader ran, so each reader saw "unset": it is now that constant |

Size of the change: 335 lines out, 19 in, over six tree files and `backend/src/direct.cpp`.

## The files of the bake

| File | What | md5 |
|---|---|---|
| `main/backend/kytyplus-patches/0004-bc5-bake0448.patch` | The tree's change against the live tree for the parts in `pins0448.inc` (part a alone was six files, 19 lines in, 331 out, `247e4eb2`, tree diff `52458adb`) | `cf1dd552` |
| `pins0448.inc` | The pins the swap and the undo read; made by `mkbake0448.sh`; the binary pins filled in from the box's build | |
| `main/backend/include/bc5/post_rule.hpp`, `main/backend/tests/post_rule_test.cpp`, `main/CMAKE-NOTE.txt` | Part p's new backend header (it also goes into the export at the swap), its test and the one line for main's build file | |
| `main/backend/kytyplus-patches/series` | Main's series plus the fourth line | |
| `main/backend/kytyplus-patches/TREE-DIFF` | The new tree diff, `9c381f7e` for all four parts (before: `5440a94c`) | |
| `main/backend-direct.patch` | The backend unit's change (4 lines out), for `git apply` at the repository's root | `b43c9ded` |
| `mkbake0448.sh` | Makes the four files above from a live tree; refuses any other tree | |
| `swap0448a.sh` | The swap: `check`, `swap` | |
| `undo0448a.sh` | The undo, with `--dry` | |
| `dryswap0448a.sh`, `dryswap0448a.out` | The stand-in dry run of both, and its output | |
| `export0448a.sh` | The main-side step on the box: the export made anew from main at the bake commit, main's unit tests run on it (`check`, `export`, `undo`) | |

Pins of part a alone, before and after (the pins of the whole bake are in `pins0448.inc`):

| What | Live | With the bake |
|---|---|---|
| Tree diff | `5440a94c` | `52458adb` |
| `src/libs/bc5LleAgc.cpp` | `b479b513` | `6c191c41` |
| `src/libs/libAmpr.cpp` | `3deab521` | `07116e4d` |
| `src/libs/audio.cpp` | `c589e48b` | `41ca502f` |
| `src/libs/ajm/atrac9_decoder.h` | `402d5d10` | `3a76afd1` |
| `src/libs/libNpCppWebApi.cpp` | `4c85f07e` | `b61b1aeb` |
| `src/bc5/switch_defaults.hpp` | `0a56895c` | `20a9663f` |
| The export's and main's `backend/src/direct.cpp` | `d2c84495` | `c666fb63` |
| Normal / lean / archive | `36e5233f` / `17cfa2a2` / `b5ae2c16` | `42d1f036` / `664a7930` / `31f262d3` |

The six file pins and `direct.cpp`'s are the ones the box printed when it prepared the private build (x448dc), and the
ones `mkbake0448.sh` reproduces on the laptop from a rebuilt live tree. The new tree diff was measured on the laptop
only (that rebuilt tree reads `5440a94c` as the box's does); the swap reads it on the box and undoes itself on any other
value.

## The check runs (2026-11-28, boot `c3268e4b`, stock kernel, units x448dc and x448dc2)

**Build:** 0 errors, 0 warnings for the archive; the four backend objects compiled for reference equal the shared
archive's members.

| Build | File bytes | Text bytes | Strings of 8+ | md5 |
|---|---|---|---|---|
| Shared lean | 173,816,656 | 18,919,714 | 365,539 | `17cfa2a2` |
| Candidate lean | 173,805,088 | 18,916,826 | 365,421 | `664a7930` |
| Shared normal | 175,934,000 | 19,271,783 | 371,365 | `36e5233f` |
| Candidate normal | 175,908,096 | 19,264,479 | 371,156 | `42d1f036` |

**Words.** Two counts, because the build script's count ("old") takes every word-shaped string of the binary, and 417
of those are names of constants kept by the debug information (`kit/LEAN-WORDS.md`). The stripped count is the old
count joined with the names quoted in the source.

| Build | Old count | Stripped count (switch words) | Words lost |
|---|---|---|---|
| Normal | 661 -> 647 | 244 -> 230 | The 14 ignored words |
| Lean | 523 -> 522 | 106 -> 105 | `BC5_DIRECT_IB_MAX_DW` |

No word gained in either build.

**Smokes** (one run of each binary per title; the lean row has the frame log, the normal run was watched for a clean
end only, except where a figure is given):

| Title, mode | Length | Candidate lean: flips/s, median ms, p95, p99, over 50 ms | Candidate normal | End | GPU kernel lines |
|---|---|---|---|---|---|
| First, scripted route | 200 s (log 130 s) | 56.13, 16.67, 33.17, 34.44, 11 | clean end | exit 0 both | 0 |
| Second, from the package, slot 4, RT on | 480 s (log 200 s) | 30.82, 33.25, 51.25, 101.31, 640 | 31.58, 33.26, 50.24, 83.46, 567; soft-CP timeouts 0 | exit 0 both; the save unchanged | 0 |
| Third, Performance, the kit's stock words | 180 s (log 130 s) | 25.43, 33.36, 50.16, 50.31, 910 | clean end | exit 0 both | 0 |

**Backend unit tests:** passed, but **the cases that ran were the deployed export's, not main's** (found on
2026-11-28 when another kit's patch did not apply to the export's build file). The chain builds the test program from
a copy of the box's backend export with the bake's `direct.cpp`. That export's build file (`430baefe`) is older than
main's (`a58f5804`) in its test list:

| Test files | In the run | On main |
|---|---|---|
| The 14 files both lists name (placeholder, pm4, policy, state stack, full state, CU tables, indirect check, shadow labels, IB split, pad audio route, self-test route, draw arguments, acb restore, env flag) | yes | yes |
| `job_arena_fix_test.cpp` | yes | removed from main |
| `start_state_test.cpp`, `gc_trace_test.cpp`, `count0442_test.cpp`, `reg_catch_test.cpp` | no | yes |
| The re-created modules' tests (`tests/reimpl/*_test.cpp`) | no | yes |

So the pass says: the export's 15 test files pass with the cut `direct.cpp`. It does not say main's test set passes.
`direct.cpp` is in neither list as a test subject (it needs the kernel path), so the cut itself is not what the
missing files would test; the gap is that the bake's "unit tests" were not main's. The export step below closes it.

**The lean A/B on the second title** (unit x448ab, the same boot `c3268e4b`, stock; the route from the package, slot 4,
RT on as the save copy has it, the 60-fps mode; window 260-460 s; 0.0 GB dropped in all five runs; a warming run of the
shared lean first, then S P P S):

| Run | Build | flips/s | median ms | p95 | max ms |
|---|---|---|---|---|---|
| S | shared lean `17cfa2a2` | 29.19 | 33.29 | 66.60 | 667 |
| P | candidate lean `664a7930` | 31.39 | 33.27 | 50.42 | 283 |
| P | candidate lean | 30.25 | 33.26 | 65.63 | 517 |
| S | shared lean | 31.02 | 33.27 | 50.57 | 633 |

Shared mean 30.1, candidate mean 30.8 flips/s: no loss shown. The two shared runs differ by 1.8 flips/s, more than the
gap between the means, so the pair says "equal within this title's run-to-run spread", not "faster". This closes the
caution below about the smoke's single 30.82.

**How to read the smokes.** They show that each title starts, plays its route and ends cleanly on the candidate. They
are not an A/B: no shared-build run stood beside them on this boot, so the figures do not show "no cost" by
themselves. For orientation only, from other boots: the shared lean gave 55.68 and 57.87 flips/s on the first title
and 32.84 and 32.70 on the second (exp 0439's record of bake 0439t, 2026-11-27). The second title's 30.82 is below
those two; one run cannot tell a cost from that title's run-to-run spread. The lean A/B above was run for that reason.

## The swap, and what it does not do

`swap0448a.sh swap`, from a directory that holds the script, `undo0448a.sh`, patch 0004 and `backend-direct.patch`:

1. Refuses unless: no emulator runs, BOX-LOCK is empty, the tree reads `5440a94c`, the export's `direct.cpp` is
   `d2c84495`, the shared set is `36e5233f` / `17cfa2a2` / `b5ae2c16`, the candidate under `exp0448/d/priv448a` is
   `42d1f036` / `664a7930` with an archive `31f262d3`, and the two patches are the pinned ones.
2. Makes the seven new source files in a temporary directory from the live ones and the two patches, and reads their
   pins, before anything shared is written.
3. Takes the lock, keeps the seven sources under `~/bc5-work/bake0448a/orig/` and the three binaries beside themselves
   as `*.before-0448a`, each with an md5 list.
4. Copies the sources in, reads the tree diff and the export back, copies the three binaries from the private build
   (the files the smokes ran, not a rebuild), reads them back, and runs the shortcut check.
5. On any failure after step 3 it calls the undo and stops.

- **The shortcut check** (corrected after the top session read the launcher on the box): `play-any.sh` is never
  called without a path. With `BC5_DRY=1` and no path it prints a line and then really starts the emulator's menu,
  which waits for a choice; the first version of both scripts made that call. Now the swap needs `DRY_PATHS`, one path
  per line (each installed title folder and one package path); every path is tried lean and normal under a time limit
  and must end with exit 0, print a `[dry-run]` line and no menu line. The printed lines go to the swap's log for
  reading. What proves the binaries is that their md5s equal the tested private ones; this check only shows that the
  launcher still resolves each title to its script. The undo runs the same check when `DRY_PATHS` is given and says
  so when it is not. No emulator is started by either script.
- **The shared build directories are not rebuilt.** Their object files are then older than their sources: the next
  bake that builds in place (`ninja` in a shared directory) compiles the changed units again, and the binaries it
  makes need not be byte-identical with the swapped ones.
- **The shared state as other kits pin it changes.** exp 0439's build script prints the shared state as
  `patch normal lean archive swd unit vout ajm a9`. After the swap that line reads patch `52458adb`, normal
  `42d1f036`, lean `664a7930`, archive `31f262d3`, swd `20a9663f`, unit `6c191c41`, a9 `3a76afd1`; vout `11f5e977`
  and ajm `44e01c8b` stay. A `BASE_PINS` taken before the swap no longer matches. Every prep that refuses a unit
  other than `b479b513` refuses after the swap: exp 0439's preps, and this experiment's own `kit/prep0448a.sh` and
  `kit/mk0448a.py` (written against the live files of today). Cut 2 and the lean cut are then rebased: their base
  becomes the swapped tree, and `mk0448a.py` is no longer applied by their prep.
- **The export step, after the swap and after main has the bake commit** (`export0448a.sh check|export|undo`,
  with a checkout of the repository at that commit): it requires main's `backend/CMakeLists.txt` to be the pinned one
  (`a58f5804`; the bake does not change it), requires what the shared archive is compiled from to be byte-identical
  between the export and main: every file under `src/`, every header a `src/` file includes directly or through
  other headers, and the policy table the build embeds (`export-closure.py` computes the list on both sides; 77
  files on main today). A difference stops it and is listed, since it would mean the archive is not main's. Headers
  and tables that only tests or the emulator's tree use are not part of the archive: they are listed as brought or
  removed. (The first form of the rule compared all of `include/` and `policy/` and stopped on the box on two
  headers and a table main has and the export lacks, and one header the export still holds: none is reached from
  `src/`.) keeps the old export beside itself with an md5
  list, puts main's `backend/` in its place with a line saying which commit it is from, then builds **main's** unit
  tests from the new export and runs them, and builds an archive from it to compare member by member with the shared
  one. A failing test stops with the undo line. The bake is complete when this step has printed main's tests as
  passed.
- **The repository is not touched by the swap.** After it, main gets the four files of `main/` (the patch and the
  series line, `TREE-DIFF`, the backend patch applied to `backend/src/direct.cpp`) and the document lines (HANDOFF's
  state paragraph and a finding, the build lines of the instructions file, the patches README), written from the box's
  state then.
- **A second swap after an undo** needs `~/bc5-work/bake0448a` moved aside first: the kept copies stay after an undo.

## The stand-in dry run (laptop, `dryswap0448a.sh`; output in `dryswap0448a.out`)

A second work tree of the rebuilt live tree as the shared tree, small script files as the binaries (their md5s put in
place of the six binary pins in copies of the two scripts; every other pin real), stubs for `pgrep` and `play-any.sh`.

| Case | Result |
|---|---|
| `check` | ok; nothing written |
| `undo --dry` before any swap | refuses: nothing kept |
| `swap` | tree `52458adb`, `direct.cpp` `c666fb63`, the three new binaries in place, the shortcut check passed for 6 calls (3 paths, lean and normal), lock released |
| `swap` again | refuses: the tree is not `5440a94c` |
| `undo --dry` | lists the ten copies; nothing written |
| `undo` | tree `5440a94c`, `direct.cpp` `d2c84495`, the three old binaries back |
| `swap` with a failing shortcut check | undoes itself; the state reads as before the swap |
| `swap` without `DRY_PATHS` | refuses before any check |
| The whole run | the launcher stub was never called without a path (a marker file would show it) |
| `swap` under a foreign lock line | refuses; the foreign line stays |

Not covered by the stand-in: the real `pgrep`, the real launcher's dry mode and its printed lines, the box's file system (rename over a busy
binary), the lock's link step on the box's file system.

## Limits

- The cut was written without a compiler for the unit; the box's build (0 errors) and the three smokes are its test.
- "No path reaches it" was read from the source. Group c rests on the ignored-words table having been applied before
  every reader, which the lost-word lists of both builds agree with.
- One run per title and binary in the smokes; the only A/B is the second title's lean one (two runs each).

## The export step's stand-in run (laptop)

A clone of the repository at main's commit as the checkout; as the export, main's backend with the box's older build
file, two test files removed and the removed test added back.

| Case | Result |
|---|---|
| `check` | sources, headers and policy equal (83 files); lists what the step brings (2 new, 1 changed, 1 gone on main) |
| `export` | the export is main's backend with `CMakeLists.txt` `a58f5804` and a line naming the commit; the old one kept |
| `export` again | refuses: an export step ran already |
| `undo` | the kept export back (`430baefe`) |
| `check` with one source file changed in the export | stops and names the file with both md5s |
| `check` with another commit | stops |

Not covered: the build and run of main's unit tests and the archive comparison (they need the box's toolchain; the
stand-in ran with them switched off).

## The second title's hang of 2026-11-29 on the cut-1 text

The seams chain's normal run of the second title (binary `a604404c`, cut 1's text) hung at 432 s: a submission timed
out, then the kernel's GFX ring timeout and a reboot. The reading is in `../E-RESULTS.md`, "Correction (2026-11-29)":
a hang of the same shape happened the day before on the shared lean build; nothing in the record ties it to cut 1,
whose edits in live submit and wait code are constants equal to what the removed readers returned; the cut-1 text
ran this route clean seven times before it. It is recorded here because it happened on this bake's text: the bake
does not remove this defect and is not shown to cause it.

## The kit with parts and a pins file: the stand-in dry run again (2026-11-29)

The swap and the undo no longer carry pins; they read `pins0448.inc` and stop while a binary pin is not filled in.
The swap also puts the bake's new export file in place (`be-new/include/bc5/post_rule.hpp`), and the undo removes it.
The stand-in run of `dryswap0448a.sh` with all four parts: every case as before (check; swap to tree `9c381f7e`;
second swap refused; undo --dry, which now also lists the export file to remove; undo back to `5440a94c`; a failing
shortcut check undone; a foreign lock line refused; no call of the launcher without a path; a swap without
`DRY_PATHS` refused). Output in `dryswap0448a.out`.

## Patch 0004 is a kit file, not a file of the repository (2026-11-29)

A unified diff quotes the lines it removes. Cut T removes the title table and the menu's comparison, so the patch of
the whole bake holds title ids and a game name in its removed lines, which the repository's naming rule does not
admit in a new file. Therefore:

- `main/backend/kytyplus-patches/0004-bc5-bake0448.patch`, `series` and `TREE-DIFF` are made by `mkbake0448.sh` and
  are not in git (a `.gitignore` beside them says so). The patch is pinned by its md5 in `pins0448.inc` (`P4`), and
  the swap refuses any other file.
- **For main, the bake's commit regenerates the series' patches from the swapped tree**, in the form stage 1 of bake
  2 used, instead of adding a fourth patch: the removed lines then leave patches 0001 and 0003 themselves, so main's
  patches lose the title table's ids rather than gaining a patch that quotes them. `TREE-DIFF` gets the new value
  (`9c381f7e` for all four parts).
- The pieces of the bake that are in git: the cut scripts, `backend-direct.patch` (no id in it), the post rule's
  header and test, `pins0448.inc`, the swap, the undo, the export step.
- `dryswap0448a.sh` needs the patch made first (`mkbake0448.sh`); the copy handed to the top session for the box is
  outside the repository.

## The main-side step: the series regenerated with the bake folded in (`regen0448.py`; 2026-11-29)

`python3 -I regen0448.py <KytyPlus clone> <main's backend/kytyplus-patches> <the bake patch> <expected tree diff> <out dir>`

- It replays main's series on the base commit and checks that it reads the recorded tree diff (`5440a94c`), applies
  the bake patch and checks that the result reads the expected one (the box's swapped tree: `NEW_T` of
  `pins0448.inc`).
- It folds each file the bake changes into ONE patch of the series: the section becomes the diff from the file's
  state before that patch to its final state. For the two files of cut T (`switch_defaults.hpp`,
  `settingsOverlay.cpp`) that is the FIRST patch that touches the file, and any later patch's section for it is
  dropped, so that no patch holds the title table's lines at all; for the other five it is the last patch that
  touches the file. Every other section of every patch stays byte for byte.
- **The proof:** the base plus the regenerated series, applied as `tools/scripts/kytyplus-tree.sh` applies it,
  reads the expected tree diff, and the seven files are the swapped tree's byte for byte. It writes the new
  `TREE-DIFF`.

**Run on the laptop** (the rebuilt live tree, all four parts):

| | Before | After |
|---|---|---|
| `0001-bc5-lle-agc.patch` | `d45618c6` | `01331b1f` (five files folded in: the defaults header, the settings overlay, `audio.cpp`, `libAmpr.cpp`, `libNpCppWebApi.cpp`) |
| `0002-bc5-reimpl-agc-psml.patch` | `b54b7928` | unchanged |
| `0003-bc5-bake2-stage1.patch` | `fd549382` | `a19d4797` (the unit and `atrac9_decoder.h` folded in; its section of the defaults header dropped) |
| Tree diff | `5440a94c` | `9c381f7e`, equal to the bake patch's on the live tree |

- **The added-lines check on the regenerated patches against main's: total 0** (759 lines in, 314 out over the
  three files).
- That needed one more thing in cut T. The first regeneration counted 1: the defaults header named the table's title
  by its id in two comments, and folding moves such a line from one patch to another, where it counts as added.
  `mk0448t.py` now rewords both comments in place (no line added or removed), so the header holds no title id at
  all. This changes the header's pin (`716a58d0`), the bake patch (`cf1dd552`) and the tree diff (`9c381f7e`); the
  compiled code is the same, the comments are not.
- What the fold costs: the history of which bake changed those seven files is no longer readable from the patches
  alone (0003's change of the defaults header now sits in 0001). The experiment records keep it.
- The step is run on the laptop with a clone that holds the base commit; the expected value must be the one the
  box's swapped tree reads after the swap, so the proof ties main's commit to the box's tree.

## The pins after the fix of cut W (2026-11-29, about 02:45)

The combined build stopped on the box in cut W's unit (a flag removed with the -EFAULT retry and still used three
times; `../kit/mk0448w.py` `7601007a` is the fix). The unit of the bake changes, and with it everything made from it.
The kit was made again with `mkbake0448.sh` from the rebuilt live tree; these replace the values written above:

| | Before the fix | After |
|---|---|---|
| The unit, parts a t w p | `c4538380` | `1c8aea6c` |
| The bake patch (`0004-bc5-bake0448.patch`, not in git) | `cf1dd552` | `9fa057ed` |
| The tree diff after the swap (`NEW_T`) | `9c381f7e` | `98129c0b` |
| `pins0448.inc` | `dc69f21f` | `61fc08a7` (binary pins still to fill) |
| Regenerated `0001-bc5-lle-agc.patch` | `01331b1f` | `01331b1f` (unchanged: the unit is folded into 0003) |
| Regenerated `0003-bc5-bake2-stage1.patch` | `a19d4797` | `57ed6524` |

Unchanged: the other six tree files' pins, the backend patch `b43c9ded` (`direct.cpp` `d2c84495` -> `c666fb63`),
`post_rule.hpp` `49d9ca66`, the swap and undo scripts, `regen0448.py`.

- The stand-in dry run again with the new pins: every case as before (`dryswap0448a.out` is the new output; it
  differs from the old one in the three values and the clock times only).
- `regen0448.py` again: the live series reads `5440a94c`, with the bake `98129c0b`, the regenerated series reads
  `98129c0b`; the added-lines check on the regenerated patches against main's: total 0 (782 lines in).
- A swap must use this `pins0448.inc`; the one made before the fix names a unit that does not compile.

## The bake becomes a + t + p (2026-11-29, about 03:20): cut W is out of this swap

The combined build with cut W failed its second-title lean smoke at 146 s: a dcb's wait that had not been served
within 20.6 ms ended the run, as cut W makes it. The top session's decision: the bound is hiding a missing writer
that has to be found first (`../kit/CUT-W.md` keeps the cut as the target); tonight's swap carries cuts 1, T and P.
The kit was made again with `PARTS="a t p"`; these values replace the ones above for this swap:

| | Parts a t w p (not swapped) | Parts a t p |
|---|---|---|
| The unit | `1c8aea6c` | `49237a33` |
| The bake patch (not in git) | `9fa057ed` | `0b6a8b7b` |
| The tree diff after the swap (`NEW_T`) | `98129c0b` | `424e40ba` |
| `pins0448.inc` | `61fc08a7` | `6c6112a4` (binary pins still to fill) |
| Regenerated `0003-bc5-bake2-stage1.patch` | `57ed6524` | `939acaa3` |
| Regenerated `0001-bc5-lle-agc.patch` | `01331b1f` | `01331b1f` |

Unchanged: the six other tree files' pins, the backend patch `b43c9ded`, `post_rule.hpp` `49d9ca66`, the scripts.
The stand-in dry run with these pins passes every case as before (`dryswap0448a.out` is its output; apart from the
three values and the clock it equals the one before). `regen0448.py`: live series `5440a94c`, with the bake
`424e40ba`, the regenerated series `424e40ba`; added-lines check total 0 (658 lines).

## The a + t + p candidate on the box, and a fault of the A/B table (2026-11-29, the top session's report)

Private build of parts a t p (unit `49237a33`): normal `ff0546ca`, lean `761f783a`, archive `2d7c152a`. Smokes 3 of 3
clean (58.0 / 31.6 / 25.2 flips/s). Lean A/B, shared (S) against private (P), flips/s:

| Title | S | P |
|---|---|---|
| first | 58.41, 57.65 | 58.35, 57.63 |
| second | 31.51, 31.95 | 30.39, 32.17 |
| third, mode p | 25.02, 24.97 | 26.11, 26.66 |
| third, mode q | 18.36, 18.09 | 17.39, 18.47 |
| third, mode r | 18.18, and one run with no figures (below) | 18.34, 18.40 |

- **One S run of the third title's mode r ended with exit 65 at 27 s** (the stock build's start crash, in the
  linker; not the candidate). It has no frame figures.
- **The table printed that run with the figures of the S run before it.** `ab_run` of `../kit/chain0448a.sh` read
  the last frame line of every output file of the same title and side, so a run without a frame line took the earlier
  run's. Fixed (`chain0448a.sh` `d74aaf25`): each row reads its own run's file alone, says "no frame figures in this
  run" when there are none, and names the file. The row of that run in the box's `dc-ab3.txt` is wrong as printed;
  the table above is the corrected one. The other rows each had a frame line of their own.
- The differences are inside the run-to-run spread on every title; the bake shows no cost and no gain in lean.

## The order of the swap and the main-side steps for a + t + p

1. Box: fill `NEW_N`, `NEW_L`, `NEW_A`, `CAND_DIR` in `pins0448.inc`; `swap0448a.sh check`; `swap0448a.sh swap` with
   `DRY_PATHS`.
2. Laptop: `regen0448.py` with the bake patch `0b6a8b7b` and the expected tree diff `424e40ba` (it must give 0001
   `01331b1f`, 0003 `939acaa3`); main's commit: the two regenerated patches and `TREE-DIFF`, the backend patch on
   `backend/src/direct.cpp` (`d2c84495` -> `c666fb63`), `backend/include/bc5/post_rule.hpp` (`49d9ca66`),
   `backend/tests/post_rule_test.cpp` (`6750a1b2`), and the test's name in `backend/CMakeLists.txt` (with
   `tests/post_rule_test.cpp` added after `tests/reg_catch_test.cpp` on the same line the file reads `d6ece649`).
   No fourth patch and no new series line: the bake is folded into 0001 and 0003.
3. Box: a checkout of the repository AT that commit; `export0448a.sh check` then `export` with it, and with
   `CMAKE_PIN` set to the new build file's value, since the test's line changes the pinned `a58f5804`. The export
   step cannot run before main has the commit: its identity rule compares the swapped export's `direct.cpp` and the
   new header with main's.

## The swap is done: bake 0448a (a + t + p) is the shared state since 2026-11-29 06:28 (the top session's report)

- Before it: the soak of the private lean, 6 of 6 clean.
- The swap's last line: tree diff `424e40ba`, the export's `direct.cpp` `c666fb63`, normal `ff0546ca`, lean
  `761f783a`, archive `2d7c152a`; the shortcut check passed for 6 calls.
- Main (private): the bake commit `f6f7604a`, with the series regenerated (no fourth patch) and the state paragraph.
- The export step, from a history-free tree of that commit's `backend/` and `tools/` (a local commit of its own on
  the box), with the build file's new value `d6ece649`: main's unit tests on the new export PASSED (the first compile
  of the new post-rule test); an archive built from the new export has 37 members equal to the shared `2d7c152a`.
- The public pass was running at the time of the report; its result is not in this record.
- **The shared state as exp 0439's build script prints it, from now** (`BASE_PINS` for every kit):
  `patch 424e40ba normal ff0546ca lean 761f783a archive 2d7c152a swd 716a58d0 unit 49237a33 vout 11f5e977 ajm 44e01c8b a9 3a76afd1`
  (`vout` and `ajm` are not touched by the bake; `a9` is the bake's.) The values written earlier in this record for
  the state after the swap (`52458adb`, `6c191c41`, `20a9663f` and the binaries beside them) were part a alone and
  never became the shared state.
- Undo, in this order: `export0448a.sh undo`, then `undo0448a.sh` in the kit directory.
- Kits pinned to the unit before the swap (`b479b513`) or to part a alone (`6c191c41`) refuse now. The census chains
  are rebased as `../census/dechain448v4b.sh` and `dechain448v5b.sh` (unit `49237a33` only).

## After the swap: the shared build directories hold objects older than the tree (2026-11-29, about 06:45)

The swap replaced the three binaries and the sources; it did not rebuild the shared build directories (said above
under "The shared build directories are not rebuilt"). What that means was not carried into the kits and cost two
builds on the box:

- exp 0439's build script compiles the units it is given and links every other unit from the shared build
  directory's objects. For the units the bake changed those objects are from before the bake.
- The census builds v4b and v5b stopped at the build: the normal binary gained three words cut 1 had removed
  (the session-version, pad-property and rumble-fallback switches), from the old objects of `audio.cpp` and
  `libNpCppWebApi.cpp`. The words check caught it only because those objects hold words the shared binary no longer
  has.
- `settingsOverlay.cpp` (cut T's second file) was just as stale in those builds and in the cut-2 build started on
  the new base (the chain passed it as a unit only with `T448`, which the new base refuses). Its old object holds no
  switch word, so no check saw it. A binary of that build is not the shared tree plus its cut.

**The rule until a bake rebuilds the shared directories:** a private build is the shared tree only if it compiles
every unit the bake changed. From the bake patch: the unit, `libAmpr.cpp`, `audio.cpp`, `libNpCppWebApi.cpp`,
`settingsOverlay.cpp`, and through the two headers `ajm.cpp` (`atrac9_decoder.h`) and `main.cpp`
(`switch_defaults.hpp`). exp 0439's standard units cover the unit, `ajm.cpp`, `main.cpp` and `libAmpr.cpp`; the three
others must be named as extra units by every chain: `src/libs/audio.cpp`, `src/libs/libNpCppWebApi.cpp`,
`src/graphics/presentation/settingsOverlay.cpp`. Rebuilding the shared directories would change the shared binaries
and is a bake of its own.

What was changed: `../kit/prep0448a.sh` takes the overlay into the inputs on the new base and `../kit/chain0448a.sh`
stops when either build gains a word it does not add itself, and runs the title-id check of the built tree on the new
base; `../census/dechain448v4c.sh` and `dechain448v5c.sh` name the three units and require the gained words to be
exactly the census words. A stale object that holds no word of its own is still invisible to the words check: the
unit list is the protection, the check is only a second line.
