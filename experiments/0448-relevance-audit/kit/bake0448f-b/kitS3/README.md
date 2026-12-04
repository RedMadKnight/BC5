# Bake 0448f kitS3: event flags decided at Set (ef448), the semaphore queue head (sm448), a flexible-release catcher (fr448), and exp 0450's ring order (rd450), bound counter (gu450) and grid copy (ac450), on kitS2

This kit is on the kitRy swap (2026-12-04 02:28:33): tree diff `a9a71ee4`, unit `ef4ade1e`, export direct.cpp
`e8fd65d8`, normal `ef4146f7`, lean `550a061e`, archive `4e8e671f`.

It is kitS2 (F3', `BC5_0448_XQ_PRESET`) plus three changes from the related-projects survey of 2026-12-04 (the session
notes, `survey-20261204-gpu-syslib.md`, rows 1, 3 and 4, and `survey-20261204-parts/`). Every source used is GPL-2.0,
like BC5's host; none is a firmware-disassembly row. kitS2's result is not in yet; if kitS2 fails, kitS3 is rebuilt on
the fix.

## Survey row 1 (ef448): an event flag's Set decides each waiter at set time. Ported, on by default.

**BC5 before** (`src/kernel/eventFlag.cpp` `422b0857`, KytyPlus f266548, no BC5 patch): Set ORs the bits in and wakes
every waiter, and each waiter re-tests the bits when its thread runs. So:
- a Set followed by a Clear before the waiter's thread runs loses the wake;
- two waiters with a clear mode can both see the bits, or the later one can take them first.

**The model** (KytyPS5 `727ccd1c`, 2026-11-21, `src/kernel/eventFlag.cpp:81-215`; shadPS4, AnyPS5 and RPCSX agree):
- a waiter that must wait is queued (FIFO, or by thread priority with attr 0x02);
- Set walks the queue in order, releases each waiter whose condition holds, records the pattern at its release as its
  result, and applies its clear mode before the next waiter is tested;
- the woken thread only returns what Set decided.

**The change** (`422b0857` -> `3399e000`, by `../mkef448.py`, `1ab62fae`): the queue, the waiter record and the release
loop are KytyPS5's, adapted to this file's class (its statuses, single-waiter slot, cancel and delete stay). Not taken:
KytyPS5's tick rounding of timeouts (a separate change in the same commit), and AnyPS5's `64fede0a1d` (a released single
waiter stops counting before its thread returns).

| Word | Default | What |
|---|---|---|
| `BC5_0448_EVF_SETTIME` | on (`=0` off), lean too | Set decides queued waiters (`=0`: KytyPlus' re-test) |

Laptop check: the converted file compiled whole with clang++ `-std=c++20 -Wall -Wextra -Wshadow -Werror` against stub
headers, then run with real threads:

| Case | On | `=0` |
|---|---|---|
| Set(1) then Clear(0) while a waiter for bit 1 sleeps | released, result 1 | **times out: the wake is lost** |
| two OR waiters with CLEAR_PAT, one Set | the first queued passes, the second times out | **the second passes, the first times out** |
| priority flag, waiters 700 then 500, one Set with CLEAR_ALL | 500 passes | 500 passes |
| cancel / delete / single-waiter EPERM / AND over two Sets | ECANCELED with count 1 / EACCES / EPERM / released at the second Set with pattern 7 | the same |

This is the strongest candidate for the first title's rare assertion: a lost wake fits "the handle list was empty".

## Survey row 3 (sm448): the semaphore wakes in queue order. Ported, on by default.

**Console behaviour** (measured on a PS5, firmware 13.590.001, attr 1, 2 and 0; AnyPS5
`core/libs/prx/libkernel/Semaphore/src/Semaphore.cpp:84-89`, `docs/dev/debt/changes/fix-libkernel-sema-queue-head.md`,
commit `c5758e7dff`):
- a signal serves queued waiters in order and stops at the first one that needs more tokens than are left;
- later, smaller waiters keep waiting;
- a new wait or a poll still takes tokens that are there;
- a head that times out does not hand its tokens on.

**BC5 before:** `KernelSemaPrivate::WakeWaiters` walked every waiter and served any that fitted. So a later small waiter
overtook a larger head. That is a wake-order difference with a timing-dependent result, the shape of the first title's
rare "Access to Invalid Handle" assertion (kitRz, about 2 in 16 runs).

**The change** (`src/kernel/semaphore.cpp`, kitRz's `2c116089` -> `032ead45`, by `../mksm448.py`, `232cf5f4`): the walk
breaks at the first waiter that does not fit. The new-wait and timeout paths were already as on the console.

| Word | Default | What |
|---|---|---|
| `BC5_0448_SEMA_HEAD` | on (`=0` off), lean too | the walk stops at the head (`=0`: KytyPlus' walk) |

Laptop check (the patched function compiled with clang++ `-Wall -Wextra -Wshadow -Werror`): waiters needing 3, 1 and 1
with 2 tokens. With the word on, none is served; after one more signal the head takes all 3. With `=0`, the two small
ones are served at once and the head is still waiting after the next signal.

Not ported: AnyPS5 queues attr 0 in arrival order, BC5 by priority. The survey marks cross-priority wake order as not
measured.

## Survey row 4 (fr448): sceKernelReleaseFlexibleMemory. A catcher in this kit.

**Console behaviour** (measured, firmware 13.60, in a payload process): the range stays mapped, with its protection and
contents, and only the budget is returned. BC5 calls `KernelMunmap`, which also unmaps the GPU VA: a VA change the
console never makes, and the trigger of the kernel-hold class (F948).

**Why not ported yet:**
- **The port needs a design in memory.cpp.** BC5's flexible backing is a pool of exactly the budget's size (`FlexibleMemory::m_free`).
  - If the budget is returned and the backing kept, the next flexible map finds no backing and fails, at the memory wall
    of the second and third titles.
  - If both are kept, the budget is short, and the title may fail its next allocation.
  - The faithful form keeps the pages until a later map needs backing, then really unmaps the released ranges. That is a
    memory.cpp change (one more tree file).
  - It must also handle a later MAP_FIXED or munmap over a released range. Exp 0405 (r3, row M4) put it at "later" for
    the same reason.
- **It is not known that our titles call it.** It was an import of the original driver module (exp 0010). BC5's own
  re-creation replaced that module (F916).

**So this kit only counts the calls** (unit `de40ed83`, by `../mkr448s3.py`, `2768d29d`). If they are many, or
GPU-mapped, the port comes next.

| Word | Default | What |
|---|---|---|
| `BC5_0448_FLEX_LOG=1` | off, normal only | one stderr line at the first call; a journal line per call for the first 64, then every 1024th: range, size, whether GPU-mapped, total |

## Exp 0450's restore plan, items 2 to 4 (rd450, gu450, ac450; unit `de40ed83` -> `8cad4968` by `../mkr450.py`, `89943ecc`)

The lost-fixes audit (`experiments/0450-lost-fixes-audit/RESTORE-PLAN.md`) found the ring order and the held tail
removed on 11-15 as "dead on one ring", one day before way 2 put the acbs back on compute rings.

**Item 2, the ring order (rd450), restored, on by default** (ledger L06; F385/F386: 7 × 600 s clean with it against
11 of 11 hangs without it):
- **What it does.** A GFX-ring job that dispatches starts after the last job of every compute ring. This is a kernel CS
  dependency with no CPU wait, as in exp 0129.
  - "Dispatches" means a dcb with DISPATCH_DIRECT or DISPATCH_INDIRECT, or with an INDIRECT_BUFFER, which may hold one.
    An acb kept on the GFX ring counts too. This is F386's dcb form.
  - It goes through `Device::add_next_submit_dependency`, with each ring's last seq at the time the job is decided.
- **How many rings.** All compute-ring indices the backend addresses are covered: `kComputeRings`, 8 in kitRy's
  direct.hpp on the pinned layout. If the backend comes to address all ten of the module's rings, the loop follows the
  constant, and the backend refuses any index above it.
- **The backend.** It keeps 16 such dependencies per submit instead of 8 (`../mkbe450.py`, `b3b44f97`: direct.cpp
  `e8fd65d8` -> `8b628407`, direct.hpp `296772c3` -> `cac54b95`). F4 and the ring order together could pass 8.
- **The guard** (required by the plan): no dependency on a compute ring that holds a job with a kept GPU wait on a label
  this GFX job writes.
  - "Holds" means in flight (ho430's job table) or still inside its own submit (a registry kept from before the kernel
    call until the submit returns).
  - That job cannot finish before this one runs, so the kernel and the GPU would wait on each other: F946's stand-off.
  - It is ho430's cycle rule (F2), and broader than the plan's "`== 0` released to 0": any value.
  - Not covered: a wait on a label that a *later* GFX job writes. cy448's cycle release stays the backstop, and its
    firing with this on is a defect of this item.
- **Normal only:** a 10-s line (jobs ordered, dependencies, draw-only left free, rings skipped), the first 64 skips
  journaled, and a slot-trace event per skip.

| Word | Default | What |
|---|---|---|
| `BC5_0450_RING_DEPS` | `dcb`, lean too | `all`: every GFX-ring job; `0`: off (kitS2's rings side by side) |

**Item 3, the held tail measured (gu450), on, normal only** (ledger L08):
- **What it counts.** Every time bound of the wait layer that ends a wait is counted where it fires: nb448's letters
  w c s e l f p i, where c is the cycle break that lets a buffer go without its wait. The label is recorded for the
  label waits.
- **Where it goes.** A journal line every 10 s, also when nothing fired, with the most frequent labels.
- **Decision rule** (plan item 3):
  - 0 bounds in the second title's runs: L08 becomes RETIRED;
  - otherwise the held tail comes back as `BC5_0450_HOLD_TAIL` in the next kit.

| Word | Default | What |
|---|---|---|
| `BC5_0450_GIVEUP_COUNT` | on (`=0` off), normal only | the 10-s `gu450` line |

**Item 4, the grid copy (ac450), off, normal only** (the junk-read class, F403's line, L01/L17):
- **The copy.** Before each kept compute-form DISPATCH_INDIRECT (4 dwords: the address), three COPY_DATAs copy the
  grid's dwords into a record in the code area, and a WRITE_DATA then sets the record's tag.
  - Copy fields: SRC_SEL 2, memory through TC L2; DST_SEL 5, memory; WR_CONFIRM. These are the unit's own probe and
    soft-CP fields, and Mesa `sid.h`.
  - The records sit at +7.5 MiB: 16384 records of 32 bytes. dc439 uses +7 MiB, and exp 0137/0141 use the start and
    +4 MiB.
  - On a compute ring, the buffer goes through exp 0038's mec rebuild, which already moves the offsets and grows the
    COND_EXEC counts. The dispatch stays in its compute form there.
- **What the host checks.** It compares what the CP read with the grid at submit.
  - A different grid or one over the walk's limit is journaled: the first 64, and every junk one.
  - A 10-s line gives the counts.
  - A fault record lists the open records first, so the hung job's grid is among them.
- **What it answers.** The table catcher (exp 0401) could not say whether the GPU read the old values or the new ones.
  This copy can. GPU_CHECK_PRODUCT is not brought back.
- **TODO(verify):** the CP fetches the indirect grid through L2, as the copy does.

| Word | Default | What |
|---|---|---|
| `BC5_0450_ARGS_COPY=1` | off, normal only | the grid copy and its `ac450` lines |

Laptop check: the three new parts were cut from the generated unit and compiled with stub surroundings, clang++
`-std=c++20 -Wall -Wextra -Wshadow -Werror`, normal and `-DBC5_LEAN`. They were then run:
- **rd450:** a dispatching dcb gets rings 0 and 3 but not ring 2. Ring 2's in-flight job waits on the label the dcb
  releases. Any label it does not release gets all three rings.
  - A draw-only dcb gets none, and an acb on the GFX ring gets all three.
  - A compute job still inside its submit that waits on the written label takes its ring out, until its submit
    returns.
  - `=0` adds none.
- **gu450:** the bounds and the cycle break are counted by letter and label, with a line also for an empty 10 s.
- **ac450:** a stand-in CP ran the inserted packets. The host saw 1 grid as at submit, 1 written after submit, and 1
  junk grid (`0x7f800000`). A rebuild attempt reuses its record, and an unrun record shows as "not reached" at the dump.

## Survey row 2: the label store history. Next, in kitS4. (Row 4 is in kitS3, below.)

**Row 2, the label store history** (AnyPS5 `LabelHistory.cpp:137-159`, `LabelTakes.hpp`, `7df4ce4007`), as one more
"met at submit" case in wd438.
- The rule: a wait is met at submission when a job that stores the wanted value finished after this buffer was accepted
  (the title's submit call) and before it is sent (bc5-ring takes the slice).
- The take rule keeps one store from releasing several queued waits.
- It needs:
  - an accept stamp per guest buffer at the title's submit;
  - a record of completed stores per label word, at job completion, from `g_plw` entries as `job_done` retires them;
  - the decision in `ho430::at_wait`'s path.
- Not a console measurement: it bets that the console's CP was already at the wait when the store landed. The slot
  trace shows each use (a new event kind), so a wrong pass is visible.

## Survey row 4: the flexible-release port (tag fk450, exp 0450; the early kernel-hold class L09)

kitS2's second-title fault 20261204-111727 (12.6 s, no keys) reads as L09: the writer acb stood with every wait met,
right after about 540 new GPU mappings, and dcb #840 waited on its slot. The console keeps a released flexible range
mapped and returns only its budget (AnyPS5 `Export.cpp:486-492`, `209d252b81`, measured on firmware 13.60). BC5
unmapped it, for the CPU and the GPU: a page-table update with the title's jobs in flight, the shape of L09.

- **Release** (`mkr450b.py`, the unit `8cad4968 -> dace7578`): ReleaseFlexibleMemory calls memory.cpp's
  `Bc5FlexRelease0450`. A range wholly inside flexible blocks goes on a released list and stays mapped (pages,
  protection, GPU VA). Anything else is unmapped as before.
- **Budget** (`mkmem450.py`, memory.cpp `f1f0a72e -> fa5f2a1a`): FlexibleMemory's available size counts allocated minus
  released (the Map checks and `sceKernelAvailableFlexibleMemorySize`). The backing is a pool of exactly the budget's
  size, so released ranges still hold theirs.
- **Reclaim:** a flexible map that the budget allows but the free backing does not first unmaps the oldest released
  ranges for real (the full `KernelMunmap` path, with their GPU VA) until the backing is there. The budget check before
  it guarantees that is enough.
- **Unmap:** every FlexibleMemory unmap (the guest's munmap, a MAP_FIXED over the range, the replace path) takes its
  overlap off the list first, so nothing is counted twice.
- With `BC5_0450_FLEX_KEEP=0` nothing is released and every path is as before.

| Word | Default | What |
|---|---|---|
| `BC5_0450_FLEX_KEEP=0` | on, lean too | a released flexible range is unmapped again (the old behaviour) |

Laptop check: the five FlexibleMemory members were cut from the generated memory.cpp and compiled with stub
surroundings (clang++ `-std=c++20 -Wall -Wextra -Werror`), then run on both maps (vector and A1P): a release across two
blocks returns the budget and keeps the backing, a second release counts once, a range over a hole or nothing is
refused, an unmap and a forget take their overlap off in release order (a hole in the middle splits a range).
`Bc5FlexRelease0450` and the reclaim loop were not compiled on the laptop (they need the tree): the box build is their
check.

Not in kitS3: kitS1's `BC5_0448_VA_HOLD`. Its run 102516 was read as the F935 out-of-memory shape, possibly from the
held unmaps' memory, but no kernel OOM line proves it. Its side effects are not understood, so it stays out.

## The first kitS3 build hung every title early: rd450's guard missed the submit gate (mkr450c.py, the unit `dace7578 -> d6b70e5b`)

The first build (normal `aecf016f`, lean `b3ca247a`) hung every title within seconds (second title 11.3 s, first 11.4 s,
third 3.3 s; records 20261204-1151*, -1153*, -1155*). The third title played 130 s with `BC5_0450_RING_DEPS=0`.
- **The record (second title, 11:51:38):** a dcb stood on a +0x038 slot written by a compute job with no GPU wait in
  the title's packets. Wait-free jobs on two compute rings never ran.
- **The gap:** the guard read the title's packets only. A compute job of an open submit call also carries the submit
  gate's GPU wait (sg448, F951), a WAIT_REG_MEM64 on its gate word in the job's prologue. The CPU opens the gate when
  the game thread's call returns or reaches a CPU wait. A GFX job could get a kernel dependency on such a job, and a CPU
  wait of that call on the GFX job (or on anything behind it) closed the cycle. This is the reading of one record, not a
  proof.
- **The second rule:** rd450 records, for each compute-ring job, the gate word and ticket of its prologue. A GFX-ring job
  gets no dependency on a compute ring that holds a job whose gate is not yet open; an entry leaves when its word reaches
  its ticket. Same word; normal: a journal line for the first 64 such skips, the count in the 10-s line.
- **Laptop check:** the stand-in of the first fold plus a gate test (a dependency refused while the gate word is under
  the ticket, given once it reaches it; a prologue on another address and a GFX job's own gate not recorded), normal and
  `-DBC5_LEAN`, clang++ `-std=c++20 -Wall -Wextra -Wshadow -Werror`.
- **FLEX_KEEP and the third title's exit hang:** the third title made no ReleaseFlexibleMemory call (0 fk450 lines), so
  with nothing released `BC5_0450_FLEX_KEEP` changes no path in that run. The exit hang of the `RING_DEPS=0` run is not
  FLEX_KEEP's; it is the open exit class (F950) until a record says otherwise.

## Test (each title stops at its first failure)

| Title | Words | Bar |
|---|---|---|
| First, normal, to 240 s (the point of this kit) | `BC5_0448_TITLE_ASSERT=1 BC5_0448_WAIT_TRACE=170,205 BC5_0448_FLEX_LOG=1` | no "Access to Invalid Handle" assertion in 16 runs (it was about 2 in 16). If it comes, the catchers name the object. |
| Second, normal (exp 0450's test 1: 8 runs) | `SLOT_TRACE=1` + `ZW_RANGE`, `FLEX_LOG=1`, `BC5_0450_ARGS_COPY=1` | no F946, no early kernel hold (L09, kitS2's 111727) and no junk read in 8 runs; the `rd450` and `gu450` lines read (skips, cy448 releases, bounds fired); the `fr448` lines say whether the title releases flexible memory at all |
| Third, lean; then normal once with `FLEX_LOG=1` | defaults | no change |

A/B: `BC5_0448_EVF_SETTIME=0` and `BC5_0448_SEMA_HEAD=0` bring kitS2's event flags and semaphore back. Only after a
clean second-title series, one word at a time: `BC5_0448_XQ_PRESET=0`, then `BC5_0450_RING_DEPS=0` (exp 0450's test
3).

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frs3-kit`)

```
cp ~/src/KytyPlus/src/libs/bc5LleAgc.cpp /tmp/unit-ry.cpp                           # ef4ade1e (the tree's own)
python3 -I ../mkr448s0.py /tmp/unit-ry.cpp /tmp/unit-s0.cpp                          # 15924f6a
python3 -I ../mkr448s2.py /tmp/unit-s0.cpp /tmp/unit-s2.cpp                          # b23fb4cc
python3 -I ../mkr448s3.py /tmp/unit-s2.cpp /tmp/unit-s3.cpp                          # de40ed83
python3 -I ../mkr450.py /tmp/unit-s3.cpp /tmp/unit-s4.cpp                            # 8cad4968
python3 -I ../mkr450b.py /tmp/unit-s4.cpp /tmp/unit-s5.cpp                           # dace7578
python3 -I ../mkr450c.py /tmp/unit-s5.cpp new/bc5LleAgc.cpp                          # d6b70e5b
python3 -I ../mkmem450.py ~/src/KytyPlus/src/kernel/memory.cpp new/memory.cpp          # f1f0a72e -> fa5f2a1a
cp ~/src/KytyPlus/src/libs/libAmpr.cpp new/libAmpr.cpp                               # 23d160b2 (the tree's own)
python3 -I ../mktree448z.py ~/src/KytyPlus new                                       # kitRz's four files
python3 -I ../mksm448.py new/semaphore.cpp /tmp/sema-s3.cpp && mv /tmp/sema-s3.cpp new/semaphore.cpp   # 032ead45
python3 -I ../mkef448.py ~/src/KytyPlus/src/kernel/eventFlag.cpp new/eventFlag.cpp       # 422b0857 -> 3399e000
```

B1 with `--unit=x448frs3` and `F4448_BUILD_ONLY=1`. The chain checks the unit (`d6b70e5b`) and six tree files by md5
(kitRz's four with semaphore.cpp now `032ead45`, eventFlag.cpp `3399e000`, memory.cpp `fa5f2a1a`); it copies 30 tree files, and
the backend's direct.cpp `8b628407` and direct.hpp `cac54b95` from `be-changed/`. Fill in `NEW_N`, `NEW_L`, `NEW_A` and
`NEW_T` from the swap's check. The swap changes seven tree files (memory.cpp now among them) and, through `BE_CHANGED`, the export's direct.cpp and
direct.hpp.

## The kit (made by `../mkfrs3.py`, `c98172ac`, from kitS2's files; then `../mkfrs3b.py`, `e8f6eab9`, for exp 0450's items; then `../mkfrs3c.py` for fk450; then the unit md5 and headers by hand for mkr450c.py)

| File | md5 |
|---|---|
| `frs3chain.sh` | `a3f1a605` (UX `d6b70e5b`; memory.cpp `fa5f2a1a`, semaphore.cpp `032ead45`, eventFlag.cpp `3399e000`; 30 tree files; BC direct.cpp `e8fd65d8=8b628407`, direct.hpp `296772c3=cac54b95`; EXTRA_GAINED adds `BC5_0450_FLEX_KEEP BC5_0450_RING_DEPS BC5_0450_GIVEUP_COUNT BC5_0450_ARGS_COPY BC5_0448_EVF_SETTIME BC5_0448_SEMA_HEAD BC5_0448_FLEX_LOG`) |
| `pins0448frs3.inc` | `1a107a3e` (TREE_PINS: the unit `ef4ade1e=d6b70e5b`, memory.cpp `f1f0a72e=fa5f2a1a`, semaphore.cpp `be766529=032ead45`, eventFlag.cpp `422b0857=3399e000`; BE_CHANGED direct.cpp `e8fd65d8=8b628407`, direct.hpp `296772c3=cac54b95`) |
| `swap0448frs3.sh` / `undo0448frs3.sh` | `36b2eb3c` / `61ee1763` |
| `be-changed/` | direct.cpp `8b628407`, direct.hpp `cac54b95` (kitRy's with kMaxNextDeps 16), policy.cpp and state_stack.cpp kitRy's |
| `be-new/` | kitRy's |
