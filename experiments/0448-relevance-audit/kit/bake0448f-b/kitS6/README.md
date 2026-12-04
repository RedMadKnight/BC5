# kitS6: kitS5 plus writer first (tag wf450, exp 0450)

Made by `../mkfrs6.py` from kitS5 (chain `c3641ec4`, pins `d7534555`). The new unit comes from `../mkr450f.py`
(`0980509b -> e254ab8a`). Everything else is kitS5's (`../kitS5/README.md`):
- `RING_DEPS` off;
- `FLEX_KEEP`, `EVF_SETTIME`, `SEMA_HEAD`, `MUTEX_FIFO` and `PART_GUARD` on;
- pthread.cpp `6327b09f`, memory.cpp `fa5f2a1a`, the backend.

## Why (ledger L23, L09's class)

The second title's early hang (10-15 s) has one shape in five records: 20261204-090603 (kitS0 with the slot trace),
-111727 (kitS2), -115138 (kitS3), -123706 (fixed kitS3) and -133706 (kitS5).
- The GFX ring's head dcb stands at a `== 0` wait on a +0x038 slot label (`0x12004b4838`, `…5438`, `…5838`).
- Its writer is the next acb on compute ring 0. That acb is the head of its ring, has no wait of its own and never
  ends. A 466-dword dcb sits behind on the GFX ring.
- Between the dcb's submit and the acb's, the mappings grow by 2 to 6. They come from the acb's own `sync` step
  (-133706: `acb 1161 dwords: sync 1.9 ms`, mappings 8317 at the dcb, 8321 at the acb).
- The acb's CS ioctl returns at once (`cs 0.45 ms`) and its fence times out (`fence 2008.95 ms`). No page fault.
- The control, record -125436 (kitS4, F405), has +0 mappings: a different class.

The reading is L09's mechanism (F948): the page-table update for the acb's new mappings is ordered behind the dcb in
flight, and the dcb waits for the acb. TODO(verify): which kernel dependency holds the acb. The tracepoints below are
there to name it.

The dcb's wait is kept for the GPU by xq439 (`xq_keeps`) with no writer on a ring yet: `BC5_0448_XQ_WRITER`, which
asks for the writer first, is off. -133706's job ids show the order: dcb #870, then acb #872 3.6 ms later.

## The change (`mkr450f.py`, `BC5_0450_WRITER_FIRST`, on, lean too)

At a dcb's wait that xq439 would keep for the GPU, when the wait is unmet and no submitted job writes its label
(`ring_will_satisfy` without the early-writer wait), the dcb is held on the host at that wait. None of the dcb has
gone to the kernel yet. The thread's held chain goes first, as at a CPU-served wait (sg448's hold point, then
`chain_flush`).

The hold ends at the first of:

| # | Release | Then |
|---|---|---|
| 1 | the label is met | the wait goes on as before |
| 2 | a submitted job writes the label: the writer's imports and mappings came first | the wait is kept for the GPU |
| 3 | bc5-ring is blocked on a label this dcb writes before the wait (exp 0132's cycle) | the old order |
| 4 | the exit, or a wedged device | the old order |
| 5 | bc5-ring has made two full passes since the hold began, and no taken writer of the label exists (no r438 early entry): the writer's doorbell has not been rung, so it may be this thread's own next work | the old order |

There is no time bound. The 200 us sleep is the poll period; a job's label registration wakes the hold sooner
(`g_plw_cv`).

Faithfulness: on the console the dcb stands at the same wait on the GPU. The hold changes when the dcb reaches the
kernel, not what it does. The trigger is run-time state, not a title rule.

Catcher, normal only:
- `wf450 (exp 0450): dcb held … released by …`: each hold, with the count of each release so far and the longest
  hold. The first 32 lines, then every 4096th.
- `wf450 (exp 0450): catch …`: every dcb wait kept by xq439 and unmet at its filter is followed until met. A later
  submit that finds more mappings than the dcb's own submit did, while the wait is still unmet, is journaled with
  both job ids, the label and the mapping delta. This counts the window with and without a hang.

`BC5_0450_WRITER_FIRST=0` gives kitS5's behaviour (the catcher stays in normal).

Laptop check:
- The generated namespace was cut from the unit and compiled with stub surroundings: VS clang++ `-std=c++20 -Wall
  -Wextra -Wshadow -Werror`, normal and `-DBC5_LEAN`. Both pass.
- Holds are tested with real threads:
  - a met wait and an acb are not held;
  - release 1 by a label write from another thread;
  - release 2: an early writer present across about 50 bc5-ring passes keeps the hold, and its submit releases it;
  - release 5 after two passes with no writer;
  - release 3 on a cycle label and 4 on the exit, with no passes.
- The catcher: no line without new mappings, one line for +4 at a later acb, none for a later job with no growth.
  The entry goes when the label is met, and a met wait is not noted.
- The call sites (the dcb filter, bc5-ring's pass count, submit_now) were read in the generated unit. They are not
  compiled on the laptop.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frs6-kit`)

Run kitS5's step 0 into this kit's `new/`, then:

```
python3 -I ../mkr450f.py new/bc5LleAgc.cpp /tmp/unit-s8.cpp && mv /tmp/unit-s8.cpp new/bc5LleAgc.cpp   # 0980509b -> e254ab8a
```

Then B1 with `--unit=x448frs6` and `F4448_BUILD_ONLY=1`, into `d/priv448frs6`. The unit's pin is `ef4ade1e=e254ab8a`.

| File | md5 |
|---|---|
| `frs6chain.sh` | `de208221` (UX `e254ab8a`; EXTRA_GAINED adds `BC5_0450_WRITER_FIRST`) |
| `pins0448frs6.inc` | `f07cabed` (PARTS + wf450; TREE_PINS unit `ef4ade1e=e254ab8a`) |
| `swap0448frs6.sh` / `undo0448frs6.sh` | `c9f26b48` / `43b93db2` (kitS5's, names frs6) |
| `be-changed/`, `be-new/` | kitS5's |

## Test

As kitS5's: each title to its first failure, defaults, and `BC5_0448_TITLE_ASSERT=1` on the first title's normal
runs. Read the `wf450` and `pg450` lines of every normal run, even a clean one.
- A run with holds released by 2 and no hang supports the reading.
- An early hang with a `catch` line and no hold before it (or a hold released by 5) says the writer came later
  than two passes, or from this thread: the next step is a different release rule, not a bound.
- A/B: `BC5_0450_WRITER_FIRST=0`.

## Kernel tracepoints on the second title's normal runs (root, the top session)

The aim is to name what holds the acb: a job dependency (a fence the scheduler waits on) or the VM update. Event
names differ between kernel versions. List them first, and enable only the ones that exist:

```
ls /sys/kernel/tracing/events/gpu_scheduler /sys/kernel/tracing/events/amdgpu
```

| Group | Events | What they give |
|---|---|---|
| `gpu_scheduler` | the whole group | each job's queue, run and done, with its entity and fence; the dependency events (`drm_sched_job_wait_dep` or `drm_sched_job_add_dep`, whichever exists) name the fence context:seqno a job waits on |
| `amdgpu` | `amdgpu_cs_ioctl`, `amdgpu_sched_run_job` | our CS calls and when the scheduler hands each job to its ring |
| `amdgpu` | `amdgpu_vm_bo_map`, `amdgpu_vm_bo_unmap`, `amdgpu_vm_bo_update`, `amdgpu_vm_bo_mapping` | the VA ops and the page-table updates they cause |
| `amdgpu` | `amdgpu_vm_flush`, `amdgpu_vm_grab_id` | the VMID flush and grab that a job waits for |

Not these, unless the first trace leaves the dependency unnamed (high rate): `amdgpu_vm_update_ptes`,
`amdgpu_vm_set_ptes`, `amdgpu_vm_copy_ptes`, `amdgpu_iv`, `amdgpu_device_rreg` / `amdgpu_device_wreg`, the
`dma_fence` group.

Settings (tracefs, no trace-cmd needed):

```
T=/sys/kernel/tracing
cat $T/buffer_size_kb               # note it, to restore it after the run
echo 0 > $T/tracing_on; echo > $T/trace
echo mono > $T/trace_clock          # CLOCK_MONOTONIC; TODO(verify): the emulator's journal clock is the same
echo 8192 > $T/buffer_size_kb       # per CPU: 16 x 8 MiB = 128 MiB (memory is tight with the second title)
echo 1 > $T/options/overwrite       # flight recorder: the newest events stay
echo 1 > $T/options/record-tgid
echo 1 > $T/events/gpu_scheduler/enable
for e in amdgpu_cs_ioctl amdgpu_sched_run_job amdgpu_vm_bo_map amdgpu_vm_bo_unmap amdgpu_vm_bo_update amdgpu_vm_bo_mapping amdgpu_vm_flush amdgpu_vm_grab_id; do
  [ -d $T/events/amdgpu/$e ] && echo 1 > $T/events/amdgpu/$e/enable || echo "no $e"
done
echo 1 > $T/tracing_on
```

- **Stop:** `echo 0 > $T/tracing_on` as soon as the run's fault record appears, or when the run ends. Before the
  kernel's 10-s timeout if you can, so the window before the reset is not overwritten.
- **Save:** `cat $T/trace | zstd > <run dir>/kernel-trace.txt.zst`.
- **Also useful at the hang, before the timeout:** `cat /sys/kernel/debug/dri/*/amdgpu_fence_info`, each ring's last
  signalled and emitted fence.
- **After the run:** `echo 0 > $T/events/enable`, and `buffer_size_kb` back to the value noted before.
