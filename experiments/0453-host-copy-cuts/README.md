# 0453 — host-copy-cuts

**Question.** Which host-side copies, walks and allocations named by the 2026-12-07 audit of the submit path can be
cut so that the GPU gets the same bytes, the code gets simpler, and lean does not regress on the first three titles?
(The maintainer's order of 2026-12-07: evaluate and implement the optimisations first, test on the first three titles.)

**Scope.** Out: C1 (frame copies, exp 0452 / ADR 0017), the fourth title (exp 0451). Written up, not built: B5
(incremental VMA list), B9 (CP DMA on the GPU).

**Basis.** Shared builds = kit u1 of exp 0451: unit `bc5LleAgc.cpp` 3996bf6c, `switch_defaults.hpp` 34d9977f, the
backend export `direct.cpp` 8b628407 (3,017 lines; main's `backend/src/direct.cpp` c666fb63 is older, so the audit's
backend line numbers fit neither exactly). Read on the box 2026-12-07 23:32.
Exp 0449 (mem-copy-cuts) already wrote and byte-checked cuts 1, 3, 4, 7, p2, p5, p8 on bake 0448f (third title,
`DIFFERENCES 0`, lean +0.8 to +1.1 %); never baked. They are reused here as they are (their patchers go by anchors), not
redone; p6 stays dropped (its premise is false, exp 0449).

**Setup.** One private build from exp 0449's chain, a private copy `mcachain453.sh` (own directories under
`~/bc5-work/exp0453`, the kit files from `~/bc5-work/mca`), started by `start453.sh`. Cuts `1 3 4 7 p8 p2 p5 a6`, each
behind its word, all off unless "1"; compare word `BC5_MCA_CHECK=1` (normal only). New here: cut a6 (`mk453.py`,
word `BC5_0453_BOS`). Every arm runs with the settings file `run453.env` = the shared `bc5-run.env` plus
`BC5_DIRECT_FLAT_APERTURE=0` and `BC5_DIRECT_FLAT_APERTURE_PIECES=0` (the top's condition: the ten-ring module sets
the console's flat apertures; the shared rewrite, fixed by mb451, is not baked). Ten-ring module. Per title: one normal
compare run with every word on, then lean off/on pairs (same private binary, words off vs on), same route, warm cache;
second title RT on. The off arm is the private lean with every word off (the old code path in the same binary), not the
shared lean: same layout and link, so the pair differs only in the cuts.

## Item table (verification against the current code)

Status: confirmed / refuted / changed (the claim holds only in part on today's code). Decision: kept (in the build) /
cut (claim false, nothing to do) / deferred (with the reason).

| Item | Claim | Status on the current code | Decision |
|---|---|---|---|
| A1 #2 | element copy `main_out → image` (`direct.cpp:1538`) | confirmed | kept: exp 0449 cut 3 (`BC5_MCA_ONE_COPY`) |
| A1 #0 / B0 | chain buffer copies the guest IB | confirmed (`chain_append`) | deferred: submitting guest segments in place is a design of its own (exp 0163's TODO); not in this build |
| A2 | short list scans every userptr × touched span | changed: the scan holds, but userptrs are few (guest memory is memfd-shared, `direct.cpp:969` comment); the shared side already bisects (exp 0170) | deferred: small, adds code |
| A3 | `getenv` per submit (ds439) | refuted: `static const` lambdas, read once (`direct.cpp:1405-1412`) | cut |
| A3b | `points()` vectors, `insert_before` copy | changed: only when a wait is inserted; empty result allocates nothing | deferred |
| A4 | `any_checked` pre-walk + `apply` copy | confirmed (`:1431`) | pre-walk kept: exp 0449 cut 4; in-place apply deferred (copy only when a dispatch is checked) |
| A5 | `executed_offsets_of` walks again | confirmed (`:1324`, `:1551`) | kept: exp 0449 cut 4 |
| A6 | `bos` reserve per submit | confirmed (export `direct.cpp:2655`), small (userptrs few) | kept: thread-local kept vector (`BC5_0453_BOS`; submits run on several threads, exp 0436) |
| A7 | `FilterOptions` copied per nested piece | changed: on the export each piece's options differ (pw439, xq439, xq448 per piece), so one copy per submit would need a per-piece reset | deferred: no simpler form |
| A9 | `syncs` vector | refuted for current defaults: block runs only with `GPU_CHECK` off (`:1373`) | cut |
| A10 | `has_draw_or_dispatch` walk | confirmed (`:1655`) | kept: exp 0449 cut 4 |
| A10b | `std::find` dedup | confirmed, short-list path only, small lists | deferred |
| A13 | `getenv` at `:1300` per submit | refuted: `static const` | cut |
| A14 | `Device::mappings()` rebuild | confirmed; callers are layout-change paths | kept: exp 0449 p5 (read the kept index) |
| B4 | `sorted_mappings()` rebuilt and sorted up to 6× per submit | refuted: with exp 0438 A2 (on) it returns the kept index (`direct.cpp:942`); cost is a lock + refcount | cut |
| B1 | probe filters into a throwaway vector | confirmed where p2's anchors apply | kept: exp 0449 p2 (`BC5_MCA_PROBE_WALK`) |
| B2 / B10a | repeated walks, `f10_note` find | confirmed | kept: exp 0449 p8 (`BC5_MCA_PKT_INDEX`, one packet index per buffer) |
| B10b | per-EOP `make_shared` copy | confirmed (`chain_soft_push_copy`, 6 dwords per EOP) | deferred: about 60 small allocations a second; a ring needs a lifetime proof through the completion queue |
| B11 | 50-µs spin at the in-flight cap | changed: the global cap is off since exp 0448 (`BC5_0448_INFLIGHT_CAP` unset); only the per-ring slot wait spins, when a ring's slots are all in use (rare) | deferred |
| B3 | k1f412 walk per submit | confirmed | partly: p2 asks k1f412's walk instead of a throwaway filter; folding the rest is p8's later step |
| B6 | survey reads the tables twice | confirmed | partly: cut 1 (lean compile-out of the first read's diagnostic part); the table cache is a design |
| B7 | dc439 copy per GFX submit | confirmed | deferred: the DCC state work stays until a byte-identical in-place form is written |
| B8 | aperture fixup per program | changed: runs with `BC5_DIRECT_FLAT_APERTURE=1` (kSoft); off in every arm here (module apertures), and mb451 removes it | cut here by condition (a), not by this experiment |
| D1 | APR reads through a staging vector | refuted: `KYTY_BC5_APR_POSIX=direct` is a fixed default (kFixes, exp 0415): reads go straight into guest pages, staging only on EFAULT | cut |
| D2 | save data through a vector | confirmed (`libSaveData.cpp`) | deferred: save operations are rare, not a per-frame path |
| B5, B9 | VMA re-walk, host CP DMA | not checked line by line | written up only (designs; see below) |


## Written up, not built

- **B5 (incremental VMA list).** Today the forced sync walks every guest VMA (and pagemap when anything is swapped) on
  the submit thread, throttled to once per 50-100 ms. The design: the memory layer already sees every guest
  mmap/munmap/mprotect; keep the anonymous-range list there, edited at each call (d432's anon_sync is half of it), and
  let the submit path read the list's generation instead of procfs. Pagemap reads leave the submit thread entirely.
  Acceptance: the same import decisions (compare word: the old walk runs every Nth sync and the lists are diffed).
- **B9 (CP DMA on the GPU).** The host executes COPY_DATA/WRITE_DATA with CPU word copies. The console's CP does them.
  The design: leave the packets in the stream when source and destination are mapped (GPU-visible), so the CP runs
  them; keep the host path only for operands the filter cannot map. That needs the mapping guarantee that ADR 0017 /
  one-memory work is building, so it waits for that.

## Result

Series and tables in `RUNS.md`. One private build (normal d5e7ed6b, lean 70ce0038, archive 0e2223db) with cuts
1, 3, 4, 7, p2, p5 (exp 0449's) and a6 (new), each behind its word.

- Byte identity: every compare run on the three titles reports `DIFFERENCES 0` for every cut with a compare.
- Lean A/B: first title accepted (+2.8 %, inside the 3.6 % off spread); second title accepted (−1.9 %, inside the
  off spread); third title accepted after three runs each way (−0.3 %, inside the 2.7 % off spread; two runs each had not settled it).
- Three GPU faults, all in runs with every cut off: two at the runner's stop (F950's exit-fault class), one start-up
  hang 10 s after a run ended (the top classes them).
- p8 left out (its patcher does not fit kit u1's `submit_split`); to be re-anchored later.

## Verdict

The cuts are byte-identical on all three titles and pass the no-regression rule on all three (first +2.8 %, second
−1.9 %, third −0.3 %, each inside its off-off spread): accepted for the bake. **Baked 2026-12-08 02:30** together with exp 0451's mb451: the shared builds are normal
32024220, lean b0c8428e, archive b2fc1766, tree diff 19ebcff4 (RUNS.md, "The swap"). The exit fault (F950 class) stays
open, with tonight's four cases in RUNS.md. Not
pushed. Open: p8's re-anchor on kit u1; the three GPU faults of cuts-off runs (the top's to class).

**Closed 2026-12-08.** Baked into the shared builds at 02:30 (HANDOFF F961; patch 0007, tree diff `19ebcff4`). Open
after it: p8's re-anchor (HANDOFF Q50) and the exit fault (F950).
