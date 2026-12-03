# Kit mca1: four cost cuts from the memory-copy audit, as one offline kit

Prepared 2026-12-01 on the laptop. Nothing was run on the box, no shared build was touched, nothing is committed.
Source: `notes/mem-copy-audit/PLAN.md` proposals 1, 3, 4 and 7 (ordered by the top session on 11-30).
No experiment number is claimed: the kit's tag is `mca1` and its words are `BC5_MCA_*`; rename them when a number
is given.

## Acceptance (the maintainer's rule of 2026-12-01, relayed by the top session)

a cut that simplifies and lowers the reads and writes is deployed even
with no real gain, unless what it removes prevents a real bug.

A cut of this kit is accepted when all four hold; "no measurable gain" no longer shelves it:

1. **Same bytes.** One normal run per title (first, second, third) with the cut's word and `BC5_MCA_CHECK=1`: the
   close line says `DIFFERENCES 0`, and the cut's own counter is not 0 (it took).
2. **No fault.** No GPU kernel line, no fault record, no host fatal in those runs and in the lean runs.
3. **No lean regression beyond noise** (section 6: first title 0.5 %, second title 1.7 % of a three-run mean).
4. **Simpler, and it reads or writes less.** Section 9 says for each cut what goes and, plainly, where the code does
   not get shorter.

After acceptance the switch does not stay: `kit/mkmca_final_backend.py` (section 9) is the form to bake, with no
word, no compare word and no `bc5/mca.hpp`. A pass stays only if it prevents a real bug; section 10 names the bug
for each one that stays.

## 0. Closed-register check (before code)

| Proposal | Was it tried? | Verdict, quoted | Why it is not a rerun |
|---|---|---|---|
| 1. Diagnostic work that runs in lean | Never as a removal. Exp 0432's inventory (README l.50, W7) names the duplicate table read: "the duplicate table read and the argument read under `GPU_CHECK` decide nothing"; its rank 5 says "none for the duplicate read (`BC5_DIRECT_LOOP_BOUND` and `BVH_MISS` are unset)". Exp 0448 rows 8 and 25 name lean diagnostics as findings: "the rest is gated at run time by `BC5_DIAG_ENV` being null"; HANDOFF F937: "The lean build compiles most diagnostics in and only gates them at run time". Exp 0419 (build W) is the rule this follows: lean compiles diagnostic words out | 0432: "not built". 0448: "Phase 1 only", nothing removed | No experiment built it |
| 3. No second copy of the main buffer | No. F66 and exp 0061 cut the filter's own cost ("6.4 -> 1.8 ms a frame"). Exp 0432 rank 3 is about the filter's copy: "the copy cannot go while packets are rewritten; single passes can be merged". Exp 0442 bake 1c `GC_NOCOPY` removed another copy (`indirect_check::apply`'s, when nothing is checked) | 0442 run 6: lean "58.01 against ... 57.43 flips/s (−1.0 %); it failed and was undone"; 1c+1d deployed afterwards (D28) | A different copy (`main_buf` -> `image`, `direct.cpp:1538`). The 0442 record is the warning that a "free" cost fix measured −1 % once: section 5 treats "no loss" as a gate |
| 4. Walks folded into one | No. Exp 0352 (batched CP check): "not worth integrating" (0.27 %), and it changed the packets. Exp 0438 p438 (prologue merge): "no gain", "has no performance case for a bake"; it merged emitted packets | both closed | Neither merged the backend's read-only walks. This one changes no packet |
| 7. `emit_prefix` without the byte scan | **Yes: exp 0367 candidate C1, F483** | "**No measurable frame-rate gain.** C1 does what it was designed for: identical prefixes, `emit_prefix` ~4× faster"; "kept as a candidate for later" (HANDOFF F483: "takes ~80 % of `emit_prefix` (~15 ms/s) off the render thread's CPU but no measurable frame rate") | Written reason for trying again: (a) it was measured on ONE GFX ring with a normal build, where "the render thread waits for the title most of each frame (F482)"; since exp 0428/0431 the compute buffers run on compute rings and since exp 0436 the kernel submit is outside the device mutex; (b) exp 0438's lean profile (README l.2048) names `full_state::Tracker::emit_prefix` among the host's top three symbols of a short frame; (c) it was never measured on a lean build. If the lean run shows no gain again, it closes for good |

Exp 0367's own identity proof for proposal 7 (README, "The proof"): "`harness0367.cpp` ... built ... against main's
`full_state.cpp` (29f7dd6d) and against C1's (f6f13f7d). Each build prints every prefix packet by packet ... **The two
outputs are identical:** 3,027 prefixes, 4,064,039 dwords, 146,767 packets, `cmp` equal, zero differing packets."
The kit ports that loop unchanged (`mca.hpp` `emit_space_fast`) onto today's `full_state.cpp` (c49ae21f) and repeats
the proof on it: 3,000 prefixes, 25,694,728 dwords, one hash with the word off, on, and on with the compare word.

## 1. What is in the kit

| File | What it is |
|---|---|
| `kit/mca.hpp` | the new logic, free of the device: survey, one-copy writer, fast prefix loop, counters, the compare word. Installed as `backend/include/bc5/mca.hpp` |
| `kit/mkmca_backend.py` | patcher for the backend: `src/direct.cpp`, `src/full_state.cpp`, `src/indirect_check.cpp`, `include/bc5/indirect_check.hpp`. Anchors, input md5 pins (or `--anchors-only`), `#if` and brace balance, refusal on a second run |
| `kit/mkmca_unit.py` | patcher for the unit `bc5LleAgc.cpp` (proposal 1's two compile-outs). Anchors, three asserted facts, LF or CRLF kept, refusal on a second run |
| `kit/test_mca.cpp` | the header against word-for-word copies of the old walks, the old copy and the old prefix loop |
| `kit/test_prefix_real.cpp` | proposal 7 on the real patched `full_state.cpp` |
| `kit/standin_direct.py` | cuts `Device::submit`'s changed blocks out of the patched `direct.cpp` and runs them with the real filter |
| `kit/standin_unit.py` | cuts the unit's two changed blocks out and compiles them as normal and as lean |
| `kit/mkmca_final_backend.py` | the "after acceptance" form of proposals 3, 4, 7 for the ORIGINAL backend: no word, no compare word, old path removed (section 9) |
| `kit/dryrun.sh` | all of the above in six steps on copies; `PASS` only when every hash pair is equal |
| `out/dryrun-laptop.txt` | the laptop's dry run, 2026-12-01, PASS |
| `MD5S.txt` | the kit's files and the md5 chain |

## 2. The switches (proposals 3, 4, 7) and the compare word

All four are OFF unless the word is exactly `1`, read once with `getenv`, the same for every title, nothing kept
between runs. With all unset the patched code runs today's statements in today's order.

| Word | Proposal | What changes | Where |
|---|---|---|---|
| `BC5_MCA_ONE_COPY` | 3 | the filtered main buffer is written from its vector straight into the job's scratch (image head, main, a small tail, image rest); the copy at `direct.cpp:1538` is not made. A job over the IB size limit keeps the old copy (`ib_split` reads the image) | `direct.cpp` |
| `BC5_MCA_SURVEY` | 4 | one walk after the filter gives the executed offsets and three facts; `indirect_check::any_checked`, the main buffer's re-point walk and `has_draw_or_dispatch` are skipped where a fact answers them | `direct.cpp` |
| `BC5_MCA_PREFIX_FAST` | 7 | exp 0367's C1 loop in `Tracker::emit_prefix` | `full_state.cpp` |
| `BC5_MCA_CHECK` | compare word | every change that is on also runs the old code; results are compared, **the old result is used**; differences are counted and the first 16 printed | all |

**The backend has one archive for lean and normal** (0 occurrences of `BC5_LEAN` in `backend/src`), so the four words
are readable in both builds, as requirement (b) asks. `BC5_MCA_CHECK` is therefore readable in lean too: it is meant
for normal builds and must never be set in a measured run.

**Why the compare word compares inside the process and does not diff two runs.** Two runs of a title never submit the
same stream (timing differs), so hashes of an "off" run and an "on" run of a play cannot be equal even with no
change. With `BC5_MCA_CHECK=1` each job is built both ways in the same process and compared. The summary line says
`DIFFERENCES 0 (image 0, executed 0, checked 0, re-point 0, draw 0, prefix 0)`; any other number is a failed proof.
The `stream hash` in that line (FNV-1a 64 over every job's submitted dwords) is for replays of a recorded stream, where
on/off runs can be diffed; the dry run does exactly that with 20,000 generated jobs.

Summary line: `bc5-direct: mca1 <at open|periodic|at close>: words ...` on stderr, at open (only when a word is on),
every 4,096 jobs and at close.

**What proposal 4 does not do yet.** It makes four walks one (2 full walks and 1 partial saved per job; a third full
walk, the re-point, only when the buffer holds no INDIRECT_BUFFER). It does not record inside `policy::filter` itself:
the filter has a fast path that bypasses per-packet code (`policy.cpp:469`), and touching it would change the hottest
loop without a box compile. Folding the survey into the filter is the next step if this one measures.

**The survey's rule, in one paragraph.** It walks the title's buffer and reads the filtered copy's header at each
packet start. Its facts are used only when the copy has the same packet boundaries (`valid`): a type-1 packet, a
type-0 packet with count 0x3fff, a packet running past the end, or a packet whose header length changed without all
its dwords being the one-dword NOP makes the survey not valid, and the old walks run. "No draw" and "no IB" are used
only as negatives (no pass after the filter adds a draw or an INDIRECT_BUFFER); a positive runs the old walk.
**Assumption A1, read from the code but not from every line:** the passes between the filter and these questions
(`state_stack::apply_in_place`, shadow labels, `ds439` waits, `indirect_check::apply`, the DMA idle wait) insert or
rewrite waits, label addresses and context registers, never an indirect draw, a dispatch or an INDIRECT_BUFFER.
I read `direct.cpp:1320-1460` and `indirect_check.cpp:47-80`; I did not read `state_stack.cpp` and
`shadow_labels.cpp` line by line. `BC5_MCA_CHECK=1` tests A1 on every job of a real run.

## 3. Proposal 1: compile-outs (no switch)

| Item | Unit lines (f6f7604a) | What runs in lean today | Guard it gets | In the kit |
|---|---|---|---|---|
| 1a memory line | 10757-10764 (thread 10739-10756; `journal` 1876-1879) | a thread reads `/proc/meminfo`, `/proc/pressure/memory` and two GTT sysfs files every 10 s, formats a line; `journal()` returns at once because lean has no dump directory | `#ifdef BC5_LEAN` -> `const bool on = false;` (thread not started) | yes |
| 1c first LOAD_SH_REG_INDEX read | 15015-15035 | every pair of every table read from guest memory to ask `loop_bound_copy`, which returns 0 in lean (words read through `BC5_DIAG_ENV`, 14304 and 14352); the block at 15050-15057 reads the same table again | `#ifdef BC5_LEAN` -> the first read only for tables of more than 4,096 pairs (the case the second read leaves out) | yes |
| 1d clock reads feeding journal lines only | unit: `t_start` 14617, `t0` 14618, `ta` 14685, `tb` 14687, `t1` 14699, `tc` 14710, `t2` 14717, `ls_t3` 15445; backend `direct.cpp`: `t_enter` 1247, `t_phase` 1322-1639 (twelve reads), `t_list` 1719/1734, `t0` 1796/1802/1814/1838 | about 8 + 20 clock reads per submission | unit: `#ifndef BC5_LEAN` around each read and its only reader; backend: needs a lean form of the archive first | **listed, not changed** |

Why 1d is only listed: (1) in the unit several of these values have readers outside the journal (`t2` goes to
`frame_profile_done`, 15677; `t1`/`tc` feed a 20 ms test), so each needs its readers followed, and an unused variable
is an error under `-Werror`; that cannot be proven without a box compile. (2) The backend has no lean form at all;
giving it one is a build decision (two archives), not a patch. A clock read is about 20-25 ns through the vDSO, so
about 28 reads are under 1 µs per submission: the smallest item of the audit.

**Correction to the audit.** `PASSES.md` row M6 and `PLAN.md` proposal 1(b) said the maps check thread
(`mr415_maps_check_thread`) reads `/proc/self/maps` every 5 s in lean, taken from exp 0448's row. In the unit at
f6f7604a it does not: the thread starts only in mode 1 (unit 2497-2501), and `mr415_mode()` is 0 in lean
(`views_kept()` is `BC5_LEAN_OR(false, ...)`, 2056; the word is read through `BC5_DIAG_ENV`, 2490). Item 1b is
dropped; the two audit files are corrected.

## 4. md5 chain

| File | Before | After | Note |
|---|---|---|---|
| `backend/src/direct.cpp` | `c666fb632c078059daae2e9d3e108ece` | `c6c6efa8226cbc67812ee6185c344aea` | main f6f7604a |
| `backend/src/full_state.cpp` | `c49ae21fe4526f800afd36b193392501` | `7aa7ea31016d714ecb0b6a7e05b6ec1b` | same md5 as the private build's copy of 11-28 |
| `backend/src/indirect_check.cpp` | `f07ba4bfd87456f1437f30a7b1fe1f5c` | `4f95630875b8e68ee3cc631e69cdc9e2` | |
| `backend/include/bc5/indirect_check.hpp` | `389f6add51c2e153086ecea023d3c751` | `f466ec652d9a5674a0bdd912643f2ccb` | |
| `backend/include/bc5/mca.hpp` | (new) | `7f38fc95e5f5a37d8440107c522adfe9` | = `kit/mca.hpp` |
| `src/libs/bc5LleAgc.cpp` (LF) | `49237a33ba243ba855af4040a077eba8` | `fbc2850907c671e7781bcf06cb08ea49` | "unit 49237a33" of the top hand-off's BASE_PINS |

- The backend "before" values are the laptop checkout of main f6f7604a. **The box's export was not read** (no box
  access). `mkmca_backend.py` refuses an input with another md5 unless `--anchors-only` is given; then the anchors
  decide and the md5s are printed. If the box's `direct.cpp` differs, tell me its md5 and I check the anchors here.
- The unit was rebuilt on the laptop from patches 0001 + 0003 with `git apply`; its LF form has the md5 the top
  hand-off pins. `mkmca_unit.py` has no md5 pin (later units may still carry both anchors); it asserts three facts
  instead (`BC5_DIAG_ENV` from `env_rule.hpp`, `journal()`'s early return, `loop_bound_copy`'s diagnostic words).
- Does `full_state.hpp` exist as a copy in the unit's tree? The kit does not change it, and `mca.hpp` is included
  only by backend `.cpp` files, so no header shared with the unit changes except `indirect_check.hpp` (+1 function).

## 5. Dry run and compile checks (laptop, 2026-12-01)

`bash kit/dryrun.sh <backend> <unit dir> <new work dir>` (run again 2026-12-01 with step 6), with VS clang++ 22 (msvc target), `-std=c++20 -Wall -Wextra
-Werror` on every compile. Output: `out/dryrun-laptop.txt`. Result: **PASS (seven steps)**; step 6 is the after-acceptance form (section 9), step 7 the same with a cut left out (every choice of 3, 4, 7).

| Step | What | Result |
|---|---|---|
| 1 | header alone: 200,000 random streams x 2 rings (hostile shapes included), 20,000 layouts, 600 x 4 register sets | PASS; 354,314 valid surveys compared; 4,945,837 prefix dwords |
| 2 | backend patcher on a copy; second run; `indirect_check.cpp` and `full_state.cpp` compiled whole | applied; second run refused; both compile |
| 3 | real patched `full_state.cpp`: off / fast / fast + check | one hash `85ad885748f742af`, 3,000 prefixes, 25,694,728 dwords, differences 0 |
| 4 | `Device::submit`'s changed blocks with the real `policy.cpp`: off / one copy / survey / both / both + check | one hash `311f79940d9d07a8`, 20,000 jobs, differences 0 |
| 5 | unit patcher on a copy; second run; the two blocks as normal and as lean | applied; refused; one hash `73b4dedba6fb3fcb` over 12,951 tables (2,676 over 4,096 pairs); memory-line threads 1 / 0 |

A mutation check was made by hand: with the survey's NOP test removed, step 1 fails (2,160 failures), so the test
can fail.

**What the dry run does not cover.**
- `direct.cpp` as a whole never compiles on the laptop (libdrm_amdgpu). Its changed blocks compile alone, text
  unchanged, between stand-ins; the lines between them (`ib_split`, the BO list) are untouched. **The first whole
  compile is on the box**, with GCC, whose warnings differ from clang's.
- The unit as a whole compiles only on the box. Its two blocks compile alone in both forms.
- No real title stream was replayed: the streams are generated. The real proof is one normal run per title with
  `BC5_MCA_ONE_COPY=1 BC5_MCA_SURVEY=1 BC5_MCA_PREFIX_FAST=1 BC5_MCA_CHECK=1` and `DIFFERENCES 0` in the close line.
- In the stand-in no job exceeded the IB size limit, so the one-copy fallback path ran 0 times there (it is the old
  code unchanged).

## 6. Measurement plan for lean

**Noise, from the lean records.**
- Second title, lean, his scene, RT on (exp 0438 l.1627-1639): three runs per arm, "Within each arm, runs differ by
  up to 2.5 flips/s (L1c: 33.60 to 36.11)" at about 35 flips/s, i.e. about 7 % run to run; "The arm means are within
  0.6 flips/s of each other" with no real difference, i.e. about 1.7 % between three-run means.
- First title, lean (exp 0438 l.2517 and the bake A/B): pairs "58.68 / 58.68 / 58.95 against ... 58.90 / 58.21 /
  58.26"; five pairs "58.06-59.15 against 58.28-58.63 flips/s"; the record's own limit: it "cannot separate a cost
  under about 0.3 % from the boot's drift".
- A warning from exp 0442 run 6: a cost fix measured "−1.0 %" lean on the first title and "failed and was undone".

**Size of what the kit can save.** The host's share of a short frame is "~3.4 ms" (lean, exp 0438); `emit_prefix`
was "~15 ms/s" of the render thread (normal, one ring), about 0.4 ms a frame at 35 flips/s; the copy and the walks
have no number. If all of it turned into frame time, that is at most about 1-2 % of a 28 ms frame: **below what three
runs of the second title can show in flips/s, and at the edge of what five pairs of the first title can show.**
So flips/s is the gate for "no loss", not the measure of the saving. Under the rule of 12-01 that is enough: a cut
needs no measured gain, only acceptance points 1-4 at the top of this file. The `perf` rows below show that a cut
took and what it saves; they are not a condition.

| Change | Lean number that shows the saving | Detectable effect | Gate |
|---|---|---|---|
| 7 PREFIX_FAST | Render Thread `perf` samples in `full_state::Tracker::emit_prefix` (the form of exp 0438 l.2040-2052, lean; exp 0367 counted "116 / 106 / 113 against ... 522 / 608 / 532") | −75 to −80 % of that symbol; a change of 20 % is far outside its run spread | flips/s within the arm spread |
| 3 ONE_COPY | Render Thread and bc5-ring `perf` samples in `__memmove_avx_unaligned_erms` called from `Device::submit_impl`; instructions per frame of the Render Thread (exp 0442 run 8 resolved "+3.8 % instructions") | a drop of the memmove samples under `submit_impl`; expected about a third of them (one of three copies), unmeasured | same |
| 4 SURVEY | samples in `Device::submit_impl` itself, `indirect_check::any_checked` and `has_draw_or_dispatch` (inlined walks count under `submit_impl`); the close line's "walks skipped" counts say how often it took | `any_checked` should vanish from the profile; the rest unmeasured | same |
| 1 compile-outs | `strace -c -f -e trace=openat` for 30 s of a lean run: no open of `/proc/meminfo`; lean word count | 4 opens per 10 s gone; nothing else measurable | same |
| all on | MangoHud lean: first title five pairs after a discarded warm-up; second title 3 + 3, his scene, RT on | a loss over 0.5 % (first title) or 1.7 % of the mean (second title) is a FAIL for the pack; then bisect by word | - |

Order on the box, when a slot comes: (1) build normal + lean with the kit; (2) one normal run per title with the
three words and `BC5_MCA_CHECK=1`: `DIFFERENCES 0`; (3) lean `perf` of the Render Thread, words off against on, one
run each on the second title's scene; (4) the lean flips/s pairs. A no-GPU-line rule as always.

## 7. Designs only: proposals 5, 6, 8

### 5. The mapping list from the kept index

- **Where.** `heap_guards_apply` copies and sorts the whole device mapping list on every layout change
  (unit 5559-5560, read by me); `sync_mappings` pass 1 copies it (unit 4513, read by me). The backend keeps the
  list sorted and edited at each map and unmap since exp 0438 A2 and hands out a shared snapshot
  (`Device::sorted_mappings`, `direct.cpp:937-942`; `hint_targets` and `k1f412_pass` already use it, unit 6097).
- **Kept between walks.** Nothing new: the `std::shared_ptr<const MappingIndex>` the device already holds.
- **What invalidates it.** Any map or unmap makes a new snapshot; a holder keeps reading its old one. Both callers
  map or unmap while they walk (`heap_guards_apply` maps guards, pass 1 unmaps stale mappings), so each takes ONE
  snapshot before its first edit and walks that, which is what today's copy gives them.
- **Open point.** `sync_mappings` needs each mapping's fields (kind, BO), not only address and size: whether the
  index's entries carry them was not read. If not, 4513 stays.
- **Worth it only if** question Q4/Q5 of the audit shows these copies after the A2 bake.

### 6. Pending compute buffers on the ring thread

- **Where.** Ring poll every 200 µs to 1 ms (unit 1496-1507, sub-agent's read). Per poll: `acb_ring` ->
  `compute_ring_refusal` -> `w428_mec_refusal`, which copies the whole acb into a vector when it holds an indirect
  dispatch (unit 6582-6592, read by me); `acb_ready` walks the whole buffer for its waits (unit 6808-6896,
  sub-agent's read). The ring question is asked again at submit (unit 10795, read by me).
- **Kept between walks.** Per pending acb (key: buffer address, dword count, the queue's sequence number): the ring
  answer with its reason, and the list of waits as (offset, label address, mask, reference, function). A poll then
  reads only the labels.
- **What invalidates it.** The acb leaving its queue (submitted or dropped); a ring move of its guest queue (the
  busy-queue map, unit 6653-6657) for the ring answer; a device reopen. A content change of a submitted buffer is not
  expected (the console's CP reads it when it runs it), so the test build hashes the buffer at first poll and at
  submit and counts changes: a non-zero count ends the proposal.
- **Not touched.** The poll period, the 10 s release, the order of submits.

### 8. One packet index per buffer in the unit

- **Where the same headers are parsed** (lines from the sub-agent's read unless marked): waits at 10148, 9460,
  8616; label writes at 9455, 7363, 8518 and by the soft CP at 1323; draws at 8347 and 14634 (read by me);
  INDIRECT_BUFFER targets at 14836 and 15649; LOAD tables by the tracker (10627), `hint_targets` (5789-5821), and
  twice in `submit_now` (15015, 15050, read by me).
- **Kept between walks.** One small struct per title buffer, filled by the first full walk (`piece_check`'s tracker
  apply, 10627, which already visits every packet and reads every table): offsets of waits, label writes (with label
  address and value), draws and dispatches (first offset is enough for three of the askers), INDIRECT_BUFFER packets,
  LOAD table packets, and the colour and depth bases set in the buffer. It travels with the chain segment
  (`ChainSeg`, unit 7398) shifted by the segment's offset.
- **What invalidates it.** A split at a wait (the head and the rest are new buffers: the index is cut at the wait's
  offset); a host-built buffer (prefix, restored state: no index, the old walks run); the chain's own NOP-ing of a
  COND_EXEC tail (`ib_cond_past_end`); a `submit_now` retry after `-EFAULT`. Guest memory: the index is taken on the
  submitting thread at submit, the same moment the first of today's walks runs, so later walks that today see a
  newer table would see the submit-time one; the test build keeps the old walks and counts disagreements.
- **Size it first.** No lean per-part split of `submit_now` exists (audit Q1). Without it this is a medium-risk
  change with an unknown gain.

## 9. The "after acceptance" form (proposals 1, 3, 4, 7)

`kit/mkmca_final_backend.py <backend dir>`, applied to the ORIGINAL backend (it refuses the test form and a second
run). Dry-run step 6 builds it on a fresh copy and holds it against today's code: prefix hash `85ad885748f742af`,
submit-block hash `311f79940d9d07a8`, both equal to the unpatched code's; no `mca::`, no `BC5_MCA_`, no
`executed_offsets_of` left in the two files.

| Proposal | What the final form removes | What it cannot remove | Lines |
|---|---|---|---|
| 1 | nothing more: `mkmca_unit.py` is already the final form (two compile-outs, no word) | the first table read stays for tables of more than 4,096 pairs, which the second read does not cover | unit +10 |
| 3 | the copy of every main buffer into the staging image (`direct.cpp:1538`) for every job under the IB size limit | the same copy for a job over the limit: `ib_split` reads the executed image as one span (exp 0349) | part of `direct.cpp` +51 |
| 4 | `executed_offsets_of` (deleted; `survey()` gives its list for the main buffer and for nested pieces); the calls of `any_checked`, the main buffer's re-point walk and `has_draw_or_dispatch` whenever the buffer is plain | those three walks as the path for a buffer the survey calls not plain (a type-1 packet, a rewritten packet structure), and `has_draw_or_dispatch` for nested pieces | part of `direct.cpp` +51 |
| 7 | the byte-by-byte scan and the temporary `values` vector in `emit_prefix` | nothing | `full_state.cpp` +23 |

**Said plainly:** the final form reads and writes less (one copy of each main buffer; two full walks and one partial
walk per job, a third when the buffer has no INDIRECT_BUFFER; 28,672 flag bytes read eight at a time), but **it is
not fewer lines than today** (`direct.cpp` +51, of which 22 are `survey()`'s comment and struct; `full_state.cpp`
+23; `indirect_check` +6). If "uproszczenie" is read as "less code", proposals 3 and 4 do not meet it and only "fewer
reads and writes" holds; that reading is the maintainer's to make. Proposal 7 replaces one loop by another of the
same shape.

md5 of the final form (from main f6f7604a): `direct.cpp` `2b00920599c9d45374493bc8dee17aa2`, `full_state.cpp`
`1eea23e57864e53630152967bed9fbf6`, `indirect_check.cpp` `5fd0ce5896628c6b28e61304be30f478`,
`indirect_check.hpp` `3560dcdf30ee80bc8ce5c00fc1205fe4`.

## 10. Older rejections and the audit's "left out" list, read again under the new rule

Question for each: was it rejected only for "no gain", and does it leave the packets as they are?

| Item | Verdict then, quoted | Only "no gain"? Packets unchanged? | Now |
|---|---|---|---|
| exp 0367 C1, `emit_prefix` without the byte scan | "No measurable frame-rate gain." | yes; yes (3,027 prefixes identical) | **candidate; in this kit (proposal 7)** |
| exp 0367 C2, no tracker copy per dcb (`piece_check`, unit 10624) | "proven equivalent but costs only ~6 µs per DCB. It is not built." | yes; yes ("the same prefix in all 10,758 checks") | **candidate again**: one copy of four register files (28,672 slots with values) per dcb goes. Only the default prefix mode; "the non-default modes (pieces, CS prefix, sx) keep the copy". Not in mca1 or mca2: next kit |
| exp 0432 inventory: duplicate table read, throwaway probe, `emit_prefix` cut, tracker copy | "not built" | never tried | duplicate read: this kit (1c); probe: mca2 p2; the other two: rows above |
| exp 0438 p438, prologue merge | "p438 gives no gain, so it has no performance case for a bake" | yes for the verdict, but it is **not a simplification**: "It is a behaviour change" that copies the prologue's dwords into "one of 64 stable slots" and merges two kernel submits | stays out: more code and one more copy, and the job boundaries the kernel sees change |
| exp 0352, batched CP check | "correct ... but reaches only 0.27 % of the checked dispatches ... so it is not worth integrating" | no gain, but it **changes the packets** (another check form, "68 dwords a dispatch") | stays out: the rule needs the same bytes |
| exp 0438 s438, scan skipped on merge-only passes | "s438 is a small lever."; "s438 is dropped." | no: it changes WHEN first-written chunks are imported (a full scan "at least once a second" instead of four times) | stays out: the scan is how the host learns of a first write; a late import is a NOP-ed LOAD on the GPU (unit 14610-14612, run 29: "52 unmapped operands in the first frame DCB") |
| exp 0438 build 12, mapping index edited in place | "about 1 s per 420 s saved"; "The top session's condition (keep about 100 ms) **is not met by build 12.**" | no: it "runs the scan before the drain decision on every full pass" | stays out as built; a form that keeps the scan's place would be a new design |
| exp 0438 u438, `k1f412` walk outside the mutex | "does not show at the frame level" | yes; yes | not a candidate: it moves a walk, it removes none |
| exp 0438 e438 build 11; exp 0432 V; exp 0415 S2 (kept or incremental view list) | "refuted"; "still slower than off"; "saves nothing as built" | no: slower | stay out |
| exp 0432 A, anonymous check by events | "a regression" | no: 10.6-11.2 flips/s | stays out |
| exp 0415 `VMA_FAST`, `NAMES_FAST` | "show no effect"; removed by exp 0419 | yes; yes | **borderline**: fewer reads (a binary search instead of a walk per mapping; a name's class kept per name within the run) but each added a fast path beside the old one, so more code. A candidate only in a form that replaces the old path; not prepared |
| exp 0351, presenter's range invalidation | "It is parked again, with these numbers." (0.49 ms) | never built | stays: the invalidation is what makes the presenter read the frame the GPU just wrote; without it the host's cache shows the previous frame (F129, F131). It goes with the presenter itself (ADR 0017) |
| exp 0330 arm B, journal `DONTNEED` | "is harmless, but not shown to help" | yes; yes | not a candidate: it adds a call |
| exp 0379 / 0412 zero-page skip | F818 "unsound by design" | no | stays out: GPU hangs ("3 in 19 arms with the skip on, 0 in 10 without") |
| Audit left-out: DMA snapshot (unit 14901-14916) | exp 0448 row 24 "suspect, weak" | - | **stays: prevents a real bug**, F146/F172: "its menu text and UI images then show other uploads' data"; exp 0448's proving run decides, not this audit |
| Audit left-out: flat chain copy on compute rings | exp 0448 row 23 "unknown" | - | **stays: prevents a real bug**, exp 0439 fl439: "the first dispatch after a chain on a compute ring never finished"; never explained |
| Audit left-out: soft-CP replay walk after the fence | exp 0448 row 9 | - | **stays: needed**, it raises the events and does the packets the filter took out (INT_SEL cleared, ADR 0005 §3); its waits are exp 0448's |
| Audit left-out: the filter's copy (copy 1) | F27 | - | **stays: prevents a real bug**: an unmapped operand reaching the GPU is a fault and a reset ("a GPU page fault on the BC-250 ends in a reset that takes the machine down") |
| Audit left-out: the chain copy (`chain_append`) | ADR 0010; exp 0125 "Negative ... as such" for fewer submissions alone | - | stays: not a bug guard but the joined submission itself (F210); it goes only if buffers are submitted in place, which the filter's rewrite forbids today |
| Audit left-out: mapping rebuild by diff (exp 0432 X) | "by diff 0, the old way 5,122" | never taken, so never judged | open, not a "no gain" case: unreachable while the K1r cover forces the full rebuild |

New candidates this reading adds: **C2** (tracker copy per dcb). Everything else is either in a kit or stays for a
named reason.

## 8. What I did not verify

- The box's export of the backend and the box's unit (no box access): md5s and anchors are checked against the
  laptop's main only.
- A whole compile of `direct.cpp` and of the unit, and any GCC warning.
- Assumption A1 line by line in `state_stack.cpp` and `shadow_labels.cpp`.
- Any real title stream, any timing. No number in this file is a measurement of the kit.

## Added 2026-12-01 (for the box)

- `mkmca_final_backend.py --cuts=3,4,7`: a cut that failed its compare run is left out by not naming it. Dry-run
  step 7 builds every choice (3 / 4 / 7 / 3,4 / 3,7 / 4,7) and holds each against today's code: one hash each.
- `standin_direct.py` now takes the original `direct.cpp` too, so "today's code" is hashed by the same program.
- Both kits on the unit after bake 0448b (787ab0d3): `out/dryrun-laptop-787ab0d3.txt`, PASS (seven steps).
- The maintainer on "less code?": the cuts need not shrink the code, they must lower the reads and writes; the
  "said plainly" paragraph of section 9 stays as a record of the line counts, not as an open question.
- The chain and the bake kit: `notes/mcabox/`.
