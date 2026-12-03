# Passes over one guest command buffer in the main unit (submit to completion)

Source read: `tree/src/libs/bc5LleAgc.cpp` of the current shared build (17,235 lines; every line number below is in it
unless a header is named), `tree/src/bc5/{env_rule,switch_defaults,fp0439,cw0439}.hpp`, `backend/include/bc5/{ib_chain,full_state}.hpp`
(signatures only). Read-only; no box, no build. The inside of `bc5::direct::Device`, `bc5::policy::*`,
`bc5::full_state::Tracker::apply` and `bc5::state_stack` is the backend part's subject.

Marks: **CHECKED** = I read those lines. **UNVERIFIED** = inferred or the body is in the backend.

## 0. Build and switch rules that decide what runs

- `BC5_DIAG_ENV(name)` is `nullptr` in lean and `std::getenv(name)` in normal (env_rule.hpp 10-14). `BC5_LEAN_OR(l, e)` is `l`
  in lean, `e` in normal (15-21). `BC5_FIXED_ENV(name, v)` is `v` in lean, `getenv` in normal. A plain `std::getenv` is read
  by both builds. CHECKED.
- `g_async = g_journal_min` (1996). Lean: `g_journal_min = true` (212-213), so lean is always asynchronous (completion
  threads). Normal: true only with `BC5_DIRECT_JOURNAL=min` (215-218). With NO environment the normal build is synchronous:
  `post()` runs its function at once (14081-14084) and the `if (r.pending)` block of `submit_now` (15593-15656) is not
  expected to run (UNVERIFIED: `pending` is set by the backend after `set_async`, 2151). CHECKED for the unit side.
- `g_dump_dir` is filled only from `BC5_DIAG_ENV("BC5_GC_DUMP_DIR")` (252): always empty in lean. CHECKED.
- Defaults applied at start by switch_defaults.hpp (both builds unless a row is inside `#ifndef BC5_LEAN`):
  `BC5_DIRECT_CHAIN=2`, `BC5_GC_MODE=direct`, `BC5_DIRECT_ACB_RINGS=4`, `BC5_DIRECT_ACB_QUEUE_STATE=1`,
  `BC5_DIRECT_ACB_MEC_INDIRECT=1`, `BC5_DIRECT_ACB_STATE_NO_WALK=1`, `BC5_DIRECT_ACB_SPLIT_LATE=3`, `BC5_DIRECT_IB_CHAIN=1`,
  `BC5_DIRECT_FLAT_APERTURE=1`, `BC5_DIRECT_PREFIX_CHAINS=1`, `BC5_DIRECT_CHAIN_WRITERS=1`, `BC5_DIRECT_DCC_PRESENT=2`
  (kSoft 127-158); `BC5_DIRECT_MEC_INDIRECT=1`, `BC5_DIRECT_REMEMBER_UNMAPPED=1`, `BC5_DIRECT_GPU_CHECK=1`,
  `BC5_DIRECT_DMA_SNAPSHOT=4096`, `BC5_DIRECT_CS_PREFIX=1`, `BC5_DIRECT_INDIRECT_DRAWS=multi` (kGeneric0442 162-195).
  `BC5_DIRECT_ACB_STATE_RESTORE` is "1" in lean by `BC5_FIXED_ENV` (8301) and forced "1" in normal (kFixes 29-31). CHECKED.
- Constants that were switches: prefix mode 2 "draws" (7628-7633), soft wait 8 ms (13924-13926), chain hold 2000 us
  (6997-7000), acb inherit mode 0 (7839-7847, `e = nullptr`). CHECKED.

## 1. Ordered passes

Path of one graphics buffer: ioctl handler (16137-16239: 0xc0488131 cc + 3 hib, 0xc0188132 dcb list, 0xc0108102, 0xc020810c)
-> `chain_begin` 7417 -> `submit_ib_packet` 15939 / `submit_raw` 15964 -> `dump_cb` 264 -> `Direct::submit` 10767 ->
`piece_check` 10081 -> `submit_split` 9323 -> `submit_prefixed` 9390 / `submit_one` 14546 -> `chain_append` 7374 ->
(later, at `chain_end` 7428, a wait, the 2 ms watchdog 7259, an observe point 7328 or the flip's `drain` 14090)
`chain_submit` 7175 -> `submit_now` 14573 on the CHAIN buffer -> `g_dev->submit` 15454 / 15465 -> completion thread
13927 -> posted soft-CP replay 7157-7171 / 15918-15937 -> `SoftCp::submit` 1367 -> `execute` 1289.

"Amount": W = every packet header of the buffer, start to end (a full walk); H = up to the first hit (early exit);
C = a copy of all its dwords. "Chain" rows work on the chain's scratch copy: one pass covers every buffer in the chain.

### 1a. Graphics buffer (cc / hib / dcb), per title buffer, on the submitting game thread

| # | Pass (function) | file:line | Kind | Amount | Frequency | Thread / lock | Lean? | Same data already read by | Reason (quoted) | Mark |
|---|---|---|---|---|---|---|---|---|---|---|
| G0 | `dump_cb` | 264-279 | copy to a file (`fwrite`) | C | per buffer | game thread, none | normal only: needs `BC5_GC_DUMP_DIR` (`BC5_DIAG_ENV`, 252), and returns when `g_journal_min` (266); default off | - | "capturing command buffers to %s" | CHECKED |
| G1 | `piece_check`: wait scan | 10142-10150 | walk | W (dcb only) | per dcb | game thread; `piece_check`'s static `mtx` (10132) | lean and normal, no guard | - | none at the loop; result feeds `t_fs_valid` (10151) | CHECKED |
| G2 | `piece_check`: draw journal (`IdxState` walk, `for_each_draw`, table walk, `bc5_range_remember` copies of tables) | 10153-10623; table copy 10041 | walk x3, table reads, table copies | W each; tables whole (<= 1024 regs) | per dcb while journaling | same | normal only: `BC5_DIRECT_DRAW_JOURNAL` via `BC5_DIAG_ENV` (10098); default off | G1 | "journals every draw and dispatch of the graphics buffers submitted from t0 s on" (exp 0089) | CHECKED (head and tail of the block; middle 10230-10595 UNVERIFIED) |
| G3 | `piece_check`: `t_fs_before = tracker` | 10624 | copy of the tracker's register state (not of the buffer) | whole tracker | per dcb (condition is always true: `prefix_all()`) | same | lean and normal | - | "+ exp 0381" | CHECKED |
| G4 | `piece_check`: `tracker.apply(span, read, st)` | 10627 (class: backend full_state.hpp 65) | walk + read of LOAD_* tables + nested IBs through `read` | W; every LOAD_CONTEXT/SH/UCONFIG table; IB2 targets 4 levels | per cc/hib/dcb | same | lean and normal | G1 | "every cc/hib/dcb buffer, LOAD_* tables and nested buffers read from memory" (9779-9780, ADR 0008) | CHECKED call; body UNVERIFIED (backend) |
| G5 | `ib_has_draw` | 8347-8360, call 9340 | walk | H (to the first draw; W when none) | per dcb | game thread, none | lean and normal | G1, G4 | "draws (the default) = the pieces' full-state prefix ... in front of every graphics buffer that draws" (F204, exp 0157) | CHECKED |
| G6 | `pc439_chain_draw` -> `ib_chain::collect` + `ib_has_draw` per piece | 8375-8382, call 9340 | walk | W of top level + each chained/called piece | per dcb that has no top-level draw | game thread, none | lean and normal; `BC5_DIRECT_PREFIX_CHAINS=1` (getenv, 8366; default 1) | G4 (nested) | "a dcb that draws only in chained or called pieces ... got no TF ring, offchip, start-state or GS-ring rows" (F901) | CHECKED |
| G7 | `prefix_of(t_fs_before)` | 8494-8500, call 9341 | builds the prefix (no buffer read) | whole tracked state | per dcb that draws | game thread | lean and normal | - | see G5 | CHECKED |
| G8 | `ib_has_dispatch0442` | 7712-7722, call 9346 | walk | H (to the first dispatch; W when none) | per dcb WITHOUT a full prefix (does not draw) | game thread | lean and normal; `BC5_DIRECT_0442_CS_SKIP` on unless "0" (7705) | G1, G4, G5 | "A header-only walk ... finds that first and skips the call: the same answer for every buffer, without the table reads" (exp 0442, D28) | CHECKED |
| G9 | `cs_inherit_at` | 7663-7699, call 9346 | walk + LOAD_SH_REG_INDEX pair tables | H (to the first dispatch) | per dcb without a full prefix that has a dispatch | game thread | lean and normal; `BC5_DIRECT_CS_PREFIX=1` (getenv, 7653; default 1) | G4 (same tables) | "relies on the queue keeping the program registers, as the console's graphics queue does" (exp 0195) | CHECKED |
| G10 | `acb_restore_wants` | 8309-8321, call 9367 | walk | H (first dispatch or IB; W when none) | per dcb without a full or CS prefix | game thread | lean and normal (fixed "1") | G1, G4, G5, G8 | "in front of every graphics buffer that dispatches (or calls an IB2) and gets no other prefix" (exp 0381, F679) | CHECKED |
| G11 | `submit_split` main loop (label writes, waits) | 9446-9762 | walk; label memory re-read per wait (`wait_satisfied` 6359) | W | per buffer | game thread; no lock (takes `g_plw_mutex` inside `ring_will_satisfy` 9236 and `at_wait` 8880) | lean and normal | G1 found the same waits | "A WAIT_REG_MEM[64] whose label no earlier packet of the same IB writes cannot be honoured by the CP without a deadlock" (6353-6355, F31) | CHECKED |
| G12 | `ho430::at_wait`: second walk for the buffer's writes | 8887-8896 | walk | W | per wait that is satisfied AND has a pending write on another ring | game thread | lean and normal | G11 (its `written` list holds the same addresses up to the wait) | "The cycle check: a writer job holding a kept GPU wait on a label this buffer writes cannot complete before this buffer runs." (exp 0430) | CHECKED |
| G13 | `w428_ib_writes_satisfy` | 7566-7616, call 9588 | walk | head up to the wait | per unsatisfied dcb wait on the game thread (rings on) | game thread | lean and normal (`ACB_SPLIT_LATE` getenv, 9582) | G11 | "does this IB write the wait's label before dword `at` with a value that satisfies the wait?" (exp 0428) | CHECKED |
| G14 | dry tracker: `dry.emplace(t_fs_before)`, `dry->apply(head)`, `emit_prefix` | 9522-9543 | tracker copy + walk + table reads | head up to the wait (increments) | per unsatisfied wait of a dcb | game thread | lean and normal | G4 walked and read the same bytes and tables | "at every wait of a graphics buffer that is not satisfied when reached, the full-state prefix of the later piece is built" (7542-7546, exp 0074) | CHECKED |
| G15 | `state_prefix` | 6455-6496, call 9769 | walk + copy of every register-setting packet | head up to the split | per buffer split with no full prefix | game thread | lean and normal | G11 | "every register-setting packet of the buffer up to the segment, in order, nothing else" (run 121) | CHECKED |
| G16 | `chain_append`: `ib_cond_past_end` | 7107-7120, call 7379 | walk | W | per appended piece (usually per buffer) | game thread, before the slot lock | lean and normal; needs chain on (`BC5_DIRECT_CHAIN` default 2) | G1, G11 | "A COND_EXEC's skip count only covers dwords of its own buffer ... One whose range runs past the end of its buffer is malformed" (ADR 0010 A) | CHECKED |
| G17 | `chain_append`: copy into the chain | 7403-7404 | copy (`vector::insert`) | C of prefix + buffer | per appended piece | game thread; slot `s.mu` (7385) | lean and normal | - | "laid end to end in one scratch IB and go to the kernel as one submission" (F210, ADR 0010) | CHECKED |
| G18 | `chain_append`: `hold_note_writes` | 7014-7034, call 7406 | walk | W | only while `s.hold` is not empty; no code fills `s.hold` (no push found in the file) | game thread; `s.mu` | lean and normal; dead in practice | G11, G19 | "The labels a buffer writes ... as acb_ready's scan reads them" (ADR 0013) | CHECKED |
| G19 | `chain_append`: `f10_note` | 7349-7373, call 7407 | walk | W | per appended piece | game thread; `s.mu` | lean and normal | G11 (same write addresses), G16 | "the memory addresses ib's packets write" (exp 0430 F10) | CHECKED |
| G20 | without the chain (GE probe instrumented copy): `one` vector | 9402-9444 | copy (+ walk when instrumented) | C | only when chain off or `BC5_DIRECT_GE_PROBE` set (`BC5_DIAG_ENV`, 9315) | game thread | normal only in practice | G17 replaces it | "prefix and part as one segment of the chain; the instrumented copies keep the old path" | CHECKED |

### 1b. `submit_now` on the chain buffer (kind "dcb"): once per chain, i.e. per kernel submission

Thread: whoever flushes the chain: the owner game thread, `bc5-chainwd` (7290) or a thread at an observe point (7326).
Locks: the slot's `flush_mu` (7181), the ring's `g_su436_ring_mu` (14601) and `g_dev_mutex` (14602) for all rows up to
S17; the backend drops `g_dev_mutex` only around the CS ioctl (15450-15455).

| # | Pass (function) | file:line | Kind | Amount | Frequency | Lean? | Same data already read by | Reason (quoted) | Mark |
|---|---|---|---|---|---|---|---|---|---|
| S1 | heavy scan | 14632-14645 | walk | H (first draw, dispatch or IB; W when none) | per submission | lean and normal | G5/G8/G10 per buffer | "An IB without draws, dispatches and nested IBs touches only its packets' operands" (run 82) | CHECKED |
| S2 | probe filter `bc5::policy::filter(..., scratch, probe, st)` | 14646-14653 | walk + rewritten copy into `scratch(num_dwords)`, result discarded | W + C | per submission with no draw, dispatch or IB | lean and normal | S1 | "The forced sync (a walk over the guest's 13 GB of VMAs, ~11 ms) is for what the filter cannot see" | CHECKED call; body backend |
| S3 | remember-unmapped walk (`memory_operands`) | 14654-14666 | walk | W | per light submission with an unmapped operand | lean and normal; `BC5_DIRECT_REMEMBER_UNMAPPED` getenv (14629), default 1 | S1, S2 | "the 84-dword DCB after every flip has one such operand and cost a 9 ms walk a frame" (run 372, exp 0103) | CHECKED |
| S4 | `ww412_packets` | 5947-5977, call 14682 | walk + `memory_operands` | W | per submission | normal only: `BC5_GUARD_WRITERS` via `BC5_DIAG_ENV` (3303); default off | - | "every memory operand of the main buffer's packets names the chunk(s) of direct memory it lies in" (exp 0412) | CHECKED |
| S5 | `k1f412_pass` (+ `ud434::scan` per packet) | 6090-6144, call 14683 | walk + `memory_operands` per packet + SET_SH_REG user-data scan | W | per submission | lean and normal: `k1f412::mode()` is 1 when the word is unset, and in lean it is always unset (5981-5988) | S1; S2 runs the same operand check on light buffers | "a packet's unmapped operand under a view is imported, not dropped" (exp 0412); "a buffer descriptor (V#) ... is imported before the submit" (exp 0434) | CHECKED |
| S6 | `dt412_pass` | 6260-6307, call 14684 | walk + SH pair tables + 64 dwords per plain pointer + FNV hash of those 64 dwords (6296-6297) | W | per submission | normal only: `BC5_GUARD_DESC_TARGETS` via `BC5_DIAG_ENV` (6150); default off | S5, G4 | "the buffers a command buffer's user data names" (exp 0412) | CHECKED |
| S7 | `hint_targets` | 5663-5829, call 14716 | walk + LOAD_CONTEXT_REG_INDEX pair tables (5789-5801) + LOAD_CONTEXT_REG ranges (5805-5821) | W; tables whole | per submission | lean and normal | G4 read the same context tables per buffer | "Context state accumulates across submissions ... the bases are evaluated after EVERY packet that changes them" (run 30) | CHECKED |
| S8 | `dump_shaders` | 5835-5909, call 14780 | walk + SH tables + 32/64 KiB program copies to files | W | per submission | normal only: `BC5_DIRECT_SHADER_DUMP` via `BC5_DIAG_ENV` (14779, 5836); default off | - | "the shader programs the SH tables of an IB point at" | CHECKED |
| S9 | IB dump | 14789-14819 | copy to a file | C | selected buffers | normal only: `BC5_DIRECT_IB_DUMP` via `BC5_DIAG_ENV` (14796) | - | "For offline decoding (bc5-agc) of the buffer that hangs" (exp 0057) | CHECKED |
| S10 | `shader_dump` | 14233-14279, call 14821 | walk + SH pair tables | W | per submission | normal only: `BC5_DIAG_ENV` (14234); in lean one static test | S8 | "writes the code of every shader program a buffer points at, once" (exp 0049) | CHECKED |
| S11 | `bc5::ib_chain::collect` (`targets_of`) | call 14836; ib_chain.hpp 81-102, 105-166 | walk | W of the top level + of every chained/called piece | per submission | lean and normal; needs `BC5_DIRECT_FLAT_APERTURE` on and `..._PIECES` not "0" (getenv, 14826-14828; default on) | G4 followed the same IB2 targets; G6 | "experiment 0190's rewrite for every dispatch's program, the buffer's top level and its chained and called pieces in order" (exp 0439 fp439) | CHECKED |
| S12 | `fp439::flip_label_waits` per piece k >= 1 | 14847-14865; fp0439.hpp 95-111 | walk | W of each chained/called piece | per submission | lean and normal; `BC5_0439_FLIP_LABEL_PIECES` on unless "0" (14843) | S11 | "a flip-label wait in a chained or called piece is served on the CPU as the top-level one" (exp 0439 vl439) | CHECKED |
| S13 | `fp439::walk` per piece (k >= 0) + `flat_aperture_fix` | 14867-14875; fp0439.hpp 48-90; fix 14460-14544 | walk + LOAD_SH_REG ranges + LOAD_SH_REG_INDEX pair tables; per dispatch 8 dwords of the program hashed (`ident`, fp0439.hpp 115-119) and its rewritten literals re-read (14491-14498); first time: up to 64 KiB of the program scanned and patched in place | W | per submission; program scan once per program (cache 14496-14505) | lean and normal (default on) | G4 (same SH tables) | "a program bound and dispatched inside a chained or called piece ... was never rewritten" (exp 0439, F249) | CHECKED |
| S14 | indirect/program walk | 15008-15222 | walk + table reads + indirect arguments | W; LOAD_SH_REG_INDEX pair tables read TWICE (15015-15035 and 15050-15057); 12 or 20 bytes per DRAW_INDIRECT / DRAW_INDEX_INDIRECT / DISPATCH_INDIRECT (15191-15193) | per submission | lean and normal. In lean `loop_bound_copy` (14291) always returns 0 (`BC5_DIAG_ENV` at 14304, 14352), yet the first table loop (15015-15035) still reads every pair | S13 read the same SH pair tables and tracked the same program; G4; S14's own first loop | "their arguments live in memory the filter does not read"; "Values read here can be stale (arguments earlier GPU work writes)" (exp 0038, 0052) | CHECKED |
| S15 | `flat_aperture_fix(pgm)` again at each top-level dispatch | 15126 | 8-dword hash + literal re-read (cache hit) | per dispatch | per submission | lean and normal | S13 called it for the same dispatch | "experiment 0190" | CHECKED |
| S16 | table catcher `catch_add` | 15163-15175; 11215-11231 | FNV-1a hash of indirect arguments and LOAD_*_REG_INDEX pair tables | up to 256 slots, each <= 64 KiB | per submission | normal only: `BC5_DIRECT_TABLE_CATCHER` via `BC5_DIAG_ENV` (11199); default off | S14 | "titles rewrite their tables soon after submit" (exp 0401 e) | CHECKED |
| S17 | `fl_plan_buffer` -> `fl_scan` | 12717-12772, call 15236 | walk + table reads | W | per submission | returns at 12722 in both builds by default (`BC5_DIRECT_FL_CRUMBS` via `BC5_DIAG_ENV`, 12458; flush and serial options removed) | - | "follows the state through the buffer ... plans the draws of a dcb" (exp 0404) | CHECKED |
| S18 | ops dump | 15241-15286 | walk x2 | W | acb only | normal only: `BC5_DIRECT_OPS_DUMP` via `BC5_DIAG_ENV` | - | exp 0038 | CHECKED |
| S19 | `dc412_count` | 13436-13452, call 15287 | walk + SH pair tables copied out (13429-13435) | W | per submission | normal only: `BC5_LEAN_OR(false, env_on("BC5_DISPATCH_COUNT"))` (13296-13299); default off | S13, S14 | "dispatch count (exp 0412, tag dc412)" | CHECKED |
| S20 | crash journal: `journal_load_tables`, second `policy::filter` into `filtered`, raw + filtered + IB2 files | 15292-15328; 6309-6347 | walk + table reads (16 dwords shown) + walk and rewritten copy + 2-3 file copies | W + C x3 | per submission | normal only: needs `g_dump_dir` (empty in lean) and NOT `g_journal_min` (15292); default off | S14, backend filter | "a hang takes the machine down before any buffered log reaches the disk, so the raw and the filtered IB ... are written unbuffered first" | CHECKED |
| S21 | mec rebuild `mec_ib` | 15344-15417 | walk x2 per attempt + rebuilt copy, up to 64 attempts; two offset maps of `num_dwords` | W + C | acb on the GFX ring holding a compute-form DISPATCH_INDIRECT (with the acb rings on: only acbs refused a compute ring) | lean and normal; `BC5_DIRECT_MEC_INDIRECT` getenv (14971), default 1 | S14 | "The IB grows, so the host submits a copy and maps offsets both ways" (exp 0038) | CHECKED |
| S22 | `fl_after` crumbs copy `fl_ib` | 15421-15426; 12776 on | copy | C | only with a plan | off by default (S17) | - | exp 0404 | CHECKED call |
| S23 | `dc439_track`: `walk_draws`, `g_io.assign(ib, ib + n)`, `g_tracker.apply_in_place` | 15768-15799, call 15446 | walk + copy + walk (with table reads through `opt.mapped`) | W + C + W | per GFX submission, ONLY after a compressed video-out surface was registered (`dc439::g_any`, 15769) | lean and normal; `BC5_DIRECT_DCC_PRESENT=2` (getenv 15740; default 2) | S14, G4; the backend's own state_stack pass | "The GFX ring's context registers are followed by a host state_stack::Tracker over every GFX job" (exp 0439 dc439, F891) | CHECKED |
| S24 | `g_dev->submit(span(sub_ib, sub_n), opt, ...)` | 15454 / 15465; retry 15577 | backend: filter, rewritten copy, tracker, CU tables, nested IB copies, DMA snapshot of sources >= 4096 bytes for dcb (`opt.dma_snapshot_min`, 14907-14915) | backend | per submission; twice after -EFAULT | lean and normal | everything above | "Every memory operand must lie inside a userptr mapping, or the packet is NOP-ed" (F6); "the second title rewrites its rotating CPU staging before our jobs run" (F146, exp 0122) | CHECKED call; body backend |
| S25 | drop tally | 15521-15558 | walk | W | per submission | normal only: `BC5_DIRECT_DROP_TALLY` via `BC5_DIAG_ENV` (15519) | - | exp 0054 | CHECKED |
| S26 | `chain_mark_executed` -> `set_gpu_executed` | 7469-7484; 888-894; call 15595 / 15702 | no buffer read; allocates a zeroed byte array of `n` per title buffer and scans the executed-offset list once per segment (segments x offsets) | n bytes per buffer | per submission | lean and normal | - | "The soft-CP marks of a chain, per title buffer" (ADR 0010) | CHECKED |
| S27 | timeout-probe copy `ib_copy.assign`, `ran_copy` | 15605 | copy | C + offsets | per pending job | normal only: `BC5_LEAN_OR(false, BC5_DIAG_ENV("BC5_DIRECT_TIMEOUT_PROBE") != nullptr)`; default off | S24 | "experiment 0160 (+ exp 0404: without the crumbs)" | CHECKED |
| S28 | `ts_collect` | 13823-13837, call 15633 | walk | W | per pending job when the title's render scale is not 1 | lean and normal | - | "a timestamp scale k multiplies the 64-bit GPU timestamps" (exp 0046) | CHECKED |
| S29 | `register_label_writes` | 8504-8555, call 15636 | read of each executed packet (by the executed-offset list) | every executed packet's header + label packets | per pending job (async) | lean and normal; `g_plw_mutex` (8536) inside `g_dev_mutex` | G11, G19 found the same label writes | "the label writes with immediate data ... of the jobs on the ring that have not completed yet" (exp 0055) | CHECKED |
| S30 | `cw439::each_piece` -> `collect` again + `starts()` per piece + `register_label_writes` per piece | 15647-15651; cw0439.hpp 20-46 | walk of the top level (for IB packets) + two walks of every chained/called piece | W | per pending job | lean and normal; `BC5_DIRECT_CHAIN_WRITERS=1` (getenv 15640; default 1) | S11 built the identical piece list in the same call | "the label releases of a dcb that is one chain of pieces ... never reach the pending-write table" (F899) | CHECKED |
| S31 | `ho430::job_submitted` | 8604-8620, call 15653 | walk | W | per pending job | lean and normal | S29 visited the same executed packets | "One pass over a submitted job: its kept GPU waits on memory, for the cycle check of the waits after it." (exp 0430) | CHECKED |

### 1c. Compute buffer (acb) path, where it differs. Thread `bc5-ring` (1433-1623)

| # | Pass (function) | file:line | Kind | Amount | Frequency | Lock | Lean? | Same data already read by | Reason (quoted) | Mark |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 | `acb_ready` -> `acb_ring` -> `policy::compute_ring_refusal` | 6802, 6614-6630 (6618) | walk (backend) | W | EVERY POLL of every pending acb (1503), 200 us period (load_stat.hpp 302, loop 1621) | none | lean and normal; rings on by default | itself, previous poll | "except those for which bc5::policy::compute_ring_refusal names a reason (they stay on the GFX ring)" (ADR 0009) | CHECKED call |
| A2 | `w428_mec_refusal`: `std::vector<uint32_t> c(ib, ib + n)`, NOP pass, second `compute_ring_refusal` | 6582-6604 (copy 6584, walk 6585-6598, call 6599) | copy + walk + walk | C + W + W | every poll, for an acb whose only refusal is "indirect dispatch (MEC check unverified)" | none | lean and normal; `BC5_DIRECT_ACB_MEC_INDIRECT` getenv (6574), default 1 | A1 | "the refusal is asked again with every DISPATCH_INDIRECT NOP-ed" (exp 0428 step 2) | CHECKED |
| A3 | `acb_ready` wait walk | 6808-6896 | walk; label re-read per wait | W | every poll | `g_plw_mutex` inside the tests | lean and normal | A1; itself | "a compute IB whose cross-queue wait is not yet satisfied is left in its queue ... and retried on the next poll" (run 46, 1484-1487) | CHECKED |
| A4 | `acb_ready`: `after` walk for `g_unready_writes` | 6849-6867 | walk + vector | rest after the wait | every poll that finds an unready wait | `g_unready_mutex` | lean and normal | A3 | "a buffer of its own that waits for that queue while writing the very label the queue waits for" (run 123) | CHECKED |
| A5 | `r438_scan` | 8926-8974, call 1540-1541 | walk | W from `done` of every acb in the taken slice | per taken slice | `g_plw_mutex` for the insert | lean and normal; `BC5_0438_EARLYREG` on unless "0"; async only (8976) | A3 | "the slice bc5-ring has taken: its compute buffers' label writes, early" (exp 0438) | CHECKED |
| A6 | `Direct::submit("ring")`: `acb_ring` again | 10795 | as A1 (+ A2) | W (+ C + W) | per acb per slice | none | lean and normal | A1/A2 of the last poll | "ADR 0009" | CHECKED |
| A7 | `state_prefix(t, skip)` | 10798 | walk + copy of register packets | head up to `skip` | acb whose head went ahead of its wait | none | lean and normal | A3 | see G15 | CHECKED |
| A8 | `submit_split("acb")` -> `acb_cs_prefix` -> `acb_restore_wants` | 9379-9385; 8246-8281 (8252) | walk | H (first dispatch or IB) | per acb part | `g_acb_cs_mutex` for the state | lean and normal; `BC5_DIRECT_ACB_QUEUE_STATE` getenv (8225), default 1. `cs_inherit_at` at 8259 is skipped: `BC5_DIRECT_ACB_STATE_NO_WALK=1` | A3 | "every part that dispatches ... a console compute queue keeps all of its registers from buffer to buffer" (exp 0424) | CHECKED |
| A9 | `submit_split` main loop | 9446-9762 | walk | W | per acb part | - | lean and normal | A3 (same waits, same writes) | as G11 | CHECKED |
| A10 | `chain_append` (`ib_cond_past_end`, copy, `f10_note`) | 7379, 7403-7404, 7407 | walk + copy + walk | W + C + W | per acb part | `s.mu` | lean and normal | A3, A9 | as G16-G19 | CHECKED |
| A11 | `acb_cs_track` -> `g_acb_cs[q].apply` | 8282-8291, calls 10805 and 6698 | walk + LOAD tables + nested | W | per acb part | `g_acb_cs_mutex` | lean and normal (default on) | A9 | "every acb part the ring thread submits is applied to its guest queue's own tracker" (exp 0401) | CHECKED |
| A12 | `acb_inherit_track`, `acb_inherit_prefix`, `acb_inherit_census` | 7976-8008, 8009 on, 8115-8122 | none: return at mode 0 | - | - | - | dead in both builds (mode constant 0, 7841) | - | "exp 0419: option removed" | CHECKED |
| A13 | `submit_segment` (head ahead of a wait): `state_prefix`, keep-wait walk, `acb_cs_prefix`, append, `acb_cs_track` | 6646-6701 | walk x2-4 + copy | segment `from..to` | per acb head | - | lean and normal | A3 | "the segment's waits that a pending write will satisfy stay for the GPU" (exp 0134) | CHECKED |
| A14 | `submit_now("acb")` | 14573 on | rows S1, S5, S7, S11-S15, S21, S24, S26, S29-S31 apply; no DMA snapshot ("Graphics buffers only", 14912-14915); `fl_plan_buffer` and `dc439_track` skip a compute ring | per chain | ring thread; compute ring's `g_su436_ring_mu` + `g_dev_mutex` | lean and normal | - | - | CHECKED |

### 1d. After the fence (completion)

| # | Pass (function) | file:line | Kind | Amount | Frequency | Thread / lock | Lean? | Same data already read by | Reason (quoted) | Mark |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | `g_dev->finish(seq, slot, fence_ns)` | 13959 | backend | - | per job | `bc5-cq0` (game jobs) / `bc5-cq1` (ring jobs); `g_finish_mutex` shared, not `g_dev_mutex` | lean and normal (async only) | - | - | CHECKED call |
| C2 | `bc5_ranges_complete` | 10044-10079, call 13960 | `memcmp` of the remembered tables | only what G2 remembered; otherwise a locked scan of an empty list | per job | cq thread; `g_read_ranges_mutex` | runs in both; has data in normal only (draw journal) | G2 | "the per-frame re-check of the vertex ranges became bc5_ranges_complete, at fence completion" (exp 0157) | CHECKED |
| C3 | `forget_label_writes` | 9036-9048, call 14008 | no buffer read; linear erase over `g_plw` (up to 8192 + early entries) | - | per job | cq thread; `g_plw_mutex` | lean and normal | - | exp 0055 | CHECKED |
| C4 | timestamp rescale | 14022-14028 | read + write of 8 bytes per collected address | per S28 | per job | cq thread | lean and normal; only with a render scale | - | exp 0046 | CHECKED |
| C5 | `catch_check` | 11232-11257, calls 14033 and 15588 | FNV-1a hash again of every slot | as S16 | per job | cq thread | normal only (S16 off by default) | S16 | "At the job's completion ... the same memory is hashed again (FNV-1a)" | CHECKED |
| C6 | `timeout_probe` | 13541 on, call 14038 | walks and file copies | W | only at a fence timeout | cq thread | `#ifndef BC5_LEAN` 14037-14039; needs `BC5_DIRECT_TIMEOUT_PROBE` | S27 | "exp 0430: the probe is a diagnostic; the lean build has none of it" | CHECKED |
| C7 | posted replay: `SoftCp::submit` -> `execute` | post 7157-7171 (chain mode 2), 15918-15937 (mode 1), 15975-15982 (no chain); 1367-1388; 1289-1365 | walk of the TITLE's own buffer (not the chain copy); per packet a linear lookup in the marks (`gpu_packet_done` 912-917); packets the GPU did not run are executed on the CPU: WRITE_DATA 1005-1025 (copies the packet's payload to memory), COPY_DATA 958-1003, ATOMIC_MEM, WAIT_REG_MEM poll 1050-1098 (yield loop, bound 8 ms on cq0, 2 s on cq1: 14050, 1061); COND_EXEC flag read 1310-1318; IB targets followed (`indirect_buffer` 1270-1287) | W + nested targets | per title buffer handed to an ioctl (cc, each hib, each dcb), after the fence of the chain that carried it; the marks vector is copied per posted replay only as a shared pointer (7159), but `*marks` is copied into `t_gpu_done` once per replayed buffer (7163, 15926, 15931) | cq thread (async) or the submitting thread (sync); no lock | lean and normal | G1, G4, G11, G16, G19, S-rows, S29, S31 | "only keeps what the GPU cannot do here: the EVFILT_GRAPHICS events (INT_SEL is cleared by the filter)" (879-882) | CHECKED |
| C8 | ring slice replay | 1557-1597 | walk of the ring slice + `indirect_buffer` -> `execute` over each acb | W per acb | per taken slice | `bc5-cq1` | lean and normal | A3, A9, A11, S-rows | "The doorbell-queue consumer ... runs its soft-CP pass itself: a compute buffer may end in a wait for the next frame's label" (385-387) | CHECKED |
| C9 | `record_dispatch` inside the replay | 1211-1263 | counter only; with a dump dir: up to 64 KiB program scan and a file | per dispatch | per replay | cq thread | counter in both; the rest normal only (`g_dump_dir`, not `g_journal_min`, 1213) | - | "compute dispatch capture (phase 2 task 3)" | CHECKED |
| C10 | `r3gpu_drop_note`, `r3gpu_rewind` | 1307, 1349-1350 | per packet / per REWIND | - | per replay | cq thread | switch state not traced (see section 4) | - | "a catcher, nothing executed" (exp 0405 G8) | UNVERIFIED |

### 1e. Polling paths that re-walk or re-read pending buffers

| # | Path | file:line | What is re-read | Period / bound | Thread / lock | Lean? | Mark |
|---|---|---|---|---|---|---|---|
| P1 | ring thread: `acb_ready` for every pending acb of every queue (rows A1-A4) | 1496-1507 | whole acb: 1 backend walk (+ copy + walk, A2) + 1 walk + 1 tail walk | every pass, 200 us sleep (1 ms after 1000 idle passes), up to 10 s per buffer (1521) | `bc5-ring` | lean and normal | CHECKED |
| P2 | `submit_split` waits: `wait_satisfied` (label), `ring_will_satisfy` (linear scan of `g_plw`) | 9469-9757 (loops 9497, 9615-9622, 9662-9669, 9699-9709, 9716-9719, 9730-9733) | 4 or 8 bytes of the label per poll; `g_plw` scan | 20 us or 50 us sleeps; 8 ms (dcb on the game thread), 2 s (acb, other threads), 100 ms for a queued flip label | submitting thread; `g_plw_mutex` per scan | lean and normal | CHECKED |
| P3 | `ring_will_satisfy` waiting for an early-registered writer | 9238-9276 | `g_plw` scan per wake | condition variable, 10 ms per sleep (`BC5_0438_PLWCV` on unless "0") | game thread; `g_plw_mutex` | lean and normal | CHECKED |
| P4 | `ho430::f10_observe` (acb waits) | 8683 on (body 8689-8866 read in part) | chain slots' write sets, no buffer | 2 ms / 50 ms bounds | ring thread; `try_lock`s | lean and normal | head CHECKED, body UNVERIFIED |
| P5 | soft-CP `wait_reg_mem` | 1063-1097 | the label | `yield` loop; 8 ms on cq0, 2 s on cq1 | cq thread | lean and normal | CHECKED |
| P6 | `hold_release` | 7038-7089 | held waits' labels | 20 us | - | dead: nothing fills `s.hold` | CHECKED |
| P7 | `drain` at the flip; in-flight cap | 14090-14096; 14591 | counters only | 50 us sleeps | game thread | lean and normal | CHECKED |
| P8 | vl439 flip-label wait in pieces | 14850-14864 | label | 50 us, 100 ms, under `g_dev_mutex` | submitting thread | lean and normal | CHECKED |
| P9 | chain watchdog | 7259-7295 | nothing of the buffer; submits it (section 1b on its thread) | 2000 us after the chain opened | `bc5-chainwd`; `g_chains_mu` held through the submission | lean and normal | CHECKED |

## 2. Counts for one drawing graphics buffer per submission

Assumed buffer: a dcb that draws at the top level, with no wait, no dispatch, no IB2, no DCC surface registered, render
scale 1, chain mode 2 (default). "Full walk" = a loop over every packet of the buffer or of its chain copy. Backend passes
inside S24 are NOT counted (the backend part has them).

**Lean build, default switches: 14 full walks and 1 full copy in the unit.**
Walks: G1 (10142), G4 (10627), G11 (9446), G16 (7107, call 7379), G19 (7349, call 7407), S5 (6099, call 14683),
S7 (5768, call 14716), S11 (ib_chain.hpp 83, call 14836), S13 (fp0439.hpp 49, call 14868), S14 (15008), S29 (8509, call
15636: every executed packet through the offset list), S30 (ib_chain.hpp 83 again, call 15649), S31 (8608, call 15653),
C7 (1291). Two more partial walks stop at the first draw: G5 (8347) and S1 (14634).
Copy: G17 (7403-7404). Besides it: one zeroed mark array of `n` bytes per buffer (S26, 889), and the tracker-state copy G3.
Per buffer: G1, G4, G5, G11, G16, G17, G19, C7. Per chain (one pass covers all its buffers): S1, S5, S7, S11, S13, S14,
S29, S30, S31.

**Normal build, default switches (no word in the environment): 11 full walks and 1 full copy in the unit.**
The same list without S29, S30, S31: with `BC5_DIRECT_JOURNAL` unset the build is synchronous and those three sit inside
`if (r.pending)` (UNVERIFIED that `pending` is false then; if the launcher sets `BC5_DIRECT_JOURNAL=min` the count is
14 and 1, as lean). No normal-only pass runs without its own word: G0, G2, S4, S6, S8-S10, S16, S18-S20, S25, S27, C5, C6
all need a `BC5_DIAG_ENV` word. With a capture directory and the full journal (`BC5_GC_DUMP_DIR` set, not "min") S20 alone
adds 2 walks, 1 rewritten copy and 2-3 file copies per submission, and G0 one file copy per buffer.

Additions by buffer shape (both builds):
- a dcb that does not draw: +G6 (1 walk + pieces), +G8, +G10 (and G9 when it dispatches); a light one (no draw, dispatch,
  IB): S1 becomes full, +S2 (walk + discarded rewritten copy), +S3 when an operand is unmapped;
- per unsatisfied wait: +G14 (tracker copy + head walk + table reads), +G13, possibly +G12;
- a DCC surface registered (third title): +S23 = 2 walks + 1 copy per GFX submission;
- chained / called pieces: S11, S12, S13, S30 each walk every piece (S30 twice).

## 3. Duplicates (the same bytes or the same guest tables read more than once)

1. **The buffer's label writes are collected four to five times**: G11 `written` (9455-9459), G19 `f10_note` (7363-7368),
   S29 `register_label_writes` (8518-8532), C7 the replay (1323-1329); for an acb also A3 (6818-6821), A4 (6859-6861),
   A5 `r438_scan` (8953-8967); at a wait G12 (8887-8896) and G13 (7582-7595).
2. **The buffer's waits are found three times**: G1 (10148), G11 (9460), S31 (8616); acb: A3 (6822) every poll, then A9.
3. **LOAD_SH_REG_INDEX pair tables** of one buffer are read by: G4 (10627, tracker), S13 (fp0439.hpp 73-78), S14 twice
   (15015-15035, then 15050-15057), the backend (S24), and for an acb A11 (8290); conditionally G9 (7681-7693), G14 (9533),
   S23. The first S14 loop serves only `loop_bound_copy`, which cannot be configured in lean (14304, 14352).
4. **LOAD_CONTEXT_REG(_INDEX) tables**: G4 (10627) per buffer, then S7 `hint_targets` (5789-5821) per chain, then the
   backend; S23 when a DCC surface exists.
5. **The piece list of a chained frame is built twice in one `submit_now`**: S11 (14836) and S30 (15649, cw0439.hpp 39),
   and a third time per non-drawing dcb in G6 (8378); the backend builds its own (ib_chain.hpp 104 "The pieces a submit
   copies").
6. **The program of each dispatch is tracked twice in one `submit_now`**: S13 (fp0439.hpp 58-81) and S14 (15040-15057),
   and `flat_aperture_fix` is called twice for a top-level dispatch (14874 and 15126).
7. **Draw / dispatch presence** is asked by four header walks: G5 (8347), G8 (7712), G10 (8309), S1 (14634).
8. **A pending acb is re-walked on every 200 us poll** (A1, A3, A4), and for an acb with an indirect dispatch **copied
   whole on every poll** (A2, 6584) and again at its submit (A6, 10795); the answer of `acb_ring` is not kept.
9. **The tracker state is copied per dcb** (G3, 10624) whether or not the buffer draws or waits; a second copy per buffer
   with an unsatisfied wait (G14, 9529).
10. **The whole title buffer is walked again after the fence** (C7) although the label writes and waits it acts on were
    listed at submit (items 1 and 2).

## 4. Old audit (exp 0412) items against the current file

| Old item | Now |
|---|---|
| A1 chain copy | EXISTS: `chain_append` 7374-7416, copy 7403-7404 (default `BC5_DIRECT_CHAIN=2` from kSoft) |
| A2 backend rewrite on `Device::submit` | EXISTS: calls 15454 / 15465 / 15577; nested results read at 15596, 15703 |
| A3 probe filter into a discarded scratch | EXISTS: 14646-14653 |
| A4 per-job `ib_copy` / `ran_copy` | EXISTS at 15605, normal only (`BC5_LEAN_OR(false, ...)`), needs `BC5_DIRECT_TIMEOUT_PROBE`; consumer 14037-14039 inside `#ifndef BC5_LEAN` |
| A5 DMA snapshot | EXISTS: option set 14907-14915, default 4096 (kGeneric0442), dcb only; journal 15505-15515 |
| A6 mec rebuild | EXISTS: 15344-15417; with the acb rings on it applies only to an acb left on the GFX ring (15181-15189) |
| A7 `state_prefix` | EXISTS: 6455-6496; callers 6649, 9769, 10798 |
| A8 tracker copy + full prefix per drawing dcb | EXISTS: copy 10624, `prefix_of` 8494-8500, use 9340-9341. `BC5_DIRECT_PREFIX_ALL` is GONE as a word (constant 2, 7630). CS prefix 9345-9364 and acb state restore 9367-9378 exist |
| A9 lazy-release re-import | not traced here (outside the submit path); namespace `Lzr0401` is at 2794. UNVERIFIED |
| Shader code: `flat_aperture_fix` | EXISTS 14460-14544, now also per piece (14867-14875). `loop_bound_copy` EXISTS 14291-14445, normal only by `BC5_DIAG_ENV` |
| "call site still reads every LOAD_SH_REG_INDEX table once more" (old 13444-13458, 13479-13485) | EXISTS: 15015-15035 and 15050-15057 |
| Pass list: wait scan | EXISTS 10142-10150 |
| tracker apply | EXISTS 10627 |
| `ib_has_draw` | EXISTS 8347, call 9340 |
| `cs_inherit_at` | EXISTS 7663, call 9346, now behind `ib_has_dispatch0442` (7712) |
| `acb_restore_wants` | EXISTS 8309, call 9367 |
| split loop | EXISTS 9446-9762 |
| COND_EXEC scan | EXISTS 7107-7120, call 7379 |
| heavy scan | EXISTS 14632-14645 |
| `hint_targets` | EXISTS 5663-5829, call 14716 |
| indirect/program walk | EXISTS 15008-15222 |
| `register_label_writes` | EXISTS 8504-8555, call 15636 |
| table catcher reads twice | EXISTS 11198-11257 (add 15163-15175, check 14033 / 15588); normal only, default off |
| B8 soft-CP replay after the fence | EXISTS: 1289-1365, posted at 7157-7171 / 15918-15937 / 15975-15982 |
| B8 `BC5_DIRECT_SOFT_WAIT_MS` | GONE as a word: constant 8 ms, 13924-13926 |
| B8 CPU-served waits in `submit_split` | EXISTS 9446-9762; the dcb limit is a constant 8 ms (9517) |
| B8 ring thread poll + `acb_ready` re-walk | EXISTS: 1496-1507, 6801-6899; period 200 us (load_stat.hpp 302) |
| B8 `ring_will_satisfy` linear scan | EXISTS 9232-9296; trim at 8192 entries 7516-7540 |
| B8 hold tail polls | code EXISTS 7038-7089, but nothing fills `s.hold`: dead |
| B8 flip drain poll | EXISTS 14090-14096 (50 us) |
| B9 `BC5_DIRECT_SHADOW_LABELS`, `BC5_DIRECT_GPU_CHECK_PRODUCT` | not in this unit (no match); switch_defaults.hpp 209-212: "off for every title" |
| B9 `BC5_DIRECT_HOST_INDIRECT` | GONE (switch_defaults.hpp 200, kGone0442) |
| B10 host reads indirect arguments although the CP checks | EXISTS: 15006-15007, read 15191-15193 |
| B11 table catcher | EXISTS, normal only, default off (11199) |
| B12 `BC5_DIRECT_ACB_INHERIT=journal` | GONE as an option (7841 `e = nullptr`); `inherit_scan` 7790, `acb_inherit_track` 7976, `acb_inherit_prefix` 8009, census 8115 remain as dead code in both builds |
| B13 timing / frame-profile journals | EXISTS: `BC5_DIRECT_TIMING` 14615, 13938, 9754 and `BC5_DIRECT_FRAME_PROFILE` 14132, all `BC5_DIAG_ENV` (normal only); `BC5_DIRECT_JOURNAL_QUIET=1` is a kSoft default |
| aliases, learned windows (`aliases_apply`, `learned_apply`), `zpoll412_submit` | GONE: no match in the file; 14702-14707 "learned windows: removed from this build" |

New since the old audit (not in its list): G6, G8, G12, G13, G19, S5 (`k1f412` + `ud434`), S11-S13 (`fp439`), S23
(`dc439`), S30 (`cw439`), S31 (`ho430`), A2, A5, A11.

## 5. Not determined from the code read

- Everything inside the backend: what `Tracker::apply` (G4, G14, A11), `policy::filter` (S2, S20, S24),
  `policy::memory_operands` (S3-S5), `policy::compute_ring_refusal` (A1, A2), `Device::submit` and `Device::finish` read
  and copy; whether `SubmitResult::pending` is false in synchronous mode (section 2's normal count depends on it).
- Which words the launchers set for the normal build (`BC5_DIRECT_JOURNAL`, `BC5_GC_DUMP_DIR`): not read; section 2 gives
  the count for an empty environment and names the two words that change it.
- The middle of `piece_check`'s draw journal (10230-10595) and the body of `ho430::f10_observe` (8689-8866): not read line
  by line; both are off or buffer-free on the default path.
- The `r3gpu()` switches of the soft CP (C10: drop and rewind catchers): their reader was not traced; switch_defaults.hpp
  line 79 says "the rewind and drop catchers stay off".
- `bc5::dc439::walk_draws` and `state_stack::Tracker::apply_in_place` (S23): bodies not read; and how often a title
  registers a compressed surface.
- Time and byte totals: the code states none for these passes.
