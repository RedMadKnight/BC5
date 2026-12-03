# Memory copies and scans: what can be limited (step 4)

Read-only audit of 2026-11-30. Nothing here was built or run. Line marks as in `PASSES.md` (U = the shared
`bc5LleAgc.cpp` at main `f6f7604a`, D = `backend/src/direct.cpp`).

## Summary for the maintainer

This summary was written in Polish for the maintainer and is not published; the same findings are in the English sections below.





## Rules every proposal keeps

- The bytes the GPU receives are the same before and after. Proof for each: a deterministic test that feeds recorded
  buffers through the old and the new code and compares the submitted slot image byte for byte (the backend's Catch2
  tests for B-items; for the unit, the normal build's GC dump of one run with the switch off and on).
- Nothing is keyed to a title and nothing is kept across runs. Every proposal is behind one universal switch in a
  private test build first (fixes first, then test: all of them in one build, each with its own switch).
- Performance is judged on lean only: MangoHud flips/s and frame times, lean A/B in pairs after a discarded warm-up
  (the form of exp 0438's bake A/B), plus the Render Thread's `perf` symbol shares on lean (the form of exp 0438
  l.2040-2052) and, for copies, the recording shim of exp 0438 l.2288-2304. The `prep_*_ms` journal parts exist only in
  normal builds: they label a diagnosis, not a result.

## Acceptance since 2026-12-01 (supersedes "expected saving" as the reason to build)

The maintainer's rule, relayed by the top session: a cut that simplifies and lowers the reads and writes is deployed even
with no real gain, unless what it removes prevents a real bug.

- A cut is accepted when (1) the GPU receives the same bytes (the kit's compare word shows `DIFFERENCES 0` on all
  three titles), (2) no fault, (3) lean shows no regression beyond run-to-run noise, (4) the code is simpler and reads
  or writes less. "No measurable gain" no longer shelves a cut; sentences below that say "worth it only if" a
  measurement shows a cost are void.
- A pass stays only if it prevents a real bug, named with its record.
- Every cut has two forms: the test form behind a word (default off) with the compare word, and the "after
  acceptance" form that removes the old path, the word and the compare word.
- Where the proposals stand: 1, 3, 4, 7 are kit `notes/mca1` (test form and after-acceptance form, dry run PASS);
  2, 5, 6, 8 are kit `notes/mca2`; 9 and 10 are not started, by order.
- The older rejections and this file's "Left out" list were read again under the rule: `notes/mca1/README.md`
  section 10. One more candidate came out of it: exp 0367's C2 (no tracker copy per dcb, "proven equivalent ... It is
  not built").

## Marking against the one-memory plan (2026-12-01)

The maintainer's direction of today is ONE memory: CPU and GPU see the same object from its allocation
(`experiments/0448-relevance-audit/kit/UNIFIED-MEMORY.md` on branch `exp/0448-relevance-audit`). Its section 7 lists
the unit's blocks that exist only for import-by-first-write, about 2,300 lines, and the step at which each leaves:
(a) GPU-writable views backed at their map (the title-free kit, in test now), (b) every view with a GPU bit backed at
its map, (c)/(d) one export per allocation and no import by data. A cut that only speeds up such a block polishes
what is about to be deleted, so it goes last. Line numbers below are of the unit `de213e4e`.

| Cut | Code it touches | In a block that leaves? | Order |
|---|---|---|---|
| 1a memory line (mca1) | `mem_line_start`, 10701 | no: a diagnostic thread | first group |
| 1c first LOAD_SH_REG_INDEX read (mca1) | `submit_now`, 14959 | no: program and user-data tracking | first group |
| 3 one copy less (mca1) | backend `Device::submit` | no | first group |
| 4 survey (mca1) | backend `Device::submit` | no | first group |
| 7 fast prefix (mca1) | backend `Tracker::emit_prefix` | no (it leaves only with the per-queue command processor work, not with one memory) | first group |
| p6 pending acbs decided once (mca2) | `acb_ring`, `acb_ready`, the ring poll | no | first group |
| p8 packet index (mca2) | `piece_check`, `submit_split`, `ib_cond_past_end`, `f10_note`, `ib_has_draw` | no | first group |
| **p2 light-buffer probe (mca2)** | `submit_now` 14576-14625: the probe that decides whether a light buffer forces the sync | **yes.** The probe exists only to decide `force_sync` for `sync_mappings` and `direct_sync`; section 7: "The mapping sync before a submission (`sync_mappings`)" leaves at (c), "The import by data (`direct_sync_one`, `direct_sync`)" at (c). With no sync to force, the probe, its remember-unmapped memory and the walk that would replace it all go | **last** |
| **p5 mapping list from the kept index (mca2)** | `heap_guards_apply` 5483 and `scratch_fill` 4733 | **yes, all of it.** Section 7: "The scratch fill (`scratch_*`) 4707-4840 ... holes between imported chunks that a submission still names" leaves at (b); `heap_guards_apply` lies in "The cap and ledger of experiment 0412 (`guard0412_*`) 5371-5606", which leaves at (c) | **last** |

So six cuts touch code that stays (1, 3, 4, 7, p6, p8) and two touch code that leaves (p2 at step (c), p5 at steps
(b) and (c)). Both are still correct and both are in the switch build, where their compare runs cost nothing extra;
for the bake I would take `MCA_CUTS="1 3 4 7 p6 p8"` first and bake p2 and p5 only if steps (b) and (c) turn out to be
far off.

The same reading for the audit's proposals that are not in a kit:

- **Proposal 9** (vg437, the view list rebuild): "The view table (`direct_views_build`, `direct_views`, the covered
  test) 2350-2668 ... shrinks to one object per allocation, one mapping per view" at (c). Not worth a box slot now.
- **The stays-list of proposal 8:** `hint_targets` (5607) leaves at (a) for GPU-writable views and at (b) entirely;
  `k1f412_pass` (6034) is "the operand pass" that leaves at (d). So two of the six walks that "stay for a named
  reason" stay only until then: one more reason not to build a merge for them.
- **`sync_mappings`' own list copy** (left out of p5 because the order of the copy is behaviour) leaves with
  `sync_mappings` at (c).
- **Proposal 10** (direct display) is named by that plan as a give-back of host overhead it needs: it moves up, not
  down.
- **C2** (no tracker copy per dcb) touches `piece_check` and the prefix: stays; still a candidate.

## Ranked proposals (smallest and safest first)

| # | Proposal | Expected saving, in the records' units | Risk |
|---|---|---|---|
| 1 | Stop diagnostic work that runs in lean | 4 kernel-file reads per 10 s; one guest table read per LOAD_SH_REG_INDEX packet; about 30 clock reads per submission | none to the stream |
| 2 | The light-buffer probe asks `k1f412_pass`'s walk instead of filtering into a throwaway vector | one full filter pass and one vector per light buffer; the record's "probe 1.3 ms a frame" (normal) is the ceiling | low |
| 3 | Backend: no second copy of the main buffer (`main_buf` -> `image`) | one copy of every submitted dword; the stream is "5-6 M dwords/s" (0162), so about 20-24 MB/s of memcpy; `__memmove_avx_unaligned_erms` is a top host symbol on lean | low |
| 4 | Backend: fold `executed_offsets_of`, `has_draw_or_dispatch`, `any_checked` and the re-point walk into the filter's walk | 3 full walks and 1 partial walk of 7 per job | low |
| 5 | `heap_guards_apply` and `sync_mappings` read the kept sorted index instead of copying and sorting the mapping list | one copy + sort of about 17,000-21,500 mappings per layout change | low |
| 6 | Pending compute buffers: decide the ring once and keep the wait list, instead of copying and re-walking the buffer on every poll | one whole-buffer copy and two walks per poll (200 µs to 1 ms) per pending acb; "23.3 acb of ~1,270 dwords" a frame | low to medium |
| 7 | `emit_prefix` without the byte scan (exp 0367's C1, byte-identical) | "~80 % of `emit_prefix` (~15 ms/s)" of the render thread | low (already proven identical) |
| 8 | One packet index per buffer in the unit, built by the first walk and used by the later ones | 8 of the unit's 14 walks; label writes read once instead of 4 times, waits once instead of 3, the piece list once instead of 3 | medium |
| 9 | Measure exp 0437's candidate vg437 (view list keyed on a direct-ranges generation) on the box; no new design | "86,004 rebuilds in 3,035 s", "views 128.1 s" of a 57-minute play (normal) | low for the measurement |
| 10 | Direct display (ADR 0017, D32) in place of the presenter's CPU read | 33,423,360 bytes copied per flip at 3840x2160; "1.42 ms" of "2.01 ms per flip" (0351) | high (a design of its own) |

### 1. Diagnostic work that runs in lean

- **What.** (a) The memory-line thread starts in lean because its word is read through `BC5_DIAG_ENV` and "unset"
  means on (U:10760-10763); every 10 s it reads `/proc/meminfo`, the PSI file and two sysfs files, formats a line, and
  `journal()` drops it (U:1877). (b) DROPPED on 12-01: the maps check thread does not run in lean (it starts only in
  mode 1, U:2497-2501, and the mode is 0 in lean, U:2489-2490); exp 0448's row was wrong for this tree. (c) The first LOAD_SH_REG_INDEX loop (U:15015-15035) exists for `loop_bound_copy`, whose words
  cannot be set in lean (U:14304); the block twenty lines below reads the same pairs again (U:15050-15057). (d) About
  30 clock reads per submission feed lines that lean never writes (exp 0448 row 25).
- **Change.** Compile (a), (b) and (d) out with `#ifndef BC5_LEAN`; in (c) keep the second read only (it does the same
  `pgm` / user-data tracking) and call `loop_bound_copy` from it in the normal build.
- **Saving.** Small: a few syscalls per second, one table read per packet. Its value is that lean matches its rule.
- **Measure.** Lean word count and `strace -c -f` of 30 s on a lean run (no open of `/proc/meminfo`); flips/s must
  overlap.
- **What could break.** (c): the first loop has no `tn <= 4096` bound and the second has; a table of more than 4,096
  pairs is tracked today by the first loop only. Keep that case as it is.
- **Closed register.** Exp 0432's inventory names the duplicate read: "the duplicate table read and the argument read
  under `GPU_CHECK` decide nothing"; risk "none for the duplicate read". Never built. Exp 0448 rows 8 and 25 name the
  lean leaks as findings; no removal was run. Not a rerun.

### 2. The light-buffer probe

- **What.** For a buffer with no draw, dispatch or nested IB, `submit_now` runs the whole policy filter into a fresh
  vector and throws the output away, only to learn whether any operand is unmapped (U:14646-14653). The next line
  (`k1f412_pass`, U:14683) walks the same buffer and checks every operand against the same index; a third walk does it
  again when something was dropped (U:14655-14666).
- **Change.** One operand walk before the syncs returns three answers: any unmapped operand, the pages for
  remember-unmapped, and `k1f412`'s list of ranges to force. The filter is not called for the probe.
- **Saving.** One filter pass and one allocation per light buffer. Records: "probe 1.3 ms" a frame and "0.13" ms per
  dcb submission (exp 0432, normal); "probe 27.7 / 38.3 / 117.5 s" per run (exp 0437, normal). Lean: unmeasured.
- **Measure.** Lean A/B; Render Thread `perf` share of `policy::filter` called from `submit_now`.
- **What could break.** The filter counts an "unmapped drop" by its policy table; `memory_operands` may name an operand
  the filter would not drop, or miss one. A mismatch changes when a forced sync runs, not the packets. The test build
  runs both and counts disagreements before the old one is removed.
- **Closed register.** Exp 0432 rank 4: "unmeasured; one extra filter pass + a vector per light buffer ... goes with
  W3"; not built. Exp 0438 u438 moved the `k1f412` walk outside the mutex: "does not show at the frame level"; that
  moved a walk, it did not remove one. Named change since the probe was added (exp 0037): the anonymous walk it was
  meant to avoid now runs on its own thread (exp 0432 W, kept), and `k1f412` (exp 0412) did not exist then.

### 3. Backend: one copy less

- **What.** The main buffer is copied source -> `main_buf` by the filter (D:1323), `main_buf` -> `image` (D:1538), and
  `image` -> the uncached slot (D:1638). Nested pieces are already filtered straight into `image` (D:1547-1548).
- **Change.** Run the re-point pass and the size split on `main_buf`, then copy `main_buf` straight into the slot;
  `image` holds only the prologue, pieces, flags.
- **Saving.** One copy of every submitted dword of every main buffer. No lean number exists; the stream size is
  "5-6 M dwords/s" (exp 0162) and `__memmove_avx_unaligned_erms` is among the host's top three symbols on lean
  (exp 0438 l.2048).
- **Measure.** The copy shim of exp 0438 counts only copies of 256 KiB or more, so use the Render Thread `perf` share
  of memmove on lean, and instruction counts per frame (the form of exp 0442 run 8).
- **What could break.** `ib_split` (D:1613-1616) reads the executed image as one span of prologue + buffer; it must see
  the same bytes. The byte-compare test covers it.
- **Closed register.** F66 ("copied once") and exp 0061 cut the filter's cost; no experiment tried to remove this copy.
  Exp 0432 rank 3: "the copy cannot go while packets are rewritten; single passes can be merged": that is about copy 1,
  which stays.

### 4. Backend: four walks folded into the filter's

- **What.** After the filter, `executed_offsets_of` (D:1128) walks source and copy again to list surviving packets;
  `any_checked` (D:1431) looks for indirect packets; the re-point pass (D:1563-1599) looks for INDIRECT_BUFFER packets;
  `has_draw_or_dispatch` (D:1153) looks for a draw. The filter visited every packet and knew each answer.
- **Change.** The filter fills the executed-offset list and three small lists (indirect packets, IB packets, first
  draw) as it goes. The later code reads the lists.
- **Saving.** 3 full walks and 1 partial walk per job, of 7. Records: backend "prepare 2.9 ms" a frame (exp 0432,
  normal); `indirect_check` "1.5 %" and `policy::filter` "1.4 %" of the Render Thread (exp 0412 section 24, one ring).
- **Measure.** As proposal 3.
- **What could break.** Passes between the filter and these walks insert packets (`ds439`, `indirect_check::apply`,
  the state stack's pop), so recorded offsets shift; the lists must be taken after the last insertion or shifted with
  it. The existing `new_at` map of `indirect_check` shows the pattern.
- **Closed register.** None found. Exp 0352 (batched CP check, "not worth integrating", 0.27 %) changed the packets;
  this does not.

### 5. The mapping list read from the kept index

- **What.** `heap_guards_apply` copies the whole device mapping list and sorts it (U:5559-5560) on every layout change;
  `sync_mappings` copies it at U:4513. The backend keeps the same list sorted and edited in place since exp 0438 A2
  (D:937-942), and `hint_targets` already reads it (U:5673).
- **Change.** Both callers take `sorted_mappings()`.
- **Saving.** One copy + sort of the list per layout change. Records: about 17,000 (exp 0169) to 21,540 (exp 0380)
  mappings; exp 0438's lean shim counted "52,935" copies of 256 KiB or more from `sorted_mappings()` on bc5-ring alone,
  before A2.
- **Measure.** The copy shim on lean, his scene: copies of 256 KiB or more by caller.
- **What could break.** `heap_guards_apply` maps guards while it walks; with the live index it must take the snapshot
  once before it edits, as today's copy does implicitly.
- **Closed register.** Exp 0346 (lazy table, kept), exp 0432 M (merge, kept), exp 0438 A2 (baked; "the second-title
  gain is unmeasured"), exp 0438 build 12 ("about 1 s per 420 s saved", closed). This proposal only moves two leftover
  callers to what A2 built. Whether it is worth a build depends on question Q4.

### 6. Pending compute buffers on the ring thread

- **What.** While an acb waits in its guest queue the ring thread polls every 200 µs to 1 ms (U:1496-1507). On each
  poll an acb with an indirect dispatch is copied whole into a vector to ask which ring it may take (U:6584), and
  `acb_ready` walks it whole to find its waits (U:6808-6896). The answer is not kept; the copy is made again at submit
  (U:10795).
- **Change.** At the first poll keep, per pending acb: the ring answer and the list of (wait offset, label address,
  reference). Later polls read only the labels.
- **Saving.** One copy and two walks per poll per pending acb. No count of polls per acb is recorded.
- **Measure.** Lean: `perf` share of the bc5-ring thread (exp 0412 section 25 recorded it at "27 % of a core").
- **What could break.** The console's CP reads the buffer when it runs it; the host reading it once at the first poll
  instead of at each poll could differ only if the title rewrites a buffer it has already submitted. The test build
  counts buffers whose hash changed between first poll and submit; a non-zero count stops the proposal.
- **Closed register.** Exp 0438 INFLIGHT_NG (per-poll scan of pending writers; guarded form "-0.24 %, overlapping",
  baked) is a different scan. Exp 0173 (fast poll, "reverted") changed the poll rate; this does not.

### 7. `emit_prefix` without the byte scan

- **What.** Every drawing dcb gets a prefix built by scanning 28,672 "has" bytes (`full_state.hpp:104-108`) to emit
  about 1,150 dwords.
- **Change.** Exp 0367's C1: keep the list of set registers as they are set; the emitted dwords are identical.
- **Saving.** "~80 % of `emit_prefix` (~15 ms/s)" of the render thread (F483).
- **Measure.** Lean A/B in his scene and on the route; `emit_prefix`'s share on lean.
- **What could break.** Nothing in the stream: exp 0367 compared every prefix packet by packet.
- **Closed register.** Exp 0367 verdict: "No measurable frame-rate gain."; "kept as a candidate for later". Named
  change since: it was measured on one GFX ring, where the GPU was the limit; since exp 0428 (compute rings) and
  exp 0436 (kernel submit outside the mutex) the Render Thread's host share is what short frames spend, and exp 0438's
  lean profile names `Tracker::emit_prefix` among its top symbols. That is the written reason to measure it again; it
  was never measured on lean.

### 8. One packet index per buffer in the unit

- **What.** Each of these walks parses the same headers to find a few packet kinds: waits (U:10148, 9460, 8616), label
  writes (U:9455, 7363, 8518), draws (U:8347, 14634), INDIRECT_BUFFER targets (U:14836, 15649), LOAD tables
  (`full_state`, U:5789, 15015, 15050).
- **Change.** The first walk (`piece_check`'s tracker apply, which already visits every packet and reads every table)
  fills a small index per buffer: offsets of waits, label writes, draws and dispatches, IB targets, LOAD tables, and
  the colour and depth bases it saw. The later passes read the index; the chain carries it with the segment's offset.
- **Saving.** 8 of 14 walks and the repeated table reads. No number exists; this is the item the lean per-part split
  (Q1) must size before any work.
- **Measure.** Lean A/B; `submit_now`'s share on lean (it is the first of the host's top symbols).
- **What could break.** A buffer split at a wait gets a host-built head and rest: the index must be cut with it. A
  pass that today sees a later state of guest memory (a table the title rewrites between the per-buffer walk and the
  per-chain walk under the mutex) would see the earlier one. `hint_targets`' comment says tables are written "right
  before submitting", so the index is taken on the same thread at the same point; the test build compares the old
  walks' results with the index and counts differences.
- **Closed register.** None: every earlier experiment added a walk; none merged them. Exp 0438 p438 (prologue merge,
  "no gain") merged emitted packets, not walks.

### 9. vg437, measured

- **What.** The view list is rebuilt from the range table on every generation change: "86,004 rebuilds in 3,035 s of
  play, 28 a second" over "29,172 views" (exp 0437).
- **Change.** None new. Exp 0437's candidate keys the rebuild on a generation that moves only when direct ranges move.
- **Closed register.** Kept lists and incremental rebuilds failed three times: exp 0415 S2 "saves nothing as built",
  exp 0432 V "still slower than off", exp 0438 e438 "refuted". vg437 is none of them (it skips rebuilds, it does not
  keep or patch the list) and has one run: "view builds 14076 against 15158". It is the only open item here; this
  audit proposes no fourth kept-list design.

### 10. Direct display

- **What.** Every flip the presenter drops its cached image and reads the whole surface from guest memory into a
  Vulkan staging buffer on the CPU (p0001:7392-7398), then copies it twice on the GPU.
- **Change.** ADR 0017 / D32, already the decided target: the flipped surface is displayed directly. This audit adds
  only its size to the ranking: it is the largest single copy of guest data per frame in the lean path.
- **Closed register.** Exp 0351 parked a part (0.49 ms); exp 0252 removed the scratch allocation; F434 parked. Not a
  new experiment: it belongs to ADR 0017's work.

## Left out, with the reason

- **DMA snapshot, the flat chain copy, the soft-CP replay walk and its waits**: exp 0448 rows 24, 23 and 9 own them,
  each with its proving run. Removing the snapshot changes when the GPU reads the data, so it is not a cost-only change.
- **The chain copy (G8)** and **filter copy 1 (B1)**: needed while packets are rewritten and submissions are joined
  (ADR 0010; exp 0125 "Negative" for fewer submissions as such).
- **The anonymous check by events** (exp 0432 A, "a regression") and **zero-page skip** (F818): closed.
- **Mapping rebuild by diff** (exp 0432 X, never taken while K1r is on; exp 0438 build 12 closed): no new reason.
- **The full-state tracker and prefix themselves, hints, the direct sync's polling**: they exist because of the shared
  GFX ring state and import-by-CPU-writes. Removing them is the per-queue command processor work ordered on 11-30 and
  the map-time import design, not a copy audit.

## Questions for the top session (need a measurement on the box; not runs I ask to start)

- **Q1.** Is there a lean per-part split of one ordinary frame of today's shared build (filter, tracker, prefix,
  copies, hints, operand pass)? I found none. Proposals 3, 4 and 8 cannot be sized without it. A lean `perf` of the
  Render Thread by symbol, as in exp 0438 l.2040-2052, would answer it.
- **Q2.** How many light buffers a frame take the probe (U:14646) on each title today? The 1.3 ms figure is from a
  normal build of 11-17.
- **Q3.** How many polls does a pending acb see on the ring thread before it is submitted, and how many of them copy
  it (U:6584)?
- **Q4.** After the A1 / A2 bake, does the copy shim of exp 0438 still show `sorted_mappings()` or mapping-list copies
  of 256 KiB or more? The only record is from before the bake. (A repeat of a closed measurement; the written reason is
  that the code it measured was replaced the same evening.)
- **Q5.** How many layout-generation changes a second in play, i.e. how often does `heap_guards_apply`'s copy and sort
  run (U:5544-5560)?
- **Q6.** What does the journal's "dma snapshot" line say per frame today? "about 720 KiB twice a frame" is from F146.
- **Q7.** Is the deployed backend archive built from the `backend/src` on main as read here (direct.cpp at
  `f6f7604a`)? The pass list of section 1c assumes it.
- **Q8.** Does a lean run open `/proc/meminfo` every 10 s (proposal 1a)? A 30 s `strace -c -f` of any lean run shows it.
