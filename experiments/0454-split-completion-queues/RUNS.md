# Experiment 0454: the run series (2026-12-08, box boot `fcd81618`)

Every run on the shared bake 0453 (normal `32024220`, lean `b0c8428e`), the ten-ring module, settings
`~/bc5-work/bc5-run.env` (`64263beb`) plus the arm's word. Runner `box/run454.sh` through `box/seq454.sh`, 60 s idle
between runs. Raw step outputs and tables are on the box under `~/bc5-work/exp0454/raw/` (the run records name
private paths and are not copied into git); `raw/steps.txt` and `raw/cq-threads.txt` are copied here as
`steps.txt` and `cq-threads.txt`.

## Step 1: the split on the shared normal build (`BC5_0448_CQ_ONE=0`), 07:46-08:03

The closed arm of exp 0448 (cq448d) run again; reason in the README.

| step | title | run | result | presented to / of s |
|---|---|---|---|---|
| t2-s1 | second | zs-NW1-074601 | clean: SIGTERM at 480 s, exit 0, keys at 70 s, soft-CP timeouts 0 | 479 / 479 |
| t1-s1 | first | za-NW1-075521 | clean: SIGTERM at 200 s, exit 0 | 199 / 200 |
| t3-s1 | third | za-NW1-080011 | clean: SIGTERM at 180 s, exit 0 | 179 / 179 |

No GPU kernel line, no new fault record (836 before and after), no amdgpu line in the streamed kernel logs. The
second title passed its old 8-s hang point (zs-SW1-201250 on bake 0448f (d)) and played to the stop. Every normal log
shows the split's preconditions (`7 pinned compute rings`, `BC5_0439_XQ_ACB=1`) and mb451's line (the console's
apertures, rewrite off).

Step 2 (the faithful form in a private build) was not started: no run hung.

## Step 3: lean A/B, one queue (o, no word) against the split (s, `BC5_0448_CQ_ONE=0`), 08:04-08:36

Order o s o s per title, the second, first, third title. Proof of the arm (`cq-threads.txt`, 90 s after the start):
one queue runs `bc5-cq0 bc5-cq1`; the split runs eight (`bc5-cq0 3 5 7 9 11 13 15`).

| step | arm | run | lean flips/s (MangoHud) | presented | result |
|---|---|---|---|---|---|
| t2-o1 | one queue | zs-SW1-080435 | — | to 158 s of 470 | **hang**: our 2-s fence timeout at 162 s, no kernel line, no page fault; fault record `faults/20261208-080720`, exit 86 |
| t1-o1 | one queue | za-SW1-080838 | 58.38 | to the stop | clean |
| t1-s1l | split | za-SW1-081321 | 57.35 | to the stop | clean |
| t1-o2 | one queue | za-SW1-081801 | 56.91 | to the stop | clean |
| t1-s2l | split | za-SW1-082247 | 58.01 | to the stop | exit 65 at the SIGTERM: the title's own null write at its teardown (the same exception address as three earlier one-queue runs of 2026-12-04, za-NW1-001907, -023232, -122143) |
| t3-o1 | one queue | za-SW1-082726 | 27.93 | to the stop | clean |
| t3-s1l | split | za-SW1-083145 | 31.30 | to the stop | **GPU line at the stop**: `comp_1.2.0` timeout (thread `bc5-pl-exit`), ring reset succeeded, SIGKILL, fault record `faults/20261208-083448` at 182.0 s, exit 86, devcoredump `20261208-083456-devcd1.txt` |
| t3-o2, t3-s2l | | | | | not run (the title's first failure; and a GPU line on the boot) |
| t2 s1l, o2, s2l | | | | | not run (the second title's first failure, in the one-queue arm) |

Frame-time detail (130 s windows): t1 one queue p99 32.8 / 43.4 ms, 1 % low 30.5 / 23.0; split p99 31.9 / 27.7 ms,
1 % low 31.3 / 36.1. t3 one queue p95 50.0 ms, 272 frames over 50 ms; split p95 33.9 ms, 101 frames over 50 ms.

The series stopped at the GPU line (R55): the boot needs the top's reboot; nothing more ran on it.

## t2 classification (2026-12-08 09:40-09:49, box boot `5e391cf6`)

Question: is t2-o1's hang (zs-SW1-080435, lean, our 2-s fence timeout at 162 s, no kernel line) F946's slot
stand-off or F952/L24? Rerun of t2-o1's route on the shared NORMAL build `32024220` (480 s, keys at 70 s, the NAS
package), one queue (no CQ word), plus `BC5_0448_SLOT_TRACE=1`; `BC5_0448_CS_WCHAN` on by default in normal.
Runners: private copies `run454c.sh` / `seq454c.sh` (box, beside the originals; the only change adds the word to
every step), 60 s idle gap, up to 6 runs, stop at the first hang. Settings `64263beb`, the ten-ring module, 77 GB free.

| step | run | result |
|---|---|---|
| t2-c1 | zs-NW1-094025 | **not clean: a silent freeze at about 37 s.** The title presented at 30 flips/s to t 36.9 s, then never again (flip counter 955 to the 480-s SIGTERM, GetFlipStatus calls frozen too; the audio trace also stops at 36.3 s). Exit 0, no fault record (854 before and after), no GPU kernel line, no `cw450` wchan line (no thread over 500 ms inside a kernel submit). |
| t2-c2..c6 | | not run (the title's first failure) |

Classification: **neither F946 nor F952/L24 can be shown from this run.** With no 2-s fence timeout there is no
fault record, so no `journal-tail`, `heads.txt` or slot words to read; and no CS sat in the kernel (no wchan line),
which argues against F952's signature. It is a third face: the whole title (flips, flip-status polling, audio) stops
at once with no GPU job timing out, i.e. a CPU-side stall, not a GPU stand-off. Its place in the route is before the
keys (save-slot list), not t2-o1's 162 s.

Note for the next try: the slot trace needs `BC5_0448_ZW_RANGE=0x12004b0000,0x10000` beside `BC5_0448_SLOT_TRACE=1`
(kitRy README); this run had the trace word alone and logged no slot lines. A fault-less freeze also needs a catcher
that dumps the thread stacks when flips stop for N s (the fault record's th448b stacks fire only at a fence timeout).

No GPU line on the boot; nothing else ran. t2-o1's own class stays open.

## t2 freeze series (planned, not started; waits for the top's GO)

Runner copies in `box/`: `run454d.sh`, `seq454d.sh` (a failure ends that arm only: arm = step id without its trailing
number) and the freeze catcher `freeze454.sh` (from exp 0451's `stallsnap451.sh`: after 5 s without a new
`fps counter` line it records every thread's comm, wchan and /proc stat, then `eu-stack -p`, gdb batch only if
eu-stack gave nothing; up to 3 snapshots; a snapshot followed by new lines counts as a pause, not a freeze).
- Arms, alternating, one queue, the 480-s route (keys at 70 s, the NAS package), 60 s gaps, up to 4 runs each:
  A = kind `n`, shared normal `32024220` (bake 0453, with the copy cuts); B = kind `o`, the kept normal
  `kytyplus-build/src/kyty_emulator.before-0453` `aa32fc93` (kit u1, without them), through the symlink
  `~/bc5-work/exp0454/old/kyty_emulator` (the shared build dir untouched). The zs runner copies either into
  `shared-normal/kyty_emulator.<md5>` as before; its comm (`kyty_emulator.a` / `.3`) still matches `^kyty_emulator`.
  run454d refuses a binary whose md5 is not the arm's.
- Both arms carry `BC5_0448_SLOT_TRACE=1 BC5_0448_ZW_RANGE=0x12004b0000,0x10000` (kitRy README) and the catcher.
- Cost of the trace (patch 0007, `zw448_submit`): with ZW_RANGE set, every submission reads the 64-KiB range (8192
  words) under one global mutex and walks its chain (`c105_collect`); SLOT_TRACE alone only adds ring events. So
  t2-c1 (SLOT_TRACE without ZW_RANGE) ran none of it: its freeze is not the trace's. With the range the submit path
  gets slower and serialised, which can move the very race under study (F921). Rule: a freeze caught only with the
  trace is repeated once with `NOTRACE` (the step word that drops both) before it is written down.
- Before the start (box): `command -v eu-stack gdb`, `cat /proc/sys/kernel/yama/ptrace_scope`; the md5 of
  `.before-0453`; `mkdir -p old && ln -s` it; a stand-in check of `freeze454.sh` with a dummy `kyty_emulator` that
  stops writing its log (the laptop has no pgrep or /proc). eu-stack ran from the emulator's own child in exp 0451
  (mo451); gdb attached from outside in exp 0451's snap451 runs.
- Start: `systemd-run --user --unit=e454d-seq --collect bash ~/bc5-work/exp0454/seq454d.sh 60 <shared normal> <lean>
  t2-A1:n: t2-B1:o: t2-A2:n: t2-B2:o: t2-A3:n: t2-B3:o: t2-A4:n: t2-B4:o:` (about 80 min).

### The run (2026-12-08 10:05-10:16, boot `bfbade06`)

Checks first: `/usr/bin/eu-stack` and `/usr/bin/gdb` present, `ptrace_scope` 0, `.before-0453` = `aa32fc93`, shared
= `32024220`. Stand-in: a dummy `kyty_emulator` that paused 8 s, resumed, then stopped writing: the catcher took
snapshot 1, logged "resumed", took snapshot 2, and eu-stack read the dummy's stack (rc 0).

| step | arm | run | result |
|---|---|---|---|
| t2-A1 | A, 32024220 (bake 0453) | zs-NW1-100522 | clean: presented 479 / 479 s, keys at 70 s, no fault record, no GPU line, the catcher never fired |
| t2-B1 | B, aa32fc93 (kit u1, before 0453) | zs-NW1-101442 | **GPU hang**: fps fell to 13 at 46.9 s, then stopped; our 2-s fence timeout at 53.4 s (fault record `20261208-101539`, exit 86); kernel `gfx_0.0.0` timeout at 58 s (thread bc5-ring), ring reset succeeded, devcoredump made. The catcher fired at 53 s (5 s without a flip) |
| the rest | | | not run: the GPU line ends the series on this boot (R55). |

Bug in seq454d (found here, fixed after the run): the arm key was `${id%%[0-9]*}`, which cuts "t2-B1" to "t", so
B1's failure also marked arm A failed. It changed nothing this time (the GPU line ended the series anyway).

**t2-B1, the hang's class.** Neither F946 nor F952:
- The record's heads: 2 jobs in flight, both GFX dcbs (#18979, #18981, aged 7.65 s); the GFX head has "no standing
  wait found"; every compute ring is empty (rr439: 0 jobs on rings 0-7). So no acb is standing on a slot word.
- The slot trace shows the slot words freed in order just before (`…5838`, `…5c38` from `0x907616589` to 0 before
  submission 18980; `…5fc8`, `…63c8`, `…73c8` from `0x9076d6d8c` to 0 before 18982). The owner values do not hold
  any word: not F946's stand-off.
- No CS stood in the kernel (the GFX ring itself timed out; the compute rings were idle): not F952/L24.
- The probe walked dcb #18978 through its end (23 dispatches, 3 indirect, all "ran"). One indirect dispatch
  (op 16 at 31992, program `0x11d049aa00`, 1664 groups) has a V# in user data 0-3 with base `0x118bfd00` and
  507,911 records, **unmapped**. That is the face of F848/F853 (an acb passing a slot wait on a stale 0, so the dcb
  later reads junk) or F403 (the never-ending GFX-form dispatch). Not verified which.
- The catcher's snapshot (97 threads): the title's Render Thread running in title code (`0x903f0149d`, spinning,
  wchan 0); 71 threads in futex waits; the bc5-ring threads sleeping. The title was waiting for the GPU, not
  deadlocked on the CPU.

**Verdict on 0453 against the old class.** This hang came on the OLD binary, without 0453's copy cuts, so those cuts
are not needed for it. A (0453) was 1/1 clean. Two runs prove no rate; nothing here points at a 0453 regression.
t2-o1 (lean 0453, 162 s) and t2-c1 (silent freeze at 37 s) stay open; t2-B1 is a third case.

### Continued (2026-12-08 10:20-10:22, boot `b7e3f4f0`, the top's reboot at 10:19)

Fixed seq454d (arm key). Order A2 C1 A3 C2 A4 C3; C = shared `32024220` with `BC5_0448_CQ_ONE=0` (the split).
Arm B stopped by the first-failure rule. The CU manager had finished at 10:20:03, 12 s before A2 began.

| step | arm | run | result |
|---|---|---|---|
| t2-A2 | A, 32024220 | zs-NW1-102017 | **GPU hang at about 5 s**: last flip line 4.0 s; our fence timeout at 10.5 s (fault record `20261208-102030`); kernel `comp_1.1.0` timeout at 10:20:33 then `gfx_0.0.0` at 10:20:43 (thread bc5-chainwd), both resets succeeded; exit 86. The catcher fired at 10 s |
| C1..C3, A3, A4 | | | not run: the GPU line ends the series on this boot (R55) |

**t2-A2's class: F946's acb side, with the GFX head stuck at its own release.**
- Ring 0's head, acb #565, stands at its wait (dword 234) on the slot word `0x12004b37c8` == 0, which holds the
  owner value `0x9076d6d8c`. Its writer is dcb #566, the GFX head (a release of 0 at dword 1707). The slot trace
  shows the order: the CPU armed `…37c8` / `…3838` before submission 565, and the GPU's 0 had not come yet.
- The GFX head, dcb #566, stands earlier in its own buffer (dword 1350) at a wait on `0x11e09d0348` == 1. The dcb
  itself writes that label (0 at 1333, then a RELEASE_MEM of 1 at 1338). It reads `0x90048d8600000007` now (CPU view,
  blind to L2-held releases). So its own end-of-pipe release has not landed (work before it has not finished), or
  the word was overwritten.
- No compute ring other than 0 holds a wait; nothing stood in a kernel CS. Not F952/L24. Not the textbook F946
  either: the dcb does not wait on the +0x038 word. The window (the first 10 s) is kitS1's class E window.

**t2-B1's V# `0x118bfd00` against the history.** The probe's "unmapped" was a false clue. Program `0x11d049aa00`
is the title's RT reflection traversal (F113, F116, F173, F249). Its user data 0-3 hold the hardware BVH descriptor
(F116), not a V#. The base field there counts 256-byte units, so the address is `0x118bfd0000`. In the record's
`layout-mappings.txt` that is mapped: `0x1160000000` + 1 GiB. That is the BVH heap of F848, whose radix sort ran over
`0x118c5f0100`. B1's head had no standing wait and the compute rings were empty. The last indirect dispatch went
through a GFX buffer with no page fault. That makes **F403** (F399's RT-on freezes: a GFX-form `DISPATCH_INDIRECT`
whose compute dispatch never ends) the nearest class. F848/F853 (a stale-0 acb pass that corrupts the BVH) cannot be
excluded without the devcoredump (`devcoredump/20261208-101542-devcd1.txt`, not read).

**Per arm so far:** A (0453) 1 clean, 1 hang (A2, early, F946-shaped); B (kit u1, pre-0453) 1 hang (B1, F403-like);
C not run. A hang on each binary, of different classes: no sign that 0453 brought a new class.

### Arm C (2026-12-08 10:27-10:36, boot `4d111211`, the top's reboot at 10:26)

A and B both stopped by the first-failure rule. C = shared `32024220` + `BC5_0448_CQ_ONE=0` (split proven: `bc5-cq0 3 5`
at 90 s), with both catchers.

| step | run | result |
|---|---|---|
| t2-C1 | zs-NW1-102716 | **silent freeze at 153 s** (t2-c1's class): flip counter stuck at 4475 to the 480-s SIGTERM, exit 0, no fault record, no GPU line, no cw450 wchan line. The catcher fired at 158 s (103 threads) |
| C2, C3 | | not run (the arm's first failure) |

No GPU line on this boot.

### Offline analysis

**(1) The freeze stacks.** In every snapshot (C1 at 158 s; A2 at 10 s; B1 at 53 s) the title's Render Thread is
running (state R, wchan 0) in the same title code: PC `0x903f0149d` / `…14c7` / `…14cf`, called from `0x903f38519`.
That is a spin, not a sleep. The other threads (74-78) sleep in futex waits: the title's semaphores (~25), APR readers
(12), event flags (5), the host's GpuState, PriorityOperations and completion threads, the bc5-ring / bc5-cq threads
in nanosleep or futex. No thread is in a kernel CS or in D state. In A2 the snapshot caught the fault record being
written (`fr412_record_and_exit`, one completion thread on a mutex).
**So the silent freezes (c1, C1) and the GPU hangs (A2, B1) look the same to the title:** the Render Thread spins on a
result that never arrives. The difference is on our side. In A2 and B1 the GPU job that would deliver it is stuck,
so the fence timeout and the kernel fire. In c1 and C1 nothing is in flight. Either the result's write was lost (a
GPU write that never became CPU-visible), or the work was never submitted. Which of the two is not shown.
TODO(verify): the spin's address and its watched word (a register sample of the Render Thread at the freeze, as
exp 0451's rsnap451 did).

**(2) A2's dcb and `0x11e09d0348`.** The label is outside the slot trace's range (`0x12004b0000` + 64 KiB), so the
trace has no history for it. In the probe, the dcb writes 0 to it as a 64-bit WRITE_DATA at dword 1333, a 32-bit
RELEASE_MEM of 1 at 1338, then waits == 1 at 1350. The word reads `0x90048d8600000007`: even the 64-bit zero of 1333
is missing. **The CP never reached dword 1333.** The release did not fail; the dcb stands earlier. The probe's "stands
at 1350" is only its first unmet wait (rr439 records no open wait for that dcb).
- Devcoredump decodes, fields from `tools/bc5-agc/regdb/gfx10.json`:
  - B1 gfx (`20261208-101542-devcd1.txt`): GRBM_STATUS `0xa0403028` = GUI_ACTIVE CP_BUSY **SPI_BUSY**, CB/DB clean;
    CP_CPF_STALLED_STAT1 = RING/INDR1/STATE_FETCHING_DATA; IB1 and IB2 active (IB2 BUFSZ 0). Waves were alive: a
    dispatch that does not end, as in F403.
  - A2 (`20261208-102043-devcd1.txt`, the `comp_1.1.0` dump; the gfx dump 10 s later was not kept): GRBM_STATUS
    `0xa0003028` = GUI_ACTIVE CP_BUSY, **no SPI_BUSY**; CP_CPF_BUSY_STAT = HQD_IQ_TIMER/PQ/IB busy. No waves: the
    compute queue sits in a packet wait, which fits acb #565's slot wait.
  - A2's GFX side has no dump, so where the dcb stood before 1333 is open.

**(3) Cross-check: time since boot, the CU manager, the package cache.** Boot and CU-manager times are from
`journalctl --list-boots`, `last -x reboot` and the unit's journal. The disk cache (`BC5_MOUNT_DISK_CACHE`, on the
NVMe) was freed at 02:31; the first second-title run after that was t2-s1.

| run | result | min since boot | after the CU manager | disk cache |
|---|---|---|---|---|
| t2-s1 07:46 | clean | 317 | 317 min | cold (first after 02:31) |
| t2-o1 08:04 | hang 162 s | 336 | 335 min | warm |
| c1 09:40 | freeze 37 s | 4.1 | 3.8 min | warm |
| A1 10:05 | clean | 2.4 | 2.1 min | warm |
| B1 10:14 | hang 47 s | 11.7 | 11.4 min | warm |
| A2 10:20 | hang 5 s | 0.6 | 14 s | warm |
| C1 10:27 | freeze 153 s | 0.6 | 18 s | warm |
| kitS9 8/8, 12-04 18:35-19:08 | clean | 67-100 (boot 17:28) | about 67-100 min | warm |

None of the three separates failures from clean runs. A1 (2.4 min after boot) was clean; t2-o1 (5.6 h) hung. The one
cold-cache run was clean. Two of today's five failures came less than 20 s after the CU manager finished. That fits
"early after boot" but does not cover t2-o1 or B1, so it is at most a contributor; one run waiting ≥10 min after the
manager would test it.

## Next: the spin-word catcher (prepared on the laptop, not run; waits for the top's GO)

**(1) The catcher, extended, no build.**
- `box/freeze454.sh` now runs `box/spin454.py` first at each snapshot (tag sp454). It does three short gdb attaches
  about 0.3 s apart, before eu-stack.
- Each attach selects the Render Thread by LWP (comm "Render Thread") and prints `info registers`.
- It disassembles the loop: from the nearest backward branch target below the PC to 64 bytes past it.
- For every memory operand in the loop it computes the effective address from the live registers and reads the
  16 bytes there.
- `freeze-<id>.when` gets the most frequent operand addresses with their values. The loop's load, and the value
  that does not change across the three samples, give the word the title spins on.
- Read-only. Exp 0451 attached gdb from outside the process in the same way (snap451; rsnap451 found the fourth
  title's MWAITX wait the same way, at 30 s). The script passes a Python syntax check and its operand rewrite was
  dry-tested; it has not run under gdb yet (the laptop has none). The first check at GO is a stand-in attach.

**(2) Label writers in the shared normal build (patch 0007).**
- No always-on per-address writer log exists. lw448 is the lost-write fallback (a CPU write of what the GPU cannot
  reach), not a writer log. xq448 (`BC5_0448_XQ_WRITER`) is the third title's cross-queue writer rule.
- zw448/st448 record every change of a word in `BC5_0448_ZW_RANGE` and every GPU packet writing 0 there. But they
  dump only into a fault record, so a silent freeze (c1, C1) never prints them.
- **lp439 (`BC5_0439_LABEL_POLL=<hex,…>` + `BC5_0439_LABEL_POLL_OUT=<file>`, normal only, compiled in)** fits once
  the address is known. A thread polls each listed word every 100 µs and logs every change with its time. Every
  submission's packets that release to or wait on a listed word are logged with ring, kind, dword and value. That is
  the "last known writer", GPU and host replays alike, with no build.
- Smallest build catcher, only if lp439 cannot be used (an address that changes run to run): a word
  `BC5_0454_ZW_DUMP=1` that dumps zw448's ring (`zw448_dump()`, already there) into the journal on SIGUSR1. The
  freeze catcher would send the signal after its gdb samples. The range word stays `BC5_0448_ZW_RANGE`, set from the
  first catch. About 15 lines; normal only.

**(3) The series (one arm, up to 4 runs, stop at the first failure).**
- Shared normal `32024220`, one queue, the 480-s route, 60-s gaps; the catcher plus the slot trace as before.
- Runs start at least 10 min after the CU manager finished: `run454d.sh` now waits for that by itself, read from the
  unit's `ExecMainExitTimestamp`.
- Start: `systemd-run --user --unit=e454g-seq --collect bash ~/bc5-work/exp0454/seq454d.sh 60 <shared normal> <lean>
  t2-D1:n: t2-D2:n: t2-D3:n: t2-D4:n:`.
- At the first catch:
  - Read the spin word and its value.
  - If it lies in `0x12004b0000` + 64 KiB, the slot trace's ring (in a fault record, if one follows) has its history.
  - Otherwise the next series sets `BC5_0439_LABEL_POLL` to it (plus ±0x40). That gives its writers and the last
    change before the freeze.
- If 4 runs pass clean 10 min after the CU manager, the "early after boot" idea gains weight (today 2 of 5 failures
  came under 20 s after it). It is not proven: t2-o1 and B1 failed late.

### Series D (2026-12-08 11:20-11:39, boot `409e1cf0`, the top's reboot at 11:15:46)

Stand-in first: a Python process with a spinning thread named "Render Thread". `spin454.py` attached (rc 0), printed
the registers, found the loop and read five operand words: the catcher works. The CU manager finished at 11:16:05;
run454d waited until 11:26:06 by itself. The package's disk cache was cold for D1 (freed at 10:4x by the top).

| step | run | result |
|---|---|---|
| t2-D1 | zs-NW1-112608 | clean: 480 / 481 s, keys at 70 s, no fault record, no GPU line, the catcher never fired (cold cache) |
| t2-D2 | zs-NW1-113530 | **GPU hang at about 160 s**: last flip line 160.7 s; our fence timeout at 167.4 s (fault record `20261208-113821`, exit 86); kernel `gfx_0.0.0` timeout at 11:38:23 (thread bc5-chainwd), reset succeeded |
| D3, D4 | | not run (the arm's first failure; and the GPU line on the boot) |

**t2-D2 is F946, the textbook stand-off:**
- Ring 0's head, acb #92725, stands at dword 88 on the +0x3c8 slot word `0x12004b53c8` == 0. The word holds the owner
  value `0x9076d6d8c`. Its writer is the GFX head, dcb #92763.
- The GFX head, dcb #92763, stands at dword 8877 on the +0x038 slot word `0x12004b4438` == 0. The word holds the
  owner value `0x907616589`. Its writers are acbs #92736 and #92748, both queued on ring 0 behind the standing acb
  head.
- So each head waits for work held behind the other: the cycle of F946.
- The slot trace, oldest first (the trace counts submissions, so its numbers differ from the job numbers):
  1. the CPU armed `…4438` (owner value) before submission 92762;
  2. a GPU packet writing 0 to `…4438` is in submission 92763 (an acb on ring 0, dword 686);
  3. the CPU armed `…53c8` before submission 92764;
  4. its 0 is written by the same submission's dcb at dword 31092.
  Both arms came before their freeing job was submitted, so the write order is as the title made it. The cycle comes
  from the in-order ring: the acb that frees `…4438` sits behind the acb head waiting on the dcb.
- Every acb in flight is guest queue 0 on ring 0. The gate's tickets all opened (calls returned) before the stand-off.
- **D2 hung at the same point of the route as t2-o1 (lean, 162 s).** t2-o1's record (lean) had no heads walk, but the
  timing suggests the same F946 stand-off.
- Not F952: no CS stood in the kernel; the GFX ring timed out with every compute ring but 0 and 1 idle.

The spin catcher failed in D2: our gdb attached at 166 s, inside the fault record's own window (its th448b eu-stack
and the record at 167 s). gdb saw 0 threads and eu-stack returned rc 2. The record has its own stacks instead:
quick.txt shows the Render Thread running, wchan 0, as before. For silent freezes (no fault record) the catcher
stands; with a GPU hang the record's stacks are enough. Next fix: skip the gdb steps when a fault record started
after the stamp.

The "10 min after the CU manager" test: D1 clean, D2 hung 19 min after the manager, so starting late does not prevent
the class.

## F946 fix design (offline, 2026-12-08 after series D)

**(1) Is it one guest queue or two? One.** The D2 record's heads walk gives `queue 0` for the standing acb head
(#92725) and for both writers of `…4438` behind it (#92736, #92748). `acbs.txt` lists them all under guest queue 0,
ring 0. Every acb in flight is guest queue 0 except ring 1's queue 8. On the console these three acbs are in one
hardware queue too, in this order. **So the premise "another queue's acb is held behind the waiting acb" does not hold
in D2**, and a fix that splits guest queues over rings would change nothing here.

**What the slot trace says instead** (`ms ago` on the time base that rr439 and zw448/st448 share in the record):

| ms ago | event |
|---|---|
| 2096.43 | the CPU arms `…53c8` (0 → `0x9076d6d8c`) |
| 2096.33 | the dcb that frees `…53c8` (dword 24555) is submitted |
| 2094.1 | the acb that waits on `…53c8` == 0 (dword 88; the heads walk's head) is submitted |
| 2089.72 | `…53c8` reads 0: the GPU freed it |
| 2068.85 | the CPU re-arms `…53c8` for the next frame (with the next dcb, which frees it at its end, dword 31092) |

The word was 0 for about 21 ms while the waiting acb was already submitted, and the acb never passed. So the acb
reached its wait only after the re-arm, more than 21 ms late on ring 0. The alternative is that its wait never saw
the 0 (a cached line; the probe's CPU view is "blind to L2-held releases"). Then the next dcb waits on `…4438`, whose
freeing acbs sit behind that acb on the same in-order queue: the cycle. This is F946's own race, with the GPU's
lateness on ring 0 as the trigger, not two queues sharing a ring.

**(2) Placement.** One guest queue on one ring is what pl439/pl448f do, and it is faithful. The rule "an acb that
carries a wait goes only on a ring with no other queue's job" was kept here: ring 0 held only guest queue 0. No
placement gap is involved. (I did not read the shared tree's code for this; the records answer it.)

**(3) F946's history.**
- October: F262/F263/F279/F283. The same wait and labels, then hidden by the host's give-up (8 ms). The give-up made
  a race of its own and was removed (r438, F867).
- 2026-11-20, F866: the dcb's give-up on `…3c38`, `…4438`, `…4c38`, `…5438`, and k438b's host-made 12-s cycle.
- 2026-12-02: cy448's release of a proven stand-off (`BC5_0448_CYCLE_RELEASE`). Never seen firing; it cannot release
  this form, because the 0 was already overwritten.
- 2026-12-04: F951's submit gate, the cause then named "the GPU freed before the call returned". Closed on second
  title normal 6/6 against 2 of 5 on kitRx, then kitS9 6/6 normal + 2/2 lean. In all, 8 clean runs and no rate.
- Today, on the same gate: D2 (normal, 160 s), and by its timing t2-o1 (lean, 162 s): 2 in 10 second-title runs on
  bake 0453 / kit u1. **F946 is not closed.**

**(4) A fix.** No faithful fix follows from a queue split, so I wrote no patch. What the record points at is
ring 0's head-of-line latency: ≥21 ms from the acb's submit to its wait. Two candidates for that latency:
- (a) F951's gate itself. Every gated job waits on the CP for its call's remaining host time (F951's own "cost").
  The game thread's CS share is about 9-10 ms per frame in these runs, and the jobs before the head each carry a
  prologue.
- (b) The earlier acbs' own waits on other slot words (`…4bc8`, `…4fc8`).

A test that needs no build: one A/B arm with `BC5_0448_SUBMIT_GATE=0`. But gate off brings back the 12-04 face
(2 of 5), so it separates nothing alone. The smallest build-side catcher instead:
- the a109 table (`acbs.txt`) keeps the last 64 acbs per queue, not 8;
- each acb gets its gate-open time and the time its first wait was reached (the CP writes a timestamp:
  RELEASE_MEM with a timestamp, before the wait packet, behind a word such as `BC5_0454_WAIT_TS=1`).
With those, one hang says whether the acb sat behind the gate, behind earlier waits, or reached its wait in time and
missed the 0 (cache). The fix is chosen after that. I propose that catcher first, then a private build
`~/bc5-work/exp0454/d/`.

**Catcher fix (freeze454.sh):** at a snapshot it waits 3 s more. If a fault record started after the run's stamp,
it skips gdb and eu-stack, because the record takes the stacks itself (D2's collision). The /proc part stays.

## Private build d (prepared, not built; waits for the top's GO)

Patch script `d/mkd454.py` for the unit `src/libs/bc5LleAgc.cpp` of bake 0453 (`81e2e825`). Ten exact replacements;
it refuses another unit or any replacement that does not match once. Test-applied on a laptop copy of the shared
unit (copied read-only from the box): 10 of 10 ok, new unit md5 `0b2db48c`. Not compiled yet: the laptop has no tree
to compile against, so the first compile is the box build.
- **wt454, the catcher** (normal only, off unless `BC5_0454_WAIT_TS=1`).
  - a109 keeps the last 64 acbs per guest queue (was 8), with each job's GPU start/end timestamps. These are taken at
    the fence from the backend's existing job timestamps (exp 0124), so `BC5_DIRECT_JOB_TS=1` is needed with it.
  - With the word on, the fault record's `acbs.txt` lists all 64 with absolute steady-clock ns, and zw448's dump
    prints its own `now_ns` in the same clock. The slot trace, rr439 and a109 then line up on one time base.
  - For D2 this would have shown when the acbs ahead of the standing head finished on ring 0, against the slot
    word's free at -2089.7 ms and its re-arm at -2068.9 ms. That separates "reached its wait late" (ring-0 latency:
    the gate's or earlier waits') from "missed the 0" (a cached view).
  - With the word off, acbs.txt is as before.
- **ga454, candidate fix (a)** (both builds; on unless `BC5_0454_GATE_ACB=0`, which turns it off): F951's submit gate
  puts its prologue wait on dcbs only, no longer on acbs.
  - Why: a gated job waits on the CP for the rest of its call's host time, and on one in-order compute ring that
    delay stacks up ahead of a slot wait.
  - D2's trace shows the acb-side slot word (+0x038) armed by the title before the freeing acb's submit, so the
    gate's ordering is not what keeps that side right. The dcb side (+0x3c8), which F951 was made for, keeps the gate.
  - The top's form "a gated acb whose call has returned is released at once" is already how the gate works: the
    ticket is written at the call's return or first CPU wait, and the CP's wait then passes. So the cost is the call's
    length itself, and (a) takes acbs out of it.
- **(b)**: the other reading of the 21-ms window is a cached view of the slot word in the acb's WAIT_REG_MEM64. A fix
  there needs the packet's cache-policy fields on gfx10 from a source, which I have not got (F951 already carries
  that TODO(verify)). So no (b) is in this build; the catcher decides whether it is needed.

**Build plan** (box, at the top's GO; host toolchain):
1. Make a reflink copy of the shared tree into `~/bc5-work/exp0454/d/tree` (the shared tree is read only).
2. Check the unit's md5 is `81e2e825`; run `python3 -I mkd454.py tree/src/libs/bc5LleAgc.cpp`; check the result is
   `0b2db48c`.
3. Configure `d/build` (normal) and `d/build-lean` with the shared builds' CMake cache options, then
   `. ~/bc5-toolchain/env.sh`, `cmake --build … --target kyty_emulator`. Link against the shared backend archive
   `b2fc1766`, unchanged.
4. Record the md5s of both binaries. The lean build must contain ga454 and no wt454 (`strings`).
5. Smoke check, no run: `strings` shows the tags; `host-deps-check.sh`.

**Series after the build:** one arm, the private normal, with `BC5_0454_WAIT_TS=1 BC5_DIRECT_JOB_TS=1` plus the slot
trace and the freeze catcher, up to 4 runs, stop at the first hang. kind `p` in run454d points at
`d/build/src/kyty_emulator` with the md5 check. If the catcher names gate latency, the fix arm adds
`BC5_0454_GATE_ACB=0`.

### Build d and series E (2026-12-08 12:08-12:24, boot `b79567af`)

**Build** (`d/build454d.sh`, host toolchain, configured as `bc5-build.sh` configures the shared builds, the shared
backend archive `b2fc1766`): a reflink copy of the shared tree; the unit patched to `0b2db48c`. Normal
`10a6b90d` (wt454 tags 2, ga454 1); lean `40e4ae26` (wt454 0, ga454 1). It compiled with no new warning in the
changed lines. Runner kind `p` in run454d checks the md5 from `d/normal.md5`.

**Series E** (private normal, one queue, `BC5_0454_WAIT_TS=1 BC5_DIRECT_JOB_TS=1` + slot trace + freeze catcher; the
CU manager done at 12:09:15, the run started 12:20:45; the package cache cold):

| step | run | result |
|---|---|---|
| t2-E1 | zs-NW1-122046 | **silent freeze at 112.4 s** (flips 15/s, then none), then a fault record at 120.7 s (`20261208-122303`, exit 86): a 2-s fence timeout on one dcb in flight since about 99.2 s (corrected below). No GPU kernel line, no page fault |
| E2-E4 | | not run (the arm's first failure) |

- **The freeze came first, at 112.4 s, as in c1 and C1.** The catcher fired at 118 s.
- ~~The record's lone dcb was submitted after the catcher's first gdb attach~~ (wrong, corrected offline the same day,
  see "E1 offline" below): the lean job record gives the dcb (#100249; rr439 numbers it #100248) an age of 21.52 s,
  so it was in flight from about 99.2 s, 13 s before the freeze and 19 s before the catcher. It stands at a
  WAIT_REG_MEM64 (dword 1168) on the host address `0x7f5b5f641000`, function 3, reference 0, mask 0, which the probe
  marks "DROPPED" (served by the host) and still unmet. That is not the gate page (`0x7f57fc021000`). The record is
  not an artifact of the catcher.
- So wt454's table holds nothing useful for this run: there was no F946 stand-off, and the compute rings were empty.

**The spin catcher's first sample** (later attaches saw no such thread, an open bug in the second and third gdb
attach). The Render Thread at `0x903f768d6` runs this loop:
- `pause` ×~40, then `call 0x903f39130(r13, r12)`;
- `rax = [r15]` with r15 = `0x12000054d0`, an object whose first word, `0x000000090926a038`, is a vtable pointer;
- `call [rax+0x38]`, a virtual method, and loop while it returns non-zero (rbx = 0). At the sample it returned 1.

So the title waits for the object at `0x12000054d0` to report ready through its own method. The word the method
reads is one step further: the code at `[0x90926a038+0x38]`. The sampler took `[rax+0x38]` with the stale rax = 1
and missed it. This differs from the PC of the earlier catches (`0x903f014xx`, called from `0x903f38519`): it may be
another wait, or the same wait reached by another path.

**Catcher fixes needed before the next run** (not made yet):
- (i) take one gdb attach only, with three samples inside it (`stepi` / `continue` for 0.3 s), not three attaches;
- (ii) follow a virtual call: read `[[r15]+0x38]`, disassemble that function, and resolve its loads;
- (iii) do not attach while a fault record is possible: detach within 1 s, or snapshot /proc only and read the
  object through `/proc/<pid>/mem`, which stops nothing. (iii) also removes the artifact above.

## E1 offline (2026-12-08, the box on the fourth title; small reads of `20261208-122303` only)

- **Clock.** The record is at 120.75 s. "age" in cpuwrites and the lean job record is "before this record". The soft
  CP's last CPU write of any kind is 19.46 s before the record (about 101.3 s run time): the soft CP wrote nothing in
  the last 19 s, while flips went on to 112.4 s.
- **The object** at `0x12000054d0` (vtable `0x90926a038`) sits in the title's label area: two of its words are
  released by dcbs through the soft CP, +0x40 (`0x1200005510`) and +0xb0 (`0x1200005580`), both written 0 for the
  last time about 21.6 s before the record (about 99.1 s). It looks like a title fence/sync object whose label words
  the GPU (here the soft CP) clears; its method at slot +0x38 most likely returns "busy" while one of them is not 0.
  Not verified: the method's code was not read (the catcher fix below reads it).
- **xp448 touched +0xb0.** 2462.8 ms before the probe's base, at submission 100187 (61 before the stuck dcb):
  "0x1200005580 held 0 at its writer's submission: preset to 1 (dcb at 135)". The writer's 0-release followed
  (cpuwrites 21.607 s). Open: whether a later preset (XQ acquire) set it to 1 again with no release after, since the
  soft CP stopped at about 101.3 s.
- **Which job should have satisfied it.** The candidates: the dcb whose release at dword 135 clears +0xb0 (the next
  frame's copy never ran), and the stuck dcb #100248/9 itself (its wait is below).

**The mask-0 lead, checked (top's question; read-only greps of the shared unit 81e2e825 and the record): refuted.**
- The timeout probe decodes the same packet as `wait op 93 at 1168: label 0x7f5b5f641000 function 3 reference 0x0
  mask 0xffffffffffffffff pfp; now not read DROPPED` (journal-tail line 13247). The mask is all ones, not 0.
- rr439's `mask 0x0` is a print bug of the diagnostic: `rr439_dump` prints dwords 4 and 5 as "reference" and "mask"
  for both forms, but for op 0x93 they are the reference's low and high halves. The evaluation is right:
  `wait_satisfied` (and the probe) take dw4-5 as the 64-bit reference and dw6-7 as the 64-bit mask, compare
  `(v & mask)` with `(ref & mask)`, and nowhere treat mask 0 as "no mask". One diagnostic line to fix, no
  behaviour bug; no patch written.
- rr439's "first unmet now" here means "not readable": `rr439_open_wait` counts a label outside the GPU mappings as
  open (rr439g). 0x7f5b5f641000 is in no GPU mapping (layout-mappings.txt; journal-tail line 526: "operand page
  0x7f5b5f641000 stays unmapped after a forced sync"), and "DROPPED" means the packet is not in the executed list.
  The real questions are therefore: what guest memory 0x7f5b5f641000 is (a 64-bit wait for 0 on a page the backend
  cannot map), and who serves the wait when it is dropped from the GPU stream: c109 shows no wait64 replay on the
  CPU in the last 10 s, and heads.txt finds no standing wait on the gfx ring.
- Field layout of WAIT_REG_MEM64 (op 0x93, 9 dwords: control, address lo, hi, reference lo, hi, mask lo, hi,
  poll): the decode of experiments/0260 (`dec0255.py`) and every record since agree with it (the mask always
  reads as all ones or a field mask, never 0). TODO(verify): no public AMD document or repo file with this layout is
  on the laptop or the box (RPCSX `e8ae1481a` `rpcsx/gpu/Pipe.cpp` leaves `waitRegMem64` unimplemented; Mesa
  `0866ae7` has no such packet); PAL's PM4 headers are the place to cite, not read here.
- **Timeline, reconciled.** The rr439 table was written at the first 2-s fence timeout, about 101.4 s, not at the
  record's 120.75 s: #100248's "2204.2 ms ago" plus the lean record's 21.52 s age agree on a submission at about
  99.2 s, and the xp448 preset (2462.8 ms before the table) at about 99.0 s. The soft CP's last write (19.46 s
  before the record, about 101.3 s) is where the game thread entered that fence wait.
- **Next test (not run):** the fixed catcher below, plus lp439 on `0x1200005510,0x1200005580`
  (`BC5_0439_LABEL_POLL`), on the private normal build; an A/B with the XQ preset off (`BC5_DIRECT_XQ_ACQUIRE=0`) if
  the word reads 1 with no writer in flight.

**Spin catcher fixed (ms454, offline; not run).** `box/memsnap454.py` reads through `/proc/<pid>/mem`, no ptrace stop:
the object (E1's by default, `FZ_OBJ` overrides), its vtable, the method at slot +0x38 (0x200 code bytes,
disassembled with the box's objdump), the method's loads from rdi and one pointer level deeper, then 10 samples of
those words and the object over about 1 s. `freeze454.sh` runs it first; one short gdb attach (spin454.py) only when
the object is unreadable, and its r15 feeds a second /proc pass. Checked: `bash -n`, Python parse, the objdump line
parser on sample lines. Not checked: a stand-in on the box (refused while the box is on the fourth title). Known
limit: a method that is a thunk (`jmp` to another function) stops the walk at the jmp.

**Who makes the wait on 0x7f5b5f641000 (top's question; read-only, offline + small box reads before the box went
unreachable during the check: ssh timed out).**
- **Not BC5-made.** The unit has no WAIT_REG_MEM64 emitter (`IT_WAIT_REG_MEM64` is only decoded, line 2937). The
  backend's only 0x93 user is exp 0341's shadow labels (`shadow_labels.cpp`): they redirect a wait to the job's own
  scratch slot, only for a label the same IB wrote earlier and only with `BC5_DIRECT_SHADOW_LABELS`, which E1's
  environment.txt does not carry. The submit gate's page 0x7f57fc021000 is GPU-mapped (layout-mappings line 24646).
- **The title's own packets.** The dumped buffers (`play-20261208-1220/gc`, decoded with a 20-line reader, nothing
  kept) show the same packet at dword 1168 in every frame dcb (4814 dwords: #100189, #100246) and in the stuck
  4432-dword one: `c0079300 06000113 5f641000 00007f5b 0 0 ffffffff ffffffff 40` (pfp, equal, 64-bit 0, mask all
  ones). The 4432-dword dcb also ends with a RELEASE_MEM at dword 4370 writing the 64-bit value 1 there. The address
  is already in the dcbs at 8.2 s, in the unit's view before the backend (journal line 526).
- **So it is guest memory that the host placed at a host mmap address** (above exp 0439's `kRo112GuestTop`, 1 TiB),
  outside every GPU mapping. ro112 treats it as a host address: 1919 CPU replays of its writes kept; on the GPU the
  wait is dropped (not mapped), and no CPU replay serves a wait64 (c109: 0 in every 10-s window). The title's
  ordering on this word is therefore not enforced anywhere. It is not the hang's direct cause (heads.txt: no
  standing wait on the gfx ring), but it is a fidelity defect for every title that puts a label in such memory.
- **Open, not done (the box became unreachable):** which allocator gave the title 0x7f5b5f641000 (Kyty's flexible
  memory or an HLE call returning host memory; `kernel/memory.cpp` `KernelMapNamedFlexibleMemory` line 5397 is the
  first read), and then the fix: make that memory GPU-mapped as direct memory is, or serve its waits on the CPU.
  No fix written.
- **rp454** (in `d/mkd454.py`, 11th replacement, no word, diagnostic only): rr439 prints the 64-bit reference and
  mask from dwords 4-7 for op 0x93. Test-applied on a laptop copy of unit 81e2e825: 11 replacements ok, new md5
  34a2709e (build d must be rebuilt to carry it).

**Correction (the box back after its 12:36 reboot; small reads).** 0x7f5b5f641000 is BC5's VideoOut label page:
`g_labels` in the unit (line 1002, exp 0071, tag vl439), one anonymous host page given to the title by
`sceVideoOutGetBufferLabelAddress`; label 0 of buffer 0 sits at its start. The dword-1168 wait is the title's "buffer
free" wait on that flip label, and the RELEASE_MEM at 4370 its flip marker. Flexible memory is not involved (its base
is 0x200000000, `kernel/memory.cpp` line 5397 on).
- The wait **is** served: flip-label waits are taken off the GPU and served on the CPU by the ew439/ef path
  (journal: "served flip-label waits ... free with nothing pending 21618" at t 103 s, none held, no forced clear, no
  100-ms bound). c109's "wait64 0" counts replay waits only. My "enforced nowhere" above was wrong, and there is no
  defect to fix here: no mapping fix written. Moving the labels into guest memory (vl439's option a) would let the
  GPU wait itself, a separate design choice, not needed for E1.
- E1's stuck dcb is the flip frame. Its flip-label wait was served (free), so the hang is after dword 1168. heads.txt
  found no standing wait, so the next look is what the GPU was doing at the fence timeout, not this wait.
- rp454 (rr439 print fix) stays in `d/mkd454.py`.

## Series F (prepared, not started; waits for the top's GO, the box is on the fourth title)

**Build d2** = build d + rp454: `d/build454d.sh` now expects unit md5 34a2709e (11 replacements), keeps the previous
binaries beside as `d/kyty_emulator-<normal|lean>.<md5>` (d's normal 10a6b90d), and writes `d/normal.md5` for
run454d's kind `p` itself. Copy to `~/bc5-work/exp0454/`: `d/mkd454.py`, `d/build454d.sh`, `box/freeze454.sh`,
`box/memsnap454.py` (beside freeze454.sh), then `systemd-run --user --unit=e454-build --collect bash
~/bc5-work/exp0454/d/build454d.sh` (at least 70 GB free; about 25 min).

**Steps** (one arm, up to 4, stop at the first failure, 60-s gaps, runs at least 10 min after the CU manager):
`systemd-run --user --unit=e454f-seq --collect bash ~/bc5-work/exp0454/seq454d.sh 60 <shared normal> <shared lean>`
with, for k = 1..4, `"t2-F$k:p:BC5_0454_WAIT_TS=1 BC5_DIRECT_JOB_TS=1 BC5_0439_LABEL_POLL=0x1200005510,0x1200005580
BC5_0439_LABEL_POLL_OUT=$HOME/bc5-work/exp0454/f/lp-t2-F$k.txt BC5_DIRECT_UMR_ON_TIMEOUT=1"` (make `f/` first; the
slot trace is added by run454d). The freeze catcher now reads the spin object through `/proc/<pid>/mem` (ms454).

**The GPU state at a fence timeout.** The shared normal build has no wg/cx-type CP record of its own. What it has is
`BC5_DIRECT_UMR_ON_TIMEOUT=1` (exp 0058, sh439/qk439): at the host's 2-s fence timeout, before the record ends the
game, it runs `sudo -n /usr/local/bin/bc5-gpu-hang-dump` (version 4: the graphics pipe's registers, the CP header
histories, the per-queue compute state, the gfx ring and its IBs decoded) into `umr-waves-0.txt` of the capture
directory. A devcoredump would not come: the record ends the game at 2 s, before the kernel's 10-s timeout, so the
kernel never resets. **The top's yes (2026-12-08):** the helper is the maintainer's installed, whitelisted NOPASSWD
diagnostic (exp 0058), called by the emulator; the sub-session itself still runs no sudo. The word stays in.

**Reading per failure:** `<run>.when` and `.N.mem` (the object, the method's code, its words sampled); lp439's
timeline of +0x40/+0xb0 (their last writes and the job of each); acbs.txt's wt454 lines; `umr-waves-0.txt` for the
packet the CP stands at. Caveat: the label addresses are E1's; memsnap prints the object each catch, so a moved
object shows at once.

**Series F, run (2026-12-08 12:45-12:56, boot of 12:36, build d2 normal 1064a719 / lean 41412a4b, unit 34a2709e).**

| step | run | result |
|---|---|---|
| t2-F1 | zs-NW1-124631 | **silent freeze at 35.7 s** (31 flips/s, then none; the run went on to its 480-s stop). No fault record, no fence timeout (so no umr dump), no GPU kernel line |
| F2-F4 | | not run (the arm's first failure) |

- **Not E1's wait.** ms454 read E1's object through /proc/mem with no stop: its slot-+0x38 method is
  `mov rax,[rdi+0x40]; ret`, so E1's loop (`cmp rax,rbx; jne`, rbx = 0) waits for the qword at +0x40
  (`0x1200005510`) to become 0. In F1 it reads 0 in all 10 samples: that wait is met. eu-stack puts F1's Render Thread
  (state R) at `0x903f01499` called from `0x903f38519`: the c1/C1 site, not E1's.
- **The early freezes meet the pad audio ports opening.** In every t2 run the title opens AudioOut port 1 (type 4)
  and port 2 (type 10) on the pad at 32-38 s. c1 froze at 36.94 s (ports at 37.12/37.17 s), F1 at 35.75 s (ports at
  35.62/35.65 s). The clean runs open them at the same moment and go on (A1 35.76, D1 35.76). Two of two early
  freezes within 0.2 s of the open: a lead, not proof. After the freeze the Render Thread makes no more
  GetFlipStatus calls (6031161 from 38 s to the end), and every flip asked for was presented (921/921).
- **Labels +0x40/+0xb0 (lp439, the top's stale-write question).** 2067 changes, all on dcb releases (1185 release
  registrations, ring -1) and the title's own sets to 1: every 1->0 had a registered release (1032, none without);
  no host write of an older value seen on these two labels. lp439 polls every 100 us and logs changes only, so a
  pulse shorter than that is not seen. Their last change was at 33.78 s; both stayed 0 to the end.
- **Catcher gap:** the /proc reader followed E1's object, the wrong place for this site. Registers at an unknown PC
  need one ptrace stop; next catcher: when eu-stack's frame 0 is not in E1's loop, take one gdb attach (spin454.py,
  registers + the loop's code) and run ms454 on the loop's base register.

## Series G (prepared, not started; waits for the top's GO): the pad audio A/B

**The word, no build.** `KYTY_BC5_NO_PAD_AUDIO=1` (exp 0372/0419, `audio.cpp` line 612 and 1240 of the shared tree;
"=0" is off; unset in `bc5-run.env` and in `switch_defaults.hpp`): the pad-speaker port (type 4) opens on the
default sink instead of the DualSense, and the vibration port (type 10) opens no SDL device at all (its frames go to
the rumble fallback, F214/F328). The arm therefore removes both pad streams, but not an SDL open at that moment
(the type-4 port still opens, on the default sink).

**History (checked before naming a class).** F326 and F328 (2026-10-24, DualShock 4): a pad-speaker port on the
default sink as a blocking port held the title's audio thread up to 1.1 s, and rumble writes took SDL's joystick
lock on the caller's thread; fixed by F330 (non-blocking default, rumble worker). F502: pad ports close and reopen
across a device removal. No F-row or LESSONS entry names a freeze at the ports' open.

**What the open does (shared tree, read-only).** `AudioOutOpen` runs on the title's calling thread and holds the
AudioOut mutex (`m_mutex`, line 1211) across `OpenSdlDevice`: the DualSense lookup, then `Bc5OpenSdlAudioDevice`
under `g_bc5_sdl_open_mutex` (line 477), i.e. SDL's open through PipeWire with `PIPEWIRE_PROPS`
(node.dont-reconnect/fallback). Every other AudioOut call (output, volume, state; lines 1262-1469) takes `m_mutex`, so
a slow open stalls the title's audio threads for its length. The SDL playback thread it creates runs at nice -15
("SDLAudioP52"). In F1's snapshot nothing waits in AudioOut or SDL's open: the audio thread sleeps in
`AudioOut2ContextPush` -> `Bc5AudioFixesWaitForRoom` (as in A2, B1, C1), SDL's rumble thread waits on its semaphore,
so the open had finished (both "opened" lines are logged). Candidate R (SCHED_RR for the title's worker-family
sleepers) is not on these threads by name; not excluded.

**Catcher fix (cw454, offline; checked: `bash -n`, Python parse, the frame-0 pick and range test on F1's eu-stack;
not checked: the words mode on a live process).** After eu-stack, `freeze454.sh` takes the Render Thread's frame 0;
outside E1's loop (0x903f76880-0x903f76910) it takes ONE gdb attach (`spin454.py`: registers, the loop, each memory
operand's address and value, each callee's first 24 instructions, direct or through a pointer read at the stop, and
`bt 8`), then samples the operand words 10 times over 1 s through `/proc/<pid>/mem` (`memsnap454.py <pid> words`).

**Steps** (build d2 kind `p`; runs at least 10 min after the CU manager, 60-s gaps; a failure ends only its arm;
the arm key is the id without its digit):
`W="BC5_0454_WAIT_TS=1 BC5_DIRECT_JOB_TS=1 BC5_0439_LABEL_POLL=0x1200005510,0x1200005580 BC5_DIRECT_UMR_ON_TIMEOUT=1"`,
then `seq454d.sh 60 <shared normal> <shared lean>` with, for k = 1..4 alternating,
`"t2-G$k:p:$W KYTY_BC5_NO_PAD_AUDIO=1 BC5_0439_LABEL_POLL_OUT=$F/lp-t2-G$k.txt"` (arm 1, pad audio off) and
`"t2-H$k:p:$W BC5_0439_LABEL_POLL_OUT=$F/lp-t2-H$k.txt"` (arm 2, on). Copy first: `freeze454.sh`, `spin454.py`,
`memsnap454.py`. Reading: early freezes (30-40 s) per arm, and each catch's `.spin` / `.words`.

**Series G, run (2026-12-08 13:10-13:28, boot 13:08:32, build d2 kind p; one arm key for all eight steps, so the
first failure ends the series, the top's standing rule; odd steps pad audio off, even on).**

| step | run | result |
|---|---|---|
| t2-G1 (`KYTY_BC5_NO_PAD_AUDIO=1`) | zs-NW1-131856 | **silent freeze at 35.7 s**, the same as F1. No fault record, no fence timeout, no GPU line |
| G2-G8 | | not run (first failure) |

- **The pad audio route is not the cause:** with both pad streams off the title froze at the same moment (35.7 s).
  The ports' open at 32-38 s marks the scene's timing, nothing more (one run, but the freeze did not move).
- **The fixed catcher caught the wait (one gdb attach, then /proc samples).** The Render Thread loops at
  `0x903f014d9`:
  - `call 0x903f39130(rdi = the string at 0x9076d6ba9, "PushBuffer::Wait...", rsi = [rbp-0x38])` (a timed pause
    with a label);
  - `rax = [rbx]`, rbx = `0x1200006850`, an object of E1's class (vtable `0x90926a038`), then `call [rax+0x38]`,
    whose code (ms454 in F1) is `mov rax,[rdi+0x40]; ret`;
  - `cmp rax, r13; jae out`, r13 = `0x3bb0060007b`: the title waits until the 64-bit word at `0x1200006890`
    (object +0x40) reaches `0x3bb0060007b`.
  - So all the silent freezes wait in the title's **PushBuffer wait on a 64-bit fence word that the GPU work's
    releases write**: F1/G1 (object 0x1200006850), E1 (object 0x12000054d0, same class), and D2's Render Thread
    sat in the same loop (`0x903f0148d`, rbx = 0x1200006850) while its GPU hung (F946).
  - The word's own value was not sampled: the words pass read the operands (object +0x00/+0x08), not the method's
    load at +0x40. Fixed: the catcher now follows every operand whose first word is a title vtable with ms454's object
    mode (checked on G1's spin file: it picks 0x1200006850).
- **Lead for the top's question (not proven):** in F1/G1 the GPU is not stuck (no fence timeout in 445 s), so the
  fence word stays below the target although the jobs complete. Either the release that writes the target was never
  submitted, or a later write put an older value back, e.g. a soft-CP CPU replay of an earlier release after the GPU
  had written the newer one (the shared build replays about 600 releases and 45,000 WRITE_DATA per 10 s on the CPU).
  The next series names it: lp439 on `0x1200006890,0x1200006894` (each change, and each release registered with its
  value), plus the object-follow catcher.

## Arm N3, the driver-setting A/B (prepared; not run: the boot carries GPU lines)

- **The ask (the top, 14:0x):** the second title's failures today are on every build, the pre-0453 one included; the
  driver changed since the 8/8-clean 12-04 series: modules 0010/0011 (built 12-07 for the fourth title) and
  `bc5_vm_nohole=4` at every boot (3 before). Arm N3: the top sets `bc5_vm_nohole=3`, then shared normal 32024220,
  the t2-A1 words (the slot trace is added by run454d), the catcher, lp439 on `0x1200006890,0x1200006894`, up to 4
  runs, stop at the first failure.
- **The 12-04 kitS9 series ran on** the ten-ring module that `bc5-driver.sh` built and installed on 12-02 (commit
  01689e76; patches 0001 compute-pin, 0003 32-compute-rings, 0006-0008 vm-nohole `7e8e304e` `e817d5b5` `a88d73d5`,
  as exp 0451's RUNS names the running module's series on 12-06), loaded by bc5-pin with `bc5_vm_nohole=0` at insmod
  and set to 3 once the desktop is up (`bc5-driver.sh` line 145; exp 0448's README: "bc5_vm_nohole 3 unless named").
  Its PIN is not in any record I found, and the box's journal starts on 12-06, so the boot line of 12-04 cannot be read.
- **run454d.sh** now logs every `bc5_vm_nohole*` parameter (the value and the cuts/flushes/native/... counters)
  before and after each run.
- **Not run:** at 14:06, holding BOX-LOCK, the boot of 13:08 showed the fourth title's GPU lines from 14:00:45 on (ring
  comp_1.1.1 and comp_1.2.0 timeouts and ring resets). By the standing rule no run on that boot; the lock was given
  back. Driver state then: nohole 4, cuts 14101, flushes 46549, native 0, holds 0, remainder 2.
- **Also prepared, not built (d3, lw454 in `d/mkd454.py`, unit 0e66d16d, 18 replacements, test-applied on a laptop
  copy):** every soft-CP CPU write into an lp439 label gets a "cpu" line (value, site, thread, the replayed buffer
  and packet, and whether that packet ran on the GPU too, was taken off it, or the replay had no GPU marks). It
  answers "which writer, and was it on the GPU too" for the fence word; the shared build of arm N3 does not have it.

**Arm N3, run (2026-12-08 14:09-14:27; boot 14:07:19, module 0011, `bc5_vm_nohole` set to 3 by the top; shared
normal 32024220).**

| step | run | result |
|---|---|---|
| t2-N1 | zs-NW1-141742 | **played to the stop** (presenting to 479 s of 488 s, no mid-game freeze); then at 485.7 s the exit fault: a fault record `20261208-142551` (one 22,764-dword dcb, "no standing wait found"; the exit teardown released 18 ring heads) and the kernel's `ring gfx_0.0.0 timeout` with a ring reset, thread `bc5-pl-exit` (F950's class, open, also on kit u1) |
| N2-N4 | | not run: a GPU kernel line ends the series on its boot |

- Driver counters: before nohole 3, cuts 0, flushes 0, remainder 0; after nohole 3, cuts 0, flushes 50971, native 0,
  holds 0, remainder 164.
- One run cannot separate nohole 3 from 4 (the mid-game freeze came in about one run of two today).
- **The fence word goes backwards (lp439 on `0x1200006890` and `+4`, 347,656 changes).**
  - The word is the title's 64-bit PushBuffer fence. The high dword is a sequence number. The low dword climbs
    `0x0060000f..0x0060007d` inside one sequence number and ends at the marker `0xfff0007e`.
  - All writers lp439 saw are dcb RELEASE_MEMs: 1,044,090 registrations of `0x0060xxxx` and 28,635 of `0xfff0007e`.
  - Changes the reader would see as a lower 64-bit value were counted after merging one write seen in two 4-byte
    reads; that merge is only a guard against tearing at the poll. This left 1,287 steps back: 571 to a lower
    sequence number (1 to 5 back, always to an older `0x....fff0007e` end marker) and 716 inside one sequence
    number.
  - They start at 33.4 s, the moment of the early freezes (c1 36.9, F1 35.7, G1 35.7 s). There are 636 in 30-60 s
    and 533 in 60-90 s, then a few per 30 s.
  - Example at 33.452 s: `0x40e0060007b` -> `0x40bfff0007e`.
  - G1's frozen wait was for `0x3bb0060007b`. A step back that is the last write before the title waits leaves the
    word below the target for good. That is the freeze. N1 survived because newer writes followed each step back.
- **Who writes the old value is not named here.** The shared build does not log CPU writes. The fourth title's
  finding (a soft-CP CPU replay on bc5-cq0 re-writing a RELEASE_MEM late with its old value) fits: every old value is
  a dcb release's own data. The proof is d3's lw454 line ("cpu" with the packet, and ran-on-gpu / taken-off-gpu /
  unmarked-replay).
- The step backs happen at nohole 3 too, so the driver setting is not needed for the mechanism (one run).

## Arm R prepared: the 12-04 reproduction (2026-12-08, offline)

The frame (the maintainer's point): the second title was 8/8 clean on 12-04 (kitS9, exp 0448 row "ALL CLEAN 16/16").
Today the shared build freezes or faults in about one run of two. Something changed in between. Step-backs of the
fence on today's build do not answer what changed.

### What the kitS9 t2 series ran (12-04 18:35-19:08)

- **Runs.** Six normal runs (zs-NW1-183504, -183943, -184419, -184858, -185336, -185814) and two lean runs
  (zs-SW1-190251, -190729), about 4.5 min apart. The chain was exp 0448 `frs9chain.sh` (bake0448frs9-kit); the runner
  was a zs114t-family runner (meta "launcher changed lines 1", header "the launcher script f0f70957").
  - Each run lasted 240 s. Keys came at 70 s (1300 frames). zs-NW1-183504's last fps line is at t 239.988 s.
- **Binaries.**
  - normal 9b7135e1, lean 5bf8959c. They are still on the box as `kytyplus-build{,-lean}/src/kyty_emulator.before-0451u1`
    (md5 checked today). The pinned copies the runs used (`k439/shared-{normal,lean}/kyty_emulator.*`) are gone.
  - They can be rebuilt from kit kitS9 (bake0448f-b/kitS9: unit fbed7a8f, tree diff 56c441ae).
- **Words.** Only `BC5_RUN_ENV=bc5-run.env` plus the runner's own. There was no slot trace, no lp439, no UMR word,
  and no `--fullscreen` (windowed).
  - bc5-run.env is 64263beb, unchanged since 12-01 13:25, so it is the same file today.
- **Launcher.** play-title.sh f0f70957, the same as today. The derived copy differs only in the cd line.
- **Runner.** exp0448/tf448c/zs114t.sh 11987667, unchanged since 12-01. Today's zs114t-pinned.sh is that file minus
  the stock-module refusal line.
- **Save.** The same read-only snapshot as today. The md5 in meta differs (12-04 91bb80e5, today 272777738), but
  **only by sort order**.
  - Today, sorting the snapshot's md5 list with LC_ALL=C or C.UTF-8 gives 272777738dfd7088; pl_PL or en_US gives
    91bb80e5fd85ca56.
  - run454d.sh exports LC_ALL=C; the 12-04 chain ran in the box locale (pl_PL.UTF-8).
  - The file contents are identical. After a run, both copies hash the same (fdf0ca40): the game rewrites the prefs
    save the same way.
- **Package.** The same NAS file (`game.pkg`, mtime 11-08).
- **Cache.** 12-04's cache copy was 24655 MiB (base stamp 24d52dfb).
  - The top removed the shared bc5-mount cache on 12-07 16:40 and 17:42 (CACHE-REMOVED.txt) and it was rebuilt.
  - Today's copy is 20630 MiB (stamp 114b2c75), remade at N1's start.
  - Every t2 run of exp 0454 ran after that removal.
- **Kernel and image.** The kernel was 7.3.5-ogc3.1.fc45 on both dates, and bazzite 45.20261125 was booted on both.
- **Module.** The 12-02 module: bc5-driver.sh at 01689e76, patches 0001, 0003, 0006, 0007, 0008, PIN 45644fd5. It
  was loaded with compute_pin=1 num_kcq=11, and bc5_vm_nohole was set to 3.
  - Its .ko is not in `driver/` any more; `driver/<kv>` now holds only enable logs. `/var/lib/bc5-pin` is
    root-only, so I could not check it.
- **Flat apertures.** The GPU had amdgpu's apertures (0x1000/0x2000) and BC5 rewrote the programs on the CPU (fp439).

### Every difference from today's t2 runs

1. **Emulator.**
   - Today: shared 32024220 (bake 0453: kitS9 -> u1 aa32fc93 -> host-copy cuts, a6, mb451), d2 1064a719, and the
     o kind aa32fc93 (B1 faulted).
   - 12-04: 9b7135e1.
2. **Module 0011 vs the 12-02 module.**
   - **0010:** at nohole 4, a REPLACE that cuts a PRT mapping or a resident per-VM BO's mapping is held, not sent to
     the stock clear path. This is the fourth title's compute <- clear <- gfx cycle. 0010 says 0 to 3 behave as
     before.
   - **0011:** `bc5_sh_mem_bases=0x80007000` puts the console's flat apertures into SH_MEM_BASES of graphics VMIDs
     1-7. That covers every graphics client: the compositor, RADV, and BC5.
     - mb451 in today's build then turns the CPU rewrite off.
     - The parameter is read-only (set at insmod). N3 (nohole 3) still ran with it, so N3 was not the 12-04 module
       condition.
3. **The flat-aperture route.** 12-04: amdgpu apertures plus the fp439 CPU rewrite. Today: the console apertures,
   with the programs unchanged.
4. **Run words.** Today: BC5_0448_SLOT_TRACE plus ZW_RANGE, lp439, and BC5_DIRECT_UMR_ON_TIMEOUT. 12-04: none.
   - Every silent freeze today ran with the slot trace (c1, C1, E1, F1, G1).
   - But A1 and D1 were clean with the trace, and s1 (no trace) was clean. One run each, so this does not decide.
5. **Fullscreen.** Today `BC5_PLAY_ARGS=--fullscreen` (run454d's ZS_EXTRA); 12-04 windowed.
6. **Run length.** Today 480 s; 12-04 240 s. The freezes came at 35-160 s, inside both.
7. **Locale.** Today LC_ALL=C for the emulator too (run454d exports it); 12-04 pl_PL.UTF-8.
8. **The cache.** Cold-rebuilt on 12-07, so the package's read timing differs.
9. **Beside the run (today only).** The freeze catcher (/proc reads every 5 s; it attaches only after a stall), the
   cq-thread probe, and the 10-min wait after the CU manager.
10. **Unchanged.** The save content, the package, the launcher, the runner, bc5-run.env, and the kernel and image.
    - Not checked: service files beside bc5-pin, because the box stopped answering ssh (timeout) while I read them.

### The plan for arm R

**R: the 12-04 emulator on today's box, up to 6 runs, stop at the first failure.**

- **Binary.** Copy `kytyplus-build/src/kyty_emulator.before-0451u1` to `exp0454/r/kyty_emulator.9b7135e1` (read-only).
  It must be md5 9b7135e1.
  - It has lp439 (same format line, "rel|wait" lines) and BC5_DIRECT_UMR_ON_TIMEOUT. It has neither the rp454 print
    fix nor mb451.
- **Runner.** run454d.sh now has kind `r` and the switch `R454_1204=1`, which gives 240 s, windowed, and the box
  locale.
- **Words.**
  `NOTRACE BC5_DIRECT_FLAT_APERTURE=0 BC5_DIRECT_FLAT_APERTURE_PIECES=0 BC5_0439_LABEL_POLL=0x1200006890,0x1200006894 BC5_0439_LABEL_POLL_OUT=<exp0454>/f/lp-t2-R<n>.txt BC5_DIRECT_UMR_ON_TIMEOUT=1`
  - **The flat-aperture words are required on module 0011.** 9b7135e1 has no mb451, so it would rewrite the
    console's literals to amdgpu's apertures while SH_MEM_BASES holds the console's.
  - With both words at 0 the programs run unchanged, which is mb451's result.
  - Check in the play log that fp439 reports no rewritten programs.
  - Exp 0452's 12-07 19:14 run used the same two words.
- **Driver.** Module 0011 as booted. Read nohole (3 or 4) before each run; the top sets it.
- **Command.**
  `systemd-run --user --unit=e454-seqR --collect --setenv=R454_1204=1 bash seq454d.sh 60 <exp0454>/r/kyty_emulator.9b7135e1 <lean> "t2-R1:r:<words>" ... "t2-R6:r:<words>"`
- **Reading.** Read the fence word's last value against the target, every step back with its time, and the freeze
  catcher's snapshots as in N1.

**If R is clean (6/6): bisect, one difference per arm.** The emulator is then the cause. Each arm keeps R's
conditions and changes one thing, cheapest first:

1. **Rd: today's conditions around the old binary.** LC_ALL=C, fullscreen, 480 s, and the slot trace (kind r
   without R454_1204).
2. If Rd is still clean: the binary steps **9b7135e1 -> aa32fc93 (u1) -> 32024220 (0453)**.
3. Then inside the failing step's units, by their switches.

**If R freezes too: the difference is outside the emulator.** The next arm is the 12-02 module (no 0010 or 0011,
apertures back to amdgpu's), with 9b7135e1 and fp439 on (no flat-aperture words). The top builds and boots it:

- Laptop:
  `git archive 01689e76 tools/scripts/bc5-driver backend/kernel-patches experiments/0443-gpu-decides-waits/kit | ssh bc250 'mkdir -p ~/bc5-work/exp0454/drv1202/repo && tar -x -C ~/bc5-work/exp0454/drv1202/repo'`
- Box (user):
  `cd ~/bc5-work/exp0454/drv1202/repo && bash tools/scripts/bc5-driver/bc5-driver.sh build ~/bc5-work/driver/7.3.5-ogc3.1.fc45.x86_64-1202`
  - This runs build-pin.sh with the five patches of `series`, whose md5s are checked.
  - The PIN must come out 45644fd523cdc20214c3b7b37f2dd4ae.
- Box (top, sudo):
  `bash tools/scripts/bc5-driver/bc5-driver.sh install ~/bc5-work/driver/7.3.5-ogc3.1.fc45.x86_64-1202`, then enable
  and boot.
  - It loads with compute_pin=1 num_kcq=11 bc5_vm_nohole=0, then sets 3. It has no bc5_sh_mem_bases.
  - Today's bc5-pin passes bc5_sh_mem_bases at insmod. The 12-02 module does not know that parameter, so check the
    loader line before booting.
- Then the cold-cache and the compositor (0011 touches every graphics client) are explained by the module arm or
  left as the last items.

Not done (the order): no d3 build. The box was not written to; all reads above are read-only.

**Arm R, started (2026-12-08 14:49:51; boot 14:48:14, no GPU kernel line, module 0011, nohole 4; BOX-LOCK free).**
run454d.sh (6192ab55) copied to the box; `exp0454/r/kyty_emulator.9b7135e1` (md5 checked); unit `e454-seqR`,
`R454_1204=1`, steps t2-R1..R6 (kind r, the words above, lp439 out `f/lp-t2-R<n>.txt`), gap 60 s. R1 waits 525 s
(10 min after the CU manager).

**Arm R, stopped before R1 (2026-12-08 14:52, the top, on the maintainer's order: the fourth title instead).** No R run
happened; the series never took BOX-LOCK. Arm R stays approved and prepared (the binary and run454d.sh are on the box);
it starts only when the top gives the slot.

**Arm R, run (2026-12-08 14:58-15:17; boot 14:55:48, no GPU kernel line at the start, module 0011, nohole 4; binary
9b7135e1, `R454_1204=1`: 240 s, windowed, box locale; flat-aperture words 0; lp439 on the fence).**

| step | run | result |
|---|---|---|
| t2-R1 | zs-NW1-150613 | **clean**: presenting to 239 s of 239 s (last fps line 239.79 s, 41 flips/s), exit 0, no GPU line, no fault record, the freeze catcher took no snapshot |
| t2-R2 | zs-NW1-151254 | **GPU page fault at 214 s**: presenting to 214 s of 224 s, SIGKILL (exit 137), fault record quick-52967.txt, 9 GPU lines |
| R3-R6 | | not run: a GPU kernel line ends the series on its boot |

- **R1's NOT CLEAN in steps.txt is wrong.** It came only from MangoHud's "csv too few frames", which every windowed
  run prints; 12-04's zs-NW1-183504 printed it too and was counted clean.
  - run454d.sh (8f1eb544) no longer counts that line under `R454_1204`. R2-R6 were started again as unit e454-seqR2.
- **R2's fault** (kernel log, 15:16:30): `[gfxhub] page fault (src_id:0 ring:24 vmid:5)` from thread bc5-ring.
  - Address `0x0000dfac00000000`, client SQC (data), PERMISSION_FAULTS 0x3, MORE_FAULTS 1, WALKER_ERROR 0.
  - The box dropped the ssh session about 70 s later (a reboot or gpu-watch), so the play log's tail was not read.
- **fp439 rewrote nothing** in R1: 0 "flat aperture: program" lines, and "the flat-aperture rewrite reaches every
  piece: 0".
- **Driver counters after each run.**
  - R1: cuts 0, flushes 21816, remainder 8.
  - R2: cuts 1, flushes 42514, remainder 19.
- **Fence step-backs on the 12-04 build** (box/fence454.py: polls under 0.2 ms apart are merged, and each 64-bit
  value is compared with the one before):
  - R1: 725 (701 to a lower sequence number), the first at 33.109 s (`0x3cd0060007d` -> `0x3cafff0007e`). Per 30 s:
    326 in 30-60 s, 276 in 60-90 s, 113 in 90-120 s, then a few.
  - R2: 655, the first at 31.999 s. 21 in 30-60 s and 271 + 339 in 120-180 s.
  - For comparison, the same script on N1 (32024220) gives 451, the first at 33.446 s (and one at 28.7 s). The
    1,287 written above for N1 came from the earlier merge rule; compare runs only by fence454.py.
- **Reading.**
  - The fence step-backs are not new since 12-04: the 12-04 binary shows them from about 32-33 s, as today's build
    does. They did not freeze R1 or R2.
  - With the 12-04 binary on today's box, one run in two failed (a GPU page fault, not a silent freeze). So the 12-04
    emulator alone does not bring back 8/8.
  - The plan's branch "R fails too" applies: the difference is outside the emulator. The next arm is the 12-02
    module (no 0010/0011), with the build command above.
  - Two caveats:
    - It is one failure in two runs.
    - On module 0011 the old build ran with its CPU rewrite off and the console apertures. That is not 12-04's
      aperture route (amdgpu's apertures plus the rewrite), and an SQC data fault fits a shader address problem.
      This is one more reason why the module arm, which restores that route as well, is the right next step.

## Arm M prepared: the 12-02 module (2026-12-08, offline and read-only)

**The PIN.** build-pin.sh's PIN is the md5 of the whole `amdgpu-pin.ko` file.

- The top's build `driver/7.3.5-ogc3.1.fc45.x86_64-1202` (PIN b5aa545d) and the 12-02 module
  `exp0443/pin735-k11-0008` (PIN 45644fd5) are compared below.
- **Same build inputs:**
  - the same five patch md5s (0001 c4e7133c, 0003 4fa2fd99, 0006 7e8e304e, 0007 e817d5b5, 0008 a88d73d5);
  - the same source (v7.3.5-ogc3 = 7522e30f) and the same gcc 16.2.1;
  - the same size (48,218,728 bytes), vermagic and 105 parameters, with no debug sections.
- **The files differ in 19 bytes, all inside one section, `.note.gnu.build-id`.** A per-section md5 over the ELF
  section table finds all 86 other sections byte-identical. So the code and data are the same as 12-02's module.
  Only the linker's build id differs.
- **"repository ? + local changes" in MANIFEST is cosmetic.** bc5-driver.sh's write_source runs
  `git rev-parse HEAD` and `git diff --quiet` in the repo. The git-archive copy has no .git, so both fail and print
  that text.
- **Which module ran on 12-04.** The 12-02 module bc5-pin loaded on 12-04 was bc5-driver.sh's build. Its .ko is
  gone, and the 12-07 enable logs record only the modules that replaced it (0010 d952a69c, 0011 cec25194).
  series names 45644fd5 as the module these patches make. The section compare shows any build of these inputs gives
  the same code.

**The loader.**

- bc5-pin's `install` writes `/var/lib/bc5-pin/params` from `PIN_PARAMS`, default
  `compute_pin=1 num_kcq=11 bc5_vm_nohole=0`, and `runtime` from `PIN_RUNTIME`, default `bc5_vm_nohole=3`
  (bc5-pin lines 166-167; the same in both repos).
- Today's 0011 install was made with `bc5_sh_mem_bases=0x80007000` added. The 12-07 06:50 enable log says
  "params at boot: kernel line amdgpu.* + compute_pin=1 num_kcq=11 bc5_vm_nohole=0 bc5_sh_mem_bases=0x80007000",
  and today's boots read nohole 4.
- The check at enable refuses any insmod word that is not a parameter of the module (pin-once v3.4). So the 1202
  module needs a fresh install with the default params. Reusing 0011's params file would be refused.
- `amdgpu.lockup_timeout=10000` comes from the kernel line, as before.
- The shared builds still run on the 1202 module: mb451 finds no `bc5_sh_mem_bases` and leaves the rewrite as
  `BC5_DIRECT_FLAT_APERTURE` says, the 12-04 route.

**Install and boot (the top, sudo; the box idle, no emulator).** Call these scripts with the 1202 repo,
`R=~/bc5-work/exp0454/drv1202/repo/tools/scripts/bc5-driver`. W is
`~/bc5-work/driver/7.3.5-ogc3.1.fc45.x86_64-1202`.

1. `sudo env PIN_PARAMS="compute_pin=1 num_kcq=11 bc5_vm_nohole=0" PIN_RUNTIME="bc5_vm_nohole=3" bash $R/bc5-driver.sh install $W`
   - This disables bc5-pin and installs W. The pinned mode stays off.
2. `sudo bash $R/bc5-driver.sh enable`. Its checks run here, and the next boot is pinned.
3. `sudo /usr/local/bin/bc5-reboot`.
4. Read back (the user can do this):
   - `md5sum /sys/module/amdgpu/...` is not readable, so use `bash $R/bc5-driver.sh check`. It should say "loaded
     amdgpu: the pin build" and installed md5 b5aa545d.
   - `cat /sys/module/amdgpu/parameters/bc5_vm_nohole` should read 3.
   - `ls /sys/module/amdgpu/parameters/bc5_sh_mem_bases` should say: no such file.
   - `num_kcq` should read 11.
   - `journalctl -k -b` should have no GPU line.

**Undo (back to 0011, the same way).**

1. `sudo env PIN_PARAMS="compute_pin=1 num_kcq=11 bc5_vm_nohole=0 bc5_sh_mem_bases=0x80007000" PIN_RUNTIME="bc5_vm_nohole=4" bash ~/bc5-work/exp0451/drv0011/repo/tools/scripts/bc5-driver/bc5-driver.sh install ~/bc5-work/driver/7.3.5-ogc3.1.fc45.x86_64-0011`
2. `enable` with the same script.
3. Reboot.

The PIN_RUNTIME value of 0011's install is not in its log. nohole 4 is what today's boots read, so the top should
check it against his own install command.

**Why not pin-once.** pin-once.sh arm gives one pinned boot, but bc5-pin stays enabled with 0011 beside it on that
boot. I did not check how bc5-pin acts on a pin-once boot, so the bc5-driver route above is the proven path.

**Arm M run plan (after the boot above; the fourth title not running).**

- **Binary and runner:** kind r (9b7135e1), `R454_1204=1` (240 s, windowed, box locale), up to 6 runs, stop at the
  first failure. Unit `e454-seqM`, steps t2-M1..M6.
- **Words:** `NOTRACE BC5_0439_LABEL_POLL=0x1200006890,0x1200006894 BC5_DIRECT_UMR_ON_TIMEOUT=1 BC5_0439_LABEL_POLL_OUT=<exp0454>/f/lp-t2-M<n>.txt`.
  There are no flat-aperture words, so fp439 is on as on 12-04.
- **Check:** the play log must say "the flat-aperture rewrite reaches every piece: 1", as zs-NW1-183504 did on
  12-04. 12-04's log has no "flat aperture: program" lines either, so that count is not a check.
- **Read for each run:**
  - steps.txt (presenting to);
  - "driver before/after" (nohole 3; the 0010 counters cuts and remainder do not exist on this module, so run454d's
    nh() prints only what is there);
  - `fence454.py f/lp-t2-M<n>.txt`.
- **Reading the result:**
  - If M is 6/6 clean and R failed 1 in 2, the module (0010/0011 and the aperture route) is the difference.
    Bisect next: 0011 with `bc5_sh_mem_bases=0` against 0011 with 0x80007000.
  - If M fails too, the difference is left in the environment: the cold cache, the compositor, the boot services.

**Arm M, run (2026-12-08 15:41-16:22; pinned boot 15:39:00 on the 12-02 module b5aa545d, which has the same code as
45644fd5; nohole 3, no `bc5_sh_mem_bases`; M1 started on a cold zs114 cache; binary 9b7135e1, `R454_1204=1`, fp439
on, lp439 on the fence). 6/6 clean, no GPU line on the boot, no fault record (980 -> 980), and the freeze catcher
took no snapshot in any run.**

| step | run | presenting to | fp439 "reaches every piece" | nohole counters after (cumulative on the boot) | fence step-backs (fence454.py) |
|---|---|---|---|---|---|
| t2-M1 | zs-NW1-154959 | 239 / 239 s | 1 | flushes 20147, remainder 8 | 558, first at 19.0 s (one), then from 32.9 s |
| t2-M2 | zs-NW1-155523 | 240 / 240 s | 1 | flushes 42639, remainder 27 | 497, first at 32.1 s |
| t2-M3 | zs-NW1-160050 | 239 / 240 s | 1 | flushes 66970, remainder 166 | 112, first at 32.0 s |
| t2-M4 | zs-NW1-160614 | 241 / 241 s | 1 | flushes 95160, remainder 368 | 144, first at 32.5 s |
| t2-M5 | zs-NW1-161137 | 240 / 240 s | 1 | flushes 124230, remainder 582 | 121, first at 31.9 s |
| t2-M6 | zs-NW1-161658 | 239 / 239 s | 1 | flushes 150467, remainder 784 | 192, first at 30.4 s |

- Holds, native, pending, released and skipped stayed 0 throughout.
- **Reading.**
  - On the 12-02 module, the 12-04 binary is 6/6 clean, as on 12-04. On module 0011 the same binary failed one run
    of two (R2: an SQC-data GPU page fault at 214 s).
  - So the difference that broke the second title since 12-04 is **in the module route**, not in the emulator
    alone: 0010 (the nohole-4 cut), 0011 (`bc5_sh_mem_bases` = the console's apertures for every graphics VMID),
    and with it the emulator's aperture route (fp439 rewrite on 0x1000/0x2000 vs programs unchanged on
    0x7000/0x8000). The cold cache is ruled out (M1 started cold and was clean).
  - **The fence step-backs are not the freeze cause by themselves.** All six clean M runs show them, from
    30-33 s, in the same 30-60 s and 120-150 s bursts. They are harmless as long as a newer write follows. Whether
    a step-back that is the last write before a wait still explains today's freezes stays open; on this module none
    stuck.
  - Caveat: R ran on 0011 with nohole 4 and with the rewrite off; M changes the module, the nohole value and the
    aperture route at once.
- **Next, one difference per arm (proposal).**
  1. 0011 loaded with `bc5_sh_mem_bases=0` (amdgpu's apertures) and nohole 3, binary 9b7135e1 with fp439 on: this
     separates 0011's apertures from 0010's code.
  2. Then nohole 4 on that boot (0010's cut).
  3. Then today's build 32024220 on the winner (mb451 then picks the route by the parameter).

**Arm T, run (2026-12-08 16:24-16:40; the same boot and the same 12-02 module as M, nohole 3; today's shared normal
32024220, `R454_1204=1`: 240 s, windowed, lp439 on the fence, no slot trace). Stopped at the first failure, T3.**

| step | run | result | fence step-backs (fence454.py) |
|---|---|---|---|
| t2-T1 | zs-NW1-162435 | clean, presenting to 238 s of 239 s | 258, first at 16.0 s (one), then from 32.0 s |
| t2-T2 | zs-NW1-162955 | clean, presenting to 240 s of 239 s | 135, from 32.5 s |
| t2-T3 | zs-NW1-163516 | **silent freeze at 33 s** (last fps line 33.6 s); the freeze catcher's snapshot came 39 s after the start | 2, at 31.873 and 31.879 s, then no more changes |
| T4 (normal), T5-T6 (lean) | | not run: stop at the first failure | |

- No GPU line on the boot and no fault record (980 -> 980).
- **The build's route was the 12-04 one.** mb451 printed "bc5_sh_mem_bases (absent) 0x0: amdgpu's apertures, the
  flat-aperture rewrite as BC5_DIRECT_FLAT_APERTURE says", and fp439 printed "reaches every piece: 1".
- Driver counters after T3 (cumulative on the boot): flushes 204812, remainder 1147; holds, native, pending,
  released and skipped 0.
- **T3's freeze is the step-back case, caught in full.**
  - The Render Thread waits at 0x903f014bd for object 0x1200006850 +0x40 to reach r13 = `0x3980060007b`.
  - lp439 on the high dword:
    - 31.873 s: it goes `0x398` -> `0x396` -> `0x397` -> `0x398`, with the low dword at `0xfff0007e`. So the word
      was `0x398fff0007e`, which is above the target.
    - 31.879 s: it goes `0x398` -> `0x396` -> `0x397`. Nothing more changes it.
  - The word stays `0x397fff0007e` in all 10 catcher samples, below the target for good.
  - lp439's last registration: `31.874839 rel -1 dcb 466 0@410 0x1200006890 0xfff0007e`.
  - Two older sequence numbers (0x396, 0x397) were written after a newer one (0x398) had landed. Every value is a
    dcb release's own data, so this is a late re-write of old RELEASE_MEMs, as the fourth title's finding describes.
    Which path re-wrote them is not named: the shared build has no lw454 line; d3 would name it.
- **Reading.**
  - The silent freeze is **not caused by the module**. Today's shared build froze on the 12-02 module, at nohole 3,
    with the 12-04 aperture route, windowed, at 240 s, without the slot trace. The 12-04 build ran 6/6 clean under
    exactly these conditions (arm M).
  - So the emulator changes since kitS9 (kit u1, bake 0453) **raise the chance that an old fence value lands last**.
    Every build shows step-backs, and with the 12-04 build none was last in 8 runs (M1-M6, R1-R2).
  - R2's GPU page fault on module 0011 is a second, separate problem. It happened with the old build there.
  - So the maintainer's builds do **not** work again just by reverting the module: T3 froze.
- **Next (proposal):**
  - name the writer of the late old value: d3's lw454, on this module or any;
  - then bisect the emulator between 9b7135e1 and 32024220: first aa32fc93 (kit u1), then 32024220's units (host
    copy cuts, a6, mb451). The module bisect arms (0011 with `bc5_sh_mem_bases=0` at nohole 3, then nohole 4) stay
    prepared for R2's fault.

## Build d3 and its first run L1 (2026-12-08 16:42-16:50; the same boot, 12-02 module, nohole 3)

**Build d3** = d2 + lw454 (mkd454.py, 18 replacements, unit 0e66d16d): normal 6fb63a66 (lw454 strings 1), lean
b186e8b7.

**t2-L1** (zs-NW1-164451; kind p; `R454_1204=1`; lp439 on the fence plus lw454): **clean**, presenting to 239 s of
238 s. No GPU line, no fault record (980 -> 980). Driver counters cumulative on the boot: flushes 224237, remainder
1154.

**The writers (box/lwjoin454.py, one lp439 file).**

- There are 457 step-backs (fence454.py; 252 in 30-60 s, 144 in 60-90 s, 54 in 90-120 s).
- **439 of 457 are lw454 CPU writes** of exactly the stepped-to value, 0.05-0.2 ms before the poll saw it.
  - All come from site 1, the soft CP replay (the thread name came out empty in the line).
  - The written packet is at dword 159 of a dcb of 1842, 199, 1756, 1495, 1017, 186 or 1766 dwords.
  - lw454 labels every such packet `taken-off-gpu`, meaning the job's marks say the GPU did not run it.
  - Example: 36.697 s, replay 35324, dcb 1766 dwords at 159, writes `0x41dfff0007e` while the word already held
    `0x4210060007d`.
- The other 18 step-backs have no CPU write of the value in the 5 ms before. They are GPU writes or the poll's
  tearing; 1 is at 4.2 s.
- In total there were 1,625 CPU writes of the fence. 1,531 wrote the end marker `0x....fff0007e`, and 685 of them
  wrote a value below the word's current one.
- **The marks are wrong for most of these packets.**
  - 967 of the 1,625 CPU writes wrote a value the poll had already seen earlier, written by the GPU. The median
    lead was 7.5 ms, the maximum 34.7 ms.
  - So the same RELEASE_MEM ran on the GPU, and the soft CP performed it again later because the job's marks call
    it "not run".
  - The other 658 wrote a value the poll had not seen before: the CPU wrote first, or the poll missed the GPU's write.
- lp439's submit-time registrations ("rel", GPU releases seen at submit) have one line for a dword-159 release (dcb
  7285) against about 1,600 CPU writes. These dcbs' release at 159 is not registered as a GPU release at submit,
  which fits the marks saying "not run".
- **This is the fourth title's class on the second title:** a soft-CP replay re-performs RELEASE_MEMs the GPU had
  run, late and with old values.
  - oa451's rule (the CPU writes guest memory only for packets BC5's filter positively took off the GPU) would stop
    all 967 double writes.
  - It would also stop any of the 658 that the GPU ran but the poll missed.
  - What is still open: why these dcbs' dword-159 packet has no mark. It could be in-place pieces (ip448),
    flattened segments (fl439), or marks keyed by an address the replay does not look up. This needs one look at
    such a dcb (capture) or a line in set_gpu_executed.

## Build d4 prepared: rf454, the replay performs only what the filter took off the GPU (2026-12-08, offline)

**The rule** (d/mkf454.py, applied after mkd454.py: unit 0e66d16d -> 8528c1bf; tag rf454; it collides with nothing
in the shared tree, the repo, or exp 0451's scripts).

- The word is `BC5_0454_REPLAY_FILTERED_ONLY=1`, off in code, in normal and lean.
- It changes the unit only; the backend is unchanged. The filter's per-job list of packets it turned into NOPs is
  already in the job's marks:
  - survey() marks 1 every type-3 packet whose filtered copy is still a non-NOP type 3;
  - so "covered by an entry and marked 0" is exactly "the filter took it off the GPU".
  - This holds for the main buffer, fl439's flat segments and every copied or in-place piece (r.nested).
- In the soft CP's execute():
  - **mark 1** (the GPU ran it): as today;
  - **mark 0** (the filter took it off): the CPU performs it, as today;
  - **no entry covers the packet, while the job has marks ("mark missing")**: with the word on, the packet is the
    GPU's. Its memory side is not performed: RELEASE_MEM/EOP data, WRITE_DATA, COPY_DATA, ATOMIC_MEM, WAIT_REG_MEM
    and WAIT_REG_MEM64, MEM_SEMAPHORE, COND_WRITE.
- Interrupts and EOP host events still fire: release_mem and event_write_eop are called with write=false, as for a
  mark 1.
- **Exceptions, unchanged:**
  - a replay with no marks runs whole (no GPU submission, or a failed one: tr448f; `t_replay_failed` is checked too);
  - the target of an INDIRECT_BUFFER the filter took off (mark 0) is the CPU's whole. A thread-local flag across
    indirect_buffer() lets a packet without an entry inside it be performed.
- **Catcher (normal only, compiled out of lean).** It prints the first 64 "mark missing" memory packets, then every
  4096th. Each line names:
  - the op, the offset, the buffer (address, dwords, depth) and the top replay (buffer, dwords, kind, submit);
  - the number of entries;
  - why there is no mark: "an entry of the same length at another address: a copy, the marks are keyed by another
    address", "an entry overlaps the buffer only in part: a piece or segment boundary", or "no entry of this buffer
    at all".
  - It also prints whether the packet was left to the GPU or performed. With the word off, the catcher still
    names the cause.
  - At powers of two it prints a count of packets left to the GPU and of taken-off IBs replayed whole.
- **lw454 (normal only)** now labels each CPU write `ran-on-gpu`, `filter-took-it-off`, `mark-missing`,
  `mark-missing-in-cpu-ib` or `unmarked-replay`.
  - It names the writing thread. The empty name in L1 came from cw107's 12-byte buffer: pthread_getname_np needs
    16 bytes and failed with ERANGE.
- **Checks on the laptop.**
  - Test-applied on the 81e2e825 copy: mkd454 (18) then mkf454 (6) give 8528c1bf.
  - The new helper block passed `clang++ -std=c++20 -Wall -Wextra -fsyntax-only` with stand-in declarations (only
    unused-variable warnings from the stand-in).
  - The whole unit was not compiled; that is build454d's first step on the box.
- **Scripts.**
  - d/build454d.sh applies mkf454.py after mkd454.py, expects 8528c1bf, writes `d/normal.md5` and `d/lean.md5`,
    and counts the `tag rf454` strings.
  - box/run454d.sh gets kind `m` (the private lean, checked against `d/lean.md5`).

**Series F4 (plan; on the 12-02 module, nohole 3, no GPU line on the boot; when the top gives the slot).**

1. **Build** (about 2 min): `systemd-run --user --unit=e454-build --collect bash ~/bc5-work/exp0454/d/build454d.sh`.
   It needs 70 GB free, and the top's rule is 80 for builds.
   - Copy first: `d/mkf454.py`, `d/build454d.sh`, `box/run454d.sh`.
   - Check: "rf454 strings" ≥ 1 in normal and lean, and lw454 strings 1 in normal, 0 in lean.
2. **Runs** (T conditions, `R454_1204=1`: 240 s, windowed; stop at the first failure; unit e454-seqF4):
   - t2-F1..F6, kind p:
     `NOTRACE BC5_0454_REPLAY_FILTERED_ONLY=1 BC5_0439_LABEL_POLL=0x1200006890,0x1200006894 BC5_DIRECT_UMR_ON_TIMEOUT=1 BC5_0439_LABEL_POLL_OUT=<exp0454>/f/lp-t2-F4-<n>.txt`
   - t2-F7..F8, kind m (d4 lean; no lp439 in lean): `NOTRACE BC5_0454_REPLAY_FILTERED_ONLY=1 BC5_DIRECT_UMR_ON_TIMEOUT=1`.
3. **Read for each normal run:**
   - steps.txt;
   - "[bc5] exp 0454 (tag rf454): BC5_0454_REPLAY_FILTERED_ONLY=1";
   - `fence454.py` (step-backs should fall to the GPU-only ones, the 18-of-457 kind);
   - `lwjoin454.py` (CPU writes of the fence should all be `filter-took-it-off` or `unmarked-replay`; none
     `mark-missing`);
   - the catcher's "mark missing" lines (why the dword-159 release has no mark: copy, part, or no entry);
   - the rf454 counts;
   - the freeze catcher;
   - the driver counters.
4. **Afterwards:** the same on module 0011 (nohole 4, `bc5_sh_mem_bases=0x80007000`, the mb451 route), 6 normal +
   2 lean, when the top switches the module.
- **Risk:**
  - A packet the GPU did not run, whose mark is missing only because the marks are keyed wrongly, would now be
    skipped. That would show as a wait that never ends (a freeze, with the catcher naming the copy case) rather than
    a step-back.
  - The catcher line names this before any conclusion.

## Series F4 (ids t2-X1..X8), build d4 (2026-12-08 23:51 to 2026-12-09 00:05; pinned boot 23:50:29 on the 12-02 module, nohole 3 set by the top)

**Build d4.** Unit 8528c1bf. normal e4008d65 (rf454 strings 3, lw454 1), lean eec89f95 (rf454 1, lw454 0).

The series ran as unit e454-seqX with the T conditions (`R454_1204=1`) and `BC5_0454_REPLAY_FILTERED_ONLY=1`.
- The step ids are X, not F, because today's earlier F series already holds raw files under t2-F1.
- The series stopped after X1 on a GPU line. X2-X8 did not run.

| step | run | result |
|---|---|---|
| t2-X1 | zs-NW1-000053 | **presented to its end** (239 s of the 240-s run); **then the exit fault**: SIGTERM at 240 s, `ring gfx_0.0.0 timeout, signaled seq=86598, emitted seq=86600` at 00:05:05, exit 86, fault record 20261209-000503, 2 GPU lines |
| X2-X8 | | not run: a GPU kernel line ends the series on its boot |

- The exit fault happens after the stop. It is the F950 class (the timeout at the exit on the gfx ring), not a
  mid-game failure. The freeze catcher's snapshot at 245 s is the hung exit.
- Driver counters after X1: flushes 18689, remainder 11.
- **rf454 never acted: no "mark missing" case.** The catcher printed no line (0 "mark missing #"). rf454_on() is only
  asked on such a packet, so its switch line was not printed either.
- **The fence writers** (lwjoin454.py):
  - 612 step-backs.
  - 581 of them are the soft CP replay on **bc5-cq0** (the thread is named now) writing dword 159 of dcbs of 199,
    1842 and 186 dwords.
  - **All of these writes are labelled `filter-took-it-off`.** The job's marks cover the packet and say 0, so BC5's
    filter did take that RELEASE_MEM off the GPU image.
  - 1,984 CPU writes of the fence in all: 1,324 from 1842-dword dcbs, 658 from 199-dword, 2 from 186-dword.
  - 31 step-backs had no CPU write.
- **Correction to the L1 reading.** The dword-159 release is not "mark missing". The filter NOP-s it, and yet the
  GPU writes the same value first (L1: 967 of 1,625 CPU writes repeated a value the GPU had written a median 7.5 ms
  earlier).
  - So the filter replaces this packet with a GPU-side write of its own elsewhere, and the replay then also performs
    the original. That is a conversion, not a drop.
  - The rule "the CPU performs only what the filter took off" cannot stop it, because this packet is one of those.
  - The next question is which filter step NOP-s a dcb's RELEASE_MEM to the fence label and still lets the GPU write
    the value: for example a label-write conversion (exp 0055's register_label_writes, shadow labels), or an
    end-of-job EOP. Those packets must be marked as converted (the GPU's), not as taken off.

## X1 read offline, and build d5 prepared: rs454, the replay reads the job's own words (2026-12-09, no box run)

The X1 data were read on the box (reads only, after the top's reboot to module 0011). The sources read are the
shared unit 81e2e825, the d4 unit 8528c1bf and the export backend (direct.cpp 6b43109a, policy.cpp 4090d4b6).

**(1) Which filter step converts the dword-159 release? None was found. The evidence points to command-memory
reuse instead.**
- **At submit, the GPU never has a fence release in these dcbs.** lp439's submit-time registrations ("rel", from the
  job's executed offsets) list the fence's end-marker releases (`0x....fff0007e`) only in other dcbs:
  - at dword 410: dcbs of 4814, 466, 606, 4879 and 5280 dwords;
  - at n-56: 4814@4758, 4879@4823, 5280@5224, 8633@8577.
  - **Dcbs of 1842, 199 or 186 dwords have 0 registrations of any kind.**
  - Yet all 1,984 CPU fence writes come from replays of exactly those dcbs, at dword 159 (1,983 of them the end
    marker).
- **policy::filter has no rule that NOPs such a RELEASE_MEM.** The rules that can NOP a type-3 packet are:
  - the table's drop (0x49 is rewritten, not dropped);
  - drop_draws;
  - graphics-only on a compute ring (0x49 is not in is_graphics_only);
  - a root drop offset;
  - a dropped wait (0x3c/0x93 only);
  - GDS;
  - a register WRITE_DATA;
  - extra_drop;
  - MEC indirect;
  - an unmapped operand (the fence is the GPU's label);
  - reg_catch;
  - truncation.

  The later passes (cs_done, uc439 DST_SEL, INT_SEL, shadow labels, cu tables) run after survey() and keep a
  packet marked 1.
- **survey() marks only packet starts.** So a mark 0 means "not a live packet start in the words the job was built
  from" as well as "NOP-ed". lw454's "filter-took-it-off" was too strong a label: it only says mark 0.
- **This is the fourth title's u72a/u73 finding** (wt0451 RUNS.md, "u72a read offline"): the title reuses its
  command memory.
  - The replay runs after the job's fence (on bc5-cq0) and reads the guest buffer as it is then.
  - If the title has already written its next dcb there, the replay walks the new words under the old job's marks.
  - The CPU then performs the newer dcb's end-marker release, which the GPU had already run. L1 showed this: 967 of
    1,625 CPU writes repeated a value the GPU had written a median 7.5 ms before.
  - It performs it late, after the GPU has written newer sequence numbers: the step-back. A freeze follows when such
    a write is the last one before the Render Thread's wait (T3).
  - The constant dword 159 fits a fixed layout: the old 1842/199/186-dword buffers start 251 dwords after a newer
    dcb whose end-marker release is at its dword 410.
  - This is a hypothesis. d5's catcher proves or refutes it.

**(2) The maintainer's question: what changed between kitS9 and bake 0453?**
- **kitS9 already re-wrote.** Arm M (9b7135e1, 6/6 clean) had 112-558 fence step-backs per run, in the same
  30-60 s and 120-150 s bursts as T (32024220: 258, 135, then T3's freeze). The mechanism is old. What changed is
  how often an old value lands last, which is timing: replay lag against the title's reuse of its command memory.
- **Kit u1's 18 words `BC5_0451_*`, checked against this path:**
  - **`BC5_0451_CHAIN_END` (ce451): ruled out.** Its first occurrence prints a line in the normal build, and X1
    (d4 normal) has none. It never fired on this title.
  - **`BC5_0451_EF_CLAIM` (ec451): candidate.** It completes an EOP flip in the flip-label wait once its marker
    has executed. The markers are written by bc5-cq0 replays (X1: "flip-marker write ... by a dcb of 84 dwords ...
    thread bc5-cq0"). An earlier flip completion lets the title reuse its command buffers sooner.
  - **`BC5_0451_SV_UMTX` (um451): candidate.** `_umtx_op` WAIT/WAKE over SyncOnAddress changes the guest threads'
    wake timing.
  - **The other 15 are guest-library answers, not on the submit/replay path:**
    - AP_AUDIOOUT, AP_CONTENT, AP_KERNEL, AP_NET, AP_NPEA, AP_PAD, AP_SYSMOD;
    - SV_NPCOMMERCE, SV_NPEA, SV_SDKVER, SV_TOOLRANGE, SV_WORKAROUND;
    - APPINFO, TLS_R8, AMM_PRT.

    SV_SDKVER can change the title's own code paths. It is a weak third candidate.
  - **Bake 0453's own changes:** the host copy cuts 1 3 4 7 p2 p5 a6 (no word) and mb451. T3 printed the 12-04
    aperture route, so mb451 is out.
- **A/B without a build** (proposal; shared 32024220 under the T conditions): `BC5_0451_EF_CLAIM=0`, then
  `BC5_0451_SV_UMTX=0`. This only says which change moves the timing. The fix is (3).

**(3) One rule for both titles?** Yes, if it is stated over the words rather than over a list of filter steps.
- oa451 (the CPU performs only what the filter took off the job's GPU image) is right but keyed by offset. The
  reuse defeats it: a packet at a NOP-ed offset may be the title's next command.
- os451 (`BC5_0451_REPLAY_SAME_WORDS`) closes that gap for oa451's allow-listed packets, by a hash per packet.
- The general rule: **the soft CP replays a job from the words it was submitted with.**
  - Whatever step put a packet on the GPU, the job's mark belongs to those same words, so marks, packet boundaries
    and packets agree.
  - On the console the CP reads a command buffer once, before the title may reuse it. The replay is BC5's second
    reader and must not read later memory.
  - It covers this title's case (no allow-list involved) and the fourth title's u72a case, and it composes with
    oa451/os451.

**Build d5 = d4 + rs454** (`d/mkr454.py`, 9 replacements, unit 8528c1bf -> c2f8cc0e; build454d.sh applies it
after mkf454.py). It was dry-applied on the laptop copy of the d4 unit; not compiled.
- **`BC5_0454_REPLAY_SUBMITTED_WORDS=1`** (off in code, on only with "1"; normal and lean):
  - Every marks entry keeps a copy of the guest words it covers, taken when the marks are made, right after the
    job's submission. This covers set_gpu_executed (the IB, chain segments, fl439 segments, pieces, nested
    targets, kept waits) and alias_gpu_executed (a piece's copy carried back).
  - execute() reads each packet from that copy wherever an entry covers it (the first entry, as gpu_packet_done).
  - It reads the guest's words, as before, when there are no marks, after a failed submission, or when a packet
    runs past its entry.
  - Unchanged words replay exactly as today, and the host events fire for the job's own packets.
  - The copies are shared (shared_ptr), so the marks vectors copied per soft entry do not copy the words.
- **Catcher** (normal; the counts also in lean, without the line):
  - "N of M replayed packets differ in the guest's memory from the words their job was submitted with". One line
    for each of the first 16, then at powers of two.
  - Each line gives the entry offset and size, the kind, the job's header against the guest's header now, and the
    mark.
  - lw454's cpu line ends in " words-changed-since-submit" for such a packet.
- **Series plan** (when the top gives the slot): the T conditions, kind p (normal d5) with the word and lw454 on
  the fence.
  - Expected if (1) holds: rs454 lines from about 30 s; no CPU fence write at dword 159 of the 1842/199/186 dcbs;
    fence454 step-backs near 0.
  - If rs454 counts 0 changed packets while the writes stay, (1) is refuted, and the conversion question stands.
  - Lean: kind m with the word.

**The X1 exit timeout (F950 class):**
- It is the known open fault: a gfx ring timeout after the 240-s SIGTERM. The same class appears on kit u1 and
  bake 0453 (CLAUDE.md state of 2026-12-08, exp 0453 RUNS.md).
- d4 changes only the soft CP's packet decisions under its word (rf454 never acted in X1) and lw454's lines. It
  adds nothing at the exit, so it is not shown to have changed the fault.

## Series Y, build d5 with rs454 on (2026-12-09 00:30-00:42; pinned boot 00:29:30 on the 12-02 module, nohole 3)

**Build d5.** Unit c2f8cc0e: normal 8ddf63ec (rs454 strings 2, lw454 1), lean 3dd64fc4 (rs454 1). The series ran
as unit e454-seqY with the T conditions (`R454_1204=1`) and `BC5_0454_REPLAY_SUBMITTED_WORDS=1`; Y1-Y6 also had
lp439 and lw454 on the fence. It stopped at Y1, and Y2-Y8 were skipped.

| step | run | result |
|---|---|---|
| t2-Y1 | zs-NW1-004008 | **mid-run compute ring timeout**: `ring comp_1.1.0 timeout, signaled seq=769, emitted seq=770` (process thread bc5-chainwd) at 00:40:31, about 23 s after the start, hung from about 11 s; ring reset succeeded, "device wedged, but no recovery needed"; exit 86, fault record 20261209-004030, GPU lines 0 -> 4; presenting to 10 s of 11 s; the freeze catcher fired once |
| Y2-Y8 | | not run: the first failure ends the series, and the boot carries GPU lines |

- **The fence** (fence454): 966 changes, 0 steps back. It was last changed at 8.18 s to `0xb20060002c`, a
  mid-frame progress value, and the GPU then stopped. lwjoin454 found 0 CPU fence writes; in X1 the dword-159
  writes begin at about 30 s.
- **rs454:**
  - About 2,048 of 346,156 replayed packets read submitted words that differ from the guest's memory now.
  - Every sampled line (the first 16, then powers of two) is a NOP, header 0xc0081000, mark 0. The header is the
    same and only the payload changed: the title updates data embedded in NOP packets after the submit.
  - One was a cc CONTEXT_CONTROL that the guest has since zeroed.
  - None of these has a memory effect, so the replay's behaviour was the same as without the word.
- **Reading:**
  - Y1 neither proves nor refutes the reuse hypothesis. The run died before the window where the stale fence
    writes start.
  - It is open whether rs454 caused the hang. Its only functional difference was in NOPs; the remaining suspect is
    the cost of copying every marked buffer's words at mark time (346k packets in 18 s). A compute-ring hang of the
    older early class is the other candidate.
  - ip448 (`BC5_0448_IB_INPLACE=1`) runs unchanged pieces on the GPU from guest memory. For those, the GPU itself
    reads the guest's words at execution time; the replay's copy is taken when the marks are made.
- **Next:** the top's reboot. Then either a repeat of Y1, or step 3 (the no-build A/B on 32024220:
  `BC5_0451_EF_CLAIM=0`, `BC5_0451_SV_UMTX=0`), by the top's word.

## Y1b and the control Yc (2026-12-09 00:43-01:03; pinned boot 00:42:28 on the 12-02 module, nohole 3; d5 normal 8ddf63ec)

The top's order: repeat Y1 with the word, then the same binary with the word off. Both runs used the T conditions
and lp439 + lw454 on the fence (unit e454-seqYb).

| step | run | word | result | CPU fence writes | fence step-backs (fence454) |
|---|---|---|---|---|---|
| t2-Yb1 | zs-NW1-005259 | `BC5_0454_REPLAY_SUBMITTED_WORDS=1` | **clean**: presenting to 240 s of 240 s, exit 0 after SIGTERM, no GPU line, no fault record | **0** | **21, none to a lower sequence number** (21 inside one; all GPU writes per lwjoin454) |
| t2-Yc1 | zs-NW1-005820 | off (control) | **silent freeze at 172 s** of 239 s (freeze catcher at 178 s); exit 0 after SIGTERM, no GPU line | 1,991, all at dword 159 of dcbs of 1941 (1,170), 199 (742), 1842 (44) and 186 (29) dwords, all mark 0 | 527, **509 to a lower sequence number**; 507 of them by bc5-cq0 replay writes, 20 with no CPU write |

- **rs454 counts in Yb1:**
  - 262,144 of 30.5 million replayed packets differed from their job's words by the end of the run.
  - Most were NOP payloads (header 0xc0081000, mark 0), but not all. Lines name 0xc0064900 (a RELEASE_MEM,
    mark 1) at dword 286 of a 657-dword dcb, and 0xc0039f00 (mark 1) at dword 93 of an 1842-dword dcb.
  - So the guest rewrites real packets of submitted dcbs before their replay.
- **Yc's freeze:**
  - The fence's last value, `0x484afff0007e` at 171.4 s, was a CPU replay write of dword 159 of a 199-dword dcb.
  - The Render Thread's spin, as ms454 names it, is on another object: 0x12000054d0, label +0x40 =
    0x1200005510, which stays 0 in all 10 samples. That is not the watched fence.
  - So which write left that label at 0 is not shown. lp439 watched only 0x1200006890.
- **Reading:**
  - With rs454 on, the replay performed none of the stale dword-159 fence writes. The other changes it found were
    real rewritten packets, so the reuse hypothesis is **supported**: the stale writes are the title's newer
    commands, read by a late replay from reused memory.
  - The control on the same binary and boot froze with X1's signature back in full.
  - Y1's early compute hang did not repeat with the word on.
  - Two runs: evidence, not a verdict. The series of 6 + 2 stays to be run.
- **Y1's hang (fault record 20261209-004030) against exp 0451's u77a picture** (a never-ending BVH build on
  comp_1.1.0 with the next frame's identical build on another ring): **not shown to be the same class.**
  - Y1's UMR dump was read 10 s after the ring reset (GRBM idle, no active waves), so execute against wait cannot
    be read from it.
  - heads.txt: the one ring with a single job in flight (as comp_1.1.0's 769/770 fits) has acb #1968 of queue 8 at
    its head: 140 dwords, no dispatch, no standing wait; ACQUIRE_MEM, EVENT_WRITE and six RELEASE_MEMs only. It is
    not a build.
  - Ring 0's head #1965 waits on 0x12004b53c8 == 0, written by gfx #1966. The gfx head #1966 waits on
    0x11e09111f8 == 1.
  - Slot words 0x12004b…3c8/…438 with an owner value point to F946's slot-handshake shape. This is a pointer for
    the history check, not a classification.

## The d5 verdict series: Yb1-Yb8 with rs454 on, 8/8 clean (2026-12-09 00:52-01:46, the same boot 00:42:28)

The top's order: the d5 series before step 3. Step 3's first run, Za1, had already started and was let finish.
Yb2-Yb8 ran as unit e454-seqYb2 with the T conditions and `BC5_0454_REPLAY_SUBMITTED_WORDS=1`. Yb2-Yb6 also had
lp439 on the fence 0x1200006890 and on Yc's frozen label 0x1200005510; Yb1 watched only the fence. Yb1 is in the
section above.

| step | run | kind | result | CPU fence writes | fence step-backs (to a lower sequence number) |
|---|---|---|---|---|---|
| t2-Yb1 | zs-NW1-005259 | normal | clean, 240/240 s, exit 0 | 0 | 21 (0) |
| t2-Yb2 | zs-NW1-010840 | normal | clean, 239/239 s, exit 0 | 0 | 29 (0) |
| t2-Yb3 | zs-NW1-011402 | normal | clean, exit 0 | 0 | 22 (0) |
| t2-Yb4 | zs-NW1-011924 | normal | clean, exit 0 | 0 | 39 (0) |
| t2-Yb5 | zs-NW1-012445 | normal | clean, exit 0 | 0 | 38 (0) |
| t2-Yb6 | zs-NW1-013006 | normal | clean, exit 0 | 0 | 14 (0) |
| t2-Yb7 | zs-SW1-013527 | lean | clean, 230/230 s, 36.22 flips/s, exit 0 | (no lp439 in lean) | |
| t2-Yb8 | zs-SW1-014049 | lean | clean, 230/230 s, 33.71 flips/s, exit 0 | | |

- **Health:** no GPU line on the boot, no fault record (1010 -> 1010), no freeze snapshot, and no exit timeout in
  any run.
- **The second label 0x1200005510** (Yb2-Yb6): about 9,200 changes per run, toggling within one value (about
  4,600 "inside one"), 0 to a lower value. It is a flag word, not a sequence.
- **rs454:** up to 262,144 of 53.8 million replayed packets per run differ in the guest's memory from their job's
  words.
- **Without the word**, on the same module and nohole value, for comparison:
  - X1: 612 step-backs, 582 to a lower sequence number, 1,984 CPU fence writes;
  - Yc: froze at 172 s, 509 lower, 1,991 CPU writes;
  - Za1 (shared 32024220, `BC5_0451_EF_CLAIM=0`, clean): 402 step-backs, 357 lower;
  - arm M (kitS9): 112-558;
  - arm T (bake 0453): 135-258, with T3 frozen.
- **Verdict (exp 0454's question, the second title's silent freeze):**
  - The cause is the soft CP's late replay reading command memory that the title has already rewritten. The
    replay performs the newer dcb's fence releases (dword 159) after the GPU has moved on: old sequence numbers
    land last, and the Render Thread waits for good.
  - rs454, which replays each job from the words it was submitted with, removes every such write: 0 in 6 of 6
    normal runs. All 8 runs are clean.
  - The rule is title-free. It is run-time state only: the job's own words, taken when its marks are made.
- **Y1's early compute hang** (fault record 20261209-004030) did not repeat in Yb1-Yb8. It stays one open case,
  with the F946 pointer (slot words 0x12004b…3c8).
  - To catch it in time if it comes back: the hang dump must run at the host's 2-s bound, before the timeout probe.
    In Y1 the umr helper ran after the probe and after the kernel's ring reset, so it saw an idle GPU.
- **Next:** step 3 (shared 32024220: `BC5_0451_EF_CLAIM=0` Za1-Za3, `BC5_0451_SV_UMTX=0` Zb1-Zb3) is running.
  Then rs454 goes to a shared bake by the top's decision. It should be written for both titles together with
  oa451/os451: the fourth title's u72a reuse case is the same mechanism.

## Step 3 stopped unfinished, and the bake proposal for d5 (2026-12-09 01:51 onwards)

**Step 3 (no-build A/B on shared 32024220, T conditions, lp439 on the fence): stopped by the top after Za2,
unfinished.**

| step | run | word | result | fence step-backs (to a lower sequence number) |
|---|---|---|---|---|
| t2-Za1 | zs-NW1-010350 | `BC5_0451_EF_CLAIM=0` | clean, 239/238 s | 402 (357) |
| t2-Za2 | zs-NW1-014649 | `BC5_0451_EF_CLAIM=0` | clean, 240/239 s | 257 (231) |
| Za3, Zb1-Zb3 | | | not run | |

- EF_CLAIM=0 does not remove the stale writes. The question "why more often since 12-04" stays open and matters
  less now that rs454 removes the writes themselves.
- The box was released at 01:51 with no GPU line on boot 00:42:28.

**Bake proposal (on paper; `d/mkb454.py`, dry-applied to the bake-0453 unit: 81e2e825 -> 5c8fcd9c, 12
replacements; not compiled):**
- **rs454, on by default.** `BC5_0454_REPLAY_SUBMITTED_WORDS=0` turns it off (std::getenv, lean too). The code is
  d5's, with the condition rebased to `!t_gpu_done.empty()`, since rf454's mark variable is gone.
  - The catcher line and its counters are compiled out of lean.
- **lw454 in normal only**, as now (no word: it runs only when lp439's `BC5_0439_LABEL_POLL` is set). The thread
  name uses a 16-byte buffer, the label for mark 0 is the plain "mark-0", and " words-changed-since-submit" is
  added.
- **Not carried:** rf454 (it never acted, X1), and d's wt454, ga454 and rp454.
- **Word count:** +1 in both builds (`BC5_0454_REPLAY_SUBMITTED_WORDS`): normal 812 -> 813, lean 617 -> 618,
  assuming the bake's word-list check counts getenv names as for 0453.
- **Acceptance list:** titles 1, 2 and 3, each lean and normal, on both modules (the 12-02 module at nohole 3 and
  module 0011 at its settings): 12 runs at least, each presented to its end with no GPU line.
  - The second title also gets its 6+2 series on module 0011 (below).
  - The fourth title belongs to exp 0451's u78, which carries rs454 under the same word.

**Cost (from the Yb logs; no byte counter in d5, so this is an estimate):**
- Per run, rs454 read up to 53.8 million replayed packets from the copies in about 240 s, about 224,000 packets/s.
- The copies are taken once per marks entry: roughly 260-280 dcbs/s (sc111: 2,561-2,778 per 10 s) plus about
  430 compute jobs/s, and pieces.
- With the dcbs' size-weighted mean of about 11,600 dwords (from lp439's release registrations, biased up) and
  about 1,000 for acbs, the upper estimate is 12.5 + 1.7 = about **14 MB/s copied**.
- At memcpy speed that is about 2-4 ms of CPU per second, under 0.5 % of one core. It adds about 700 shared
  allocations per second.
- **Lean flips/s:** Yb7 36.22 and Yb8 33.71, against bake 0453's last lean check of 33.41.
  - That check was not taken under the same conditions: it was one run of the shared check, not the T conditions'
    windowed 240 s, and on another boot. No lean run of 32024220 under the T conditions exists here (T5-T6 were
    not run).
  - So no cost is visible, but no matched A/B was made either. A counter (bytes copied, ns spent) is proposed for
    the bake's normal build, to replace this estimate.

**Series plan for d5 on module 0011** (the next slot):
- **Box:** module 0011 loaded (it adds `bc5_sh_mem_bases=0x80007000` and the nohole-4 cut), nohole 4 as its
  setting (the top writes it), no GPU line on the boot.
- **Runs:** d5 normal 8ddf63ec with `BC5_0454_REPLAY_SUBMITTED_WORDS=1`, T conditions, lp439 + lw454 on the fence
  and on 0x1200005510: Wb1-Wb6. Then lean 3dd64fc4 with the word: Wb7-Wb8.
  - mb451 picks the console apertures on this module (the fp439 rewrite off); read its line in each run.
  - First failure ends the series; a GPU line goes to the top at once.
- **The open risk is R2's fault:** an SQC-data GPU page fault at 0x0000dfac00000000, ring 24, at 214 s, with
  kitS9 on 0011. If it comes back, bisect one difference per boot:
  1. 0011 loaded with `bc5_sh_mem_bases=0` (amdgpu's apertures), nohole 4. This needs a module load, so the top
     does it.
  2. nohole 3 on 0011 with `bc5_sh_mem_bases=0x80007000`: 0010's cut out of the picture (the top writes nohole).
  3. With the module unchanged, `BC5_DIRECT_FLAT_APERTURE` to force the fp439 rewrite on against mb451's choice:
     the emulator's aperture route alone.
  - Each step is 3 runs of d5 normal with the word; the fault record and devcoredump are read for the faulting
    queue and VMID.

## Series W: d5 with rs454 on module 0011, 8/8 clean (2026-12-09 02:47-03:36; pinned boot 02:42:49)

**Box:** module 0011 (11 rings, `bc5_sh_mem_bases` 0x80007000), nohole 4 (set by the top), no GPU line before.
mb451 printed "the console's apertures, the flat-aperture rewrite is off". The series ran as unit e454-seqW with the
T conditions and `BC5_0454_REPLAY_SUBMITTED_WORDS=1`; Wb1-Wb6 had lp439 + lw454 on the fence and on 0x1200005510.

| step | run | kind | result | CPU fence writes | fence step-backs (to a lower sequence number) | dcb replays / WRITE_DATA on the CPU / RELEASE_MEM on the CPU / COPY_DATA (c109 totals) |
|---|---|---|---|---|---|---|
| t2-Wb1 | zs-NW1-025320 | normal | clean, 240/240 s, exit 0 | 0 | 35 (0) | 558,609 / 2,197,978 / 10,561 / 0 |
| t2-Wb2 | zs-NW1-025845 | normal | clean, 241/241 s, exit 0 | 0 | 32 (0) | 506,576 / 2,327,737 / 13,017 / 0 |
| t2-Wb3 | zs-NW1-030411 | normal | clean, 240/240 s, exit 0 | 0 | 48 (0) | 440,123 / 2,303,511 / 15,827 / 0 |
| t2-Wb4 | zs-NW1-030934 | normal | clean, 240/239 s, exit 0 | 0 | 14 (0) | 430,941 / 2,242,212 / 15,290 / 0 |
| t2-Wb5 | zs-NW1-031502 | normal | clean, exit 0 | 0 | 35 (0) | 467,642 / 2,394,007 / 15,815 / 0 |
| t2-Wb6 | zs-NW1-032022 | normal | clean, exit 0 | 0 | 39 (0) | 451,432 / 2,288,788 / 15,206 / 0 |
| t2-Wb7 | zs-SW1-032544 | lean | clean, 230/230 s, 34.44 flips/s | | | |
| t2-Wb8 | zs-SW1-033105 | lean | clean, 230/230 s, 36.12 flips/s | | | |

- **Health:** no GPU line on the boot, no fault record (1048 -> 1048), no freeze snapshot, no exit timeout.
- **R2's SQC page fault at 0x0000dfac00000000 did not come back** in 8 runs on module 0011 with the console
  apertures. R2 ran kitS9 with nohole 4 and failed one run of two; this is d5.
- **One non-GPU kernel line:** "clocksource: Watchdog remote CPU 3 read timed out" at 03:17:40, during Wb5. Wb5
  was clean.
- **Exp 0451's question** (the fourth title: a per-frame register write, WRITE_DATA with destination high word 0,
  and COPY_DATA replayed on the CPU):
  - From c109's 10-s census in the run's direct.log, the second title's replay performs 2.2-2.4 million dcb
    WRITE_DATA and 10,500-15,800 RELEASE_MEM on the CPU per 240-s run (marks 0), and **0 COPY_DATA** in any kind.
  - The "?" kind adds about 10,000 WRITE_DATA per 10 s.
  - d5 has no split by the destination's high word, so the high-word-0 count is not in these logs. It needs a
    counter: c109_note keyed on `p[3] & 0xffff == 0` for op 0x37. Not built.
- **Verdict on module 0011:**
  - rs454 holds here too: 8/8 clean, 0 CPU fence writes, 0 step-backs to a lower sequence number.
  - With Yb1-Yb8 on the 12-02 module, that is 16/16 on the second title across both modules.
  - The bisect of R2's fault is not needed for now. The words stay ready (RUNS.md, "Series plan for d5 on module
    0011").

## Bake kit 0454 for d5 (2026-12-09, laptop; a candidate, not swapped)

- **Patch.** `backend/kytyplus-patches/0008-bc5-bake0454-rs454.patch` on bake 0453's tree, made by `d/mkb454.py`
  (12 replacements, unit 81e2e825 -> 9038a1ee). `series` lists it. `TREE-DIFF` reads `f266548 6cf244de`, with a
  comment that the shared tree stays 19ebcff4 until the swap.
  - rs454 is on unless `BC5_0454_REPLAY_SUBMITTED_WORDS=0`, in lean too.
  - Normal only: the changed-packet line, the cost line and lw454.
  - Not carried: rf454, wt454, ga454, rp454.
- **The changed-packet line** (normal only) prints:
  - the first 16 changed packets;
  - every power of two;
  - **every changed packet the CPU acts on, up to 4,096 lines.** "Acts on" means mark 0 and a type-3 opcode in exp
    0439 a109's set: 0x3c, 0x93, 0x37, 0x49, 0x40, 0x1e, 0x47.
  - Each line says "the CPU acts on it" or "not acted on by the CPU" and carries the running count.
  - NOP bodies are never read as packets. GPU-run packets have mark 1.
- **The cost line** (normal only; `rs454_copy`) gives job copies, bytes, ns, ns per KiB and t. It prints at powers of
  two from 1024 copies and every 65,536 copies.
- **Kit** `bake454/`:
  - `build454b.sh` copies the shared tree into `~/bc5-work/bake454/cand/tree`. It makes the unit two ways (by `git
    apply` of 0008 and by `mkb454.py`); the two must be the same and read as 9038a1ee, and the tree diff must read
    6cf244de.
  - It then configures `build-normal` and `build-lean` with every cache entry read from the shared build directories'
    CMakeCache.txt, and checks those entries equal after the configure.
  - It builds both, counts words shared -> candidate, and requires exactly
    `+BC5_0454_REPLAY_SUBMITTED_WORDS` in both builds. Lean must hold no rs454 or lw454 catcher string.
  - It writes `cand/pins.inc`. The archive b2fc1766 is unchanged; the build needs 80 GB free.
  - `swap454.sh check|swap` makes the unit from the live unit and compares it (cmp) with the candidate's. It keeps
    `orig/`, `*.before-0454` and `undo-pins.inc`, copies in the unit and the two binaries, reads the pins back, runs the
    shortcut check, and undoes itself on any failure.
  - `undo454.sh [--dry]` restores the old state and reads back 19ebcff4 / 81e2e825 / 32024220 / b0c8428e / b2fc1766.
  - On the box, the kit directory needs `d/mkb454.py` and the 0008 patch beside the scripts.
- **Word counts.** Expected: normal 812 -> 813, lean 617 -> 618 (+`BC5_0454_REPLAY_SUBMITTED_WORDS` each). lw454
  uses lp439's existing word. build454b.sh measures the change with its own count against the shared binaries.
- **Grep of the added lines** of 0008 and the kit for `/home/`, the user name and title ids: 0 hits.
- **Dry runs on a laptop stand-in.**
  - The stand-in was a KytyPlus base snapshot with 0001-0007, which reproduced tree diff 19ebcff4 and unit 81e2e825.
    It had fake shared binaries and caches, a stand-in cmake and a stand-in play-any.sh.
  - `BAKE_STOP_AT_CC=1` stopped at the compiler call with tree 6cf244de and unit 9038a1ee.
  - The full chain with the stand-in cmake ran: build (+1 word in each build; lean has no catcher string), check,
    swap (tree 19ebcff4 -> 6cf244de, shortcut check 4 calls), undo --dry, undo (all pins back).
  - A swap with a failing shortcut check undid itself.
  - The rs454 functions, extracted with stubs, pass `clang++ -fsyntax-only` in normal and lean. A small run replays
    a changed packet from the job's copy.
  - **Not done on the laptop:** the real compile of the unit (box).

### Acceptance plan for the candidate (at the next slot, before any swap)

- Build: `systemd-run --user --unit=e454-bake-build --collect bash ~/bc5-work/exp0454/bake454/build454b.sh`. The
  build needs 80 GB free and must report exactly +1 word in each build.
- Runs: titles 1, 2 and 3, one candidate lean and one candidate normal run each.
  - Order: first on module 0011 (the box's current module, nohole 4), then the same six on the 12-02 module
    (nohole 3, the top sets it). That is 12 runs.
  - The second title needs no new series (16/16 on d5).
  - No extra word. The normal runs keep the changed-packet line on: it is built in.
- **Stop rules.** The first failure ends that title's runs. A GPU line ends runs on that boot: tell the top at once.
  A clean run means it presented to its end.
- **What to watch in titles 1 and 3** (exp 0451 saw shader page faults on the fourth title in its one run with
  value 1):
  - From each normal run's stderr, list every changed-packet line marked "the CPU acts on it", with the opcode
    (job header bits 15:8), the job and guest header, the kind, and the dword. That is the list of changed WRITE_DATA
    (0x37) and other packets the soft CP performed from the job's words instead of guest memory.
  - Lines "not acted on by the CPU" (mark 1, or opcodes outside the set) are counted, not listed.
  - Also: any page fault or fault record, the cost lines (ns per KiB and total ns per 240 s), and lean flips/s
    against bake 0453's checks (58.72 / 33.41 / 28.48).

### HANDOFF finding row, draft (next free number at writing: F962; the top confirms it at the commit)

| F962 | **The second title's silent freezes (the Render Thread waits for good on its PushBuffer fence 0x1200006890) come from the soft CP replaying a job from guest command memory that the title has already rewritten. The fix, rs454, replays each job from a copy of the words it was submitted with (experiment 0454, 2026-12-09).** Mechanism: the soft CP replays a dcb after the job's fence. The title reuses its command memory, so the replay reads a newer dcb's words. Their PushBuffer-fence release (dword 159 of dcbs of 1842/199/186/1941 dwords, mark 0) is then performed late on the CPU, and old sequence numbers land last on the fence. Evidence on the fence (CPU fence writes; step-backs to a lower sequence number): X1 (d4, 12-02 module) 1,984 writes, 582 of 612 step-backs, presented, then the F950 exit timeout; Yc (d5 with the word off, the control) 1,991 writes, 509 of 527, froze at 172 s; Za1/Za2 (shared 32024220 with `BC5_0451_EF_CLAIM=0`) 357 of 402 and 231 of 257, clean; arm M (kitS9) 112-558 step-backs, so the mechanism is older than 12-04. With rs454 on: Yb1-Yb8 (12-02 module) 8/8 clean and Wb1-Wb8 (module 0011) 8/8 clean, 0 CPU fence writes and 0 step-backs to a lower sequence number (step-backs only inside one sequence number: 14-48 per run). Lean 33.71-36.22 flips/s. Cost: one copy per marked job, estimated at about 14 MB/s and 2-4 ms of CPU per second (the cost line measures it). Bake 0454 = series 0008, tree diff 6cf244de, `BC5_0454_REPLAY_SUBMITTED_WORDS` on unless "0" (lean too). Open: Y1's early compute hang (comp_1.1.0, one case, F946 pointer: acb #1968 heads the hung ring, ring 0's #1965 waits on 0x12004b53c8); F950's exit fault, not seen in 16 runs; why the freezes became more frequent after 12-04 (EF_CLAIM=0 keeps the stale writes; SV_UMTX not run); the WRITE_DATA destination-high-word-0 count (exp 0451's question) needs a counter. | experiment 0454 (`experiments/0454-split-completion-queues/RUNS.md`), patch `backend/kytyplus-patches/0008-bc5-bake0454-rs454.patch` | High for the mechanism and the fix on the second title; titles 1, 3 and 4 pending the acceptance |

### Candidate build and the start of the acceptance on module 0011 (2026-12-09 03:51-04:11; pinned boot 03:47:39, nohole 4)

- **Build** with `build454b.sh` on the box. The tree diff read 6cf244de and the unit 9038a1ee, as on the laptop.
  - Candidate: normal c819ca08, lean 0aacc4f4; the archive b2fc1766 is unchanged.
  - Words by the script's own count: normal 833 -> 834 and lean 636 -> 637. The only word gained is
    `BC5_0454_REPLAY_SUBMITTED_WORDS`, so on the usual count normal is 812 -> 813 and lean 617 -> 618.
  - Lean holds no rs454 or lw454 catcher string. 80 GB free after the build.
- **Private launcher path:** `run454e.sh` / `seq454e.sh` are run454d/seq454d plus kinds c (candidate normal) and k
  (candidate lean), with md5s from `cand/pins.inc`.
  - Dry run (`bake454/dry454e.sh`, with the stand-in launcher `play-title-standin.sh`, whose emulator line is an
    echo) for titles 1-3, lean and normal. All six reached the exec line with the pinned candidate binary
    (0aacc4f4 lean, c819ca08 normal), `BC5_RUN_ENV=bc5-run.env` and no other word.
- **Series started 04:11:18** as unit `e454-acc`, steps t1-B1 k, t1-B2 c, t2-B1 k, t2-B2 c, t3-B1 k, t3-B2 c, with
  NOTRACE (no extra word) and a 60-s gap. Results go to `~/bc5-work/exp0454/raw/steps.txt`.
  - The changed-packet list of each normal run: `python3 -I bake454/rs454list.py <run dir>/play.log`.

### Acceptance of the bake 0454 candidate on module 0011: 6/6 clean (2026-12-09 04:11-04:48; boot 03:47:39, nohole 4)

The candidate was normal c819ca08 and lean 0aacc4f4. No extra word was set (`bc5-run.env` only). The runners were
`run454e.sh` / `seq454e.sh`.

| step | run | build | result | lean flips/s (bake 0453's check) | GPU lines / fault records |
|---|---|---|---|---|---|
| t1-B1 | za-SW1-041120 | lean | clean, 190/190 s | 56.74 (58.72) | 0 / 1072 -> 1072 |
| t1-B2 | za-NW1-041603 | normal | clean, 200/200 s | | 0 / unchanged |
| t2-B1 | zs-SW1-042051 | lean | clean, 470/470 s | 38.81 (33.41) | 0 / unchanged |
| t2-B2 | zs-NW1-043013 | normal | clean, 478/479 s | | 0 / unchanged |
| t3-B1 | za-SW1-043936 | lean | clean, 170/170 s | 27.58 (28.48) | 0 / unchanged |
| t3-B2 | za-NW1-044355 | normal | clean, 180/180 s | | 0 / unchanged |

- **No GPU line on the boot.** A broad grep of the kernel log matched only boot lines: the command line, TMZ and
  gpu-watch's start.
- **Changed packets the CPU acts on** (from `bake454/rs454list.py` on the normal runs):
  - **Title 1: 0.** At least 131,072 of 9,104,067 replayed packets were changed. The sampled ones are 0x10 with
    mark 0 (26), 0x28 with mark 1 (1) and 0x55 with mark 1 (2).
  - **Title 3: 0.** At least 2,048 of 8,073,442 were changed. The sampled ones are 0x28 with mark 1 (6) and 0x55 with
    mark 1 (17).
  - So the CPU performed no rewritten WRITE_DATA or other acting packet on titles 1 and 3. This is unlike the
    fourth title's run in exp 0451.
  - **Title 2: 4,970.** All 4,096 listed lines are WRITE_DATA (0x37) in dcbs.
    - 3,926 are dword 131 of the 186-dword dcb; the guest's header there is now 0x00019208, so the memory was
      reused.
    - The others are at dwords 522/553/584 of 657/688-dword dcbs and dwords 553/636 of the 740-dword dcb.
    - 71 changed in the payload only (same header).
    - These are the writes rs454 now takes from the job's own words.
- **Cost line** (normal only):
  - title 1: 5.21 MB/s, 1.66 ms/s, 326 ns/KiB;
  - title 2: 10.27 MB/s, 6.30 ms/s, 628 ns/KiB (2,621,440 copies, 4.86 GB in 472.6 s);
  - title 3: 18.05 MB/s, 5.14 ms/s, 292 ns/KiB.
- **Words:** normal 812 -> 813, lean 617 -> 618 (only `BC5_0454_REPLAY_SUBMITTED_WORDS`).
- **Verdict on module 0011:** 6/6 clean. The 12-02 module half follows after the top switches the module.

### Acceptance on the 12-02 module (2026-12-09 05:29-06:05; boot 05:19:16, nohole 3), and the title 3 lean A/B

| step | run | build | result | lean flips/s (bake 0453's check) |
|---|---|---|---|---|
| t1-C1 | za-SW1-052938 | lean | clean, 190/190 s | 58.68 (58.72) |
| t1-C2 | za-NW1-053424 | normal | clean, 199/199 s | |
| t2-C1 | zs-SW1-053915 | lean | clean, 470/470 s | 38.42 (33.41) |
| t2-C2 | zs-NW1-054837 | normal | clean, 480/480 s | |
| t3-C1 | za-SW1-055758 | lean | clean, 170/170 s | **26.37 (28.48, -7.4 %)** |
| t3-C2 | za-NW1-060216 | normal | clean, 178/179 s | |

- **No GPU line and no fault record** in the six runs.
- An older steps.txt line "t2-C1 | zs-NW1-102716 ... FROZE" comes from an earlier series that used the same id. It
  is not this half.
- **Changed packets the CPU acts on:**
  - title 1: 0 (at least 262,144 of 18.4 M replayed packets changed; samples 0x10 with mark 0);
  - title 3: 0 (at least 4,096 of 35.4 M; samples 0x28 and 0x55 with mark 1);
  - title 2: 3,950 WRITE_DATA (3,845 dcb, 105 "?"), 88 of them payload only.
- **Cost line:**

  | title | MB/s | ms/s | ns/KiB |
  |---|---|---|---|
  | 1 | 6.57 | 1.74 | 271 |
  | 2 | 10.19 | 5.53 | 556 |
  | 3 | 31.65 | 8.79 | 284 |

  Title 3 copies the most: 1,048,576 copies and 5.50 GB in 173.9 s. On module 0011 it was 18.05 MB/s and 5.14 ms/s.
- **The repeat of t3-C1 (more than 2 % under) did not run.** My watcher's ssh dropped and the box stood idle from
  06:05 until the top's order.
- **Title 3 lean A/B, unit e454-ab3b** (shared b0c8428e, candidate, shared, candidate; no extra word):
  - The first attempt was refused: the seq call passed no shared lean path.
  - **t3-D1 (shared lean b0c8428e), run za-SW1-073121:** 31.25 flips/s, presented 170/170 s.
  - At its exit, ring comp_1.2.0 timed out (07:34:32, thread bc5-pl-exit). This is the F950 exit fault on the old
    binary.
  - The reset succeeded. Fault record 20261209-073424; the box rebooted (07:35:43). D2-D4 did not run.

### d6 on paper: the cheap form of rs454 (not built)

- **Aim:** the same word (`BC5_0454_REPLAY_SUBMITTED_WORDS`, on unless "0") and the same results, while copying
  only what the replay needs instead of every marked buffer's words. On title 2, the 3,950 performed-changed
  WRITE_DATA must still come from the copy.
- **Constraint found while writing it:** copying only the performed packets is not enough. The replay walks the
  buffer by packet lengths. If it walks guest memory, a rewritten earlier packet moves the boundaries (the 186-dword
  dcb's dword 131 now holds 0x00019208 as a header), so it would reach the wrong offsets. d6 must therefore walk the
  job's own packet boundaries.
- **What d6 keeps per job, made at set_gpu_executed / alias_gpu_executed from the same words the survey read:**
  - (a) A start table: per packet start, offset and length, 4 bytes each. It replaces the walk over guest memory.
    `done[]` stays as it is.
  - (b) The words of the packets the replay reads, header and body, addressed by offset:
    - the a109 set (0x3c 0x93 0x37 0x49 0x40 0x1e 0x47) when the packet has mark 0;
    - EOP and RELEASE_MEM (0x47, 0x49) also with mark 1, since their events fire either way;
    - INDIRECT_BUFFER (0x3f, 0x33) for the target address;
    - COND_EXEC (0x22).
  - NOP bodies are never copied, and neither are GPU-run packets the replay does not read.
  - (c) One arena per job, a single allocation holding (a) and (b), instead of one vector per buffer.
- **Estimate**, from the C2 runs (12-02 module):
  - Inputs, packets the CPU acts on per second (c109): title 1 37,020/s, title 2 10,076/s, title 3 14,728/s. Packets
    replayed per second (rs454 read counts): 119 k/s, 342 k/s and 203 k/s.
  - Assumptions: about 32 B per copied packet (header plus a 5-8-dword body), and 4 B per start-table entry.

  | title | d6 estimate | now |
  |---|---|---|
  | 1 | about 1.2 + 0.5 = 1.7 MB/s | 6.57 MB/s |
  | 2 | about 0.3 + 1.4 = 1.7 MB/s | 10.19 MB/s |
  | 3 | about 0.5 + 0.8 = 1.3 MB/s | 31.65 MB/s |

  - Allocations fall from one per marked buffer to one per job.
  - The cost is then dominated by the start table, which the survey's own walk could fill at no extra read.
- **Check when built:** the changed-packet lines must give the same performed counts on title 2 (about 4,000 per
  run, all WRITE_DATA) and 0 on titles 1 and 3. Then the title 3 lean A/B against the shared lean and against d5.

### Title 3 lean A/B, the swap and the smoke (2026-12-09 07:36-08:03; boot 07:35:43, the 12-02 module, nohole 3)

- **A/B (unit e454-ab3c)**, the second half of the 2+2 after t3-D1:

  | step | run | build | flips/s |
  |---|---|---|---|
  | t3-E2 | za-SW1-074607 | candidate lean | 27.55 |
  | t3-E3 | za-SW1-075025 | shared lean b0c8428e | 28.51 |
  | t3-E4 | za-SW1-075442 | candidate lean | 27.80 |

  - All three presented 170/170 s, with no GPU line.
  - With t3-D1 (shared, 31.25, then the F950 exit fault, fault record 20261209-073424, on the SHARED build), the
    cost on the third title is about 2.5-3 % (the top's reading). There is none on the first title, and the second
    is not lower. *Corrected 2026-12-09 (afternoon):* that figure was spread, not a cost. Later title-3 leans on
    module 0011: d6 29.68 / 27.66 / 28.27 against the shared lean 28.91 / 27.38 / 28.64 / 29.33. These overlap, so
    no difference shows outside the spread, and none for bake 0454's d5 either.
- **The top's decision:** swap now; d6 removes the cost.
- **Swap at 07:59:06** (`swap454.sh check`, then `swap454.sh swap` with the three paths of bake 0453's shortcut
  check):
  - tree diff 19ebcff4 -> 6cf244de, unit 81e2e825 -> 9038a1ee;
  - normal 32024220 -> c819ca08, lean b0c8428e -> 0aacc4f4;
  - archive b2fc1766 unchanged; shortcut check 6 calls.
  - Read back: the pins, and `*.before-0454` = 32024220 / b0c8428e. `undo454.sh --dry` passes.
- **Smoke t1-S1 (za-SW1-075927):** the shared lean, no extra word, through the runner's derived copy of
  play-title.sh. It presented 190/190 s at 59.86 flips/s, with no GPU line and no new fault record.
- The kind `s` (the shared lean after the swap, md5 NEW_L) was added to run454e.sh for this smoke.
- **Undo:** `bash ~/bc5-work/exp0454/bake454/undo454.sh`.

## d6 kit: rs454's cheap form (2026-12-09, laptop; private build, no swap)

- **Patch** `d6/mkd6.py` on bake 0454's unit 9038a1ee -> 4c991cb5 (6 replacements). The word and its default are
  unchanged.
  - Per marked buffer, ONE allocation (`std::make_shared<uint32_t[]>`), made by the job's own linear walk in
    set_gpu_executed / alias_gpu_executed. It holds:
    - every packet start's offset and header (8 B a packet);
    - the words (header and body) only of the packets whose body the replay reads: the a109 set with mark 0
      (0x3c 0x93 0x37 0x1e 0x40, and 0x47 0x49), plus 0x47/0x49 (events), 0x3f/0x33 (IB) and 0x22 (COND_EXEC) with
      any mark.
  - NOP bodies and all other bodies are read from guest memory, as before rs454.
  - `execute()` decodes every packet by the job's header. `rs454_words(pkt, &hdr)` uses binary search in the start
    table and in the copied list.
  - A position that is not a packet start in the table, or a buffer with no arena, falls back to the guest, as rs454
    falls back today.
  - The changed-packet line and the cost line keep their format (`rs454list.py` reads them). For a packet that is not
    copied, only the header is compared. In the cost line, "bytes" are the arenas' bytes.
- **Stub compile** with clang++ -std=c++20 `-Wall -Wextra -Werror` (stub-only warnings off), normal and lean: OK.
  - A small run, in both builds, of a 4-packet buffer whose guest memory is then reused: PASS.
    - WRITE_DATA (mark 0) and RELEASE_MEM (mark 1) come from the copy with the job's header.
    - The NOP and the SET_SH_REG (mark 1) come from the guest with the job's header.
    - A position that is not a packet start falls back.
- **Dry apply on the stand-in:** tree 6cf244de + mkd6 = unit 4c991cb5. `d6/build6.sh` with `BAKE_STOP_AT_CC=1`
  stopped at the compiler call; with the stand-in cmake it built and checked:
  - words equal to the shared builds';
  - normal has the cost line;
  - lean has no catcher string.
- **Expected bytes/s** (cost line, normal; from the C2 logs, 12-02 module): about 2.1 / 3.0 / 2.1 MB/s for titles
  1 / 2 / 3, against rs454's 6.57 / 10.19 / 31.65.
  - The start table at 8 B a packet: 119 k / 342 k / 203 k packets/s.
  - Plus the copied packets at about 32 B each: 37 k / 10 k / 15 k performed per second, plus events and IBs.
  - One allocation per buffer, as before; no per-buffer vector of the words.

### d6 test plan (at the next "slot"; on whichever module the top gives, nohole read before every run)

1. Copy `d6/` to `~/bc5-work/exp0454/d6/` and run `python3 -I d6/mkrun6.py run454e.sh`. This adds kinds e (d6
   normal) and f (d6 lean).
2. Build with `systemd-run --user --unit=e454-d6-build --collect bash ~/bc5-work/exp0454/d6/build6.sh`. It needs
   80 GB free. The words must equal the shared builds'.
3. Title 2, three normal runs with the fence poll: kind e, words `NOTRACE BC5_0439_LABEL_POLL=0x1200006890,0x1200006894
   BC5_0439_LABEL_POLL_OUT=<exp0454>/f/lp-t2-G<n>.txt`. Pass when:
   - every run is clean;
   - 0 CPU fence writes and 0 step-backs to a lower sequence number (`fence454.py`);
   - the performed-changed WRITE_DATA still come from the copy: the "the CPU acts on it" lines are of the same order
     as d5's (about 4,000 a run);
   - the cost line is under 4 MB/s.
4. Title 2, one lean run (kind f).
5. Title 3 lean A/B, 2+2 alternating, shared lean 0aacc4f4 (kind s) against d6 lean (kind f), no extra word, 60-s
   gaps. Pass when d6 is within 1 % of the shared lean's mean, or above it.
6. Title 1, one lean run (kind f).
- Stop rules as always. The first failure ends that title. A GPU line ends the boot's runs: tell the top at once.
  F950 exit faults on any build are recorded as F950.
- If d6 passes, its bake is series 0009 on tree 6cf244de, through the same build/swap/undo scheme as bake 0454.

## d6 series on module 0011, 2026-12-09 (boots 08:40:18 and 09:02:22), stopped for F950

The series was unit `e454-d6-acc` and then `e454-d6-acc2`. The plan was the title 3 lean A/B first. The series was
stopped by the top after three F950 exit faults. The box then went to exp 0451.

| step | build | flips/s | presented | end |
|---|---|---|---|---|
| t3-G1 | shared lean 0aacc4f4 | 28.91 | 170/170 | clean |
| t3-G2 | d6 lean 3e01c173 | 29.68 | 170/170 | F950 exit fault, record 20261209-090119 |
| t3-G3 | shared lean 0aacc4f4 | 27.38 | 170/170 | F950 exit fault, record 20261209-091554 |

- All three runs presented to the end, so they count as measurements.
- The second pair (G4), title 1, and title 2 (H1-H4) did not run. `e454-d6-acc3` was started after the 09:16:53
  reboot and stopped by me in its CU-manager wait, before any run.
- The A/B is not decided on 2+1.

## F950 on title 3 lean: three records of 2026-12-09 and the kit eo454

### The records

The records are 20261209-073424 (old shared lean b0c8428e, t3-D1), -090119 (d6 lean, t3-G2) and -091554 (bake 0454
lean, t3-G3).

What is the same in all three:
- **The sequence.**
  - comp_1.2.0 times out first. Exactly one job is outstanding on it: signalled/emitted 157786/157787, 20961/20962 and
    9946/9947.
  - gfx_0.0.0 times out 2 s later, with 3 jobs outstanding.
  - Both kernel lines name thread `bc5-pl-exit` as the process's task. That is the VM's last CS submitter.
- **The timing.**
  - The emulator's own fence wait gave up at 182.4-182.5 s ("a submission timed out after 2 s", fault record). Its
    2 s count from the job's queueing, so the job was queued at about 180.4 s.
  - The 180-s stop sends SIGTERM at about 180 s. So the stalled job was queued about 0.4 s after the exit flag.
  - The kernel's 10-s lockup timeout came 10 s after that same job (09:01:17.4 to 09:01:27.4 in -090119).
- **The ring.** The devcoredump's HQD for comp_1.2.0 holds IB_RPTR 0xdd6 in both dumps read: 090129-devcd1 and
  073433-devcd1.

What was and was not torn down when the ring stalled:
- **Torn down:** the gate (`g_pl_exit`). The title's submitting threads park in `pl439_gate` forever. The soft CP's
  CPU-side waits and acts break off at the flag (`why = 4` / `res = 4` at the `g_pl_exit` tests in the replay loop).
  Flip-label waits end.
- **Not torn down:** nothing is unmapped or freed. The memory goes only at `_Exit` after the drain, and the drain never
  ended: the fault record's exit came first, and SIGKILL after it.
- **Still allowed after the flag:**
  - bc5-ring's queued work passes the gate (ex448f, `BC5_0448_EXIT_QUEUED`).
  - An acb placed before the flag passes (pl439e).
  - The drain's own release job: ex448c's WRITE_DATA on `ex113_free_ring()`, ex113's form, on by default
    (`BC5_0439_EXIT_GPU_LADDER`).
- **The head job is not identified.** Lean keeps no heads.txt and logging was off. It is either ex448c's release job
  or an acb let through after the flag. In both cases the exit still submits after its flag.

Frequency:
- Today title 3 lean had 3 exit faults in 8 runs. The builds were the old shared lean, the d6 lean and the bake 0454
  lean.
- On 12-08 there were the same title 3 cases (180-s stop, SIGTERM, then SIGKILL) on kit u1 and on bake 0453.
- Not tied to a module: both 0011 and the 12-02 module.
- Not tied to rs454/d6: the old shared lean faulted too.
- So the cause is older than bake 0453/0454's changes. Title 3's lean runs, ended by SIGTERM in play, are the case
  that meets it most. Nothing in 0453/0454 changed the exit order.

History, from the F950 row:
- kitRx (`EXIT_QUEUED`, `EXIT_REAP`) and kitS9 (`EXIT_QUEUED_DRAIN`) made the exit let more queued work through and
  release ring heads through a GPU job. All three are "keep submitting at the exit" fixes.
- ex113's GPU writes exist because CPU-only label writes were not seen by the GPU's pollers (exp 0439 README,
  priv113; rp107).
- BAKE-0448F.md (line 78) already names the faithful form: "stop submits, wait for the fences, a job still standing
  is a fault record".

### The kit: eo454 (`eo454/mkeo454.py`, word `BC5_0454_EXIT_ORDER`, off unless "1", lean too)

The kit applies to bake 0454's unit, 9038a1ee → 908b2dce. It also applies to d6's unit, 4c991cb5 → 8c967940: the
places differ from d6's, so one private build carries both words.

With the word, at the flag:
1. **Nothing more is submitted.**
   - The gate's two passes after the flag go: ex448f's and pl439e's.
   - The exit thread makes no GPU job: no ex448c WRITE_DATA job.
   - A standing head's wait is still written from the CPU (`pl439_release`, as now).
2. **The drain waits for what is in the kernel.**
   - Jobs are reaped by their kernel fences, then every ring's last job is waited for (`Device::wait_idle`, also
     jobs the record does not hold).
   - It is bounded at the lockup timeout less 1 s from the flag.
   - There is no wait for bc5-ring passes.
3. **Only then `_Exit`.**
   - A job still running at the bound is the kernel's: a GPU line, as any fault.
   - The normal build prints one line, `exp 0454 (tag eo454): exit in order: ... s after the flag; N job(s) ... at the
     bound; rings idle: yes|no`.

Checks done:
- **Stub compile:** clang++ -std=c++20 `-Wall -Wextra -Werror`, normal and lean, on the changed gate and drain with
  stand-in declarations (`mini.cpp`).
- **Stand-in run of the drain:**
  - Word off: as before.
  - Word on, the job done: "0.000 s, rings idle: yes".
  - Word on, a job that never signals: ends at the bound (1.0 s with a 2-s lockup stand-in), "1 job(s) ... rings
    idle: no". Lean ends at the same bound, silent.
- **Build:** `d6/build6.sh` takes `EO=1`. It applies mkd6 then mkeo454, pins unit 8c967940 and allows exactly the
  one new word. It writes the lean "tag eo454" check and the normal line check.
- **Dry apply on the stand-in tree:** diff 6cf244de, unit 9038a1ee. With `BAKE_STOP_AT_CC=1` it reached the
  compiler call at unit 8c967940.

### eo454 test plan (at the next "slot")

1. Build: `EO=1 bash d6/build6.sh` (80 GB free). Kinds e and f then run d6 + eo454; the word is given per run.
2. **Title 3 lean ×8**, kind f with `BC5_0454_EXIT_ORDER=1`, 180-s stop.
   - Pass: 8/8 present to the end and exit with 0 exit faults (no GPU line, no fault record, no SIGKILL).
   - An exit fault ends the title (the rule) and is reported at once.
   - After a fault, one normal run (kind e, same word) gives heads.txt and the eo454 line, which name the job left.
3. **Title 2 normal ×1** with the word (kind e). This is the 12-03 case, where the gate closed between a graphics
   buffer and its compute releasers. Its exit must be clean too, because the CPU release now stands alone.
4. **Title 1 lean ×1** with the word.
5. If it passes, the rest of the d6 plan (G4, titles 1 and 2) runs on the same build with both words.

### eo454 first series (boot 09:28:27, unit e454-d6eo-acc, build normal 2449f554 / lean db755b93), stopped by the top

| step | build | flips/s | presented | end |
|---|---|---|---|---|
| t3-J1 | d6+eo lean, EXIT_ORDER=1 | 27.66 | 170/170 | fault record 20261209-094204, exit 86, no GPU line |
| t3-S1 | shared lean | 28.64 | 170/170 | clean |
| t3-S2 | shared lean | 29.33 | 170/170 | F950 (GPU line, record 20261209-095044) |

- J2-J4 were skipped by the first-failure rule: J1's failure ended the t3-J arm. S1 and S2 are another arm and ran in
  their places. That was not the planned order.

**What J1 shows:**
- The record came at 180.95 s: "a submission timed out after 2 s". So the job was queued at about 178.95 s, 1 s
  before the SIGTERM.
- Our own 2-s fence wait fired 0.95 s after the flag, while eo454's drain was still inside its 9-s bound. The
  process ended with exit 86 before the kernel's 10-s timeout, so there is no GPU line.
- With the word, the gate also stopped the title's work issued before the flag: bc5-ring's queue (ex448f) and the
  placed acbs (pl439e). The job queued before the flag most likely waited on such work, which never went.
- So J1 is eo454's own fault in two places:
  - it stopped issued work, not only new work;
  - our 2-s timer runs ahead of the drain's bound.
- It is not the rp107 case. Nothing was released or left to a CPU write here: the head simply never got its writer.

**The kit on paper, revised** (the faithful order: stop new submits, let everything issued finish, then exit):
1. The flag stops only new title submits. Work the title issued before it still goes: keep ex448f and pl439e, and
   keep ex448h's wait for bc5-ring's passes. Replacements 2 and 4 are dropped.
2. The performers keep working until the drain ends: the completion queues' posts, bc5-ring and the soft CP's CPU
   acts. The drain waits for host work in hand, as ex448c_host_work already does.
3. Nothing is invented at the exit: no ex448c GPU job and no CPU release. A head that has not finished once all
   issued work has gone is a fault record, written by the drain at its bound. The normal build adds heads.txt.
4. One timer: after the flag, the completion thread waits on its job by polling the fence, which does not wedge the
   device, up to the drain's bound (lockup less 1 s from the flag), instead of the 2-s `finish`. That `finish` would
   wedge the device and stop the issued work.

### eo454 version 2 (`eo454/mkeo454.py`, the order above)

Units: bake 0454 9038a1ee → 7485bd51; d6 4c991cb5 → a2c8531b. `EO=1 d6/build6.sh` pins a2c8531b.

The six places:
1. The word, the flag's time and the drain's bound (lockup timeout less 1 s).
2. The flag's time is stored when the drain raises the flag.
3. At the bound with a job of the record still out, the drain writes the fault record (`-ETIMEDOUT`). The normal
   build prints one line before it.
4. Nothing is released with the word: no ex448c GPU job and no CPU write.
5. After the jobs, every ring's last job (`wait_idle`) is waited for within the bound. If it is not idle, the fault
   record follows. The normal build prints one line.
6. In the completion thread, a 2-s fence wait that ran out after the flag polls the kernel fence until the drain's
   bound. If the fence has signalled by then, it is not a fault.

The gate and ex448h are unchanged: issued work still goes.

Checks:
- **Stub compile:** clang++ -std=c++20 `-Wall -Wextra -Werror`, normal and lean, on the drain and the completion
  step with stand-in declarations.
- **Stand-in runs** (2-s lockup stand-in, so a 1-s bound):

| case | result |
|---|---|
| word off | as before |
| word on, job done | "rings idle: yes" |
| word on, job never done | the fault record at 1.0 s (lean the same, silent) |
| completion wait timed out after the flag, fence signalled | not a fault |
| completion wait timed out after the flag, fence never signals | a fault after the bound |
| completion wait timed out, word off | a fault at once, as before |

- **Dry apply on the stand-in tree (6cf244de):** `EO=1 BAKE_STOP_AT_CC=1` reached the compiler call at a2c8531b.
- **Plan change (top, 2026-12-09):**
  - A J-arm failure no longer ends the arm: all 8 run, each failure is collected, and the top reboots after a GPU
    line.
  - After the first J failure, one normal run with the word follows at once, for heads.txt.

### eo454 version 2 on the box (boot 10:03:49, then 10:18:37; build normal 0b88f703 / lean 48cc05ac), and version 3

| step | build | presented | end |
|---|---|---|---|
| t3-Ja1 | d6+eo v2 lean, word | 170/170, 28.27 flips/s | comp_1.1.0, 1.2.0 and 1.3.0 time out together, one job each, last submitter bc5-ring; record 20261209-101732 at 189.0 s (the drain's bound); reboot |
| t3-N1 | d6+eo v2 normal, word, catchers | 179/180 | clean: the drain done 0.018 s after the flag, rings idle, 4 queued submissions passed the gate (ex448f), 3 bc5-ring passes |
| t3-N2 | the same | 179/191 | the same three rings as Ja1, last submitter bc5-ring; the drain's line "3 job(s) of the record still out 9.001 s after the flag"; the fault record was cut off by SIGKILL in its quick probe (`quick-35370.txt` only, no heads.txt); reboot |

What N2 shows:
- **Three jobs, one on each of comp_1.1.0, 1.2.0 and 1.3.0.** bc5-ring submitted them. They started at the flag (the
  kernel's 10-s timeouts at 10:39:38.7, SIGTERM at about 10:39:28.7).
- **They are the passes that version 2 kept:** title work queued in bc5-ring's queue before the flag, submitted
  after it.
- **The gfx ring was idle** (the fences at the probe were equal). So no graphics job behind them wrote their labels.
  Their writers are title work that never came: the title's threads are parked at the gate.
- **Their labels are not named.** The heads were lost to SIGKILL, so version 3 writes them first.
- **Nothing of ours released them,** because version 2 has no release.

The kernel side (checked 2026-12-09):
- **Our patches leave the paths below alone.** The box's driver directory holds only the built modules and the
  patches (`~/bc5-work/driver/7.3.5-ogc3.1.fc45.x86_64-0011/SOURCE` lists 0001, 0003, 0006, 0007, 0008, 0010 and
  0011). `backend/kernel-patches` 0001 and 0003 change amdgpu_ctx.c only at entity init (the ring pin and the ring
  count); 0006-0011 are VM and aperture changes. None touches amdgpu_job.c, the scheduler, or the context's fini.
  So the paths are upstream's at tag v7.3.5-ogc3 of the OpenGamingCollective tree, read there. The fetch gave no
  line numbers, so functions are named; amdgpu_vm.c, gpu_scheduler.h and sched_main.c were not read.
  - `amdgpu_ctx.c`:
    - AMDGPU_CTX_OP_FREE_CTX → `amdgpu_ctx_free` (xa_erase, `amdgpu_ctx_put`). On the last reference,
      `amdgpu_ctx_fini` → `amdgpu_ctx_fini_entity` → `drm_sched_entity_destroy`, which is flush with
      MAX_WAIT_SCHED_ENTITY_Q_EMPTY, then fini.
    - The DRM file's postclose (`amdgpu_driver_postclose_kms` → `amdgpu_ctx_mgr_fini`) goes the same way.
    - Nothing on these paths waits on, cancels or resets a job already on a ring.
  - `sched_entity.c`:
    - `drm_sched_entity_flush` waits only until the entity's own queue is empty (`drm_sched_entity_is_idle`). A job
      on a ring has already left that queue.
    - `drm_sched_entity_kill` / `drm_sched_entity_fini` end only jobs still in the entity's queue (finished with
      -ESRCH). They do so after the last scheduled job's finished fence, so a stuck running job holds them too.
      Jobs in the scheduler's pending list are untouched.
  - `amdgpu_job.c`, `amdgpu_job_timedout`, in order:
    1. soft recovery (`amdgpu_ring_soft_recovery`, which kills waves: a CP in WAIT_REG_MEM has none);
    2. the line "ring %s timeout, signaled seq=..., emitted seq=..." and the process line;
    3. a per-ring reset when supported ("Starting %s ring reset" / "Ring %s reset succeeded", as in our kernel logs);
    4. then an IP soft reset, then a full GPU reset.
  - The 10 s is the kernel argument `amdgpu.lockup_timeout=10000`, not one of our patches.
- **Verdict:** for a job already on a pinned kernel compute ring that sits in a WAIT_REG_MEM nothing will write, no
  call of ours or the kernel's ends it without the timeout line. A context free or an fd close ends only jobs not yet
  on a ring. The only clean end is to make the wait pass: a label write. That is what ex448c's GPU write does, in
  ex113's form.
- **The fault path in version 3:**
  - At the drain's bound, the normal build writes and closes `heads-eo454-<pid>.txt` first (`pl439_heads`, its own
    fopen/fclose), then calls the record.
  - The completion thread's eo454 poll now runs to 1 s past the drain's bound, so its own fault record cannot come
    first. In N2 the completion thread was already in `recover_after_timeout` → `fr412_record_and_exit` next to the
    drain.
  - The box's `run454e.sh` gives 20 s from SIGTERM to SIGKILL in both runner copies (`eo454/mkgrace.py`; old file
    `run454e.sh.before-grace`), against the drain's 9 s.
  - Units now: bake 9038a1ee → 310a879a, d6 4c991cb5 → 942e9dcc. Stub compile and stand-in runs as below. The
    completion poll with a fence that never signals ends at 2.18 s with a 1-s bound.

**Version 3** (`eo454/mkeo454.py`, 7 places; units 9038a1ee → 310a879a, d6 4c991cb5 → 942e9dcc after the fault-path fix above;
`EO=1 d6/build6.sh` pins 942e9dcc):
1. **After the flag nothing more reaches the kernel.** New submits stop, and our host queues' work is dropped: no
   ex448f or pl439e pass, and no wait for bc5-ring passes.
2. **Jobs already on a ring run to their end.** A ring head standing at a wait nothing will write gets tag ex448c's
   GPU label write. That is the existing release, kept.
3. **The drain is bounded** at the lockup timeout less 1 s. At the bound, the normal build first writes
   `heads-eo454-<pid>.txt`, then the fault record.
4. **The completion wait follows the drain's bound after the flag** (as in version 2).
5. **Then `_Exit`.**

Checks:
- **Stub compile:** clang++ `-Wall -Wextra -Werror`, normal and lean.
- **Stand-in runs:**

| case | result |
|---|---|
| gate, word off | the pass is counted |
| gate, word on | dropped (0 counted, in-flight count back to 0) |
| a head released by the GPU job | "1 ring head(s) released", rings idle |
| stuck | the heads file, then the record at the bound |
| completion, fence done / fence stuck | as in version 2 |

- **Dry apply on the stand-in tree:** reached the compiler call at 3e49123f.

### eo454 version 3 on the box (boot 10:54:54, build normal 9169e4bc / lean 0089a8a4): N arm, title 3 normal with the word

| step | run | presented / length | result |
|---|---|---|---|
| t3-Na1 | za-NW1-110526 | 179/180 | clean: "exit in order: 0.002 s after the flag; rings idle: yes", 0 heads released |
| t3-Nb1 | za-NW1-111004 | 178/179 | clean: 0.008 s, 2 heads released (the GPU release works) |
| t3-Nc1 | za-NW1-111440 | 178/194 | gfx_0.0.0 and comp_1.2.0 timeouts at 11:17:51; record 20261209-111756 (heads.txt, acbs.txt); exit 86 |

The top stopped the unit and rebooted (11:18:41).

**Nc1, read offline** (record 20261209-111756, its journal-tail.txt; play.log; kernel-t3-Nc1.log):

- The heads were queued about 10 ms before the flag; ex448c's first release came at t 179.294 s.
  - comp_1.2.0 = our ring 1: acb 5010 dwords, queue 24, at t 179.283 s (rr439 #52203, record #52204, kseq 9540).
    At the fence timeout, rr439 shows 12 open waits. The first unmet one is 0x2000008100 == 0x146f (a frame-counter
    label of the 0x20000080xx block, refs 0x146d-0x146f). Its writer is the next frame's work, which the gate parks.
  - gfx: dcb 1639 dwords at t 179.284 s (rr439 #52204). rr439 shows no unmet top-level wait. heads.txt, written at
    194.7 s after both ring resets, walks it to 0x201350e7e0 >= 0xd (CPU view 0xc) and names the job itself as the
    writer. The ring-1 head in heads.txt is at 0x2013132f40 == 0x1 (CPU view 0x2). Both are CPU views taken after the
    resets, so they are not the hardware positions.
- ex448c issued releases, but none were queued behind a head on a ring. 47 releases (CPU writes) ran in about 35 ms,
  each pass's WRITE_DATA job on ring 7 (`ex113_free_ring`). 24 jobs were submitted (rr439 #52205-#52228, all on ring 7,
  none done 10 s later). The 25th blocked.
  - Why: `BC5_0448_CQ_ONE` is unset (cs448 off), so all fences share one completion queue, behind the stuck heads' own
    fences. Ring 7's 24 host slots (ic448) never came back: "1 submits found ring 7's 24 slots in use".
  - So the drain thread hung in `submit_now`'s ic448 slot wait. It never reached its bound: no eo454 line, no
    heads-eo454 file. The kernel's 10-s timeout came first.
  - The waits released on the CPU after that were never written on the GPU. The walker had also run far ahead of the
    GPU, releasing waits the heads had not reached; an `==` wait written past its value (heads.txt's 0x2 against
    `== 1`) or a `>=` written back is possible. Not proven.
  - The gfx hang is new against v1/v2. The gfx dcb is the newest gfx job, standing either at an inner wait or behind a
    release stepped back.
- A second limit: a 2-s completion wait that runs out calls `finish()`, which sets `wedged_` (direct.cpp:3053). From
  then on `submit_now` refuses everything, releases included. v3's R6 kept the fault from being declared, not the wedge.
- rp107 against unified memory: one DRAM, but the GPU's GL2 is not coherent with CPU stores on our guest mappings
  (MTYPE NC). A WAIT_REG_MEM poll that hits a GL2-resident line reads the stale copy. The "separate GPU-side copy" is
  that GL2 line, not separate memory.
  - Evidence: h12's ladder (CPU writes only, heads not freed), Nc1's CPU-only releases after the 24th, and MTYPE=1
    (CC) removing the stall at 1.8x cost per CP pair.
  - A CPU write the GPU sees therefore needs a UC/CC mapping of the label page (uc439 marks only later mappings) or a
    GPU write. The release stays a GPU WRITE_DATA, but it must not wait on our completion queue.

**Version 4** (`eo454/mkeo454.py`, 12 places; units 9038a1ee → 7fc484b0, d6 4c991cb5 → 19e20e52;
`EO=1 d6/build6.sh` pins 19e20e52):

- The release words go to a pending buffer. `eo454_flush` submits them on a compute ring that has no job of the
  record in flight and a free host slot (`g_ic_ring` below its pool, tried from the last ring down). If no ring has
  room, the drain tries again on the next pass. The drain never blocks, so its bound always comes (heads file, then
  the record).
- One release job at a time. The next walk starts only after that job's kernel fence and 5 ms, so the walker follows
  the head instead of releasing its whole stream from the CPU view.
- A `>=` or `>` release never writes a label below a value this drain already wrote to it.
- No release once the device is wedged; the bound then gives the record.
- Normal build only: the first 64 releases are printed (time after the flag, fn, label, ref, CPU view, value written).

Stub compile (`clang++ -std=c++20 -Wall -Wextra -Werror`, normal and lean), stand-in runs:

| case | result |
|---|---|
| release | ring 7, after its fence: "rings idle: yes" |
| ring 7's slots full | ring 6 |
| no ring with room / device wedged | no submit; the heads file, then the record at the bound |
| stuck, gate, completion (fence done / stuck) | as in version 3 |
| word off | the old path (`ex113_free_ring`) |
| lean | the same, no lines |

- **Dry apply on the stand-in tree:** EO=1 reached the compiler call at 19e20e52.
- **Not covered:** the head whose writer is parked (the frame counter) still needs the release. If the walker's CPU
  view lands on a wait the head has already passed, v4 still writes it once. The 64 printed releases will show it.

### eo454 version 4 on the box (boot 11:31:17, build normal ce310640 / lean 5e47ba9c): Nd1 faulted, the top rebooted

- **t3-Nd1** (za-NW1-114142), 179/194 presented. gfx_0.0.0 and comp_1.2.0 timed out at 11:44:54; record
  20261209-114458. The drain's line came at 9.001 s, with `heads-eo454-14605.txt` written before the resets (10 s).
- **Heads.** The same two jobs by kind and size as Nc1:
  - acb 5010 dwords, queue 24, on our ring 1. rr439's first unmet wait is 0x2000008100 == 0x146f.
  - dcb 1639 dwords on gfx, with no unmet top-level wait.
- **Releases.** 143 in all; 64 printed. All went to ring 7, one every ~6.7 ms (the fence came back, then 5 ms). Labels:
  - the frame counters 0x2000008000/80a0/81c0/8040/8180, each written as CPU view + 1;
  - the per-job flags 0x2013132f40..fe0: first `== 1`, written 1 over a CPU view of 2, then `== 2`, written 2 (40 ms later);
  - the counters 0x20135122c0/e0 (`>=`, 1 up to 0xe);
  - 15 `== 1` waits on 0x201353c018..0x201355c420 whose CPU views were 0x10, 0x10000, 0xdeadbeef and a pointer: the
    walker probably read data as waits, and the release wrote 1 over it.
- **The `==` overrun is shown.** The ring-1 head stands at 0x2013132f40 == 1. Release 17 wrote 1, then release 33 wrote 2
  for the job's later `== 2` wait, before the GPU reached the `== 1`. The value 2 never matches 1. This is the walker
  running ahead of the GPU; Nc1 shows the same state.
- **The gfx dcb.** Its top level has state loads (LOAD_*_REG), COND_EXEC, WRITE_DATA, ACQUIRE_MEM and RELEASE_MEM
  (frame counter 0x146a), and no draw or dispatch. It ends in an INDIRECT_BUFFER to 0x2013164000 (55 dwords). The
  timeout probe counts only the top level. In Nc1 the walker found it standing in a piece at 0x201350e7e0 >= 0xd. So it
  waits inside a chained piece; this is not a draw that does not finish (F813).
- **No hardware position.** The quick dump's CP registers were read after the resets (CP_IB1_OFFSET 0, CP_STAT 0).

### eo454 v1-v4 closed as fixes (the top's decision, 2026-12-09)

| version | what it did | what the box showed |
|---|---|---|
| v1 (89cadfc1) | the gate and our queued work dropped at the flag; no release | J1: an exit fault, a head with no writer |
| v2 (db7ede6a) | passes kept, no release | Ja1, N2: bc5-ring's jobs passed after the flag and stood on waits nothing wrote (comp_1.1/1.2/1.3 reset) |
| v3 (ceb4cf44) | v1 + ex448c's GPU release | Na1, Nb1 clean (Nb1 needed 2 releases); Nc1: gfx + comp_1.2.0. The release jobs sat in the one completion queue behind the heads, ring 7's 24 slots ran out, the drain blocked in submit_now, the wedge came at the 2-s wait |
| v4 (327b0f57) | v3 + the release off the completion queue, paced per fence, no `>=` step-back | Nd1: gfx + comp_1.2.0 again. The heads file was written before the resets; the `==` overrun is shown (below), and 15 data words were written as labels |

Why a release walker cannot work:
- It reads the CPU view, which is blind to the GPU's position (GL2) and to the job's own writes.
- The heads' own `==` loops (write 1, wait 1, write 2, wait 2 on one label) get a value past the ref, and an `==`
  wait then never passes.
- It reads data as waits and writes 1 over them; the current shared exit (ex448c) does this too.
- The hardware position is not readable before the reset without root.

Not taken: the kernel's ring reset as the queues' end (the rule on runs after a GPU line).

### eo454f (`eo454/mkeo454f.py`, word `BC5_0454_EXIT_AT_FLIP`, off unless "1", lean too; 3 places)

The exit drain asks for the flag. The gate closes when the title's next flip call (`VideoOutSubmitEopFlip`) returns,
or at 1 s if no flip comes. Nothing of v1-v4 comes with it: the old exit path is otherwise unchanged.
- **Units:** 9038a1ee → 2e2983c4, d6 4c991cb5 → 17157180. `EO=f d6/build6.sh` pins 17157180; `EO=0` is pure d6
  (4c991cb5).
- **Stub compile** (normal and lean, `-Werror`), stand-ins:

  | case | result |
  |---|---|
  | flip after 30 ms | the flag at the flip (0.051 s; Windows timer) |
  | no flip | the flag at the 1-s bound |
  | word off | the flag at once |
  | lean | no lines |

- **Dry apply:** EO=f, EO=0 and EO=1 each reached the compiler call at their pin.

**What makes a frame whole here (records Nc1, Nd1).**
- Title 3's frame is submitted in this order: acbs q0, q49, q50, q48, q16, q24, the frame's gfx dcb (166 chained
  pieces), acb q40, then the flip.
- The q24 acb's waits on 0x2000008000 / 0x2000008100 / 0x20000081e0 are written by that same dcb: the frame counter
  0x146a at its top level, piece 10 for 0x8100, piece 91 for 0x81e0. Its other waits are met by earlier frames.
- So the compute does not run a frame ahead of the gfx, and the frame closes at the flip. In both faults the flag
  came about 10 ms after the dcb, before q40 and the flip.
- Untested: whether the dcb's chained pieces wait on q40 (the pieces' writers are not in the record), and whether the
  flip's own GPU work goes through the gate (if it is parked, only the display misses one flip).

### d6 acceptance, pure d6 (EO=0, unit 4c991cb5; normal 5a6ba8dd, lean 3e01c173), boot 12:11:13

Before the build: the closed eo454 v1-v4 d6 binaries and build directories were removed to reach the 80-GB floor
(logged in `d6/build6.log` on the box).

- **t2-Pa1** (zs-NW1-122420), normal with the fence poll. It presented 478 of its 480 s (keys at 70 s; MangoHud
  32.43 flips/s over 197.6 s). From 464 s the fps counter read 1: the freeze snapshot judged it a pause, which ended
  by 490 s. Then came the exit fault: comp_1.1.0 + gfx at 12:32:32, record 20261209-123233, exit 86. The top
  rebooted (12:33:38).
  - **Fence** (fence454 / lwjoin454): 44 step-backs, 0 to a lower sequence number, 0 CPU writes of the fence; all
    44 are GPU writes inside one value. Series W on d5: 14-48, 0, 0.
  - **Changed packets:** 262,144 of 11,185,386 replayed packets differ from guest memory and are replayed from the
    job's words.
  - **Cost by 448.1 s:** 2,949,120 job copies, 2.44 GB, 4.20 s of copying, so 5.44 MB/s, 9.37 ms/s and
    1,763 ns/KiB. d5: 10.19 MB/s, 5.53 ms/s. d6 copies about half the bytes but spends about 70 % more time per
    second: the selective copy costs more per KiB than it saves.
  - **The exit is not title 3's pair.**
    - The record was written at 485.7 s by the 2-s completion timeout. The two jobs were submitted at about 483.6 s,
      3.6 s after the SIGTERM at 480 s, by thread bc5-ring (as the kernel names it).
    - acb 9002 dwords, guest queue 0, our ring 0 (comp_1.1.0): a 64-bit WAIT_REG_MEM `== 0` on 0x12004b37c8 (CPU
      view 0x9076d6d8c). The writer is not in flight: not yet submitted, held on the host, or a CPU write.
    - gfx dcb of 156 dwords, with no wait and no dispatch.
    - The drain printed none of its exit lines, and ex448c released 0 heads.
- **Correction to Pa1's "pause".** The fps counter fell from 37 (360-420 s average) to 13-15 by 449 s, then read 2-3
  and 1 from 456 s. From 458 s its lines came 5-7 s apart.
  - Earlier 480-s title-2 runs with the same route held to the stop: A1 (zs-NW1-100522) 22-29 fps through 472 s,
    and B2 (zs-NW1-043013) 23-37 fps through 478 s, after one dip at 402-407 s that recovered.
  - So this is new in Pa1: a near-freeze about 20 s before the stop, not the route's end state.
  - Pa1 is not a clean d6 measurement. Its exit jobs (bc5-ring, 3.6 s after SIGTERM) may belong to that stall.
  - The fence and cost numbers above are its own and stand as recorded.

**Verdict on d6 (the top, 2026-12-09): closed, not for the next bake.**
- It copies about half of d5's bytes (5.44 against 10.19 MB/s on title 2), but spends about 70 % more CPU time per
  second (9.37 against 5.53 ms/s; 1,763 ns/KiB), with more code.
- Title 3 shows no fps difference: d6 29.68 / 27.66 / 28.27 against the shared lean 28.91 / 27.38 / 28.64 / 29.33.
- So it is neither simpler nor cheaper. d5 stays as baked.
- d6's kit (`d6/`) stays in the tree as a closed arm. The rest of the acceptance (Pb1, Pc1, Q1) is cancelled. The d6
  builds on the box are deleted at the next slot.

## t2-Pa1 was an in-game save load (the maintainer's word, 2026-12-09; offline read)

The maintainer loaded a save with the pad at about 450 s of t2-Pa1 and the game did not go on. A bug caught with his
input is still data; only the measurements are void. **Pa1's fps and cost numbers are void for d6.** Its fence result
stands: 44 step-backs, 0 to a lower number, 0 CPU writes.

Timeline (play-pkg.log, record `20261209-123233`, freeze snapshot at 470 s):

- The flip rate is 15/s to 455 s. After that it is 2, 14 and 3 a second, then one flip in each of 5.6, 7.3, 2.4 and
  3.8 s, up to 478 s. vo439 counts 12,696 flips at about 440 s, 12,783 at 452 s and 12,787 at the end.
- The dcbs per 10 s drop from 2,937 to 1,873 and then to 63. The last 10 s set loading-screen-sized targets: 2048x1152,
  512x512, 256x256 and others.
- APR reads ran on. AMPR_FILTER hits went from 1,088 at 200 s to 2,112 at 463 s. At 470 s bc5-apr-q3 and q5 and
  bc5-ring were in D, in `folio_wait_bit_common` (page I/O), and game-main was running.
- **GTT reached 13,134 of 13,312 MiB at 450 s.** At 460 s it was 11,105 MiB: the old level was freed.
- Swap rose from 712 to 1,030 MiB and PSI full rose to 4.4 %. One sync+hints took 6.7 s (between 452 and 466 s).
- So the title was still loading, slowly, at the memory wall. It was not stuck: reads continued and no thread waited
  on a label. SIGTERM came at 480 s.
- The two jobs of the fault are the exit's own, queued after the flag at about 483.6 s.
  - The acb waits `== 0` on 0x12004b37c8, a 64-bit word that holds a pointer-like 0x9076d6d8c. It is not the fence
    class of 0x1200006890 / 0x1200005510 (32-bit counters).
  - No CPU write to it is recorded (cw107, lw454), and no job in flight writes it.
  - It is F399's class: waits on 0x12004b4fc8, 0x12004b5038 and 0x12004b5438, and an acb of about 9,100 dwords in
    the BVH build. One of F399's three freezes came about 62 s after "loading his save again".
- d6's copy is not involved: it changed nothing on that word, and the fence shows no CPU writes.

History: an in-game save load on title 2 appears only in F399 (2026-10-26, RT on, an older build). No other HANDOFF
row and no RUNS entry has a second load from in-game. The scripted route always loads from the title menu.

Reproduction kit `reload454/` (laptop; not run):

- `zs454r.sh` is `zs114t-pinned.sh` plus `ZS_RELOAD_AT`. Once the keys are in, from that time and only after the
  newest 3 s of MangoHud frames run at 20 flips/s or more (exp 0382's gate after a load), it appends
  `reload454.keys` once. It takes a private shot every 2 s for 60 s and adds "reload keys at" to the summary line.
- `bash -n` passes. 19 lines are added against md5 5384ebbc. Unset, the word leaves the runner as before.
- The pause menu's path to its load entry is not known yet. The keys file sends `options` only, and its comment holds
  the rest to fill in.

Steps (shared d5 builds; `ZS_SECS=480 ZS_RELOAD_AT=300`, slot 4; the LESSONS R66 stand-in dry run first):

1. R0 on the shared normal finds the route: options only, then the shots go to the maintainer, who confirms the menu
   path.
2. R1 and R2 run on the shared normal with the full keys.
3. Read for each run:
   - the flip rate after the keys;
   - the time to the next second of 20 flips/s or more (a load "never completes" if it is not back by 120 s);
   - the memory lines (gtt, swap, PSI), APR hits and D-state threads.
4. If R1 or R2 reproduces, run 1 on `*.before-0454`, to tell d5 from an older bug.

## ib454: a guard for an IB target below one page (2026-12-09, laptop; for the shared builds, not built)

exp 0451's u91 run had a host crash at 240.9 s: an access violation reading 0x340.
- I symbolised it myself. The base 0x55abbe4e6000 was fitted to the SoftCp symbols, and addr2line was run on
  d/priv451u91/normal.
- The fault is in SoftCp::execute, at 0451's unit line 3693: its rn451 check reads `buf[i]` (`mov (%r14,%r8,4)`).
- That execute was entered from indirect_buffer:3607, and frames 5-12 alternate execute and indirect_buffer.
- So execute was given an IB target where buf + 4*i = 0x340, which is below one page.

The soft CP reads an IB target as a host pointer. Linux maps nothing below vm.mmap_min_addr (65536 on the box), so
such a target can only fault.
- Bake 0454 follows the IB target of the job's copied words. Its only checks are address 0 and size 0.
- Before 0454 the same checks applied to the guest's live words.
- So a copy whose link was written after the submit (0451's u79 finding) is followed stale. A stale target below
  0x10000 crashes the host.
- 0451's own rs454_link_ok did not stop it. lw448_gpu_mapped returns true when g_dev or the sorted mappings are
  null; that is unconfirmed.

Kit `ib454/`:
- `mkib454.py` on the bake 0454 unit (9038a1ee → b6c3f6a6):
  - R1: indirect_buffer does not follow a target below 0x10000, as it does not follow 0. Normal builds count it
    and print it.
  - R2: in the IB case, a copy whose target is below the floor gives way to the guest's packet. That packet is the
    fail-soft path; R1 still applies to it.
- `stub_ib454.cpp`: 6 cases, PASS on normal and lean.
- Not covered: a stale target that is high but unmapped.

## c8: the shared candidate for four titles (2026-12-09, laptop; kit `c8/`, not run)

The maintainer's deadline is one shared build for all four titles by about 16:15. The coordinator chose route B: c8 is exp 0451's own build, priv451u92. Its fixes become settings for every title, with no title words.

- **Base check:**
  - priv453-final (0451's base) equals the shared tree except the unit (`diff -rq` on the box).
  - The shared unit 9038a1ee adds only bake 0454's patch 0008: rs454, the lw454 catcher and the cost line.
  - 0451 carries rs454 as mkrs451h. Its mode 1 is 0454's rule, but it is off unless `BC5_0454_REPLAY_SUBMITTED_WORDS=1` is set, so c8.words sets it.
  - ib454 and ib454b are ported there as mkib451h.py.
- **`c8.words`:** 45 words. These are u92's fix words, without its catchers, its OFF words and its route/address words, plus `BC5_0448_CQ_ONE=0` and `KYTY_BC5_MANGOHUD=0`.
  - `BC5_DIRECT_FLAT_APERTURE=0` is not taken: mb451 already turns the rewrite off on the ten-ring module.
  - Normal-only words: AMM_FAIL, AMM_SUBMIT, COPY_WAIT, LABEL_MONO.
  - The classification is by name; the 0451 agent confirms it.
- **Runner `run454e-c8.sh`:**
  - Kind z is c8 normal and kind w is c8 lean; both run the pins made by `pin8.sh`.
  - c8.words go to every title.
  - MangoHud is kept out of the runner copies (`Z_NO_MH`). Lean fps comes from the direct display's frame log (`KYTY_BC5_WL_FRAME_LOG`).
  - The R66 stand-in run waits for a slot, because the runners take BOX-LOCK.
- **`swap8.sh` / `undo8.sh`:**
  - The shared binaries become the c8 pins. `bc5-run.env` gets one block with the 45 words; both shortcuts read that file through play-switch.sh, the bc5play session, play-any.sh and play-title.sh.
  - Old copies are kept as `*.before-c8`, with their md5s and pins.
  - No shortcut file is edited.
  - The scripts refuse while an emulator runs or the lock is held.
  - Stand-in test on the laptop: check, swap, a forced failure with its automatic undo, and undo all passed.
- **Known debt:** after the swap, the shared tree, TREE-DIFF and the shared archive no longer match the shared binaries. The c8 binaries are built from the 0451 tree, with its own backend archive and exp 0452's presenter.
- **Untested risk:** the direct display (`COPY_OFF_GFX=1`) under the shortcuts' gamescope session.
- **Note:** local commit cc41e421 carries a home path in `c8/left-out.txt`; 3e9a9f17 removes it. The branch is never pushed, and publishing is squash plus scrub only, so the history is left as it is.

## c8 → c12: acceptance series and the swap (2026-12-09 14:07-16:05, box boots 14:07:52 and 14:41:04)

The candidate moved from c8 (u94) through c9, c10 and c11 to c12, all exp 0451 builds. Each step fixed what the previous run showed. Lean runs, direct display (`COPY_OFF_GFX=1`) unless named; fps from the direct display's frame log (`KYTY_BC5_WL_FRAME_LOG`), not MangoHud, unless named.

- **R66 stand-in.** The A/B runner copy launched a stand-in binary through za. The stand-in saw c8.words (47 BC5_0451 words), CQ_ONE=0, MANGOHUD=0, BC5_LEAN=1 and the frame-log path.
- **c8 (u94).** Title 1 stopped presenting after about 60 frames (fb451: buffer 1's done-time clear never came; xq451 dropped an owed marker). Title 3 was clean at 15.46.
- **Bisect on title 1.** CLEAR_AT_FLIP=0 alone made it present again (29.67 fps). Adding COPY_OFF_GFX=0 with MangoHud on gave 59.43, so the half rate came from the direct display.
- **c9 (+ OWED_TAKE, DONE_BOUND).** With COPY_OFF_GFX=0 + CLEAR_AT_FLIP=0, title 4 hung at 87 s (compute rings timed out, gfx ring reset failed, box rebooted; record faults/20261209-144019). With the direct display and CLEAR_AT_FLIP=2, title 1 presented to the end at 29.44 (vblank step 2).
- **c10 (+ COPY_DONE_FLIP).** Title 1 still stepped 2 vblanks (29.57). Title 4 was clean over 300 s at about 18.7 (presenter count).
- **c11 (+ COMMIT_NOW).** Title 1 ran 58.57 with step 1; without COPY_DONE_FLIP it ran 58.71.
- **c11f (CLEAR_AT_FLIP=0).** Title 3 rose to 25.92, but title 4 aborted at about 95 s: exit 65, the title's own watchdog at eboot+0x8bd3a40, the same site as 0451's u72a/u73a/u78b. Owed markers were dropped just before. =0 is out until that is understood.
- **Old presenting path on title 3.** c11 with COPY_OFF_GFX=0 + CLEAR_AT_FLIP=0 and MangoHud on gave 22.66 (MangoHud's average 25.6). So title 3's gap is not the display path.

| Title | c11 (53 words) | c12 = c11 + FLIP_POST_AHEAD (54 words) |
|---|---|---|
| 1, 190 s | clean, 58.09, step 1 for 10,683 of 10,737 | clean, 52.21; step 2 for 1,249 of 9,688 (13 %) |
| 2, route 470 s | clean, 24.22 (c12 build loading the CPU: a floor) | after the swap, shared lean: presents 469 s, 14.76, MangoHud ON (see open items) |
| 3, 170 s | clean, 20.25; lock-step pairs | clean, 35.00; step 1 for 4,088, 2 for 1,204 |
| 4, 300 s | clean, about 24.4 (presenter count, whole run) | clean, 21.22 after 30 s (frame log) |

No run in this table had a GPU line. Title 4 runs went through exp 0451's run451u63.sh under its lock, with MangoHud off and the route word.

- **Swap (the coordinator's word, candidate c12).** `swap8.sh swap` at 15:56:32: normal c819ca08 → 7e3dd3a9, lean 0aacc4f4 → 6c04438d, settings 64263beb → 318e660e, archive b2fc1766 unchanged. The shortcut dry check passed for 6 calls (title 1 image, title 3 dir, title 4 package; lean and normal). Old files are kept as `*.before-c8`; undo is `bash ~/bc5-work/exp0454/c8/undo8.sh`. No shortcut file was edited.
- **Title 2 after the swap.** The shared lean ran through runner kind l, with settings from bc5-run.env and no words override. The log shows CLEAR_AT_FLIP=2, COPY_OFF_GFX=1 and COMMIT_NOW=1 from the settings file. The run presented for 469 s.

**Open items**
- **Title 1 on c12:** 52.21 against 58.09 on c11, because 13 % of frames skip a vblank with posts ahead. This is a named open cost.
- **Title 3 fps proof:** the 35.00 counts presents. The title-side flip count is missing, so it is not proven that no frame is presented twice.
- **MangoHud on the direct display:** the swapped settings no longer force MangoHud off. Title 2 on the shared lean ran 14.53 fps after 100 s with MangoHud on, and 25.33 with only MangoHud off (run words, bc5-run.env unchanged; run zs-SW1-160627, 292 s presented, GPU lines 0). So the drop is MangoHud on the direct display (the known flicker/stall bug), not c12. Whether bc5-run.env or the shortcuts turn MangoHud off is the coordinator's call.
- **Gamescope session:** the direct display is untested inside the shortcuts' gamescope session. The start is prepared (`c8/shortcut-t1-cmd.sh` via `~/.config/bc5/play-cmd.sh`) but not run, because it logs out the maintainer's desktop.
- **Source mismatch:** the shared tree, TREE-DIFF and the shared archive no longer match the shared binaries, which are built from the 0451 tree (priv451c12).
- **Allocator defect:** RC_ONE_HOOK and RC_FREE_STALE stay on but are latently unsafe: sharer jobs hold no reference to the freed copy.
- **F950:** the exit fault class is still open.
- **482-s hang:** u94's pure GPU hang on an `==` wait is not reproduced or explained in this series.
- **Screenshots:** spectacle captures the direct display as a 1-3 KB image (probably blank), so the maintainer's screenshots need another method.
- **Runner defects:**
  - run451u63.sh passes a words file's comment lines as `--setenv`; the title-4 words files here are comment-free.
  - The za runner names run directories by HH:MM:SS only, so they can collide.
- **MangoHud off in the shared settings (16:15, the coordinator's call).** `KYTY_BC5_MANGOHUD=0` and `MANGOHUD=0` were added at the end of the c8 block in bc5-run.env, after one comment line; the block now holds 56 words.
  - Settings md5 318e660e → f0fa3c24; a dated copy was kept first.
  - play-title.sh's settings loop resolves both words to 0 for lean and normal, and no launcher sets MangoHud after it. The swap's dry path (BC5_DRY play-any.sh) never reads the settings file, so it cannot show this.
  - `undo8.sh --dry` still passes, and its restore removes these words with the block.
  - No shortcut file was edited.

## After the swap: undo, the shortcut session, c13 and c14 in the session (2026-12-09 16:12-17:38)

- **Undo.** The coordinator undid the c12 swap at 16:24:57: the shared builds are again the morning's (c819ca08 / 0aacc4f4, settings 64263beb). The trigger was the maintainer's own title-4 starts from the lean shortcut: one ended after about 6 s at the desktop, one ended after about 1 min, and one froze the box 2 s after start with no GPU line (journal ends 16:19:53).
- **Session finding.** The lean shortcut's gamescope session (3.17.0, --expose-wayland, 1920x1080@60) offers no wl_subcompositor. On c12, "presenter not created (Subsurface needs wl_subcompositor): the Vulkan presenter stays", while COPY_OFF_GFX=1 stayed on. That combination was never tested, and is the likely root of his failures.
- **How the session runs were made.** play-switch.sh lean, with bc5-play-session's one-shot `~/.config/bc5/play-cmd.sh` set to `sess/sess-cmd.sh`. It uses only the launchers' own overrides (BC5_EMU, BC5_RUN_ENV, BC5_LOGS, BC5_PLAY_LOG, the frame log; title 2 also BC5_PKG_SCRIPT with a private working folder and save copy plus route keys at 70 s). None of his launchers, settings or shortcuts were edited.
- **Package mount.** The pkg-play mount stays behind after a SIGTERM end. The next package start then fails at once ("invalid file … pkg-play/sce_sys/param.json", exit 65), which happened to title 2's first c13 start. The runners clear it with `fusermount3 -uz`; the shortcut chain does not. Whether it also stays after a normal in-game exit is untested, because that needs the maintainer's input.
- **His 16:18:36 session.** Normal start; gamescope's last line was an invalid 0x0 window geometry, which my sessions log too. The 16:12:43 start was a tty session (in-desktop lean takeover), not the shortcut session.

All session runs had GPU lines 0, gamescope came back to Plasma, and fps is from the frame log.

| Title | c13 in session (own toplevel; destination 1280x720) | c14 in session (+ DEST_FOLLOW=2, WL_EXIT=1; "own fullscreen toplevel at the buffer's size (SDL's window 1280x720)") |
|---|---|---|
| 1 | 120 s: 49.65; step 1 for 4,321, 2 for 808; gamescope core dump at the end (exit 134) | 90 s: 59.55; step 1 for 4,245 of 4,256; exit fault after the SIGTERM (APR read failed, host SIGSEGV at address 0); gamescope exit 0 |
| 2 (route + 200 s) | 300 s: 28.71 after 150 s | 300 s: 17.69 after 150 s; steps 1/2/4 mixed |
| 3 | 120 s: 18.20 | 120 s: 51.89, which needs the title-side flip count before it is believed |
| 4 (NAS) | 180 s: 29.83, step 2 (locked 30) | 180 s: 30.00, step 2 |

- **No tl451x line.** WL_EXIT's "tl451x" unmap line did not appear in any c14 run, because the runs ended by SIGTERM.
- **Test shortcut kit, prepared and not placed.** `c14/t4play454.sh` and `c14/Czwarty tytul (test c14).desktop`, with the pinned c14 lean (e231b1da) and its settings copy (38467135). It replaces the current fourth-title test shortcut (old one to the trash folder) only on the coordinator's word.

## Title 4 in the session on normal builds: c14, c14k, c15, c15pm, c16 (2026-12-09 18:23-19:47)

All runs: the fourth title from its NAS package through the lean shortcut's gamescope session (play-switch.sh lean +
the one-shot `play-cmd.sh` → `sess/sess-cmd.sh`), the c14 settings copy (`c14/bc5-run.env`) plus the words below, the
route keys of exp 0451, the frame log, limit 400 s. Runners `sess/t4norm.sh`, `sess/t4k.sh`, `sess/t4c15.sh`,
`sess/t4c15pm.sh`, `sess/t4c16.sh` (each a copy of the one before, by tag and build). Screenshots with
`gamescopectl screenshot` to the private shots folder (never in git). gamescope selected 640x480@60Hz from c14k on
(the CRTC was at 640x480 after a reboot with the monitor's EDID unread). The emulator is watched by pid
(`pgrep -o "^kyty_emulator"`; the pinned binary's name is not `kyty_emulator` exactly).

| Run (start) | Build | Added words | Rows by clock (60 / 150 / 250 / 300 / 350 s) | End |
|---|---|---|---|---|
| pm-c14t4norm (18:23:31) | c14 normal 8dff9ebd | PIECE_MARK=1 | — | stopped by me at 57 s (1,352 rows, GPU lines 0): the 0451 agent's list came, which leaves PIECE_MARK out as a behaviour word; not a defect of the word |
| c14t4norm (18:25:09) | c14 normal 8dff9ebd | STALL_CATCH, LABEL_WRITES, LABEL_COUNT, WL_COPY_LOG | — (box down; read by the 0451 agent) | ran the full 400 s; the box went down at the exit (F950 class, gfx, thread bc5-pl-exit) |
| c14t4k (18:51:42) | c14k normal eec4cf57 | + AMM_WAITLOG, EXIT_DUMP; BC5_MOUNT_STATS=10 | 1,574 / 2,460 / 2,672 / 2,882 / 3,092 | ring comp_1.3.1 timeout at 383 s (signaled 1346, emitted 1348), reset succeeded, 32 GPU lines; exit 86 (GPU fault record at 389.7 s); box stayed up |
| c15t4 (19:13:42) | c15 normal 4a77011e | + AMM_PRIO, WL_POOL_GROW | not read (box down) | box went down during the run; the coordinator restored it |
| c15pm (19:23:24) | c15 normal 4a77011e | c15t4's − WL_POOL_GROW + PIECE_MARK | 1,574 / 3,553 / — | GPU line at 225 s (the coordinator's read); box went down |
| c16t4 (19:44:08) | c16 normal 9cc79e3c | c15t4's − WL_POOL_GROW, + XRING_LOG, DUMP_READ | 1,574 / 2,895 / — | ring comp_1.3.1 timeout at 165 s (signaled 393, emitted 395), reset, 28 GPU lines; exit 86 at 174.4 s; box stayed up |

- **Pace.** c14k: about 9.8 fps from 60 to 150 s, then 2-4 fps. c16: about 14.7 fps from 60 to 150 s. The frame log's
  rows arrive in batches, so a "no new row for 8 s" trigger fires on loads; shots are by clock since c14k.
- **Stall dumps (sw451).** c14k: from about 312 s, dcb jobs #9583 and #9589 stand 8 s at an equal-wait on
  0x1055c00200 whose counter is already past its reference (PASSED: the CP went by the equal value); the first dump
  (#9517) has no standing wait. c16: at about 145 s acb job #5675 (ring 3, queue 40) stands at a wait on
  0x1004278d20 for 0xb79 with the value 0xb78 and no queued APR/AMM buffer that writes it; at about 156 s dcb job
  #5783 at the same passed equal-wait on 0x1055c00200 as c14k. Records under `~/bc5-data/captures/faults/`
  (stall-20261209-185654/-185700, -194633/-194644, faults 20261209-185813 and -194706).
- **vo439 (c14k).** Flip calls 3,533, completed 3,533, presented 0 (the title-side count).
- **ed451.** No exit dump in c14k or c16: both ended at a GPU line before the exit gate.
- **Mount (c14k, the 0451 agent's read at 40 s).** 1,238 MiB served; most from the disk cache, 32 MiB decoded from
  the package. The 0451 agent's later read (aw451c) puts the APR queue-1 backlog on file reads; see the next section.
- **Screenshot step.** `gamescopectl screenshot` returns before the PNG is written; the fixed 2-s wait reported
  "nothing" for files that did appear later (c14k t250, c15t4 t150). `t4c16.sh` waits up to 20 s for the file and a
  stable size; all c16 shots were taken. Sizes and brightness: c14k t60 5.3 MB / 101, t150 1.9 MB / 226, t300
  5.2 MB / 8.9, t350 10.7 MB / 66, at the GPU line 10.5 MB / 93; c16 t60 6.7 MB / 123, t150 6.8 MB / 10.2, at the GPU
  line 6.6 MB / 12.1 (3840x2160 each).

## Package reads of the fourth title: where the 4x comes from (read-only analysis, 2026-12-09 19:50-20:10)

Sources: the mount logs `sess/{c14t4k,c15t4,c15pm,c16t4}-mount.log` (`BC5_MOUNT_STATS=10`), the aw451 lines of
c14t4k and c16t4, `/proc/mounts`, the package's size, and `tools/bc5-mount/src` (`fuse.rs`, `cache.rs`,
`pkg/inner.rs`, `pkg/diskcache.rs`).

| Run | Length | Served | Decoded (new blocks) | From the disk cache | Disk-cache bytes per served byte |
|---|---|---|---|---|---|
| c14t4k | 390 s | 11,854 MiB | 41,668 blocks, 10,416 MiB | 186,505 blocks, 46,618 MiB | 3.9 |
| c15t4 | 320 s | 12,786 MiB | 21,227 blocks, 5,306 MiB | 239,429 blocks, 59,849 MiB | 4.7 |
| c15pm | 220 s | 5,910 MiB | 19,964 blocks, 4,990 MiB | 79,000 blocks, 19,743 MiB | 3.3 |
| c16t4 | 180 s | 4,100 MiB | 5,859 blocks, 1,464 MiB | 56,686 blocks, 14,164 MiB | 3.5 |

- **Source.** All four runs read the package from the NAS (`/var/mnt/nas-bc5`, NFS 4.2, rsize 1 MiB). The package
  is 212.3 GB (198 GiB). The on-disk block cache is on the NVMe at its limit: 24,136 MiB for this image, 33,582 MiB
  for all images ("from the drive's free space"; 64 GB free, so it cannot grow). It holds about 12 % of the
  package, and stored (uncompressed) blocks are kept too.
- **Request size.** aw451's 10-s summaries give 1,755-16,937 package reads per window at 71-112 KiB on average;
  a writer buffer's reads were 473 reads for 30.23 MiB (64 KiB each), and the 0451 agent saw 253-254 reads per
  buffer. The title reads in 64 KiB units, up to about 16 MiB per APR buffer. File offsets are not logged, so
  whether a buffer's reads are one sequential run is not proven.
- **The 4x.** Blocks are 256 KiB decoded. Every block fetch that misses the mount's RAM cache reads the whole
  block (`DiskCache::get` reads `len` bytes and checks one CRC over them). c14t4k fetched one 256-KiB block from
  disk per 65 KiB served (11,854 MiB / 186,505 blocks): almost every request misses the RAM cache, whose size is
  32 MiB (128 blocks, 16 shards, `CACHE_MIB` in `pkg/inner.rs`), shared with the 2-MiB decode-ahead of up to 8
  workers. Whether the misses come from LRU churn under parallel streams or from non-sequential offsets is not
  separable from these counters (no hit or in-order counter exists).
- **Decode rate.** New blocks were decoded at about 25-50 MiB/s after the first minute (c14t4k: +362, +338, +327,
  +359, +528 MiB per 10 s from 60 to 110 s). Each decode is a synchronous NFS pread of one compressed block (about
  100-200 KiB) by one of the 8 read workers, then a Kraken decode on the CPU, with 16 threads shared with the title.
  At 8 in flight, 25-50 MiB/s means about 40-80 ms per block: round-trip and NAS latency, not decode speed.
  Not measured here; a read benchmark waits until the c17 build on the box is done.
- **The console (records).** `docs/console-vs-host.md` §1 and §5: 5.5 GB/s raw from the SSD, decompression in
  hardware, data in memory within a frame or two. Here: 30 MiB/s served on average over c14t4k (peak 129 MiB/s in
  one 10-s window), 2-11 ms per 64 KiB read on average, up to 1 s. That is about 40-180x below the console's raw
  rate, and the latency is 2-3 orders above.
- **Proposed fix (a mount change, private build through `BC5_MOUNT_BIN`; the shared bc5-mount and the shortcuts
  untouched).** (a) Read only the requested range of a decoded block from the disk cache (CRC per 64-KiB part
  instead of per block): the 4x goes to about 1x and the page cache stops filling with 46 GiB of block reads.
  (b) A RAM cache word `BC5_MOUNT_RAM_CACHE_MIB` (default 32) to test 256 MiB. (c) Coalesce adjacent compressed
  blocks into one NFS read and let decodes use more workers than the CPU-bound default, since they wait on the
  network. (d) Counters in the stats line: RAM hits, in-order share, request sizes. All universal (no title word).

## The private bc5-mount 454: NAS ceiling and replays (2026-12-09 19:57-20:27)

- **Code** (commits a1f87c76, d7aededb; tests 83/83 on the box, `cargo fmt` clean; clippy is not installed in
  the box toolchain, so it did not run). Every word defaults to today's behaviour:
  - `BC5_MOUNT_RANGED=1`: a block on the disk cache is read only over the 4-KiB parts a request covers, each
    checked against its CRC-32 in a side file `<key>.c64` (record: the block's CRC-32 as in the map, then one per
    part). The `.data`/`.map`/`.use` files keep their format, so the shared mount reads what this one writes and
    never opens the side file. A part that fails its check, or a missing record, falls back to the whole-block
    read, which checks the block CRC as before.
  - `BC5_MOUNT_RAM_CACHE_MIB` (32, at most 256). MemAvailable at c16's fault was 4.32 GiB (its fault record's
    meminfo).
  - `BC5_MOUNT_COALESCE_KIB` (0): a decode-ahead read brings the blocks stored right after it, up to this many
    stored KiB, in one read. The first build also did this on demand reads, and on random 64-KiB reads it
    decoded 6,458 MiB for 124 MiB served (25,797 blocks in 1,939 reads); it is now limited to decode-ahead.
  - `BC5_MOUNT_WORKERS` (unchanged default, at most 32).
  - With `BC5_MOUNT_STATS`, a second line `stats2`: memory hit/wait/miss, in order/not, ranged disk reads,
    coalesced reads, request sizes and a latency histogram.
- **Binary:** `~/bc5-work/exp0454/mount454/bc5-mount-454`, md5 8a3fc107. It is used only through `BC5_MOUNT_BIN`;
  the shared mount (31d9bbfa) is unchanged.
- **NAS ceiling** (`mount454/nasraw454.py`, client cache dropped first): sequential 1 GiB 109.8 MiB/s (1-MiB reads
  p50 8.97 ms); 200 random 1-MiB reads 23.8 MiB/s (p50 37 ms, p99 188 ms).
- **Replays** (`mount454/replay454.py` through `bench454.sh`; private cache directory with a 768-MiB limit, a new
  mount for each run, the page cache of the cache file and of the package dropped first). seq = 16 buffers of 253
  reads of 64 KiB in order from seeded offsets; rand = 2,000 reads of 64 KiB at seeded offsets; 8 threads. New =
  RANGED=1, RAM 256, COALESCE 1024, WORKERS 16.

| Run | Old (shared) | New (454) |
|---|---|---|
| seq seed 1, cold | 167.0 MiB/s, p99 10.4 ms; decoded 262 MiB | 149.7 MiB/s, p99 38.0 ms; decoded 299 MiB |
| seq seed 1, warm | 699 MiB/s, p99 3.6 ms; disk 1.03 per served byte | 702 MiB/s, p99 3.3 ms; disk 1.01 per served byte |
| rand seed 3, cold | 35.8 MiB/s, p50 6.2 ms, p99 275 ms; decoded 506 MiB | 25.7 MiB/s, p50 6.1 ms, p99 230 ms; decoded 507 MiB |
| rand seed 3, warm | 84.2 MiB/s, p50 5.69 ms, p99 12.1 ms; disk 4.08 per served byte | 603.5 MiB/s, p50 0.61 ms, p99 1.06 ms; disk 1.03 per served byte |

- **Reading.** The title's 4x is the random pattern: the old mount reads 4.08 bytes from the disk cache per byte
  served when the 64-KiB reads are out of order, and the new mount's ranged reads take that to 1.03, with p50
  5.69 → 0.61 ms and 7x the throughput. Read in order, both are about 1x (the 32-MiB memory cache serves the rest of
  each block). Cold, both are bound by the NAS: for random reads every 64-KiB request decodes a whole 256-KiB block
  (506 MiB for 124 MiB), and the NAS gives 24-36 MiB/s for scattered reads. Coalescing does not help there and is
  only on for decode-ahead now. The NAS's own cache (ARC) is not under our control, so cold pairs are not
  order-free: an earlier pair on seed 1 gave old 108 and new 180 MiB/s with old first, and on seed 2 new 116 and old
  191 with new first.
- **What the fix can and cannot do.** Ranged reads remove the 4x read amplification on the disk cache (the warm
  part of a run: c14k read 46.6 GiB from it). They do not change the cold part: the package is 198 GiB, the disk
  cache holds about 12 % of it, and new blocks come from the NAS at 25-50 MiB/s. A title run with
  `BC5_MOUNT_BIN` pointing at it is the next step, on the coordinator's word.

## Title 4 in the session: c17, c17cq, c18r, c18n, c18m (2026-12-09 20:01-20:45)

Runner as before (`sess/t4c17.sh`, `t4c17cq.sh`, `t4c18r.sh`, `t4c18n.sh`, `t4c18m.sh`), 400 s limit, shots by clock,
gamescope at 640x480@60Hz. Words: c16t4's + `BC5_0451_FENCE_FILE` (the coordinator's root-side fence copier) for
c17t4; + `BC5_0451_CQ_BLOCKED=1` for c17cq; + `BC5_0451_CQ_HEADS=1` for both c18 arms, with
`BC5_0451_POST_RUNNER=1` in c18r only. c18m = c18n's words through the private mount (below).

| Run (start) | Build | Rows 60 / 150 / 250 / 300 / 350 / 400 s | End |
|---|---|---|---|
| c17t4 (20:01:58) | c17 normal 9fdfe02e | 1,574 / 2,898 | GPU line at 164 s: comp_1.1.0 (918/920) and comp_1.0.1 (700/702) timeouts, 32 lines; exit 86 at 167.9 s; box up |
| c17cq (20:11:06) | c17 normal 9fdfe02e | 1,574 / 2,683 / 3,108 / 3,529 / 3,739 / 3,949 | full 400 s, GPU lines 0; ed451 gate seen, no dump (nothing in flight 3 s on) |
| c18r (20:29:38) | c18 normal 180ad7d8 | 1,574 / 2,462 / 3,316 (the coordinator's read) | at 297 s comp_1.0.1, comp_1.2.0 and gfx_0.0.0 timeouts, gfx reset failed, reboot; 10 ic448 lines; longest sw451 4.2 s |
| c18n (20:36:44) | c18 normal 180ad7d8 | 1,574 | GPU line at 140 s: comp_1.2.0 (613/615), reset succeeded, 28 lines; exit 86 at 144.9 s; 2 ic448 lines; longest sw451 4.4 s; fence file stale (copier gone with the reboot) |
| c18m (20:41:26) | c18 normal 180ad7d8, private mount | 1,574 / 3,119 (the coordinator's read) | GPU line at 157 s: comp_1.2.0, comp_1.2.1, comp_1.1.1 timeouts; reboot |

- sw451 in c17cq: dcb #8741 (8.9 s) and #11992 (8.3 s) with no standing wait; #13326 4.0 s at the passed equal-wait
  on 0x1055c00260. c17t4: last dump dcb #8322, 4.1 s, no standing wait.
- Shots (3840x2160): c17t4 t60 5.1 MB / 94, t150 11.8 / 108, GPU line 11.1 / 100; c17cq t60 5.5 / 110, t150 9.8 / 15,
  t250 10.7 / 76, t300 12.6 / 63, t350 9.7 / 36; c18n t60 3.8 / 63, GPU line 12.8 / 42.

### c18m: the title through the private mount, against c16t4, c17cq and c18n

c18m's play-cmd exported `BC5_MOUNT_BIN=…/mount454/bc5-mount-454` (8a3fc107), `BC5_MOUNT_RANGED=1`,
`BC5_MOUNT_RAM_CACHE_MIB=256`, `BC5_MOUNT_COALESCE_KIB=1024`, `BC5_MOUNT_WORKERS=16`, `BC5_MOUNT_STATS=10`. Read with
`mount454/cmp454.py` (mount stats by the mount's clock, aw451 summaries by the emulator's).

| 60-150 s | c16t4 (to 140 s) | c17cq | c18n | c18m |
|---|---|---|---|---|
| Disk-cache bytes per served byte (0-60 s) | 2.89 | 2.94 | 2.83 | 1.82 |
| Disk-cache bytes per served byte | 4.07 | 4.56 | 4.89 | 2.18 |
| Served MiB | 1,773 | 4,039 | 2,717 | 2,963 |
| Decoded from the NAS, MiB/s | 14.6 | 19.2 | 14.4 | 25.3 |
| Package reads (aw451): count, avg ms, KiB each | 32,730, 6.6, 78 | 44,149, 6.7, 98 | 47,996, 5.2, 77 | 32,426, 9.1, 83 |
| AMM/APR buffer waits of 100 ms or more, s in all | 74.8 | 87.2 | 65.7 | 72.2 |

- c18m's stats2 at 60-150 s: memory hit/wait/miss 23,446 / 1,667 / 25,545; in order 31 % (51 % in 0-60 s);
  requests up to 4 / 16 / 64 / 128 KiB 5,226 / 12,961 / 10,635 / 19,587; latency under 1 / 4 / 16 / 64 / 256 / 1024 ms
  and above 16,561 / 7,982 / 19,831 / 3,782 / 234 / 18 / 1. The title's reads are mostly out of order and of mixed
  size, not 64 KiB in order.
- Not 1.0 per served byte: the cache's blocks written by the shared mount have no side-file record yet, so the first
  read of each is a whole-block read that writes its record (380 MiB of ranged reads in the run against 25,545
  misses). A second run would read them ranged.
- Faster decoding (25.3 against 14-19 MiB/s) and fewer disk bytes did not shorten the AMM/APR waits or prevent the
  GPU line at 157 s. Frames per 10 s on the frame clock: 30 fps until 70-80 s (c16, c18n), 80 s (c17cq) and 90 s
  (c18m), then 2-14 fps, stopping around 120-140 s in c16, c18n and c18m.
- MemAvailable: no MemAvailable line in these play logs; c16's fault record had 4.32 GiB.
- **The shared cache afterwards.** The map against the copy taken before c18m (`mount454/map-before-c18m`): 113,288
  entries unchanged, 10,971 added, 11,148 dropped (its LRU at the limit), 0 changed. 400 sampled blocks written during
  c18m pass the CRC check the shared mount makes (`DiskCache::get`: whole block, CRC-32 in the map). The side file
  `dbeeb443738dbfbc.c64` takes 56 MB on disk (576 MB apparent, sparse); the shared mount never opens it. A
  read-through with the shared mount itself was not done (box lock held by the 0451 agent).

## c19: pc451 post counts on all four titles (2026-12-09 20:50-21:10)

- **Shared-mount read-through** (20:53, before c19t4). The shared bc5-mount over the shared cache read 125 MiB at random
  and 253 MiB in order (88 MiB from the cache). It logged no errors, only its LRU drop lines. All 10,971 entries c18m
  wrote are unchanged afterwards: none was zeroed by a failed CRC.
- **Runs.** c19 normal 392fb0ad, c18n's words + `BC5_0451_POST_COUNT=1`, shared mount. Titles 1-3 ran through
  `sess/tnc19.sh`, which uses c14's four-title paths and settings (MangoHud off), stops 120 s after the first frame-log
  row, and sends title 2's route keys at 70 s. `sess/pc454.py` gives the summary: graphics-class posts per gfx job
  over the seconds with at least 10 gfx jobs.

| Run | End | Posts per gfx job: median (p10 / p90 / max) | Posts per second (median) | Top origins |
|---|---|---|---|---|
| c19t4 (20:56:03) | GPU line at 139 s: comp_1.1.1 (434/436), exit 86 at 144.2 s; box up | 0.0 (0.0 / 20.2 / 210.8), bursts of 7-26 at 67-75 s | 94 | hib 31 %, dcb 31 %, ring-pass 22 % |
| c19t1 (21:00:50) | 120 s after the first frame (27 s), exit 0, GPU lines 0 | 3.0 (3.0 / 3.1 / 3.6) | 660 | dcb 54 %, ring-pass 18 %, hib 18 % |
| c19t2 (21:04:13) | 120 s after the first frame (23 s), exit 0, GPU lines 0 | 16.1 (9.6 / 16.1 / 16.1) | 5,060 | dcb 69 %, ring-pass 16 %, hib 10 % |
| c19t3 (21:07:13) | 120 s after the first frame (11 s), exit 0, GPU lines 0 | 3.0 (3.0 / 3.0 / 9.0) | 300 | ring-pass 45 %, hib 19 %, dcb 18 % |

- Titles 1-3 hold a steady per-job count. Title 4 has none most seconds and then bursts, before its hang.
- The 60-s shots of titles 2 and 3 are black (mean 0.0).

## s1215: titles 1-3 on the shared lean build after the driver fixes (2026-12-15 08:57-09:43)

The first series after the pause. Build: the shared lean build (md5 0aacc4f4), the shortcut's environment
(`bc5-run.env`, none of the experiment words), the lean session path, runner `tnc24r.sh` through the queue
`s1215.sh`. One run per title, stopped 420 s after the first frame (no frame log in the shared build: the first
frame is taken at 12 s). New before every run, the pre-flight ordered on 2026-12-14: no amdgpu/drm kernel line at
warning level or above on the boot, the monitor's EDID read, first mode 1920x1080.

| run | driver module | pre-flight | result | shots (overlay fps) |
|---|---|---|---|---|
| s1215t1a (08:57) | af23fee9 (0012, 0013) | pass | 420 s, GPU lines 0, gamescope exit 0 | 5 of 5 with a picture |
| s1215t2a | af23fee9 | FAIL: 1 driver warning | not started | |
| s1215t1b (09:17) | 09ca0303 (0007 corrected) | pass | 420 s, GPU lines 0, gamescope exit 139 at the stop | 60 s black (mean 1.1), then the title screen, 60 fps |
| s1215t2b (09:26) | 09ca0303 | pass | 420 s, GPU lines 0, route keys done 11 | 150 s black (loading), the fight from 240 s, 24 fps |
| s1215t3b (09:35) | 09ca0303 | pass | 420 s, GPU lines 0, gamescope exit 134 at the stop | in the world from 60 s, 25 fps |

- The warning that stopped the first queue: "workqueue: work func amdgpu_vm_bc5_flush_work enqueued on deprecated
  workqueue", logged once per boot at the first flush, on every boot since at least 2026-12-07 (113 of them). It
  came from our patch 0007 (`system_unbound_wq`); the patch now uses `system_dfl_wq`. Module 09ca0303 is built
  from the corrected series; the whole boot of the second queue has no amdgpu/drm line at warning level or above.
- Title 1 has no route: it stays on its title screen, so this run shows presentation, not play.
- The fps values are the overlay's numbers on single shots, not a measurement (no MangoHud log in this build).
- gamescope dumped core at the timed stop of titles 1 and 3 ("double free detected in tcache 2", after the
  runner ends the launcher). The emulator was already gone and no GPU line followed. Not examined.
- Disk: 66 GB free during the series (51 GB before the cleanup of that morning).

## s1215 e: the game presents at the monitor's resolution (2026-12-15 10:02-10:52)

The maintainer saw "Resolution 1280x720" on the overlay of a Full HD monitor. Two causes, both removed:

1. The play session started gamescope with no `-w/-h`, so gamescope gave the game a 1280x720 display and scaled it to
   the 1920x1080 output. The session script now reads the first (preferred) mode of the connected connector at every
   start and passes it as `-W -H -w -h` (kit copy: `experiments/0448-relevance-audit/kit/play448/bc5-play-session`).
2. The emulator's screen size was a fixed 1280x720. With emulator patch 0008 a start with no `--screen-width` and
   `--screen-height` takes the host display's current mode (1280x720 only when the display cannot be asked).

| Run | Build (lean) | Change | Shot size | Result |
| --- | --- | --- | --- | --- |
| s1215t2c | 0aacc4f4 | session only | 1280x720 | 420 s, GPU lines 0: the session alone is not enough |
| s1215t2d | 0aacc4f4 | session + `--screen-width 1920 --screen-height 1080` | 1920x1080 | 420 s, GPU lines 0, route keys 11 |
| s1215t1e | fe616b9e | session + patch 0008 | 1920x1080 | 420 s, GPU lines 0 |
| s1215t2e | fe616b9e | session + patch 0008 | 1920x1080 | 420 s, GPU lines 0, route keys 11, in the fight |
| s1215t3e | fe616b9e | session + patch 0008 | 1920x1080 | 420 s, GPU lines 0, in the world |

- Pre-flight before every run: no amdgpu or drm kernel line at warning level or above, EDID 128 bytes, first mode
  1920x1080. The whole boot stayed without such a line.
- Shared builds since 10:26: lean fe616b9e, normal 49875374 (before: 0aacc4f4, c819ca08, kept as a backup on the box).
  Tree diff 59e8cd47.
- Not measured: the frame-rate cost of 1920x1080 against 1280x720. The overlay figures on the shots are not
  measurements; a lean MangoHud log comparison is still owed.
- Open as before: gamescope ends with a core dump at the runner's timed stop in some runs (exit 139 or 134).
- The picture on the monitor itself is for the maintainer to confirm; the shots only prove what gamescope composed.

## s1215 f/g: frame-rate cost of 1920x1080 against 1280x720 (2026-12-15 11:59-12:54)

Shared lean fe616b9e, shortcut settings, MangoHud frame log (`log_interval=0`, 380 s), one run per cell, the same
scripted route per title. 1280x720 = the same build started with `--screen-width 1280 --screen-height 720`.

| Title | Size | 60-380 s: avg fps | median ms | p99 ms | 240-380 s: avg fps | median ms | p99 ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 (title screen) | 1920x1080 | 58.6 | 16.7 | 26.1 | 59.6 | 16.7 | 22.3 |
| 1 | 1280x720 | 59.3 | 16.7 | 19.5 | 59.7 | 16.7 | 17.4 |
| 2 (the fight from ~240 s) | 1920x1080 | 34.8 | 33.1 | 83.3 | 37.5 | 32.3 | 66.7 |
| 2 | 1280x720 | 36.6 | 32.5 | 83.3 | 40.5 | 16.9 | 66.6 |
| 3 (in the world) | 1920x1080 | 24.6 | 33.4 | 50.4 | 25.0 | 33.4 | 50.3 |
| 3 | 1280x720 | 23.5 | 49.8 | 66.5 | 23.4 | 49.8 | 50.6 |

- Reading: title 1 unchanged at its 60-fps cap (p99 a little worse); title 2 loses about 2 fps overall and 3 fps in
  the fight (7 %); title 3 shows no cost (the 1080p run was the faster one, so the difference is inside the
  run-to-run spread). One run per cell: differences of 1-2 fps are not established.
- **Exit fault (F950 class) on both second-title runs**: `ring gfx_0.0.0 timeout`, thread `bc5-pl-exit`, one job
  outstanding (emitted = signaled + 1), 10 s after the stop; ring reset succeeded; devcoredumps
  `20261215-120647-devcd1` and `20261215-125419-devcd1`. The measurement windows end before the stop. The four
  second-title runs of the day without the MangoHud layer in the emulator ended without it; titles 1 and 3 with the
  layer ended without it (4 of 4). The box was rebooted after each fault.

## xg454: the exit fault (F950), cause and fix (2026-12-15 13:07-15:10)

**Cause (offline analysis of the code and five device coredumps).** Every kernel job submitted while a game-thread
submit call is open begins with `WAIT_REG_MEM64 >= ticket` on that thread's submit-gate word (tag sg448); the word
is written when the call returns or at a CPU wait. At the exit flag `pl439_gate` parked the thread for good and left
the gate closed, so a job of that call already on a ring stood at its first packet for ever. The teardown's walk
reads the title's buffer without the prologue, cannot see this wait and releases another; its release job is why the
kernel names `bc5-pl-exit`. Evidence: in both coredumps of 12-15 and three of 12-10 the fetch stands 0x220 bytes
into IB1 (`CP_IB1_CMD_BUFSZ - CP_IB1_BUFSZ`) although the jobs differ in size (0x3468, 0x7a28, 0x8030, 0x6bd8,
0x6868), with one job out and the ME busy. Verified in code: the mechanism. Inferred: that the ME stood at the gate
wait (the dumps hold no IB words). The MangoHud layer is not the cause: the 12-10 record has the same mark with it
off.

**Fix (kytyplus patch 0009, two words, on unless `0`, lean too).** `BC5_0454_EXIT_IDLE`: after the request the
title plays on; at its next flip return the exit thread holds new submits for at most 250 ms, and if no submit is in
progress and every ring is idle the gate closes for good; otherwise the held submits go on and the next trial
follows; after 3 s the old drain runs. `BC5_0454_EXIT_GATE_OPEN`: a thread parked at the exit gate opens its call's
submit gate first, and at the flag all gate words are opened.

| Runs | Build | Title | Exits without a GPU line | Emulator gone after the stop |
| --- | --- | --- | --- | --- |
| s1215t2f, t2g (before the fix) | lean fe616b9e | 2 | 0 of 2 | 12 s (after the kernel's timeout) |
| xg454t2a-f | lean test f90228bd | 2 | 6 of 6 | 2-3 s |
| xg454t3a-d | lean test f90228bd | 3 | 4 of 4 | 2 s |
| xg454t1a-b | lean test f90228bd | 1 | 2 of 2 | 2 s |
| xg454t2n | normal test e26ff047 | 2 | 1 of 1 | 2 s |

- All runs: 420 s after the first frame, the MangoHud layer loaded with a frame log (the set-up that faulted), the
  pre-flight clean before each, the whole boot without an amdgpu or drm line at warning level or above.
- The normal run's line: "the gate closed with every ring idle, 0.031 s after the request, 1 trial(s), 1 flip
  return(s) seen".
- Shared builds since 15:10: lean f90228bd, normal e26ff047 (the test binaries' checksums), tree diff 97c29046.
- Not done: the two words apart (`BC5_0454_EXIT_IDLE=0`), a control run with both off on this binary, exits at other
  moments than the 420-s stop, a SIGKILL exit. 13 runs do not prove the fault gone.
- Open, seen by the analysis and not examined: two mid-game gfx hangs of 12-09 (thread `bc5-chainwd`) show the same
  0x220 mark with small jobs; whether a submit gate can stay closed in play deserves a look.

## t4s: fourth-title fixes onto the current shared version, one at a time (from 2026-12-15 16:20)

The maintainer's order: add exp 0451's fourth-title fixes to the current version one by one, one check each; each
fix must be shown to be the cause of the change (not chance), and titles 1-3 run at once on the same binary: a fix
that breaks them is wrong. Base: shared normal e26ff047 (series through 0009). Each step is a private normal binary
built from the shared tree plus the step's files; the shared build is rebuilt to e26ff047 after each (checked).
Runner: the lean session, shortcut settings, MangoHud off, route keys, 400 s.

| Step | Fix (script in exp 0451) | Fourth title, fix on | Control (same binary, fix off) | Titles 1-3 | Verdict |
| --- | --- | --- | --- | --- | --- |
| base | none | 30 flips/s, picture with black bands; `double free` abort at 143 s; 6,127 of 8,786 flip calls refused (queue full) | | | |
| 1 | el451 (mkr451k.py): a set flip label completes the EOP flips up to its request | AMM-unmap exit at 159 s | not run | not run | **rejected**: its own counter line never printed (0 claims); the stall it was written for (flips stop at ~50 s) does not occur on this base |
| 2 | fr451 v2 + fg451 (mkr451r.py, mkvo451b.py, mkr451t.py): a deferred flip refused with a full queue is not dropped; the flip call waits at a gate | refused 0 of 3,145; 2,048+ calls waited at the gate; access violation at 111 s | refused 5,781 of 6,822; access violation at 76 s | 420 s each, no GPU line, refused 0 | **kept** (cause shown by the on/off pair; lean frame-rate check owed before a bake) |
| 3 | ts451 (mkts451l.py): a patched fs:[0] load must not write the guest's red zone (`BC5_0451_TLS_NOPUSH=1`) | 65,536+ loads through the trampoline; the same access violation at 131 s | the same access violation at 106 s | 420 s each with the word on, no GPU line | **rejected for this crash**: its path runs and the crash stays |

- **The access violation, analysed offline (2026-12-15 17:50).** The host stack resolves to
  `AprShared::WriteGuestBytes` in `Ampr::RunOrderedAprCommands`, called from `Ampr::AprWorkerThread`: an APR worker
  stores through a non-canonical address (reported as "Read [0]"). The register dumps show the queue element and its
  command storage already freed (glibc's tcache next pointer and key in their first two words): `bc5-apr-wait`'s pump
  popped and freed the front the worker was running. The old race of F295, F808 and F956; its fix (ow451) never
  reached the shared tree. The `double free` end of the base run is probably the same race. The "AJM ... MP3" and
  "recent stubbed import" lines are the handler's standing dump, not the cause.

| Step | Fix (script in exp 0451) | Fourth title, fix on | Control (same binary, fix off) | Titles 1-3 | Verdict |
| --- | --- | --- | --- | --- | --- |
| 4 | ow451 (mkap451.py, `BC5_0451_APR_ONE_OWNER`, on unless 0): one thread owns each APR queue; libAmpr.cpp b4389ada -> fdba8bf9, the file reviewed as u6 | its line printed; no "popped by another thread" line; ends at 107 s with "AMM virtual-memory unmap is unsupported" | 4 "popped by another thread" lines, then `free(): invalid pointer` at 112 s | 420 s each, no GPU line | **kept** |


| Step | Fix | Fourth title, fix on | Control (same binary, fix off) | Titles 1-3 | Verdict |
| --- | --- | --- | --- | --- | --- |
| 5 | ao454 (new, `t4s/amm-order.diff`, `BC5_0454_AMM_ORDER`, on unless 0): AMM-only buffers keep their submit order in their own queue (index 8); APR buffers untouched | 3 "queued behind" lines; no AMM-unmap exit; ends at 131 s with an access violation in title code | 1 "OVERTAKES" line, then the AMM-unmap exit at 106 s | 420 s each, no GPU line, no ao454 event line | **kept** |
| 6 | ts451 again (mkts451l.py, `BC5_0451_TLS_NOPUSH=1`), now on steps 2+4+5 | 65,536+ loads through the trampoline; no access violation; the first correct picture (shot at 150 s); gfxhub page faults (ring 24, TCP client) at 173 s, then `comp_1.2.0` timeout, ring reset failed, the watch rebooted the box | not run (see below) | not run | **open**: the control arm and titles 1-3 are owed |

- Step 5's model (an AMM engine of its own, submit order within it) agrees with two open-source emulators read for
  it: AnyPS5 fbb4d3771d (`Apr.cpp`, two queues) and KytyPS5 4644c529 (`libAmpr.cpp`, `CommandEngine`). Nothing was
  copied; q451 of exp 0451 was not used (it also moved APR reads to the title thread and dropped the priority queues).
- The access violation after step 5 is a different one from steps 2-3: rip in the title's own code on two threads,
  a value kept at [rsp-8], a loop reading text as a pointer. Crash site C1 of exp 0451, which ts451 was written for.
- **Stopped at 19:20.** After the watch's reboot, and after one more reboot, the monitor gives no EDID (DP-1
  connected, first mode 640x480) and the boot has "Failed to clear hpd" and "Fence fallback timer" lines: the
  pre-flight fails, no run until the maintainer has dealt with the monitor.
- Stack: steps 2, 4, 5 kept (test normal 90914bb9); step 6 built as 0472fd0a.

### t4s, continued (2026-12-15 21:40)

- **The 640x480 after the stop was mostly my doing.** I rebooted at 19:19, before the pinned boot of 19:17 had its
  health verdict; the pin turned itself off and the next boots ran the stock driver (hpd errors, 640x480). The
  first boot after the hang (pinned) did read no EDID; the maintainer dealt with the monitor. `bc5-pin enable`, one
  reboot: ten-ring module, healthy, EDID 128 bytes, 1920x1080, no GPU line. Rule from now on: after a watch reboot
  wait for the pin's "healthy" flag before any reboot or run.
- **The fps box in the fourth title's shots** was the emulator's own counter, not MangoHud: the title's saved
  `MangoHud.<id>=on` turned it (and the overlay pass) on although `KYTY_BC5_MANGOHUD=0` kept the layer out.
  hm454 (3 lines in `hostMenu.cpp`): with the word at 0 the saved setting no longer turns the counter on. Shot of
  t4s7 at 150 s: no counter (t4s6's has it).

| Step | Fix | Fourth title, fix on | Control (same binary, fix off) | Titles 1-3 | Verdict |
| --- | --- | --- | --- | --- | --- |
| 6 | ts451 (`BC5_0451_TLS_NOPUSH=1`) on steps 2+4+5, binary 8dc6b12e (with hm454) | two starts (t4s6, t4s7): no access violation in title code, correct picture at 150 s, gfxhub page faults at 173 s / 157 s | access violation in title code on two threads at 115 s | 420 s each with the word on, no GPU line | **kept** (the word is still off by default: to be turned on at the bake) |

- **The page fault, analysed offline** (not proven): the compute nodes of several of the title's frames run
  together (a BVH update over a BVH still being built), and a shader reads junk as addresses. The title joins
  further pieces to a frame's graphics stream after its submit (each piece ends in a REWIND with VALID clear and an
  empty chain); the console's CP waits there, BC5 copies the stream at submit, drops REWIND and NOPs the empty chain,
  so the GPU runs a cut frame (213 of 346 pieces in one record). exp 0451's u20b form; its partial words (ck451,
  rc451, pk451, `GATE_REWIND`, rs454) never closed it. No fix yet: the faithful one is a continuation (submit the
  rest when VALID is set, hold later graphics submits behind it) and touches the backend.
- Next: rw454, a read-only catcher (`t4s/gpu-fault-catcher.diff`, normal build, `BC5_0454_REWIND_CATCH`), one start.
- `bc5-run.env` carries `BC5_0451_APR_PRIO=1`, a word no code in the shared tree reads.
- exp 0451's record of kit u1 alone (flips stop at ~50 s, watchdog exit at ~95 s) is not what this base does.
- Disk: the fourth title's package cache regrew by 4 GB and took the volume to 58 GB during step 2's title runs
  (under the 60-GB floor); the runner now passes the cache floor word and the queue's pre-flight checks 60 GB.
- **rw454, one start (t4s8, GPU fault at 144 s):** 143 lines. From the first seconds every second dcb submit ends
  at an open stub and the title joins it 0.6-34 ms later (2,046 of 2,047 open ends joined by walk 4096); the joined
  pieces hold RELEASE_MEM packets and memory waits (5 and 1 early, 11 and 8 later) that BC5 never submits. The
  mechanism holds, also through the loading picture (the analysis had expected none there). Fix not written yet.

### bk454: the kept steps baked into the shared builds (2026-12-15 22:50)

Patch 0010 (`0010-bc5-bake0454-t4s.patch`): steps 2, 4, 5, 6 and hm454; `BC5_0451_TLS_NOPUSH` now on unless 0; the
catcher rw454 stays out. Shared normal c63370fc, lean f5e56e40, tree 73d93c30 (before: e26ff047, f90228bd, 97c29046;
copies in `~/bc5-work/shared-backup-20261215b`).

Titles 1-3 on shared lean, 1920x1080, MangoHud frame log, 420 s each, no GPU line in any run. Average fps:

| Run | Title | New words | Free space | 60-380 s | 240-380 s |
| --- | --- | --- | --- | --- | --- |
| bk454t1 | 1 | on | 61 GB | 58.4 | 59.9 |
| bk454t2 | 2 | on | 61 GB | 21.6 | 23.4 |
| bk454t3 | 3 | on | 61 GB | 22.9 | 23.1 |
| bk454t2b | 2 | on | 59 GB | 28.5 | 32.7 |
| bk454t2A1 | 2 | all five off | 69 GB | 34.1 | 34.4 |
| bk454t2c | 2 | on | 67 GB | 33.9 | 34.5 |
| bk454t2A2 | 2 | all five off | 66 GB | 32.3 | 32.1 |
| bk454t2d | 2 | on | 66 GB | 33.2 | 32.8 |

- Morning figures on the build before the bake (s1215 f): 58.6 / 34.8 / 24.6. The second title's two slow runs had
  collapses in 40-s windows (9-14 fps) with the drive at 59-61 GB free and the package cache at its limit; after
  10 GB were freed the words on and off give the same (33.9, 33.2 against 34.1, 32.3). Read: no cost from the bake;
  the slow runs go with the drive's free space (a correlation, the drive itself was not examined). The queue's new
  60-GB check stopped one run at 59 GB.
- The package cache's floor was 32 GiB by default (the 61440 word of 12-05 was in no launcher); since 2026-12-16
  `play-title.sh` sets 81920 (the maintainer's word).
- The fourth title on shared normal c63370fc (t4bk, no extra word): no access violation, refused flips 0 of 7,716,
  correct loading picture at 150 s, a second loading picture with black bands at 250 s, then `gfx_0.0.0` and
  `comp_1.3.0` timeouts with a page fault at 285 s (the open-stub defect above). Base of the day: bands from the
  start and an abort at 143 s.

## rc454: step 7, the continuation of a stream that stops at an open REWIND (2026-12-16)

Fix: `t4s/rewind-cont.diff` on the baked `bc5LleAgc.cpp` (word `BC5_0454_REWIND_CONT`, on unless 0, lean too; the
backend and the policy table are untouched). A dcb whose end is a REWIND with VALID clear before an empty chain
goes out up to there; a host thread (`bc5-rwcont`) polls VALID and submits the rest as a dcb; later graphics
submits and EOP flips of the queue are held behind it in order; compute is not held (as on the console). Written by
a sub-agent from the rule; reference emulators read for behaviour only.

- Revision a (binary 28d952b2, t4s9on): >1,024 continuations 0.8-10 ms after the submit, correct picture at 150 s,
  no gfxhub page fault, but at 163 s `comp_1.3.1`, `comp_1.1.0` and `gfx_0.0.0` timed out and the box rebooted. The
  fault record: every compute head waits on frame labels behind one graphics dcb that waits EQUAL on a label which
  had passed its value by 18; the runner slept in fg451's flip gate inside a held flip. Two defects of revision a:
  a record armed itself after 5 ms, so a continuation could reach the kernel before the part in front; a flip's
  completion call was queued and requested twice.
- Same binary, word 0 (t4s9off): no GPU line; the title stops itself at 124 s (see below).
- Revision b (binary f4edc5a6, t4s10on): the job's copied pieces decide open or closed, the runner waits for the
  job in front and never enters the flip gate, counters go to the fault record. >4,096 continuations, correct
  picture at 150 s, GPU lines 0, no reboot; ends at 164 s at the title's own stop.
- Titles 1-3 on f4edc5a6 (rcb-t1/2/3, 420 s after the first frame each): GPU lines 0; exit line of each: open ends
  seen 0, continuations 0, held submits 0. The third title's session ended with gamescope exit 134 (the known
  core dump at the timed stop).
- Proof state: the mechanism is counted (the pieces now reach the GPU) and the first fourth-title run without any
  GPU line is the one with revision b. The on/off pair is NOT conclusive: the run with the word 0 ended earlier at
  the title's own stop, before the place where the GPU used to fail (four of four earlier runs, 144-285 s).
- Next defect: the title stops itself (a virtual call returns false, then its break instruction; the same place
  with the word on and off; the handler reports it as a write to null). Not analysed yet.
- Owed: a lean frame-log run of the second title with this fix.
- Mistakes of the day: a third-title measurement started with a words file that switched one fix off (stopped
  after a minute, repeated: bk454t3c 24.6 fps lean at 87 GB free, as before the bake); a `pgrep -f` of a script
  name inside ssh matched the ssh shell itself.
- Box: the shared source tree had been moved to the trash at 03:17 with four other directories (not by this
  session); a reflink copy was put back (tree diff 73d93c30, shared normal rebuilt to c63370fc); the trash was
  emptied on the maintainer's word.

## Steps 7 (rc454 rev c-e), 8 (us454) and 9 (pops inside pieces), 2026-12-16 afternoon

Files: `t4s/rewind-cont.diff` (now revision e on the baked unit), `t4s/rewind-cont-backend.diff` (its backend part and
step 9, on this repo's backend), `t4s/mkus454.py`, `t4s/pvbuild.sh` (a private build with a private backend; nothing
shared is written), `t4s/rewind_view_test.cpp`, `t4s/piece_pop_test.cpp`. Shared builds unchanged (c63370fc, f5e56e40).

**Correction of "the slow runs go with the drive's free space".** The second title's slow lean runs of the morning
were taken while another project compiled on the box (compiler and engine processes seen, swap 2.7-4.7 GB against
0.45 GB clean). Memory shortage is the likelier cause; the drive reading is not shown. Runs taken in that time are void.
The other project now has its own lock file; our runners check both locks and its processes. Lean, second title, whole
run: shared 32.3 / 33.2 / 32.9 fps, rc454 rev b clean run 31.6; a cost up to about 1.5 fps is not resolved by one run.

**Step 8, us454.** The title's own stop at 124-164 s: it sizes its AMM command buffer at 16 bytes per command plus
0x100 and treats a refused record as fatal; BC5's records were 0x20 and 0x30 bytes. Every AMM, counter and wait record
is now 0x10 (exp 0451's us451; word `BC5_0454_AMM_RECORD16`, on unless 0). On: the stop has not come back in four runs.
Owed: an off run that reaches the refusal (the one off run, s11off, hung on the GPU at 148.6 s before it).

**Step 7, later revisions.** Rev c still dropped records when a job had been joined past an open end. Rev d reads each
REWIND once per submit and lets every walk and the copy share that answer.

| run | binary | words | result |
|---|---|---|---|
| s11on | 5a307af6 (rev b + us454) | - | past 164 s, GPU hang at 221 s |
| s11off | same | us454 off | GPU hang at 148.6 s |
| s12on | c3c64f4d (rev c + us454) | - | GPU hang at 149.7 s, gfx and three compute rings |
| s13on | 04d8037e (rev d + us454) | - | 0 mismatch lines, gfx ring alone times out at about 272 s |
| s14on | 2be11a83 (rev e + us454 + step 9) | - | 400 s, the run's own time limit; GPU lines 0; 30 fps; first 3D scenes |
| s14off | same | `BC5_0439_PIECE_STATE_STACK=0` | gfx and `comp_1.2.0` time out at 189 s |

**Step 9, state pops inside pieces.** s13's hang: the CP had issued all 159 indirect draws of one piece and the pipeline
never drained. The job is (almost certainly) a continuation whose pieces push and pop the context state; BC5 turned
those pops into full clears, so the later draws ran with default context registers. The word of exp 0439
(`BC5_0439_PIECE_STATE_STACK`) restores the state; it is now on unless 0 and acts only on a job with a pop in a piece.
It also had a defect, fixed here: a piece grown by its restores kept its chain packet unpatched, so the CP went on in
the guest's own words.

- Proof state: one on/off pair on one binary (400 s clean against a hang at 189 s), plus the mechanism (the cleared
  state). One run each; hang times vary between runs, so a second pair is owed before this is called proven.
- 0451's u86-u89 draw hangs (nearest class F813) look the same, but all of those runs were made on cut frames.
- Rev e also writes `regs-<pid>.txt` and `span-<pid>.txt` first at a fence timeout (normal builds only). Both survived
  s14off's reboot: last landed release at piece 82, first missing at piece 83, draws between them with sane arguments.

**Titles 1-3** on rev b, rev c and rev d (420 s after the first frame each): all present to the end, GPU lines 0, open
ends 0. On 2be11a83: see the next entry.

**Next defect:** the first 3D scenes are incomplete (black ground, untextured low-detail buildings, some low-detail
characters; sky, lights and one character are right). The APR queues wait over 2 s in places. Not analysed yet.

**Afternoon, part 2 (14:10-14:50).** Titles 1-3 on 2be11a83 (ps-t1/2/3, 420 s each): present to the end, GPU lines 0.
Binary 113ab856 = s14 plus the streaming log sb454 (`t4s/stream-log-sb454.diff`, normal only).

| run | words | result |
|---|---|---|
| s15on | - | 400 s (time limit), GPU lines 0 |
| s15off | step 9 off | 400 s, GPU lines 0 |
| s15r8off | step 8 off | a 0x30-byte record REFUSED, then the title's own stop at 153 s |
| s15off2 | step 9 off | `gfx_0.0.0` times out at 160 s, reboot |

- **Step 8 is proven:** off gives the refusal and the stop, on passes the place in every run.
- **Step 9:** on 2 of 2 clean, off 2 of 3 hang. The lost state is a shown defect; that it causes the hang is likely,
  not proven. Two more runs with it on are owed.
- **Missing detail (black ground, box buildings).** sb454: the AMM queue's front runs all the time while reads wait for
  its counters; 20-80 ms per PRT operation, submit to end 24-125 s, and the read path idle in whole 10-s windows. Read
  from the code: each unmap waits for a turn of the renderer thread, about one presented frame, under the guest memory
  lock (exp 0167; F221, F957; 0451's ui451 removed it but never reached the shared tree).
- **Step 10, un454** (`t4s/unmap-nowait-un454.diff`, word `BC5_0454_UNMAP_NOWAIT`, on unless 0, lean too): the notice
  goes into the renderer's own queue, unless a page was ever protected in the same 4-MiB regions. Stand-in: word on and
  off identical in 40 of 40 pairs. Not run on the box yet.
- **Stopped at 14:45:** after s15off2's reboot the monitor gives no EDID (DP-1 connected, 640x480, six kernel errors);
  one more reboot did not help. No test until the monitor answers; builds go on.

## Step 10 (un454) on the box (2026-12-16 22:07-23:09)

Binary s16-un d8a49b69 (normal, steps 7-10 + sb454), lean 9460fa5d; one boot (22:06:13), pre-flight clean before every
item, GPU lines 0 on the whole boot so far. The monitor gave no EDID from 14:37 to about 21:53 (two warm reboots, a
power cut of the box and a 90-s standby did not help; unplugging the monitor did).

| Run | Word | End | Package data read by the title | Last 10-s AMM lines: Unmap avg / max | Picture |
| --- | --- | --- | --- | --- | --- |
| t4s16on (22:07) | on | 400 s, time limit | 9,387 MiB | 0.04 / 4.1 ms | 3D scenes from 250 s; parts of ground and characters black |
| t4s16off (23:01) | `BC5_0454_UNMAP_NOWAIT=0` | 400 s, time limit | 4,081 MiB | 34.7 / 54.1 ms | still the loading pictures at 350 s |

- Same binary, one word apart: the wait per unmap goes away and the title reads 2.3 times as much in the same time.
  One pair; the AMM times are the mechanism and were predicted by the stand-in test. No notice ever waited.
- Titles 1-3 on d8a49b69 (un-t1..3): 420 s each, presenting to the end, 0 MISMATCH, pictures at 330 s right.
- **Open: lean cost.** Second title, s16 lean, whole run: 29.3 / 30.9 fps against shared lean 32.3 / 33.2 / 32.9 in the
  morning (memory, clocks and temperatures alike). Not attributed; an alternating series with the shared lean and with
  steps 10 and 9 off is queued (`s18-lean.sh`). No bake before it is read.
- **Next limit: file reads.** With step 10 a read is outstanding 99-100 % of the time (6-20 MiB/s); the mount decoded
  28.6 GiB for 8.6 GiB served. Reason to rerun the private mount 454 (c18m, 2026-12-09, no gain then): the AMM waits
  that hid the read speed are gone. Queued (`s17-mount.sh`): private / shared / private mount.

### Step 10's lean cost, and the mount without decode-ahead (2026-12-16 23:09 - 2026-12-17 00:51)

Same boot (22:06:13), 0 GPU lines in all runs. Second title, lean, MangoHud frame log, fps:

| Run | Build | Words | 0-400 s | 240-380 s |
| --- | --- | --- | --- | --- |
| ab-b1 / ab-b2 | shared f5e56e40 | - | 23.0 (outlier, cause unknown) / 33.2 | 24.2 / 37.2 |
| un-lean-t2a / t2b / ab-f1 / ab-f2 | s16 9460fa5d | all on | 29.3 / 30.9 / 31.5 / 30.1 | 28.8 / 33.7 / 31.8 / 31.2 |
| ab-un0 | s16 | step 10 off | 33.8 | 37.3 |
| ab-ps0 | s16 | step 9 off | 28.9 | 28.1 |

Read: steps 7-10 together cost about 2-3 fps here and the cost goes with step 10 (one off run so far). More frames take
50 ms instead of 33 ms (14-21 % against 4-10 %). Not explained yet; `s20-cost.sh` takes per-thread CPU times on/off.

Fourth title, s16 normal, steps 7-10 on, 400 s each, gamescope exit codes at the stop 0/134/139 (known class):

| Run | Mount | Title got | Decoded |
| --- | --- | --- | --- |
| t4s16on / on2 | shared | 9,387 / 7,927 MiB | 28.6 / 24.2 GiB |
| t4s17m1 / m2 | private 454, all words | 6,310 / 6,138 MiB | 24.6 / 27.6 GiB |
| t4s19a / b | 455 (c80b777a), `BC5_MOUNT_PREFETCH_KIB=0` | 6,293 / 9,272 MiB | 12.2 / 9.7 GiB |
| t4s19w | 455, prefetch 0, 32 workers, ranged, 256 MiB RAM | 11,400 MiB | 11.7 GiB |

- The decode-ahead more than doubles the decoded data and the private mount's coalescing does not help. Without it and
  with 32 workers the title got the most data and late reads took 5-9 ms instead of 10-20 (one run).
- Runs reach gameplay with the map and status bars (t4s17m1, t4s17m2); t4s17m2 at 300 s is the first complete picture.
  Other moments, also in t4s19w, still miss ground, buildings and bodies: not solved by this rate.

### Correction: step 10's "lean cost" was the scene (2026-12-17 05:10)

A contact sheet of the shots of all 12 lean runs (ab-*, un-lean-*, c-*) shows different scenes. In the routed fight nobody
steers: the player ends in a dark corner (about 37 fps) or in the open (about 28). ab-b1 (23.0) and c-on1 (22.5) never
left the menu. c-on1 / c-on2 / c-off1 / c-off2: 22.5 / 28.1 / 30.7 / 31.8 fps; per-thread CPU time per frame is alike on
and off (`s20-cost.sh`), the renderer thread uses 3.6-4.1 s in 120 s. The two menu runs agree (shared ab-b1 against s16
c-on1, 180-380 s: 26.7 / 25.0 / 23.4 against 25.9 / 24.9 / 24.6). The 2-3 fps are withdrawn; four menu runs in turns
(`s22-menu.sh`, `NOKEYS=1`) decide. Earlier single-run comparisons on this fight carry the same error.

### A local disk for the fourth title, tested with the package cache (2026-12-17 05:08-05:35)

The maintainer allowed the cache to leave 61 GiB free for this test (floor word in the runs only; the standing 80 is
unchanged). s16 d8a49b69, mount 455 with t4s19w's words; 400 s each, GPU lines 0, 80 GB free afterwards.

| Run | Package cache | Title got | Decoded from the NAS | Picture |
| --- | --- | --- | --- | --- |
| t4s19w | 9 GB | 11,400 MiB | 11.7 GiB | objects missing |
| t4s21a | cold (lost to the series before) | 5,608 MiB | 11.9 GiB | loading pictures at 250 s |
| t4s21b | filled by a | 10,807 MiB | 6.3 GiB | objects missing |
| t4s21c | filled by a and b, 19 GB | 18,612 MiB | 5.2 GiB | more complete, still bodies and ground missing |

- Warm 10-s windows give 680-1,290 MiB at 1-4 ms per read; windows that go to the NAS give 85-280 MiB at 8-33 ms. The
  scenes differ between runs, so the cache never holds the whole route: this shows the gain, not a cure.
- **Reads in flight: 1-4, about 2 on average**, with 99-100 % of the time one outstanding, although a buffer's reads
  already run 8 at a time (`KYTY_BC5_APR_PARALLEL=8`, default) and the mount has 32 workers. Buffers of one queue run one
  after another and the read-ahead leaves every buffer with parallel reads to the worker. Next step (12): start the
  reads of queued buffers early, order of guest writes unchanged.

### bk455: steps 7-10 baked into the shared builds (2026-12-17 06:10)

Second title, lean, its menu (no route keys, `NOKEYS=1`, `s22-menu.sh`), 180-400 s: shared 38.2 / 38.5 fps, s16 with steps
7-10 37.7 / 39.6. No cost; the maintainer: no difference, it may be published.

- `bk455/bake455.sh`: backup in `~/bc5-work/shared-backup-20261217`, t4s `stage/` and `stage-be/` copied into the shared tree
  and the backend export, backend and both builds rebuilt; `bk455/undo455.sh` puts the backup back. Shared normal c63370fc
  -> b1062f72, lean f5e56e40 -> 662ee69a, backend b2fc1766 -> e04bd255, tree 73d93c30 -> b43de1c4.
- Patch 0012 (`0012-bc5-bake0454-t4s-steps7-10.patch`) is the shared tree's diff for the six files; the backend part is in
  `backend/` (`ib_chain.hpp`, `direct.hpp`, `cs0439.hpp`, `direct.cpp`, `full_state.cpp`). The backend builds with GCC 15
  for amdgpu ON and OFF, 343/343 tests (box container, as the CI does).
- **The series was missing bake 0454's rs454 patch (2026-12-09).** Applied to a clean f266548, the series through 0012
  gave 698d9a65, not the shared tree. `bake454/0008-bc5-bake0454-rs454.patch`, applied after 0010, gives b43de1c4
  exactly; it is now 0011. The TREE-DIFF hashes recorded since 12-09 were the shared tree's, with rs454.

Acceptance on the shared builds (boot 22:06:13, 0 GPU lines in every run, 88-90 GB free):

| Run | Build | Result |
| --- | --- | --- |
| bk455t4 | normal | fourth title 400 s, 0 MISMATCH; 3D scenes from 250 s, ground and objects still missing (late data) |
| bk455-t1 / t2 / t3 | normal | 420 s each, presented 24,812 / 9,931 / 8,984, 0 MISMATCH, pictures right (title 2 in its menu) |
| bk455-l1 | lean | 59.5 fps 60-380 s (bk454t1 58.4) |
| bk455-m2 | lean | second title's menu 39.5 fps |
| bk455-l3 | lean | 20.2 fps (bk454t3 22.9) |

Third title, lean, old shared (backup f5e56e40) and new in turns (`s24-t3.sh`), 60-380 s: old 23.1, new 23.3, old 23.2,
new 21.9. Not a constant cost (one new run equals the old), but two of three new runs are lower: open, to be measured on
more runs. The first try of this series is void: the backup binary was not named kyty_emulator, the runner did not see
it, stopped the queue and left the run going (stopped by pid).

Step 12 (er454, `BC5_0454_EARLY_READS`): written and checked offline (stand-in, 112 seeds), files in `t4s/er454/` on
the box; not built. Work paused by the maintainer after this bake.
