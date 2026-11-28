# 0448, phase 2: plans after the top session's answers (2026-11-27 night)

Nothing here has run. Row numbers (A9, C1, ...) are those of `README.md`. Line numbers are those of the rebuilt tree
(series + 0004), as there.

## The answers this plan follows

- The shared builds stay correct on the stock kernel. The host's wait layer is the stock path, to be shrunk bound by
  bound where a count is zero or a GPU-side form works on stock; it is not removed "after the module".
- "Lean carries no diagnostics" is met in the binary: a null gate at run time does not meet it. Its own mechanical bake,
  lean only; the normal build keeps its diagnostics and test seams.
- Dead code goes in one "no behaviour change" bake after 0439n, one commit per group. Anything whose unreachability
  rests on a launcher never setting a word is not in it.
- The stock env-word group runs as one box-side unit after exp 0439's 0439n chain, without repeating that chain's runs.
- A setting the user chooses per game in the menu may stay as a feature; the CPU rewriting GPU-written timestamps to
  implement it is the defect.

## 1. The stock unit: `kit/ck0448.sh`

One file, to be copied to the box's exp 0448 work directory by the top session. It calls exp 0439's two runners
(`za114.sh`, `zs114.sh`), so every run gets its own working directory, read-only save copies, the box lock line, and
ends at a GPU kernel line.

| Step | Runs | What it decides | Box time |
|---|---|---|---|
| `census` | 4 normal runs: first title (route), second title (route, RT on, 60-fps mode), third title in Performance and in Ray Tracing (no run with the replay rule's word: bake 0439t is withdrawn) | Rows A9-A12, A15, the new row A0 and the `-EFAULT` retry: soft-CP timeouts by marks and by buffer kind; replays in full after a failed submission, by kind; submit lines FAILED, timed out, REFUSED; lines left by the CPU wait, the went-ahead piece, the broken cycle, the two-ring poll, F16, F18, the flip-label clears, the resync, slow posts, the 10-s release. Also README section D rows 1 and 3 | about 25 min |
| `counts` | at most 1 normal run, second title | Rows A4, A5, only for a word the 0439n verdict keeps on or stops on: "a third value" and "refused at least one dispatch" | 0 or about 10 min |
| `pack` | per title 4 lean runs (control, arm, arm, control) and 1 normal run with the arm; the second title has one more lean run to warm its cache | Rows B17 and B18: `BC5_DIRECT_CS_PREFIX=0` and `BC5_DIRECT_DMA_SYNC_LABEL=0` as one arm | about 1 h 40 min |
| `one <WORD>=<value>` | the same for one word | The bisect, by hand, only if the pack differs | about 1 h 40 min per word |

- **Not repeated from the 0439n chain:** the on/off of `BC5_DIRECT_AMM_PRT`, `BC5_DIRECT_GPU_CHECK_PRODUCT`,
  `BC5_DIRECT_SHADOW_LABELS` (rows A4-A6), of `BC5_DIRECT_EAGER_GPU_WRITE` and `BC5_0439_PASS_CONTEXT_CONTROL`, and of
  the chained-piece flip-label waits (row A11's piece arm).
- **A later arm, `flip`, never part of `all`** (the top session's word): `BC5_DIRECT_FLIP_DEFER` the other way round
  on each title (row A13). The launchers decide that word themselves, so the arm runs through derived copies made in
  the unit's own directory, never the maintainer's files: the run environment with that one line set to 0 (first and
  third titles, handed over as `BC5_RUN_ENV`); the package launcher with its one unset line made a no-op, read by a
  copy of `zs114.sh` that names that base (second title). Each copy is refused unless exactly the expected lines
  differ (1, 1, and as many as the runner names the launcher) and it parses. Lean control / arm / arm / control per
  title, about 1 h 15 min. It gives flips/s only: whether the second title's menu glyphs survive a deferred flip (the
  reason the launcher unsets the word) is for eyes. Checked off-box on stand-ins, and the runner's substitution on the
  real `zs114.sh` text (3 lines named, 3 changed, parses). Not checked: that the first title's launcher takes the
  word from a `BC5_RUN_ENV` file unchanged on the box.
- **Refusals before anything starts:** the pinned module loaded; a GPU kernel line already on the boot; exp 0439's
  chain unit still active; the box lock held; less than 80 GB free; the shared binaries, the runners or the third
  title's directory missing; a second copy of the unit (an flock on the unit's own file).
- **Locking.** The runners write and clear the box lock line per run, and wait while it is held, so the unit cannot
  hold that line across runs. The unit's own exclusion is the flock. A lock line a killed runner leaves is cleared on
  every way out of the unit.
- **Stops.** After every step and title: a GPU kernel line ends the unit; the table records after which run.
- **Table.** `raw/e448-table.txt`: each row names the step, the title, its graphics mode, the build's md5, the words
  and the result; a header line per invocation names the boot, "stock" and both builds' md5.
- **The third title's words.** On the shared builds it runs with the kit's stock words; the unit reads that list from
  exp 0439's own script (one source). `E448_T3W=""` runs it on the plain path once the shared builds allow it;
  `E448_LEAN` / `E448_NORMAL` point the unit at other binaries.
- **Checked off-box:** `bash -n`; a stand-in run with a fake home, stub runners and stub system commands
  (`E448_DRY` is passed to the runners as their own dry word). It showed the order of runs and words, the table rows
  from sample journal lines, the five refusals and the lock clean-up. Not checked: anything on the box itself; the
  census patterns against a real journal (they are taken from the journal's format strings in the code:
  AGC:1068, 8930, 8944, 9734, 9742, 9944, 15151, 15863, 14347, 1552).
- **What the census cannot see.** It counts lines the normal build writes. A bound that leaves no line (the 2-ms
  pending poll, the 8-ms split poll's four outcomes, which are counters) needs the counters' own journal line, if the
  build prints one, or build B4.

## 2. The "no behaviour change" bake (after 0439n): three commits

Proof for all three: the det tests; the backend's unit tests; one smoke per title in lean and in normal on stock; for
the lean binary, a disassembly compare of the submit and flip functions before and after where it is cheap.

| Commit | Holds | Why no path reaches it | Not included |
|---|---|---|---|
| 1. The fence-timeout recovery and the label-reset family | AGC:11419-11460 (sleep, reopen, rebuild); the `g_recovering` flag and its two polls (AGC:14239, 14881); `m11_*` (AGC:4741-4783, 9295-9440) with its calls (AGC:6987, 11021, 11460, 14295) and seams; `rl412` (AGC:9307-9325) | The fault record is `[[noreturn]]` and runs unless `BC5_FAULT_RECORD` is "0"; the binary itself takes that word out of the environment at start (`kIgnored`, SD:210, 373-375); lean reads a null. `m11_on` returns a constant | The device-generation counter where a failed (not timed-out) job still uses it: read each use first |
| 2. Blocks behind a constant gate | The guardian except its ledger (AGC:4926-5522, by `cfg()`'s null arguments); acb-inherit (AGC:7837-8230, a literal null); the seven exp-0380 arms of the backend (D:112-135 and their code in `indirect_check.cpp`); the meshlet sample and the flush / serial arms; map-rule and PRT-background remnants (AGC:1969-2011); the soft-CP catchers REWIND, DROP, SUBMIT_EOP_EVENT (AGC:573-575 and their bodies); unreferenced functions (`forget_step`, the zero-scan hooks AGC:3403-3512, four helpers of `sync_fast.hpp`, `set_ring_deps`); the set-buffer test hook (a compile-time 0); port pack 1's old paths (`BC5_P1` is constant true) | The gate is a constant or a null literal in the source, or nothing references the function | A block shared with live code (acb-inherit's helpers that the CS prefix uses): split it first |
| 3. The readers of ignored words | AGC:6704-6711, 7711-7720 (then `prefix_all()` and its constant tests), 11137-11144, 14209-14212; `libAmpr.cpp:2605-2608, 2624-2631, 3152-3161`; `audio.cpp:474-477, 746-752`; `atrac9_decoder.h:438-444`; `libNpCppWebApi.cpp:1090-1096`; D:674-677; the two rows with no reader at all | `Apply()` unsets every `kIgnored` word before any reader runs (SD:373-375), in both builds | Nothing |

**Kept out of this bake, because a word's value decides them** (each needs its on/off run or the lean bake):

- the PFP_SYNC_ME inserter and the legacy nested-buffer survey (reachable with `BC5_DIRECT_GPU_CHECK=0`,
  `BC5_DIRECT_IB_CHAIN=0`);
- the forced tables' off branches (reachable through `KYTY_BC5_DIAG_UNFORCE` in the normal build);
- the 19 always-on experiment gates of row C30 and the off-and-unused words (a private launcher on the box may set one:
  not read);
- the older end-of-pipe event path (`BC5_DIRECT_AGC_EOP_IDENT`), the unmap waits under `BC5_DIRECT_UNMAP_NOWAIT`;
- `kTitleDefaults` and its machinery (the 0439n chain's verdict first).

## 3. The lean bake (lean only; the normal build unchanged)

- **Measure before and after:** the lean binary's switch-word count (the `strings` count the project already reports
  separately), its size, its `.text` size; the count of `journal(` call sites and of `fprintf(stderr` statements the
  preprocessor leaves in the lean unit; lean A/B on three titles, order A B B A.
- **Form.** `#ifndef BC5_LEAN` around whole blocks and their call sites, one tag per block, largest first:

| Tag | Block (README row C8 / C25) | About |
|---|---|---|
| L1 | Fast-launch crumbs, flush catchers, meshlet sample and their seams (AGC:11543-13532) | 1,990 lines |
| L2 | Exp 0412's catchers and the guardian's ledger (AGC:3326-3513, 3717-3805, 5722-6148, 6244-6450) | 900 |
| L3 | Draw journal, render-target dump, capture and dumps | 950 |
| L4 | Timeout layout, dispatch count, the probe's helpers (AGC:13570-14120) | 550 |
| L5 | Frame stat, frame profile, load stat (AGC:14122-14530; `load_stat.hpp`) | 550 |
| L6 | Map records, the anonymous-sync compare thread, the maps check thread (AGC:2464-2800, 4351-4520) | 500 |
| L7 | The journal itself and its quiet machinery (AGC:1696-1934), then its 297 call sites | 260 + sites |
| L8 | The 73 test seams | 500 (300 inside L1) |
| L9 | Start-up `stderr` lines outside any guard (about 160 statements over five files) | 160 |
| L10 | The backend: a lean form of the archive (the register catcher, the draw-args journal, the count compares, the timing fields) | 250 + fields |

- **Per-submit clock reads that go with it:** about 10 in the host's submit (AGC:14880-14882, 14907-14908, 14975,
  14977, 14989, 15000, 15007, 15735) with L5 and L7; 2-3 at the flip (AGC:17284-17289) with L5; about 20 `now_ms()`
  reads in the backend's submit (D:1251, 1326, 1340-1346, 1366-1367, 1503-1504, 1538-1564, 1643, 1723, 1738, 1800,
  1806, 1818, 1842) with L10. Their only readers are the stat, profile and journal lines. (Sub-agent's reading; each
  site is checked again when its tag is cut.)
- **One decision inside it:** L10 needs two backend archives (a lean one and a normal one), where the project has one
  for both builds today.
- **Order of risk:** L1-L6 and L8 are blocks with a single gate each; L7 touches 297 lines and goes last, by script,
  with the det tests after each file.

## 4. The timestamp scale (row A14): where to read it

- **File.** The running title's own input configuration: `<menu directory>/titles/<TITLE_ID>/input.cfg`, where the menu
  directory is what `KYTY_BC5_MENU_DIR` names; it is seeded from the shared file `KYTY_BC5_INPUT_CONFIG` names on the
  title's first start (`src/graphics/presentation/window/hostInput.cpp:676-684`). The shared file may also hold other
  titles' lines.
- **Key.** One line `RenderScale.<TITLE_ID>=<k>`, k from 0.5 to 4, written with two decimals
  (`hostInput.cpp:546-558`, 415). A plain `RenderScale=` without a title is read and ignored (`hostInput.cpp:542-543`).
- **Effect.** Applied at start and from the menu's Video tab (`hostInput.cpp:731, 1028`;
  `settingsOverlay.cpp:863-876`); the value multiplies every GPU timestamp of a finished job from the CPU
  (AGC:14310-14316) whenever it is not 1 (AGC:15923).
- **Read on the box:** `grep -rn '^RenderScale\.' <menu directory>/titles/*/input.cfg <the shared input.cfg>`.
- **Read on the box by the top session (11-27 night):** the second title 1.00, the first title's run-time id 1.70,
  `UNKNOWN` 1.70, no line for the third title, the same in the shared file and the three per-title copies. So the
  feature is in use, by the maintainer's own choice for the first title. Row A14 is reclassified in the README's
  "Corrections after the verdict": his setting, implemented by the defect class; not removed by a build; the open
  question is a form that does not overwrite what the GPU wrote.

## 5. Still waiting

- The private kit's code (the XQ words, the exit drain and ladder, the present's wait for the decompress, the chain-walk
  cache, the EOP flip): to be audited after the top session's like-for-like figures (private lean against shared lean,
  Performance, stock).
- The pinned-ring group: after the maintainer is back.
