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
