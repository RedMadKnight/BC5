# 0448: the backend lean archive, step (a), as a box-side unit

**What it proves:** that the second archive is plumbing only. With nothing under the lean guard, the lean archive must
be the normal one object for object except the unit that names its kind, and an emulator of one kind must not link
against the archive of the other.

| File | What | md5 |
|---|---|---|
| `lachain448.sh` | The unit | (printed at the commit) |
| `backend-kind.patch` | Step (a)'s three new files (commit f67f3dac: the kind unit, its header, its test), applied to a copy of the shared export | `7ba530ce` |
| `cmake-kind.py` | The build file's four edits, by anchor (the option, the kind unit in the archive's list, the definition, the test in the test list) | |
| `backend-kinds-check.sh` | The object comparison (the copy of `tools/scripts/backend-kinds-check.sh`) | |
| `host-kind.cpp` | A stand-in host with the reference the emulator's unit will carry | |

Copy the five files to `~/bc5-work/exp0448/lean-archive/`, then:

```
systemd-run --user --unit=x448la --collect -p RuntimeMaxSec=3600 --working-directory=$HOME/bc5-work/exp0448 bash $HOME/bc5-work/exp0448/lean-archive/lachain448.sh
```

- CPU only: no emulator, no GPU, no lock taken, nothing shared written; all under `~/bc5-work/exp0448/la`. It refuses
  while an emulator runs or the box lock is held, so that it never builds beside a measured run.
- It needs no `BASE_PINS` and works before and after the swap of bake 0448a (the patch touches `CMakeLists.txt` and
  adds three files; it does not touch `direct.cpp`).
- Result: `~/bc5-work/exp0448/la/la-result.txt`. The lines to read:
  - `built the normal archive in N s`, `built the lean archive in N s`: the build-time cost of the second archive;
  - `normal against lean: 1 of N objects differ: backend_kind.cpp.o`: the proof. Any other object in the list means
    the definition alone changes a unit; it is read before step (b);
  - `normal against the shared archive`: every common member equal means the option leaves today's archive as it is
    (reported, not required: the shared archive was built in another directory);
  - four `host X + archive Y` lines: the matching pairs link and print their kind, the mixed pairs fail naming the
    missing symbol;
  - `backend unit tests`: both kinds;
  - `verdict`.

## Checked off the box

- The chain ran on the laptop up to the end of both builds (configure with the option off and on, the patch applied
  to an archive of main's backend, 41 s and 43 s there without the kernel path). It could not go further there: that
  system names the library differently.
- The rest on hand-made archives of four units compiled with reproducible objects: `backend-kinds-check.sh` printed
  `1 of 3 objects differ: backend_kind.cpp.o` (the other two byte-identical with and without the definition), and the
  stand-in host gave the four expected results (normal+normal and lean+lean link and print their kind; the mixed
  pairs fail naming `bc5_backend_kind_normal` and `bc5_backend_kind_lean`).
- Not checked: the box's toolchain with the kernel path on, the comparison with the shared archive, the unit tests
  with the real test framework.

## What comes after a clean result

The build script on this branch (`tools/scripts/bc5-build.sh`) already builds the pair. Before the unit's reference
(`kit/mk0448b.py`) may be baked, the scripts that hand an emulator "the shared archive" need the lean one for the
lean link: exp 0439's build script and the bake kits. Then step (b): the backend's word readers and its register
catcher under the guard.

## The first run on the box (2026-11-28): the export's build file is not main's

The first form of the kit carried the build file's change as a patch made from main's `backend/CMakeLists.txt`
(`a58f5804`); the deployed export's is `430baefe` and the patch did not apply. Now the three new files come as a patch
and the build file is edited by anchor; on main's file the result is this branch's file byte for byte, and on the
export's file the same four additions land (checked on a copy of the box's file).

**What differs between the two build files** (the box's copy against main's): 24 lines.

| Kind | Lines |
|---|---|
| Comments reworded on main | 10 |
| The ring experiment's tool target (`userdata-rings`) and its link line, on main only | 4 |
| The test list: the export still names `job_arena_fix_test.cpp` (removed from main) and lacks main's four newer tests, the re-created modules' test glob and the start-state table's definition | 10 |

- The archive's own lines (`add_library`, its sources, its definitions and link lines) are the same in both: the
  archives are built from the same list.
- So the difference is not comments only. The export's unit-test program is an older set than main's: a chain that
  reports "backend unit tests: PASSED" on a copy of the export has run the export's cases, not main's.
- For the next bake's export step: the export should be made from main at the bake's commit, tests and build file
  included, and the kit should pin the build file's md5.
- `kit/mk0448d.py` (cut 2, block 2) checks the export's `indirect_check_test.cpp` against main's md5 before it cuts,
  so it stops rather than cut an older test file.

## Step (a) on the box (unit run of 2026-11-29 00:03, chain `88170a54`): passed

| Line | Result |
|---|---|
| The normal archive / the lean archive | built in 8 s / 6 s, 0 warnings each: **the second archive costs about 6 s of build time** |
| Normal against lean | `1 of 38 objects differ: backend_kind.cpp.o` |
| Normal against the shared archive `b5ae2c16` | 37 members equal, 0 differ; only in the new one: `backend_kind.cpp.o`. The option leaves today's archive as it is |
| The link guard | right in all four pairs |
| The unit tests | built in 18 s and 20 s, passed in both kinds (the export's older case set, see above) |

## Step (b): the word readers and the register catcher under the guard (inputs; not built on the box)

`mklb448.py`, applied by the chain with `LA_STEP=b` (outputs in `~/bc5-work/exp0448/la-b`).

| Word | In the lean archive |
|---|---|
| `BC5_REG_CATCH` | `reg_catch::mode()` is an inline constant "off" in the header, so the submit filter and the re-created driver's register load fold their catcher branches. `check()` and `parse_mode()` stay in the archive for the unit tests; a lean emulator refers to neither, so the linker does not take them |
| `BC5_REIMPL_FW_DATA`, `BC5_REIMPL_FW_COMPARE` | the two data switches stay false without a read of the environment; their helper is not compiled |
| `BC5_DIRECT_DRAW_ARGS_JOURNAL` | the device's reader is not compiled and its flag is a constant false, so the journal's branches fold |

- Today the lean emulator takes these words out of the environment at start, so the readers always see "unset":
  behaviour in lean does not change; the readers and the code behind them leave the lean archive.
- `BC5_REIMPL_FW_DIR` has no reader in the backend (it is the host's); the fourth word of that group in
  `kit/LEAN-WORDS.md` is not the archive's to remove.
- **The proof in step (b):** the normal archive must still equal the shared one member for member (now required);
  the lean archive differs in the units the guard reaches (expected: the kind unit, `reg_catch`, `data_source`,
  `direct`, `policy`, `agc_dcb`); the four words occur in the normal archive and not in the lean one. The verdict
  line says each.
- **Checked off the box:** the script applies to main's backend and to cut 1's `direct.cpp` (the anchors are the
  same); 29 units (the catcher, all re-created modules and four more) pass the backend's warning set as syntax in
  both kinds. A first form failed there in lean on an unused helper under warnings-as-errors, and was corrected.
  `direct.cpp` and `policy.cpp` cannot be compiled on the laptop (the kernel path's headers, a generated header).
- **The unit tests in lean:** a test that sets one of these words and expects the reader to see it cannot pass in
  the lean kind. The export's older set has none; main's set has the catcher's test, which calls `parse_mode()` and
  `check()` directly and should pass. The chain reports both kinds; a lean failure there names a test to guard, not
  a defect of the archive.
- Unit line: the step (a) line with `--setenv=LA_STEP=b` and `--unit=x448lb`; six files beside the script now.
- Not in this step, by design: the timing fields and the clock reads of step (c). They change a result structure's
  layout between the kinds, which is what the link guard is for; they come with a lean A/B.

## Step (b) on the box (2026-11-29 00:46, chain `7bc10e3b`, `mklb448.py` `5bfc4b70`): passed

| Line | Result |
|---|---|
| Normal against lean | `6 of 38 objects differ: agc_dcb.cpp.o backend_kind.cpp.o data_source.cpp.o direct.cpp.o policy.cpp.o reg_catch.cpp.o`: exactly the six expected |
| Normal against the shared archive `b5ae2c16` | 37 members equal, 0 differ: step (b) changes no normal object |
| The four words | each once in the normal archive, 0 times in the lean one |
| The link guard | right in all four pairs |
| The unit tests | passed in both kinds (the export's older set) |

`direct.cpp` and `policy.cpp`, which could not be compiled off the box, compiled in both kinds with 0 warnings.
Four of the eight diagnostic words of `kit/LEAN-WORDS.md` are then out of a lean emulator linked against this archive.
Next is step (c), the timing fields and clock reads, which changes a structure between the kinds and needs the unit's
reference (`kit/mk0448b.py`) baked first.
