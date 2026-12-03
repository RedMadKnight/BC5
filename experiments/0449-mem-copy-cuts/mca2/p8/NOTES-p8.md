# Kit mca2, part p8: one packet index per command buffer in the unit (`BC5_MCA_PKT_INDEX`)

## Bake 0448f (b) (2026-12-02, unit 3ac8bbf4)

Line numbers in this section are of the unit `3ac8bbf4cfb7693327c1a05313254ca4` (LF, 23,539 lines) unless marked "d"
(bake 0448d's `9102ff4e`). Nothing ran on the box; no source outside this folder was edited.

**What failed and why.** Both patchers stopped at fact F3 ("submit_split sets start to something other than i": three
`start = i;`). The third is new: exp 0439's tsp439 arm C (merged from priv113). `submit_split` computes
`tsp_at = bc5::f4p439::tail_chain_at(ib, num_dwords)` at 12964 (normal build only, `#ifndef BC5_LEAN`; only with
`BC5_0439_DCB_TAIL_SPLIT=1` and a dcb; otherwise -1), and at 13092-13118, at EVERY packet start of the loop, tests
`i == tsp_at && i > start`: when the dcb ends in a CHAIN packet, the head in front of it goes first (dry tracker,
`submit_prefixed` / `submit_one`, `chain_flush(1)`) and `start = i` (13110). This is a cut at a packet that is NOT a
wait. The loop anchor would also have failed: behind `const uint32_t* p  = ib + i;` now stands the tsp block's
`#ifndef BC5_LEAN` instead of `if (type == 3) {`. Every other anchor and fact (F1, F2, F4, include, comment, the three
function heads, the wait scan) holds unchanged on 3ac8bbf4.

**This was a real hazard, not only an assertion.** With the index, the loop steps from one label-write / wait packet
to the next (`mca_p8_next`), so it would never stand on `tsp_at` (a CHAIN packet, not indexed) and the tsp439 cut would
silently not happen with `BC5_MCA_PKT_INDEX=1`. The stand-in shows it: with the new guard removed, word on gives hash
`428decbcf624419e` and 0 tsp439 cuts instead of `3080894994b387e8` and 2,824 (test form and final form alike). Note: the
compare word would NOT have caught this in the unit (with `BC5_MCA_CHECK=1` the loop is not stepped); only the
stand-in mutation shows it.

**Classes of what p8 cuts, on 3ac8bbf4:**

| Reader p8 replaced | Lines in 3ac8bbf4 (d) | Class | What |
|---|---|---|---|
| `submit_split`'s step | def 12958, scope anchor 12959, loop 13084-13464 (d 9267, 9390) | **d** (+ b for the anchor) | new code on the same path: tsp439 (12964 def; 13092-13118 test and cut, `start = i` 13110) reads every packet start. Covered: when `tsp_at >= 0` the loop is not stepped for that call (new flag `t_mca_p8_nostep`, set by one line behind 12964 inside its `#ifndef BC5_LEAN`, reset by the scope); the loop then runs packet by packet exactly as the old code. Anchor: the loop anchor now ends at `const uint32_t* p  = ib + i;` and both followers are accepted (one asserted present). Also new on this path, no change needed: the xq439 keep at 13128-13136 (`i += len; continue`, no cut: the stand-in's "kept" covers it) and the ew439 / ew2439 / fl448 sleeps at a flip label 13158-13213 (no cut; see A1 below) |
| `submit_split`'s other two cuts | 13357, 13429 (d 9599, 9671) | a | unchanged, at the wait the loop stands on (F3 asserted on the function minus the tsp block) |
| `ib_cond_past_end` | 10648-10661, call 10924 in `chain_append` 10919 (d 7051) | a | byte-identical to 0448d; `chain_append`'s 43 lines identical too. tsp439's pieces end or start at a CHAIN packet, never an indexed wait, so `covers()` refuses them and the old walk runs (proved in the stand-in: cond / f10 fell back 56,622 times) |
| `f10_note` | 10894-10918, call 10952 | a | identical; same as above |
| `ib_has_draw` | 11892-11905, calls 11925 (`pc439_chain_draw`, now over `c105_collect`) and 12978 | a | identical; `pc439_chain_draw`'s pieces k >= 1 are not the whole indexed buffer (or are it: then the same answer), so they take the old walk as before |
| `piece_check`'s wait scan | 13843-13853 (d 10085-10095), `piece_check` 13783 | a | the whole function is byte-identical to 0448d's (581 lines) |

**The top session's question (does 0448f's rewrite of the piece and prefix paths make a reader obsolete or change what
the index may answer?).** No reader becomes obsolete. Read in full on 3ac8bbf4: `submit_split` 12958-13479,
`Direct::submit` 14650-14707, `chain_append` 10919-10961, `ib_cond_past_end`, `f10_note`, `ib_has_draw`, `tail_chain_at`
(f4p0439.hpp 74-91), `ef_scan` 14533-14587, `wl_note` 18247-18308, `xq_keeps` 8948-8957, `c105_collect` 6234-6284.
Compared with bake 0448d by function: `chain_append`, `ib_cond_past_end`, `f10_note`, `ib_has_draw`, `piece_check`,
`submit_one` (19399), `state_prefix` (the "rest" prefix, 13471 / 14686) are byte-identical; the acb heads and rests of
`Direct::submit` (14661-14705) are unchanged; the chain / `ChainSeg` path gained only normal-build diagnostics in
`ChainSlot` (xw439) and `t_replay_failed` in the post. The bake's own piece-wait change (`PIECE_WAITS=3` out) is in the
backend's `direct.cpp`, which p8 neither reads nor feeds. What changed in the unit on p8's path is: the tsp439 cut
(handled above); the xq439 keep (no cut); longer, possibly unbounded sleeps at a flip-label wait (fl448: with
`fl448_unbounded()`, 13174 and 13195, "until it is done"), which widen assumption A1's window from at most 100 ms to
unbounded at such a wait. The old code depends on A1 over the same window (the chain copy is taken after the loop), and
`BC5_MCA_CHECK=1` still counts any difference; but A1 is now a longer promise. What the index may answer is unchanged:
`covers()` accepts only pieces cut at 0, the end or an indexed wait, and a tsp439 cut is none of these.

**New code that writes the title's buffer between `piece_check` and `submit_split`'s return:** none found in the
lines read above. sr439c's "copies inside the title's own stream" and fl439's flat layout work on the chain copy in
`submit_now` (normal build), not on the title's buffer; `dc439`'s `apply_in_place` (21405) writes its own copy `g_io`.

**Class B and C lists re-checked (the table further down, original lines):**
- Row 8 (first `collect`) and row 6 (second `collect`): exp 0439's tag c105 (6234-6284, both builds) now caches
  `ib_chain::collect` per (buffer, dwords, mapping snapshot) per `submit_now` (the generation steps at its return,
  `C105Step` 19551). fp439's collect (20031, was row 8) goes through it, as do `ef_scan`, `xq_carries`, `wl_note`,
  `pc439_chain_draw` and the scans at 8436, 9002, 9570, 9698, 9787, 9962, 19517, 19942. That is the restructuring row 6
  proposed ("reuse when the snapshot is the same object"), done by exp 0439 for the callers that use it. Row 6 itself
  (`cw439::each_piece`, 20926, cw0439.hpp 39, header unchanged) still calls `bc5::ib_chain::collect` fresh: stays B.
  sr439b's collect (20001) and `rsv439_submit` (21550) are fresh too (normal build, catchers).
- Row 5 `register_label_writes` (12049, call 20913) and row 7 `ho430::job_submitted` (12164, call 20930): still B.
  `job_submitted` gained, in the normal build with `BC5_0439_F4_PIECES=1` and `PIECE_WAITS=2`, a walk of the job's
  pieces in guest memory (`f4p439::piece_waits`, 12184; also rr439 18533): class C (reads the pieces at that moment).
- p2 heavy scan: now 19693-19702, still B (another part's lines).
- C rows: tracker apply 14329, `k1f412_pass` 7678 (call 19743), `hint_targets` 7251 (call 19776), `fp439::walk` 20133,
  indirect / program walk with `g_carried` 20244, `SoftCp` `execute` 2607: all still there, reasons unchanged.
- New walks of the TITLE's dcb on the submitting thread, before `piece_check` (so in front of the index build):
  `ef_scan` 14533 (both builds, `BC5_0439_EOP_FLIP=1`, RELEASE_MEM with DATA_SEL 2 into the flip labels, plus the
  pieces), `wl_note` 18247 (normal, `BC5_0439_WL_TABLE=1`). And inside `submit_split`, before the loop:
  `tail_chain_at` (normal, tsp439 armed). All three are new class B: they could read the index if it were built
  first (ef_scan's root packets are kWrite 0x49; tail_chain_at needs only the last packet and `end`); not attempted,
  each is off by default. `xq_carries` 18174 (normal) walks compute jobs on the ring thread: not p8's path.

**What changed in the cut.** `mkp8.py` / `mkp8_final.py`: F3 accepts both forms (with tsp439: exactly one tsp block
in the known form right behind the packet parse, one `start = i` in it, it does not move `i`, `tsp_at` read nowhere
else; the rest of the function still has exactly two `start = i`); the loop anchor is shortened and either follower
asserted; with tsp439 the block gets `t_mca_p8_nostep` (declaration, reset in the scope's constructor and destructor),
the test form's `mca_p8_next` answers `i` while it is set (counted once per call as "split fell back"), the final
form's step test reads `!t_mca_p8_nostep`, and one line behind tsp_at's definition sets it when `tsp_at >= 0` (inside
the existing `#ifndef BC5_LEAN`: no new conditional; lean is not touched by it). Without tsp439 both patchers write
exactly what they wrote before (49237a33 -> `2cbe8167...` and `6d1053f9...`, the old md5s). `p8.hpp` and `test_p8.cpp`
unchanged. `standin_p8.py`: the loop is cut in two around the tsp block, which is replaced by a stand-in that cuts the
head as the unit does (when `t_fs_valid`); `tsp_at` comes from the unit's own `f4p0439.hpp`; the patch's line behind it
is cut from the unit; generated streams now end in an INDIRECT_BUFFER (mostly a CHAIN) one time in three. The stand-in
arms tsp439 in both of its builds (the unit only in normal). `dryrun_p8.sh`: prints the unit's md5, copies
`../bc5/f4p0439.hpp` when the unit has tsp439.

**Counts (3ac8bbf4).** Test form: 68 lines added or changed (was 64), `#if` / `#endif` +1 / +1; final form: 34 lines
added, net +25 (was 31, +22). What goes per buffer is unchanged (dcb: 3 full + 1 partial walks; cc / hib / acb part:
2 full), EXCEPT a dcb with tsp439 armed (normal build, word set, ends in a CHAIN): its `submit_split` loop walks every
packet again (saves 2 full + 1 partial instead of 3 + 1). What stays: as before, plus the new class B walks above.

**Proof on the laptop** (`dryrun-p8-laptop-3ac8bbf4.txt`, PASS; VS clang++ 22, `-std=c++20 -Wall -Wextra -Werror`;
p8 links no backend code, so `be-f` was not needed): header test PASS (same counts as before); `mkp8.py` ->
`8075d04d063a533c2ead24db851145ad`, refused on a second run; `mkp8_final.py` -> `f0239939001f5713f30dbcefa85b10b2`,
refused on a second run and on the test form; stand-in normal and lean, word off / on / on + CHECK / CHECK alone: one
hash `3080894994b387e8`, with the word on 306,738 reader calls took the index and 165,608 fell back, with CHECK 306,738
compared, DIFFERENCES 0, 2,824 tsp439 cuts; final form normal and lean: the same hash. On 9102ff4e (bake 0448d): PASS,
test form `3337c1b982d3dcd10432bafe1f8632dd`, final `94f87fdecb1c0e1ddff55d52a164f258`, hash `428decbcf624419e` (no
tsp439 in that unit). On 49237a33: PASS with the old md5s `2cbe8167...` / `6d1053f9...`, hash `428decbcf624419e`.
Mutation by hand on 3ac8bbf4's stand-ins: the `t_mca_p8_nostep = true` line removed -> word-on hash `428decbcf624419e`,
0 tsp439 cuts (test and final form): the guard is needed and the stand-in fails without it.

**Not verified (in addition to section (f) below).** A whole compile of the patched 3ac8bbf4 (box only); the tsp439
block itself was never compiled here (a stand-in replaces it: it needs the device, the tracker, the chain); that
`tail_chain_at`'s offset is always a packet start of the R1 walk (read: yes, same length rule, -1 on an overrun; not
needed for safety, since the loop is not stepped when it is set); `piece_check` lines past the wait scan were not
re-read (byte-identical to 0448d); `hold_note_writes` (10555) not re-checked for being dead; A1 on a real title,
now with unbounded flip-label sleeps; any timing. **The part need not be dropped on 0448f.**

## The original notes (unit 49237a33)

Prepared 2026-12-01 on the laptop. Nothing ran on the box, nothing is committed, no source was edited.
Unit read: `bc5LleAgc.cpp`, LF, md5 `49237a33ba243ba855af4040a077eba8`, 17,235 lines; every line number below is in it.

**Of the 14 full walks and 2 partial walks: 3 full walks and 1 partial walk go with this kit, and a 4th full walk
(`piece_check`'s wait scan) becomes the one walk that builds the index; 4 full walks and 1 partial walk could go
later; 6 full walks stay.**

| # | Walk | Lines | Class | With this kit |
|---|---|---|---|---|
| 1 | `piece_check` wait scan | 10142-10150 | A | becomes the index build (one walk stays; in the final form the old scan is deleted) |
| 2 | `submit_split` loop | 9446-9762 | A | goes as a walk: the loop steps from one indexed packet to the next |
| 3 | `ib_cond_past_end` | 7107-7120 (call 7379) | A | goes for title buffers and their pieces |
| 4 | `f10_note` | 7349-7373 (call 7407) | A | goes for title buffers and their pieces |
| p1 | `ib_has_draw` (partial) | 8347-8360 (call 9340) | A | goes for the whole title buffer |
| 5 | `register_label_writes` | 8504-8555 (call 15636) | B | not attempted |
| 6 | `cw439::each_piece` -> `collect` again | 15649, cw0439.hpp 38-46 | B | not attempted |
| 7 | `ho430::job_submitted` | 8604-8620 (call 15653) | B | not attempted |
| 8 | `ib_chain::collect` (first) | 14836, ib_chain.hpp 81-166 | B | not attempted |
| p2 | heavy scan (partial) | 14632-14645 | B | not attempted (another part owns these lines) |
| 9 | tracker apply | 10627 | C | stays |
| 10 | `k1f412_pass` | 6090-6144 (call 14683) | C | stays |
| 11 | `hint_targets` | 5663-5829 (call 14716) | C | stays |
| 12 | `fp439::walk` | 14868, fp0439.hpp 48-90 | C | stays |
| 13 | indirect / program walk | 15008-15222 | C | stays |
| 14 | `SoftCp::execute` | 1289-1365 | C | stays |

Fewer readers than the task's "expected minimum": `register_label_writes`, `ho430::job_submitted`, the heavy scan and
the second `collect` are NOT done. They all run in `submit_now` on the chain's copy, which is another buffer on
possibly another thread with host prefixes in it; section (d) names the restructuring each needs. What is done is
done for the five readers that run on the title's submitting thread inside one `submit_split` call.

## (a) Closed-register check

Searched `bc5/experiments/*/README.md` and `bc5/docs/HANDOFF.md` for "packet index", "one walk", "header walk",
"merged", `ib_has_draw`, `f10_note`, `ib_cond_past_end`, `register_label_writes`.

| Record | What it was | Verdict, quoted | Rejected for |
|---|---|---|---|
| exp 0442 GC_FAST (HANDOFF F924, state line of 2026-11-23 17:40) | one header walk in the backend's GPU_CHECK in place of three | "one header walk in GPU_CHECK with identical output over 20,000 synthetic and 600 recorded buffers; on [the first title]'s lean the null arm ran 56.97, on 57.02, off 56.79 flips/s, with equal render-thread instructions on and off" | no gain only; a backend walk, not one of these |
| exp 0432 rank 3 (README l.74) | the backend filter's copy and passes | "the copy cannot go while packets are rewritten; single passes can be merged" | never built |
| exp 0352, exp 0438 p438 (quoted from kit mca1's README, section 0; I did not open the two READMEs) | batched CP check; prologue merge | "not worth integrating"; "no gain", "has no performance case for a bake" | no gain; both changed emitted packets, this kit changes none |
| exp 0412 (README l.2052) | the observation | "each command buffer is copied whole two to three times and walked about ten times" | an inventory, nothing built |
| kit mca1, README section 7, item 8 | this proposal as a design | "Size it first. ... a medium-risk change with an unknown gain" | not built |

No experiment built a unit-side packet index, and none was rejected for changing behaviour or for hiding a bug. Under
the rule of 2026-12-01 (a cut that reads less is deployed even without a measurable gain) it is a candidate.
One difference from mca1's design: it listed "the chain's own NOP-ing of a COND_EXEC tail" as an invalidation. In the
lines read here `ib_cond_past_end` only reports (7107-7120) and `chain_append` copies the buffer unchanged
(7403-7404); nothing NOPs the title's buffer. Not a concern for this kit, which keeps nothing past `submit_split`.

## Step 1: each walk as read

Length rule "R1" = type 3 and type 0: count = bits 16-29, length = count + 2, count 0x3fff is one dword; type 1 and
2 one dword; a packet running past the end ends the walk before the packet is looked at.

| Walk | Extracts | Length rule, stops | Buffer | Thread, moment | Reads memory the packets point at? | Cites |
|---|---|---|---|---|---|---|
| 1 `piece_check` scan 10142 | offsets of WAIT_REG_MEM (0x3c) / WAIT_REG_MEM64 (0x93) with `len >= 4` and MEM_SPACE (dword 1 bit 4); used as `t_fs_valid = !waits.empty()` (10151), a counter (10625) and by the draw journal (normal only) | R1 | the title's own dcb | submitting thread, first, under `piece_check`'s static mutex (10132) | no | F31 (waits served on the CPU), exp 0074 |
| 9 tracker apply 10627 | every register write, LOAD_* tables, nested IBs (backend `full_state.cpp`) | backend's own | title's cc / hib / dcb | same thread, right after 1 | yes: tables and nested buffers, at this moment | ADR 0008, F204 |
| p1 `ib_has_draw` 8347 | "is there a draw": first type-3 op 0x24 0x25 0x27 0x2c 0x2d 0x35 0x38, no length test | R1, early return | title's dcb (9340); chained pieces (8380) | same thread, at `submit_split`'s entry | no | F204, exp 0157; F901 |
| 2 `submit_split` 9446 | `written`: address of 0x37 (`len >= 4`, DST_SEL 1/2/5), 0x49 (`len >= 6`), 0x47 (`len >= 4`), 0x1e (`len >= 4`); each wait (0x3c / 0x93, `len >= 4`, MEM_SPACE) whose label is not in `written` so far is handled: polls, kept for the GPU, or the buffer is cut there | R1 | title's buffer (dcb, cc, hib; acb part `t + skip`) | same thread; may sleep up to 8 ms (dcb), 100 ms (flip label), 2 s (acb) at a wait | yes, **live on purpose**: the label's value at every poll (`wait_satisfied`), never cached | F31, runs 44/122-124, exp 0428, exp 0430 |
| 3 `ib_cond_past_end` 7107 | `*any`: a type-3 op 0x22 exists; `past`: one with `len == 5` whose `q + 5 + (ib[q+4] & 0x3fff) > n` | R1 lengths but **no overrun stop**: the last, overrunning header is looked at too (and for a 5-dword one `ib[q+4]` behind the buffer is read) | the piece being appended: title's buffer or a cut of it, or a host-built state prefix | appending thread, before the slot lock (7379) | no | ADR 0010 A |
| 4 `f10_note` 7349 | addresses, without repeats, added to the slot's `f10_writes`: 0x49 (`len >= 8`, DATA_SEL != 0), 0x47 (`len >= 6`, DATA_SEL != 0), 0x37 (`len >= 5`, DST_SEL 1/2/5) | R1 | same piece as 3 | appending thread, under the slot's `mu` (7385-7407) | no | exp 0430 F10 |
| 10 `k1f412_pass` 6090 | every memory operand of every type-3 packet (`policy::memory_operands`), user-data targets (`ud434::scan`); unmapped ones are imported | R1 | the chain's copy `c.buf` (prefixes included) | the flushing thread (owner, `bc5-chainwd`, an observe point), under the ring lock and `g_dev_mutex` | the mapping index, **live**: it changes while the pass imports (6118, 6133) | exp 0412 K1f, exp 0434 (F862) |
| 11 `hint_targets` 5663 | context register bases and sizes from SET_CONTEXT_REG, LOAD_CONTEXT_REG_INDEX pairs, LOAD_CONTEXT_REG ranges, into a static context that lives across submissions; windows mapped | R1 | chain copy | same, after the two syncs | yes: the tables, at submit time, **later than the tracker's read on purpose**: "the game writes a DCB's register tables right before submitting it" (14610-14612, run 29), and the state accumulates in submission order over all threads' chains (5674-5677, run 30) | runs 29-31, exp 0065 |
| p2 heavy scan 14632 | "a draw, a dispatch or a nested IB exists": type 3 with count != 0x3fff and `policy::is_draw_or_dispatch(op)` or op 0x3f / 0x33 | R1 lengths, **no overrun stop**, header-only packets skipped | chain copy | same, first thing under the lock | no | run 82 |
| 8 `ib_chain::collect` 14836 | every INDIRECT_BUFFER (0x3f / 0x33, `len >= 4`) target the mapping covers, then the same for each target, breadth first | R1 per piece | chain copy, then **guest memory of every piece** | same | yes: the pieces, and the mapping snapshot `maps_p` of 14820 | exp 0439 fp439 / ib439 |
| 12 `fp439::walk` 14868 | the compute program at each dispatch through SET_SH_REG, LOAD_SH_REG, LOAD_SH_REG_INDEX | R1 | every piece | same | yes: SH tables, at submit time | exp 0439, F249, exp 0190 |
| 13 indirect / program walk 15008 | program and user data per dispatch, SET_BASE, indirect arguments, the drop list `opt.drop_offsets`, mec positions; state carried across submissions (`g_carried`) | R1; `continue` after a drop | chain copy | same | yes: SH tables and indirect arguments; "Values read here can be stale" is its own comment (15195) | exp 0038, 0050, 0052, 0054, 0059, 0159 |
| 5 `register_label_writes` 8504 | per EXECUTED offset: label writes with immediate data (0x49 `len >= 8` DATA_SEL 1/2, 0x47 `len >= 6` DATA_SEL 1/2, 0x37 `len >= 5` DST_SEL 1/2/5) with address and value into `g_plw` | no walk: one header per executed offset; skips non-type-3 and overrunning ones | chain copy (and each chained piece, with `cw439::starts` as the offsets) | flushing thread, after the kernel call, `g_dev_mutex` held again, then `g_plw_mutex` | no (the value is the packet's immediate) | exp 0055, exp 0438 |
| 6 second `collect` 15649 | the piece list again, then `starts()` (a walk) per piece | R1 | chain copy + guest pieces | same, after the kernel call | yes: the pieces, with a NEW mapping snapshot (15648) | F899, exp 0439 cw439 |
| 7 `ho430::job_submitted` 8604 | labels of the waits (0x3c / 0x93, `len >= 4`, MEM_SPACE) that are among the executed offsets | R1 (`pkt_len` 8596) | chain copy | same, after 5 and 6 | no | exp 0430 |
| 14 `SoftCp::execute` 1289 | runs on the CPU what the GPU did not: WRITE_DATA, waits, COPY_DATA, releases, events; follows IBs | **its own**: type 0 is count + 2 even for 0x3fff (1356); type 1 stops the buffer (1360); an overrun is logged and stops; a COND_EXEC whose flag reads 0 **adds its skip count to the length** (1314-1315) | the TITLE's buffer again (not the chain copy) | completion thread `bc5-cq0/1` after the fence (or the submitting thread in sync mode) | yes, **live by design**: labels, the COND_EXEC flag, the done marks | 879-882 (EVFILT events), ADR 0010 B.4, exp 0448 row 9 |

## Step 2: classes

**A (read the index, provably the same, under assumption A1 below): 1, 2, 3, 4, p1.** All five run on the title's
submitting thread between `piece_check` and the return of the `submit_split` that follows it, on the title's own
buffer or a piece `submit_split` cut from it, with rule R1 (3 with the one stated difference, handled exactly).

**B (could, after a restructuring this kit does not attempt):**
- 5, 7 (`register_label_writes`, `ho430::job_submitted`) and 8 (first `collect`): they read the CHAIN copy, built
  from several buffers of several ioctls, flushed possibly by the watchdog thread. Needed: (i) the offsets carried
  per `ChainSeg` (a new member filled at 7398-7405 under `s.mu`, shifted by `seg.off + seg.prefix`), (ii) an index
  or the old code for every host prefix and host-built segment in the copy, (iii) for 7 and 8, which walk the
  concatenation, proof that every segment and prefix ends on a packet boundary (`end == n`), since an overrunning
  last packet of one segment would swallow the head of the next in a walk of the whole copy, (iv) for 5 and 7 a
  sorted executed-offset list after `mec_back` / `fl_back` (15474-15475), which I did not prove.
- 6 (second `collect`): reuse the list of 14836 when the mapping snapshot at 15648 is the same object as `maps_p`
  was at 14836 and no `-EFAULT` retry ran (15575 replaces `maps_p`). Open: the pieces are guest memory read again
  AFTER the kernel call with `g_dev_mutex` released during it; no comment says the later read is intended, but
  "provably the same" does not hold across that gap, so it is B, not A. `starts()` per piece stays either way.
- p2 (heavy scan): its rule differs from R1 twice (no overrun stop; header-only packets do not count) and its
  opcode list is the backend's `is_draw_or_dispatch`; it runs on the chain copy. Same restructuring as 5/7, and
  lines 14632-14680 belong to another part.

**C (must stay):**
- 9 tracker apply: it is the state tracking itself (every register packet, tables, nested buffers); without it no
  full-state prefix (F204: the shared GFX ring's foreign state). It could later HOST the index build (then walk 1
  goes too); that is a backend change (`full_state.cpp`), not attempted.
- 10 `k1f412_pass`: needs every packet's operands against the live mapping index and imports what is missing
  (exp 0412 K1f: "a packet's unmapped operand under a view is imported, not dropped"; exp 0434, F862).
- 11 `hint_targets`: reads the context tables at submit time on purpose (run 29, comment at 14610-14612) and keeps
  one context across all submissions in device order (run 30); the tracker read the same tables earlier, per
  buffer, in append order. A cached table would bring back run 29's "52 unmapped operands in the first frame DCB".
- 12 `fp439::walk`: the program each dispatch runs, through tables read at submit (F249: without the rewrite "all
  768 waves ... FATAL_HALT").
- 13 indirect / program walk: builds the drop list from arguments read at submit and carries state between
  submissions (exp 0038, 0052, 0054: the second title's GPU hang at its scene change, runs 240-242).
- 14 `SoftCp::execute`: after the fence, on live label values and a live COND_EXEC flag, with another length rule;
  it is what delivers the EVFILT events and the dropped packets (879-882).

## (b) Every line touched (test form, `mkp8.py`; original line numbers)

| Original line | Change |
|---|---|
| behind 51 | `#include "bc5/mca2_p8.hpp"` |
| in front of 7103 | the helper block, 57 lines: `t_mca_p8_ix`, `t_mca_p8_state`, `mca_p8_at`, `mca_p8_piece`, `McaP8Scope`, `mca_p8_next`, `mca_p8_draw`, `mca_p8_cond`, `mca_p8_f10` |
| behind 7108 (`ib_cond_past_end`, after `bool past = false;`) | `if (mca_p8_cond(ib, n, any, &past)) return past;` |
| behind 7349 (`f10_note`'s first line) | `if (mca_p8_f10(out, ib, n)) return;` |
| behind 8347 (`ib_has_draw`'s first line) | `if (const int mca_p8_d = mca_p8_draw(ib, num_dwords); mca_p8_d >= 0) return mca_p8_d != 0;` |
| behind 9324 (`submit_split`, after `t_wait_given_up = false;`) | `const McaP8Scope mca_p8_scope(ib, num_dwords);` |
| behind 9446 (`while (i < num_dwords) {`) | `if (const uint32_t mca_p8_i = mca_p8_next(ib, num_dwords, i); mca_p8_i != i) { i = mca_p8_i; continue; }` |
| 10142 (changed) | `for (uint32_t i = mca_p8_piece(ib, num_dwords, waits) ? num_dwords : 0; i < num_dwords;) {` |

64 lines added or changed, each with `// kit mca2 (p8)`; `#if` / `#endif` +1 / +1 (the summary line is normal-only).
md5 after: `2cbe81679852a93cd9b1cdb701d60751`. Nothing in `submit_now` (14573-15903) is touched; no anchor is near
14632-14680 or 15015-15057.

After-acceptance form (`mkp8_final.py`, on the original): the same seven places without word, counters or compare;
lines 10142-10150 (the old wait scan, 9 lines) are replaced by the build and `ix_waits`; md5 after
`6d1053f942e146e788aa540d03bb8d80`; 31 lines added, net +22. **Fewer walks, not less code.** These old functions
must stay because buffers without an index still need them: `ib_cond_past_end` and `f10_note` (state prefixes
submitted on their own at 9772 and 10800, the acb heads of `submit_segment` 6646-6701, any append outside a
`submit_split`), `ib_has_draw` (chained and called pieces, 8380), and `submit_split`'s loop body (it is the
per-packet code; only its stepping changes). The header's test-form half is compiled out by `BC5_MCA2_P8_FINAL`
and can be deleted from the file at the same time.

## (c) What is kept between walks, and what invalidates it

Kept, per thread (`thread_local`): the buffer's pointer and dword count; the ascending offsets of its type-3 packets
with opcode 0x37 / 0x49 / 0x47 / 0x1e (label-write candidates), 0x3c / 0x93 (waits), 0x22 (COND_EXEC); the offset of
the first draw packet; where the walk stopped. **No operand, no label value, no table content, nothing of guest
memory other than the buffer's own headers.** Each reader goes back to the buffer in hand at an indexed offset and
runs its own old test there (its own length conditions and operand bits), so label values stay live exactly as
before.

Where it lives and how it travels: it does not travel. It is built on the submitting thread by `piece_check`'s one
walk (a dcb) or at `submit_split`'s entry (cc, hib, acb parts: no earlier walk), and read only inside that
`submit_split` call: by the loop, by `ib_has_draw` at 9340, and by `chain_append`'s two walks for the buffer or the
pieces the loop cuts. The chain copy `c.buf`, `ChainSeg`, the flush, the kernel submit and every other thread never
see it; that is why the `submit_now` readers are class B.

Identity instead of a per-submit sequence number: the index is valid only between its build and the return of
`submit_split` (a scope object's destructor sets the state to "none"), so a later buffer at the same address cannot
meet an old index. The one handover, `piece_check` -> `submit_split`, is by pointer and count on consecutive
statements of `Direct::submit` (10772, 10818); both patchers assert that text (fact F1).

Invalidated by: `submit_split` returning (any of its three returns); the next `piece_check` of a dcb (state reset,
rebuilt); a `submit_split` whose pointer or count is not the handed-over one (rebuilt); a nested `submit_split`
(none exists; it would end the outer scope's use, and the outer loop then walks the old way).
Not usable, old walk runs (each counted as "fell back"): the word off; a buffer that is not the indexed one (host
prefixes, state prefixes, chained pieces, the chain copy); a piece that does not start at 0 or at an indexed wait
and end at the buffer's end or at an indexed wait (`covers()`; the patchers assert that `submit_split` cuts only at
the wait it stands on, fact F3); `ib_has_draw` for anything but the whole buffer; any call outside a `submit_split`.
That fallback is also what makes a refused second patcher run and a partial application safe: every changed
function still contains its whole old walk.

**Assumption A1 (not provable from the code): the title does not write the command buffer it is submitting between
the index build and the last reader of the same submit call.** The window is one `submit_split` call, which can
sleep at a wait (8 ms for a dcb, 100 ms for a flip label, 2 s for an acb part). The old code depends on the same
thing between its own walks (the wait scan decides `t_fs_valid` for the loop that runs later; the chain copy at
7404 is taken after the loop). If A1 breaks, a reader still parses each indexed packet afresh, but would miss a
packet that became interesting after the build. `BC5_MCA_CHECK=1` counts exactly that on a real run.
The host itself does not write the title's buffer in this window (read: 9446-9762, 7374-7416; the label clear at
9509 writes label memory).

The one rule difference inside class A: `ib_cond_past_end` has no overrun stop. The index keeps where its walk
stopped; when a piece ends at the buffer's end and the walk stopped at an overrunning header, the reader adds what
the old walk finds there: a type-3 op 0x22 sets `any`, and with `len == 5` sets `past`, because for an overrunning
packet `q + 5 > n` already holds, whatever the dword behind the buffer is. So this reader is exact on such streams
and need not refuse them; the test met 326,258 pieces of that kind.

## (d) Counts

Per buffer, on the submitting thread, lean and normal alike, with the word on:

| Buffer | Full header walks before (of those in reach) | After | Saved |
|---|---|---|---|
| a dcb | 4 (wait scan, `submit_split`, `ib_cond_past_end`, `f10_note`) + 1 partial (`ib_has_draw`) | 1 (the index build) | 3 full + 1 partial |
| a cc or hib | 3 (`submit_split`, `ib_cond_past_end`, `f10_note`) | 1 (build at `submit_split`'s entry) | 2 full |
| an acb part | 3 (the same three: rows A9, A10 of the audit) | 1 | 2 full |
| a buffer cut at k waits | the two `chain_append` walks ran once over each of the k + 1 pieces | none | (already counted: together one walk each) |

What the readers do instead: visit only the indexed packets (for a drawing dcb typically its label writes and
waits). For the audit's drawing dcb in lean: unit walks 14 full + 2 partial -> 11 full + 1 partial.
Not per poll and not per layout change: nothing of this kit runs on a poll or a layout path.

Stay, with their reason: rows 9-14 above (class C, bug and record named in step 2); rows 5-8 and p2 (class B: not
attempted); `hold_note_writes` (7014, dead: nothing fills `s.hold`); `ho430::at_wait`'s inner walk (8887-8896) and
`w428_ib_writes_satisfy` (7566) run only at a wait with a pending write and were not in the task's list: they could
read the same index later (their write tests are a third and fourth variant of the length conditions).

## (e) What the compare word compares

With `BC5_MCA_PKT_INDEX=1 BC5_MCA_CHECK=1` each reader that would take the index runs a word-for-word copy of its
old walk (in `mca2_p8.hpp`: `old_waits`, `old_has_draw`, `old_cond_past_end`, `old_f10_note`, and `split_trace` for
the loop), compares, counts, and reports "not taken", so the unit's own old walk runs and the OLD result is used:
- waits: the two offset lists, element by element;
- draw: the two booleans;
- split: the ordered list of (offset, "written" address) and (offset, wait label, "an earlier packet wrote it"),
  from the loop stepped through the index against the loop walked packet by packet, once per `submit_split`;
- cond: `any` and `past`;
- f10: the slot's address list after the call, both ways, from the same starting list.
First 16 differences on stderr (`bc5-direct: mca2 p8 DIFFERENCE (...)`, both builds); summary
`bc5-direct: mca2 p8 <when>: ... took / fell back / compared ... DIFFERENCES n (...)` every 4,096 `submit_split`
calls in the normal build, and from `bc5::mca2p8::summary("...")` wherever the caller wants it. `BC5_MCA_CHECK`
alone does nothing. Never set it in a measured run.

## Proof on the laptop (`dryrun-p8-laptop.txt`, PASS)

`bash dryrun_p8.sh <unit dir> <new work dir>` with VS clang++ 22, `-std=c++20 -Wall -Wextra -Werror`:
1. `test_p8`: 400,000 streams (113,858 ending in an overrunning packet), 2,341,230 pieces compared, 1,551,763
   arbitrary pieces refused by `covers()` (on 283,528 of them the index would have differed: the refusal is needed),
   0 differences.
2. `mkp8.py` applies; the second run is refused.
3. `mkp8_final.py` applies to a second copy; refused on a second run and on the test form; no word left.
4. The changed blocks cut from the test form, normal and lean, word off / on / on + CHECK / CHECK alone: one hash
   `01e47a787f2ba116` in eight runs; with the word on 312,709 reader calls took the index and 148,394 fell back;
   with CHECK 312,709 compared, DIFFERENCES 0.
5. The same blocks cut from the after-acceptance form, normal and lean: the same hash.

The test can fail: with the overrunning-COND_EXEC rule removed from `ix_cond_past_end` it reports 115,245
differences; with opcode 0x1e left out of the index, 144,356 (two mutations by hand, on copies).

## (f) Not verified

- A whole compile of the unit, and any GCC warning (clang on the laptop only). The first whole compile is on the
  box. The block uses a `for` initialiser with a conditional and `if` with an initialiser; both are plain C++17.
- `submit_split` lines 9463-9758 (what happens at a wait) and the rest of `piece_check` were read but never
  compiled; the patch changes none of them. The stand-in replaces them with "record, keep, or cut".
- Assumption A1 on a real title: only `BC5_MCA_CHECK=1` on a normal run per title can show it (DIFFERENCES 0).
- No real title stream was replayed; all streams are generated.
- `piece_check`'s draw journal (10153-10623, normal only, off by default) reads `waits` somewhere in lines I did
  not read one by one (10230-10595); it gets the same list either way.
- That `SoftCp::set_gpu_executed` (called from the loop) does not write the title's buffer: taken from its
  signature and the audit's row S26, body not read.
- exp 0352's and exp 0438's READMEs: their verdicts are quoted through kit mca1's README.
- For class B: whether `r.executed_offsets` is ascending after `mec_back` / `fl_back`; whether the mapping snapshot
  at 15648 is normally the object of 14820; the backend's `is_draw_or_dispatch` list. None is used by this kit.
- Other parts of kit mca2 may add an include behind line 51 or text near 7103; my anchors are the include line of
  `bc5/cw0439.hpp` and the first line of the "ADR 0010 section A" comment, each asserted to occur once. If another
  part changes one of those two lines themselves, `mkp8.py` stops with the anchor's name; nothing is half-written.
- Any timing. No number here is a measurement of a gain.

## Files

| File | md5 |
|---|---|
| `p8.hpp` (installed as `src/bc5/mca2_p8.hpp`) | `36aed099c63f028df232ada2e9040226` |
| `test_p8.cpp` | `854825dce7463c78aade33cc09ff0eee` |
| `mkp8.py` | `71ed1829db31f50162cfb55acf70c0a5` (bake 0448f; was `013a8209...`) |
| `mkp8_final.py` | `44ef13028e41896dff474a40917d95c7` (bake 0448f; was `a4031df7...`) |
| `mkp8_final_hdr.py` | `98ab954e160708d6234b60eab0f02cdc` (unchanged) |
| `standin_p8.py` | `e47a5d4dc9ccc81ee96a59844a1443ae` (bake 0448f; was `e73a51a7...`) |
| `dryrun_p8.sh` | `9146f14f8b134446051f00307a3fed28` (bake 0448f; was `1e14d43c...`) |
| `dryrun-p8-laptop.txt` | the run on 49237a33 of 2026-12-01 (old scripts) |
| `dryrun-p8-laptop-3ac8bbf4.txt` | the run on 3ac8bbf4 of 2026-12-02 |
