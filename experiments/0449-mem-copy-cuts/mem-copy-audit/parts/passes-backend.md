# Backend passes over a command buffer (hand-over to CS ioctl and after)

Read-only trace, 2026-11-30. Sources read in full: `backend/src/direct.cpp` (1917 lines), `policy.cpp`,
`indirect_check.cpp`, `full_state.cpp`, `draw_args.cpp`, `state_stack.cpp`, `shadow_labels.cpp`, `cu_tables.cpp`,
`ib_split.cpp`, `reg_catch.cpp`, `pm4.cpp`, `dispatch_min.cpp`, `CMakeLists.txt`, and the headers `direct.hpp`,
`policy.hpp`, `ib_chain.hpp`, `ds0439.hpp`, `mapping_index.hpp`, `env_flag.hpp`, `ib_split.hpp`, `acb_restore.hpp`,
`start_state.hpp`, `gc_trace.hpp`, `post_rule.hpp`. Caller: the scratch copy of `bc5LleAgc.cpp` (17,235 lines), read
around `submit_now` (14573-15600) and the functions named below; `src/bc5/switch_defaults.hpp` of the same tree for
defaults. File:line without a path prefix means `backend/src/` or `backend/include/bc5/`; "caller:" means
`bc5LleAgc.cpp` of the scratch tree.

Terms: "main IB" = the span handed to `Device::submit` (the title's buffer, or the caller's chain / rebuilt copy);
"piece" = an INDIRECT_BUFFER target reached from it. n = dwords of the main IB.

Default configuration assumed (facts, each CHECKED at the line given):
- `set_state_stack(true)`, `set_short_lists(true)`, `set_dma_idle(true)`, `set_async(g_async)` — caller:2139-2151.
- `opt.cu_mask = g_cu_mask`, a `constexpr 0xffffffff` — caller:2092, 14883.
- `opt.gpu_check_indirect = true` when `BC5_DIRECT_GPU_CHECK` is on; default "1" (switch_defaults.hpp:189) — caller:15006-15007.
- `opt.dma_sync_before_dispatch` from `BC5_DIRECT_DMA_SYNC`, default "1" (switch_defaults.hpp:151) — caller:14887-14888.
- `opt.dma_snapshot_min` = 4096 for kind "dcb", 0 otherwise (`BC5_DIRECT_DMA_SNAPSHOT` default "4096", switch_defaults.hpp:190) — caller:14908-14915.
- `opt.job_timestamps` from `BC5_DIAG_ENV("BC5_DIRECT_JOB_TS")`: off; in lean `BC5_DIAG_ENV` is a constant nullptr (env_rule.hpp:11) — caller:14919.
- `opt.mapped` = the caller's lambda over one `sorted_mappings()` snapshot — caller:14820, 14896-14900.
- `opt.drop_gds = false`, `opt.extra_drop` (empty with `BC5_DIRECT_INDIRECT_DRAWS=multi`, the default), `opt.drop_offsets` / `opt.keep_wait_offsets` filled by the caller; `mec_indirect_base`, `gds_shadow_va`, `prologue`, `epilogue`, `stat_sample_va` are never set by the caller (grep of `opt.` fields, caller) → 0 / empty.
- Backend environment switches: `BC5_DIRECT_IB_CHAIN=1`, `BC5_DIRECT_IB_CHAIN_FLAT=1` (compute jobs only), `BC5_DIRECT_DMA_SYNC_MEC=1`, `BC5_DIRECT_DMA_SYNC_LABEL=1` (switch_defaults.hpp:147-153, kSoft, both builds); `BC5_DIRECT_SHADOW_LABELS`, `BC5_DIRECT_GPU_CHECK_PRODUCT` no row (off; switch_defaults.hpp:209-212); `BC5_DIRECT_DRAW_ARGS_JOURNAL` off and unset in lean (switch_defaults.hpp:253-256); `BC5_REG_CATCH`, `BC5_0439_PASS_CONTEXT_CONTROL` no row (off); `BC5_DIRECT_0442_GC_NOCOPY`, `BC5_DIRECT_0442_SNAP_GROW`, `BC5_DIRECT_0438_A2`, `BC5_DIRECT_SLOT_GROW`, `BC5_DIRECT_SLOT_PREALLOC` on unless "0" (direct.cpp:223, 562, 637, 669, 671).

Lean: the backend has no `BC5_LEAN` / `NDEBUG` / diagnostic-macro conditional at all (grep over `src/*.cpp` and
`include/bc5/*.hpp`: only `BC5_0438_A2_CHECK_BUILD`, `AMDGPU_INFO_GPUVM_FAULT`, `_MSC_VER`, `BC5_WITH_AMDGPU` and the
test "PLANT" macros). One archive serves both builds ("one archive for both builds", switch_defaults.hpp:254). So no
pass below is compiled out of lean; lean differs only through what the caller passes and through the one unset word.

## 1. Ordered table

All rows CHECKED unless marked. "Times" is per `Device::submit` call.

| # | Pass (function) | file:line | Kind | Amount relative to buffer | Times per submission | Gate (switch, default; lean?) | Same data already read by (caller function, line) | Reason (quoted) |
|---|---|---|---|---|---|---|---|---|
| 0 | `fopt = opt` (copy of FilterOptions: its vectors `extra_drop`, `drop_offsets`, `keep_wait_offsets`, `prologue`, `epilogue` and the `mapped` std::function); `pro_v`, `epi_v` copies | direct.cpp:1278-1279, 1297 | copy (options, not the IB) | size of the option vectors | 1; plus `nested_opt = fopt` once per piece (direct.cpp:1545) | always; lean same | — | "Experiment 0124: the job's own timestamps, at the end of the prologue and of the epilogue; their address is filled in once the slot is known." |
| 1 | `ib_chain::flatten` | ib_chain.hpp:194-252; called direct.cpp:1260-1270 | walk + copy + guest read | every chain segment scanned to its chain packet and copied into `flat_local` (std::vector, per call) | 1 scan + 1 copy per segment | `BC5_DIRECT_IB_CHAIN_FLAT`: "1" = compute-ring jobs only (default), "2" every job; a GFX job skips it; lean same | caller `pc439_chain_draw` caller:8375-8380 and fp439 `ib_chain::collect` caller:14836 walk the same segments | "exp 0439 (tag fl439): BC5_DIRECT_IB_CHAIN_FLAT, a top-level chain laid out flat (bc5/ib_chain.hpp flatten)." |
| 2 | `policy::filter` on the main IB → `impl_->main_buf` | policy.cpp:443-750; called direct.cpp:1320-1323 | walk + copy | whole IB read once, every dword written once to `main_buf` (std::vector kept between submissions, resized to n) | 1 | always; lean same. Fast path for plain SET packets only when `opt.drop_offsets.empty()` and `BC5_REG_CATCH` off (policy.cpp:469) | caller `submit_now` probe filter caller:14650-14652 (non-heavy buffers only); crash-journal filter caller:15294-15296 (only with a dump dir and not journal-min; lean never); caller's survey loop caller:15008-15222 (headers) | "The IB itself is filtered into a vector first: the state-stack emulation may grow it (a CLEAR_STATE pop becomes the SET_CONTEXT_REG packets of the saved context)" |
| 2a | — inside 2: memory-operand check `memory_operands` + `opt.mapped` | policy.cpp:78-161, 577-585 | lookup (no content read) | one std::vector per packet that reaches the branch; one `mapped()` call per operand | once per type-3 packet not caught by an earlier `else if` | `opt.mapped` set (always) | caller `k1f412_pass` caller:6099-6110 (same `memory_operands` + `covered_sorted` per operand; default on in both builds, caller:5981-5990); `ww412_packets` caller:5951-5960 (BC5_GUARD_WRITERS, off; lean never) | "Every memory operand must lie inside a userptr mapping, or the packet is NOP-ed" (caller:14781; policy.hpp:117: "every packet whose memory operand lies outside the mapped ranges is dropped instead of faulting the GPU") |
| 2b | — inside 2: `touched.emplace_back` per accepted operand (wrapper lambda) | direct.cpp:1295-1312 | copy (operand list) | one (address, bytes) pair per accepted operand | once per operand | `short_lists_ && include_mappings_ && opt.mapped` (default on); the list is used only when the IB has no draw/dispatch (direct.cpp:1676-1714) | — | "Short lists: the operands the filter accepts are recorded, for the BO list of an IB without draws and dispatches." |
| 2c | — inside 2: `drop_offsets` / `keep_wait_offsets` / `written` linear `std::find` | policy.cpp:524-526, 535-542 | lookup | O(list) per type-3 non-dropped packet (drop_offsets), per WAIT_REG_MEM (the other two) | per packet | when the lists are non-empty | the caller built `drop_offsets` in its own walk, caller:15008-15222 | "Dword offsets of packets to drop, decided by the caller from data the filter cannot see" (policy.hpp:145) |
| 2d | — inside 2: DMA_DATA source snapshot `Impl::snapshot` | direct.cpp:438-464 (memcpy :459); hooked direct.cpp:1314-1319; called policy.cpp:643-656 | guest read + copy | `bytes` of the DMA source (≥ `dma_source_min` = 4096, ≤ 16 MiB = ring/4; count field masked to 21 bits) memcpy'd from guest memory into the snapshot ring BO (write-combined GTT, 8 MiB growing to 64 MiB) | once per passing memory-source DMA_DATA of the main IB and of every piece (`nested_opt = fopt`) | `opt.dma_snapshot_min != 0` (caller: 4096 for "dcb" only) and not `legacy_scratch_va`; `BC5_DIRECT_0442_SNAP_GROW` on unless "0"; lean same | — (the caller does not read DMA sources) | "Experiment 0122 (FilterOptions::dma_snapshot_min): one ring of copies of the jobs' DMA_DATA sources, 128 MiB above the scratch, allocated on first use." |
| 2e | — inside 2: register catcher `reg_catch::check` | reg_catch.cpp:67-105; policy.cpp:587-602 | guest read | LOAD_*_REG_INDEX pair list, 8 × count bytes, direct pointer | per live type-3 packet | `BC5_REG_CATCH` (getenv, read once), default off; also disables the fast path | caller's table catcher `catch_add` caller:15163-15174 (experiment 0401, its own gate) | "The register catcher (bc5/reg_catch.hpp): a packet that would write a register outside its space never reaches the GPU." |
| 3 | `executed_offsets_of` (main IB) | direct.cpp:1128-1150; called :1324 | walk | all headers of `src` and of `main_buf`; pushes one offset per surviving type-3 packet into `r.executed_offsets` | 1 (+ a re-split per flat segment, :1325-1335, compute chains only) | always; lean same | — | "Which type-3 packets of `src` survived the filter into `dst` (the filter NOPs in place)." |
| 4 | `state_stack::Tracker::apply_in_place` | state_stack.cpp:53-155; called direct.cpp:1338-1340 | walk + guest read; copy only on a pop | whole IB walked (headers from `src`, values from `main_buf`); a CLEAR_STATE cmd 2 pop rebuilds the whole IB in a new vector (`out.reserve(n + 2048)`, swap) | 1 walk; 0 or 1 whole copy | `state_stack_` (caller sets true) and `opt.mapped` and GFX ring; lean same | caller `piece_check` → `full_state::Tracker::apply` caller:10127-10138, 10627 (all register spaces, follows IBs, reads the same LOAD tables); `hint_targets` caller:5768-5790 (SET_CONTEXT_REG, LOAD_CONTEXT_REG_INDEX pair tables); `dc439_track` caller:15790-15792 runs a second `state_stack::Tracker::apply_in_place` over a whole copy `g_io` of the same IB (gate: `BC5_DIRECT_DCC_PRESENT=2`, default, and a registered compressed surface) | "Emulate the console CP's context-state stack (CLEAR_STATE cmd 1 / cmd 2 around the driver's internal draws; bc5/state_stack.hpp)" (direct.hpp:191) |
| 4a | — inside 4: LOAD_CONTEXT_REG_INDEX / LOAD_CONTEXT_REG table read | state_stack.cpp:110-143 | lookup + guest read (direct pointer, `volatile`) | `readable(a, bytes)` then cnt × 4 or cnt × 8 bytes (cnt ≤ 4096); LOAD_CONTEXT_REG: cnt × 4 per (offset, count) pair | once per live, unconditional load packet; the filter already looked the same address up (2a), so 2 lookups per table, 1 read; nothing cached | as row 4 | as row 4 (the caller reads each such table up to three more times) | "the register tables are read from this process's memory" (direct.hpp:194) |
| 5 | `cu_tables::apply` | cu_tables.cpp:25-103; called direct.cpp:1344-1346 | walk + copy + guest read (LOAD_SH_REG / _INDEX tables) | whole IB, new vector | 0 by default | `opt.cu_mask != 0xffffffff && opt.mapped`; caller's mask is a constexpr 0xffffffff → never runs | caller survey reads LOAD_SH_REG_INDEX pair tables twice, caller:15015-15035 and 15050-15057 | "The CU mask for registers loaded from memory (phase 3 step f): a SET_SH_REG after the load." |
| 6 | `shadow_labels::apply` (+ `insert_before`) | shadow_labels.cpp:69-165; called direct.cpp:1351-1361 | walk; walk + copy when labels found | whole IB; `insert_before` rebuilds it | 0 by default | `BC5_DIRECT_SHADOW_LABELS` (getenv in `Device::open`, direct.cpp:660), off; GFX ring only | caller label passes (`register_label_writes` caller:8504, after the submit) | "Experiment 0341 (arm 2): host-owned shadow labels for the main IB's own syncs on the GFX ring" |
| 7 | PFP_SYNC_ME insertion loop + `insert_before` | direct.cpp:1373-1391 | walk (+ walk + copy) | whole `main_buf` | 0 by default | `opt.mec_indirect_base != 0 && !opt.gpu_check_indirect && !comp`; the caller never sets `mec_indirect_base` | caller's own mec rebuild caller:15344-15417 does the same job on its copy | "Experiment 0038: a compute IB's DISPATCH_INDIRECT, rewritten for the GFX ring (FilterOptions::mec_indirect_base), gets a PFP_SYNC_ME in front" |
| 8 | `ds439::points` | ds0439.hpp:40-85; called direct.cpp:1413-1418 | walk | whole `main_buf` (headers; one std::vector of words per insertion point) | 1 | GFX: `opt.dma_sync_before_dispatch` or `BC5_DIRECT_DMA_SYNC_LABEL=1`; compute: `BC5_DIRECT_DMA_SYNC_MEC=1` or LABEL; all default on; lean same | — | "Experiment 0050: CP DMA runs beside the CP, and a DMA_DATA without CP_SYNC is not waited for by the dispatches after it." |
| 8a | `indirect_check::insert_before` for the waits | indirect_check.cpp:376-424; direct.cpp:1417 | walk + copy | whole IB into a new vector, plus `new_at` (n+1 entries of 8 bytes) | 1 only when row 8 found a point | as row 8 | — | "Experiment 0052: an IB with its own COND_EXEC gets them too, the counts grown around them." |
| 9 | `draw_args::scan` (+ `da_submit`) | draw_args.cpp:26-57; called direct.cpp:1424-1430 | walk + guest read (process_vm_readv) | whole IB; 16 bytes per DRAW_INDIRECT / DRAW_INDEX_INDIRECT with a base | 0 by default | `BC5_DIRECT_DRAW_ARGS_JOURNAL` (getenv in open, direct.cpp:664), off; lean: the word is unset by the caller (switch_defaults.hpp:253-256); GFX only | caller survey reads the same arguments by pointer, caller:15178-15193 (always) | "Experiment 0381: BC5_DIRECT_DRAW_ARGS_JOURNAL=1 (default off), the GFX jobs' indirect draw arguments read at submit and again at completion or timeout" |
| 10 | `indirect_check::any_checked` | indirect_check.cpp:72-80; called direct.cpp:1431 | walk (early exit) | headers up to the first DISPATCH_INDIRECT / DRAW_(INDEX_)INDIRECT; whole IB when there is none | 1 | `opt.gpu_check_indirect` (caller: on) and `BC5_DIRECT_0442_GC_NOCOPY` on unless "0"; lean same | caller survey finds the same packets, caller:15178 | "a job with no packet the CP check instruments skips indirect_check::apply, which returned a whole copy of the IB for it on every submit" (direct.cpp:117-118, experiment 0442 bake 1c, D28) |
| 11 | `indirect_check::apply` | indirect_check.cpp:82-349; called direct.cpp:1435-1440 | 2 walks + copy | count pass over the whole IB (:100-109), build pass over the whole IB into a new vector (:124-295), `new_at` (n+1 × 8 bytes) when the IB has a COND_EXEC; whole pass repeated per overflowing COND_EXEC range (≤ 64 attempts, plus one `excluded` copy) | 0 when row 10 says no; else 2 walks + 1 copy | as row 10 | caller survey tracks SET_BASE index 1 and reads the arguments on the CPU, caller:15176-15220 | "Experiment 0052: the group counts checked by the CP when it runs the dispatch" |
| 12 | DMA-idle tail: 7 dwords appended to `main_buf` | direct.cpp:1452-1456 | copy (7 dwords; a vector reallocation is possible) | 7 dwords | 1 | `dma_idle_` (caller: true), GFX ring | — | "Every IB ends with a zero-byte DMA_DATA carrying CP_SYNC: the CP then waits for all CP DMA operations to finish before the IB ends." (direct.hpp:204) |
| 13 | `ib_chain::collect` → `targets_of` (or `nested_targets` with the chain rule off) | ib_chain.hpp:81-166; direct.cpp:1459-1487 (old loop :1177-1198) | walk + lookup + guest read | headers of the main IB (`ib.data()`, the unfiltered source) and of every piece, each once; one `mapped()` per INDIRECT_BUFFER target; `seen` test linear over the pieces | 1 per piece (main included) | always; `BC5_DIRECT_IB_CHAIN` (default "1") picks which loop; lean same | caller fp439 `ib_chain::collect` caller:14836 (default on with `BC5_DIRECT_FLAT_APERTURE=1`); `pc439_chain_draw` caller:8375-8380; `compute_ring_refusal` caller:6599, 6618 (acbs) | "The nested copies let the filter see the console's compute rings, which are rings of INDIRECT_BUFFER packets (step e)." |
| 14 | copy `main_buf` → `impl_->image` | direct.cpp:1505-1506, 1529-1541 | copy | whole filtered main IB (dword loop), plus prologue, epilogue, NOP padding, zeroed flag / slot / timestamp words | 1 | always; lean same | — | "Experiment 0027: the IB is assembled and scanned in this cached buffer and copied into the scratch once; every read of the uncached scratch cost more than the walk itself." |
| 15 | `policy::filter` per piece, straight into `image` | direct.cpp:1543-1549 | walk + copy + guest read | each piece read once from guest memory and written once; rows 2a-2e apply (with a fresh `nested_opt` copy per piece) | 1 per piece | always | caller `full_state::Tracker::apply` follows the same pieces, caller:10627 | "nested IBs: no statistics samples (their slots belong to the main IB)" |
| 16 | `executed_offsets_of` per piece | direct.cpp:1550-1553 | walk + guest read | piece headers from guest memory and from `image` | 1 per piece | always | — | as row 3 |
| 17 | re-point pass | direct.cpp:1561-1599 | walk | headers of every piece in `image` (main included); per INDIRECT_BUFFER a linear search over the pieces | 1 | always | — | "Point the surviving INDIRECT_BUFFER packets at the scratch copies." |
| 18 | `ib_split::split` | ib_split.cpp:78-131; called direct.cpp:1612-1636 | walk | headers of `image[0, padded)`; a `bounds` vector with one entry per packet | 0 unless `padded > 0xf0000` dwords | size only (`ib_max_dw` is a constant; no getenv reads `BC5_DIRECT_IB_MAX_DW` although direct.cpp:143 names it) | — | "Experiment 0349: the executed IB [0, padded) cut into up to four IBs when it is over the limit" |
| 19 | `memcpy(image → scratch BO)` | direct.cpp:1637-1638 | copy | `bytes` = everything laid out (prologue, main IB, pieces, flag / slot / timestamp words) into the slot's CPU-mapped GTT BO (MTYPE_UC on the GPU side) | 1 | always | — | "One sequential copy into the uncached scratch (MTYPE_UC, F25); nothing reads it back." |
| 20 | `has_draw_or_dispatch` | direct.cpp:1153-1166; called :1653-1658 | walk (early exit) | headers of the main IB in `image` up to the first draw/dispatch, then of each piece until one is found | 1 | `short_possible` (default on) | caller's "heavy" loop caller:14634-14645 (same test on the unfiltered IB, plus INDIRECT_BUFFER) | "An IB (with its nested IBs) that holds no draw and no dispatch reaches guest memory only through the operands of its packets." (direct.hpp:197) |
| 21 | BO list build | direct.cpp:1641-1733 | lookup / list build (no IB access) | `bos` always gets every slot BO (up to 128) + snapshot ring + code + GDS/OA/GWS + shadow; full list: all userptr BOs + every imported BO with a mapping, only when not `kept`; short list: per userptr a linear test against every `touched` operand, per operand a binary search in `shared_maps` (linear when not disjoint) | 1; `amdgpu_bo_list_create` skipped when `kept` | `include_mappings_` (true); `kept` while `list_gen` and `with_gds` are unchanged | — | "The BO list of a submission with draws names every mapping; it is kept between submissions while the set of mapped BOs stays the same (experiment 0022)." |
| 22 | `amdgpu_cs_submit` | direct.cpp:1797 | kernel call | 1-4 IB descriptors + BO list handle + dependencies | 1 | — | — | "exp 0436 (tag su436): the kernel call without the lock; the caller keeps this ring's order" |
| 23 | after the call, async: slot bookkeeping, `snap_commit`, `da_pending` move | direct.cpp:1805-1818; `snap_commit` :468-473 | bookkeeping | no IB access | 1 | async (lean: always; `g_async = g_journal_min`, caller:1996, 213) | — | "After the job is on the ring: its copies are kept from being overwritten until it is done." |
| 24 | `Device::finish`: `da_complete` → `draw_args::reread` | direct.cpp:517-536, 1909-1910; draw_args.cpp:129-136 | guest read (process_vm_readv) | 16 bytes per recorded indirect draw | 0 by default | as row 9 | — | as row 9 |
| 25 | `Device::finish`: `read_job_ts` | direct.cpp:344-349, 1911 | read of the scratch BO | 16 bytes | 0 by default | `ts_off != 0` ⇐ `opt.job_timestamps` (off; lean never) | — | "The two timestamps of the slot's last job (FilterOptions::job_timestamps)." |
| 26 | `Device::finish`: `read_counts` | direct.cpp:304-342, 1912 | read of the scratch BO + guest read (process_vm_readv) | 4 bytes (would word); per shadowed label 8 bytes of scratch + 8 bytes of guest memory | 0 by default | `BC5_DIRECT_GPU_CHECK_PRODUCT=count…` / `BC5_DIRECT_SHADOW_LABELS=count`, both off | — | "compares, after each GFX job, every shadowed label of the title with its slot" (direct.cpp:292-294, experiment 0442) |

Passes outside `submit` (not per submission, or called by the caller, not by `submit`):

| # | Pass (function) | file:line | Kind | Amount | When | Gate | Same data read by caller | Reason (quoted) |
|---|---|---|---|---|---|---|---|---|
| 27 | `Device::sorted_mappings` | direct.cpp:937-995 | lookup (returns a shared_ptr snapshot) | with A2: no rebuild, no copy; without A2 or after `free_shared`: users sorted + merged with `shared_maps` into a new vector | per caller call (caller: ≥ 1 per `submit_now`, caller:14820, and once more in most caller passes) | `BC5_DIRECT_0438_A2` on unless "0"; compare-only check only in `BC5_0438_A2_CHECK_BUILD` builds | — | "Experiment 0037: the same list sorted by address, shared and rebuilt only when a mapping changes. A title with 12,000 mappings spent a sort of the copy in every submission." |
| 28 | `Device::mappings` | direct.cpp:929-935 | copy | the whole mapping list into a new vector | per caller call (caller:4513, 4528, 5559, 5745, 11077; 14780 only with the shader dump switch) | none | — | (no comment at the function; caller:14777: "Experiment 0109: the mapping list is copied only when BC5_DIRECT_SHADER_DUMP is set") |
| 29 | `map_userptr` | direct.cpp:847-906 | map (pin), no copy | linear overlap scan over `userptrs`; `amdgpu_create_bo_from_user_mem` + VA map; index edit (one chunk ≤ 1024 entries copied, mapping_index.hpp:139-169) | per mapping change | — | — | "Maps [cpu_va, cpu_va + size) — page-aligned host memory of this process — into the GPU at the same address." (direct.hpp:112) |
| 30 | `import_memfd` | direct.cpp:997-1034 | map (udmabuf + dma-buf import), no copy | pages pinned by the kernel | per import | — | — | "ADR 0006: a range of a sealed memfd (F_SEAL_SHRINK) as GPU memory without userptr" (direct.hpp:119) |
| 31 | `map_shared` / `unmap_shared` / `free_shared` | direct.cpp:1040-1123 | map; list edit | VA op; sorted insert into `shared_maps` (vector insert), binary search on unmap, one pass on free; index edit as row 29 (free drops the index: next `sorted_mappings` rebuilds) | per mapping change | — | — | "Experiment 0170: shared_maps is kept sorted by address (map_shared inserts in place, unmap_shared finds by binary search)" |
| 32 | `scratch_reserve` | direct.cpp:557-632 | BO alloc + map | slot BO, power-of-two size ≥ 64 KiB; 128 slots preallocated at 256 KiB in `open` (direct.cpp:774-796) | only when a job outgrows its slot | `BC5_DIRECT_SLOT_GROW`, `BC5_DIRECT_SLOT_PREALLOC` on unless "0" | — | "exp 0432 (tag s432): the large slot buffers, once, before the title maps anything" |
| 33 | `policy::compute_ring_refusal` (`refusal_in`) | policy.cpp:224-280 | walk + guest read | headers of the IB and of every mapped target (3 call levels, chains followed) | per caller call (caller:6599, 6618) | caller | backend rows 13, 15 walk the same pieces later | "INDIRECT_BUFFER targets are followed (up to three levels) when `mapped` accepts their range" (policy.hpp:212) |
| 34 | `full_state::Tracker::apply` / `apply_level` | full_state.cpp:157-261 | walk + guest read (through the caller's reader, a direct pointer) | whole IB + nested IBs (4 levels / chain budget); every LOAD_*_REG and LOAD_*_REG_INDEX table of all spaces; `body()` vector copy per SET_BASE / INDEX_* / CONTEXT_CONTROL packet | per caller call (caller:10627 for every cc/hib/dcb; also 7984, 8288, 9532) | caller | backend row 4 (context tables) reads the same tables again | "Walks ib with t ... follows INDIRECT_BUFFER packets ... through the reader, four levels deep." (full_state.cpp:359) |
| 35 | `full_state::Tracker::emit_prefix` | full_state.cpp:263-299 | copy (register file → new vector) | every tracked register of 4 spaces | per caller call (`prefix_of`, caller:8494-8500, from caller:9341, 9654, 9725) | caller (`prefix_all()` etc.) | — | "CONTEXT_CONTROL with load and shadow enables 0x80000000, the form the policy forces." |
| 36 | `full_state::check_split`, `for_each_draw` / `walk_draws` | full_state.cpp:314-406 | walk + guest read | whole IB, tracker applied segment by segment | caller only (caller:10181 inside the draw journal) | caller diagnostics | — | "Walks ib with t, calling f before every draw" |
| 37 | `acb_restore::wants`, `Touched::scan`, `final_value` | acb_restore.hpp:50-60, 294-353, 169-285 | walk + guest read | whole IB (+ nested through the reader) | caller only | caller (`BC5_DIRECT_ACB_STATE_RESTORE`; its kFixes row is `#ifndef BC5_LEAN`, switch_defaults.hpp:29-31) | — | "the buffers whose dispatches could inherit compute state" |
| 38 | `state_stack::Tracker::apply` (non-in-place) | state_stack.cpp:45-51 | copy + row 4 | whole filtered IB copied, then row 4 | not called by `submit` (tests / tools) | — | — | — |

## 2. Counts for one drawing graphics buffer in one `Device::submit` call (default options)

Case: a "dcb" on the GFX ring that holds draws, with the defaults listed at the top. Facts, CHECKED.

Base case (no INDIRECT_BUFFER target, no checked indirect packet, no CLEAR_STATE pop, no unsynced DMA_DATA before a
dispatch or label write):

- Full walks of the main IB: **7**
  1. `policy::filter` — policy.cpp:476-748 (called direct.cpp:1323)
  2. `executed_offsets_of` — direct.cpp:1128 (called :1324)
  3. `state_stack::Tracker::apply_in_place` — state_stack.cpp:53 (called direct.cpp:1339)
  4. `ds439::points` — ds0439.hpp:40 (called direct.cpp:1415)
  5. `indirect_check::any_checked` — indirect_check.cpp:72 (called direct.cpp:1431; full because nothing matches)
  6. `ib_chain::collect` → `targets_of` — ib_chain.hpp:81, 105 (called direct.cpp:1460; reads the unfiltered source)
  7. re-point pass — direct.cpp:1563-1599
- Partial walk: **1** — `has_draw_or_dispatch`, direct.cpp:1153 (called :1655; stops at the first draw).
- Full copies of the main IB: **3**
  1. source → `impl_->main_buf` (std::vector kept) inside `policy::filter` — policy.cpp:506-508, 605, 624
  2. `main_buf` → `impl_->image` (std::vector kept) — direct.cpp:1538
  3. `image` → the slot's CPU-mapped scratch BO, `std::memcpy` — direct.cpp:1638

Additions, each a fact of the code path:

- A checked indirect packet in the IB (DISPATCH_INDIRECT of the ring's form, DRAW_INDIRECT, DRAW_INDEX_INDIRECT):
  `any_checked` becomes partial and `indirect_check::apply` adds 2 full walks (indirect_check.cpp:100-109, 124-295)
  and 1 full copy (new vector, :112-113, 277) → **8 full walks + 2 partial, 4 copies**; with a COND_EXEC in the IB
  also a `new_at` array of 8 bytes per dword (:122-123).
- A DMA wait to insert: `indirect_check::insert_before` adds 1 full walk + 1 full copy + `new_at` (indirect_check.cpp:376-424).
- A CLEAR_STATE cmd 2 with a saved context: the state-stack pass rebuilds the IB, +1 full copy (state_stack.cpp:92-101, 152-154).
- Each INDIRECT_BUFFER piece: 3 direct reads of the guest buffer's headers/body (`targets_of`, `policy::filter`,
  `executed_offsets_of`), 1 copy into `image` (the filter writes it there, direct.cpp:1547-1548), 1 more header walk
  in `image` (re-point), and it rides in copy 3.
- Non-default switches add: `cu_tables::apply` (+1 walk, +1 copy), `shadow_labels::apply` (+1 walk, +1 walk + copy when
  labels are shadowed), `draw_args::scan` (+1 walk), the PFP loop (+1 walk, +1 walk + copy).

## 3. Guest-memory read sites in the backend

No `pread`, no `/proc/<pid>/mem` anywhere in the backend (grep over `src/*.cpp`, `include/bc5/*.hpp`). CHECKED.

process_vm_readv (3 sites, all off by default):

| Site | file:line | Bytes per call | Calls | Gate |
|---|---|---|---|---|
| `Impl::da_read` via `draw_args::scan` | direct.cpp:504-507; draw_args.cpp:50 | 16 | 1 per based DRAW_INDIRECT / DRAW_INDEX_INDIRECT of the main IB, at submit | `BC5_DIRECT_DRAW_ARGS_JOURNAL` (off; unset in lean) |
| `Impl::da_read` via `draw_args::reread` | direct.cpp:519; draw_args.cpp:133 | 16 | the same records again at completion or timeout (not cached: the second read is the point) | same |
| `Impl::read_counts` | direct.cpp:319-320 | 8 | 1 per shadowed label per completed GFX job | `BC5_DIRECT_SHADOW_LABELS=count` (off) |

Direct pointer reads of guest memory (the address is dereferenced in this process):

| Site | file:line | Bytes | Frequency | Cached / re-read |
|---|---|---|---|---|
| main IB source (`ib` span) | policy.cpp:477-624; direct.cpp:1131; state_stack.cpp:63; ib_chain.hpp:84 | 4 × n | 4 reads of the headers (filter, executed offsets, state stack, collect), 1 of the bodies (filter) | not cached; later passes work on `main_buf` / `image` |
| INDIRECT_BUFFER pieces | ib_chain.hpp:113 (or direct.cpp:1479); direct.cpp:1547, 1551 | 4 × piece dwords | 3 header reads + 1 body read per piece | not cached before the filter's copy |
| LOAD_CONTEXT_REG_INDEX table | state_stack.cpp:118-122 | cnt × 4 or cnt × 8, cnt ≤ 4096 | 1 per live unconditional packet, GFX ring, main IB only | not cached; no other backend pass reads it by default |
| LOAD_CONTEXT_REG table | state_stack.cpp:136-137 | cnt × 4 per (offset, count) pair, cnt ≤ 4096 | same | same |
| LOAD_SH_REG / LOAD_SH_REG_INDEX tables | cu_tables.cpp:60-63, 76-77 | cnt × 4 or × 8 | 0 by default (cu_mask all ones) | — |
| LOAD_*_REG_INDEX pair list | reg_catch.cpp:93-102 | 8 × count | 0 by default (`BC5_REG_CATCH` off) | — |
| DMA_DATA source | direct.cpp:459 | the packet's byte count (4096 … 16 MiB cap) | 1 memcpy per passing memory-source DMA_DATA of a "dcb" and its pieces | copied into the snapshot ring; the packet is re-pointed at the copy |
| chain segments (flatten) | ib_chain.hpp:213-229, 235, 247 | 4 × segment dwords, scanned then copied | compute-ring chain jobs | the flat copy replaces `ib` for the rest of the call |
| caller-invoked: tables and nested IBs through `full_state::Tracker::Reader` | full_state.cpp:190-195, 204-211, 237-243 | n × 4 / n × 8 per table, whole nested IBs | per caller call (row 34) | not shared with the backend's own reads |
| caller-invoked: `compute_ring_refusal` targets | policy.cpp:261-263 | whole targets (headers) | per acb, caller:6599, 6618 | not shared |

Memory-operand lookups (facts): the backend keeps no lookup of its own inside `submit`; every check is a call of
`opt.mapped`. With short lists on it goes through the backend's recording lambda (direct.cpp:1307-1311), then the
caller's lambda (caller:14896-14900), then `covered_sorted` (caller:5933-5945): `std::upper_bound` over the
`MappingIndex` snapshot, whose iterator arithmetic does a second `upper_bound` over the chunk starts at each step
(mapping_index.hpp:81-84, 101, 109-112). No sorted copy is made per submission (the snapshot is a shared_ptr,
caller:14820). Calls per buffer: one per operand in the filter (policy.cpp:578-579), one per INDIRECT_BUFFER target in
`targets_of` (ib_chain.hpp:97), one per LOAD_CONTEXT_REG(_INDEX) table in the state-stack pass (state_stack.cpp:117,
135; this one uses `opt.mapped` directly, not the recording lambda). The same address is therefore looked up twice for
a context load table and twice for an IB target.

## 4. What could merge into a single walk (judgement, not fact)

Everything in this section is my reading, not something the code states.

- `executed_offsets_of` (row 3) into `policy::filter` (row 2). The filter already knows, per packet, whether it wrote
  a NOP. Output bytes unchanged. Blocks: `filter` is a public function used by the caller and tests with a fixed
  signature; the offsets would need an optional out-parameter. Same for rows 15+16 per piece.
- `ds439::points` (row 8) and `indirect_check::any_checked` (row 10) into one header scan of `main_buf`, or into the
  filter's loop as flags ("has an unsynced DMA_DATA before a dispatch/label", "has a checked indirect packet"). Blocks:
  both run after the state-stack pass, which can insert SET_CONTEXT_REG packets (not DMA, dispatch or label packets,
  so the answers would not change, but the insertion offsets of row 8 would shift after a pop). The offsets must be
  taken on the final layout or remapped.
- `has_draw_or_dispatch` (row 20) as a flag from the filter. Blocks: it is evaluated on the final image (after the
  re-point pass may NOP an IB packet and after the filter dropped packets); the filter's own verdicts give the same
  answer for the main IB, but pieces would need their flags carried too.
- `collect` / `targets_of` (row 13) reads the unfiltered source after the filter has already visited every
  INDIRECT_BUFFER packet (and called `mapped` on its target, row 2a). The filter could hand back the targets it
  accepted. Blocks: `collect` deliberately uses the source (a target the filter dropped is still collected, then its
  packet is NOP-ed in row 17 only if not found), so the piece list could differ when the filter drops an IB packet for
  another reason; the output bytes would differ only in an unreferenced piece being laid out or not. Needs a test
  before any change.
- Copy 2 (`main_buf` → `image`, row 14). The filter could write straight into `image` at its final offset, as it does
  for pieces (row 15). Blocks: the main IB can grow (state-stack pop, DMA waits, CP check, shadow labels), each today a
  new vector, and the piece offsets depend on its final size; the prologue size is known up front, the growth is not.
  A two-step layout (main IB last, or pieces first) changes the image layout and therefore the output bytes; keeping
  the layout needs the final size before the copy, which is what the vector gives.
- The `touched` list (row 2b) is built for every buffer and used only when the buffer has no draw. The caller already
  knows "heavy" (caller:14634-14645). Blocks: the backend decides on the filtered image, the caller on the raw IB; a
  flag in the options would be an ABI change of `FilterOptions` ("this struct's layout is the host's ABI",
  policy.hpp:110).
- Table reads: a context load table is read by the caller's `full_state` tracker (caller:10627), by `hint_targets`
  (caller:5789), by the caller's second state-stack tracker in `dc439_track` (caller:15792, when a compressed surface
  is registered) and by the backend's state-stack pass (state_stack.cpp:118). One read could feed all. Blocks: they run
  at different times (the title can rewrite a table between them; the backend's read is the one closest to the
  submit), under different locks, and on different inputs (the backend's uses the filtered values for SET packets).
- The backend's state-stack pass and the caller's `dc439_track` are the same class applied twice to the same job. The
  backend's tracker context is not exposed. Blocks: `dc439_track` runs on the unfiltered buffer before the submit and
  needs the context at the job's start for its draw walk; exposing `impl_->tracker.context()` would give the context
  after the job only.
- `fopt = opt` and `nested_opt = fopt` per piece (row 0) copy three vectors and a std::function each time. A reference
  plus the two changed fields would do. Blocks: nothing I can see beyond the code churn; no output byte depends on it.
- The fast path of the filter turns off for the whole buffer when `drop_offsets` is non-empty (policy.cpp:469). A
  sorted drop list with a cursor would keep the fast path and replace the per-packet `std::find`. Blocks: the comment
  allows an unsorted list ("Sorted or not", policy.hpp:146); the caller appends in walk order but remaps offsets
  afterwards (caller:15408-15410, 12803), so order would have to be re-established.

## 5. What I could not determine

- Which backend revision the deployed shared archive holds; this trace is of the working tree
  (`Downloads/bc5/bc5/backend`), and the caller copy is the scratch tree, which may be newer than the shared builds.
- Whether the caller's `main_buf` → `executed_offsets` consumers need the offsets for every job (not traced; the other
  agent covers the caller).
- Real per-buffer numbers: dwords per dcb, pieces per job, how many DMA_DATA sources pass the 4096-byte snapshot
  threshold, how often a pop or a DMA wait forces the extra copies. No run was made; nothing here is measured.
- Whether `main_out.insert` of the 7 DMA-idle dwords (direct.cpp:1455) reallocates in practice (depends on the kept
  vector's capacity after earlier move-assignments).
- `backend/src/reimpl/*.cpp` (the re-created Agc libraries), `backend/tests/*` and `backend/experiments/*` were not
  read: UNVERIFIED that none of them walks a submitted buffer on the submit path (they are not called from
  `direct.cpp`; CMakeLists.txt:46-49 only adds the reimpl sources to the archive).
- Kernel side of `amdgpu_cs_submit` (what the kernel copies or validates per IB and per BO) is outside this trace.
- Caller gates read only where quoted above; `dw412::dc_on()` (caller:13437), `fl_crumbs_on()` and the catcher gate
  were not followed to their defaults: UNVERIFIED.
- direct.cpp:143 says `BC5_DIRECT_IB_MAX_DW` lowers the cut limit, but no `getenv` for it exists in the backend; whether
  that is intended (exp 0448's "each reader was always handed unset") is not stated in the file.
