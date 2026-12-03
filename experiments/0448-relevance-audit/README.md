# 0448 — relevance audit: what the findings of 11-22 to 11-27 make of the code we carry

**Status: phase 1 done (2026-11-27). Reading only: no box access, no build, no run, no change outside this
directory.** Phase 2 (proving runs, removals in a bake) starts only on the top session's word.

## Question

Between 2026-11-22 and 11-27 four root causes were found:

1. a CPU replay of the title's command buffers ran behind the GPU, overwrote GPU-written timestamps and rolled label
   values back (the replay rule, patch `0004-bc5-replay-rule.patch`, bake 0439t);
2. a game's own `fakelib/` modules win over BC5's re-creations;
3. kernel-side causes of stalls (VA REPLACE holes and the page-table sync, compute rings not pinned per guest queue;
   exp 0443's module patches, the ten-ring module);
4. per-title default rows are defects (`kTitleDefaults` goes in the next bake).

Which parts of the emulator still make sense after them? Where is work done for nothing? What other junk does the code
hold? Which open lines of work are no longer worth their time?

## Setup

- **Tree.** The deployed emulator was rebuilt off-box in a scratch directory: KytyPlus `f266548` plus
  `backend/kytyplus-patches/series` (0001, 0002, 0003) of main `2ecf8015`. Its tree diff is `5440a94c`, equal to
  `backend/kytyplus-patches/TREE-DIFF`. Patch 0004 (from branch `exp/0439-third-title`, `bake/main/`) was applied on top.
  **Every `AGC:n`, `SD:n` and `src/...:n` below is a line of that tree** (series + 0004), not of a patch file.
- **Short names.** `AGC` = `src/libs/bc5LleAgc.cpp` (17,527 lines); `SD` = `src/bc5/switch_defaults.hpp`;
  `D` = `backend/src/direct.cpp`; `P` = `backend/src/policy.cpp`; `L/` = `tools/scripts/launchers/`.
  `play-<T1>.sh` and `<T1>-route.sh` stand for the two scripts whose file names carry the first title's name.
- **Inventory.** A script listed every switch word (306) with its readers, its default table and its launcher mentions.
- **Readers.** Four read-only sub-agents gathered rows (backend waits and duplicates; lean leaks and dead code;
  launchers, scripts and documents; open lines and branches). This session read the soft CP, the replay rule, the
  completion and recovery path, the flip path, the wait bounds and the defaults header itself, and spot-checked the
  sub-agents' strongest claims in the code.
- **Evidence marks.** `v` = the lines were read by this session. `s` = read by a sub-agent only. `u` = unverified.
- **Built on, not repeated:** exp 0442's audit of the default rows, the two switch-removal lists of 11-01 and 11-02,
  the shared lessons list, `docs/HANDOFF.md`, `docs/PHASES.md`.

## The caveat that governs sections A and D

`bake/RECORD-0439t.md` of exp 0439 (lines 46-98, v) records, for the **shared** tree:

- the replay rule changed nothing measurable (third title, Performance: 25.34 / 26.38 flips/s with the rule against
  25.99 / 25.93 without; the first title equal);
- the candidate's normal run had 273 soft-CP timeouts in 180 s, **all in replays with marks set**, which the rule does
  not touch;
- the gain of 11-27 was measured on the private kit, whose own paths made the no-marks replays.

So finding 1 is proven on the private kit. Whether its class occurs on the shared layout is unproven until the census
that record names is run (one shared normal run per mode, about 8 minutes). **No row below calls a guard removable
because of finding 1 alone**; each names its own count or on/off run, and the census is run E0 of the plan.

## Result

Ranking: (what removal buys × confidence) ÷ cost of proof. The first 30 rows of sections A to C are full rows, numbered
by rank across the three sections; the rest are short lists. Verdict words: **dead** (no code path reaches it),
**redundant** (another piece does the job), **harmful** (it does what a finding names as a cause), **suspect** (its
reason may be a symptom of a found cause; a run decides), **needed**.

### A. Changes whose reason is gone or weakened

| # | What it does (evidence) | Why it was added | What changed since | Verdict | Proving test | Buys | Risk |
|---|---|---|---|---|---|---|---|
| 4 | `BC5_DIRECT_SHADOW_LABELS`, a per-title row (SD:252 v). A label a GFX buffer both writes and waits on gets a host slot in the job scratch; the wait reads the slot (D:1351-1365, 1495, 1520 s) | exp 0341, F414/F360: a foreign value stored over a self-sync label held the GFX ring | A CPU replay writing labels behind the GPU is such a writer (finding 1). It does not explain F360's float | suspect | No build. Second title, normal, RT on, fight route: `=count`; the close line's "third value" count must be 0; then `=0` on the same route. Other titles `=count` once | One buffer walk and up to 64 slot writes per GFX job; a title row gone | A label hold on the GFX ring if the store still exists; the count run shows it first |
| 5 | `BC5_DIRECT_GPU_CHECK_PRODUCT`, a per-title row (SD:251 v). CP staircase refusing an indirect dispatch with x > 2^16 and y or z > 1 | exp 0341, F414/F415 (F403's runaway grids) | The staircase is passed only for GFX-ring jobs (D:1441 `&& !comp`, v). Since way 2 the acbs run on compute rings, where the grids were recorded; F848/F859 fixed one source | suspect, mostly idle | No build. Second title, normal, RT on, fight route with `=count`: "N of M checked jobs refused" must be N = 0; then `=0` | 9 dwords per checked dispatch; a title row gone | N > 0 names a dcb-side source: record it, do not keep the guard as the answer |
| 6 | `BC5_DIRECT_AMM_PRT`, a per-title row (SD:250 v). A fixed 64-GiB window mapped as PRT at open (AGC:2013 s); every mapping inside it is then made with VA REPLACE (D:91-101, 1067 s) | F257/F260: write faults on sparse pages the title never backs | Finding 3 names REPLACE operations in the stall cause; this row is the only default-on switch to them, for one title; the console question of 0442 is still unsourced | suspect | No build. Second title lean, `=0` against `=1`, same route: GPU write faults in the window, stall count, frame gaps. Other titles `=1` against unset | Either a universal rule (window read from the title's own reservation) or the row gone | `=0` may fault at once (F257): run it on a normal build first |
| 9 | Soft-CP waits that give up and go on (AGC:1074-1123 v): a replay polls a label until 8 ms (`bc5-cq0`, AGC:14209-14212, 14340 v) or 2 s, logs "timed out, continuing" and executes the packets behind the wait | Soft CP; bound from exp 0343 (F415: a 22-s hold was eleven 2-s polls) | 0004 skips the wait only for a dcb with no marks (AGC:1075, 1397 v). Replays with marks and acb replays still wait and write: the 273 timeouts of the caveat. A replay runs after its job's fence, so it has nothing of its own to wait for | harmful class, still live | Run E0 (census, no build): timeouts by "marks empty / set" and by kind. Then a build where no replay waits on or writes guest memory the GPU ran; proof = 0 timeouts, pictures and flips unchanged on three titles | Up to 8 ms per unmet wait on a completion thread; the roll-back class closed for every buffer kind | A packet the filter dropped (so the GPU never ran it) still needs its effect: the build must separate "GPU ran it" from "host must serve it" |
| 10 | Game-thread wait at a dcb's cross-queue wait: 50-us polls up to 8 ms (2 s on other threads), then the buffer "goes on without it", or the head is submitted and the tail waits again behind a full prefix (AGC:9930-9968 v); "cycle broken" after 40 polls (9931-9945 v) | run 124, exps 0132 and 0428: one ring could not resolve a cycle | The decision is the host's because the filter drops every memory wait the buffer does not write itself (P:529-545 v). Exp 0443's target keeps the wait on the GPU | suspect (a time bound, not console behaviour) | E0 counts "cycle broken", `g_full_failed`, given-up waits per run. Removal needs the pinned module, a backend build (`kComputeRings` = 4 is hard-wired, s) and a filter that keeps waits; proof = 0 GPU timeouts over the three titles' routes | Up to 8 ms of game-thread time per unmet wait; one submit and one prefix per split | On the stock kernel a kept wait can block a shared ring (exp 0443 section 6): not removable there |
| 11 | Flip-label wait served on the CPU: wait while that buffer's flip is queued, at most 100 ms, then **the host clears a label still set** (chained pieces AGC:15129-15146 v; top-level form AGC:9740-9743 s) | exp 0069; exp 0439 vl439 (the film noise was a flip-label race) | A CPU write into a label plus a time bound is the class finding 1 names; exp 0439 lists these waits as "the same hazard class, open" (README 5502-5505 v) | suspect | No build for the piece arm: `BC5_0439_FLIP_LABEL_PIECES=0` against default on the first and third title, normal build, the clear counter and the picture. The top-level arm needs a build (EOP flip, row 13) | Up to 100 ms per wait; a CPU label write gone | The film noise returns with `=0` unless the flip itself completes at the marker |
| 12 | Bounded polls of the cross-queue fix: 2 ms (F10 pending), 50 ms (F16, F18) (AGC:8799-8910 v) | exp 0430, F848/F859: a wait passed on a label still holding the last frame's value | Host-side order keeping; GPU-side waits on pinned rings make the pending-writer question moot | needed on stock; suspect on the pinned layout | E0: count how often each bound runs to its end (the normal build's F16/F18 counters). Removal with row 10's build | Polls of 20 us on the submit path | F848's hang class (BVH blocks overwritten) if removed without GPU-side waits |
| 13 | Flip paths. `SubmitEopFlip` is "treated as a CPU flip" (AGC:17267-17268 v): the game thread polls every 50 us until all fences and replays are done (`drain`, AGC:14380-14386 v); with `BC5_DIRECT_FLIP_DEFER` the flip is posted behind the jobs instead (17283-17333 v). The word is 1 for every title in `L/bc5-run.env.in:23` and unset for the second title in `L/play-pkg.sh:55-56` (s) | exps 0024, 0025, 0069, 0070 | The private kit has the console's form (the flip completes at the title's marker, exp 0439 README 4800-4822); a launcher choosing per title is a defect by finding 4 | redundant forms; the launcher split is a defect | No build: `BC5_DIRECT_FLIP_DEFER` both ways on each title, lean, flips/s and picture. The end state (EOP flip, one form) needs the private kit's port | The frame's tail on the game thread; one flip form in place of three; a title-keyed launcher line gone | The EOP flip halves the third title's rate until the decompress is a GPU job (0439 README 4805) |
| 14 | Timestamp scale: a per-title `RenderScale` entry multiplies every DATA_SEL 3 timestamp of a finished job from the CPU (AGC:14095-14121, 14310-14316, 15923, 17462 v) | exps 0046, 0047, 0115: "does the title's dynamic resolution follow its timestamps?" | 11-27 answered it: the title sets its load from the GPU's timestamps, and a host that rewrites them was the defect (0439 README 5459-5509) | harmful when set; dormant at 1 | Read the box's input configuration for any entry other than 1 (no run). Then remove in a build; proof = det test, no behaviour run | A CPU write over GPU-owned words gone; a per-title configuration key gone | None if no entry is set (u: the box was not read) |
| 15 | Ring gate: an acb whose cross-queue wait is unmet stays in its queue; after 10 s the host "proceeds" (AGC:1511-1553 v) | run 46: the console's blocking compute queue, on one ring | With pinned rings the GPU queue blocks by itself | needed on stock; the 10-s release is a time bound | E0: count "unsatisfied for 10 s, proceeding" lines (expected 0). If 0 over all routes, delete the release in a build | A recovery branch gone | None if the count is 0 |
| 16 | R3 wait-idle gives up after 2 s (AGC:16555-16570 s); `BC5_R3_WAIT_IDLE` forced on (SD:87 v) | exp 0405; the bound exists because "a replay's label poll can hold a queue" | Row 9 removes the replay's poll | suspect (the bound only) | With row 9's build: count give-ups, expect 0 | A time bound gone | Low |
| 22 | Ring move: `chain_flush` + `wait_idle(2 s)` when a busy guest queue is given another ring (AGC:6653-6657 s) | exp 0428 iteration 2 | Exists only because queues are not pinned (finding 3) | suspect | Pinned module: assert the move counter is 0, then delete | Up to 2 s per move; the busy-queue map | Needs the module; not on stock |
| 23 | Flat chain: a top-level chain copied into one flat buffer on compute rings (D:1260-1274 s; `BC5_DIRECT_IB_CHAIN_FLAT`, SD:148 v) | exp 0439 fl439: the first dispatch after a chain on a compute ring never finished; never explained | An unpinned ring index re-picked when idle (exp 0427) is a plausible cause | unknown | No build, pinned module: `=0` on the third title's start | One copy of the chain per compute job | The start-up hang returns |
| 24 | DMA snapshot: every dcb DMA_DATA source of 4 KiB or more copied into a ring BO at submit (D:1317-1323, 350-464 s; SD:191 v) | exp 0122, F146/F172: the title rewrote its staging "before our jobs run" | A job that runs late is what findings 1 and 3 remove; on the console the copy runs when the queue reaches it | suspect, weak | No build: `BC5_DIRECT_DMA_SNAPSHOT=0` on the second title's route after the stall causes are fixed; picture and faults | A memcpy of about 720 KiB twice a frame (F146); 8-64 MiB of ring BOs | F172's corruption returns |

Short list, section A (same verdict words):

- `-EFAULT` resync: a full mapping sync, then one more submit (AGC:15859-15870 s). A retry from the userptr era:
  unknown; count its journal line first.
- Remember-unmapped's 2-s rule (AGC:14915-14921 s; SD:187): a time rule standing in for a state rule: needed as cost
  control, make it event-based.
- `BC5_DIRECT_DMA_SYNC_MEC` (D:1409-1412 s; SD:152): its own comment says the claim has no source: unknown, cheap,
  keep until a source or a count says otherwise.
- `BC5_DIRECT_WAIT_MS` (AGC:11081-11098 v): the host's completion bound as a word; its only consumer is the fault
  record: a time bound, set by nothing: delete the word, keep the constant until the kernel decides.
- The anonymous-unmap wait (AGC:4545 s) still waits for the GPU although the other unmap path does not: unknown why.
- `fire(GFX_EOP_EVENT_0)` on every graphics EOP (AGC:491-495 v) carries a TODO(verify); with `BC5_DIRECT_AGC_EOP_IDENT`
  on (SD:149) the whole older `fire_eop` path (AGC:485-497, 1165-1167, 1181-1183 v) is the branch not taken: redundant.
- `BC5_R3_TS_100MHZ` (AGC:888-893, 998-1003 v): the soft CP's own timestamp writes. With row 9 done no replay writes a
  timestamp the GPU wrote; what is left serves packets the GPU never ran: needed, narrow.

### B. Duplicated mechanisms

| # | Job | The pieces (evidence) | Which stays | Proving test | Buys | Risk |
|---|---|---|---|---|---|---|
| 17 | The compute registers in front of a graphics buffer that dispatches | `BC5_DIRECT_CS_PREFIX` (AGC:7738-7745 s; SD:192) and the acb state restore (AGC:8380-8392 s; forced, SD:30): the same register range under two gates | The restore | No build: second title, RT on, `BC5_DIRECT_CS_PREFIX=0`: no instruction-fetch fault (F321's signature) | One SET_SH_REG run per such buffer; one word | F321 returns |
| 18 | Order CP DMA against later work | `dma_idle` at a GFX buffer's end (D:1456-1460), DMA_SYNC before a dispatch (D:1417-1422), `_MEC`, `_LABEL` with its own buffer-end wait (`ds0439.hpp:83-85`) (all s) | `dma_idle` + DMA_SYNC (+ `_MEC`) | No build: `BC5_DIRECT_DMA_SYNC_LABEL=0`, three titles, the indirect-dispatch faults of exp 0439 must stay away. The double CP_SYNC at a GFX buffer's end needs a build | 7 dwords per job; one word | Low: GPU-side and cheap either way |
| 19 | Wait for the GPU before mappings go | `wait_jobs` / `wait_idle(2 s)` (AGC:14398, 4032, 4545), the lazy-release confirm (AGC:3302-3305), the kernel-ordered clear under `BC5_DIRECT_UNMAP_NOWAIT` (AGC:2063-2065, 4027), the backend's `flight_mu` (D:913, 1079, 1095) (all s) | Kernel ordering + `flight_mu` | Count busy unmaps and faults over a memory-heavy route (normal build), then delete the two unreachable waits in a build | Up to 5 fence waits per unmap pass | The exp 0432 hang that kept the word readable is not explained yet |
| 20 | Catch junk indirect arguments | The host's submit-time check with dropped offsets (AGC:15237-15250, 15384 s; its comment at 15290-15295 says it reads stale values), the CP check (D:1435-1455 s), the product staircase (row 5), the MEC routing (AGC:6671-6676 s) | The CP check: it runs on the GPU at execution time | Normal build: count host drops per reason with the CP check on; 0 for based dispatches means the host arm goes | A walk and a decision on stale values per submit | A dropped draw the CP would have passed is a picture defect today |
| 21 | Copies of one buffer per submit | Flat chain copy (D:1266), filter output (D:1324), CU-table copy (D:1349), CP-check copy (D:1439), assembly image (D:1509, 1542), copy to the uncached scratch (D:1642); host: MEC rebuild (AGC:15634), flat-aperture rebuild (AGC:15712) (all s) | Image to scratch (exp 0027 needs it); stages can write into the image | Det test, no box: byte-compare the scratch of a recorded buffer set before and after merging stages | Up to five memory passes per submit | A filter bug; the det test is the guard |
| 28 | Twin headers | `start_state.hpp` differs between `backend/include/bc5` and the tree (3 hunks); the unit test checks the copy that does not ship. `acb_restore.hpp` is included only by its test while AGC:8384-8446 hand-copies its logic. `gc_trace.hpp`, `pad_audio_route.hpp` are identical pairs (all s) | One copy each on one include path | Compile AGC against the backend's header, compare objects (build, no run) | Tests that test what ships | None |
| 29 | Launcher blocks | `L/play-<T1>.sh:69-136` and `L/play-pkg.sh:84-144` hold the same mount helpers, cleanup and restart loop; the lean preamble exists three times; `pad-volume.sh` exists twice, byte-identical (s) | One launcher (row 26) | Dry run to the emulator's exec for each title, then one smoke each | About 60 lines; one place to fix | The shortcuts are the maintainer's: his word first |

Short list, section B:

- Where a wait is decided: kept GPU wait, CPU poll, late split, soft-CP replay, R3 wait-idle, flip-label wait, kernel
  CS dependency, shadow slot: eight places (rows 4, 9-12, 16). The GPU wait stays; the CS dependency is the bridge.
- Which ring a buffer goes to: the busy-queue map (AGC:6613-6660), the MEC refusal re-ask (6668-6702), an ignored word
  (6704-6710), the backend's range check (D:1233), the kernel's own re-pick (s). One table after pinning.
- Whether a buffer is split: the wait split (row 10), the late-split rule (AGC:9803-9830 v), chain flush points, and the
  size split (`ib_split`, D:1613-1640 s). Only the size split is a kernel limit and stays.
- The system prefix: draw prefix mode, CS prefix, acb restore, PREFIX_CHAINS, `start_state.hpp`, the state-stack
  emulation: six places (s). One rule: every graphics buffer starts from the graphics queue's tracked state.
- Three default tables with the same semantics (`kSoft`, `kGeneric0442`, and `kFixes`/`kDefaults` forced): fold the
  first two (SD:162's reason, two bakes in either order, is over).

### C. Junk

| # | What (evidence) | Class | Why it can go | Proof | Buys | Risk |
|---|---|---|---|---|---|---|
| 1 | Recovery after a fence timeout: 12-s sleep, device reopen, state rebuild (AGC:11419-11460 v), the `g_recovering` gates (AGC:14239, 14881 v), the label-reset family `m11` (AGC:4741-4783, 9295-9440 v) | dead | `fr412_record_and_exit` is `[[noreturn]]` (AGC:11249 v) and runs whenever `BC5_FAULT_RECORD` is unset (AGC:11138-11141, 11418 v); the word is in `kIgnored` (SD:210, unset at 373 v). `m11_on` returns a constant false (AGC:4755-4759 v) | Build + det tests; no behaviour run | About 250 lines; "no recovery" true in the code, not only in a default | None: unreachable |
| 2 | The memory guardian except its ledger (AGC:4926-5522) | dead | `cfg()` passes eight null pointers; its own comment: "dead until it is cut" (AGC:5303-5308 v) | Build + det tests | About 500 lines | None |
| 3 | Acb-inherit modes and their caps (AGC:7837-8230) | dead | The mode's environment pointer is a literal `nullptr` (AGC:7926-7934 v) | Build + det tests; check which helpers the CS prefix shares (u) | Up to 350 lines | Low |
| 7 | Seven exp-0380 arms in the backend: zero, force-start, yz, args copy, args write-back, args flush, flush draws (D:112-135 v; `indirect_check.cpp:86-87, 159-205, 281, 351-375` s) | dead | Declared false / off and never assigned (grep: only `= false` at D:748 v) | Build + the backend's unit tests | About 200 lines; a simpler CP-check signature | None |
| 8 | Diagnostics compiled into the lean build. Of AGC's 17,527 lines about 500-570 sit inside `#ifndef BC5_LEAN` (v); the rest is gated at run time by `BC5_DIAG_ENV` being null. In lean: fast-launch crumbs and catchers with seams (AGC:11543-13532), exp 0412's catchers (3326-3513, 3717-3805, 5722-6148, 6244-6450), draw journal and dumps, timeout layout and probe (13570-14120), map records (2464-2800), journal machinery (1696-1934) with 297 call sites, frame stat / profile / load stat (14122-14530, `load_stat.hpp`), 73 `extern "C"` test seams (s) | lean leak | The rule since 11-15: the lean build compiles every diagnostic out with its code | Lean build; `strings` and size of the binary before / after; lean A/B on three titles | About 6,000 lines out of the lean binary; fewer static atomics and clock reads on the hot paths | A mechanical bake over one large file: do it by tag, with the det tests |
| 25 | The backend has no lean form (0 occurrences of `BC5_LEAN` in `backend/src`, v): one archive for both builds. About 20 `now_ms()` reads per submit in D and about 10 clock reads per submit in AGC feed only stat and journal lines (s); the register catcher (`reg_catch.cpp`), the draw-args journal, the shadow-label count compare stay compiled (s); about 160 start-up `fprintf(stderr)` statements print in lean (s) | lean leak | Same rule | A lean backend archive (build option); lean A/B | About 30 clock reads per submit; a quiet lean start | Two archives to keep in step |
| 26 | Launchers that decide per title: `L/play-any.sh:51, 114-125` routes one title id to one script and every other title to the first title's (v); heap-name lists per title (`L/play-pkg.sh:52, 54`; `L/bc5-run.env.in:9-10` gives every other title the first title's lists, s); a module-pack path pointing at the first title's `fakelib` for every title (`L/bc5-run.env.in:14`, s) although the loader takes a game's own `fakelib` itself (`src/loader/runtimeLinker.cpp:2689-2706`, s); the title-keyed pack test (`L/play-any.sh:145-149`, s) | title-keyed | Findings 2 and 4; the standing rule that launchers hold no title tests | Dry run through each script to the exec; one smoke per title; the heap lists go only with the run-time import rule (D1 row 30) | One launcher path; about 150 launcher lines | The shortcuts are the maintainer's: his word first |
| 27 | `kTitleDefaults` and its machinery: the table (SD:247-253), `GamePathOf`, `TitleIdOf`, `ReadSmallFile`, `DetectTitle` (SD:256-308), `kTitleForced` (empty) and `TitleForced` (SD:310-319), `ApplyTitle` and the `KYTY_BC5_TITLE_DEFAULTS` reader (SD:321-332, 389-398) (v) | title-keyed; partly dead now | Finding 4; `kTitleForced` is empty today | Rows 4-6 settle the three rows; then a build | About 150 of the header's 401 lines | None beyond rows 4-6 |
| 30 | Experiment gates that have had one value in every build and launcher since their bake: `BC5_0438_EARLYREG`, `_PLWCV`, `_INFLIGHT_NG`, `_OPEN_NG` (AGC:317-347), `KYTY_BC5_0438_A1`, `_A1P` (`src/kernel/memory.cpp:1802, 2117`), `BC5_DIRECT_0438_A2` (D:223), `BC5_DIRECT_0442_CS_SKIP`, `_GC_NOCOPY`, `_SNAP_GROW` (AGC:7794; D:669, 671), `BC5_DIRECT_SLOT_GROW`, `_SLOT_PREALLOC` (D:562, 637), `BC5_DIRECT_UNMAP_NOWAIT`, `_ANON_THREAD`, `_REFUSED_ENDS`, `_MAPS_FAST` (AGC:2064-2090), `BC5_0439_FLIP_LABEL_PIECES`, `BC5_DIRECT_FLAT_APERTURE_PIECES` (AGC:15133, 15117), `BC5_GUARD_K1R` (AGC:3546, a fix read through the diagnostic macro) (inventory v, bodies s) | one value | No launcher under `tools/scripts` sets any (inventory); each keeps an old path alive | Per word: delete the gate and the old path in a build; the old `memory.cpp` vector tables and D's exact-size slot path are the larger ones | 19 words; the old paths (size u) | A word still set in a private launcher on the box (u): grep there first |

Short list, section C:

- **Dead (unreachable; build only).** Port pack 1's old paths: `BC5_P1` is constant true (`src/bc5/ports_pack1.hpp:91-97`
  v), about 50 call sites keep a path that "can never be taken" (s). The readers of nine `kIgnored` words, unset at start:
  AGC:6707, 7713, 11140, 14210; `libAmpr.cpp:2606, 2626, 3155`; `audio.cpp:475, 748`; `atrac9_decoder.h:440`;
  `libNpCppWebApi.cpp:1091` (inventory v); `prefix_all()` is therefore always true and its tests constant.
  `BC5_GUARD_FORGET` and `KYTY_BC5_SWITCH_DEFAULTS` have no reader at all; `forget_step` (AGC:5256-5279 s) is
  unreferenced. The zero-scan hooks left by exp 0442 (AGC:3403-3512 s). Map-rule and PRT-background remnants
  (AGC:1969-2011 s). `rl412::on()` (AGC:9308-9314 s). The set-buffer test hook (`src/bc5/setbuffer_test.hpp:4`,
  `libAmpr.cpp:3206-3292` s). Four unused helpers of `src/bc5/sync_fast.hpp` (s). The PFP_SYNC_ME inserter (D:1377-1395 s)
  and the legacy nested-buffer survey (D:1480-1491 s), both skipped by today's defaults. `set_ring_deps` (D:1776 s) has
  no caller. Soft-CP catchers REWIND, DROP, SUBMIT_EOP_EVENT are constants false (AGC:573-575 v).
  `BC5_DIRECT_0438_A2_CHECK` is behind a build option the shared archive does not set (D:224-245 s). The forced tables'
  off branches (`kFixes`, `kDefaults`: about 35 words, 15-40 lines each, s) are reachable only through
  `KYTY_BC5_DIAG_UNFORCE`.
- **Off and unused since their experiment.** `BC5_DIRECT_VIEWS_KEPT` (AGC:2084, about 220 lines), `BC5_DIRECT_MAPS_DIFF`
  (2096, about 125), `BC5_DIRECT_ANON_EVENTS` (2069), `KYTY_BC5_ANON_SYNC*` (4385-4510, a compare thread), `BC5_DIRECT_
  EAGER_GPU_WRITE` (2418; the next bake's rule replaces it), `BC5_0439_PASS_CONTEXT_CONTROL` (D:1304),
  `BC5_DIRECT_SKIP_PGM` (15438: a list of program addresses is per-title data), the kGone report loop (SD:198-204,
  365-372) (s).
- **Lean leaks, small.** The maps check thread reads `/proc/self/maps` every 5 s, "counts only" (AGC:2475-2484 v; lean
  mode u). The hang dump still calls a container helper that fails on the host (AGC:11070 s).
- **Title-keyed, small.** A quoted title id decides a warning in the settings tab, with a game name in the visible text
  (`src/graphics/presentation/settingsOverlay.cpp:855-858` s). One heap name a title chose is always imported whole and
  taken out of the lazy list (AGC:2311-2320, 2392-2400 s): a name rule, to be replaced by the run-time rule.
  Title ids and a game name in comments: SD (4 lines), `libNpCppWebApi.cpp`, `title_settings.hpp`, `memory.cpp`,
  `libSaveData.cpp`, `ports_pack1.hpp:5`, `libAmpr.cpp:3151` (s).
- **Launcher and script leftovers** (s). `KYTY_BC5_APR_READAHEAD` exported by `L/play-<T1>.sh:58-62` (the word is in
  `kIgnored`); `BC5_DIRECT_CHAIN` and `BC5_GC_MODE` set again although `kSoft` sets them (`L/play-<T1>.sh:53-57`,
  `L/bc5-run.env.in:7`); comments for words that are gone (`L/bc5-run.env.in:24-27, 32-34`; the OSD and MangoHud
  comment blocks); `BC5_CPU_SAMPLER` names a script that no installer installs (`L/play-pkg.sh:75`); the installed
  env template records the pad and journals every normal run (`L/bc5-run.env.in:29, 31`); the module-pack code of
  `bc5-install.sh:197-260` returns early unless a re-creation is turned off; container wording in six scripts and the
  directory names `backend-ubuntu`, `bc5-tools-ubuntu`; `<T1>-route.sh` is a title script among the general tools;
  "patches 0001 and 0002" in `bc5-build.sh:7` and `bc5-install.sh:28`; `test-kytyplus-tree.sh` and
  `L/test-mount-live.sh` have no caller and CI runs no script test; `lean-session.sh:28` points at tests that are not
  under `tools/scripts`.
- **Repository leftovers** (s). `backend/rpcsx-patches/` and its CI job (a network fetch for a reference-only
  project); `backend/experiments/userptr-min` (predates ADR 0006) and `piece-check` (serves ADR 0008, whose word has
  no reader) are built in every bake.
- **Stale comments in code** (s, 25 strongest). AGC:529-535, 674, 696, 763 (soft-CP items as switches); 1952-1957,
  2001, 2171 (map rule); 2233, 2269, 2281, 2293, 2370, 4312, 4314 (learned regions); 2402; 2411 (EAGER as a kSoft row);
  4741-4747; 4927-4953 (eight guardian switches); 6451, 6609, 7579, 9512, 9747, 15379 ("one ring"); 7837; 8300, 8309,
  8386 ("off by default" for things forced on); 8489; 9305; 12736, 12779; 14996 (a run-time line naming a word that is
  gone); 15256-15259. D:221. `ds0439.hpp:6-8` names words the code does not read. SD:3-9, 25-26, 31-32, 83-84, 130,
  140, 189, 194, 211, 216, 229-240, 249 (v).
- **Documents that contradict the findings** (lines only, s unless marked).
  - `CLAUDE.md:61, 72, 73, 76, 77, 79, 81, 85`: the container build, "0001, 0002", `KYTY_BC5_SWITCH_DEFAULTS=0`,
    guard words that are gone, removed switches described at length, "fakelib counts as a pack", "re-picks among 7".
  - `README.md:53, 186, 237`; `PROMPT.md:58-62, 70, 150-161`.
  - `backend/kytyplus-patches/README.md:4-5, 12-25, 15, 31, 37-45, 64-77, 131-132, 180, 297, 366, 388-390, 596-598`.
  - ADRs: 0001:9; 0005:44, 49, 52, 160; 0008:3, 13; 0009:7, 12, 31, 105, 121, 144; 0010:3, 5; 0011:12, 52, 75, 80;
    0013:3; 0015 title and :8, 38, 79 (superseded by its own amendment at :90).
  - `docs/HANDOFF.md:5, 7, 12, 13, 16, 74, 545, 850, 916, 932, 957, 983, 987, 989, 992, 1018, 1074-1075`;
    `docs/PHASES.md:5, 99, 103, 107, 110, 113`.
  - exp 0439's README line 5092 calls route 4 the universal answer; exp 0443's README line 2414 records it dead.

### D. Lines of work, open or planned

Verdicts: **needed**, **superseded** (by which finding), **unknown** (with the cheapest test), **defer**. Evidence by
the sub-agent's reading (s) of the named lines; this session read exp 0439's README 5274-5544 and the bake record (v).

| # | Line | Recorded at | Verdict | Cheapest test, or why |
|---|---|---|---|---|
| 1 | Counter waits that time out (Q49, F932) | HANDOFF 992, 13 | unknown, partly superseded | Run E0: timeouts by "marks empty / set" |
| 2 | Replays with marks (compute-ring slices, CPU-served piece waits) | 0439 README 5502-5505; bake record 97 | needed | The GPU-side wait is the console form (row A9) |
| 3 | Census of no-marks replays on the shared builds | bake record 74-80 | needed | 8 min; decides how much of A is real on the shared layout |
| 4 | The Ray Tracing page-fault hunt with dumps | 0439 README 5475-5481 | superseded (1) | 0 timeouts and no fault in 3 runs with the rule (5518-5523); the pinned repeat is left |
| 5 | The mid-run stall on the pinned layout | 0439 README 5425-5457 | superseded (1) | 0 stalls in 18 pinned runs |
| 6 | The CPU-blindness line, stack samples pending | 0439 README 5377-5392 | superseded | Refuted by the watch (5404-5406) |
| 7 | REL_MEM, REL_POL, LABEL_UC, blanket MTYPE words | 0439 README 5274-5304, 5393-5398 | superseded | Each refuted in the record: delete, do not port |
| 8 | The whole-line write-back test arm | 0443 README 3818-3824, 4081 | superseded | The mapping-type line is refuted as a cause |
| 9 | TS_KEEP and REPLAY_OBSERVE as words | bake plan 21-38, 92-93 | superseded | Folded into the rule; OBSERVE breaks video-out |
| 10 | The rule's guest-address bound (a constant) | bake plan 59-60 | needed | Small; a constant bound is not the final form |
| 11 | Exit drain and ladder (the host writes label ladders at exit; holds bounded 2 s) | 0439 README 5329, 5359-5375, 5493-5497 | unknown | N pinned exits on the rule build with the drain off: it writes GPU-owned words, and the jobs it fights may have been the roll-back class |
| 12 | The present waits for the decompress callback, bounded 2 s | 0439 README 5490-5492 | unknown | A time bound; the design item (decompress as a GPU job) is the fix |
| 13 | EOP flip at the title's marker | 0439 README 4800-4822 | needed | Console behaviour (row A13) |
| 14 | XQ_HOST and the unbuilt ordered-queue form | 0439 README 3726-4305 | superseded (3) | The pinned layout's GPU-side order replaces it; it broke the first title's flip-label order |
| 15 | The pinned layout as shared code (run-time ring count, raw ioctls above 8) | next-bake scope 25; 0443 README 33.44 | needed | The backend is hard-wired to 4 compute rings (s) |
| 16 | The arm-c host hold, one frame late | next-bake scope 23; HANDOFF 7 | unknown | Third title on the current shared tree without the word, picture check |
| 17 | The boot-time pin trial (Q44, F917/F918) | HANDOFF 16, 987; PHASES 107 | superseded (3) | The ten-ring module is built and booted; the permanent install is the maintainer's |
| 18 | Kernel patches 0001, 0003, 0006, 0007, 0008 | 0443 README 3716-3740 | needed | The base of the accepted layout |
| 19 | Kernel patches 0004/0005 (serving GPU write faults) and the BC5 side of that route | 0443 README 2407-2422; 0439 README 5118 | superseded | The wave halts for good on this chip |
| 20 | More than 11 kernel compute rings | 0443 README 2444 | superseded | Ten rings are accepted |
| 21 | Unmaps that cannot be a REPLACE; the PRT-fill mode | 0443 README 2870; 0439 README 5256-5272 | unknown | The in-flight plain-unmap counter over pinned runs at mode 3 |
| 22 | The scene-switch freeze on the ten-ring module; debug patch 0009 | 0443 README 4722-4975 | needed | The newest unexplained freeze on the accepted layout |
| 23 | The upstream form of the kernel series | 0443 README 3826-3843 | defer | Changes nothing that runs here |
| 24 | Silent freezes "at the memory wall" (Q46, F921, F929; Q33) | HANDOFF 989, 976 | unknown | One long ride on the ten-ring module with the memory sampler: a freeze with headroom belongs to row 22 |
| 25 | The run-time import rule for GPU-written memory (Q45) | HANDOFF 988; next-bake scope 16 | needed | The only road once route 4 is dead; it also removes the heap-name lists |
| 26 | The three per-title rows | 0442 next-bake list 22-25 | needed to remove | Rows A4-A6 |
| 27 | Launcher-only words of the second title (cross-ring waits, ring deps, two-ring wait of 4 ms, flip defer unset) | 0442 next-bake list 48-51 | unknown, likely superseded | Second title with each word removed; whether the live launcher still holds them is unverified (no box access) |
| 28 | The second title's rare RT-on hangs (Q20, F403's class) | HANDOFF 963; PHASES 110-119 | unknown | One counted series on the next bake; the 60-minute gate run doubles as it |
| 29 | The GPU hang with no page fault, 1 in 21 (Q25, Q48) | HANDOFF 968, 991 | unknown | Slot regrowth is a raw unmap + map hole (finding 3): the same probe on the module |
| 30 | The parked submit-queue hang (Q35) | HANDOFF 978 | unknown, low value | Host wait bookkeeping goes where waits stay on the GPU |
| 31 | Given-up game-thread waits and the dropped indirect draw (F262) | HANDOFF 59 | unknown | Count on the candidate, second title's fight route (rows A10, B20) |
| 32 | Host submission syncs up to 0.85 s (Q30) | HANDOFF 973 | unknown | Its three named sources are VA-operation waits: the long-sync record on stock against the module |
| 33 | The second title does not reach 60 (Q12: hold bounds, ring-thread slices) | HANDOFF 955 | unknown | Lean fight route on the ten-ring port before any Q12 tuning: the tuned bounds are what the pinned layout replaces |
| 34 | The normal build's low frame rate (third title) | 0439 README 5482-5485 | superseded (1) on the private kit | Shared tree: row 3 |
| 35 | The unexplained ~1 % lean costs of two bakes | HANDOFF 17, 5; PHASES 108 | needed, low urgency | A faithful change's cost gets explained |
| 36 | The second title's warm-cache A/B of the candidate | 0439 README 5532-5544 | needed | A bake gate |
| 37 | Early EOP events and two single long frames with the rule on | 0439 README 5472-5474, 5505, 5517 | unknown | Do not open a line until it recurs |
| 38 | Picture defects recorded before the rule (water reflections, start screen, coloured patches; Q47, Q39, F933) | HANDOFF 990, 982, 13 | unknown | One visual pass per mode on the rule build before any diagnosis: the title now renders at another resolution |
| 39 | The DMA-sync and scratch questions of the old start-up stall (Q41-Q43) | HANDOFF 984-986 | superseded / defer | Answered in their own rows; Q42 has no symptom left |
| 40 | Presentation without a copy; the upscaler note (Q18) | HANDOFF 961 | superseded | Direct display is the target; the note itself recommends not building |
| 41 | Direct display (the presenter module and its integration) | 0443 README 33.45-33.54 | needed | The stated target |
| 42 | Memory-wall items (Q28, F826, F935) | HANDOFF 971, 90-91 | needed in substance | Q28's catcher is the same gap as row 25: fold it there |
| 43 | Job-arena follow-ups (Q24, Q31) | HANDOFF 967, 974 | needed as one counted series | The per-function cost study: defer |

Seventeen more open or parked items are untouched by the four findings and stay as recorded (Q4, Q11, Q15, Q16, Q19,
Q22, Q23, Q26, Q27, Q32, Q36 and six smaller notes).

**Branches and worktrees** (listing only; hashes from git, 2026-11-27; main = `2ecf8015`). `<T1>`, `<T3>` stand for a
title's name inside a branch name.

| Branch | Worktree | HEAD | Ahead of main | Patches not on main | Note |
|---|---|---|---|---|---|
| `bake/stage1` | `wt0446b` | `539763e7` | 0 | 0 | nothing unique |
| `exp/0440-<T3>-memory-code` | none | `3ec304ca` | 0 | 0 | nothing unique |
| `exp/0441-third-title-stall-dump` | `wt0440` | `0d6249e2` | 0 | 0 | nothing unique |
| `exp/bakeH` | `wt-host` | `e7038ce2` | 0 | 0 | nothing unique |
| `feat/host-run` | none | `56f9fc2d` | 0 | 0 | nothing unique |
| `feat/host-toolchain` | none | `319864b7` | 0 | 0 | nothing unique |
| `reimpl-agc-psml` | `wt-reimpl` | `6b618f6e` | 0 | 0 | nothing unique |
| `reimpl-agc-psml-pre-rebase-1123` | none | `1c556c4f` | 22 | 2 | a pre-rebase copy; the 2 are probably rebase-altered (u) |
| `exp/0447-bake-candidate` | none | `0fb16317` | 49 | 49 | 3 not in the other 0447 branch |
| `exp/0445-gc-requests-scratch` | `wt0445` | `17b837dc` | 1 | 1 | one offline survey commit |
| `exp/0438-f865-source` | `wt0438` | `60d904f1` | 9 | 9 | unique (record tail) |
| `exp/0444-gpu-waits` | `wt0444` | `027b72ca` | 77 | 77 | 13 not in exp 0439's branch; line absorbed by 0443 / 0439 (u) |
| `exp/0442-title-defaults-audit` | `wt0442` | `89e982f8` | 30 | 29 | unique |
| `exp/0446-<T1>-colours` | `wt0446` | `8661a573` | 11 | 11 | unique |
| `exp/0447-<T1>-load-regression` | `wt0447` | `88956858` | 71 | 71 | unique, active |
| `exp/0443-gpu-decides-waits` | `wt0443` | `0e73508c` | 105 | 105 | unique, active |
| `exp/0439-third-title` | `wt0439` | `3600c839` | 409 | 409 | unique, active |
| `bake/0439t` | `wt-bake0439t` | `2ecf8015` | 0 | 0 | a bake in progress; its working tree was not inspected |

Three branch names carry a title's name. Directories beside the checkout that are not worktrees: `wt-0437` (an empty
shell), `work0438`, `trash-20261115`, `data-0430` (140 MB), `data-0438`, a hang-capture directory and an agent
directory of 11-09, `notes`; contents not inspected.

## Counts

Sections A to C hold 30 full rows and 20 short-list entries (one entry = one bullet, which may group many places): 50.

| Verdict | A | B | C | Sum |
|---|---|---|---|---|
| dead (unreachable; a build proves it) | 0 | 0 | 5 | 5 |
| redundant (another piece does the job) | 2 | 12 | 0 | 14 |
| harmful class (does what a finding names) | 2 | 0 | 0 | 2 |
| suspect or unknown (a run decides) | 14 | 0 | 0 | 14 |
| lean leak | 0 | 0 | 3 | 3 |
| title-keyed | 0 | 0 | 3 | 3 |
| one value everywhere / off and unused | 1 | 0 | 2 | 3 |
| stale text (comments, documents, launcher and repository leftovers) | 0 | 0 | 4 | 4 |
| needed (kept; listed to say why) | 2 | 0 | 0 | 2 |
| Sum | 21 | 12 | 17 | 50 |

Section D: 43 lines. Needed 14, superseded 13, unknown 15, defer 1; 17 more untouched. Branches: 7 with nothing
unique, 1 pre-rebase copy.

Lines, by this audit's estimates (sub-agent counts, approximate): unreachable in every build 1,700-2,000; diagnostic
source inside the lean binary about 6,000 (about 700 overlap the first figure); title-keyed C++ about 150; launcher
lines about 150.

## Proposed proving-run plan (phase 2; nothing here has run)

Every run names the title's graphics mode. RT on for the second title. Speed only from lean (MangoHud log); normal
builds for counts. Clean boot per series; stop after any GPU kernel line.

**Group E: env words on the shared binaries, stock kernel, no build.** About 3.5 to 4 hours of box time.

| Run | Words | Titles, build | Watch | Time |
|---|---|---|---|---|
| E0 census | none (the bake candidate with and without `BC5_0439_REPLAY_HOST_ONLY=0`) | third title Performance and Ray Tracing, second title fight route, first title route; normal | soft-CP timeouts by marks and kind; "cycle broken"; given-up waits; the 10-s "proceeding" line; F16/F18 bound ends; flip-label clears; `-EFAULT` resyncs | 30 min |
| E1 counts | `BC5_DIRECT_SHADOW_LABELS=count`, `BC5_DIRECT_GPU_CHECK_PRODUCT=count` together | second title fight route (RT on), normal; once each on the other two | the two close lines: third values, refused dispatches | 30 min |
| E2 off pack | `SHADOW_LABELS=0`, `GPU_CHECK_PRODUCT=0`, `CS_PREFIX=0`, `DMA_SYNC_LABEL=0` in one arm against a control, order A B B A | three titles, lean; the second title's long route | flips/s, 1 % low, GPU kernel lines, faults; if the arm differs, bisect by word | 1.5 h + 1 h reserve |
| E3 AMM_PRT | `=0` against `=1` | second title, normal first, then lean | write faults in the window, stalls, frame gaps | 30 min |
| E4 flip | `BC5_DIRECT_FLIP_DEFER` both ways; `BC5_0439_FLIP_LABEL_PIECES=0` | each title, lean + one normal | flips/s, picture (the film), clears | 40 min |

**Group B: needs a build (one private test build, each change behind its tag).** About 3.5 hours.

| Build | Holds | Proof | Time |
|---|---|---|---|
| B1 dead code | C1-C3, C7 and the "dead" short list; A14 if no configuration entry is set | det tests; the backend's unit tests; one smoke per title, lean and normal | 30 min of runs |
| B2 lean form | C8, C25 (a lean backend archive) | `strings` and size of the lean binary; lean A/B, order A B B A, three titles | 1.5 h |
| B3 one value | C30, C27 (after E1-E3), the forced tables' off branches | det tests; smoke; lean A/B rides on B2's | 30 min |
| B4 replay | A9 (no replay waits on or writes what the GPU ran), A16 | E0's counters at 0; pictures; lean A/B | 1 h |

**Group P: needs the pinned ten-ring module (no boots while the maintainer is away).** A10, A12, A15, A22, A23, B's
ring and split lists, D rows 11, 21, 24, 29, 33. At least 4 hours over module boots, after the backend can use more
than 4 compute rings.

**No box at all.** A14's configuration read; B21's byte-compare det test; B28's object compare; C26's dry runs; every
stale-text list (documents and comments are edited by whoever owns them, not by this audit).

## Verdict

Phase 1 only: an inventory with a ranking, no removal made.

- **Safe by reading alone (unreachable code):** rows C1, C2, C3, C7 and the "dead" short list. Each row shows the gate
  that makes it unreachable. They still go through a build and the det tests.
- **Decided by a count or an on/off run that needs no build:** A4, A5, A6, A11 (the piece arm), A13, A23, A24, B17, B18.
- **The largest finding is about form, not behaviour:** the lean build carries about a third of the main file as
  diagnostics behind run-time gates, and the backend has no lean form (C8, C25).
- **The largest behaviour item is the host's wait layer** (A9-A12, A15, A16, the filter's wait drop). Its bounds are time
  limits standing in for GPU-side waits. On the stock kernel most of it is needed; the pinned layout is what makes it
  removable. Row A9 is the exception: a replay behind the fence can stop waiting and writing on any kernel.
- **Finding 1 is not yet shown on the shared layout** (the caveat). E0 comes first.

## Limits

- Line numbers are those of the rebuilt tree, series + 0004; a bake that changes a patch moves them.
- Rows marked `s` rest on a sub-agent's reading; rows marked `u` were not confirmed.
- Not read: `indirect_check.cpp`'s body, `full_state.cpp`, `state_stack.cpp`, `cu_tables.cpp`, `dispatch_min.cpp`,
  `mapping_index.hpp`, the four exp 0439 headers of the tree, most of the system-library files of the series, HANDOFF's
  findings table row by row, the first 3,300 lines of exp 0439's README, most of exp 0443's README.
- The private kit of exp 0439 (the priv builds) is covered only as lines of work in section D, not as code.
- Nothing on the box was read: the live launchers, the shortcuts, the input configuration, installed services.
- Line counts are estimates from block boundaries, not from a compiler.

## Corrections after the verdict

### Row A14, the timestamp scale (2026-11-27 night; the top session read the box's configuration, read-only)

Row A14 called the scale "harmful when set; dormant at 1" and proposed its removal in a build. The reading of the box
changes the row:

- **It is in use.** The shared input configuration and the three per-title copies hold the same three lines: the second
  title at 1.00, the first title's run-time id at 1.70, and the name `UNKNOWN` at 1.70. No line names the third title.
  The 1.70 is the maintainer's own menu choice for the first title.
- **New class: his setting, implemented by the defect class.** The setting stays his. What is a defect is the way it is
  carried out: after every finished job the host multiplies the GPU-written timestamps in the title's memory from the CPU
  (AGC:14310-14316), the same kind of write finding 1 removed from the replay. It is not removed by a build.
- **What it is for on the first title.** The title chooses the resolution of its 3D view from the GPU time it
  measures. A clock that runs 1.7 times fast makes it draw fewer pixels: the menu's steps name 1.0 as 3840x2160 at
  about 57 fps, 1.25 as 3328x1872, 1.7 as 2432x1368 at 60 fps, 3.0 as 1920x1080
  (`src/graphics/presentation/settingsOverlay.cpp:823-835`). So the scaled time steers the title's dynamic resolution.
  The second title paces its frames by the same time and ran at half rate at 1.7 (the comment at 851-853), which is why
  the entry became per title (`hostInput.cpp:69-72`).
- **What the third title gets.** No line of its own, so the scale is not set: `m_render_scale` starts at 0
  (`hostInput.cpp:664`), the setter is called only for a value above 0 (731, 1028), and the scale stays 1.0
  (AGC:14103); with 1.0 no timestamp address is even collected (AGC:15923). Its timestamps are untouched.
- **Whether `UNKNOWN` can apply to it.** Only when the title id cannot be read at the moment the configuration loads:
  `HostInputTitleId()` then returns the literal `UNKNOWN` (`hostInput.cpp:73-77`) and the `RenderScale.UNKNOWN` line
  matches (554). The per-title directory is resolved with the same function at the same point (680-684), and the box has
  a directory per title, so the id was readable for all three there. The line is still a trap: any title whose id is
  not readable at that point would silently run at 1.70. Whether that can happen for a package or folder start is
  unverified.
- **Two more facts from the code.** The rescale runs on the completion thread after the job's fence, so the title can
  read the GPU's own value before the host has scaled it (a race, unmeasured). A job that holds two timestamp packets
  for one address would be scaled twice (the address list is per packet, AGC:14107-14121; not seen in a run,
  unverified). And every first-title measurement on this box, lean or normal, is taken at 1.70, that is at 2432x1368
  (exp 0439's first-title runs report that render size).
- **The question the next step needs.** Is there a form of the setting that changes what the title takes as its GPU
  time, or its resolution, without the CPU overwriting what the GPU wrote? Candidates to check, none verified:
  1. where the title turns the timestamp's ticks into time: if it asks a system call for the clock's rate, the host can
     answer with a scaled rate and the GPU's words stay as written (TODO(verify): the title may use a constant);
  2. a resolution or quality input of the title's own (a setting, a save field, a system parameter it reads);
  3. the timestamp packet itself rewritten at submit so that the GPU writes another clock (a register-sourced copy):
     the GPU stays the only writer, but which sources the CP offers here is TODO(verify).
  Until one is shown, the scale stays as it is for the first title, and it is recorded in every measurement of that
  title as part of its mode.
- **Proving plan, changed.** No build removes it. The census (`kit/ck0448.sh`) names the scale in the first title's
  rows. A later on/off of the scale for the first title (1.00 against 1.70, lean, the title's render size and flips/s)
  would measure what the setting buys today; it needs the maintainer's word, since it is his setting.

### Bake 0439t is withdrawn: the basis is the series 0001-0003 (2026-11-28 night; the top session's word)

**What changed.** The replay rule's bake was withdrawn: the second title ran about 3 % slower with it, and exp 0439's
note (`bake/SECOND-TITLE-RULE-NOTE.md` on its branch) reads the cause from the code: the rule took "a dcb replay with
empty marks" for "the GPU ran it without per-packet marks", which is true on the private kit only. The rule returns
with a positive flag set by the submit path. Patch 0004 is therefore not part of the tree this audit describes.

**Line numbers.** The rows above quote lines of the tree with 0004 applied. Without it, in `AGC`: lines 36 to 852 are
1 lower; the block 855-875 does not exist; lines from 1400 on are 29 lower (between 876 and 1399 the shift grows from
22 to 29). `SD`, `D`, `P` and every other file are unchanged.

**Rows that leaned on 0004, corrected:**

| Row | As written | Now |
|---|---|---|
| The caveat | "the replay rule changed nothing measurable on the shared tree" | Stronger: on the shared tree the rule acted only on buffers its condition misread; it is withdrawn. Finding 1 stays proven on the private kit only |
| A9 | "0004 skips the wait only for a dcb with no marks" | No replay rule is in the tree: every replay waits and writes as before. The row's verdict (the harmful class, live) and its proof stand; its build (B4) must carry the positive flag, never infer from empty marks |
| A14 and its correction | "the same kind of write finding 1 removed from the replay" | Not removed on the shared tree. A replay with empty marks still writes the host clock into DATA_SEL 3 timestamps (AGC:887-893 in the quoted numbering) |
| C1 | unchanged | Unchanged, and now more exact: see the new row A0 for what a failed submission does |
| C30 / the one-value list | names `BC5_0439_REPLAY_HOST_ONLY` among the gates | The word is not in the tree; 18 gates, not 19 |
| D4, D5, D34 and `PROPOSALS.md` | "superseded by the rule: propose closing" | Closed by the rule on the private kit's runs only. On the shared builds the rule is not in; these three stay "closed on the kit, to be confirmed when the rule returns with its flag" |
| D9, D10 | TS_KEEP, REPLAY_OBSERVE and the address bound as parts of 0439t | They move with the rule to the bake that brings the kit's paths |
| Group E, run E0 | a census with and without the rule's word | One census without the word; it counts failed-submission replays per title explicitly (`kit/ck0448.sh`) |

**New row A0 (above row 1 in rank): buffers whose only execution is the CPU replay, and marks lost on the way.**

| What | Evidence | Verdict | Proving test | Buys | Risk |
|---|---|---|---|---|---|
| On the live builds the second title has 23-31 dcb replays per 10 s with empty marks, of 15,000-17,300 (exp 0439's census); each is executed in full by the CPU: every wait, every guest write, the host clock into its timestamps | exp 0439's note (not re-measured here); the replay's code AGC:1314-1390, 1392-1415 (v) | harmful class, live, cause not yet counted | Tonight's normal run and this unit's census: failed, refused and timed-out submissions and the replays in full, by kind. If those counts are near 0, the buffers are not failed submissions and the path below is the first suspect | The 11-27 class on the shared builds for the title that shows it | None in counting |

What the code says about where empty marks can come from (all read by this session, quoted numbering; none seen in a
run):

1. **A refused submission cannot recur.** A submission the device refuses (not timed out, not pending, a non-zero
   code) ends the game with a record: AGC:15871-15876, on unless `BC5_DIRECT_REFUSED_ENDS=0` (AGC:2078-2081, 2059-2062;
   a constant true in lean). A timed-out one ends it too (row C1). The device's own refusals: a full slot pool
   (`-EBUSY`, D:1242-1244), a failed scratch reservation (D:1505-1507), a wedged device (D:1252-1254), the BO list and
   the submit call (D:1728, 1801). So 23-31 per 10 s cannot be refused submissions unless that word is off.
2. **A job that fails at its fence without a timeout is replayed on the CPU, silently.** The completion thread sets
   `failed` for any job that did not end `ok` (AGC:14317-14320); only a timeout goes to the fault record
   (AGC:14328-14336). The next posted replay then runs with empty marks: "replayed in full after a failed submission"
   (AGC:7250-7251, 16217-16218, 16270-16271, 1585). The CPU stands in for a GPU job that was lost: a recovery, with a
   journal line and no record. Under the withdrawn rule the same replay was skipped whole, which leaves its labels
   unwritten for ever. Which kernel results reach this branch is TODO(verify) (no kernel source read for it here).
3. **`failed` covers only the first replay behind a failed job.** The flag is cleared after one post (AGC:14351), but a
   chain posts one replay per buffer it held (AGC:7248-7255, 16214-16227). The second and later buffers of a failed
   chain are replayed with the chain's marks, as if the GPU had run them: their label writes happen nowhere.
4. **A buffer the GPU did run can lose its marks** (the kit's case, on the shared paths). A chain slot keeps the marks
   of what it submitted until its replays are posted, then clears them (AGC:7258). At the end of `Direct::submit` the
   slot posts the replays it holds and clears the marks (AGC:7537-7547), and only afterwards does the caller push the
   replay of the buffer just submitted (AGC:16244-16246, 16261-16263), which is then posted at once with the slot's
   now empty marks (AGC:7414-7418). Needed for it: an earlier buffer's replay still held in the slot, and the chain
   empty when the current buffer's submit ends (a buffer flushed whole at a wait, or one that is not chained). When
   the slot holds no earlier replay, nothing is cleared (AGC:7246) and the marks survive. Against it for some of the
   census's cases: exp 0439 read the GPU's timestamp words as still 0 in three such replays per 10 s, and a replay
   posted behind its job's fence would find them written. So two populations may exist.
5. **Never submitted at all:** the early returns (no device, an empty buffer, a wedged device: AGC:11002, 14837,
   14864, 14897) leave no marks and no line.

**The discriminator, cheapest first:** the journal counts of points 1-3 (no build; this unit and tonight's run); then,
in the census build exp 0439 already has, one counter where a replay is posted with empty marks although its own
submit call ended pending or ok (point 4), and one for the early returns (point 5).

## The bakes of 2026-12-01: the third title, no title-specific word, the flip mark

Records are in `kit/` (`THIRD-TITLE-SHARED.md`, `TITLE-FREE-INVENTORY.md`, `UNIFIED-MEMORY.md`), the swap kits in
`kit/bake0448b/uc`, `kit/bake0448c`, `kit/bake0448d`, the chains beside them; the repository's patch series holds
the three bakes as 0004 to 0006. Every figure below is as the top session reported it from the box.

| Bake | Swapped | What it changes | Tree diff; normal / lean / archive |
|---|---|---|---|
| 0448b | 11:06:36 | `BC5_DIRECT_EAGER_GPU_WRITE` learns `unnamed` (a GPU-writable view the title gave no name and that holds a whole import chunk is imported at its map); rows: that value and `BC5_0439_PASS_CONTEXT_CONTROL=1`. The third title runs on the shared build | `56a5a2d3`; `6a4ac841` / `1efa9e34` / `2a8ceebc` |
| 0448c | 13:24:33 | The heap-name lists and the built-in heap name gone from the build; rows `BC5_DIRECT_EAGER_GPU_WRITE=1` and, as an interim, `BC5_DIRECT_FLIP_DEFER=1`; with it the launchers without any title-specific word (13:25:01) | `13f18d6e`; `87977b71` / `786f4a31` / `d0692b14` |
| 0448d | 16:28:49 | The presenter keeps the display surface's state per flip request (`BC5_0448_FLIP_MARK`, on unless 0); the interim deferral row removed: no title defers its flips | `c1472b2d`; `e3094084` / `f9e1986a` / `cac4969b` |

**Bake 0448d's candidate** (`kit/dmchain448.sh`, unit x448dm, 15:52 to 16:28, boot fe7d99fe; every title with no
word, through the installed launchers and one settings file):

| Title | Lean frames a second | Normal run presenting | Lowest MemAvailable, lean / normal | Note |
|---|---|---|---|---|
| third | 25.58 | 179 of 180 s | 3,123 / 3,134 MiB | 6 lines of the presenter's line for a surface not plain by its latest state |
| first | 58.88 | 207 of 207 s | 190 / 156 MiB | 16.0 / 16.9 s stalled on memory per run |
| second | 33.04 | 480 of 480 s | 885 / 802 MiB | 32.5 frames a second in the 60 s after the load, the slowest second 10 |

No GPU kernel line, no new fault record (107 before and after). `swap0448d.sh newt` printed `c1472b2d`, the value
predicted on the laptop from the series; check ok; the shortcut check passed for six calls; `switch_defaults.hpp`
has no deferral row. Undo: `bash ~/bc5-work/exp0448/bake0448d/undo0448d.sh`.

What it settles: the second title's picture no longer shakes from the deferral (the deferral is off for every
title), and the third title presents with flips not deferred because each flip carries the surface's state as
judged for it. What it leaves: the deferred path, its 100 ms give-up and the word itself (a later cut); the first
title at the memory wall (about 13.0 GiB of GPU memory in use against the 13.0 GiB limit and 0.15 to 0.19 GiB of
RAM available; about 16 s of each run stalled on memory).

## The third title's whole-box freeze, reproduced (2026-12-01 17:19)

One run of `kit/freeze/fr448.sh` on the normal build of bake 0448d, with a copy of the maintainer's save: the box
stopped within about 2 s of a scripted hold of the touchpad button (pad state only), with 3.7 GiB of RAM available
and no kernel line; the hardware watchdog did not reset it. The record, the next capture's design and the watchdog
reading: `kit/freeze/FR448-RESULT-AND-NEXT.md`. HANDOFF F940.

**Run 2 of the freeze reproduction** (18:18, a fresh boot): no freeze; the title's scene reload maps about 2,800
new views in 1.5 s, imports 330 MiB in 108 objects and makes and drops about 7,600 GPU mappings while the rings run.
Readings and the next run: `kit/freeze/FR448-RESULT-AND-NEXT.md` sections 4 to 6.

**Run 3** (18:38, the same boot as run 2, without run 2's diagnostics) froze 0.86 s or a little more after the hold,
at the start of the reload; three freezes in four starts, the survivor the run with the 100 ms fence-info reader.
The one test build and its arms: `kit/freeze/FR448-RESULT-AND-NEXT.md` section 8.

**The arms (18:57 to 20:06):** arm 1 (`BC5_DIRECT_UNMAP_NOWAIT=0`) froze; arm D (the 100 ms fence-info reader alone)
survived twice in a row. Tally: without the reader 5 of 5 froze, with it 3 of 3 survived. Upstream v7.3 source: the
read only signals completed fences on every ring (no register, no lock, no power call), so the reader stands in for a
late or lost fence interrupt, or its CPU activity does; arm E separates the two. Section 9 of
`kit/freeze/FR448-RESULT-AND-NEXT.md`.

**Arm E (20:15) froze:** the same root loop on a file that calls nothing in amdgpu does not help; without the fence
processing 6 of 6 froze, with it 3 of 3 survived. The stop comes before the reload's work reaches the backend; VRAM is
full before every reload. Section 11 of `kit/freeze/FR448-RESULT-AND-NEXT.md` (the 7.3 source, candidates ranked).

**VRAM holders (21:33):** the presenter (RADV) holds 332 MiB of the 512 MiB carve-out, the direct path 20 MiB; TTM copies
run on sdma0 and are pipelined into later GPU work. Section 12 of `kit/freeze/FR448-RESULT-AND-NEXT.md`.

**21:40:** `amdgpu.vm_update_mode=1` froze before the hold (out). The test build fz448b adds `BC5_0448_VULKAN_GTT` (the Vulkan
side out of the carve-out) and VMA statistics: section 13 of `kit/freeze/FR448-RESULT-AND-NEXT.md`.

**Correction (21:55):** fr-201415 (arm E) and fr-213541 (`vm_update_mode=1`) had the maintainer's own touchpad hold
(mixed input); section 14 of `kit/freeze/FR448-RESULT-AND-NEXT.md`.

**The picture (21:50):** his old test shortcut against bake 0448d, ranked, and the comparison kit `kit/freeze/gl448.sh`:
`kit/GL448-PICTURE-DIFF.md`. The shared tree lacks arm c (`SERIAL=c`, F917), `REPLAY_HOST_ONLY` and the video decoder sizes fix (vd439).

**Bake 0448e (candidate, 22:10):** the old shortcut's lean build had arm c compiled out; the bake ports what it did run
(host-only replays and kept GPU timestamps after a good submission, the film fixes vd439 and vf439, the piece filter
without the root's offsets), each on by default with a word to turn it off: `kit/BAKE-0448E.md`, kit `kit/bake0448e/`.

**Bake 0448f (candidate, 23:50):** the ten-ring layout of the old shortcut's build (priv113 lean) merged into the shared tree,
chosen at start by the module (compute_pin); arm c out. `kit/BAKE-0448F.md`, kit `kit/bake0448f/`. Not compiled yet.

## The first title on the ten-ring path: what is proven (2026-12-02 23:47 to 12-03 02:41)

All runs: the first title, the ten-ring module (`bc5_vm_nohole` 3 unless named), clean boots, the za runner's 200-s
route; evidence under the laptop's `notes/e448/` (records, devcoredumps, the GPU stall sampler's event), not in git.
"Early" is a hang before 15 s (the load), "later" one after it.

**The runs.**

| Build and words | Normal | Lean |
|---|---|---|
| (j) no word | t1bcn hang about 40 s (later shape); 1 run ended by the OOM killer at 108 s | - |
| (j) + `BC5_0439_REL_DST_MEM=1` | clean 200 s | clean 200 s, 59.05 flips/s |
| (k) (rm448 default) | early hang 2 of 2 | clean 200 s, one 8.7-s frame |
| (k) + `BC5_GUARD_K1_FILTER=log` | later hangs at 87 s and 103 s (shaders busy: a consequence of the skipped import) | - |
| (l) (fz448, mg448) | clean, later hang 50 s | later hang 146 s |
| (l) + `bc5_vm_nohole=1` | clean, clean, early hang 11 s | - |
| (l) + `BC5_0439_REL_DST_MEM=0` | hangs at 14, 48 and 41 s | - |
| (l), the GPU stall sampler beside it | later hang 107 s (sd1) | - |
| (l) + `BC5_0439_XQ_GFX=0` | hangs at 44, 23 and 45 s | - |
| (l) + `BC5_0439_RR_WATCH` (two runs) | early hang 13 s; later hang 154 s | - |
| (l) + `BC5_0439_MTYPE=2` | hangs at 14 and 71 s; one reached its end (presented to 199.7 s, 56 flips/s), then an exit fault at 206.2 s: not clean | - |
| (l) normal with its own recorders off (`RR_RECORD=0`, `TIMING=0`, `FRAME_PROFILE=0`, no timeline) | hangs at 11, 45 and 11 s | - |

So: on (k) and (l), 3 of 21 normal runs were clean and a fourth reached its end with an exit fault, against 3 of 4 lean runs
(the top's count, (j) to (l)). Most hangs ended with a failed queue reset and the box's crash.

**What the hang is.**
- The kernel's IP dumps (every one read, 9 dumps): GRBM_STATUS `0xa0003028` (GUI_ACTIVE, CP_COHERENCY_BUSY; no shader
  block busy), no UTCL or VM fault, CP_STALLED_STAT1 `0xc00`. The A/B with the import skipped had another shape
  (`0xe5f10028`, shaders busy).
- The GPU stall sampler (sd1, 6 register samples from 0.53 s to 7 s into the stall): the GFX ME's current packet is
  `0xc0079300`, a WAIT_REG_MEM64, polled in the ME firmware's loop (ME_INSTR_PNTR moving in 0x5c1-0x5f6, PFP fixed at
  0x65c); no wave in any of 1600 slots. So the GFX CP stands in a GPU-kept cross-queue memory wait. TODO(verify): what
  CP_COHERENCY_BUSY means while the ME polls.
- The frame's labels (the 19980- and 20358-dword dcbs, two slot sets in rotation, 0x4002028xx-2dxx and
  0x40020390x-39cx): the dcb releases two labels (e.g. 2d80 at +3881, 2d00 at +6847) that the frame's queue 40 and
  queue 32 acbs wait for at their +147; those acbs then release the labels the dcb waits for (2dc0 at the q40 acb's
  +478, the dcb's WAIT64 at +12964). The hang is that cycle not closing: an acb's +147 wait does not pass.
- rw2's label watch (16 labels at every submit over 154 s): the title re-arms a slot set (all seven labels to 0 at
  once, a CPU write) at the start of every third frame, and the GPU sets them back to 1 in that frame; no write was
  lost in 128 jobs. In the hanging frame, 2d00 and 2d80 read 1 already at the dcb's submit (before it ran), 2d40 too
  soon after, but the three labels the q40 acb writes after its +147 wait (2dc0, 2ec0, 2f40) never became 1: the q40
  acb never passed a wait whose label read 1 in memory.
- In the early shape the queue 40 acb was never submitted ("reserved: queue 40 -> ring 2 (placed, not yet
  recorded)"), and trivial 57-dword acbs at the head of the other compute rings never retired.

**Disproved as single causes** (each hung again with it removed):
- the 182-MiB forced import at a submit and its full direct pass (fz448/mg448, (l): the early hang came back without
  any import);
- 0007's worker KIQ flush of the VMIDs (`bc5_vm_nohole=1`: no flush, hung);
- rm448, the release to memory (hangs with `BC5_0439_REL_DST_MEM` on and off);
- the GFX ring's cross-queue waits kept on the GPU (`BC5_0439_XQ_GFX=0`: the waits served on the host, hung 3 of 3);
- GL2 caching of the labels (`BC5_0439_MTYPE=2`, every guest mapping MTYPE_UC: hung 2 of 3);
- normal's own recorders and timing on the submit path (stripped normal: hung 3 of 3).

**Open hypotheses.**
1. Memory headroom: lean has more of it, and the first title runs at the wall (12,406 MiB of direct memory pinned of
   13,496; MemAvailable down to 0.25-0.7 GB, swap in use, PSI full above 10 %). A mechanism linking the wall to a wait
   that does not pass is not known. Next test: the play448 session (no Plasma, about 0.5 GiB back), started over ssh
   (`kit/play448/play448-ssh.sh`).
2. A queue-placement race for queue 40 (the early shape's "placed, not yet recorded").
3. The frame-end handshake BC5 changes: the dcb's last WAIT64 on a host flag (== 0) is dropped ("unmapped 1" in every
   dcb) and its release of that flag is done by the soft CP; this decides when the title re-arms a slot set.

**Kept from this work.** rm448 is in the shared builds since (k); fz448 and mg448 ((l)) and dm448 ((m)) are written,
(l) built and run, none of them swapped; each stays a simplification, none is a cure.
