# 0448: the switch words of the lean build, sorted (2026-11-28)

**The question** (the top session): of the 523 "switch words" counted in the shared lean binary, which are behaviour
words, which are diagnostic words still readable in lean and through what, and which have no reader.

**The answer in one line: the lean binary holds 105 switch words, not 523.** The other 417 word-shaped strings are
names of C++ constants, present as debug-information names.

Sources: the build script's own filter over the strings of the private binaries of the dead-code cut (lean 522 words,
normal 647; one word fewer in lean than the shared build, the cut's own), and a line-by-line reading of the source
(every quoted `BC5_...` / `KYTY_BC5_...` word in the files the series changes and in the backend, with the lean guard,
the three reading macros and the defaults header followed). Line numbers: the live tree (`AGC` =
`src/libs/bc5LleAgc.cpp`).

## What the 522 word-shaped strings of the lean binary are

| Kind | Count | How it was told apart |
|---|---|---|
| Switch words (a quoted name in lean-compiled source) | 105 | Each is in the source scan's lean-visible list |
| Names of constants | 417 | Each occurs in the source only as an identifier, never quoted: 417 of 417 are `constexpr` constants of the system-library code (record sizes, error codes, limits, the fix-item bits; most in the network-platform, USB, dialog, camera, audio and tracker libraries). They are in the binary because it carries debug information, which keeps identifier names as strings |

- The count the build script prints at each bake ("the lean word count") therefore measures mostly constant names.
  A count of switch words needs either a binary without its debug sections (the same filter over
  `objcopy --strip-debug` output, or over the read-only data section alone) or the filter joined with the source's
  quoted names. Proposed for the build script; nothing else changes.
- The same holds for the normal binary's 647: the 417 constant names are in it too; its switch words are 230.
- The "BC5 texts" column of the chain's size table counted these names as well. Corrected reading of that table:
  lean holds 105 switch words and at least 285 other BC5 texts (messages and format strings); normal holds 230 and 494.
  The lean binary's text section being 1.8 % smaller than the normal one's is unaffected.
- 21 words the source scan expected in lean are **not** in the binary: the 15 names of port pack 1 (evaluated at
  compile time, as its header says), three words behind the lean-or macro, one behind a build option, one the
  dead-code cut removed, and the backend header's copy of `BC5_DIRECT_START_STATE_SKIP` (its reader is not in the
  lean link; not followed further).

## The 105 switch words of the lean binary, by class

| Class | Count | What they are |
|---|---|---|
| Rows of the defaults tables | 59 | `kSoft` 19, `kGeneric0442` 28, `kDefaults` 9 (the rows outside the lean guard), `kTitleDefaults` 3 (the per-title rows bake 0439n removes). Behaviour |
| Configuration | 20 | Paths, input, pad, menu, users, the choice of BC5's own modules, the two heap-name lists, the deferred-flip word |
| Always-on experiment gates | 14 | On unless "0", set by nothing (README row C30). Behaviour, for the dead-code cuts |
| Diagnostic words | 8 | The list below |
| Off arms and leftovers | 4 | `BC5_DIRECT_EAGER_GPU_WRITE`, `BC5_0439_PASS_CONTEXT_CONTROL`, `BC5_DIRECT_WAIT_MS`, `KYTY_BC5_TITLE_DEFAULTS` |

## The eight diagnostic words in the lean binary, and through what each is read

| Word | Read through | Where | What neutralises it in lean today | What removes it |
|---|---|---|---|---|
| `BC5_DIRECT_JOURNAL_QUIET` | a plain `getenv`; also a `kSoft` row | AGC:1786; `switch_defaults.hpp:129` | Nothing: set to 1 and read; the journal it quiets does nothing in lean | The journal out of lean (cut 1) is not enough: a test seam also calls its gate (AGC:1866). It goes with the seams' cut; then the row goes under the lean guard |
| `BC5_DIRECT_DRAW_ARGS_JOURNAL` | a plain `getenv` in the backend | `backend/src/direct.cpp:664` | Taken out of the environment at start in lean | The backend's lean archive |
| `BC5_REG_CATCH` | a plain `getenv` in the backend | `backend/src/reg_catch.cpp:60` | Taken out of the environment at start in lean (`src/libs/bc5Reimpl.cpp:133-141`) | The backend's lean archive |
| `BC5_REIMPL_FW_COMPARE`, `BC5_REIMPL_FW_DATA`, `BC5_REIMPL_FW_DIR` | the backend's re-creation code | `backend/src/reimpl/data_source.cpp:40-41` | The same lean block | The backend's lean archive |
| `KYTY_BC5_MAP_RECORDS_CHECK_MS` | a helper call | AGC:2573 | Its thread runs only in a mode lean never has | The map-records block under the lean guard |
| `BC5_DIRECT_SKIP_PGM` | a helper that reads a list | AGC:15410 | Nothing: set by nothing; it would drop dispatches by program address | Delete it in both builds |

Five of the eight live in the backend.

## The backend's lean archive (decided by the top session, 2026-11-28): the plan

**Why.** One archive serves both builds, so the backend's diagnostic words, its register catcher, its draw-arguments
journal, its count compares and its per-submit timing reach the lean binary, and lean can only take the words out of
the environment at start.

**The change, in three places:**

1. `backend/CMakeLists.txt`: an option `BC5_LEAN` (off by default) that adds the compile definition `BC5_LEAN=1` to
   the archive. The backend's sources then guard their diagnostics as the unit does (`reg_catch.cpp` whole; in
   `direct.cpp` the word readers, the journal and count branches, the summary lines and the timing fields; in the
   re-creation code the firmware-compare reader).
2. `tools/scripts/bc5-build.sh`: a second backend build directory for the lean archive, configured with
   `-DBC5_LEAN=ON` and built only when the lean emulator is built; the lean emulator is configured with
   `-DKYTY_BC5_BACKEND_BUILD=` that directory, the normal one as today. `bc5-install.sh` and the bake build scripts
   that take "the shared archive" need the same pair.
3. **A guard against mixing.** If a result struct loses its timing fields in lean, the header's layout differs
   between the two builds; a lean emulator linked against the normal archive would then misread it silently. The
   archive exports one symbol whose NAME carries its kind, and the unit references the name of its own kind, so a
   mismatch fails at link time. This is needed before any field is guarded.

**What it costs in build time.** One more configure and compile of the backend: 37 source files against the
emulator's several hundred. The script already prints the time of each step; the first build with the option gives
the number. Not measured here. For a bake that changes backend units through the private-archive path, those units
compile twice.

**Order.** (a) the option, the second directory and the link guard, with nothing guarded yet: both archives must then
be byte-identical in their objects, which proves the plumbing; (b) the word readers and the catcher under the guard;
(c) the timing fields and the clock reads, with a lean A/B.

### Step (a), written (2026-11-28): inputs, not built

| Piece | Where | State |
|---|---|---|
| The option `BC5_LEAN` (off by default; a PUBLIC compile definition) | `backend/CMakeLists.txt` | In the tree of this branch |
| The kind symbol: `bc5_backend_kind_normal` or `bc5_backend_kind_lean`, one per archive, and `BC5_BACKEND_KIND` for a host | `backend/include/bc5/backend_kind.hpp`, `backend/src/backend_kind.cpp`, a test in `backend/tests/backend_kind_test.cpp` | In the tree of this branch |
| The second build directory `backend-ubuntu-lean` beside `backend-ubuntu`; the lean emulator is configured against it; each archive is built only when its emulator is | `tools/scripts/bc5-build.sh` | In the tree of this branch |
| The proof, object by object | `tools/scripts/backend-kinds-check.sh <normal dir> <lean dir>`; the build script prints its last line in its report | In the tree of this branch |
| The unit's reference to the symbol of its own kind | `kit/mk0448b.py` (4 lines after the unit's backend includes) | A kit script, **not applied** |

- Nothing in the backend is under the guard. Expected line of the check on the box: `1 of N objects differ: backend_kind.cpp.o`.
  Any other object in that list means the definition alone changes a unit, and is read before step (b).
- **The unit's reference must not be baked before every script that links an emulator takes the pair.** With it, a
  lean emulator does not link against the one shared archive. The bake build scripts of the running experiments hand
  both emulators the same archive (or one private archive); they need the lean archive for the lean link first.
- The build script's change alone is safe with those scripts: it only adds a directory, and while nothing is guarded
  the lean archive behaves as the normal one.
- Checked off the box: both forms of `backend_kind.cpp` pass the backend's warning set as syntax; a stand-in host
  with the unit's reference links and runs against the archive object of its own kind and fails to link against the
  other, naming the missing symbol, in both directions. Not checked off the box: the CMake configure, the build
  script's new loop beyond `bash -n`, the byte identity (the laptop's object format carries a time stamp), the build
  time. The build script now prints the seconds of each backend build.

## The lean bake's next cuts, in order

1. The 73 test seams out of lean (then `BC5_DIRECT_JOURNAL_QUIET`'s row under the lean guard).
2. `BC5_DIRECT_SKIP_PGM` deleted in both builds.
3. The map-records block under the lean guard.
4. The backend's lean archive, steps (a) to (c).

Not lean cuts, because they are behaviour: the 14 always-on gates and the 4 off arms (dead-code cuts, each with its
old path), the 3 per-title rows (bake 0439n).

## Limits

- The 105 and the 417 are exact for the private lean binary of the dead-code cut; the shared lean binary has one more
  switch word (the one that cut removed).
- A word's class was set by its reading macro and its place in the defaults header, then by hand for the
  configuration, gate, off-arm and diagnostic lists. The readers' bodies were not all read.
- The 285 "other BC5 texts" were not sorted.
