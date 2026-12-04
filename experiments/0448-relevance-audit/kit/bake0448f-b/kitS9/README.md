# kitS9: kitS8 with the submit gate pinned, a catcher of a long kernel submit, and the exit drain after bc5-ring's passes (exp 0450)

Made by `../mkfrs9.py` from kitS8 (chain `320d66e0`, pins `6ddee4d3`). The new unit comes from `../mkr450i.py`
(`0f294bee -> fbed7a8f`). Three changes, each with its own word, on unless "0":

| Tag | Word | Builds | What |
|---|---|---|---|
| gp450 | `BC5_0448_GATE_PINNED` | normal and lean | F951's gate page is a sealed memfd page imported as a dma-buf (`import_memfd` + `map_shared`), not a userptr BO |
| cw450 | `BC5_0448_CS_WCHAN` | normal only (compiled out of lean) | catcher: a thread inside the kernel submit for over 500 ms has its `wchan` journaled every 100 ms |
| ex448h | `BC5_0448_EXIT_QUEUED_DRAIN` | normal and lean | the exit drain's job loop ends only after two bc5-ring passes since the last live job |

Everything else is kitS8's (`BC5_0450_WRITER_FIRST` as in kitS6, wf450c as in kitS8).

## Why

### A: record 20261204-171618 (kitS8, first title, normal run 2)

- Only `comp_1.1.0` timed out (reset succeeded). The head acb stood at its last wait, unmet, and was met after the reset.
- The game thread spent 10,204.7 ms inside ONE kernel CS call, until the ring reset. Nothing was on the GFX ring.
- The same shape as kitS7's 153421; both at the memory wall (MemAvailable 554 MiB, GTT 13,013 of 13,312 MiB).
- The record's `layout-mappings.txt` has one non-shared mapping: the gate page `g_sg448_gate` (4 KiB of the
  emulator's `.bss`, `map_userptr`, new with F951's gate in kitRy). Every submit lists it, so every job's fence lands
  on it. Before the gate a run had no userptr BO at all (F55).

The suspected cycle. The kernel behaviour comes from reading mainline `amdgpu_hmm.c` and `mm/mmu_notifier.c`;
TODO(verify) against the box's kernel:

1. Reclaim or compaction at the memory wall invalidates the gate page.
2. The userptr notifier (`amdgpu_hmm_invalidate_gfx`) waits with no bound for every fence on the BO, including the
   acb.
3. The acb waits on a label that the dcb in the game thread's next CS writes.
4. That CS sleeps in `mmu_interval_read_begin` until the invalidation ends.

Only the ring's 10-s timeout breaks the cycle. The other candidate with the same signature is TTM eviction during the
CS. B separates the two.

**What was read in the box's kernel source.** The box runs 7.3.5-ogc3.1 (num_kcq=11). The source is tag
`v7.3.5-ogc3` of OpenGamingCollective/linux:

- `drivers/dma-buf/udmabuf.c`:
  - `udmabuf_create` pins the memfd's folios with `memfd_pin_folios` and keeps them pinned until `release_udmabuf`;
  - it needs `F_SEAL_SHRINK` and refuses `F_SEAL_WRITE`;
  - its dma-buf ops have no `pin`, `attach` or `move_notify`: a static exporter.
- `drivers/gpu/drm/amd/amdgpu/amdgpu_dma_buf.c`: the import (`amdgpu_dma_buf_create_obj`) makes a `ttm_bo_type_sg` BO,
  GTT domain, attached with `dma_buf_dynamic_attach`.
- `drivers/gpu/drm/amd/amdgpu/amdgpu_gem.c`, `amdgpu_hmm.c`: `amdgpu_hmm_register` (the MMU notifier) is called only
  from `amdgpu_gem_userptr_ioctl`. An imported dma-buf BO has none.

So the gate page as an import has no MMU notifier, and its pages cannot be reclaimed or migrated while the udmabuf
lives. The direct memory already goes this way (ADR 0006, F40), so the gate takes no new kernel path.

TODO(verify):
- whether `memfd_pin_folios` pins with `FOLL_LONGTERM` (mm/memfd.c, mm/gup.c);
- that the dma-buf core never calls the importer's `move_notify` for a static exporter;
- the OGC patch list against these files.

**Gate semantics stay byte-identical.** The GPU still reads the same 4 KiB page at the same CPU virtual address
(`map_shared` maps the import at the mapping's own address). The same R/W/X VA flags as `map_userptr` apply. The
packets that read and write the gate are unchanged; only the pointer `g_sg448_gate` now points at the memfd mapping.

If any step fails, the run falls back to the old path, a userptr of the `.bss` array, and the line says which path is
in use:
- `memfd_create`, `ftruncate`, the seal, `mmap`, `import_memfd` or `map_shared`;
- after a failed map, the import is freed (`free_shared`).

### B: the catcher

- Every kernel submit of the unit is wrapped:
  - the su436 path, after `let_go`;
  - the plain path;
  - the EFAULT retry.
- A watcher thread (`bc5-cs-wchan`, started at the first submit) checks the 64 slots every 100 ms.
- For a thread in for over 500 ms it reads `/proc/self/task/<tid>/wchan` and `comm`, and journals:

```
cw450 (exp 0450): thread <tid> (<comm>) inside the kernel submit for <ms> ms: wchan <symbol> (<n> lines so far)
```

The first 2000 lines are written, then every 256th. A wchan in `mmu_interval_read_begin` or the notifier is the
notifier cycle. One in `ttm_*`, `dma_resv_wait_timeout` or `amdgpu_bo_validate` is eviction.

### C: s8a2n (kitS8, second title, normal run 2): F950's remainder

- At the 240-s stop `comp_1.1.0` timed out (thread bc5-ring).
- The trace: the last emulator compute job was queued by bc5-ring 8 ms after the last dcb.
- That was after `pl439_exit_drain` had already found no live job ("every job completed after 0.006 s", EXIT_QUEUED
  1). So the ex448c teardown never looked at it, and it waited on a label the title's next dcb would write.

**The change.** When the table has no live job, the drain now continues until bc5-ring (`g_wf450_pass`) has finished
two full passes since the last live job was seen. A queued acb that bc5-ring sends in the pass in progress is then in
pl439's table before the drain ends. The teardown releases its head as the OS would end the queue.

This is not a time bound. The drain ends:
- at once if bc5-ring never ran (pass count 0) or the word is "0";
- otherwise when the passes come;
- or, if bc5-ring stops passing, after the kernel's lockup bound (the bound ex448b already uses for a stuck submit).

The normal build adds one line at the exit:

```
[bc5] exp 0450 (tag ex448h): exit: BC5_0448_EXIT_QUEUED_DRAIN=1; <n> bc5-ring pass(es) since the drain began[; no pass within the lockup bound (a stuck bc5-ring)]
```

## Laptop check

A stand-in test cuts the generated gate block, the `csw450` namespace and `pl439_exit_drain` from the unit and adds
stub surroundings. It was built with VS clang++ (`-std=c++20 -Wall -Wextra -Wshadow -Werror`), normal and
`-DBC5_LEAN`. Both pass, 8 rounds of every case.

- **A:**
  - the pinned page is taken (gate pointer, shared VA, no userptr);
  - a failed import falls back to the `.bss` userptr;
  - a failed map frees the import, then falls back;
  - word "0" takes the userptr path.
- **B:**
  - a 100-ms submit writes no line;
  - a 750-ms submit writes 1 to 3 lines with tid, comm and wchan (normal);
  - lean writes none.
- **C** (one process per case, since the drain runs once):
  - the frozen acb is sent after the last live job is done, and the drain waits for it;
  - word "0" ends at the first empty table;
  - with no bc5-ring the drain does not wait;
  - with a stopped bc5-ring it ends after the lockup bound.
  - The same test with the word off misses an acb sent 30 ms late; with it on, that acb is caught.

Word check: `python3 -I ../check/kitwords.py frs9chain.sh ../mkr450i.py` must say "0 missing". Every word the
converter makes the unit read has to be in the chain's `EXTRA_GAINED`, or `boxf4448.sh`'s word check stops B1. The
first B1 of kitS9 stopped there ("normal gained BC5_0448_CS_WCHAN, which is not bake 2's", 12-04, chain `8556e9ff`);
the top fixed it on the box, and `mkfrs9.py` now makes the same chain.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frs9-kit`)

Run kitS8's step 0 into this kit's `new/`. It ends with `mkr450h.py`, at unit `0f294bee`. Then:

```
python3 -I ../mkr450i.py new/bc5LleAgc.cpp /tmp/unit-s11.cpp && mv /tmp/unit-s11.cpp new/bc5LleAgc.cpp   # 0f294bee -> fbed7a8f
```

Then B1 with `--unit=x448frs9` and `F4448_BUILD_ONLY=1`, into `d/priv448frs9`. The unit's pin is
`ef4ade1e=fbed7a8f`.

| File | md5 |
|---|---|
| `../mkr450i.py` | `384c2b0f` |
| `../mkfrs9.py` | `1644d033` |
| `frs9chain.sh` | `3ade9fa3` (UX `fbed7a8f`; EXTRA_GAINED + the three new words) |
| `pins0448frs9.inc` | `202a5ba5` (PARTS + gp450 + cw450 + ex448h; TREE_PINS unit `ef4ade1e=fbed7a8f`) |
| `swap0448frs9.sh` / `undo0448frs9.sh` | `0cb5b846` / `92b8c251` (kitS8's, names frs9) |
| `be-changed/`, `be-new/` | kitS8's |

## Test (the top's acceptance)

Each title stops at its first failure.

1. **First title:** lean x4 and normal x2. 171618's class needs the memory wall, so these runs must reach it (F941's
   stalls at 90-120 s). In every normal run, read the `sg448` line (it must say "a pinned memfd page") and any `cw450`
   line.
2. **Second title:** normal x6 (240-s stop; tracepoints as in kitS6), then lean x2. No GPU line at the stop, and an
   `ex448h` line in each normal run.
3. **Third title:** normal, then lean.

F941's stalls are expected on the first title's lean runs and are not this kit's failure; a ring timeout is.
