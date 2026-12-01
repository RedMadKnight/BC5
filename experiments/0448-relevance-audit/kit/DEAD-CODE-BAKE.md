# 0448: the "no behaviour change" bake, cut 1 (inputs for a private build; nothing built yet)

Three files for the box, in the form exp 0439's bakes use: `mk0448a.py` edits copies of the live files,
`prep0448a.sh` refuses any other base and makes the build's inputs, `chain0448a.sh` builds into a private directory,
leaves the shared state as it was, and runs the checks. All three write only under the box's exp 0448 work directory.

**Base:** KytyPlus `f266548` + the series 0001-0003; the unit `bc5LleAgc.cpp` must be `b479b513`. The backend files are
taken from the box's backend export as they are then (after bake 0439n they hold that bake's edits; the script's
anchors do not touch those lines, and an anchor that is not found exactly once stops the script before it writes).

## What cut 1 takes out

Applied to the live files off-box: 335 lines out, 19 in, 30 edits, seven files.

| Group | What goes | Why no path reaches it | Lines (unit) |
|---|---|---|---|
| a | The reopen behind the fault record (12-s sleep, device reopen, state rebuild); the off word of the record; `g_recovering` with its two polls; the label-reset family (`m11_*`, its names, the reopen count in an acb head and in the guardian's defer, `rl412`, the lost-writes list) and its seven test seams | The record is `[[noreturn]]` and its off word was taken out of the environment at start; `m11_on()` returned a constant false | 256 out, 6 in |
| b | `forget_step` | Nothing references it; its word has no reader | 27 out |
| c | The readers of the 14 ignored words become the constant they always saw: three in the unit (the soft-wait bound 8 ms, the compute-ring word, the prefix mode), three in `libAmpr.cpp`, two in `audio.cpp`, one each in `atrac9_decoder.h` and `libNpCppWebApi.cpp`, one in the backend's `direct.cpp`; the table `kIgnored` and its loop in `switch_defaults.hpp` | `Apply()` took every one of those words out of the environment before any reader ran, in both builds | 9 out, 3 in (unit); 43 out, 10 in (other files) |

Group c needs group a (the record's word is among the 14). `--groups` builds with one group less for a bisect.

**Words the binaries lose on purpose:** the three label-reset names (normal build) and the 14 ignored words (normal:
all; lean: the one the backend read). The build script stops on any other lost word and on any gained word.

**Not changed although now constant** (later cuts): the tests on the prefix mode (`prefix_mode() == 1`, `prefix_all()`)
still stand as code around the constant 2; `g_dev_gen` still counts a reopen that cannot happen; the cancelled-job code
(-125) still has its branches.

## What cut 1 leaves, and why

The guardian except its ledger, the acb-inherit modes, the seven exp-0380 arms of the backend (they change
`indirect_check`'s interface and its unit test), the meshlet-sample and flush arms, the soft-CP catchers, the zero-scan
hooks, port pack 1's old paths. Each shares helpers or an interface with live code. This script was written without a
compiler for the unit, so those blocks wait for a build that compiled: one block per build on top of cut 1.

## How it was checked off-box

- **Dry-applied** on copies of the live files (unit `b479b513`, tree diff `5440a94c`, backend `direct.cpp`
  `d2c84495`) in the group sets abc, ab and a; "c without a" and a second application are refused.
- **The script's own tests, on every run:** each anchor found exactly once; each cut within a stated size; after the
  cuts no reference to a removed name is left in any touched file (`m11_`, `g_m11`, `kM11Names`, `rl412`,
  `g_recovering`, `fr412::on`, `bc5_m11_0401`, `forget_step`, the 12 quoted words that had a reader, `kIgnored`); the bracket
  balance of each file's code (comments and literals left out) is the same before and after.
- **`prep0448a.sh`** was run against a stand-in home holding the live files and exp 0439's build script: the seven
  files patched (the unit `b479b513` to `6c191c41`, +9 -292), the pins and the expected lost words printed, the
  derived build script differing from exp 0439's in exactly one line. `chain0448a.sh`: `bash -n` only. Neither
  ran on the box.
- **Not compiled.** The laptop has no Linux and libdrm headers, so the unit cannot be parsed whole here (earlier
  work parsed only parts of it with stand-ins). The first compile is the chain's build step on the box. The smaller
  edits (one or two lines each in five files) were not compiled either.

## The chain's checks

1. prep: the base pinned, the inputs and their md5s printed.
2. The build into the private directory with exp 0439's build script (a copy with one line changed: a lost word
   stops it unless it is in the expected list); the shared state compared before and after.
3. File size and text-section size of the shared and the private binaries, lean and normal.
4. The backend's unit tests built with its own settings (warnings as errors) on a copy of the export with the changed
   `direct.cpp`.
5. One smoke per title on stock through exp 0439's runners, a lean and a normal run each: the first title's route;
   the second title's route (RT on as its save copy has it, the 60-fps mode); the third title in Performance with the
   kit's stock words. A smoke passes when every run ends with exit 0, no fault record is added and no GPU kernel line
   appears.

The unit line is in `chain0448a.sh`'s header. `BASE_PINS` is the shared state at that moment, as exp 0439's build
script prints it.

## Cut 2, block 1 (2026-11-28): inputs on top of cut 1, not built

`mk0448c.py --tags es`, applied by `prep0448a.sh` when `C448=es` (after `mk0448a.py` with all three groups); the chain
then builds into `priv448ac` and writes its outputs to `raw-c`.

| Tag | What goes | Why nothing changes | Lines |
|---|---|---|---|
| e | In the backend's `direct.cpp`: the device's seven exp-0380 arms (the zero-dimension guard, the forced start, the lowered y and z limits, the argument copy and its 4 KiB slot, the GL2 write-back, the partial flush before dispatches and before draws): their fields, sums and summary lines, the slot's allocation, release and place in the job's buffer list, and their seven arguments in the call of the CP check | Each field is declared false / off and assigned nowhere, so the slot is never allocated and the call already passed false, off and 0, which are the check's defaults. The script itself checks that no assignment exists before it cuts | 91 out |
| s | In the unit: the reader of `BC5_DIRECT_SKIP_PGM` and its list parser | Not dead code: a reachable reader of a word nothing sets. With the word unset nothing changes; with it set, dispatches of the listed programs were dropped, which is not a fix | 26 out |

- Result on cut 1's files: `direct.cpp` `c666fb63` -> `f5079726`, the unit `6c191c41` -> `112ef066`.
- Expected word change: `BC5_DIRECT_SKIP_PGM` lost in both builds, nothing else (the seven arms' words were already
  gone from the binaries; only their summary texts go).
- The check pass (`indirect_check.cpp`, its header and tests) keeps the seven arms: its unit tests and the self-test
  tool call them (the self-test has an option for the zero-dimension guard). Removing them there is block 2, with the
  tests and that option decided first.
- The lean cut (`L448=jg`) still applies on top (checked off the box).
- Not compiled: the laptop has no headers for `direct.cpp`. The box's build is the test.
- Run line, after cut 1's bake is decided either way (the private build does not depend on the shared swap):
  `--setenv=C448=es --setenv=BASE_PINS="..."` added to the chain's line; `E448_REUSE=1` does not apply to a first build.

## Cut 2, block 2 (2026-11-28): inputs on top of block 1, not built on the box

`mk0448d.py`, applied by `prep0448a.sh` when `C448` holds the tag `f` (`C448=esf`; `f` needs `e`).

**What goes:** in the CP check pass (`backend/src/indirect_check.cpp`, its header, its tests) the six exp-0380 arms
that only the device called and block 1 took out of the device: the forced start, the argument copy with its slot
address, the GL2 write-back, the partial flush before dispatches and before draws, and the lowered y and z limits.
With them go seven test cases (the tail of the test file), four counters of the pass's statistics and seven constants.

**What stays:** the zero-dimension guard. The self-test tool has an option that runs it on the hardware, so it is not
dead; taking it out is a decision about that tool, not a dead-code cut.

| File | Lines | md5 |
|---|---|---|
| `indirect_check.cpp` | 451 -> 344 | `f07ba4bf` -> `a06f9660` |
| `indirect_check.hpp` | 213 -> 131 | `389f6add` -> `d8d5b6d0` |
| `indirect_check_test.cpp` | 797 -> 378 (16 cases -> 9) | `0ef8a4fe` -> `f7d10fdd` |

**Checked off the box** (the pass has no GPU or kernel dependency, so the laptop compiles it):

- The cut `indirect_check.cpp` compiles clean under the backend's own warning set (warnings as errors).
- **A differential run:** main's pass and the cut pass linked into one program under two names, 200,000 random packet
  streams (base set and unset, both dispatch forms, both draw forms, the title's own COND_EXEC ranges), each on the GFX
  and the compute form, with the product staircase off, on and counting, and the zero guard off and on: the output,
  the flag positions and the statistics are identical in all 1,200,000 calls (900,774 with a grown buffer). The path
  where a COND_EXEC range overflows and its packets are dropped was not reached by the random streams; it is covered
  by the kept test case of that name.
- The nine kept test cases pass against the cut pass, and all sixteen against main's, with a stand-in for the test
  framework's header (sections run in sequence, not in isolation).

**Not checked:** the real test framework's run (the chain's test step does it), and whether exp 0439's build script
takes a second backend unit and a second header from `be/` as it takes `direct.cpp` (the chain adds
`src/indirect_check.cpp` to its unit list when the file is there).

- Expected word change against block 1: none (the arms had no words left).
- The private directory is block 1's (`priv448ac`): build block 2 without `E448_REUSE`, since the reuse test does
  not compare the check pass.
- For main at a bake: the three files change in `backend/`; the callers left (the device after block 1, the
  self-test tool, the ring experiment, the count test) pass at most nine arguments and need no change.

## Cut 2, block 3 (2026-11-28): the soft CP's three removed catchers; inputs, not built

`mk0448c.py` tag `r` (`C448=esr`, or `esfr` with block 2).

**What goes:** the three functions behind the soft CP's catcher flags REWIND, DROP and SUBMIT_EOP_EVENT, the comment
blocks above them and their three call sites (90 lines). Exp 0419 removed the options: each flag is assigned the
literal `false` in the one place where the others are read, and the script checks that no other assignment exists.

**What stays:** the three flags, the counters the functions fed, the summary line that prints them and the CPU test's
seams that read them. They report 0, as they have since exp 0419, and the test program still compiles.

- Result on block 1's unit: `112ef066` -> `8a4a2439`. Block 1 alone still gives `112ef066`.
- No switch word is in the cut text; no word change expected against block 1.
- The lean cut applies on top (checked off the box). Not compiled.
- Possible new warnings: a helper only these functions called. From the build's warning list.

## What is left of cut 2, in the order planned

| Block | What | Why it needs its own build |
|---|---|---|
| 4 | The zero-scan hooks left by exp 0442 | Small; shares nothing |
| 5 | Port pack 1's old paths (the pack's switch is a constant true) | Spread over several files; each old path sits beside its new one |
| 6 | The meshlet-sample and flush arms | Their plan structures are also read by the CPU test's seams |
| 7 | The acb-inherit modes and their caps (the mode's word is a literal null pointer) | Shares helpers with the live CS prefix |
| 8 | The memory guardian except its ledger (its configuration passes eight null pointers) | About 500 lines; the ledger stays and its callers must be read one by one |

## Cut 2, block 4 (2026-11-29): what exp 0442 left of the zero scan; inputs, not built

`mk0448c.py` tag `z` (`C448=esrz`, or `esfrz` with block 2).

**What goes (147 lines):** the zero scan's hook `ww412_scan`, the soft-dirty writer census behind it (`wc412_begin`,
`wc412_dirty`, `wc412_va_dirty`), the namespace `wc412` and the five state variables only they use.

**Why it is dead:** the scan's thread went with the zero list in exp 0442. Since then `ww412_scan` and `wc412_begin`
are defined and never called (the script checks that each name occurs once in the code: its definition), and
everything else in the cut is reached only from those two.

**What stays:** `ww412_name` and its set (called from two places), the namespace `ww412` with its switch reader, and
the include line that stood above `wc412`.

- **A source-only cut.** Unreferenced file-scope functions and variables are not emitted, so none of this is in a
  binary today. The proof on the box is therefore sharper than for the other blocks: the text of both builds must be
  byte-equal in size to the build without the tag, and no word may change (the census's word was read only inside
  the dead code, so it is already absent from the binaries).
- Result on cut 1's unit alone: `6c191c41` -> `155071d9`; on blocks 1 and 3: `8a4a2439` -> `d4d2c13c`. Blocks 1
  and 3 alone still give `8a4a2439`.
- Cuts W and P and the lean cut apply on top (checked off the box). Not compiled.
- The build's warning list should lose the "unused function" lines of these names.

## Block 1 (es) stalled the GFX ring twice in two second-title smokes (2026-11-29 08:58, 2026-11-30 01:03)

Stock stalls about twice in 35 such runs; two of two is not chance (about 0.3 % if it were). **Block es is not a
no-behaviour cut on the second title's route. Cut 2 is stopped; part s is withdrawn from it.** Both first-title
smokes of the same builds were clean.

**What was wrong in this file.** Part s was entered as "a reachable reader of a word nothing sets". That was read
from the repository's launchers and from the shared patch's default table (its title row for the word went with bake
1c). The environment of the box's smoke runner was never read, and no stock journal was searched for the reader's
own line. The claim was unproven where it mattered.

**What the word does** (the unit, the block that part s removes): every DISPATCH_DIRECT and DISPATCH_INDIRECT whose
tracked compute program address is in the list is dropped from the buffer before it is submitted. Three values
are on record:

| Value | What it dropped | Record |
|---|---|---|
| two addresses of the ray-traced reflection traversal | a program that loops without end on a tree that is wrong on this host | exp 0058, 0059, 0123; the aperture rewrite of exp 0190 and 0191 was the source fix |
| one address of the BVH compaction | cost, then hangs in the build work | HANDOFF Q20, F325 |
| `0` | NOT "off": the value parses to the set {0}, so every dispatch whose tracked program is 0 is dropped, which is a dispatch whose program the host's scan did not see (set in an earlier buffer, or by a packet the scan does not follow) | exp 0442's audit, finding 3; F896 |

**Is it console behaviour?** No. The console runs every one of these dispatches. The word hides a host defect each
time: a program that does not end because its input is wrong here, or a dispatch whose program the host lost track
of. The source fixes are (1) the input the looping program reads, per program, and (2) the program tracking across
buffers, after which a "program 0" dispatch does not exist. Until then the word is a mask, and removing the mask
without the fix is a behaviour change. That is what block es did if the word is set on the smoke's route.

**What fits.** The 08:58 sample shows the GFX queue's compute state with program 0x0; the 01:03 sample shows the GFX
ring alone in a compute dispatch that does not end (no wait packet among the header dumps). Both are a dispatch on
the GFX ring that a list holding 0 or the traversal's addresses would have dropped. Fits; not shown.

**Reads on the box that settle part s without a run:**

1. The word in the smoke's environment: the second title's launcher, the smoke runner and any environment file they
   read, and the run directory's own start line of the two stalled runs.
2. The reader's line in a stock journal of the second title on a normal build (the census runs of 2026-11-30 are
   such runs): "skip pgm 0x...: ... dispatch ... dropped (N so far)". Its presence proves the reader is live today
   and names the program; its absence in a run whose environment holds the word means the list never matched.

**Corrected cut 2.**

| Step | What | Gate |
|---|---|---|
| 0 | The two reads above | none |
| 1 | If the word is set anywhere on the route: part s leaves cut 2 for good and becomes a finding (a masked host defect with its setter); the setter is not touched by this experiment | read 1 |
| 2 | Part e alone (`C448=e`: the device's seven unassigned arms, the backend only). The two stalled builds held e and s together, so e is not cleared by the reads: second-title smoke, lean and normal | three clean smokes, each on a clean boot's first run of a suspect build; a stall here means e is not dead either and its claim (the lowered limits are a copy of the host's) is re-read before anything else |
| 3 | f, r, z on top of e, one block per build as before | each block's own smoke; r and z are source-only by their own size test |
| 4 | L and S cuts (lean words, seams) on the base WITHOUT s. `LEAN-WORDS.md` item 2 (the same word deleted in both builds) is withdrawn with it | as planned |
| 5 | The word itself: only with the source fix, in the experiment that makes it | not this cut |

The kit needs no change for steps 2 and 3: `C448` takes any subset of e s f r z, and the expected lost-words list is
empty without s (the chain then stops if any word is lost). `AFTER-SWAP.md`'s rows for `C448=esf` and `C448=esfrz`
are not to be run.

### Read 1 came back: the word is set nowhere on the route (2026-11-30)

No launcher, runner, environment file or run directory of the two stalled runs holds the word. The list parser
returns an empty set for an unset word (`std::getenv` null: no entry is inserted), and the block acts only on a
non-empty set. **So part s changed nothing on that route; the section above overstated it as the likely cause.** The
record of what the word does, and that its value 0 is not "off", stands.

Part e, re-read against the export's sources: the seven fields are initialised false or off and assigned nowhere
but the dead block's own reset; the check pass's declaration (`indirect_check.hpp:185-192`) gives the seven
arguments the same values as defaults; the limits are passed by reference to the same three numbers the copy held.
Every unit that includes a header the bake changed is in the private build's unit list. **By the source neither part
changes behaviour.** What the source cannot show: a build-level difference (the device's private state is 100-odd
bytes smaller, which moves a latent uninitialised or out-of-bounds read if there is one), or that the two stalls are
the route's own rate. The two samples are two different stock modes (a cross-ring wait; a compute dispatch on GFX
that does not end), which is what a raised rate of the usual stalls looks like and not what one new defect looks
like. And "2 in 35" is the rate of the stock build BEFORE bake 0448a; the lean rate after it is not known.

**So the next step is a rate, not a cut.** In this order:

1. A count, no run: second-title lean runs of the shared lean since the swap of 2026-11-29 06:28, and the stalls
   among them. If the shared lean stalls at a like rate, block es is cleared and the bake's own cuts (1, T, P) are
   the question.
2. Three arms of the same smoke that stalled, each run first on a clean boot or after clean runs only: the shared
   lean (control), `C448=e`, `C448=s`. Six runs an arm. Two or more stalls in an arm against none in the control
   names it; none anywhere in 18 says the two stalls were the route.
3. Whatever arm stalls is repeated on its normal build, where a stall leaves the host's record.

Cut 2 stays stopped until step 2 is read. No block is declared safe or unsafe by this file until then.

## The arms and the kept es build: 24 of 24 clean; the stalls follow the run order, not the cut (2026-11-30)

Reported by the top session from the box, lean, the second title's SW1 route, 480 s, one boot, no GPU kernel line:
control (the shared lean) 6 of 6 clean, part e 6 of 6, part s 6 of 6, and the kept es binary (the one that stalled
at 01:03) 6 of 6 when run alone. So neither part, nor the two together, nor that binary stalls the route by itself:
2 of 2 in the chain's smoke against 0 of 6 alone is the position in the chain, not the text. **The es block is not
shown to be the cause.** Cut 2 stays stopped until the order question below is answered, because the smoke that
judges a cut is the very run that stalls.

**The top session's reading:** each of the last four stalls hit a run that followed runs of the other title on the
same boot; 43 same-title-only runs since 2026-11-29 had none.

**Checked against this experiment's own records (laptop copies; nothing read on the box by this session):**

| Stall | Binary | What this record shows of the order | Fits? |
|---|---|---|---|
| 2026-11-28 11:50:44, 379.6 s | the shared lean of that day, both pack words 0 | `E-RESULTS.md`, the pack series: five first-title runs, then the second title's warm-up, control, arm, and the arm that hung | Loosely: the other title ran earlier in the series, but three second-title runs lay between. Same boot: not in my copy |
| 2026-11-29 00:00:42, 432.4 s | private normal of the seams chain | The record holds no run order; by the top session: first-title smoke, second title SW1 clean, NW2 stalled | Yes, with one second-title run between |
| 2026-11-29 03:13:12, 146.1 s | combined build with cut W, lean | A bound of cut W fired on the same wait as the stock hangs (`CUT-W.md`); the chain's smoke form is first title, then second | Yes, if it is counted: it is the host's bound, not a kernel timeout |
| 2026-11-29 08:58 and 2026-11-30 01:03 | es lean, two builds | The chain's second-title smoke, after the first-title smoke | Yes |
| 2026-11-27 22:11, 2026-11-29 01:22 | - | No record of either in this experiment's files | Not checked |

Clean runs in the same order, in my copies: the chain of 2026-11-28 20:51 to 21:24 (first, second, third: 3 of 3
clean) and the census pair of 2026-11-29 00:08 and 00:12 (first 190 s, then second 470 s, clean). With the top
session's three that is at least four clean first-then-second chains (two of mine may be among its three).

**What the pattern cannot yet separate.** In these records "after the other title" is confounded with three other
things, each true of the same runs:

1. *A build just before.* Every chain that stalled compiled and linked two binaries minutes before its smokes; the
   43 clean same-title runs reused a build. A build leaves gigabytes of file cache and dirty pages on a box whose
   title leaves it about 1 GB.
2. *Memory pressure at the stall.* All three fault records in my copies show it rising at the event:
   `pressure.txt` "some" avg10 / avg60 / avg300 = 7.20 / 5.25 / 2.76, 5.18 / 2.77 / 1.94, 4.67 / 1.01 / 0.32, with
   MemAvailable 1.0, 0.87 and 1.6 GB. No clean run's pressure is on record, and the fault record's own writing may
   add to avg10, so this is a lead, not a finding.
3. *The first run of a title on the route after something else ran*, whatever that was.

The top session's running series (the shared binaries, no build, first title then second, 8 cycles) removes 1: if
it stalls, the order is enough; if all 8 are clean, the build is the next suspect and the order alone is not.

**State that can outlive a process and differ by title** (reasoned from the source and the machine notes; none
measured; most likely first):

1. *Compute queue registers.* Since way 2 every title's acbs run on kernel compute rings, and no other process on
   the box uses them (RADV disables the compute queue on this chip), so a hardware queue keeps the SH compute
   registers the last emulator process left. BC5 puts the guest queue's *tracked* registers in front of an acb part
   that dispatches (`BC5_DIRECT_ACB_QUEUE_STATE`, exp 0424), and "a queue with nothing tracked yet gets nothing":
   until the title has written a register in this process, the part runs on what the previous process left there,
   and a register the title never writes is never replaced. On the console a queue starts from its reset state.
   The ring a libdrm index lands on is re-picked among seven when idle (exp 0427), which would make the outcome
   differ from run to run, as it does. This also has the shape of 01:03 (a dispatch that never ends). Read for it:
   the normal build's summary line already counts acb parts given their queue's state and parts whose queue had
   none; and the list of SH compute registers each title's acbs write, compared between the titles.
   TODO(verify): that a compute HQD keeps SH registers across the exit of the process that used it.
2. *Memory and cache.* The other title's run and a build fill the file cache and push the desktop into zram; the
   second title then pins about 11.8 GiB and streams its package from the NAS with about 1 GB to spare. That changes
   timing (reclaim on the title's threads), which is what the H1-H3 races need. Read for it: `/proc/pressure/memory`
   and `io` once a second beside a run, from the launcher's side, in clean and stalled runs alike.
3. *Processes left by the other title's launcher*: its package or install mount and its cache, the lean session's
   shell stop and restart racing the next start. Read for it: the process list and their memory between two runs.
4. *Per-context kernel state* (VM, PASID, contexts, userptr pins): freed with the file descriptor; a stale mapping
   would show as a page fault, and none of the records has a fault address. Unlikely.
5. *The pin module and the hang sampler*: the same for both titles and for every clean run. Unlikely, unless the
   pinned rings make item 1 deterministic per queue, which a run with and without the pin would show.

**Tests that would name it, cheapest first** (the top session's to schedule; no build needed for the first three):
the running order series; the same series with a pressure sampler and the summary line's "none" count kept; one arm
with a build's worth of cache load before a same-title run (no other title); one arm with the other title before
and the caches dropped in between. A fix follows only from the one that names the state: for item 1 it is a queue
start state written by the host at the queue's first use in a process, which is what the console's reset gives, and
it is universal, not per title.

### The reader for item 1 (`census/aq448.py`, 2026-11-30)

No build: it reads what a stock normal run already writes. From the periodic summary (tag w428c): the acb parts
given their queue's state, the parts that ran with no tracked state and until when that count grew, the guest
queue to ring map and its moves. From the journal's acb prefix lines, when the journal is on: per guest queue the
first dispatching part, the first part that got state, and the sizes of the state in front over time. Tested on
lines made from the unit's own format strings, on the laptop; not on a real output.

What it cannot give: **which** registers. The stock build names none, and the case that matters most for item 1, a
register the title never writes (so it is never in the prefix, however many parts "got state"), leaves no trace in
these lines. A small "no tracked state" count therefore does not clear item 1; a large one, or one that grows late
in a run, supports it.

Plan for that list, not made (a census patcher on the normal build, one switch, to be started only on the top
session's go): at the end of a run, per guest queue, the set of SH compute registers (0x204-0x3ff) the tracker
holds, as register numbers only; and at each queue's first dispatching part, the registers of that set not yet
tracked. Two runs, one per title, give the two sets; the registers one title leaves and the other never writes are
the candidates. Register numbers and counts only leave the box.

### The order alone and the pressure alone are not the trigger; what a chain's smoke has that a cycle has not (2026-11-30)

Reported by the top session from the box: 8 of 8 cycles of first title then second on the shared binaries ran clean
(32 runs, pin module not loaded); `aq448.py` read the real outputs unchanged, "no tracked state" 0 in all 16 normal
runs (which does not clear item 1, as said above); the 1 Hz sampler saw clean runs at memory "some" avg10 13.33 with
0.90 GB available, above all three stalled records. So confound 2 of the section above is withdrawn as a trigger by
itself, and so is the bare order.

Read offline for the difference between a chain's smoke on private binaries and such a cycle
(`chain0448a.sh` lines 141 to 160; `experiments/0439-third-title/k439/zs114.sh` `b833111d`, `za114.sh` `4dbc3030`,
as this branch holds them; the box's copies were not read):

- **The same in both, per run and fresh:** the launcher (the live one with seven lines changed by sed), the working
  directory and its links, the save copy, the input file, the MangoHud folder, the systemd unit of the run, the words
  (`ZS_ON_WORDS=""`), the mount's disk cache (one reflink copy, made once, not per binary). The emulator's own
  per-run files go to the working directory or the run's capture directory. Nothing in these scripts or in the host
  tree is keyed by a binary's md5 except the pinned copy's file name; the one use of the executable's path in the
  host (the decompressor library looked up beside the executable) is by directory, the same for every md5 of a slot.
- **Different, 1: the pinned copy.** `pin()` copies a binary into its slot directory only when no file of that md5
  is there. A chain gives the private lean and normal to all four slots, so its first smoke starts right after four
  copies of about 174 MB were written (two per binary), on top of the link's own output. A tenth run copies nothing.
- **Different, 2: the compile before**, in the same systemd unit as the smokes: gigabytes of objects and two links
  minutes earlier. The runners wait until no compiler runs, not until its cache and dirty pages are gone.
- **Different, 3: the binary's text**, and that its first run after the build is the one after the other title. The
  kept es binary ran 6 of 6 clean only in same-title runs, days of cache later; the form that stalled it (first
  title on the same private binary, then the second title) has not been repeated without a build.
- Not different by the scripts: the run line, the lengths, the key times, the title order.

A first run of a new md5 therefore does two things a tenth does not: it executes from a file written seconds to
minutes before (its pages dirty until written back), and it runs on a box that has just compiled. Neither names a
mechanism for a stall 222 to 432 s into a run; they are what is left after the order and the pressure were cleared.

Arms that separate them, no new build for the last two: the top session's part A (a build, then the cycle on the
shared binaries: the compile's leftover alone); the kept es binary in the cycle form (the binary and the order,
no build, no copy); the shared lean under a new md5 in the cycle form (a copy of the file with one byte appended:
the same code, a new pinned copy, a fresh file). If all three are clean, what remains is the coincidence of all of
them, or chance at a rate of about four in ten chain smokes against none in 59 second-title runs outside chains,
which chance does not explain.

Two corrections to the section above, from the top session's read of the box (2026-11-30). The box's runner copies
are not this branch's: the first title's runner has another md5 there (not diffed by either session), the second
title's differs by a free-space floor for the NAS runs; the comparison above holds for the branch's text and is
unverified for the first title's runner as it runs. And the earlier note that these builds are not bit-reproducible
is too strong: the es build of this day gave the same lean and normal md5s as the build of 00:48, while the build of
2026-11-29 08:42 differed, so a build can repeat bit for bit and what made the one differ is not known.

## Part A and the queue register census: two more leads cleared (2026-11-30, 15:25)

Read by the top session on the box (boot since 01:04:01, 0 GPU kernel lines, pin module not loaded); the files stay
there (`raw-de-v8-first/cq-first.txt`, `raw-de-v8-second/cq-second.txt` with their `.lines.zst`, logs
`raw/de-chain8-first.out`, `raw/de-chain8-second.out`).

- **Part A, the compile just before:** 4 of 4 cycles clean, 16 runs. Each cycle built the es source (rc 0), and 3 s
  later ran the first title SW NW and the second title SW NW on the shared binaries. The second title's frames, SW /
  NW: 1783/1708, 1817/1720, 1758/1778, 1811/1668. A compile minutes before does not stall the shared binaries.
- **Census v8** (`mkcq448.py`, the v8 unit built on the box for the first time, one NW run per title):

  | run | lines | guest queues | queues that dispatch (rings) | registers written | left at a first dispatch |
  |---|---|---|---|---|---|
  | first title | 64 | 56 | 32 (0, 1), 38 (0), 40 (0, 2) | 40 | 0 |
  | second title | 59 | 56 | 0 (0, 1) | 40 | 0 |

  Both titles write the same 40 SH compute registers: 0x204-0x209 0x20c-0x20d 0x212-0x213 0x215-0x21a 0x224-0x228
  0x22a 0x240-0x24f 0x27d 0x280 (offsets in the SH space, from the census lines). In the first title 37 were tracked
  at the first dispatch and the part itself set 0x207-0x209 before it. Written by one title and never by the other:
  none, in both directions and on each ring.

**Verdict on item 1 (compute queue registers left by the previous process): dropped as a lead.** The item needed a
register that one title leaves in a hardware queue and the other dispatches on without writing. Among the registers
the host writes there is none: the two sets are equal, and every queue's first dispatch has all of them replayed by
the host or set by the part. Together with the eight clean title-switch cycles on the shared binaries this leaves
the item without a mechanism and without an observation. What the census cannot see, so the item is not refuted in
full: registers no title writes (a queue's reset content, the same for every run), state outside the SH range, values
(only numbers were read; the replay puts the tracked values in front, so a stale value is overwritten), and the lean
build (the census is normal-only; the tracker code is the same in both). The ring index named no hardware queue on
this boot, which does not matter for an empty difference. The `TODO(verify)` on whether a hardware queue keeps its SH
registers across a process exit stays open and is no longer on the path of the stall.

**What is left.** Order alone, pressure alone, the compile alone and the queue registers are cleared. Not cleared:
the private binaries in the chain's own form. Every stalled run was a private build with code removed (cuts W and
es among them, so no single cut's text is common to all), run by `chain0448a.sh` stage 4.

**The next test, if arms C and D come back clean: stage 4 replayed as it is.** Every arm so far was a rebuilt form
of the smoke; none was the chain's own lines. Known gaps between stage 4 (lines 123 to 162) and the cycle form:

1. all four slots are given the private pair (`ZA_SL_SRC ZA_SN_SRC ZA_PL_SRC ZA_PN_SRC`, the same for `ZS_`), with
   `ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260` for the second title;
2. a third smoke follows the second (the third title, performance mode, 180 s, no keys), so in a row of chains the
   first title's run comes after the third title, not after the second;
3. the whole stage runs inside the chain's one systemd unit with `RuntimeMaxSec`, the unit that held the build.

Step zero costs no run: the top session diffs the command line and environment of its cycle against lines 154 to
157. If they differ in a word, that word is the test. Otherwise: stage 4 cut out of the chain unchanged (the real
copy block, pins and judge), fed the kept es pair instead of a build, started as the chain is started (line 36), six
times in a row. At the chains' rate (about four stalls in ten) six clean replays have a chance of about 5 %; one
stall proves the form stalls without a build and with a binary that ran 24 of 24 clean elsewhere, and the bisect
is then over the three gaps above with no build at all. Six clean replays leave only build and private smoke in one
unit, which is the chain itself run again on the es source (the build repeats bit for bit).

## Step zero and the replay of stage 4 (2026-11-30, afternoon)

Step zero, read from the box's own files (chain `b1d2b529`, the top session's three cycle scripts, the runners
`4cb5fc1e` and `48443970`): no single word differs between the chain's first and second smoke and the cycles.

- Gap 1 of the section above is **withdrawn**: the cycles give all four slots one pair too, with the same words.
- Gap 3 is **nearly withdrawn**: both runners start the emulator through `systemd-run --user` as a unit of its own
  with an explicit word list, so the emulator is never in the chain's unit and inherits nothing from it. What the
  chain alone has touches the runner shell only (`LC_ALL=C LANGUAGE=C`, the lock on fd 9, no pause before the first
  smoke).
- Gap 2 is **confirmed** and is the one difference in what runs: the third smoke (the third title, Performance,
  180 s, no keys). None of the cycles ran the third title. Inside one chain it comes after the second smoke, so it
  can reach a later chain only: a second-title run on a boot where the third title ran before.
- The box's copies differ from this branch's by lines outside the smoke's word list (a free-space word in the chain;
  seconds in the run tag, the refused existing directory and the writable save copy in the runners; the kept cache
  copy, its size limit and the 50 GB floor in the second title's runner).

`kit/replay448s4.sh` is the test: it reads lines 131-149 and the three smoke commands out of the box's
`chain0448a.sh` at run time (md5 checked, the first words of each checked) and runs them unchanged on the kept es
pair, six chains in a row, with a wait on the running unit, the guard, a state file that turns a smoke without an
end into a recorded stall at the next start, and R55. From its second chain on, every first- and second-title run
comes after a third-title run on the same boot.

The third title on the boot is not common to the stalls (the top session's read of the run directories against the
boot list, 2026-11-30 15:45). A third-title run came before the stalled run on the boots that ended 11-28 11:50,
11-29 01:22 and 11-29 08:58; none did on the boot of 11-28 23:30 (first SW, first NW, second SW, second NW stalled,
00:00) and none on the whole boot that ended 11-30 01:03 (first SW, first NW, second SW stalled). So gap 2 cannot be
the single cause. Correction from the same read: the run that stalled at 11-29 01:22 was itself a third-title run,
not a first-title one. The 03:13 entry of the table above is no boot end: it is the host's own bound of cut W
firing 146 s into a run on the boot of 01:23, counted here because it fired on the same wait as the stock hangs.
What the two stalls without a third title share with each other and with no clean run so far: a private pair fresh
from a build made in the same chain unit, on its first run after the other title. The replay tests the chain's
form without the build; if six are clean, the chain itself on the es source is next.
