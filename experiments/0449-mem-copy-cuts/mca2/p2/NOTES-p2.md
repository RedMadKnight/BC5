# Kit mca2, part p2: the light-buffer probe as one operand walk

## Bake 0448f (b) (2026-12-02): re-anchored onto unit 3ac8bbf4

New unit 3ac8bbf4 (LF, 23,539 lines; "F:" below), previous 9102ff4e (bake 0448d, "D:"), new backend `be-f`
(`policy.cpp` 85aa4072, was e8541e0a; `policy.hpp`, `reg_catch.cpp`, `reg_catch.hpp`, `ib_chain.hpp`,
`pm4-policy.tsv`, `policy_tsv.hpp.in` unchanged by md5). Laptop only, nothing on the box, no source outside this
folder edited.

**What failed and why.** Both patchers stopped at `assert i_pr - i_fn < 8000` ("the probe is no longer near the head
of submit_now"). exp 0439's code merged into submit_now BEFORE the device mutex (F:19549-19631: pl439_gate,
Pl439Inflight, C105Step, lp439/pq439/sh439, the rr439 ring rule and mode d, the ser439 holds; xw_mark calls at
F:19646, 19648, 19658, 19660, 19662), so the probe (F:19707) is now ~160 lines from the head (F:19545). Every other
anchor and asserted fact held. The 8,000-character limit was a stand-in for "the probe is in submit_now, behind the
mutex"; it is replaced by that, checked directly, plus a stronger fact (below).

**(1) The probe's new place, and the path from it to the syncs: classes.**

| What p2 cuts or rests on | 3ac8bbf4 | Class |
|---|---|---|
| include anchor `#include "bc5/direct.hpp"` | F:47 (D:46) | a |
| probe at the head of submit_now (the failed fact) | submit_now F:19545, mutex F:19661, wedged check F:19667, probe F:19707-19709 | b: the check is now "no function ends between the head and the probe" + "the mutex, then the wedged check, then the probe" + the code from the wedged check to `FilterOptions probe;` (F:19667-19708), comments stripped, equal to the code this part read (force_sync starts true, urgent_sync false, remember_unmapped and lazy_unmapped as read, lazy_pages declared empty, the heavy/light scan unchanged, a fresh FilterOptions). Same in D:14551-14592. |
| HEAD `probe.mapped = ...` | F:19709 | a |
| the filter probe (scratch, FilterStats, filter, `force_sync = ...`) | F:19710-19713 | a |
| `if (force_sync && remember_unmapped)` | F:19714 | a |
| the second walk | F:19715-19726 | a |
| TAIL (`now`, `known`) | F:19727-19728 | a |
| BEHIND (probe end to `if (!lazy_pages.empty())`) | F:19738-19749, text unchanged | a |
| `lazy_pages` named 7 times; `remember_unmapped` read line | 7 (also force_sync 8, urgent_sync 3, lazy_unmapped 5, as in D); F:19689 | a |
| `ww412_packets`, `k1f412_pass`, `sync_mappings`, `direct_sync`, `covered_sorted`, `ww412_name` bodies | F:7535, 7678, 5949, 5805, 6215, 4744: identical to D's text | a |
| `dt412_pass` body (between the probe and the syncs) | F:8502: new tg439_scan block F:8505-8508 (its own snapshot; reads with process_vm_readv only with BC5_0439_DT_TGT), di439 dump F:8509-8536 (BC5_0439_DI_DUMP, its own snapshot, journal only), dt439/pr439 notes and counters inside `take`, dt439_maps_once / gw_start / a 10 s journal line F:8583-8593 | d, no cover needed: none of it can read or write `force_sync`, `urgent_sync`, `lazy_pages` (locals of submit_now, named nowhere else) or the probe's snapshot `have_p` (a local of the probe's block, out of scope there); the probe has answered before dt412_pass runs, and the syncs take the same two flags as before |
| `direct_sync_one` (driven by `direct_sync(force)`) | F:5342: census diagnostics F:5366-5370 (mg439/gv439/vz439) and a counter F:5780-5786 (cl439), all `#ifndef BC5_LEAN` | d, no cover needed: none reads `force`; what a forced sync does is unchanged; what the probe must answer is unchanged |
| code before the mutex (rr439/ser439 holds of up to 50 ms) | F:19549-19631 | d, no cover needed: it runs before the lock and before the probe's snapshot (F:19707), so the probe still asks about the mappings as they are under the lock; it reads no probe state |
| new callers of submit_now | ex113 F:9610 and ex448c F:10060 (WRITE_DATA to a label, memory, 32/64-bit: light), xqproof F:21811 (WAIT_REG_MEM on a label + one-dword NOP: light), sr439c-dcc F:21658 and dc439 F:21959, 21994, 22003 (dc0439 builds draws: heavy, the probe does not run) | d, covered: the walk equals the filter for any stream (test A/B); the light shapes are now tested in their exact form (test section D, 6,000 buffers x remember on/off, every `mapped` kind). xqproof is the case the bare `memory_operands + mapped` would get wrong (a wait label is never an unmapped drop); D asserts it never forces the sync. ex448c runs from its own thread loop: submit_now takes g_dev_mutex as before, the kit's counters are atomics, its words are function-local statics. |

Nothing new between the probe and the syncs uses the probe's output or changes the question it must answer.

**(2) policy.cpp 85aa4072 against e8541e0a.** The only change is F-backend `policy.cpp:723-731` (exp 0439, tag uc439,
`BC5_0439_REL_DST_MEM=1`): inside `case Verdict::Pass/Rewrite/Split` of the output switch, it clears RELEASE_MEM's
DST_SEL bits in `out[i + 2]` and counts the rewrites in a static atomic. It stands after the verdict chain
(P:518-586) and after the `unmapped_drops` count; it reads and writes only the output copy; it cannot change `v` or
any `FilterStats` field. `policy.hpp` is unchanged (md5 ebea3dec), so `FilterOptions`' defaults are unchanged.
**p2's predicate (`reaches_mapped_test`, `usable()`) is still exactly the filter's for the probe's option set; the
logic of `p2.hpp` did not change.** Only its comment changed (it names the md5 it was read from; it now names both and
says why the change cannot move the count): `p2.hpp` md5 fbcc4c98... -> 2ebec2d28e49afb029fa26d6504958df, the
after-acceptance header a950fde0... -> fb4220350f152a3ea9c6af094c1fd6cf (105 lines, still 56 of code).
One more diagnostic now sees a light buffer once instead of twice (add to (d) below): with `BC5_0439_REL_DST_MEM=1`
the count in "[bc5] exp 0439 (tag uc439): N RELEASE_MEM data writes given DST_SEL MEM" no longer includes the probe's
throwaway copy. What the GPU receives is rewritten by `Device::submit`'s own filter as before.

**What changed in the kit.**
- `mkp2.py`, `mkp2_final.py`: the distance check replaced as in the table; line numbers of D and F in the comments;
  they print which submit_now form they found. Every other safeguard as before (anchors exactly once, refusal on a
  second run and on the test form, `#if`/brace balance, LF/CRLF, undo check). The cut itself is unchanged.
- `p2.hpp`: comment only (above).
- `test_p2.cpp`: new section D (the new callers' light shapes).
- `dryrun_p2.sh`: runs on either unit; a unit of bake 0448f or later (submit_now calls `pl439_gate`) is refused with
  a backend whose `policy.cpp` is not that bake's (no tag uc439), so step 1 links the new filter; with that filter it
  also runs 60,000 streams with `BC5_0439_REL_DST_MEM=1` (the rewrite must run and the counts must not move); an
  optional fourth argument holds the walk against a second backend's filter as well.

**Counts (laptop, VS clang++ 22, `-std=c++20 -Wall -Wextra -Werror`).**
- test_p2 against the NEW filter (85aa4072): 240,000 streams, A 240,000 probes with remember on, yes 58,425, pages
  120,733; B 240,000 runs with random tables/options, yes 55,688; C 30,000; D 6,000 (yes 1,160, pages 2,557); naive
  predicate differs in 1,130; PASS. With `BC5_REG_CATCH=log` 60,000: PASS. With `BC5_0439_REL_DST_MEM=1` 60,000:
  PASS, same counts, the rewrite ran (513 at its last power-of-two line).
- test_p2 against the OLD filter (e8541e0a): the same counts, PASS (in both dry runs, as "the other filter").
- Block hash (stand-in cut from the patched unit, linked with be-f's policy.cpp on 3ac8bbf4): `f1fee98a5147e7e5`
  for normal and lean x no word / word / word + `BC5_MCA_CHECK=1`, DIFFERENCES 0, and for the final form normal and
  lean; with the catcher `ece080369ee16cb8` (old probe alone). Same hashes on 9102ff4e and on 49237a33.
- md5 with p2 ALONE: 3ac8bbf4 -> test form `e4725aabac539640f5f833198ac8c3da`, final form
  `e3c8bee7147e6b1931f44fffb9bd6ab4` (23,539 -> 23,525 lines); 9102ff4e -> `163f4fa0b0d77c7d109b6705830c495b` /
  `3df567b2810da949aa9bb82a0b25787f`; 49237a33 -> `c34ce907...` / `6284845c...` (as on 12-01: nothing lost).
- What goes and what stays: unchanged from (d) below (per light buffer: 1 allocation, 1 full read and 2 full writes
  of the buffer, and the second walk go; the heavy/light scan, k1f412_pass, ww412, dt412 stay), plus the uc439 count.
- Mutation by hand on the new code: (1) a copy of 3ac8bbf4 with `bool urgent_sync = false;` made `true`: mkp2.py
  refuses ("the code from the wedged check to the probe is not what this part read"); the same patcher with that
  guard removed applies (md5 7850a912...). (2) `p2.hpp` without its `self_waits_only` line, `test_p2 0` (section D
  alone): FAIL on the xqproof shape. (3) the dry run on 3ac8bbf4 with the 0448d backend: refused at step 0.

**Not verified (in addition to (f) below).** A box build of either form on 3ac8bbf4; be-f's `direct.cpp`
(`Device::submit`'s filter use) was not read: this part does not touch it. The bodies of tg439_scan's callees
(`c105_collect`, `tg439_note`), `pr439_*`, `dt439_*`, `mg439_census`, `gv439_census`, `vz439_look` were not read
beyond their call sites (they cannot reach submit_now's locals; whether they map memory was not checked, and would
matter only as it always did: after the probe). The exp 0439 code before the mutex was read for what it touches,
not for its correctness. **The part should NOT be dropped on 0448f.**

---

Word: `BC5_MCA_PROBE_WALK` (test form). Compare word: `BC5_MCA_CHECK`. Prepared 2026-12-01 on the laptop; nothing was
run on the box, nothing is committed, no source outside this folder was edited.

Sources read: the unit `bc5LleAgc.cpp` (LF, md5 `49237a33ba243ba855af4040a077eba8`, 17,235 lines; "U:" below), the
backend's `src/policy.cpp` (md5 `e8541e0a7f5b090b3a867a0549ae5040`; "P:"), `include/bc5/policy.hpp` (`ebea3dec...`),
`include/bc5/reg_catch.hpp`, `policy/pm4-policy.tsv` (`08716ba6...`).

## (a) Closed-register check (before code)

Searched: `bc5/experiments/*/README.md` and `bc5/docs/HANDOFF.md` for `unmapped_drops`, `REMEMBER_UNMAPPED`,
`scratch(num`, "probe", "throwaway", "light IB", "filter probe".

| Record | What it says about this cut | Verdict, quoted | Rejected for |
|---|---|---|---|
| exp 0432 (host work profile), inventory rows W1, W2 and rank 4 | names the pass: "W1 + W2, the throwaway probe pass of light buffers", guess "unmeasured; one extra filter pass + a vector per light buffer", removal risk "goes with W3" | its Verdict lists what was removed ("D: no blocking drain at unmap, W: the anonymous-map check on its own thread, M: the mapping merge instead of the sort, S and P: submission slots ..., R: a refused submission ends the game with a record"); the probe is not among them | nothing: **never built** |
| exp 0412 (memory guardian), cost list, README l.2053 | lists "a throwaway probe pass for light buffers" among the per-submission copies and walks | no removal was built | nothing: named only |
| exp 0037 (the probe's origin, U:14619 "experiment 0037", "run 82") | added the probe so that a light buffer with all operands mapped does not force the sync walk | "**Verdict.** Passed for speed: a frame of the first 3D scene went from 147 ms to 39 ms ... the host's sync went from 34 to 8 ms a frame" | - (it is the pass's reason, not an attempt to remove it) |
| exp 0103 (remember-unmapped, F163) | added the second walk and the 2-second memory. "The packet is dropped either way, so the GPU stream is the same. Only host time changes." | "**Verdict.** Partly passed. The host's share is fixed: the knob removes 9 ms a frame (16.9 → 18.2–18.6 fps in the intro)" | - (origin of the second walk) |
| exp 0415, README l.940-942 | describes the probe's meaning as this part keeps it: "an operand of the command buffer inside it is seen by the filter's probe, the packet is dropped as today (`unmapped_drops`) and the call is urgent" | - | - |
| exp 0438, u438 (README l.880-892; cited by the audit's PLAN.md) | moved a `k1f412` walk, did not remove one: "**It does not show at the frame level.**" | closed as no gain | "no gain", and it is another change |
| `docs/HANDOFF.md` | F163 (remember-unmapped) only; no row about removing the filter probe | - | - |

Result: **this cut was never built and never rejected.** It is not a rerun. Under the rule of 2026-12-01 it needs
no measurable gain; exp 0438 u438's "does not show at the frame level" is a warning about what to expect in flips/s.

## The four things established by reading, before any code

**(1) When `policy::filter` counts an `unmapped_drops`** (P:476-586). One count per packet, when all hold:

1. The packet is type 3 and whole. Length rule P:479-485 (type 0 and 3: count 0x3fff is 1 dword, else count + 2;
   types 1 and 2: 1 dword). A packet running past the end NOPs the rest and ends the loop (P:488-495): no count.
2. `Policy::packet()` is not Drop (P:515, P:518). A packet the table drops is not an unmapped drop. In today's table
   every opcode that has a memory operand is `pass` or `rewrite`, so this decides nothing today; the walk asks it
   anyway (the test uses 24 random tables besides the builtin one).
3. No earlier branch of the `else if` chain P:519-576 takes the packet. With the probe's option set (only `mapped`
   assigned at U:14649; everything else is the struct's default, `policy.hpp`) three branches can:
   - `self_waits_only` is **true by default**: every WAIT_REG_MEM (0x3c) and WAIT_REG_MEM64 (0x93) of 4 dwords or
     more enters P:529 and never reaches the mapped test, whether it is then dropped as unsatisfiable or kept.
     **A wait on an unmapped label is not an unmapped drop.**
   - `drop_gds` is **true by default**: a DMA_DATA with a GDS source or destination, or a WRITE_DATA to GDS, is
     dropped at P:548 (`gds_drops`), before the mapped test. **A GDS copy whose memory side is unmapped is not an
     unmapped drop.**
   - WRITE_DATA with a register destination (P:555). It has no memory operand (P:105-109), so it changes nothing.
   - Off by default and so never taken by the probe: `drop_draws`, `compute_ring`, `drop_offsets`,
     `gds_shadow_va`, `extra_drop`, `mec_indirect_base`.
4. `opt.mapped` refuses one of `memory_operands(packet)` (P:577-584), asked with `(a, bytes == 0 ? 4 : bytes)`:
   - an operand of 0 bytes (INDIRECT_BUFFER of size 0, WRITE_DATA of 4 dwords, DMA_DATA of count 0) is asked as 4;
   - an operand at address 0 IS asked (only RELEASE_MEM / EVENT_WRITE_EOP with DATA_SEL 0, SET_BASE and INDEX_BASE
     with a zero address give no operand at all, P:111-117, P:146-157); `k1f412_pass` skips address 0 (U:6111),
     the filter does not;
   - the LOAD tables have nominal sizes: 4,096 bytes for 0x5e/0x5f/0x61, `count * 4 + 4` for 0x63/0x64/0x9f;
   - the filter stops at the packet's first refusal (one count per packet).
- The plain-SET fast path (P:500-514) is irrelevant: opcodes 0x68, 0x69, 0x76, 0x79, 0x9b have no memory operand.
- The register catcher (P:587-602) runs after the count and cannot change it; with `BC5_REG_CATCH` on it only
  turns the fast path off.
- Nested buffers: the filter does not follow an INDIRECT_BUFFER; and a light buffer holds none (U:14641).

**(2) Is `memory_operands + mapped` the same yes/no? No: it is a superset.** It also says "yes" for an unmapped
wait label and for the memory side of a GDS copy (and would for a table-dropped packet). In the test's streams the
bare predicate differs from the filter probe in about 0.5 % of them (the count is in `dryrun-p2-laptop.txt`).
A false "yes" would force a sync walk the old code does not make, which changes WHEN a sync runs: not allowed.
So the walk is the filter's own predicate: `reaches_mapped_test()` in `p2.hpp` applies rules 2 and 3 with the
backend's public functions (`Policy::packet`, `is_gds_access`, `kOpWriteData`), and `usable()` refuses any option
set in which a branch it does not model is on. **No backend patch was needed** (nothing had to be exported), so
this part has no backend patcher and no backend md5 pin; the dry run prints the md5 of the three backend files and
proves the equality on whatever `policy.cpp` it is given.

The second walk's page list (U:14655-14666) is **a wider predicate than the filter's**: it takes every operand of
every whole type-3 packet, waits and GDS copies included, with no policy. It is what the 2-second memory has
remembered since exp 0103, so the walk reproduces that list exactly (same order, same duplicates) and does not
narrow it to the filter's predicate. Narrowing it would change when `known` is true, i.e. when a sync is forced.

**(3) The mapping snapshot.** The probe takes `g_dev->sorted_mappings()` once at U:14647 and uses that one snapshot
for the filter's `mapped` and for the second walk. The new walk uses the same snapshot, taken at the same line, and
nothing else, so the cut does not depend on what happens between U:14647 and `k1f412_pass`'s own snapshot (U:6097).
For the record, between them on this thread: the probe itself (U:14648-14678: the filter, `memory_operands`,
`covered_sorted`, `timing_now`, the `lazy_unmapped` map), `t_fs415_ds` zeroed (U:14681), `ww412_packets` (U:14682;
U:5947-5976 reads `direct_views`, and calls `ww412_name`, which I did not read). No call that maps is among the
lines I read. Whether another thread can edit the device's mappings while this thread holds `g_dev_mutex` was not
checked.

**(4) What `force_sync` and `urgent_sync` drive.**
- `sync_mappings(force, urgent)` (U:4423): `force` lifts the 50 ms limit (U:4456); `urgent` lifts the 100 ms limit
  of a forced call (U:4460) and the once-a-second limit (U:4465), keeps the call away from the anonymous-check
  thread's early return (U:4446), is counted (`kAnonUrgent`, U:4439, U:4472) and kicks the thread (U:4484).
- `direct_sync(force)` (U:4279) -> `direct_sync_one`: `force` lifts its 50 ms limit (U:3835).
- U:14689-14697 (the pages a forced sync left unmapped go into the 2-second memory) runs when `lazy_pages` is not
  empty; U:14774 prints "(lazy)" in a timing line.
- So a disagreement between the walk and the filter probe would change **only whether and how urgently the two
  syncs run for this submission, and what the 2-second memory holds**. It cannot change a packet directly: the
  probe's filtered copy is thrown away, and the packets the GPU gets are made later by `Device::submit`'s own
  filter, which this part does not touch. Indirectly it could: a false "no" leaves a sync to its time limits, and
  the comment at U:14610-14612 records what a late sync cost ("a table the sync has not seen yet is a NOP-ed LOAD on
  the GPU ... run 29: 52 unmapped operands in the first frame DCB"); a false "yes" costs one sync walk ("~11 ms",
  U:14619). That is why the test holds the walk against the real filter and the compare word exists.

## (b) Every line touched (unit lines of md5 49237a33)

Test form, `mkp2.py`: **14 lines added, none removed, none changed** (the dry run checks this with `diff`).

| Original line | What | Change |
|---|---|---|
| 46 `#include "bc5/direct.hpp"` | anchor | + `#include "bc5/mca2_p2.hpp"` behind it |
| 14649 `probe.mapped = ...` | anchor, unchanged | + 3 lines behind it: `p2_pages`; `p2_mode = bc5::mca2p2::mode(probe)`; `p2_any = p2_mode != 0 && bc5::mca2p2::any_unmapped(...)` |
| 14650-14653 scratch vector, `FilterStats`, the filter call, `force_sync = st.unmapped_drops != 0;` | text unchanged | wrapped: `if (p2_mode == 1) { force_sync = took(p2_any); } else {` ... `compare_answer(...); }` (5 lines) |
| 14654 `if (force_sync && remember_unmapped) {` | unchanged | - |
| 14655-14666 the second walk | text unchanged | wrapped: `if (p2_mode == 1) { lazy_pages = std::move(p2_pages); } else {` ... `compare_pages(...); }` (5 lines) |
| 14667-14668 `const double now ...`, `bool known ...` | anchor, unchanged | - |

After acceptance, `mkp2_final.py`, on the ORIGINAL unit: line 46 + the include; 14650-14653 replaced by one line
`force_sync = bc5::mca2p2::probe(Policy::builtin(), span(ib, num_dwords), probe, remember_unmapped ? &lazy_pages : nullptr);`;
14655-14666 removed. Unit 17,235 -> 17,221 lines. The installed header is `p2.hpp` without its test-form section
(103 lines, 56 without comments and blanks): **the tree as a whole is not less code** (16 lines out, 2 + 56 in);
the unit is shorter and the work per light buffer is less.

Not touched: the heavy/light scan (U:14632-14645), the snapshot (U:14647), the 2-second memory (U:14667-14678,
U:14689-14697), `ww412_packets`, `k1f412_pass`, `dt412_pass`, the syncs, the backend.

Fallbacks of the test form (the old probe runs alone, counted as "fell back"): the option set is not `usable()`
(cannot happen while the struct's defaults are today's), or `BC5_REG_CATCH` is on (the catcher reports, and with
"fatal" exits, from inside the filter: the probe's pass is then left as a place where that happens).
After acceptance there is no old probe to fall back to: a not-usable option set gives "yes" with no pages (the
forced, urgent sync), and the catcher sees a light buffer in `Device::submit`'s filter only.

## (c) What is kept between walks, and what invalidates it

**Nothing is kept.** The walk runs once per light buffer on the buffer in hand and returns two values (the yes/no and
the page list) that live as long as today's `force_sync` and `lazy_pages`. It reads the one mapping snapshot the old
probe took (a `shared_ptr` held for the block, as before). The only state that outlives a submission is the old
`lazy_unmapped` map (U:14630), unchanged. The test form adds eight process-wide counters (no effect on any decision).

## (d) Reads, walks and copies, per light buffer of n dwords

Counted from the code, not measured. "Light" = no draw, dispatch or INDIRECT_BUFFER (U:14632-14645); how many
light buffers a frame a title submits is not known (the audit's open question Q2).

| Work | Today | With the walk | |
|---|---|---|---|
| header scan heavy/light (U:14632) | 1 walk, headers only | 1 | stays |
| scratch vector (U:14650) | 1 heap allocation of 4n bytes, n dwords zero-written, 1 free | 0 | **goes** |
| `policy::filter` (U:14652) | 1 walk that reads all n dwords and writes all n dwords, a verdict per packet, a `FilterStats`, the fast-path table (5 table lookups per call) | 0 | **goes** |
| second walk (U:14655), only when the filter found a drop and remember-unmapped is on | 1 walk, headers + operands | 0 | **goes** (folded into the walk) |
| the walk (`any_unmapped`) | - | 1 walk: one header per packet, `memory_operands` per type-3 packet, `mapped` per operand | new |
| `k1f412_pass` (U:14683) | 1 walk, headers + operands | 1 | stays (below) |
| `ww412_packets`, `dt412_pass` | as today | as today | stay, not this part's |

- Per light buffer: **1 full read + 2 full writes of the buffer (zero-fill and filtered copy) and 1 allocation go**;
  walks over the buffer 3 (4 when a drop is found with remember on) -> 3, none of which copies.
- Per poll: 0. Per layout change: 0. (The probe is on neither path.)
- `mapped` questions: without remember-unmapped the walk asks no more than the filter did (and stops at the first
  "yes"). With remember-unmapped on (the default row of `switch_defaults.hpp`) the walk asks about EVERY operand of
  every type-3 packet, because the page list needs them: for a buffer where nothing is unmapped that is more
  questions than the filter asked when the buffer holds waits, GDS copies or packets with two operands (the filter
  skipped those or stopped early). Each is one binary search in the sorted index. The header says so.
- Diagnostics that see a light buffer once instead of twice with the walk on (and after acceptance): the
  CONTEXT_REG_RMW count at P:430 ("[bc5] ports pack 1: ... seen N" halves for light buffers), and after acceptance
  the register catcher's report for a light buffer.

What stays and why:
- **The heavy/light scan**: it decides whether the probe runs at all; U:14619-14622 ("An IB without draws, dispatches
  and nested IBs touches only its packets' operands"). It could be folded into the walk (one walk giving heavy, any,
  pages); not done here to keep the patch to inserted lines.
- **`k1f412_pass`'s walk** (exp 0412, tag k1f412; "a packet's unmapped operand under a view is imported, not
  dropped", U:5978): not merged, by order. What blocks a merge, for later: (1) it skips address 0 (U:6111), the
  probe must not; (2) it imports as it goes and takes a new snapshot after each import (U:6118, U:6133), while the
  probe's answer and page list must be those of the snapshot before any import (else a sync is forced at other
  times); a merged walk needs both snapshots; (3) it runs for heavy buffers too and has its own off word and a
  log-only mode (U:6091-6095), so the probe's walk must survive `BC5_GUARD_K1_FILTER=0`; (4) it has no policy
  test, the probe needs `reaches_mapped_test`; (5) exp 0434's user-data scan sits inside it (U:6127).
- **`Device::submit`'s own filter pass**: it makes the packets the GPU gets; not a duplicate of the probe.

No "duplicate" given to this part turned out to be needed: the filter probe reads the same buffer, on the same
snapshot, under the same lock, a few lines before, and its output is discarded.

## (e) What the compare word compares

With `BC5_MCA_PROBE_WALK=1` and `BC5_MCA_CHECK=1` (both exactly "1", plain `std::getenv`, read once, lean and normal
alike), for every light buffer:
- **answer**: the filter probe's `st.unmapped_drops != 0` against the walk's yes/no. Kind "answer".
- **pages**: when the old answer is yes and remember-unmapped is on, the old second walk's `lazy_pages` against the
  walk's list, element by element (order and duplicates), before the 2-second memory reads or clears it. Kind
  "pages".
- The OLD answer and the OLD list are used. Counts per kind; the first 16 differences are printed
  (`bc5-direct: mca2 p2 DIFFERENCE: ...`).
- Summary `bc5-direct: mca2 p2 <first probe|periodic|at close>: words ...; N light buffers probed: the walk took T,
  compared with the old probe C, fell back to the old probe F; answered "unmapped" Y; page lists compared L;
  DIFFERENCES n (answer a, pages p)` at the first probe, every 4,096 probes, and from `bc5::mca2p2::summary(when)`.
  Printing is compiled out of lean; counting and comparing are not (`bc5::mca2p2::differences()`).
- Not compared: the walk's page list when the old answer is "no" (it is not used then).

## The proof on the laptop (`dryrun-p2-laptop.txt`)

`bash dryrun_p2.sh <unit dir> <new work dir> <backend dir>`, VS clang++ 22, `-std=c++20 -Wall -Wextra -Werror`.
- Step 1: 240,000 random streams (opcodes from the table's 45 `op` rows plus unknown ones, types 0/1/2, one-dword
  type 3, packets running past the end; 11 kinds of `mapped`) through the REAL `policy::filter`: the old probe and
  second walk (the unit's own 20 lines, checked to be the unit's text by `oldtext_p2.py`) against the walk with and
  without pages and against `probe()`; 240,000 more filter runs with random tables and random usable option sets;
  30,000 not-usable sets. Again with `BC5_REG_CATCH=log` (60,000 streams).
- Step 2: the test-form patcher; second run refused; 14 lines added, none removed.
- Step 3: the block U:14631-14680 cut from the patched unit, compiled normal and lean, 120,000 buffers: one hash
  with no word, with the word, with the word and the compare word; DIFFERENCES 0; with the catcher on the old probe
  runs alone; a word that is not exactly "1" is off.
- Step 4: the after-acceptance patcher on the original; second run refused; refused on top of the test form; the
  test again against the stripped header (same counts); the block normal and lean: the hash of step 3.

md5 chain of the laptop dry run: unit `49237a33...` -> test form `c34ce9075e3fcca1cc9abf3dc7927590` with header
`fbcc4c98029cf723b8b7efe44c302d98` (= `p2.hpp`); -> after acceptance `6284845c09b62ad661730e2b144f7ba9` with header
`a950fde05e1b55a2271c490ff809039c`. Block hash, all six runs of the test form (normal and lean: no word, word, word + compare word) and both of the final form:
`f1fee98a5147e7e5`. The patchers pin no md5 (other parts patch the same unit): the anchors and the asserted facts
decide, and each anchor must occur exactly once.

Files: `p2.hpp` (the logic; installed as `src/bc5/mca2_p2.hpp`), `test_p2.cpp`, `gen_p2.hpp` (stream generator
shared by the test and the stand-in), `oldtext_p2.py` (the test's copy of the old code is the unit's text),
`mkp2.py`, `mkp2_final.py`, `standin_p2.py`, `dryrun_p2.sh`, `dryrun-p2-laptop.txt`.

Mutations made by hand on a copy of `p2.hpp` (60,000 streams each), to see the test fail:
| Mutation | Result |
|---|---|
| the `self_waits_only` line removed | FAIL (2,106 differences) |
| the `drop_gds` line removed | FAIL (252) |
| `bytes == 0 ? 4 : bytes` -> `bytes` | first PASSED: no `mapped` kind told 0 bytes from 4; two kinds added to `gen_p2.hpp`, then FAIL (1,335) |
| the table's Drop not asked | FAIL (1,516) |
| a packet past the end not ending the walk | FAIL (164) |
| page list narrowed to the filter's predicate | FAIL |
| `probe()` not clearing the pages on "no" | FAIL |
| the WRITE_DATA-to-register line removed | **PASS: the test cannot tell** (such a packet has no operand; the line decides nothing today and is kept to mirror the chain) |

## (f) What I could NOT verify

- A whole compile of the unit with either form (box only), and any GCC warning (the laptop compiles with clang).
  Never compiled in the unit's own context: the added `#include` line; everything outside the cut block.
- That `bc5/policy.hpp` and `bc5/reg_catch.hpp` resolve from the unit on the box as they do in the laptop checkout
  (the unit includes `bc5/direct.hpp`, which includes `bc5/policy.hpp`; `reg_catch.hpp` lies beside it), and that
  the emulator links `reg_catch::mode()` (it is in the backend archive: `policy.cpp` calls it).
- The box's `policy.cpp`, `policy.hpp` and table: read and tested here from the laptop checkout only (md5s above).
  If the box's differ, run `dryrun_p2.sh` against them: step 1 decides.
- No real title stream: all streams are generated. The real proof is one normal run per title with
  `BC5_MCA_PROBE_WALK=1 BC5_MCA_CHECK=1` and `DIFFERENCES 0`.
- How many light buffers a frame take the probe, and any time: nothing here is a measurement.
- `mkp2.py` adds no call of `summary("at close")`: I did not look for the unit's end-of-run place. A run prints the
  line at the first probe and every 4,096 probes; differences are printed as they happen (first 16).
- Lines not read: `sync_mappings` beyond its head (U:4423-4484 read, the rest to U:4690 only searched for `force`,
  `urgent`, `must`), `direct_sync_one` beyond U:3835 (searched for `force`), `ww412_name`, `dt412_pass` (its body),
  `Device::sorted_mappings` beyond its first lines, `reg_catch.cpp` beyond `mode()` and the head of `check()`.
- Whether another thread can edit the mappings while `submit_now` holds `g_dev_mutex` (the cut does not rest on
  it: it uses the one snapshot the old code used).
- CRLF input: the patchers keep CRLF by the same code as kit mca1's; the dry run ran on the LF unit only.
- Assumption: `opt.mapped` (here `covered_sorted` on a snapshot) is a pure function. The walk asks it in another
  order and, with remember-unmapped, more often than the filter did.
