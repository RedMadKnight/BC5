# Bake 0448f (candidate): the ten-ring layout of the old test shortcut in the shared build, chosen at start

Written 2026-12-01 23:50 on the laptop, from the top session's order of 23:20 (the maintainer's yes to doing both: the
ten-ring support into the shared build; the box boots the ten-ring module for good, the top session's part).
**Not built, not run, not swapped. The merged unit has never been compiled**: the laptop has no Linux toolchain, so
the first build on the box is the first compile and may need a round of fixes. Replaces bake 0448e (its parts come in
with priv113 itself).

## 1. What it is

The shortcut that showed a clean picture ran priv113 LEAN on the ten-ring module (the top session's A/B of 23:20: the
same build and words dark and garbled on stock, clean on the module). bake 0448f is a **3-way merge** of exp 0439's
kit into the shared tree:
- base: the tree priv113 was built on (`8a9ed0cf` = the old 0001 + 0002, rebuilt and matched on the laptop);
- the shared side: the tree after bake 0448d;
- priv113's side: its finished sources (`notes/priv113-src`, the 11-28 copy).

Results:
- KytyPlus files merged clean, apart from the conflicts below: `libAmpr.cpp`, `memory.cpp`, `window.cpp`,
  `controller.cpp`, `libVideoDec2.cpp`, `videoDec2Decoder.cpp`. Six new headers come in: `f4p0439`, `pw0439`,
  `sr0439b`, `sr0439c`, `tc0439`, `vf0439`.
- The backend: `direct.cpp`, `policy.cpp` and `state_stack.cpp` merged clean, and `direct.hpp` takes priv113's
  additions. Four new headers: `cs0439`, `dk0439`, `pw0439`, `sr0439c`.
- `bc5LleAgc.cpp`: 16 conflict blocks, resolved one by one, and **one duplicated block**: the DCC display buffers
  (dc439). That block was added on both sides at different places. Priv113's version is kept, because it has the
  asynchronous decompress (dca439) and the present's wait (dp113). Bake 0448d's flip-mark bookkeeping (`how`, tag fm448)
  is carried into it, and the shared copy is removed.
- `videoOut.cpp`: 2 conflicts, taken from the shared side: bake 0448d's flip mark per request.

**Bake 0448a's decisions are kept:** no device reopen after a fault (a fault is a record and the end), no recovery
flag, the soft-CP bound a constant, no per-title table. Where priv113's code had those, the merge takes the shared side.
After the merge no symbol that 0448a removed is referenced (checked). A word reader is lost nowhere (0 words lost;
127 gained).

**Arm c stays out:** in priv113 its block (`BC5_0439_SERIAL`) sits inside `#ifndef BC5_LEAN`, so it was compiled out
of the shortcut's lean build on any module. On the ten-ring module with `XQ_ACB` its hold is skipped anyway (CHECKED).

## 2. The decision at start (tag tr448f; no launcher word)

`p443_pinned()` reads `/sys/module/amdgpu/parameters/compute_pin`: `1` means the ten-ring module. `BC5_0443_PIN` is
now on unless "0", so the module decides. One static initializer then sets defaults with `setenv(name, value, 0)`: a
word given in the environment wins, and "0" turns one off.

| Boot | Defaults set |
|---|---|
| every boot | `BC5_0439_REPLAY_HOST_ONLY=1` (with bake 0448e's rule: a replay after a FAILED submission runs in full), `BC5_0439_PIECE_WAITS=1` |
| the ten-ring module | `BC5_0439_XQ_GFX=1`, `XQ_ACB=1`, `XQ_RING=1`, `RR_RECORD=1`, `EOP_FLIP=1`, `BC5_DIRECT_FLIP_DEFER=1` (the EOP flip needs it), `VA_DEFER=3`, `REL_MEM=0` |

These are the shortcut's own words (`t3fix0439.sh` lines 33-38) and its settings file's `FLIP_DEFER=1`. Left out:
- `SERIAL=c`: compiled out of lean.
- `TIMEOUT_PROBE`, `UMR_ON_TIMEOUT`, `GUARD_LEDGER`: diagnostic words (`BC5_DIAG_ENV`) that the lean build does not read.
- The pack word: the shared linker loads a game's `fakelib/` by itself.
- `LABEL_UC=0`: already the default.

Code defaults that were already on and need no word: `TS_KEEP`, `KYTY_BC5_VD2_SIZES`, `VD2_FILL`, `DC_ASYNC` and
`DCA_WAIT` (both pinned only). One start line names the choice and `num_kcq`.

A stock boot keeps the stock path: the XQ words are taken out at start (priv113's `g_p443_xq_scrub`), and every
pinned-only path asks `p443_pinned()`. **But the stock path of 0448f is priv113's stock path, not bake 0448d's.** The
top session's stock run of the same lean build (old-225223) was dark and garbled. The stock smoke proves that the build
runs on a stock boot; it does not promise 0448d's stock picture.

**The launchers:** the shared `play-title.sh` and `bc5-run.env` never carried these words, so nothing is dropped. The
old test shortcut (`t3fix0439.sh` and its pinned binary) is no longer needed once 0448f is swapped. Retire it by moving
it to the trash directory on his word (memory note "desktop shortcuts").

## 3. Faithful or stand-in (from `KIT-AUDIT.md`'s verdicts)

| Part | Class | Note |
|---|---|---|
| The module test (`p443_pinned`) | faithful | one run-time host test, no title key |
| Waits kept on the GPU (XQ_GFX, XQ_ACB) | faithful in intent: the console's GPU keeps its cross-queue waits | the audit asked for the marks fix first; REPLAY_HOST_ONLY covers the no-marks replays |
| A ring per guest compute queue (XQ_RING) | layout for this kernel | avoids head-of-line blocking on shared kernel rings (F917) |
| The job record (RR_RECORD) and the F4 gate | faithful (observes and removes a real dependency cycle) | the watchdog's label releases are a recovery: in priv113 they and the watchdog are inside `#ifndef BC5_LEAN`, so lean has none; the normal build has them |
| The EOP flip (EOP_FLIP + FLIP_DEFER) | console order, carried out by a host stand-in (the flip on the title's thread) | the audit: "port after change". FLIP_DEFER made the second title shake on STOCK (0448d removed it); on the module it is untested for the second title |
| The asynchronous decompress and the present's wait (DC_ASYNC, dp113) | stand-in bound: the present waits up to 2 s | the faithful form orders the present by the decompress job's fence |
| Flip labels served by polling (vl439, ew439) | stand-in: 50 µs polls, 100 ms bound, forced clear | |
| The exit drain's ladder (pl439d/e, ex113) | recovery (CPU and host-job label writes, 3-5 s bounds) | armed only on the module; "the end-of-game hang fix". Faithful form: stop submits, wait for the fences, a job still standing is a fault record |
| VA_DEFER=3 | layout for the patched kernel | moves the unmap cost into the next submit |
| REPLAY_HOST_ONLY, TS_KEEP | faithful rule, stand-in key (until the marks fix) | with the failed-submission rule |
| vd439, vf439 | faithful form, defined padding | bake 0448e's reading |
| PIECE_WAITS=1 (backend) | a bug fix | the root's offsets do not address a piece |
| Diagnostics compiled into lean | against "lean without diagnostics" | the CPU-write ring, the acb record, the mapping busy probe, the VA log's store, the piece and state-stack counters, the decompress timers, the flip-label counters, a mutex per marked-replay CPU wait (`KIT-AUDIT.md`) |
| Refuted words compiled in, off by default | dead code | uc439 (`LABEL_UC`), rm106, rp107, mt107, and about 20 census or catcher words |
| Title conditions | none found in code | one log line with one title's address range (mkdt439, off by default) |

The stand-ins and the lean diagnostics are kept because they were in the build he saw clean: option (a) of the 23:30
question to the top session, pending his word. Their removal is the next bake, 0448g, in the audit's order.

## 4. The kit (`kit/bake0448f/`)

- `0007-bc5-bake0448f.patch` (`7ab642e4`): the eight KytyPlus files and the six new headers. The series 0001-0006 + this
  applies to a clean f266548, tree diff `1c7cbbf4` (CHECKED; the patch is written byte for byte, because
  `window.cpp` is CRLF).
- Pins:
  - unit `9102ff4e` → `c9698786`, `videoOut.cpp` `91519858` → `ba131858`, `libAmpr.cpp` → `81b28ae4`, `memory.cpp` →
    `f1f0a72e`, `window.cpp` → `ee925d6c`, `controller.cpp` → `f0408c33`, `libVideoDec2.cpp` → `a315ac6d`,
    `videoDec2Decoder.cpp` → `7697e23e`;
  - backend `direct.cpp` `c666fb63` → `fee7e3b7`, `policy.cpp` `e8541e0a` → `85aa4072`, `state_stack.cpp`
    `62973685` → `9a6010af`, `direct.hpp` `77523d93` → `5dcd5164`.
- `be-changed/` and `be-new/`: the backend files.
- `f4chain448.sh`: the candidate chain.
  - It needs the ten-ring module (refused otherwise). It applies the patch to copies of the tree's files, takes the
    backend files, checks every pin, builds `d/priv448f` and runs the backend's tests over the changed backend.
  - Then t3-n t1-n t2-n with no word, screenshots of the third title at gl448's moments (20 ... 220 s) into
    `~/bc5-data/priv/f4448/`.
  - `F4448_STOCK=1`: on a stock boot, the third title only: the fallback smoke.
- `swap0448f.sh newt|check|swap`, `undo0448f.sh`: as 0448e's, plus `BE_CHANGED` (the export's files replaced and kept)
  and `BE_NEW` (added and removed).
- `pins0448f.inc`: `NEW_T` and the binaries TO-FILL.

**Checked on the laptop:**
- The merge: every conflict resolved; no duplicate definitions apart from a known false positive; nothing that 0448a
  removed is referenced.
- The defaults block's placement: after the module test, before the stock scrub.
- The series 0001-0007 → `1c7cbbf4`.
- newt, swap and undo on a stand-in home: the tree `c1472b2d` → `1c7cbbf4` → `c1472b2d`; the four backend files
  replaced and restored; the four new backend headers and the six new tree headers added and removed; binaries and the
  shortcut check.
- The chain on a stand-in home (the stock form).

**Not checked:** a compile of anything merged; any run; the backend's tests with the merged backend.

## 5. First compile on the box (2026-12-02 00:00, boot a4204ce8, ten-ring module)

Archive 6faaaae2, 0 errors. Normal: 6 errors, all one cause: conflict 11 put the completion queue's types (`CqItem`, `Cq`,
`g_cqs`, `t_cq`, `g_cq_fences`, `g_cq_items`) in twice, because priv113 had moved them up and the merge added the shared copy
back. The second copy is removed. A whole-file check of names defined twice in any `#if` context (`merge/dups2.py`) now
finds nothing that priv113 itself does not have, apart from the stubs of the two fm448 entry points. New pins: unit
`c9698786`, patch `7ab642e4`, tree diff `1c7cbbf4`. This (a) kit is a compile check and a reference only; it is not swapped
(the maintainer chose (b), `PLAN-0448F-FAITHFUL.md`).

Second fix (00:40, found by a whole-file check that also reads lines with a trailing comment): the stubs of the two fm448
entry points (`bc5_dc439_index_plain`, `bc5_dc439_describe`) were placed in the `#else` of `bc5_sr439b_pad`'s `#if ... &&
!defined(BC5_LEAN)` and so were defined twice in the LEAN build (the first compile built normal only). Moved to the
`#else` of the dc439 entry points. Pins: unit `2d2e28cb`, patch `7b5cf4df`, tree diff `e514cc1d`.
