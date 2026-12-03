# Memory copies and scans: the passes in the code (steps 2 and 3)

Read-only audit of 2026-11-30, laptop only. No code was changed.

## Sources and marks

- **U** = `src/libs/bc5LleAgc.cpp` of the shared build, 17,235 lines, rebuilt on the laptop from patches 0001 + 0003
  of main `f6f7604a` (bake 0448a). **D** = `backend/src/direct.cpp`. Other backend files by name.
- `memory.cpp` and `videoOut.cpp` exist in the repo only as patch hunks. Their line numbers below are from the
  private build copy of 11-28 (**m113**, **v113**) or from the patch (**p0001:N**), so they are close, not exact.
- **CHECKED-me**: I read those lines. **CHECKED-agent**: a sub-agent read them and reported; I did not.
  **UNVERIFIED**: stated by a comment or inferred.
- Detailed tables with every row: `parts/passes-unit-submit.md`, `parts/passes-backend.md`,
  `parts/passes-memory-other.md`.
- Classes: **console** (needed for correctness as on the console), **workaround(X)** (needed only because of host
  workaround X), **duplicate** (the same bytes read again for another purpose), **diag-in-lean** (diagnostic that
  runs in lean), **unknown**.

Facts that decide what lean runs:

- `BC5_DIAG_ENV(name)` is a null pointer in lean (`src/bc5/env_rule.hpp:10-14`, CHECKED-me). Any switch read through
  it has its default in lean; a switch whose default is "on when unset" therefore runs in lean.
- The backend has no lean form: 0 occurrences of `BC5_LEAN` in `backend/src` (CHECKED-me, grep). One archive serves
  both builds.
- Lean always runs asynchronous jobs (`g_async`, U:212-218, CHECKED-agent).

## 1. One drawing graphics buffer, guest submit to kernel submit

Counts for one dcb that draws, default switches, lean build:

- **In the unit: 14 full walks, 2 partial walks, 1 full copy** (CHECKED-agent; four of them CHECKED-me).
- **In the backend: 7 full walks, 1 partial walk, 3 full copies** (CHECKED-agent; the three copies CHECKED-me).
- Together: the buffer's packet headers are read about 21 times and its dwords are copied 4 times before the GPU
  sees them, and the buffer is walked once more after the fence.

### 1a. Per buffer, on the title's submitting thread

| # | Pass | Where | Kind, amount | Lock | Lean | Same data already read by | Why (quoted) | Class | Mark |
|---|---|---|---|---|---|---|---|---|---|
| G1 | `piece_check` wait scan | U:10142-10150 | walk, whole | none | yes | - | split at a wait the buffer does not write itself (F31: "the host splits the IB at such a wait, satisfies it on the CPU") | workaround(waits served on the CPU) | CHECKED-agent |
| G2 | tracker state copy | U:10624 | copy of four register files (28,672 slots with values) | none | yes | - | prefix source for the next buffer | workaround(shared GFX ring state, F204) | CHECKED-agent |
| G3 | `full_state::Tracker::apply` | U:10627, `full_state.cpp:190-243` | walk, whole; reads LOAD tables and nested buffers from guest memory | none | yes | - | F204: "a register-state prefix in front of the title's drawing buffers removes it" | workaround(shared GFX ring state) | CHECKED-agent |
| G4 | `ib_has_draw` | U:8347 (call 9340) | partial walk to the first draw | none | yes | G3 saw every draw | decides whether the prefix is emitted | duplicate | CHECKED-agent |
| G5 | `emit_prefix` | `full_state.cpp:263-299`, `full_state.hpp:104-108` | scan of 28,672 "has" bytes, then about 1,150 dwords emitted | none | yes | - | F204 | workaround(shared GFX ring state); its scan is the cost F483 measured | CHECKED-me |
| G6 | `submit_split` loop | U:9446-9762 | walk, whole; collects label writes (9455-9459) and waits (9460) | none | yes | G1 found the waits | serves waits on the CPU, cuts pieces | workaround(waits on the CPU); the wait search is a duplicate | CHECKED-agent |
| G7 | `ib_cond_past_end` | U:7107-7120 (call 7379) | walk, whole | slot mutex | yes | G6 | a COND_EXEC must not skip past the segment in a chain | workaround(chain) | CHECKED-agent |
| G8 | `chain_append` copy | U:7403-7404 | **copy, whole**, into the chain buffer | slot mutex | yes | - | F210: "its render thread spends three quarters of its time in the host's per-submission path" (ADR 0010) | workaround(per-submission fixed cost) | CHECKED-me |
| G9 | `f10_note` | U:7349-7373 (call 7407) | walk, whole; label writes again | slot mutex | yes | G6 collected the same label writes | exp 0430 F10, cross-queue order | duplicate | CHECKED-me (call), agent (body) |

### 1b. Per chain, in `submit_now`, under `g_dev_mutex` (taken at U:14602)

| # | Pass | Where | Kind, amount | Lean | Same data already read by | Why (quoted) | Class | Mark |
|---|---|---|---|---|---|---|---|---|
| S1 | heavy scan | U:14632-14645 | partial walk to the first draw, dispatch or nested IB | yes | G3, G4 | "An IB without draws, dispatches and nested IBs touches only its packets' operands" (run 82) | duplicate | CHECKED-me |
| S2 | probe filter (light buffers only) | U:14646-14653 | **full filter pass into a fresh vector, output thrown away** | yes | S4 asks the same question on the next line | "The forced sync (a walk over the guest's 13 GB of VMAs, ~11 ms) is for what the filter cannot see" (U:14619) | duplicate; its reason is weaker since the anonymous check moved to a thread (exp 0432 W) | CHECKED-me |
| S3 | remember-unmapped walk | U:14655-14666 | walk, whole, `memory_operands` per packet, when S2 dropped something | yes | S2, S4 | exp 0103: "cost a 9 ms walk a frame (run 372)" | duplicate (third operand walk) | CHECKED-me |
| S4 | `k1f412_pass` + `ud434` scan | U:6090-6144 (call 14683) | walk, whole; `memory_operands` + binary search per operand; a miss forces a full sync | yes (on when unset) | - | exp 0412 K1f, exp 0434: operands imported before the submit | workaround(lazy import) | CHECKED-me |
| S5 | `sync_mappings` | U:14686, body 4420-4520 | normally returns at 4453; else `/proc/self/maps` + `mincore` | yes | thread `bc5-anonchk` reads the same file every 1 s (U:4406-4415) | F26: "revalidates every mapping against `/proc/self/maps`"; "stays as a check" | workaround(guest memory once anonymous) | CHECKED-me (4446-4453, thread) |
| S6 | `direct_sync` x2 | U:14688, 3828-4240 | one `fstat` per memfd per submission; full path on change or every 250 ms | yes | - | "no event for a first write" (0432 W4) | workaround(import by CPU writes) | CHECKED-agent |
| S7 | `heap_guards_apply` | U:14709, 5544-5560 | on a layout change: **full copy + sort of the mapping list** | yes | `sorted_mappings()` already holds it sorted (D:937-942) | exp 0417: 2 MiB zero guard behind each eager heap | duplicate (the copy and sort) | CHECKED-me (5559-5560) |
| S8 | `hint_targets` | U:5663-5829 (call 14716) | walk, whole; LOAD_CONTEXT tables read from guest memory | yes | G3 read the same tables and tracked the same bases | render targets the CPU never writes must be imported before the draw | workaround(lazy import); the table read is a duplicate | CHECKED-agent |
| S9 | `ib_chain::collect` (flat aperture) | `ib_chain.hpp:81-102` (call U:14836) | walk of every piece's headers | yes | - | exp 0439 | workaround | CHECKED-agent |
| S10 | `fp439::walk` | `fp0439.hpp:48-90` (call U:14868) | walk; program per dispatch; LOAD_SH tables read | yes | - | exp 0439 flat aperture | workaround(program patch) | CHECKED-agent |
| S11 | LOAD_SH_REG_INDEX table read, first | U:15015-15035 | every pair of every table | yes | S10 | "experiment 0137: the program in the table moved to its bounded copy"; `loop_bound_copy` cannot be configured in lean (U:14304) | **diag-in-lean / dead**: its only extra effect is a call that returns 0 | CHECKED-me |
| S12 | LOAD_SH_REG_INDEX table read, second | U:15050-15057 | the same pairs again | yes | S11, twenty lines above | exp 0159: program and user data tracking | duplicate of S11 (keep this one) | CHECKED-me |
| S13 | indirect / program walk | U:15008-15222 | walk, whole; indirect arguments read on the CPU (15191-15193) | yes | - | exp 0052: "values read here can be stale"; with GPU_CHECK the value feeds a journal count only | partly diag-in-lean (the argument read) | CHECKED-agent |
| S14 | `flat_aperture_fix` | U:14874 and 15126 | called twice per top-level dispatch (cache hit the second time) | yes | itself | exp 0439 | duplicate | CHECKED-agent |
| S15 | DMA snapshot | U:14901-14916, D:438-466 | **memcpy of every DMA_DATA source of 4,096 bytes or more** into a ring BO | yes | - | F172: "copying each graphics-buffer DMA source at submission into one shared ring fixes it" | workaround(jobs run later than the title expects); owned by exp 0448 row 24 | CHECKED-agent |
| S16 | `dc439_track` | U:15768-15799 | only with a compressed display surface: 2 walks + **1 full copy** (15790) | yes | G3 | exp 0439 DCC present | workaround(presenter reads the surface on the CPU) | CHECKED-agent |

### 1c. Inside `Device::submit` (backend), still under `g_dev_mutex` until the kernel call

| # | Pass | Where | Kind, amount | Lean | Same data already read by | Why (quoted) | Class | Mark |
|---|---|---|---|---|---|---|---|---|
| B1 | `policy::filter` | D:1323, `policy.cpp:476-748` | walk + **copy 1**: source -> `main_buf` | yes | S4 checked every operand against the same index | F27: "copied into a scratch IB (GTT) either verbatim or replaced by NOPs of the same length" | workaround(a GPU fault is a reset; waits, INT_SEL, CONTEXT_CONTROL rewritten); the operand check repeats S4 | CHECKED-me |
| B2 | `executed_offsets_of` | D:1128-1150 (call 1324) | walk, whole, source and copy side by side | yes | B1 decided each packet | marks for the soft CP | duplicate walk | CHECKED-me |
| B3 | `state_stack::Tracker::apply_in_place` | D:1339, `state_stack.cpp:53` | walk, whole; LOAD_CONTEXT tables read again | yes | G3, S8 | F35: "drops the game's context registers at every pop" | workaround(forced CONTEXT_CONTROL); third reader of the same tables | CHECKED-me (call) |
| B4 | `ds439::points` | D:1415, `ds0439.hpp:40` | walk, whole | yes | B1 | exp 0050 / 0439: a DMA_DATA without CP_SYNC is not waited for | workaround | CHECKED-me (call) |
| B5 | `indirect_check::any_checked` / `apply` | D:1431-1435 | walk; with a checked packet 2 more walks + 1 copy | yes | S13 found the same packets | F106: "checked by the CP when it runs the dispatch" | workaround(stale arguments) | CHECKED-me (call) |
| B6 | `ib_chain::collect` | D:1460 | walk of every piece's headers, unfiltered source | yes | S9 built the same list | exp 0439 ib439 | duplicate | CHECKED-me (call) |
| B7 | main copy | D:1538 | **copy 2**: `main_buf` -> `image` | yes | B1 just wrote these dwords | "The IB itself is filtered into a vector first: the state-stack emulation may grow it" (D:1290) | duplicate copy when nothing grew | CHECKED-me |
| B8 | re-point pass | D:1563-1599 | walk, whole image | yes | B6 knows where every INDIRECT_BUFFER is | points nested buffers at the scratch copies | duplicate walk | CHECKED-me |
| B9 | scratch copy | D:1638 | **copy 3**: `image` -> the slot's uncached BO | yes | - | "One sequential copy into the uncached scratch (MTYPE_UC, F25); nothing reads it back" | needed (the GPU reads this) | CHECKED-me |
| B10 | `has_draw_or_dispatch` | D:1153 (call 1655) | partial walk | yes | S1, G4 | short BO lists | duplicate | CHECKED-me |

Nested buffers: each piece is read three times from guest memory (targets, filter, executed offsets) and filtered
straight into `image` (D:1547-1548, CHECKED-me): pieces already avoid copy 2.

### 1d. After the kernel call and after the fence

| # | Pass | Where | Kind | Lean | Same data already read by | Class | Mark |
|---|---|---|---|---|---|---|---|
| C1 | `register_label_writes` | U:8504-8555 (call 15636) | walk of executed packets; label writes a third time | yes | G6, G9 | duplicate | CHECKED-agent |
| C2 | `cw439::each_piece` -> collect again | U:15649 | piece list built again | yes | S9, B6 | duplicate | CHECKED-agent |
| C3 | `ho430::job_submitted` | U:8604-8620 | walk; waits a third time | yes | G1, G6 | duplicate | CHECKED-agent |
| C4 | timeout-probe copy | U:15605 | copy of the whole submitted buffer per job | **normal only**, with its word | - | diagnostic, compiled out of lean | CHECKED-agent |
| C5 | `SoftCp::execute` | U:1289-1365 | walk, whole title buffer, on the completion thread; mark array of n bytes per buffer | yes | all of the above | workaround(INT_SEL cleared, events and dropped packets done on the CPU); exp 0448 row 9 | CHECKED-agent |

## 2. Compute buffers and the ring thread's polls

| # | Pass | Where | Kind, frequency | Lean | Class | Mark |
|---|---|---|---|---|---|---|
| P1 | ring poll | U:1496-1507 | every 200 µs to 1 ms while a compute buffer is pending | yes | workaround("the driver never tells us about a doorbell write") | CHECKED-agent |
| P2 | `compute_ring_refusal` + `w428_mec_refusal` | U:6582-6618 | **the whole acb copied into a vector on every poll** when it holds an indirect dispatch (U:6584), and again at submit (U:10795); the answer is not kept | yes | duplicate (the buffer does not change between polls of the host) | CHECKED-me (6582-6592) |
| P3 | `acb_ready` + tail walk | U:6808-6896 | walk, whole, on every poll until the wait is met | yes | workaround(waits on the CPU); the walk repeats, only the label values change | CHECKED-agent |
| P4 | `ib_chain::flatten` | `ib_chain.hpp:194-252`, D:1260-1274 | copy of every segment of a compute chain into one vector | yes | workaround(unexplained hang, exp 0439 fl439); exp 0448 row 23 | CHECKED-agent |

## 3. Other movers

| # | Mechanism | Where | Kind, amount, frequency | Lean | Why | Class | Mark |
|---|---|---|---|---|---|---|---|
| M1 | presenter's read of the frame | p0001:7392-7398 (`BufferCache::ObtainBufferForImage`, `TryReadBacking`), v113:1112-1114 | **CPU copy of the whole flipped surface per flip** into a Vulkan staging buffer (33,423,360 bytes at 3840x2160, exp 0351), then GPU copies to the presenter image and the swapchain | yes | ADR 0005 §4: "the first image appears through the existing `sceVideoOutSubmitEopFlip` path with no extra code" | workaround(the host's Vulkan presenter); ADR 0017 / D32 replaces it | CHECKED-me (the read call), agent (the rest) |
| M2 | view list rebuild | U:2404-2425 | every range copied into a `DView` with a `std::string` name on each range generation change | yes | views drive import and mapping | workaround(import by views); the range table is already an immutable snapshot | CHECKED-agent |
| M3 | mapping rebuild + K1r cover | U:4129-4240, 3632-3689 | per full sync; cover pass over every view; SEEK_DATA re-asked every 100 ms (3601, 3662) while the direct sync asks the same file (3886) | yes | exp 0412 K1r | workaround(lazy views); the two SEEK_DATA walks overlap | CHECKED-agent |
| M4 | `bc5-anonchk` thread | U:4406-4415 | `/proc/self/maps` every 1 s | yes | exp 0432 W | workaround; second reader of the file beside S5 | CHECKED-me |
| M5 | memory line thread | U:10739-10764, 1877 | 4 kernel files every 10 s; in lean `journal()` returns at once, so the line is formatted and dropped | **yes, by default** | exp 0401 diagnostics | **diag-in-lean** | CHECKED-me |
| M6 | maps check thread | U:2448-2484 | `/proc/self/maps` every 5 s, "counts only" | **no** (corrected 12-01: it starts only in mode 1, U:2497-2501, and `mr415_mode()` is 0 in lean, U:2489-2490, 2056; exp 0448's row said it runs in lean) | exp 0415 | normal-build diagnostic, compiled-in but never started in lean | CHECKED-me |
| M7 | clock reads | D (about 20 `now_ms()` per submit), U (about 10) | feed stat and journal lines only | yes | timing journals | diag-in-lean | UNVERIFIED (exp 0448 row 25's count) |
| M8 | APR read-ahead | p0001:59010-59014, 59204-59222 | file data read into host vectors, then memcpy into the guest; plain reads go straight into guest pages | yes | exp 0214 read-ahead | workaround(read-ahead); one extra copy of read-ahead data | CHECKED-agent |
| M9 | texture and buffer uploads | p0001:7360 (F46) | the old Vulkan caches do not run for the title's rendering in direct mode; only for the presented frame (M1) | - | - | not a cost | CHECKED-agent |
| M10 | save data | `save_guard0412.hpp` | copies and hashes nothing | - | - | not a cost | CHECKED-agent |
| M11 | shader lookups | U:14460-14544 | per program a cache check; the 64 KiB scan runs once per new program | yes | exp 0439 | workaround | CHECKED-agent |

Gone since the exp 0412 audit (CHECKED-agent): aliases, learned windows, zero skip with its canary scan and its poll,
the forget pass, `HOST_INDIRECT`. Still there: every copy A1-A8 of that audit, the sync, hints, remember-unmapped,
lazy release, the scratch zero buffer.

## 4. Where the same thing is read more than once

| What | Readers, in order | Count |
|---|---|---|
| Packet headers of one drawing dcb | G1, G3, G6, G7, G9, S4, S8, S9, S10, S13, C1, C2, C3, C5 + B1, B2, B3, B4, B5, B6, B8 | about 21 full walks |
| The dwords of one dcb | G8, B1, B7, B9 | 4 copies (3 if nothing is chained) |
| Label writes of one buffer | G6 (U:9455), G9 (U:7363), C1 (U:8518), C5 (U:1323) | 4 |
| Waits of one buffer | G1 (U:10148), G6 (U:9460), C3 (U:8616) | 3 |
| "Is every operand mapped?" | S2 (U:14652), S3 (U:14661), S4 (U:6108), B1 (`policy.cpp:577-585`) | up to 4 |
| LOAD_CONTEXT tables in guest memory | G3, S8 (U:5789-5821), B3 (`state_stack.cpp:118-137`), S16 when present | 3 to 4 |
| LOAD_SH_REG_INDEX tables in guest memory | G3, S10, S11, S12 | 4 |
| Piece list of a chained frame | S9 (U:14836), C2 (U:15649), B6 (D:1460) | 3 |
| "Does it draw?" | G4, S1, B10 (+ two more header walks for non-drawing buffers) | 3 to 5 |
| The device mapping list, sorted | kept index (D:937-942); copied and sorted again at U:5559-5560; copied at U:4513 | 3 |
| `/proc/self/maps` | S5, M4 (M6 in normal builds with its word) | 2 readers in lean |

## 5. Not determined from the code

- Whether the deployed backend archive is built from the repo's `backend/src` as read here.
- Real sizes and counts per frame for S2, S15, P2, P3 (the journals hold them; no lean record does).
- Exact line numbers of `memory.cpp` and `videoOut.cpp` in the shared build.
- The upstream presenter code between `PrepareFrame` and the staging read (not in the supplied sources).
- Whether a normal build with an empty environment runs C1-C3 (`r.pending` in synchronous mode).
