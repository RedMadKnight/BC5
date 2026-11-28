# 0443 — GPU decides waits (design)

**Question.** The maintainer asked: why the GPU cannot decide here, as it does on the PS5. On the console the GPU decides every wait between queues. What would it take for our GPU to decide them too, and what in the stock amdgpu kernel of the box prevents it?

**Setup.** This is a design document; nothing ran. The kernel source is Linux v7.3 (commit `c03c1a14507d`), checked against the stable tags the box runs, v7.3.4 (`8310b43a`, the current image, 7.3.4-ogc8.1) and v7.3.3 (the second deployment, 7.3.3-ogc1.1). Every cited file is identical in all three, except `amdgpu_device.c` and `amdgpu_drv.c`. Their v7.3.4 changes are unrelated (BOCO, the UMD profile restore), but they shift `amdgpu_device.c` lines from about :583 on. Where a line moved, the v7.3.4 number is given in brackets. Whether the OGC patches touch these files is TODO(verify) against the OGC tree. `D` below means `drivers/gpu/drm/amd/amdgpu`. Host facts come from HANDOFF F845, F846, F898-F903, ADR 0009, and exp 0426, 0427, 0428 and 0439. Branch `exp/0443-gpu-decides-waits`. The number is claimed in the repo only: exp 0439 holds the box, and a box read needs the top's GO. `~/bc5-work/exp0443` gets created with the first box step.

**Result.** The design follows in sections 1-5.

**Verdict.** Open. The design stands, and its first test (section 5) needs no title. On the stock kernel the mapping cannot be made safe (section 6): it works unless 7 guest queues hold work at once, or two submissions race, or a completion window hits; the patch (section 4, `backend/kernel-patches/`) closes all three. The answer to the maintainer's question, in short:

- On the console every guest queue has its own hardware queue. A wait stops only that queue, and nothing else decides the wait.
- On the stock kernel one guest queue cannot be held on one hardware queue.
  - A libdrm compute ring index is a scheduler entity. Each time it goes idle, it re-picks among the 7 normal-priority hardware queues.
  - A context has only 4 compute entities.
  - Each kernel ring takes only 2 jobs onto the hardware at a time.
- So the host had to decide waits itself (holds, splits, drops), and those decisions make deadlocks the console cannot have (F902).
- The smallest change that gives a faithful mapping is a small amdgpu patch:
  - pin each compute entity to one ring, as the kernel already does for VCN and UVD;
  - allow 8 entities;
  - raise the hardware submission depth on compute rings (a module parameter does this today);
  - give compute a long job timeout (a module parameter does this today).
- KFD and user queues give nothing on gfx10 (exp 0426).

---

## 1. What a faithful mapping needs

The console's model:

- Each guest queue (the dcb's graphics queue and each acb's compute queue) is fed to its own hardware queue.
- A WAIT_REG_MEM stops only the queue that runs it. The other queues keep running, and one of them writes the label.
- The order inside one queue is the order the title wrote.
- No one outside the GPU decides whether a wait is met.

So we need:

1. **One independent hardware queue per guest queue.** It must be fixed for the guest queue's life, so the queue's order holds and no other queue's work sits behind its waits.
2. **A waiting queue must not block another.** Nothing else may be in front of the waiter on its hardware queue. And the kernel must not stop feeding other rings while one ring's job polls.
3. **GFX alone on its ring.** The dcbs on the GFX ring, and no acb behind a dcb wait (way 2 already does this, F846).
4. **A wait may last as long as the title makes it last.** That is up to a frame or a loading stall. The kernel's job timeout must not shoot it.

How many guest queues each title has in flight at once:

| title | guest compute queues seen | busy at the same time | source |
|---|---|---|---|
| the second title | 4 (32, 40, 38, 26) | 2 on the fight route (t_queue_idx 0 and 8: 1.4 M and 0.13 M jobs in 220 s) | ADR 0009:142; exp 0428 w428c counters |
| the third title | at least 7 (16, 24, 25, 40, 49, 50, 51) | at least 2 inside one frame (16 and 40 stand behind DISPATCH_INDIRECT at once, F898) | exp 0439 item 49 |
| The first title | 4 (26, 32, 38, 40) | 3 (32, 40 and 38; 26 gave 2040 jobs in a whole run, the others 15 k-793 k) | exp 0431 `raw/t1-W.out`, `-X`, `-Y`, `smoke0431.out` (`w428c` queue->ring lines) |

Plus the dcb (GFX) in each title. The need is therefore **up to 7-8 compute hardware queues, each fixed, plus GFX**. The gfx10 MEC has 2 MECs × 4 pipes × 8 queues (`D/gfx_v10_0.c:4763-4775`), but amdgpu sets up only 8 kernel compute queues (`num_kcq` default 8, `D/amdgpu_gfx.c:1468-1477`).

## 2. What amdgpu 7.3 gives

### 2.1 The compute rings

- `gfx_v10_0_compute_ring_init` names the rings `comp_%d.%d.%d` (MEC.pipe.queue) and gives each a hardware priority (`D/gfx_v10_0.c:4681-4709`).
- Queue acquisition spreads the 8 kernel queues across pipes ("multipipe", `D/amdgpu_gfx.c:154-171`, `:208-236`).
- One ring per pipe set is high priority: `comp_1.0.0` on this box, chosen by `amdgpu_gfx_is_high_priority_compute_queue` (`D/amdgpu_gfx.c:195-206`). That leaves **7 normal-priority rings**: `comp_1.0.1`, `1.1.0`, `1.1.1`, `1.2.0`, `1.2.1`, `1.3.0`, `1.3.1` (exp 0427, F845).
- Ring → pipe/queue registers: `D/gfx_v10_0.c:4938-4955`. The MQD carries the HQD quantum, so queues on one pipe time-slice (`D/gfx_v10_0.c:7015-7027`).
- `available_rings` in the INFO ioctl reports them (`D/amdgpu_kms.c:465-470`, `:594-632`).

### 2.2 How a CS picks a ring

- The CS names (ip, instance, ring). `amdgpu_ctx_get_entity` rejects `ring >= amdgpu_ctx_num_entities[hw_ip]` (`D/amdgpu_ctx.c:460-464`). For compute that number is **4** (`D/amdgpu_ctx.c:35-37`).
- An entity is created on first use. `amdgpu_ctx_init_entity` (`D/amdgpu_ctx.c:204-262`) gives it the list of *all* schedulers of the context's hardware priority (`:223-230`).
- Only VCN and UVD are pinned to one scheduler, because "the hw engine retains context among dependent jobs" (`:246-255`).
- The scheduler re-picks an entity's ring whenever its queue is empty and its last job is done: `drm_sched_entity_select_rq` (`drivers/gpu/drm/scheduler/sched_entity.c:576-616`).
- It picks the ring with the lowest score, i.e. the fewest jobs: `drm_sched_pick_best` (`sched_main.c:958-983`).

So **a libdrm compute index is not a hardware queue**. Two indexes may meet on one ring, and one index may move between rings. Exp 0427 measured this through HW_ID2 (F845).

### 2.3 Can one guest queue be kept on one hardware ring?

- **One entity per guest queue:** only 4 per context, and none of them is pinned (2.2).
- **Several contexts:** each context has its own 4 entities, but every one of them re-picks over the same 7 rings. More contexts give more entities, never a pinned one.
  - An entity with a job in flight stays put (`sched_entity.c:587`, `:601`). So a busy queue mostly stays on its ring; way 2 counted 2 moves in 220 s.
  - The guarantee is still missing exactly when it matters. An idle waiter's next job may land on the ring where another queue's job polls a wait.
- **Priorities:** a high-priority context (needs CAP_SYS_NICE or DRM master, `D/amdgpu_ctx.c:107`, `:110`, in the permit at `:100-125`) maps compute to the high-priority ring set, here `comp_1.0.0` alone (`:139-166`). That pins *one* queue, at most.
- **`num_kcq`:** with `amdgpu.num_kcq=2`, two compute rings exist, one high and one normal, so each priority has one ring and nothing can move. That gives **2 pinned queues** at most, fewer than the titles use. This is a module parameter (`D/amdgpu_drv.c:958-959`), and it also takes rings away from every other client.

**Answer:** with the stock kernel at most 2 guest compute queues can be pinned, and only by giving up all other compute rings. A faithful mapping for 4-8 queues is not possible.

### 2.4 Other entities on a ring while one job polls a wait

- Each ring's scheduler lets at most `credit_limit = ring->num_hw_submission` jobs onto the hardware (`D/amdgpu_device.c:2324`; [v7.3.4 :2322]). For compute that is `amdgpu_sched_hw_submission`, **default 2** (`D/amdgpu_drv.c:178`; `amdgpu_ring.c:232-255`; must be a power of two, `D/amdgpu_device.c:1618-1625` [:1616-1623]).
- A job that polls WAIT_REG_MEM holds its HQD's FIFO. Every later dword on that ring waits behind it, whichever entity it came from.
- Once 2 jobs sit on the ring, the scheduler stops feeding that ring altogether. Further jobs of every entity on it wait in software.
- Other rings are not affected:
  - each ring has its own scheduler thread;
  - each HQD runs its own queue;
  - queues on the same pipe share it by the HQD quantum, so a polling queue gives up its time slice (TODO(verify): measure that a polling queue does not starve its pipe neighbour; the test in section 5 covers it).
- With `hw_submission=2` a waiter and its writer can still share a ring:
  - **writer first:** fine;
  - **waiter first:** the writer is stuck behind the waiter, a deadlock until the timeout.

  The console never has this, because the writer is always on another hardware queue.

### 2.5 User-mode queues and KFD

- **KFD** (exp 0426): queues are made by the HWS on gfx10. A hung queue cannot be reset there. `hqd_reset` is a stub (`D/amdgpu_amdkfd_gfx_v10.c:1073-1085`), and an HWS hang goes to a full GPU reset (`amdkfd/kfd_device_queue_manager.c:2645-2748`), which on the BC-250 kills the box.
  - KFD would give each guest queue its own hardware queue with unlimited depth, and no job timeout.
  - The cost: the first hang takes the box down, and it means a second submission path (no drm_sched fences for the GFX side).
  - Not viable as the main path.
- **amdgpu user queues (userq):** only with MES, i.e. gfx11 and later. Nothing for gfx1013.

### 2.6 The job timeout

- The default is 2000 ms for every queue (`D/amdgpu_device.c:3582-3583` [:3585-3587]; the DOC at `D/amdgpu_drv.c:355-367`).
- `lockup_timeout` takes one value or four (`gfx,compute,sdma,video`); a negative value means infinite (`D/amdgpu_device.c:3594-3634` [to :3638]).
- The box runs `amdgpu.lockup_timeout=10000` since 2026-11-22 11:04 (F903), which is 10 s on all queues.
- A legitimate long wait needs a compute timeout longer than any wait the title writes. That is a frame or a loading stall, not 10 s. Options without a kernel change:
  - `lockup_timeout=10000,60000` (GFX keeps 10 s, compute 60 s);
  - `10000,-1` (compute never times out). With this a true compute hang is never reset, and the host must catch it (exp 0430's catcher).

  Either is the maintainer's kernel argument (a system change, his word).

## 3. The design, in steps

Each step has its own switch, default off, and each removes host logic. Steps land in this order. Each one is tested with the step-5 test first, then on the second title (the regression baseline, lean e3fd8b55 and its successors), and only then on the third.

### (a) A fixed guest queue → hardware queue binding — `BC5_0443_PIN`

- **Kernel side:** see section 4. The patch pins a compute entity to `scheds[ring]` and allows 8 entities.
- **Host side:**
  - a table guest queue → libdrm ring index, given out in order of first use, at most 7 normal rings;
  - over 7 queues, the least recently used queue that is idle shares (journalled; every share is a known risk, see deadlock D2).
- **Check:** HW_ID2 in a probe dispatch (exp 0427's tool) confirms the queue id per index once per run.
- **Removes:** way 2's move counter and its "not idle in 2 s" guard (`w428c`). Each queue's state is re-sent before every acb part (aq424, F846) only because a queue could move. With pinning the state goes in once per queue and on change (behind a sub-switch, since the HQD keeps COMPUTE_USER_DATA through the MQD preload; exp 0427).
- **Deadlock avoided:** D2, a waiter and its writer on one ring.

### (b) Every WAIT_REG_MEM kept for the GPU — `BC5_0443_KEEP_ALL`

- Keep every top-level and every piece wait, on every ring.
  - This means no "satisfied at submit, drop" (the keep rule, `:7852`) and no `self_waits_only` (`policy.hpp:151`, rule at `policy.cpp:526-542`).
  - It also means no dcb wait split (exp 0132 form, SPLIT_LATE).
- The filter still rewrites what it must for our hardware (addresses, GDS, register remaps). It no longer judges waits.
- Needs (a), and needs (c) at the same time. With (b) alone the host's holds deadlock (F902).
- **Removes:**
  - the keep and drop offset lists;
  - `ring_will_satisfy` (`:10577`);
  - the writer scan (`register_label_writes`, `:9700`, F899);
  - the split code;
  - candidate G (`BC5_0439_KEEP_XQ_WAITS`) and pw439 (`BC5_0439_PIECE_WAITS`), both subsumed.

### (c) Host holds and submit-time decisions off — `BC5_0443_NO_HOLDS`

- Submit every guest buffer to its queue's ring at once, in the title's order, and from the title's own submitting thread without blocking it.
- **Off:**
  - `acb_ready` holds (`:8055`);
  - the ng438 gate and wd438's "writer in flight";
  - r438's early registration;
  - F848's XQ presets and fence;
  - `chain_given_up_at`;
  - every "hold the thread until the label" path.
- The only waits left on the host are for its own resources (BO memory, the ring's credit), never for a guest label.
- **Removes:** all of the above, and with them F899's blindness, because nothing reads the pending-write table any more.
- **Deadlocks avoided:**
  - D1: F902's hold against a kept GPU wait;
  - D3: the geyser cycle of ADR 0009:138. The title rings the counter queue's doorbell only after it has submitted the graphics buffer that waits on the counter, so a host that blocks the title's thread in that submission never sees the writer.

### (d) What stays with the host

Labels that only the CPU or the host writes on the console's side:

- **Flips:** the flip label, and the display's "flip done" (`console-vs-host.md` §1).
- **EOP idents** the host emulates instead of the GPU's own EOP write, where the guest's RELEASE_MEM is rewritten.
- **AGC interrupts and events** the host turns into label writes.

Rules:

- **Write them as the console does:** to the label's memory, from the CPU, with a release store. Never hold a GPU job until the host has written one.
- **Visibility to a GPU wait:**
  - WAIT_REG_MEM polls memory through the CP, bypassing the GPU's caches for the poll (TODO(verify): gfx10 CP polling of system memory; the PM4 doc's `CACHE_POLICY` field and our F-row on it).
  - The labels live in GTT, cached and snooped on this APU (TODO(verify): the BO's domain and flags in `direct.cpp`). A CPU store therefore becomes visible to the next poll without a flush.
  - The poll interval is the packet's POLL_INTERVAL; ours is TODO(verify) from the filter's rewrite.
- **GPU-written labels a CPU thread waits on** (the title waiting on an EOP): those are read by the host, which polls or uses the job fence. The GPU's RELEASE_MEM with its cache action makes them visible.

So (d) is a short list of writers, none of which ever blocks a ring.

### Deadlocks possible here but not on the console

| id | deadlock | why the console cannot have it | which step removes it |
|---|---|---|---|
| D1 | a host hold against a kept GPU wait: the dcb waits on the GPU for an acb's label, and the host holds that acb until a later label of the dcb (F902) | nothing outside the GPU holds work | (c) |
| D2 | waiter ahead of its writer on one kernel ring (two guest queues share a ring, or an entity re-picks onto the waiter's ring) | each guest queue has its own hardware queue | (a), and the kernel patch |
| D3 | the host blocks the title's thread in a submission whose wait's writer the title submits later (geyser cycle, ADR 0009:138) | submission never blocks | (c) |
| D4 | ring credit: 2 jobs on the hardware; a third job, which is the writer, is in software behind a polling waiter on the same ring | no software depth limit per queue | (a) with one queue per ring. The waiter and its writer are never in one ring's FIFO, because a queue's own later work never writes what its earlier work waits for. Depth is raised (`sched_hw_submission`, section 4) only so a busy queue is not starved. |
| D5 | the kernel's job timeout kills a legitimate long wait and resets the GPU | no job timeout | the compute timeout (2.6) |
| D6 | a host-written label (d) written only after something the host waits for on the GPU | the console's CPU writes are independent of the GPU | (d): host writes never depend on a ring |

D2 with the stock kernel is the reason way 2 still needs splits and holds. It is what section 4 removes.

## 4. What cannot be had with the kernel as it is, and the smallest change

What cannot be had:

- No more than 2 pinned compute queues (`num_kcq=2`). A pinned queue for each of 4-8 guest queues is impossible.
- Any entity may re-pick onto a ring where another queue's job polls (D2).
- Without a module parameter, the 2-jobs-in-flight limit and the 2 s timeout also stand.

The smallest change, a patch to `D/amdgpu_ctx.c` alone:

1. In `amdgpu_ctx_init_entity`, for `AMDGPU_HW_IP_COMPUTE` with `ring < num_scheds`, use `scheds = &scheds[ring]; num_scheds = 1;`. This is the VCN/UVD branch at `:246-255` with a fixed index instead of `pick_best`. A single-scheduler entity never re-picks (`sched_entity.c:583`, `:612`).
   - Behind a new module parameter `amdgpu.compute_pin=1`, default 0, so every other client keeps load balancing.
2. `amdgpu_ctx_num_entities[AMDGPU_HW_IP_COMPUTE] = 8` (`:37`), so 7 normal queues can be addressed. The ctx's entity array is sized by `AMDGPU_MAX_ENTITY_NUM`, which is 4 (`D/amdgpu_ctx.h:37`, used at `:59`), so it also goes to 8.

Module parameters, no patch:

- `amdgpu.sched_hw_submission=8` or `16` (a power of two). This allows depth on the hardware per ring, so a queue's own later jobs sit in its HQD's ring buffer behind its waits, as on the console. It applies to all rings; the ring buffer grows with it (`amdgpu_ring.c:338`).
- `amdgpu.lockup_timeout=10000,60000` (or `10000,-1`), see 2.6.

The patch and the parameters are a kernel/system change on the box. They need the maintainer's word (a kernel package on an rpm-ostree image, with undo). The patch is in the repo as `backend/kernel-patches/0001-amdgpu-compute-pin.patch`, with how to build and load it in that directory's README; no build applies it (the top's answer of 2026-11-22). User queues and KFD: no (2.5).

Until the patch exists, steps (b) and (c) can run with **stock pinning by isolation**: at most as many guest queues as there are idle rings, with nothing else on the box using compute. Exp 0427 showed that an entity with work in flight stays on its ring. D2 can still happen when a queue goes idle and comes back, so on the stock kernel (b)+(c) is a test arm, not a play setting.

## 5. A first test that needs no title

The tool: `dispatch-min`'s compute-ring path (exp 0439's extension on its branch, tag `id439`), or `userdata-rings` (exp 0427, `backend/experiments/userdata-rings/`), extended. Both sit behind `--submit`, default off, never in CI. **Risk:** a GPU hang leads to the kernel's reset, and on the BC-250 a reset may take the machine down (R55/R60: after any GPU kernel line, no further run on that boot).

Each job is one IB:

- **W (waiter):** WAIT_REG_MEM `== 1` on label L in GTT, then a probe dispatch that stores HW_ID2 and a timestamp, then RELEASE_MEM of its fence.
- **R (writer):** a probe dispatch, then WRITE_DATA L = 1 (or RELEASE_MEM to L).
- **B (behind):** a probe dispatch only.

Arms. Each runs on two libdrm compute indexes, then twice more in separate contexts:

| arm | order | expected on the console model |
|---|---|---|
| T1 | R on ring 1, then W on ring 0 | W passes at once |
| T2 | W on ring 0, then R on ring 1 | W waits until R; both complete |
| T3 | W on ring 0, B on ring 0, then R on ring 1 | B completes after W (same queue order) |
| T4 | W on ring 0, B on ring **2**, then R on ring 1 | B completes before R is even submitted (a waiter blocks no other queue) |
| T5 | W, then R 500 ms later from the CPU (WRITE to L by the host, case (d)) | W passes within a poll interval of the CPU store |
| T6 | as T2 with R delayed 3 s | passes only if the compute timeout is above 3 s; shows the timeout's effect |

Each arm records:

- which HQD each job ran on (HW_ID2's queue and pipe ids);
- the start and end time of each job;
- whether a stock-kernel arm put W and R on one ring. That outcome is D2 in the wild, and the tool reports it instead of hanging: R is submitted only after W's HW_ID2 has been read, and if they match, R goes to another index.

On the stock kernel, T2-T4 show how often D2 happens. With the patch every arm must pass with W, R and B on the HQDs their indexes name.

This test runs on the box only with the top's GO, after exp 0439 has given the box back. It is the first box step of this experiment.

*Amended 2026-11-22 (agreed with exp 0444, which writes the one kit as `backend/experiments/wait-rings/` on `exp/0444-gpu-waits`).* The pre-read above is replaced: W's probe runs only after its wait, so its HW_ID2 does not exist before R is submitted, and a probe ahead of the wait would need a hand-encoded EOP with an L2 writeback.

The kit works this way:
- It submits every job, polls the fences every 1 ms, and rescues a stuck waiter with a CPU write of L 3 s after the last planned write. It stops with STUCK after 6 s.
- It then reads all HW_ID2 values and reports COLLISION, RESCUED, or AS EXPECTED / UNEXPECTED.
- A collision costs 3 s, never the kernel timeout.

The rescue depends on T5's answer (a CPU store reaching a polling wait), so T5 runs alone first, and nothing else runs if it fails. T6's writer delay is shorter than the rescue.

Added arms:
- T7: a 1000-round two-thread race, with a pair histogram, and a variant with a host lock around both ioctls (expected: 0 shared pairs).
- T8: a HIGH-priority context.
- GFX waits on compute and the reverse.
- A writer queued behind its own waiter on one entity.
- A three-ring pipe case.

## 6. The best mapping on the stock kernel, and how safe it is

The cites are at v7.3.4. `S` = `drivers/gpu/drm/scheduler`.

**Verdict first: it cannot be made safe without the patch.** It can be made to work unless one of two things happens:

- **(i) all 7 normal-priority compute rings hold unfinished work at the moment a guest queue's idle entity submits;**
- **(ii) two submissions race.** That race is closed only if the host makes every compute CS ioctl one at a time, and even then a window of a few instructions at job completion remains.

The second title (2-3 busy queues) and the first title (3 busy) are far from (i). The third title (7 or more queues) is at it.

How placement works:

- **The score is the number of unfinished jobs.**
  - `drm_sched_entity_push_job` increments the chosen ring's score (`S/sched_entity.c:642`), and `drm_sched_job_done` decrements it (`S/sched_main.c:169`).
  - The compute rings are created with no shared score (`gfx_v10_0.c:4709-4710`, `NULL`), so each ring counts its own jobs: queued in software plus on the hardware, from every context of every process.
  - `drm_sched_pick_best` takes the ring with the lowest score. On a tie it takes the first in list order (strict `<`, `S/sched_main.c:976`).
  - The list order is the ring creation order (`amdgpu_ring.c:380-381`): comp_1.0.1 first.
- **When a pick happens.** `drm_sched_entity_select_rq` runs in `drm_sched_job_arm` (`S/sched_main.c:644-650`). It re-picks only when the entity has no queued job (`S/sched_entity.c:587`) and its last job's fence has signalled (`:601`). A busy entity never moves.
- **A ring that holds a polling job** has score ≥ 1 for as long as the job polls. An idle entity therefore goes there only if no ring has score 0, or every ring has as many unfinished jobs as that one.
- **One entity per guest queue, over several contexts.** Index *i* of context *c* is one entity, and all of them share the same 7-ring list. More contexts give more entities, not more rings and not a pin. With 7-8 guest queues one context holds 4, a second the rest.
  - This is the mapping way 2 uses today (exp 0428).
  - It is as good as the stock kernel allows, because the guest queue → entity map never changes. Only the entity → ring map does.

Why sharing is impossible under three conditions:

- (a) the host submits compute CS ioctls one at a time;
- (b) at most 7 guest compute queues hold work at once;
- (c) no other process submits compute work. RADV does not use the gfx1013 compute queue (F6); KFD is not used.

Sketch, by induction over picks. Suppose no two entities with unfinished work share a ring. When an idle entity picks, at most 6 other entities have unfinished work, so at least one ring has score 0. pick_best takes a score-0 ring, which no other unfinished entity is on. So after the pick, sharing is still impossible.

The holes in the sketch:

1. **The arm/push race.** The pick (`amdgpu_cs.c:1301`, arm) and the score increment (`:1381`, push) are apart, and between them run the fence and BO checks under `notifier_lock` (`:1327-1387`). Two CS ioctls from two threads can both read the same score-0 ring and both take it, because ties go to the first ring. Our host submits from more than one thread since exp 0436 (the kernel submit outside the device mutex, F864). So today this race is open. Closing it means one host lock around every compute CS ioctl. That costs the concurrency exp 0436 bought (TODO: measure; only the compute submits need it, the GFX ring has one entity).
2. **The completion window.** `drm_sched_job_done` decrements the score (`S/sched_main.c:169`) before it signals the finished fence (`:174`). In between, the finished entity still counts as "staying" (`S/sched_entity.c:601`) while its ring already reads 0. Another entity can pick that ring, and the first entity's next job then stays on it too. The window is a few instructions wide, but it is not closed by anything the host can do.
3. **(b) fails for the third title.** With 7 or more queues holding work at once, an idle entity can find no score-0 ring. It then joins the ring with the fewest jobs, which may hold a polling waiter.

What a collision costs:

- **Writer ahead of its waiter on the shared ring:** only lost concurrency.
- **Waiter ahead of its writer:** the waiter polls forever, its HQD runs nothing else, and the writer sits behind it in the same FIFO. After `lockup_timeout` (10 s on the box) the kernel resets the GPU. On the BC-250 that may take the machine down (R55/R60, F412). So every collision of that order is a lost session.

Does priority or `sched_hw_submission` change it?

- **Priority.** A HIGH-priority context's compute entities get the high-priority ring set, comp_1.0.0 alone:
  - HIGH maps to `AMDGPU_GFX_PIPE_PRIO_HIGH` = `AMDGPU_RING_PRIO_2` (`amdgpu_ctx.c:119-121`, `amdgpu_gfx.h:56`);
  - only compute ring 0 has that priority (`amdgpu_gfx.c:195-206`, `gfx_v10_0.c:4706-4707`);
  - a one-scheduler entity never moves (`S/sched_entity.c:583`, `:612`).

  That is one guest queue fully pinned and alone, e.g. the queue whose labels the dcb waits on most. Cost:
  - the emulator needs CAP_SYS_NICE (`amdgpu_ctx.c:107`), a file capability on the binary set with the maintainer's sudo, or running as DRM master, which it is not;
  - all 4 entities of that context share comp_1.0.0, so only one guest queue may use that context;
  - its HQD runs at high pipe and queue priority, ahead of the GFX-side compute work, which changes timing (TODO(verify) on the second title).
- **`sched_hw_submission`.** It sets how many jobs each ring lets onto the hardware, not where an entity goes, so it does not change sharing. It does decide how a busy queue's later jobs wait: in software, or on the HQD's ring behind its own wait, which is the console's order. With pinning, 8 or 16 lets a queue run ahead as on the console. Without pinning, more depth on a shared ring only puts more of another queue's work behind a waiter.
- **`num_kcq=2`:** one normal ring, so every normal entity shares it. Worse, unless only one guest queue is normal-priority and one is HIGH (2 queues in all).

**The stock mapping to use until the patch:**

- one entity per guest queue, given out in first-use order over as many contexts as needed;
- every compute CS ioctl under one host lock;
- optionally the most-waited-on guest queue alone in a HIGH-priority context, if the maintainer grants CAP_SYS_NICE;
- the host reads HW_ID2 nowhere (no per-job probe in play). It logs only the count of guest queues with work at once, and warns when that count reaches 7.

This is "works unless 7 queues hold work at once or the completion window hits". The second title and the first title are well inside it. The third title is not.

## 7. Kernel arguments to put to the maintainer

All are his to set (`rpm-ostree kargs`); undo is `--delete=` of the same string.

| argument | value | reason |
|---|---|---|
| `amdgpu.lockup_timeout` | `10000,60000` (GFX 10 s, compute 60 s; SDMA and video keep the default) | A kept GPU wait on a compute ring may legitimately last a loading stall. The GFX ring keeps 10 s, so a real graphics hang is still reset (and dumped, F903) in 10 s. `-1` for compute (never) would leave a true compute hang to the host's catcher alone; not proposed. |
| `amdgpu.sched_hw_submission` | `8` (power of two, `amdgpu_device.c:1616-1623`) | Only with the patch: lets a pinned queue's later jobs sit on its own HQD behind its waits (the console's order) instead of in software. Without the patch it changes nothing about sharing; leave it at 2. Ring buffers grow 4× (`amdgpu_ring.c:338`): 8 jobs × max dwords per ring; memory cost TODO(verify), small next to the 512 MiB carve-out. |
| `amdgpu.compute_pin` | `1` | Only with the patched module (`backend/kernel-patches/0001-amdgpu-compute-pin.patch`). An unknown parameter on the stock module is ignored with a log line. |

The patch option, in one line for him: a 28-line change to amdgpu, default off, built out of tree against `7.3.4-ogc8.1`. It is tried first for one boot, with a one-time edit in the boot menu and `insmod` (section 8; nothing persistent), then, if wanted, installed persistently as a layered kmod with a rollback deployment. It must be rebuilt for every new kernel; without the rebuild the stock module loads and the host falls back to section 6. Details in `backend/kernel-patches/README.md`.

## 8. The trial (prepared 2026-11-22 for the maintainer's 18:00 decision; nothing run)

This section was prepared for the maintainer's decision. Everything below that needs root is his to type. The read-only facts and the no-root build ran in the top's slot of 2026-11-22 15:17-15:50 (boot `249ac5d2`, no sudo, nothing touched the GPU; `kit/box0443.sh` as user units `bc5-0443-pin`, `-pin2`, `-pin3`; raw output in `raw/`). "Not verified" marks what that slot could not read without root.

### 8.1 The source: OGC v7.3.4-ogc8, checked

- **The repository and tag.** github.com/OpenGamingCollective/linux has the tags `v7.3.4-ogc1` to `v7.3.4-ogc10` and `v7.3.3-ogc1` (`git ls-remote --tags`, 2026-11-22).
  - `v7.3.4-ogc8` is commit `85d385cba6d63762c3b38a7138f3919183f779ae`, "Merge branch 'features/zotac' into ogc-7.3.y", 2026-11-16. Its Makefile says 7.3.4.
  - **Verified 15:21:** the box's kernel-devel `7.3.4-ogc8.1.fc45` matches this tag. `build-pin.sh` step 4 compared `include/linux/amd-iommu.h` (730728f7), `include/drm/drm_connector.h` (fca90dc8), `include/drm/gpu_scheduler.h` (93a6d1ea) and `include/uapi/drm/amdgpu_drm.h` (870f3b7b) byte for byte with the tag; all four are equal. The first two are headers OGC changes. The clone's HEAD is `85d385cb`.
- **What OGC changes against stable v7.3.4:** 186 files. Under `drivers/gpu/drm` and `include/drm` they are:
  - `amdgpu.h`, `amdgpu_drv.c` and `amdgpu_device.c`: an `iommu_perfopt` parameter that calls `amd_iommu_enable_perfopt`, a function only the OGC kernel exports;
  - `amdgpu_mode.h`, `atombios_encoders.c` and the display code (HDMI FRL, freesync, backlight);
  - DRM core and its headers (`drm_connector.h`, `drm_crtc.h`, `drm_mode_config.h`, `drm_modes.h`).
- **What OGC leaves alone:** `amdgpu_ctx.c`, `amdgpu_ctx.h`, `amdgpu_cs.c`, `amdgpu_ring.c`, `amdgpu_gfx.c`, `gfx_v10_0.c`, `drivers/gpu/drm/scheduler/` and `include/drm/gpu_scheduler.h` are unchanged. Every scheduling fact in sections 2 and 6 holds for the OGC kernel.
- **Why stable 7.3.4 cannot be used.** A module built from stable would miss `iommu_perfopt` and would be compiled against other DRM struct layouts. It must be built from the tag.
- **The patch on the tag:** `git apply --check` passes on the tag's four files, with offsets in `amdgpu_drv.c` (+1 and +12 lines). `build-pin.sh` applies it with `git apply` (exact context; the host has no `patch`).

### 8.2 The build: `kit/build-pin.sh` (no root)

The script:

1. Reads the tag from `uname -r` (ogc*N* → `v7.3.4-ogcN`).
2. Refuses unless the GCC major version equals the one in `/proc/version`, and make, perl, git, xz and modinfo are present, plus pahole if `CONFIG_DEBUG_INFO_BTF_MODULES=y` and kernel-devel has a `vmlinux` (kbuild only runs pahole then; otherwise it skips the module's BTF, which is optional).
3. Clones only `drivers/gpu/drm/amd` of the tag (a sparse, blob-less clone). The amdgpu Makefile includes `../amdkfd`, `../display`, `../pm`, `../acp`, `../ras` and `../include` by path, all inside `amd/`. Everything else comes from `/usr/src/kernels/$(uname -r)`.
4. Checks the headers (8.1).
5. Builds twice with `make -C /usr/src/kernels/$KV M=…/amdgpu modules`: once the unpatched source, once patched.
6. Checks both builds against the installed module (`modinfo -n amdgpu`, decompressed):
   - vermagic, `depends` and the firmware list are equal;
   - every imported symbol's CRC equals `Module.symvers` (`modprobe --dump-modversions`);
   - the unpatched build's imports are identical to the installed module's;
   - `srcversion` is equal, if the installed module has one;
   - the parameter list is equal for the unpatched build, and equal plus `compute_pin` for the patched one.

   Only if every check passes does it write `PIN` (the patched module's md5) and copy `trial-pin.sh` next to it.

**Where it runs (read 15:17):** on the Bazzite host itself. The host has `gcc (GCC) 16.2.1 20261029 (Red Hat 16.2.1-3)`, the same string as the kernel's `/proc/version`, and kernel-devel at `/usr/src/kernels/7.3.4-ogc8.1.fc45.x86_64`; it lacks only `patch` and `pahole`, and neither is needed (above; kernel-devel has no `vmlinux`). The `ubuntu` distrobox has GCC 15.2.0 (refused), and the `fedora` one 16.2.1 but no bison, flex or patch. Out of tree, `amdgpu_trace.h`'s `TRACE_INCLUDE_PATH ../../drivers/gpu/drm/amd/amdgpu` is resolved from `include/trace`; the script gives `make` an empty `include/trace` beside its copy with `KCFLAGS=-I…` so the path lands in the copy (the first build, 15:21, stopped on that).

**The result (15:25-15:30, unit `bc5-0443-pin3`, `raw/build-pin-20261122-1525.log`): built, every check passed.**
- `~/bc5-work/exp0443/pin/amdgpu-pin.ko`, md5 `9087cd5ae0b9e8bc019211a5a093f7b8` (= `PIN`), 48,178,112 bytes; the unpatched build `amdgpu-stock.ko`, md5 `b6aa79d6f4484ffc3c39847ebe6966e3`.
- vermagic of both builds `7.3.4-ogc8.1.fc45.x86_64 SMP preempt mod_unload`, equal to the installed module's and to `uname -r`; `depends` and the firmware list equal; parameters equal, plus `compute_pin` in the pin build.
- **The CRC checks test nothing on this kernel:** it is built without `CONFIG_MODVERSIONS` (no "modversions" in the vermagic, no line in `.config`), so the modules carry no CRCs and the three modversions lists are empty. The kernel checks only the vermagic and that each imported symbol exists. In their place (read 15:32): the imported symbol names (`nm -u`) of the installed module, the stock build and the pin build are the same 1,161 names; `.text` of the stock build is 11,848,064 bytes, exactly the installed module's; the pin build's is 64 bytes more. `.rodata` is 14,848 bytes smaller in both our builds than in the installed one (build path strings in WARN messages are the likely cause, **not verified**). That the struct layouts match rests on the identical source (8.1), the identical `.config` and the identical compiler.
- The installed module has no `srcversion`, so it was not compared. Ours is unsigned and has no BTF ("Skipping BTF generation … unavailability of vmlinux"); neither stops a load here (8.3).

### 8.3 The box facts (`kit/facts-pin.sh`, read 2026-11-22 15:17 and 15:20 without sudo)

| fact | read | what it means for the trial |
|---|---|---|
| Secure Boot / kernel lockdown | `/sys/kernel/security/lockdown` = `[none] integrity confidentiality`; `CONFIG_MODULE_SIG=y`, `CONFIG_MODULE_SIG_ALL=y`, no `CONFIG_MODULE_SIG_FORCE` line; `mokutil` not on the host; the stock module's signer is "Build time autogenerated kernel key" | lockdown is off and signatures are not enforced, so the unsigned module loads (the kernel taints itself "E", unsigned module). Secure Boot's own state is **not verified** (no mokutil), but with lockdown `none` it does not stop the load |
| amdgpu in the initramfs | the initramfs is mode 600 (`lsinitrd` needs root: **not verified** directly). `journalctl -k -b`: `[drm] Initialized amdgpu 3.64.0` at 8.12 s, "Switching root" at 8.50 s | amdgpu loads **from the initramfs**, before the real root. So `modprobe.blacklist=amdgpu` alone is not enough: the edit needs `rd.driver.blacklist=amdgpu` too (it has both) |
| depmod search order | no depmod.d files; `updates/` and `extra/` exist | only for a later persistent install |
| `rpm-ostree usroverlay` | it is `ostree admin unlock`; without `--hotfix` the overlay is dropped at reboot | as said: it cannot carry a module into a boot; the trial does not use it |
| boot entries | `ostree-1.conf` to `ostree-3.conf`; grubenv unreadable without root. `rpm-ostree status`: (1) 45.20261117.1 booted, (2) 45.20261117.1 (the same image, before the 11:04 kernel line edit), (3) 43.20260420 pinned. **45.20261112 is no longer a deployment** | the GRUB menu has three entries; the edit goes on the first (the current one) |
| units that may need amdgpu | enabled: `cyan-skillfish-governor-smu`, `bc250-cu-live-manager`, `bc5-gpu-watch`, `bc5-gpu-stall-sampler`, `bc5-display-redetect` (plus `bc250-8core-*`, `bc5-pstore-copy`, which do not touch the GPU) | `trial-pin.sh` restarts those five after the load. Which of them really fail at boot without amdgpu is **not verified** |
| softdeps, deps | `modinfo -F softdep amdgpu` empty; depends `drm_panel_backlight_quirks, gpu-sched, ttm, drm_display_helper, amdxcp, cec, drm_suballoc_helper, drm_exec, video, drm_ttm_helper, drm_buddy, i2c-algo-bit` | `trial-pin.sh` modprobes these, then insmods |
| parameters now | `sched_hw_submission=2`, `lockup_timeout=10000`, `num_kcq=-1`, no `compute_pin` | the stock module is what the box runs |

### 8.4 The trial: one boot, nothing persistent, two ways in

Nothing is installed and no deployment is made. **Undo, both ways: reboot normally.** The next boot loads the stock amdgpu with today's kernel line. The persistent routes (`rpm-ostree kargs`, `rpm-ostree initramfs --enable`, a layered kmod) each make a new deployment, and a usroverlay cannot carry a module into a boot (8.3). They are for later, after a passed trial (8.5).

**The parameters: one difference from today's boot** (the top session, 15:42). Both scripts load `amdgpu-pin.ko compute_pin=1 lockup_timeout=10000`. `lockup_timeout=10000` is today's kernel argument, given again because insmod does not read the kernel line. At this tag one value applies to every ring, compute too (`amdgpu_device.c:3637-3638`), so compute gets 10 s, as today. Everything else is stock, including `sched_hw_submission=2`. `TRIAL_PARAMS="…"` overrides the parameters for a later boot (`sudo TRIAL_PARAMS="…" bash …`).

None of exp 0444's wait-rings cases (`45190a98`) needs `sched_hw_submission=8` or a 60-s compute bound:
- its rescue (3 s), STUCK (6 s) and drain (12 s) were set against the 10-s job timeout;
- no case puts more than two jobs on one entity (T3 and X3 have two), so two credits per ring suffice.

Both matter only for a real title (D4, D5 in section 3). That is for a later boot.

Our part is **done (15:30)**: `~/bc5-work/exp0443/pin/` holds `amdgpu-pin.ko`, `PIN`, `trial-pin.sh` and (copied by the top session) `trial-pin-live.sh`.

#### Way A: live, on a normal boot, one command over ssh (`kit/trial-pin-live.sh`, version 2)

**Closed on 2026-11-23: never run again.** At 01:15 the reload after the unload killed the machine; on this chip the unload's reset is a no-op (8.7). Way B, remote, is `kit/pin-once.sh` (8.7).

**The first try, 2026-11-22 17:30:36 (version 1, md5 c05652d3), the maintainer, quoted by the top session.** It exited 2 with nothing changed, and the desktop was back at 17:32:47: the safe path worked. Log: `~/bc5-work/exp0443/pin/live-20261122-173035.log` on the box. What kept amdgpu in use:
- The Plasma session survived `isolate multi-user.target`. kwin_wayland (uid 1000, `renderD128` and `card1`), Xwayland and plasmashell kept running under the user manager.
- On multi-user, kmscon ran on tty1 (`kmscon --vt=tty1 --no-switchvt`) as DRM master on `card1`.
- systemd-logind held `card1`.
- The refcount went 21 → 16 after the isolate and → 8 after the five units and the console unbind. The top session had also stopped plasmashell and Xwayland by hand (16 → 12).
- Step 1's holder scan took 100 s: a bash loop over every fd, 20 times.
- In restore, `systemctl start bc5-display-redetect.service`, a oneshot that waits, blocked for 25 s.

**Version 2 changes:**
- **The graphical login session.** At start, the script lists logind's sessions and picks those on seat0 that are local, of Type wayland or x11 and of Class user. Its own session (read from its own cgroup, `session-N.scope`) is excluded. The user manager's session (Class manager) and the ssh sessions (Remote yes, Type tty, no seat) never match: a dry run against a fake `loginctl` with the 17:30 layout picked only the seat0 Wayland session.
  - For each such user it stops `plasma-workspace.target` and `graphical-session.target` in the user's manager (`systemctl --user -M <user>@`).
  - It then runs `loginctl terminate-session` on those sessions and waits up to 15 s for them to go.
  - Any user unit of that user still holding a DRM node is then stopped by name (kwin's would be `plasma-kwin_wayland.service`). The user manager itself and session scopes are never stopped.
- **kmscon.** kmscon 10.1.2 (Fedora's f45 package, `kmscon.spec`; upstream tag `v10.1.2` = bd3efdf5, `scripts/systemd/kmsconvt@.service.in`) runs `kmscon --vt=%I --no-switchvt` as `kmsconvt@%I.service`, with `IgnoreOnIsolate=yes`. That is why step 1 left it: on tty1 it is `kmsconvt@tty1.service`. The script reads the unit of each running `kmscon` process from its cgroup rather than assuming the name, stops it, and starts it again in restore. Whether this image enables it as `autovt@` (the unit's `Alias=autovt@.service`) or through a preset is **not verified**; the cgroup read does not depend on it.
- **logind.** Step 6 waits up to 20 s for no process to hold a node and the refcount to reach 0. logind should close its `card1` once the session is gone (**not verified**). If anything is left, the script refuses and names it.
- **holders()** is one `find /proc/[0-9]*/fd -lname` pass, bounded by `timeout 10`, printing pid, uid, comm and the pid's unit.
- **The refcount** is printed after every step.
- **In restore**, display-redetect is started with `--no-block` and every other unit within 60 s.

1. From the laptop, with the box on its normal desktop and no game running:

   ```
   ssh bc250
   sudo bash ~/bc5-work/exp0443/pin/trial-pin-live.sh
   ```

2. What he sees. Every step prints a `trial-live HH:MM:SS:` line with the refcount, also logged to `~/bc5-work/exp0443/pin/live-*.log`.
   1. Refusals with nothing done: an emulator runs, the md5 is not `PIN`, lockdown is on, amdgpu is not loaded, or the pin build is already loaded.
   2. The display manager stops, then the seat's Plasma session. The box's own screen goes black or to a console.
   3. The five units stop, then kmscon.
   4. The framebuffer console is unbound.
   5. It waits for the device to be free. If anything still holds amdgpu, it names it and restores everything: units, kmscon, console, and graphical.target with autologin. It exits 2. **Nothing changed.**
   6. Otherwise it runs `modprobe -r amdgpu` (at most 60 s), insmods the pin build and prints the parameters read back (`compute_pin=1`, `sched_hw_submission=2`, `lockup_timeout=10000`). Then it restores everything.
   7. The desktop comes back through autologin as a new session.
3. Check: `cat /sys/module/amdgpu/parameters/compute_pin` reads `1`.
4. Undo: `sudo systemctl reboot`.

**Not verified in way A, and the obvious risk:**
- **amdgpu's unload on this APU has never been tried here.** It may hang inside the kernel. The script then says "THE UNLOAD DID NOT RETURN" after 60 s and exits 4, without waiting further. The way out is a reboot: the top session's `sudo -n /usr/local/bin/bc5-reboot` over ssh, or the power button. If the kernel is stuck in teardown, a clean reboot may hang too; then the power button. The next boot is stock.
- **A reload after an unload may not bring the GPU up**, for example if firmware state is not reset without a reboot. Then insmod fails (exit 3). The script tries the stock module again; if that fails too, there is no GPU until a reboot.
- Whether stopping the user's `graphical-session.target` ends kwin, Xwayland and plasmashell, whether logind lets go of `card1` once the session is gone, and whether autologin starts a fresh desktop in restore (version 2; version 1 was refused at 17:30 by exactly these holders). Every refusal restores and exits 2; then way B is the way.
- Whether the HDMI audio of the GPU comes back after the reload, and whether the five units come up correctly after a late restart.
- The script ignores a dropped ssh connection (`HUP`, `PIPE`) and keeps its log, but that was not tried.

#### Way B: the one-time GRUB edit (`kit/trial-pin.sh`; at the box's keyboard during boot)

1. Reboot. In the GRUB menu, on the **first** entry, press `e`. At the end of the `linux` line, after a space, add:

   ```
   modprobe.blacklist=amdgpu rd.driver.blacklist=amdgpu systemd.unit=multi-user.target
   ```

   Boot with Ctrl-X or F10. The edit is for this boot only; GRUB does not save it. Both blacklists are needed, because amdgpu loads from the initramfs (8.3).
2. He sees text-only boot messages, then a **text login**: no splash, no desktop.
3. Log in there, or `ssh bc250` from the laptop, and run:

   ```
   sudo bash ~/bc5-work/exp0443/pin/trial-pin.sh
   ```

   It refuses unless this boot carries the edit, amdgpu is not loaded, the md5 equals `PIN` and lockdown is off. Then it:
   - modprobes the dependencies and insmods the pin build with the same parameters;
   - prints them back;
   - restarts the five units and runs `systemctl isolate graphical.target`.

   The screen flickers as amdgpu takes it over, then the desktop and autologin come up.
4. Check `compute_pin` as in way A. Undo: reboot normally.

Way B needs no unload, so it avoids way A's main unknown. Its own unknown is the late first load. That is the same code path the kernel runs at every boot, only later.

What either way may show, and what to do:

| what | meaning | what to do |
|---|---|---|
| `REFUSED: …` | a precondition failed; nothing was loaded | way A: nothing to do. Way B: reboot normally |
| A: `UNLOAD REFUSED … Holders:` | something keeps amdgpu open | nothing changed, the desktop is back. Send the list; way B instead |
| A: `THE UNLOAD DID NOT RETURN` | the kernel is stuck in amdgpu's teardown | `ssh bc250 sudo -n /usr/local/bin/bc5-reboot`, or the power button |
| `insmod FAILED` and kernel lines | the module was refused, or the GPU did not come up | way A has already tried the stock module. Way B: `sudo modprobe amdgpu` (**not verified** whether the kernel line's blacklist stops a load by name; kmod applies blacklists to aliases). Either way: reboot |
| the screen stays dark after insmod | the display did not come up | ssh still works: `sudo dmesg \| tail -50` for the record, then `sudo systemctl reboot`. Without ssh, the power button |
| the desktop comes up at 24 CUs or default clocks | a unit set them up before amdgpu existed | `sudo systemctl restart bc250-cu-live-manager cyan-skillfish-governor-smu`, or reboot |
| a GPU reset later in the boot | as with the stock module (R55/R60) | no further GPU run on that boot; reboot normally |

The other boot entries stay in the menu untouched as further ways back: 45.20261117.1 without the 11:04 kernel argument, and the pinned 43.20260420. Neither way needs them.

### 8.5 Kernel arguments

- **For the trial: none.** The parameters go to insmod (8.4): `compute_pin=1 lockup_timeout=10000`, one difference from today's boot.
- **For a later persistent install** (a layered kmod, only after the trial has passed), one line with its undo. First `sudo ostree admin pin 1`, so today's second deployment survives the new one (index 1 = the second entry of `rpm-ostree status`, counted from 0; 43.20260420 is already pinned).

  ```
  sudo rpm-ostree kargs --append=amdgpu.compute_pin=1 --append=amdgpu.sched_hw_submission=8 --replace=amdgpu.lockup_timeout=10000=10000,60000
  sudo rpm-ostree kargs --delete=amdgpu.compute_pin=1 --delete=amdgpu.sched_hw_submission=8 --replace=amdgpu.lockup_timeout=10000,60000=10000
  ```

  On the stock module, `compute_pin=1` is an unknown parameter and is ignored with a kernel line. `sched_hw_submission=8` and the compute timeout would apply to the stock module too, so the line goes in only together with the patched module.

### 8.6 The host's contract (for exp 0444)

This is the contract between the host and the patched module:

- **At start**, the host reads `/sys/module/amdgpu/parameters/compute_pin` once and logs it, together with `sched_hw_submission` and `lockup_timeout` from the same directory.
- **The file is absent or reads `0`:** the stock mapping, today's behaviour (way 2: entities over contexts, section 6), with no other change.
- **It reads `1`:** libdrm compute ring index *i* of a normal-priority context is the *i*-th normal-priority kernel compute ring, for the context's life.
  - The host gives each guest compute queue its own index, in first-use order, from 0 to 6.
  - Index 7 wraps onto ring 0 (`ring % 7`), so the host never uses it.
  - With more than 7 guest queues, the eighth shares, and the host journals it once.
  - One context suffices; the patch allows 8 indexes per context.
  - A context whose entity creation fails with `-ENODEV` (a ring not ready after a reset) ends the run with a record. The host does not fall back silently.
- **Any other value, or an unreadable file:** the stock mapping, and one journal line.
- The host never infers pinning from the kernel version or from `available_rings`. With the patch, `available_rings` for compute reports 8 (`amdgpu_kms.c:594`, min(8, rings)), which counts the high-priority ring too.
- What pinning lets the host drop is section 3's steps (a)-(c), each still behind its own switch. The contract only says which mapping is in force.

### 8.7 The live try of 2026-11-23 01:15, why a live reload cannot work on this chip, and way B made remote

**What happened** (the top session ran way A version 2, md5 `3aef3d24`, with root; quoted from its terminal, since the box log is unreachable):
- Session picker: seat0 session 1. The isolate took 25 s (refcount 21 → 16). `loginctl terminate-session 1` answered "No session '1' known".
- The by-name fall-back stopped `plasma-kwin_wayland.service` and `plasma-plasmashell.service` (refcount 5). Then the five units (1) and `kmsconvt@tty1.service` (0). vtcon1 was unbound.
- `modprobe -r amdgpu` returned 0 within 1 s, with these kernel lines: "finishing device.", "MODE1 reset", "GPU mode1 reset", "GPU psp mode1 reset", "ttm finalized".
- The dependencies loaded. Then `insmod amdgpu-pin.ko compute_pin=1 lockup_timeout=10000`, and the machine stopped answering. The ssh keepalive timed out at once. The 30-s hardware watchdog had not rebooted it after 8 minutes, so it needs the power button.
- Version 2's unload path worked: every holder found, refcount 0, a clean unload.

**(1) What the unload leaves this chip in** (source: OGC v7.3.4-ogc8 = `85d385cb`, the box kernel's tree, 8.1):
- At the end of hw fini, `amdgpu_device_ip_fini_early` (`amdgpu_device.c:2913-2929`) calls `amdgpu_asic_reset` for every APU with GC < 11. The comment there explains why: a driver reload on an APU "can fail due to firmware validation because the PSP is always running", and a reset at unload is AMD's workaround. That reset produced the "MODE1 reset" line.
- The BC-250 is `1002:13fe` (exp 0003). That ID is `CHIP_CYAN_SKILLFISH|AMD_IS_APU` (`amdgpu_drv.c:2206`) and gets `AMD_APU_IS_CYAN_SKILLFISH2` (`amdgpu_device.c:1562-1565`).
- `nv_asic_reset_method` (`nv.c:427-458`): MP1 11.0.8 is in neither list and an APU has no BACO, so it picks MODE1. `nv_asic_reset` then calls `amdgpu_device_mode1_reset` (`nv.c:476-479`).
- `amdgpu_device_mode1_reset` (`amdgpu_device.c:4994-5057`) logs "GPU psp mode1 reset", so the SMU said no mode-1 reset. It then calls `psp_gpu_reset`.
  - With firmware loaded by the PSP (`amdgpu_ucode.c:585-590`; the default `fw_load_type=-1` on a SKILLFISH2) that is `psp_mode1_reset` (`amdgpu_psp.c:3888-3899`).
  - That macro returns `false`, which here means success, when `psp->funcs->mode1_reset` is NULL (`amdgpu_psp.h:516-517`).
  - `psp_v11_0_8_funcs` (`psp_v11_0_8.c:175-181`), the SKILLFISH2 table (`amdgpu_psp.c:250-256`), has only the five ring functions: **no `mode1_reset`** and no `wait_for_bootloader`.
- **So the "mode 1 reset" at unload is a no-op on the BC-250.** It clears bus mastering, restores PCI config, finds no bootloader hook and reads memsize. The PSP, SMU and GC keep the state hw fini left them in, and the PSP stays alive.
- At the reload, `nv_need_reset_on_init` returns false for every APU (`nv.c:515-516`), so the new probe does no reset of its own either. It meets exactly the state that the 2913 comment says makes an APU reload fail, with the workaround compiled out for this chip.
- **Verdict:** a live reload is not expected to work on this chip in this tree. Nothing in the tree says it works on Cyan Skillfish 2, and the reset that is supposed to make it work does nothing here. Whether the hang came from the PSP ring create, the firmware load or the SMU is **not known**: no kernel line after the insmod reached us.
- **Can the reset be avoided?** It already is, in effect: there is nothing to avoid. A real reset would need a `mode1_reset` for PSP 11.0.8 or an SMU mode-1 message for this MP1. Neither exists in the tree, and writing one needs hardware facts we do not have (TODO(verify)). **Live reload is closed: trial-pin-live.sh is not to be run again**, and its README part (way A) stays only as a record.
- The watchdog not firing in 8 minutes is a fact to keep. A hang of this kind may leave PID 1 feeding the SP5100 TCO, or stall the fabric the TCO's reset path needs; we cannot tell which. Way B (below) therefore does not rely on the watchdog for its fall-back.
- **Asked of the box at the next power-on (read-only, top's slot):** `journalctl -k -b -1 | tail -80` and `ls ~/bc5-data/captures/pstore/`. A persistent journal may hold the probe's last lines and tell (1) from (2) for certain.

**(2) Could the pin build fault at probe where the stock one does not?** No probe path differs. Everything patch 0001 changes runs at context creation, not at probe:
- `amdgpu_ctx_num_entities[COMPUTE]` 4 → 8 is read only in `amdgpu_ctx.c` (lines 473, 569, 843, 901, 949) and in the INFO query (`amdgpu_kms.c:594`).
- `AMDGPU_MAX_ENTITY_NUM` 4 → 8 sizes `amdgpu_ctx.entities[][]` (`amdgpu_ctx.h:59`) and one loop (`amdgpu_ctx.c:433`). Both are allocated per context, when userspace opens one, and the whole module is built with the new value, so no structure is sized by the old constant.
- The pin branch in `amdgpu_ctx_init_entity` runs when a context first uses a compute ring.
- `compute_pin` is a plain 0444 int.
- Nothing is allocated per entity at init. The other probe-time differences are the module itself: out of tree, unsigned (a taint line, not a refusal: no SIG_FORCE, lockdown none), and without BTF (no vmlinux).
- `lockup_timeout=10000` is today's kernel-line value.
- 8.2's checks hold: the same undefined symbols as the stock module, and the section sizes.
- The stock module would most likely have hung the same way after this unload. **Not verified**, and not to be tried: it is (1) again.

**(3) Way B, remote: `kit/pin-once.sh` + `kit/pin-once-boot.sh`** (md5 in the commit message). Root over ssh: the top session only, with the maintainer's grant. Nothing touches the ostree deployments, `rpm-ostree kargs` or the default boot entry.
- **arm** writes a copy of the booted BLS entry as `/boot/loader/entries/bc5-pin-once.conf`.
  - The copy adds `rd.driver.blacklist=amdgpu modprobe.blacklist=amdgpu bc5.pin_once=1` and sets `version 0`, so it sorts after the ostree entries.
  - arm sets `next_entry=bc5-pin-once` in grubenv; this is what `grub2-reboot` does.
  - It copies the module, PIN, the boot script and the parameters to `/var/lib/bc5-pin-once/` (root, mode 700), and enables `bc5-pin-once.service` (`ConditionKernelCommandLine=bc5.pin_once=1`). The service is ordered Before the display manager (and plasmalogin), kmscon/autovt/getty on tty1, and the five GPU units.
  - arm does not reboot.
- **The pin boot.** GRUB boots the entry and clears `next_entry` as it does so (`save_env next_entry`; arm refuses unless grub.cfg has it). The unit then:
  1. Deletes the entry, synced, before anything else.
  2. Checks the md5 against PIN, lockdown, the vermagic, and that amdgpu is not loaded.
  3. Loads the pin build's dependencies.
  4. Runs `insmod amdgpu-pin.ko <the kernel line's amdgpu.* values> compute_pin=1`, so lockup_timeout=10000 comes from today's kernel line. `TRIAL_PARAMS` given at arm overrides it by name.
  5. If insmod has not returned after 120 s: `sysrq b`. The next boot is stock.
  6. On a refusal or a failed insmod: the stock amdgpu on the same boot, then the desktop as usual.
  7. Log: `/var/log/bc5-pin-once/boot-*.log`.
- **The fall-back to stock.** From GRUB's own boot of the entry onwards, every later boot, whether by watchdog, power button, sysrq, `bc5-reboot` or a normal reboot, takes the default entry: next_entry is already cleared and the entry file is gone. If the pin boot hangs the way 01:16 did and the watchdog again does not fire, someone still has to press the power button. That one press lands on stock.
- **There is no unload in this route**, so (1) does not arise. The pin build probes a chip fresh from power-on, by the same path the stock module takes at every boot, only later (after the root switch rather than from the initramfs).

Procedure for the top session, from the laptop:

1. Copy the kit beside the module (build-pin.sh copies both scripts there from now on):
   `scp kit/pin-once.sh kit/pin-once-boot.sh bc250:~/bc5-work/exp0443/pin/`
2. Read-only check: `ssh bc250 sudo bash ~/bc5-work/exp0443/pin/pin-once.sh check`. It prints:
   - the booted entry;
   - /boot's file system and ro/rw state;
   - which grub.cfg consumes next_entry, and grubenv;
   - every entry's `version`;
   - the module's md5 and vermagic;
   - the two 8-core units;
   - every refusal, and exits 1 if there is any.
3. Arm: `ssh bc250 sudo bash ~/bc5-work/exp0443/pin/pin-once.sh arm`. It prints the new entry and grubenv. If any step fails half-way, it undoes itself.
4. Reboot: `ssh bc250 sudo systemctl reboot`. Expected: the box boots, the unit loads the pin build, and the desktop comes up through autologin.
5. `ssh bc250 sudo bash ~/bc5-work/exp0443/pin/pin-once.sh status` shows "this boot: the PIN boot", `compute_pin=1` and the boot log.
6. Afterwards: `sudo bash ~/bc5-work/exp0443/pin/pin-once.sh disarm` removes the unit and `/var/lib/bc5-pin-once` (logs kept), then reboot normally for stock.
   - **Undo before step 4:** `disarm`. It clears next_entry, the entry, the unit and the copy.
   - **Undo after step 4:** any reboot is stock; `disarm` removes the inert unit.

**Not verified** (laptop: `bash -n`, the entry rewrite and parameter merge run on a stand-in BLS entry; nothing run on the box):
- that this image's GRUB (bootupd's static grub.cfg) has `save_env next_entry` and writes grubenv on /boot (arm refuses if not);
- that blscfg sorts `version 0` last, and that GRUB takes the entry id from the file name. The entry is deleted at boot anyway, so the order only matters if the unit never runs;
- that `ostree admin status` marks a staged deployment with "staged";
- that `mount -o remount,rw /boot` works with ostree's read-only /boot;
- that systemd orders the unit before the display manager through the `display-manager.service` alias, and that kmscon and plymouth on simpledrm hand over cleanly when amdgpu arrives this late;
- that `modprobe amdgpu` by name loads despite `modprobe.blacklist=` (the boot script falls back to insmod of the stock file);
- what `bc250-8core-autoreboot.service` does on such a boot (check prints it);
- that the sysrq-b guard fires in the 01:16 kind of hang. It cannot, if the CPUs are stuck; then the power button.

### 8.8 The kernel changed: 7.3.4-ogc10.1 since 2026-11-23 08:33 (laptop only)

The top session reports that since the 08:33 boot the box runs image 45.20261123 with kernel `7.3.4-ogc10.1.fc45` and Mesa 26.3.1-2. ogc8.1 is now the second deployment. **The pin build `9087cd5a` (vermagic `7.3.4-ogc8.1.fc45.x86_64`) will not load there.**
- **The scripts refuse it.** `pin-once.sh check` and `arm` refuse when the module's vermagic is not `uname -r`, and so does the boot script. `trial-pin.sh` does not compare vermagic, but the kernel itself refuses the insmod.
- **The source.** Tag `v7.3.4-ogc10` is commit `0d24d1d98ac5279019f76f155ddeb440088d987d`, "Merge branch 'features/fixes' into ogc-7.3.y", 2026-11-21; its Makefile says 7.3.4. `build-pin.sh` derives the tag from `uname -r` (ogc10 → `v7.3.4-ogc10`) by itself.
  - Laptop, sparse clone of `drivers/gpu/drm/amd/amdgpu`: 0001 applies with the same offsets as on ogc8 (+1, +1, +12) and 0002 cleanly, alone and after 0001.
  - The tag's `amdgpu/` equals ogc8's apart from what our two patches change: the same 641 files, and the only differing lines are 0001 and 0002. So 8.7's reading of the unload path and the probe holds for ogc10.
  - `amd/pm`, `amd/display`, `amdkfd` and `include/drm` were not compared; build-pin.sh's header check compares four headers against the tag at build time.
- **A rebuild needs** the matching `kernel-devel-7.3.4-ogc10.1.fc45` at `/usr/src/kernels/7.3.4-ogc10.1.fc45.x86_64`. For ogc8.1 it was an rpm inside the Bazzite image (`rpm -q kernel-devel`, facts of 2026-11-22). Whether image 45.20261123 carries the ogc10.1 one, and whether the host's GCC still equals the kernel's, is **not verified**: `facts-pin.sh` reads both, without root. If the image lacks it, the rpm comes from the same build as the kernel, the image's kernel repository (TODO(verify): which repository Bazzite takes the OGC kernel from). It has to be a build of exactly 7.3.4-ogc10.1, never a neighbouring one.
- **The rebuild is the 15:17 slot again:** `box0443.sh` (facts, then `build-pin.sh`, no root, under BOX-LOCK) into a new directory, then a new PIN. Only on the top session's GO.

### 8.9 Hardware compute queues per process with the pin module, and the build-only slot (2026-11-23, laptop)

**Queues.** Source: v7.3.4-ogc10 = `0d24d1d9`.
- **Eight kernel compute rings.** `gfx_v10_0_sw_init` creates one per enabled MEC queue, queue-major, pipe-minor (`gfx_v10_0.c:4940-4952`). So `compute_ring[0..7]` = comp_1.0.0, 1.1.0, 1.2.0, 1.3.0, 1.0.1, 1.1.1, 1.2.1, 1.3.1, the box's fence_info order.
  - `compute_ring[0]` (comp_1.0.0) is the high-priority ring (`amdgpu_gfx.c:195-206`). It gets `AMDGPU_RING_PRIO_2`, the other seven `AMDGPU_RING_PRIO_DEFAULT` (`gfx_v10_0.c:4706-4707`).
  - `amdgpu_ring_init` appends each ring to `gpu_sched[COMPUTE][hw_prio]` in that order (`amdgpu_ring.c:378-382`).
- **What a normal-priority context can reach: 7 independent hardware queues.** With `compute_pin=1`, libdrm ring index *i* of such a context runs on `gpu_sched[COMPUTE][DEFAULT].sched[i % 7]`, as follows:

  | index | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
  |---|---|---|---|---|---|---|---|---|
  | ring | comp_1.1.0 | 1.2.0 | 1.3.0 | 1.0.1 | 1.1.1 | 1.2.1 | 1.3.1 | wraps to 1.1.0 |

- **The eighth (comp_1.0.0)** is reached only by a context created with `AMDGPU_CTX_PRIORITY_HIGH` or above. Every index of such a context lands on that one ring (`% 1`). Creating it needs `CAP_SYS_NICE` or DRM master (`amdgpu_ctx.c:100-114`). The emulator runs as the user under rtkit, so it has neither: **7 for the emulator, 8 only with the capability**, and the eighth queue then has high pipe priority too.
- **What the user side does to bind a guest queue: nothing beyond the ring index.**
  - Use one context (`amdgpu_cs_ctx_create2`, normal priority). Submit each guest queue's IBs with `ip_type = AMDGPU_HW_IP_COMPUTE`, `ip_instance = 0` and `ring = i` (libdrm `amdgpu_cs_request.ring`, or `amdgpu_cs_submit_raw2` chunks naming the same).
  - Keep *i* fixed per guest queue, give the indices in first-use order, and never use 7. Read `/sys/module/amdgpu/parameters/compute_pin` at start; this is the 8.6 contract.
  - There is no extra ioctl. Several contexts with the same index share that index's ring, and so do other processes' contexts: the rings are device-wide.
- **Independence has one limit: pipes.** The 7 normal rings sit on 4 pipes, two queues per pipe:
  - pipe 1: indices 0 and 4;
  - pipe 2: 1 and 5;
  - pipe 3: 2 and 6;
  - pipe 0: 3, beside the high ring.
  - Each queue has its own HQD. Queues of one pipe are time-sliced by the HQD quantum (`QUANTUM_EN=1`, scale 1, duration 1; `gfx_v10_0.c:7024-7027`). Whether that quantum switches away from a queue sitting in a `WAIT_REG_MEM` poll is TODO(verify) on the box.
  - For the third title's five busy guest queues (0, 16, 24, 40, 50), indices 0, 1, 2, 3 put four of them on four different pipes; the fifth (index 4) shares pipe 1 with index 0. So: the four busiest on 0-3.
- KFD (ROCm user queues) and the gfx11+ user queues are other routes; neither is used here.

**The build-only slot (`kit/box0443.sh`, version 2).** No root, nothing loaded, no reboot.
- `LOCK=none` never reads or writes BOX-LOCK and writes one BOX-QUEUE line saying so. `LOCK=ifempty` claims the lock only if it is empty, and otherwise goes on without it and says so. `LOCK=claim` is the old behaviour.
- `BUILDS` defaults to two builds into new directories, so the ogc8.1 build in `pin/` stays for the second deployment:
  - `pin-ogc10` (0001);
  - `pinap-ogc10` (0001 + 0002).
- An existing directory, a missing patch, or less than 8 GB free per build stops it before any work. Each build writes its PIN and vermagic to `status`.
- Stand-in dry run on the laptop: the refusals (existing directory, missing patch, space) and `ifempty` with a held lock (the lock left as found) all behaved as described.
- `pin-once.sh check` now also runs without root, as a read-only check. Whatever only root can read is marked UNREAD and exits 2, never passed.

### 8.10 The ogc10.1 builds, and what the box's GRUB and 8-core helper mean for the one-shot boot (2026-11-24)

**The builds (`box0443.sh` v2, `LOCK=none`, no root):** both modules pass every check. vermagic `7.3.4-ogc10.1.fc45.x86_64 SMP preempt mod_unload`, GCC 16.2.1 on the host.
- `~/bc5-work/exp0443/pin-ogc10` (0001): PIN `59271695f1d2445d12a9f42e3fac2cf3`. Built 2026-11-23 23:42-23:47.
- `~/bc5-work/exp0443/pinap-ogc10` (0001 + 0002): PIN `bd45b8e96b7623e8578b52bfd173f479`. Built 2026-11-24 03:34-03:39. Its parameters are the installed module's plus `compute_pin` and `console_apertures`.
- A first try of the second build at 23:47 was stopped at the top session's request, because it loaded the box beside a measured route, and its partial directory was removed.
- Each build took 5 minutes. On 2026-11-23, `facts-pin.sh` took 18 minutes before the build started.

**`pin-once.sh check` as the user (03:34): no refusal, one item UNREAD.**
- Booted entry `ostree-3.conf`.
- `/boot` is ext4 and mounted **rw**, so no remount is needed.
- BLS `version` fields: ostree-1 = 1, ostree-2 = 2, ostree-3 = 3. The booted, newest entry has the highest.
- No staged deployment. md5 = PIN; vermagic = `uname -r`.
- UNREAD: the grub.cfg. The top session then read it with sudo, below.

**The box's GRUB, read by the top session with sudo (2026-11-24 03:42, read-only):**
- The real config is `/boot/grub2/grub.cfg` (3,882 bytes, dated 2026-04-04, bootupd's static config). `/boot/efi/EFI/fedora/grub.cfg` (657 bytes) only chains to it.
- Lines seen: 38 `load_env -f ${config_directory}/grubenv`, 40 `load_env`, 87 `save_env boot_counter`, 92 `save_env boot_success` (the greenboot block), 95 `blscfg`, 105 `save_env menu_show_once_timeout`.
- **There is no `next_entry` anywhere.** grubenv (1,024 bytes) holds only `boot_success=1`.
- **Consequence: `grub2-reboot` / `next_entry` does not work on this box.** GRUB would never read it. `pin-once.sh arm` already refuses ("no grub.cfg with 'save_env next_entry'"), so nothing can be armed by mistake.

**What GRUB offers instead: the greenboot boot counter.**
- Lines 87 and 92 are the boot-counting block of Fedora's grub (`grub.d/08_fallback_counting`). In its upstream form, TODO(verify) against lines 80-95 of the box's file:
  - if `boot_counter` is set and `boot_success` is 0: when the counter is 0 or -1, `set default=1` and the counter becomes -1; otherwise the counter is decremented;
  - the counter is saved;
  - after that, every boot sets `boot_success=0` and saves it. `grub-boot-success` sets it back to 1 after a login (here it reads 1).
- Default entry: the grub.cfg has no `saved_entry` in the grep. So the default is presumably entry 0, the first in blscfg's order, which is the highest `version` first. That fits ostree-3 = 3 booting now. TODO(verify): `grep -n 'default\|saved_entry' /boot/grub2/grub.cfg`.

**pin-once v3, the arm step on this box (designed; not written yet).**
- **arm:**
  1. Write `bc5-pin-once.conf` (the booted entry plus the blacklists, as before) with `version 999`, so it sorts **first** and is the default.
  2. Set `boot_success=0 boot_counter=1` in grubenv with `grub2-editenv`.
  3. Install two units: the pin unit (as now) and a **cleanup unit that runs on every boot** (no kernel-line condition, ordered right after `/boot` is mounted, before the display manager). The cleanup unit deletes the entry and unsets `boot_counter`, unless this is the pin boot.
  4. Do not reboot.
- **The pin boot (warm, from a running 8-core system):** GRUB decrements the counter from 1 to 0 and boots entry 0, the pin entry. The pin unit:
  1. **First**: deletes the entry, unsets `boot_counter`, syncs.
  2. Then checks, loads the dependencies and runs insmod, with the 120-s sysrq-b guard and the stock module on any refusal (as v2).
  3. A hang after step 1 lands the next boot on entry 0 = ostree-3, stock.
- **The pin boot dies before its unit runs** (kernel or initramfs; both are stock code, with amdgpu blacklisted): on the next boot, counter 0 and `boot_success` 0 make GRUB `set default=1`. With the pin entry still at index 0, index 1 is ostree-3, **stock**. The cleanup unit on that boot deletes the entry and the counter.
- **The one remaining loop:** the pin boot dies before userspace **and** the following stock boot also dies before its cleanup unit, with `boot_success` still 0. Then GRUB keeps choosing `default=1` (counter -1), which is still stock. No path boots the pin entry twice by itself.

**The 8-core helper** (read by the top session): after a cold boot, `bc250-8core-autoreboot` reboots once, warm, when the unlock tool reports UNLOCKED and the kernel sees fewer than 8 cores. A guard file allows at most one such reboot per 15 minutes; otherwise it does nothing.
- On a pin boot entered **cold** (the power button after a hang, or a power cut), it would reboot after our unit has run. The trial would then be lost, landing on stock: safe, but wasted.
- So v3's pin unit looks first. If the CPU shows fewer than 16 threads (8C/16T; the unlock not yet visible), it **defers**:
  - it keeps the entry, sets `boot_counter=1` again, loads the **stock** amdgpu, and lets the helper's warm reboot bring the pin boot back with 8 cores;
  - it defers at most once (a marker in `/var/lib/bc5-pin-once/`). On a second deferral it goes ahead, so a box whose unlock does not take cannot loop.
  - TODO(verify) that a warm `systemctl reboot` from a running 8-core system keeps 8 cores visible, so the planned pin boot needs no deferral at all. It should, since the helper exists only for cold boots.
- The cleanup unit treats a deferred pin boot as "stay armed".

**What the remote boot-time trial now needs**, in order:
1. Read-only, top session with sudo:
   - `sed -n 30,110p /boot/grub2/grub.cfg`: the exact counter block and how the default is set;
   - `grep -n 'default\|saved_entry' /boot/grub2/grub.cfg`;
   - `systemctl status grub-boot-success.timer grub-boot-success.service` and `systemctl --user -M <user>@ list-timers | grep -i boot-success`: who sets `boot_success=1`, and when;
   - the unlock tool's state command (`/usr/local/bin/bc250-8core-unlock`, its usage), for the deferral test.
2. Laptop: pin-once v3 as above, written against those lines. It needs `bash -n`, a GRUB-logic simulation of the counter on a stand-in grubenv, and the arm/disarm round trip on a stand-in `/boot`.
3. Box, read-only: `sudo pin-once.sh check` against `pin-ogc10` (or `pinap-ogc10` for the second module).
4. **With the maintainer at the box:** arm, `systemctl reboot` (warm), status, and the trial itself. Then `disarm` and a reboot to stock.
- The way back stays the power button. Its cold boot lands on stock by the counter (`default=1`) or on stock outright once the entry is gone. The only cost may be one helper reboot.

**pin-once v3, written 2026-11-24 against the box's lines** (the top session read them with sudo at 03:45):
- **What was read on the box.** `grub.cfg` 36-40 loads grubenv; 73-92 is the "08_greenboot.cfg" block exactly as above; 94-96 `blscfg`. The only `set default=` is line 81's `set default=1`; there is no saved_entry, so the default is index 0. `grub-boot-success.timer` is a *user* timer and set `boot_success=1` about two minutes after the login. `bc250-8core-unlock status` reports UNLOCKED, 8 cores, nproc 16.
- **The code.** `kit/pin-once.sh` (md5 in the commit) and `kit/pin-once-boot.sh`, with modes `boot`, `cleanup` and `stop`.
- **arm refuses unless** all of these hold:
  - the cfg has every line of the block (whitespace runs compared as one space), exactly one `set default=`, and no saved_entry/next_entry;
  - grubenv is 1,024 bytes and has **no boot_counter** (a counter there is greenboot's own);
  - the booted entry is the first by `version`;
  - 16 threads are online;
  - the md5, vermagic and lockdown checks pass;
  - there is no staged deployment.
- **arm then:**
  - writes the entry with `version 999` and checks that it now sorts first;
  - installs `bc5-pin-once.service` (pin boot only) and `bc5-pin-once-cleanup.service` (every boot; `stop` re-arms the counter at shutdown while the entry exists);
  - sets `boot_success=0 boot_counter=1`.
- **disarm** removes the entry, our counter (only if arm had set it), both units and `/var/lib/bc5-pin-once`. It keeps the logs.
- **Laptop stand-in** (`kit/standin-pin-once.sh`: a fake root, stubbed tools, and a simulation of lines 73-92 plus blscfg's order). Output: `raw/pin-once-v3-standin-20261124.txt`.
  - S1, warm pin boot: GRUB boots the pin entry, the unit loads it (`compute_pin=1 lockup_timeout=10000`), and the next two boots are ostree-3.
  - S2, the pin boot dies before its units: the next boot is `default 1` = ostree-3, and cleanup removes the leftovers. Then ostree-3.
  - S3, cold pin boot with 8 threads: deferred, with stock amdgpu, the entry kept and counter 1. After the warm reboot, the pin boot loads the pin build. Then ostree-3.
  - S4, arm then disarm: nothing left, ostree-3.
  - S5: refusals for a foreign `boot_counter=3` and for an ogc8.1 module. The "not 1024 bytes" line there is the stand-in's own grubenv stub.
  - The first stand-in run found that `say` could fail inside `||` lists (`sync FILE` returning non-zero), which logged a false WARNING. `say` now always returns 0.
  - Also exercised: arm's undo-on-failure path, triggered once by the laptop's NTFS refusing `chmod`.
- **Still TODO(verify):**
  - what `greenboot-set-rollback-trigger.service` and `greenboot-healthcheck.service` do to `boot_counter`. The healthcheck may unset it on success; the shutdown re-arm covers that.
  - blscfg's sort, assumed integer `version` descending, consistent with ostree-3 = 3 booting as default;
  - that the units order before plasmalogin and kmscon on a late amdgpu;
  - that `modprobe amdgpu` by name loads despite the blacklist;
  - that a warm `systemctl reboot` keeps 8 cores (the deferral covers it if not).

**greenboot on the box and the pin boot** (units read by the top session with sudo, 2026-11-24 03:50; code read from upstream greenboot-rs `c2a43990`, 2026-11-23, `src/main.rs` `health_check`, `src/lib/grub.rs`. TODO(verify) with `rpm -q greenboot` that the box's binary matches this code).
- **What is installed.**
  - `greenboot-healthcheck.service` runs `greenboot health-check` on every boot, before `boot-complete.target`.
  - `greenboot-set-rollback-trigger.service` acts only at the shutdown that finalises a staged deployment (`RequiredBy=ostree-finalize-staged.service`, `ExecStop=… set-rollback-trigger`).
  - `GREENBOOT_MAX_BOOT_ATTEMPTS=3`.
  - The only enabled required check is `02_watchdog.sh`. It fails only if the current boot was started by the watchdog **and** the newest deployment's timestamp is less than `GREENBOOT_WATCHDOG_GRACE_PERIOD=1` hour old.
- **The health check passes:** `boot_success=1` and **`boot_counter` unset** (`set_boot_status(true)`). It also clears `greenboot_next_deployment_id` and `greenboot_rollback_trigger` if they are set.
  - On the pin boot we have already unset the counter, so nothing changes.
  - On a deferred boot it removes our counter. The cleanup unit's `stop` sets it again at shutdown, so this case was already covered.
- **The health check fails** (only the watchdog case above, so not expected here): it sets `boot_success=0` and then:
  - with no counter, it sets `boot_counter=3` and reboots;
  - with a counter above 0, it reboots;
  - with a counter at 0 or below, it rolls back if an update trigger is set, and otherwise stops with "manual intervention required".
  - On the pin boot (counter already unset) that means one reboot to entry 0 = ostree-3 (stock), where the next passing check clears the counter. On the S2 path (counter -1 after `default=1`) it can only stop, not reboot, and cleanup there has already removed the entry.
  - **No greenboot path boots the pin entry again**, and none rolls back a deployment unless an update was in flight.
- **arm now refuses** if grubenv holds any greenboot state (`boot_counter`, `fallback`, `greenboot_next_deployment_id`, `greenboot_rollback_trigger`), besides a staged deployment.
- **The trial needs `rpm-ostree status` clean.** That means no staged or pending deployment. The box took an update by itself on 2026-11-23 (45.20261123), so automatic updates run.
  - Before arm, note what schedules them: `systemctl list-timers --all | grep -iE 'uupd|rpm-ostreed-automatic|update'`.
  - Run arm and the reboot back to back, so no update can stage in between.
  - If an update stages anyway before the reboot, `ostree-finalize-staged` writes a new loader directory without our entry: that boot is the new deployment, stock, and the trial is simply not run. `pin-once.sh status` then shows the entry gone and greenboot's own counter; leave that to greenboot and run `disarm` to remove the units.
- **If the box's behaviour should be seen rather than read**, the journal lines to look for are from `journalctl -u greenboot-healthcheck -b 0` and `-b -1`: "greenboot health-check passed.", "First health check failure, setting boot counter to", "Boot counter is", "boot_counter does not exists", "Manual intervention required". They also show which code the box runs.

## 9. The console's FLAT apertures in the kernel (patch 0002; prepared 2026-11-22, nothing built or run)

The top session's request of 2026-11-22: give the GPU the console's aperture positions, so every program that builds a FLAT address from them runs unmodified. The background is exp 0190 and F249: the second title's BVH stack push is a `flat_store_dword` whose high dword is 0x80000000 (LDS) or 0x70000000 (scratch), the console's bases. Under amdgpu the apertures sit at 0x2000… and 0x1000…, so the store lies in neither aperture and the wave is halted (`FATAL_HALT`, `TRAPSTS` EXCP bit 8, no VM fault). Exp 0439 finds the same signature in the third title. The host's answer so far is `BC5_DIRECT_FLAT_APERTURE`, which rewrites the two constants in each program it recognises. This section is the kernel-side alternative. **It is not part of today's 18:00 trial, which stays `compute_pin` alone.**

All kernel cites are at OGC `v7.3.4-ogc8` (85d385cb). `gmc_v10_0.c` and `gfx_v10_0.c` are identical to stable v7.3.4 there (`git diff --stat v7.3.4 v7.3.4-ogc8` on both: empty).

### 9.1 Where amdgpu sets the apertures

- **The positions.** `gmc_v10_0.c:623-628`, `gmc_v10_0_early_init`:
  - `shared_aperture_start = 0x2000000000000000ULL`;
  - `private_aperture_start = 0x1000000000000000ULL`;
  - each end is start + 4 GiB − 1.

  The fields are `struct amdgpu_gmc` members (`amdgpu_gmc.h:292-295`).
- **The register, graphics VMIDs.** `gfx_v10_0.c:5366-5376`, in `gfx_v10_0_constants_init`. For every VMID of the GFX hub's id manager (`id_mgr[AMDGPU_GFXHUB(0)].num_ids`) it selects the VMID through `nv_grbm_select` and writes:
  - `SH_MEM_CONFIG = DEFAULT_SH_MEM_CONFIG` (`:3668-3672`: `ADDRESS_MODE_64`, unaligned, retry all, `INITIAL_INST_PREFETCH` 3);
  - for VMID ≠ 0, `SH_MEM_BASES` with `PRIVATE_BASE = private_aperture_start >> 48` and `SHARED_BASE = shared_aperture_start >> 48`.
- **Which VMIDs those are.** On GC ≥ 10 the GFX hub manages only the VMIDs below `first_kfd_vmid` (`amdgpu_ids.c:652-661`), and gmc10 sets `first_kfd_vmid = 8` (`gmc_v10_0.c:871`). So the graphics VMIDs are 1-7. Every libdrm context, including the host's, runs in one of them. VMID 0 (the kernel's) keeps `SH_MEM_BASES` = 0.
- **The KFD VMIDs 8-15.** `gfx_v10_0_init_compute_vmid` (`gfx_v10_0.c:5199-5218`) writes the fixed `DEFAULT_SH_MEM_BASES` 0x6000 for both fields (`:5174`, `:5210`). KFD later reprograms them per process (`amdgpu_amdkfd_gfx_v10.c:80-92`, `kgd_program_sh_mem_settings`) from the apertures it reports, which are `gmc.shared_aperture_*` / `private_aperture_*` (`kfd_flat_memory.c:364-372`). KFD/ROCm is not used on the box.
- **When it is written.** `gfx_v10_0_constants_init` runs from `gfx_v10_0_hw_init` (`:7518`), which also serves resume (`:7611`) and the reset paths that re-init the IP. So an aperture change made in `gmc_v10_0_early_init` holds after a GPU reset too. That last point is read from the call graph, **not verified** on a reset.
- **Nothing else in the gfx10 path reads them.** `git grep private_aperture\|shared_aperture` over `drivers/gpu/drm/amd` finds, for gfx10, only the lines above and KFD's. There is no MES on gfx10.1 here: `mes_v10_1.c` has no aperture field. amdgpu's CWSR trap handler is KFD's. No uapi reports them: neither `amdgpu_drm.h` nor `amdgpu_kms.c` mentions `SH_MEM`.
- **The field semantics.** `SH_MEM_BASES` (dword offset 0x10aa, `gc_10_1_0_offset.h:2445`) holds `PRIVATE_BASE` in bits 15:0 and `SHARED_BASE` in bits 31:16 (`gc_10_1_0_sh_mask.h:7778-7781`). Each is bits 63:48 of its aperture's start, as `>> 48` above shows. `SH_MEM_CONFIG.ADDRESS_MODE` is bit 0, 0 = 64-bit (`gc_10_1_0_sh_mask.h:7807`, `navi10_enum.h:13678-13681`). So the console's values are:
  - `SHARED_BASE` 0x8000, `PRIVATE_BASE` 0x7000;
  - `SH_MEM_BASES` = **0x80007000**;
  - 64-bit mode, unchanged.

  Exp 0190 matches this. The traversal reads the hardware's `src_shared_base` / `src_private_base` too, and on the box those read 0x2000 / 0x1000, which the title packs as 0x10002000; the console would give 0x70008000 (exp 0190 README, Result). The push's address (lane × 4, 0x80000000) is then inside the 4-GiB shared aperture at offset lane × 4.
- **Not verified:**
  - that the console's `SH_MEM_CONFIG` is also 64-bit mode (assumed: a 32-bit mode has no 0x8000 high dword);
  - that the hardware puts no constraint on the bases beyond lying outside the 48-bit VA range. Both new bases are in the non-canonical hole, as the Linux ones are; no public AMD document was found on this;
  - KFD's comment at `gfx_v10_0.c:5204-5209`, which describes scratch at base + 4 GiB with both bases 0x6000. It contradicts the `>> 48` meaning used for the graphics VMIDs and the box's own reading of 0x1000 / 0x2000 (exp 0190). I take it to be a leftover from the GFX8 layout, **not verified**.

### 9.2 Can userspace change `SH_MEM_BASES` on the stock module?

**No interface does.** It is written only by the kernel, per VMID, under `srbm_mutex` with an SRBM/GRBM VMID select (`gfx_v10_0.c:5364-5380`; KFD's `amdgpu_amdkfd_gfx_v10.c:86-89`). No ioctl, module parameter or sysfs file sets it on the stock module.

A user IB could only reach it with a PM4 register write (`WRITE_DATA` or `COPY_DATA` to a register). Offset 0x10aa lies outside the `SET_SH_REG` / `SET_CONTEXT_REG` / `SET_UCONFIG_REG` windows. Whether the CP firmware refuses such a write from a user IB is a firmware rule, not in the kernel source: **not verified**. `backend/policy/start-state.tsv` calls it "privileged" without a source. Even where it were possible, it would write whichever VMID the GRBM select names at that moment, not reliably our own. So the answer is a kernel parameter.

### 9.3 Patch 0002: `amdgpu.console_apertures`

`backend/kernel-patches/0002-amdgpu-console-apertures.patch`, one file, `gmc_v10_0.c`, +24 −2:
- a module parameter `console_apertures` (int, 0444, default 0), defined in `gmc_v10_0.c` itself, so the patch shares no file with 0001 and applies with or without it;
- in `gmc_v10_0_early_init`, with 1: `shared_aperture_start = 0x8000000000000000`, `private_aperture_start = 0x7000000000000000`, ends + 4 GiB − 1 as before, and one `dev_info` line naming them. With 0: the stock values.

The unchanged `gfx_v10_0_constants_init` then writes 0x80007000 to `SH_MEM_BASES` of VMIDs 1-7 at every hw_init.

Checked on the laptop: `git apply --check` passes on v7.3.4 and on v7.3.4-ogc8, alone and after 0001. **Not built** (on the top's word, when the box is free; 9.6).

What 0002 also moves:
- KFD's reported apertures for gfx10, which follow `gmc.*_aperture_*`. KFD is not used on the box.
- Nothing else in amdgpu (9.1).

### 9.4 What else on the box could depend on the stock positions

- **Mesa 26.2.7** (the box's, `mesa-26.2.7` = b69adc2a, `src/amd` and `src/gallium/drivers/radeonsi` read on the laptop): no aperture position anywhere. No `SH_MEM`, no `src_shared_base` / `src_private_base`, no 0x1000…/0x2000… constant; the only `shared_base` hits are LDS offsets in `radv_nir_lower_ray_queries.c`. ACO uses FLAT for global memory only below GFX9 (`aco_select_nir_intrinsics.cpp:784-799`: GLOBAL from GFX9); on gfx10 global memory uses `global_*`, scratch uses `scratch_*`/MUBUF, LDS uses `ds_*`, so no RADV or radeonsi program builds an aperture address. Vulkan has no generic pointers. **Verified at the source level** for these two drivers.
- **LLVM's AMDGPU backend** (radeonsi's LLVM path, rusticl/OpenCL generic pointers): on targets with aperture registers, an address-space cast reads `SRC_SHARED_BASE` / `SRC_PRIVATE_BASE` from the hardware (`SIISelLowering.cpp:9471-9478` at llvm-project main 12269c83). So it follows whatever the kernel sets. The box's LLVM version was not checked: **not verified** there.
- **BC5's own host:** `BC5_DIRECT_FLAT_APERTURE` (patch 0001 of KytyPlus, `flat_aperture_fix`, on by default for the second title, `{BC5_T2, "BC5_DIRECT_FLAT_APERTURE", "1"}`) rewrites the title's 0x80000000/0x70000000 to 0x20000000/0x10000000. **With `console_apertures=1` that rewrite becomes the bug:** it would move the title's addresses out of the new apertures. The host must turn it off when the parameter reads 1 (9.5). The backend's own programs use no FLAT instructions (`git grep flat_load\|flat_store` under `backend/`, `tools/`: nothing).
- **KFD/ROCm, the CWSR trap handler, debuggers (umr):** not used for titles. umr reads registers and does not care. KFD would follow the gmc values (9.1).
- **The CU unlock and the governor:** they touch `SPI_PG_ENABLE_STATIC_WGP_MASK` and clocks, not `SH_MEM_*`.

### 9.5 The host contract (for exp 0439 / the backend)

- At start the host reads `/sys/module/amdgpu/parameters/console_apertures` once and logs it beside `compute_pin`.
- **Absent or 0:** today's behaviour; `BC5_DIRECT_FLAT_APERTURE` as configured.
- **1:** the apertures are the console's. The host turns `flat_aperture_fix` off for every program and journals that once. An explicit `BC5_DIRECT_FLAT_APERTURE=1` together with `console_apertures=1` is refused with a journal line: the rewrite would break the programs. exp 0439's pair-table fix for chained pieces becomes unnecessary on such a boot, but it stays for the stock module.
- **Any other value, or unreadable:** treated as 0, with one journal line.
- The host never infers the apertures from the kernel version. A cheap cross-check is one dispatch that stores `src_shared_base`'s high half, the test's part R (9.6).

### 9.6 The title-free test

It cannot be written here: the wait-rings kit (exp 0444, `45190a98`) has one fixed hand-encoded program (the IGT buffer-clear probe), and the laptop has no AMDGPU assembler (the VS clang 22 has no amdgcn target). The new program's encodings must come from `llvm-mc -triple=amdgcn -mcpu=gfx1013 -show-encoding` on the box, as exp 0190's did. So it is specified here, for exp 0444's kit, as a new case kind `Aperture` ("A1"):

- **One dispatch, one workgroup of 32 lanes, on the GFX ring.** On the GFX ring a halted wave ends in the kernel's ring reset, which recovered in exp 0189/0190. A compute-ring timeout once took the machine down (F412).
- **Part R (read, always safe):**
  - `s_mov_b64 s[0:1], src_shared_base` and `s_mov_b64 s[2:3], src_private_base`;
  - lane 0 stores s1 and s3 with `global_store_dword` into the job's slot (USER_DATA address as the probe has it).
  - Expected: 0x20000000 / 0x10000000 on the stock module or with `console_apertures=0`; 0x80000000 / 0x70000000 with 1. Whether `src_*_base` reads as the high dword in this form is to be confirmed by the first run, **not verified**.
- **Part L (the title's push, LDS):** each lane:
  - stores `0xA5A50000 | lane` with `flat_store_dword` to the address (lo = lane × 4, hi = 0x80000000), as the title does;
  - after `s_waitcnt`, reads it back with `ds_read_b32` at lane × 4;
  - stores what it read with `global_store_dword` to slot word 16 + lane.
  - The dispatch needs LDS: `COMPUTE_PGM_RSRC2.LDS_SIZE` ≥ 128 bytes.
  - Expected with 1: the fence signals and all 32 words read back `0xA5A50000 | lane`.
  - Expected with 0: the wave is halted (`FATAL_HALT`, `TRAPSTS` EXCP bit 8, exp 0190), the fence never signals, the kit's STUCK path, then the kernel's 10-s job timeout and a GFX ring reset.
- **Part S (private, 0x7000…), second step:** the same through scratch (hi = 0x70000000) needs a scratch setup in the dispatch (`COMPUTE_TMPRING_SIZE`, `RSRC2.SCRATCH_EN`, the scratch base), which the kit does not have. It is specified for later, taking the setup from the backend's compute dispatch path.
- **Order and safety:**
  - Part R runs on any boot.
  - Part L runs **only** when `console_apertures` reads 1, unless `--negative` is given. The negative case is already known (exp 0190: 10,272 halted waves) and costs a ring reset, after which no further run goes on that boot (R55/R60). So it is not part of the default series.
  - A1 runs last on its boot, behind `--submit` as everything in the kit.
- **Verdict:** with 1, part R reads the console's values and part L completes with every word right. That shows the hardware takes the bases and the title's push idiom works unmodified. Then the second title (`BC5_DIRECT_FLAT_APERTURE` off by the contract) and the third (exp 0439's stall) follow, on the maintainer's word.

### 9.7 The second module (pin + apertures), only on the top's word

`kit/build-pin.sh` now takes `PATCH` as a list and derives the expected new parameters from the patches' `module_param_named` lines. `kit/box0443.sh` passes `PATCHES` and `OUT`. Run as before, in a box slot:

```
systemd-run --user --unit=bc5-0443-pinap -p RuntimeMaxSec=<s> \
  --setenv=PATCHES="$HOME/bc5-work/exp0443/kit/0001-amdgpu-compute-pin.patch $HOME/bc5-work/exp0443/kit/0002-amdgpu-console-apertures.patch" \
  --setenv=OUT=$HOME/bc5-work/exp0443/pinap bash ~/bc5-work/exp0443/kit/box0443.sh
```

This needs 0002 copied into `~/bc5-work/exp0443/kit/` first. It writes `~/bc5-work/exp0443/pinap/amdgpu-pin.ko` with its own `PIN`. Both trial scripts work from that directory unchanged, with `TRIAL_PARAMS="compute_pin=1 console_apertures=1 lockup_timeout=10000"`.

### 9.8 Verified / not verified

- **Verified (source, laptop):**
  - where the apertures are set and written, which VMIDs, the field layout, and that they are re-written at every hw_init (9.1);
  - no uapi for `SH_MEM_BASES` (9.2);
  - 0002 applies to both tags, alone and with 0001;
  - Mesa 26.2.7 has no aperture assumption;
  - BC5's rewrite must go off with the parameter;
  - LLVM main reads the aperture registers.
- **Not verified:**
  - the build;
  - that the GPU accepts 0x8000 / 0x7000 bases and the 64-bit mode on the console;
  - the reset path keeping them;
  - whether the CP lets a user IB write `SH_MEM_BASES`;
  - the box's LLVM version;
  - the exact `src_*_base` reading form;
  - part S's scratch setup;
  - the stale KFD comment's meaning.

**Disk trim (2026-11-24 13:31, the top session's task; `kit/trim0443.sh --do`, no root, no lock; BOX-LOCK empty, no emulator):** the three build trees went from 5.5 GB each to 92 MB each. That freed 16.2 GB, and `/var/home` had 37.4 GB free afterwards (25.3 GB before).
- **Removed:**
  - `src/`, the sparse clone of the tag;
  - `stock/` and `pin/`, the two build copies of `drivers/gpu/drm/amd` with their objects;
  - `amdgpu-installed.ko`, a decompressed copy of the installed module.
- **Kept:**
  - both `.ko` files, `PIN`, the `*.modversions` and `*.undef` files, and the build and make logs;
  - each build's own `stock.Module.symvers` and `pin.Module.symvers`;
  - `kernel.config`, kernel-devel's `.config` (ogc10.1 only: the ogc8.1 kernel-devel is no longer installed);
  - `SOURCE` (tag, commit, patch md5s) and `MANIFEST` (md5 of every kept file).
- After the trim `amdgpu-pin.ko` still matches `PIN` in all three: `pin` 9087cd5a (ogc8.1), `pin-ogc10` 59271695, `pinap-ogc10` bd45b8e9.
- **Why the ogc8.1 module is kept:** its build tree is gone, but its module and records stay (92 MB), because the rollback deployment still runs ogc8.1 and could not rebuild it: the box has no ogc8.1 kernel-devel any more.
- **Rebuilding** needs a boot into the same kernel, its kernel-devel and the network: `PATCH="<kit>/0001-... [<kit>/0002-...]" bash kit/build-pin.sh ~/bc5-work/exp0443/<new dir>`, or `box0443.sh` with `BUILDS=`. A rebuild may give a new PIN.

## 10. Compute queues: the console's, the box's, and the cheapest faithful way between them (2026-11-25, laptop; the top session's study for exp 0439)

**Why.** Exp 0439 (`experiments/0439-third-title/README.md` on branch `exp/0439-third-title`, sections ctr439 and xq439) found that the third title uses 56 guest compute queues. 8 of them carry cross-queue `WAIT_REG_MEM` (0, 16, 24, 40, 48, 49, 50, 51), with up to 5 such jobs in flight at once and 4-5 queues busy in steady frames. A GPU-side wait on BC5's 4 libdrm compute indices deadlocked twice (QT2).

**Sources.** All read on the laptop; no box access.
- **K:** Linux `OpenGamingCollective/linux` tag `v7.3.5-ogc2` = `e330c7bafba59d65fc7b732c591e546362f26e40`. That is the box's kernel `7.3.5-ogc2.1.fc45`, as the top session read it today. Sparse clone of `drivers/gpu/drm/{amd,scheduler}` in a scratch folder.
- **A:** AnyPS5 `boykopovar/AnyPS5` `27c88a8d75`, used for facts only.
- **S:** shadPS4 `60c42b9`.
- **R:** RPCSX `e8ae148`.
- Exp 0426 (KFD study, mainline v7.3), and §2, §4 and §8.9 of this record (v7.3.4-ogc8/ogc10).
- Patch 0001 and patch 0002 both apply cleanly to K (`git apply --check`, 2026-11-25).

### 10.1 The console: how many compute queues a title gets

- **56 queue ids.** AnyPS5's `sceAgcDriverSubmitAcb` and `sceAgcDriverSubmitMultiAcbs` accept a queue argument in `[0x20, 0x58)` and reject anything else (`A:core/libs/prx/libSceAgcDriver/Submit/src/Acb.cpp:12-26`). That is 56 ids, and the third title opened exactly 56 (exp 0439 census). AnyPS5's event code gives each compute queue its own event ident, 0x20 + queue id - 1 (exp 0439's record of `A:libSceAgcDriver/Eq/src/Event.cpp`, lines ~80-91).
  - `sceAgcDriverCreateQueue` and `sceAgcDriverDestroyQueue` exist as exports. AnyPS5 stubs them (`A:core/libs/prx/libSceAgcDriver/Export.cpp:13-36`), so no public source gives their arguments. Whether a title opens its queues through them, or how many at once, is **not known**.
- **The PS4 precedent has the same count: 7 pipes x 8 queues = 56.**
  - shadPS4's `sceGnmMapComputeQueue` takes a `pipe_id` below `NumComputePipes = 7` and a `queue_id` below `NumQueuesPerPipe = 8`. It returns `INVALID_PIPE_ID` or `INVALID_QUEUE_ID` otherwise (`S:src/core/libraries/gnmdriver/gnmdriver.cpp:1234-1263`).
  - shadPS4's own comment: "actually 8, but #7 is reserved by system software" (`S:src/video_core/amdgpu/liverpool.h:36-38`).
  - That is 64 hardware queues on the chip, with 56 for the title. Each `(pipe, queue)` pair is a hardware queue the title names itself.
- **The PS5 driver's request names `me`, `pipe`, `queue` and `vqueue`.** The `/dev/gc` ioctl `0xc030810d` ("map compute queue") carries `meId, pipeId, queueId, vqueueId, ringBaseAddress, readPtrAddress, doorbell, ringSize` (`R:rpcsx/iodev/gc.cpp:339-361`). BC5 logs the same fields and does nothing else ("not wired"; the KytyPlus patch 0001, `[bc5-gc] map compute queue me %u pipe %u queue %u vqueue %u`).
  - So the console's own driver binds each guest queue to a named hardware `(me, pipe, queue)`.
  - **The third title's actual values are not read yet.** A grep of a third-title run's log for `[bc5-gc] map compute queue` would give the layout the title asks for. That is a read-only box read for when no run is going; at 18:24 a run held the box, so it was not done.
- **The console's hardware layout: not known from a public source.**
  - The BC-250's GC 10.1.3 has 2 MECs x 4 pipes x 8 queues = 64 compute HQDs (`K:drivers/gpu/drm/amd/amdgpu/gfx_v10_0.c:4763-4775`).
  - 64 HQDs, with 56 for the title, matches the PS4's split exactly. TODO(verify) that the PS5's GPU has the same MEC layout as the BC-250's GC 10.1.3. No source read here states it.
- **What follows for BC5 (inference):** on the console each of the up-to-56 guest queues is its own hardware queue. One queue's `WAIT_REG_MEM` stalls only that queue. Its pipe neighbours share the pipe by time slices.

### 10.2 The box without a driver change

**Why libdrm shows 4: the per-context entity count, not a priority split.**
- `AMDGPU_INFO_HW_IP_INFO` counts every ready compute ring (8 here) (`K:amdgpu/amdgpu_kms.c:465-470`). It then clips the count to `amdgpu_ctx_num_entities[COMPUTE]` (`:594-595`) and reports `available_rings = (1 << n) - 1` (`:632`).
- `amdgpu_ctx_num_entities[AMDGPU_HW_IP_COMPUTE] = 4` (`K:amdgpu/amdgpu_ctx.c:35-46`). The ring index a CS may name is bounded by the same number (`:460-464`), and the context's array by `AMDGPU_MAX_ENTITY_NUM 4` (`K:amdgpu/amdgpu_ctx.h:37`).
- So 0xf means "4 entities per context". It does not mean 4 hardware queues.

**The 8 hardware queues and their two priority sets.**
- The 8 rings are all on MEC1. The kernel creates them queue-major, then pipe-minor (`K:gfx_v10_0.c:4936-4952`). The doorbells are `MEC_RING0..7` = 0x003-0x00A (`K:amdgpu/amdgpu_doorbell.h:186-205`).
- `compute_ring[0]` (comp_1.0.0) is the high-priority ring (`K:amdgpu/amdgpu_gfx.c:195-206`; `gfx_v10_0.c:4706`). The other 7 have the default priority.
- `amdgpu_ring_init` files each ring under `gpu_sched[COMPUTE][hw_prio]` (`K:amdgpu/amdgpu_ring.c:378-382`).
- `num_kcq=-1` means 8, and more than 8 is clamped to 8 (`K:amdgpu_gfx.c:1468-1477`). The box's `amdgpu.num_kcq = -1` therefore gives the 8 rings in debugfs. The KIQ sits on MEC2, as the top session read it.

**What a process can reach, and with what.**
- A normal-priority context: every compute entity load-balances over the **7** default rings (`K:amdgpu_ctx.c:204-258`; the lists at `:228-230`).
- A HIGH or VERY_HIGH context: needs `CAP_SYS_NICE` or DRM master (`amdgpu_ctx_priority_permit`, `K:amdgpu_ctx.c:100-114`). Its compute entities all map to the high set, which holds the one ring comp_1.0.0 (`:116-125`, `:139-164`).
  - The emulator runs as the user (rtkit gives SCHED_RR, not `CAP_SYS_NICE`), so today it has neither.
  - A file capability `cap_sys_nice` on the binary would grant it, but that is a system change and the maintainer's word.
- More contexts give more entities (4 each), but every one of them balances over the same 7 rings.

**Can BC5 pin a guest queue to a chosen ring through the CS interface? No.**
- `amdgpu_ctx_init_entity` pins to one scheduler only for VCN/UVD (`K:amdgpu_ctx.c:247-255`).
- `drm_sched_entity_select_rq` keeps an entity on its ring only while it has queued jobs or an unfinished last job (`K:scheduler/sched_entity.c:575-601`). Otherwise it re-picks `drm_sched_pick_best`: the scheduler with the lowest `score` (`K:scheduler/sched_main.c:958-983`).
- That `score` counts the entities on the run queue (`K:scheduler/sched_rq.c:258-276`, `:301-318`). It is not the work queued.
- So a queue that goes idle and comes back can land on the ring where another queue's job sits in a `WAIT_REG_MEM`. That is exactly the head-of-line case. Exp 0427 measured the re-picks (F845). §2.3 and §2.4 apply unchanged to K.

**Two more stock limits, both module parameters:**
- At most `sched_hw_submission` jobs per ring (default 2) are on the hardware (`K:amdgpu_ring.c:232-255`).
- The job timeout: the box runs `lockup_timeout=10000` (§2.4, §2.6).

**Answer:** without a driver change BC5 reaches 7 hardware compute queues, plus 1 with `CAP_SYS_NICE`, but cannot choose which. The only stock way to pin is `num_kcq=2` (one ring per priority), which gives 2 queues (§2.3).

### 10.3 KFD user queues

**How many hardware queues one process gets.**
- KFD's HQDs are MEC1's queues that amdgpu does not take: `cp_queue_bitmap` is the complement of amdgpu's bitmap, cut to MEC1's 4 x 8 bits (`K:amdgpu/amdgpu_amdkfd.c:192-205`).
- With 8 kernel rings that is **24**, and `max_no_of_hqd = 24` (`K:amdkfd/kfd_device.c:199`). These 24 are shared by every KFD process on the device.
- A process may create up to 1,024 queues (`K:amdkfd/kfd_priv.h:98`).

**Above the free slots: oversubscription.**
- With more active compute queues than HQDs (or more processes than VMIDs per quantum), KFD builds a chained runlist (`K:amdkfd/kfd_packet_manager.c:45-90`).
- The MEC firmware's HWS then time-slices between runlist parts.
- On gfx10 this is HWS, not MES (exp 0426 §1). Whether HWS rotates a queue that sits in a `WAIT_REG_MEM` poll out of its HQD is **not known**: it is firmware behaviour with no public source.
  - If it does, a waiter cannot starve the rest.
  - If it does not, a resident waiter keeps its HQD, and above 24 queues some queue waits for a slot. That can be the waiter's writer, which is the console-incompatible deadlock again.

**Does a stopped queue block others on its pipe?**
- The kernel's own compute MQDs and KFD's both enable the HQD quantum (`K:gfx_v10_0.c:7024-7026`; KFD's v10 MQD, exp 0426 §2).
- So queues on one pipe time-slice. Whether the quantum ends a `WAIT_REG_MEM` poll early is TODO(verify), the same open item as §8.9. It is the one hardware question that decides both this route and the pinned kernel rings.

**What BC5 would need** (exp 0426 §3-§5, still true in K):
- **One GPU address space:**
  - `AMDKFD_IOC_ACQUIRE_VM` on the render-node fd that libdrm uses turns that VM into a compute VM, and the GFX CS keeps working in it (libhsakmt does exactly this; exp 0426 §3).
  - It must be done before any mapping.
  - From then on every page-table update carries a TLB-flush fence. On this chip the KIQ PASID flush times out (exp 0426 §1 and §3.2, from `akandr/bc250-rocm`), so memory reuse needs an out-of-tree patch that rebuilds the runlist.
- **Guest memory and labels:** the same GPU VAs, already mapped through `GEM_VA`. KFD restores only the BOs it knows, so any unpinned GEM BO could be read stale by a KFD queue (exp 0426 §3.3).
- **Completion:** labels, plus KFD events (`RELEASE_MEM` with an interrupt, then `AMDKFD_IOC_WAIT_EVENTS`). There is no `dma_fence`. GFX work on the DRM ring and compute work on KFD queues see the same buffers through the shared VM, and they are ordered only by labels.
- **The fatal difference:** gfx10 KFD has no per-queue reset. `hqd_reset` and `hqd_get_pq_addr` are stubs (`K:amdgpu/amdgpu_amdkfd_gfx_v10.c:1073-1085`, `:1120-1121`). A queue that fails to preempt (a wait that is never met, a page fault) leads to a full GPU reset, which takes this board down (exp 0426 §5).

**The smallest experiment that would prove a cross-queue wait on KFD.** A synthetic tool, `--submit` off by default, no title memory, the maintainer at the box (an unrecoverable hang is possible):
1. Open the render node and run `ACQUIRE_VM` before any mapping.
2. Create 3 PM4 queues: A, B, and C on A's pipe.
3. **A:** `WAIT_REG_MEM` on label L (a GTT BO in the shared VM), then `RELEASE_MEM` writes M = 1.
4. **C:** a run of short dispatches that each bump a counter.
5. **B:** after the host's 50-ms sleep, writes L = 1.
6. **Pass:** M becomes 1, C's counter advances while A waits (so the pipe is not blocked), and no kernel line appears.
7. **Safety:** the host writes L itself if M is not 1 after 1 s, so no wait outlives the test.

**The same test on two pinned kernel rings of one pipe** (patch 0001, indices 0 and 4 = pipe 1) answers the quantum question **without KFD's fatal reset path**. It is §5's title-free test and should run first.

### 10.4 A driver patch for more kernel compute rings

**Patch 0001 (exists, applies to K).**
- `compute_pin=1` pins libdrm index *i* to `gpu_sched[COMPUTE][prio].sched[i % n]` for life.
- It raises the entity count to 8 (§4, §8.9; about 40 changed lines in `amdgpu_ctx.c/.h`, `amdgpu.h` and `amdgpu_drv.c`).
- Result: **7 fixed, independent hardware queues** for the emulator (8 with `CAP_SYS_NICE`). No hardware queue is added; the existing ones become addressable.

**A new patch 0003 for up to 32 kernel rings on MEC1** (not written; what it would touch in K):
1. **Limits:**
   - `AMDGPU_MAX_COMPUTE_RINGS 8` becomes 32 (`K:amdgpu/amdgpu_ring.h:44`; 16 uses size arrays with it, e.g. `compute_ring[]` and `mqd_backup[]`, `amdgpu_gfx.h:120`, `:468`);
   - the `num_kcq` clamp `> 8` becomes `> 32` (`amdgpu_gfx.c:1468-1477`).
2. **Queue acquisition:** `amdgpu_gfx_compute_queue_acquire` already spreads `min(32, num_compute_rings)` queues over MEC1's pipes (`amdgpu_gfx.c:208-236`). `gfx_v10_0_sw_init` already creates one ring per enabled queue (`gfx_v10_0.c:4936-4952`). No change is needed there.
3. **Doorbells: the risky part.** Kernel compute doorbells are `mec_ring0 + ring_id` (`gfx_v10_0.c:4697`), and the Navi10 layout has room for 8 (0x003-0x00A). The MES doorbells follow, then the user-queue range from 0x00D (`amdgpu_doorbell.h:186-205`). 24 more rings need a new layout, and every user of `doorbell_index` must agree with it, including KFD's reserved ranges and the SDMA/VCN entries further down. A collision rings the wrong queue and fails silently.
4. **Entities:** `amdgpu_ctx_num_entities[COMPUTE]` and `AMDGPU_MAX_ENTITY_NUM` go to 32, which makes the context struct larger.
5. **KIQ bring-up:** at init, `amdgpu_gfx_enable_kcq` sends one MAP_QUEUES per ring through the KIQ. TODO(verify) that the KIQ ring has room for 32 (it is sized for at most 8 today).
6. **KFD gets 32 - N HQDs**, 0 at N = 32. That does not matter while BC5 does not use KFD, but ROCm on the same box would lose its queues.
7. **The high ring:** with more rings `compute_ring[0]` stays the only high-priority one, unchanged.
- **Size:** about 60-100 lines over 5-6 files. Upstream has never run `num_kcq > 8`, so the patch would go first through the title-free test of §5 and a boot-time trial.
- **Risks:**
  - doorbell aliasing (silent, and the worst kind);
  - the KIQ ring overflowing at init (fails at probe, but probe is a boot-time event with the trial's fall-back);
  - more MQDs and EOP buffers in VRAM (small);
  - per-ring scheduler threads, 32 instead of 8 (small).
- **Using MEC2 as well** (up to 56-63 queues, the console's count) would also mean moving the KIQ and changing MEC1-only assumptions in acquisition and KFD. That is a much larger patch, not proposed.

**What carrying any patched module costs on this image.**
- **No live reload:** the chip cannot be reset by remove/probe (§8.7). A patched amdgpu must load at boot instead of the stock one, through the blacklist plus an early unit, as pin-once v3 does for one boot.
- **Per kernel:** every image with a new kernel invalidates the module by vermagic. Today's bump from ogc10.1 to 7.3.5-ogc2.1 is the example: both ogc10.1 modules (59271695, bd45b8e9) are now unusable, and pin-once refuses them. Each bump needs:
  - kernel-devel for the new kernel;
  - a rebuild (5 min per module, §8.10);
  - a new PIN.
  At an image every few days this is a recurring step. It is one script run (`box0443.sh`), but it must happen before the first play on the new kernel, or that play runs stock.
- **No layering:** rpm-ostree layering is not allowed, so the module lives under `/var` and the loader unit under `/etc`. A persistent version of pin-once (load the module whenever its vermagic matches, fall back to stock otherwise) is about 30 lines more than v3. It still needs the maintainer at the box for its first boot (the standing rule).
- **Secure Boot / lockdown:** the box's lockdown is `none` (pin-once checks it). If it ever changes, the unsigned module will not load and the fall-back is stock.

### 10.5 Recommendation, cheapest first

| # | Route | Cost | Hardware queues for guest queues | How close to the console |
|---|---|---|---|---|
| 1 | **Stock kernel, waits off the GPU** (today's form: host-side order, exp 0439's xh439) | none | 4 entities on 7 re-picked rings | Far: the waits run on the host, and GPU order is kept by holding. Correct only as far as the host rule is; no deadlock from shared rings. |
| 2 | **Patch 0001, `compute_pin=1`**, plus `sched_hw_submission=8` and a longer compute `lockup_timeout` | Rebuild against 7.3.5-ogc2 (applies cleanly), one boot-time trial with the maintainer, then a persistent loader and a rebuild at each kernel bump | **7 fixed queues** (8 with `cap_sys_nice`) | Close for this title: its 8 wait-carrying queues fit 7 + 1, or 7 if two of them never wait at once. The other 48 queues share rings with non-waiters only. Exact only if every **writer** a waiter needs is off the waiter's ring, which takes a census of writers per label (exp 0439's census records waiters, not writers). |
| 3 | **Patches 0001 + 0003 (up to 32 rings on MEC1)** | 0003 to write (60-100 lines, doorbell layout), its own title-free test, the same boot-time and rebuild costs, KFD left with no HQDs | up to 32 fixed queues | Very close: every queue busy at once (the census: at most 16 at the start, 4-5 in frames) gets its own HQD. Still 32, not the console's 56, but above what the title runs at once. |
| 4 | **KFD user queues** | A second submission path and a compute VM (TLB fences on every map), plus an out-of-tree patch for correct memory reuse on this chip | 24 resident, up to 1,024 time-sliced | Closest in shape (a queue per guest queue, oversubscription as on a console). Unsafe on gfx10: no per-queue reset, so the first unmet wait or page fault takes the box down (exp 0426 §5). Not recommended. |

- **Do next, in order:**
  1. **Measure §5's test first, on route 2's module, before choosing between routes 2 and 3.** Two pinned rings on one pipe, one in `WAIT_REG_MEM`, the other dispatching and writing the label. This answers the one open hardware question (does the HQD quantum pass a polling queue?) and needs no title. It needs the patched module loaded at boot, rebuilt for 7.3.5-ogc2, so it is a maintainer-at-the-box trial.
  2. In parallel on the laptop and from logs:
     - a writer census beside exp 0439's waiter census (for each waited label, which guest queues write it);
     - the third title's `[bc5-gc] map compute queue` lines (read-only), to see which `(pipe, queue)` the console driver asks for.
  3. If the quantum passes a poll and the writers fit, route 2 is enough for the third title. Route 3 is only needed if more than 7 queues must be resident at once.
- **Open, all TODO(verify):**
  - the PS5's MEC layout;
  - what `sceAgcDriverCreateQueue` takes;
  - the HQD quantum against a poll;
  - whether HWS rotates a polling KFD queue;
  - the KIQ ring's room for 32 MAP_QUEUES.

### 10.6 Does a route need a pinned kernel, and what breaks on a kernel bump (2026-11-25, the maintainer's addition)

The maintainer, through the top session: moving the box to an ordinary distribution with a pinned kernel may be considered, **but only as the last option**. So no route is excluded for needing one. A route that needs it ranks last.

**What a kernel bump does on this image.**
- Each new Bazzite image may bring a new kernel. Since 2026-11-22 the box has gone ogc8.1 → ogc10.1 → 7.3.5-ogc2.1.
- Layering is not allowed, so BC5 cannot hold the kernel back on its own.
- An out-of-tree module built for the old kernel then fails the vermagic check. pin-once's checks refuse it, and the box boots the stock amdgpu.

| Route | Needs a pinned kernel? | What breaks on a bump | What keeps it working without pinning |
|---|---|---|---|
| 1. Stock driver, waits on the host | **No** | Nothing of ours. Only upstream behaviour could change (e.g. the entity count or the re-pick rule), which BC5 reads at start (`available_rings`). | Nothing needed. |
| 2. Patch 0001 (`compute_pin`) | **No** | (a) The built module no longer loads (vermagic), so the box boots stock and `compute_pin` is absent. If BC5 then put GPU-side waits on re-picked rings, QT2's deadlock comes back. (b) Rarely, the patch stops applying: it touches about 40 lines of `amdgpu_ctx.c/.h` and `amdgpu_drv.c`, and it applied unchanged to ogc8, ogc10 and 7.3.5-ogc2. | BC5 reads `/sys/module/amdgpu/parameters/compute_pin` at start and falls back to route 1 when it is missing (the §8.6 contract), so a bump costs speed or faithfulness, never a hang. A rebuild per bump: `box0443.sh` (5 min) needs the new kernel's kernel-devel and GCC of the same major version on the host. Both were there for ogc10.1; TODO(verify) for 7.3.5-ogc2.1. A user unit could rebuild on the first boot of a new kernel, and the module would then be used from the next boot. The first boot after each bump is stock. |
| 3. Patches 0001 + 0003 (up to 32 rings) | **Not strictly; in practice it wants one** | As route 2, plus: 0003 changes the doorbell layout and the KIQ bring-up, the code upstream edits most between versions. A clean `git apply` is not enough evidence: each new kernel needs 0003's title-free test again (§5), and a boot-time trial with the maintainer at the box, because a doorbell alias fails silently. | The same fall-back to route 1 at start. But a re-test with the maintainer at each bump every few days is not sustainable, so this is the route a pinned kernel would serve. **Rank it last** among the patch routes unless the box moves to a pinned kernel. |
| 4. KFD user queues | **No for KFD itself (in-tree)**; yes in practice for the memory-reuse patch | The out-of-tree runlist-rebuild patch (exp 0426 §1, from `akandr/bc250-rocm`) has the same vermagic and rebuild cost as route 2, and touches TLB-flush code that changes upstream. Upstream also changes KFD's own behaviour on gfx10 (reset, HWS). | Not recommended in any case (no per-queue reset on gfx10, exp 0426 §5). |
| 5. **A pinned kernel itself** (an ordinary distribution, or a kernel held by other means) | — | — | **The last option** (the maintainer). It removes the per-bump rebuild and re-test for routes 2-4. It also moves the box off Bazzite's image and its updates, with everything set up on the box since October. |

**The order with this added:**
1. Route 1 (today).
2. Route 2 with the start-up fall-back and a rebuild per bump. No pinned kernel is needed.
3. Route 3, only if §5's test shows that 7 queues are not enough, and only if a re-test per bump is accepted.
4. A pinned kernel, as the last option, if route 3 is needed and the re-test per bump is not acceptable.

KFD stays out on safety, not on the kernel question.

## 11. Route 2 prepared for a boot-time trial (2026-11-25; preparation only, nothing loaded)

The top session accepted §10 (219e3f20, 0762f7f2) and asked for route 2 (patch 0001, pinned compute queues) to be made ready for a boot-time trial. The maintainer will add a remote power plug: the box powers on by itself when power returns. Once the plug is proven, a trial no longer needs him at the box, so the loader must end every failure in a stock boot.

Box access for this section: one read-only check at 18:36, with BOX-LOCK empty and no emulator (§11.2). Nothing else.

### 11.1 One-boot arming: pin-once v3.1

**Where everything lives.** No image change and no layering. All of it is removed by `sudo bash pin-once.sh disarm`, which keeps only the logs:

| What | Where |
|---|---|
| The module, its PIN, its parameters, the boot script | `/var/lib/bc5-pin-once/` (root, 700): `amdgpu-pin.ko`, `PIN`, `params`, `pin-once-boot.sh` |
| **The arm file** | `/var/lib/bc5-pin-once/armed` |
| Two units | `/etc/systemd/system/bc5-pin-once.service` (runs `boot`, only with `bc5.pin_once=1` on the kernel line), `/etc/systemd/system/bc5-pin-once-cleanup.service` (`cleanup` at every boot, `stop` at every shutdown) |
| The one-shot GRUB entry | `/boot/loader/entries/bc5-pin-once.conf`: a copy of the booted entry with `version 999`, so it sorts first and is the default, plus `rd.driver.blacklist=amdgpu modprobe.blacklist=amdgpu bc5.pin_once=1` |
| The fall-back counter | `/boot/grub2/grubenv`: `boot_success=0 boot_counter=1`, read by the box's greenboot block (§8.10) |
| Logs | `/var/log/bc5-pin-once/` |

**What v3.1 changes against v3** (`kit/pin-once-boot.sh`, md5 `e72bf54c`; `pin-once.sh` is unchanged, `05959325`):
1. **The arm file decides.** `boot` loads the patched module only if `armed` existed when it started. It removes `armed` before anything risky. Without the arm file it loads the stock amdgpu.
2. **New order in `drop`:** first `armed`, then `boot_counter`, then the entry, each followed by `sync`.
   - v3 removed the entry first. A power cut right after that left counter 0 with the entry gone, and GRUB's `default=1` was then the **older** deployment: stock, but the wrong image.
3. **`stop`** sets the counter again only while both the entry and the arm file exist, so a half-dropped entry never gets its counter back.
4. **`cleanup`** also drops when only the arm file is left.
5. **The 8-thread deferral** happens only when armed.

**The order of operations on the pin boot, and why a failure at each point ends stock.** It starts with the entry at index 0, `armed` present, and `boot_counter=1`, `boot_success=0` in grubenv.

| # | Step | If power is cut, or the box hangs, right after this step |
|---|---|---|
| 0 | GRUB: counter 1 → 0, saved; boots entry 0 (the pin entry; amdgpu blacklisted for the initramfs and for modprobe) | The kernel or initramfs dies before userspace: on the next boot counter 0 and `boot_success` 0 make GRUB pick `default=1` = ostree-3 (the newest deployment), **stock**. Its `cleanup` removes the arm file, the counter and the entry. |
| 1 | `cleanup` unit: this is the pin boot, it does nothing; `boot` unit starts | as 0 |
| 2 | `boot` notes `ARMED=1`; `rm armed; sync` | Counter 0, entry present: the next boot is `default=1` = ostree-3, **stock**; `cleanup` drops the rest. (Stand-in S6.) |
| 3 | `grub2-editenv unset boot_counter; sync` | No counter: the next boot is entry 0 = the pin entry again, but `boot` finds no arm file and loads the **stock** amdgpu, then removes the entry. (Stand-in S7.) |
| 4 | `rm` the entry; `sync` | Every later boot is entry 0 = ostree-3, **stock**. |
| 5 | Checks: arm file gone, module md5 = PIN, vermagic = `uname -r`, lockdown off; any refusal loads the stock module | as 4 |
| 6 | `insmod amdgpu-pin.ko` (the kernel line's `amdgpu.*` plus `compute_pin=1`), with a 120-s guard: sysrq-b if insmod does not return | A hang in the probe or later: the watchdog, sysrq-b or the power plug restarts the box, and the next boot is **stock** (as 4). |
| 7 | The display manager and GPU units start after the unit; the session runs on the pinned module | as 4: the next boot is stock |

- The **deferral** (fewer than 16 threads on a cold pin boot) is the only path that keeps the arm. It does so once, before step 2. It sets `boot_counter=1` again and loads stock, so that bc250-8core-autoreboot's warm reboot can bring the pin boot back with 8 cores. A second cold boot goes ahead.
- **The power plug's case:** an off/on at any moment is one of the rows above. None of them boots the patched module a second time, because the arm file is gone from step 2 on.
- **Stand-in** (`kit/standin-pin-once.sh`, laptop, stubbed tools, the box's GRUB block simulated; `raw/pin-once-v31-standin-20261125.txt`). S0-S5 as v3. **S6** (cut after step 2) and **S7** (cut after step 3) both end on ostree-3, stock, with nothing left armed.

### 11.2 The rebuild for 7.3.5-ogc2.1

**The kernel-devel TODO is settled.** Read-only, 2026-11-25 18:36, BOX-LOCK empty and no emulator:
- `kernel-devel-7.3.5-ogc2.1.fc45` and `kernel-devel-matched` are part of the image (rpm), with `.config` and `Module.symvers` in `/usr/src/kernels/7.3.5-ogc2.1.fc45.x86_64`. `/lib/modules/$(uname -r)/build` points there.
- Kernel and host GCC are both 16.2.1. Lockdown `[none]`.
- The image is 45.20261123.1, idle (nothing staged).
- The installed amdgpu's vermagic is `7.3.5-ogc2.1.fc45.x86_64 SMP preempt mod_unload`.
- 25 GB free on `/var/home`.
- Nothing needs a container. (The image does carry the maintainer's own layered packages `cyan-skillfish-governor-smu` and `umr`; we add none.)

`build-pin.sh` derives the tag `v7.3.5-ogc2` from `uname -r`. That tag is `e330c7ba`, and patch 0001 applies to it (§10).

**The build-only slot** (no root, no load; only when exp 0439 does not hold the box, on the top's GO):
1. Copy the kit to `~/bc5-work/exp0443/kit/`: `pin-once-boot.sh` v3.1, `pinwait.c` and `standin-pin-once.sh` are new or changed. The box's copies are older; `pin-once.sh` is still v3.
2. Build:
   `LOCK=none BUILDS=pin-735ogc2:0001-amdgpu-compute-pin.patch systemd-run --user --unit=bc5-0443-pin -p RuntimeMaxSec=2400 bash ~/bc5-work/exp0443/kit/box0443.sh`
   That is `facts-pin.sh`, then `build-pin.sh` on the host: about 5 min of all cores, plus the facts (18 min on 2026-11-23), about 5.5 GB during the build.
3. **Output:** `~/bc5-work/exp0443/pin-735ogc2/` with `amdgpu-pin.ko`, `PIN` and `build-pin.log`, and copies of `pin-once.sh` and `pin-once-boot.sh` from the kit. The PIN and vermagic also go to `~/bc5-work/exp0443/status`.
4. `bash ~/bc5-work/exp0443/kit/trim0443.sh --do pin-735ogc2` brings it to about 92 MB (§8.10).
5. The test program, on the host: `gcc -O2 -Wall -o ~/bc5-work/exp0443/pinwait ~/bc5-work/exp0443/kit/pinwait.c $(pkg-config --cflags --libs libdrm_amdgpu)`. TODO(verify) that the host has `libdrm-devel`; if not, build it in the `fedora` distrobox, which only compiles it. It runs on the host.
6. **If the headers were ever missing on a later image,** without layering: extract the matching `kernel-devel` rpm into `~/bc5-work` (`rpm2cpio | cpio -id`) and pass `KDIR=` to `build-pin.sh`. Or build in a Fedora toolbox with that rpm installed. The GCC major must equal the kernel's either way (`build-pin.sh` step 2 refuses otherwise).

### 11.3 BC5's side: `BC5_0443_PIN`, a diff for exp 0439's private build (not applied)

`kit/p443-bc5-side.diff` (md5 `4cc1a945`) is against branch `exp/0439-third-title` at `f31de7f1`: `backend/include/bc5/direct.hpp`, `backend/src/direct.cpp`, and `src/libs/bc5LleAgc.cpp` as `0001-bc5-lle-agc.patch` creates it. It applies with `git apply --check` to the three files extracted at that commit. **It has not been compiled.**
- **Backend:**
  - `kComputeRings` 4 → 8 (array sizes), plus a new `kStockComputeRings = 4`.
  - `kSlots` 128 → 32 + 8 x 24, so each compute ring keeps its 24 job slots. The slots of unused rings are not used, so memory grows only with use.
  - `next_comp` gets 8 entries.
  - The other `kComputeRings` users (dependencies, `wait_idle`, the su436 locks and counters) only size arrays or loop over them, and are correct at 8.
- **Host (`bc5LleAgc.cpp`):** a new `p443_pinned()` and two changed lines in `w428_rings()`.
  - **`BC5_0443_PIN=1` (default off)** reads `/sys/module/amdgpu/parameters/compute_pin` once at start, with a log line except in lean.
  - **Only if it reads `1`:** with `BC5_DIRECT_ACB_RINGS` > 0, the acb rings become 7, the normal-priority pinned indices 0-6 (index → hardware queue as §8.9's table).
  - **Otherwise (switch off, parameter absent or 0):** at most the stock 4. The fifth index would be `EINVAL` on a stock kernel, so `kStockComputeRings` clamps it.
- **The fall-back is the host form exactly as today.** `p443_pinned()` is the one question any code asks before it keeps a cross-queue `WAIT_REG_MEM` on the GPU. Exp 0439's XQ / RING_BIND switches would call it; the diff does not touch them, because they live in 0439's private generator (`k439/mkxq439.py`), not in the shared patch.
- **The queue → index rule** is w428's, unchanged:
  - every guest queue starts on index 0;
  - a queue that reaches 256 acbs moves once, after a drain, to the next index of the rotation 1, 2, … 6, 0.
  - With 7 indices the third title's 5 busy queues get indices 1-5 of their own. Index 0 keeps the cold queues.
  - TODO for exp 0439: check that its RING_BIND rule does not assume 4 (a literal 4 or `% 4`).

### 11.4 The title-free test first: `kit/pinwait.c`

**What it proves.** Whether a hardware compute queue stuck in a `WAIT_REG_MEM` poll stops another queue on the **same pipe**. This is the HQD-quantum question of §8.9 and §10.3, and the one that decides whether 7 pinned rings are enough. It also shows that pinning holds: the indices land on the rings of §8.9.

**The program** (C, libdrm_amdgpu, md5 `ce0e98ca`; syntax-checked on the laptop with clang against stub headers, not compiled against libdrm):
- **Refusals:** it refuses unless `compute_pin` reads `1` and `available_rings` is 0xff (the patched module).
- **Default:** a dry run that prints the IBs; it needs `--submit` to submit (CLAUDE.md rule 5).
- **Buffers:** one context, one GTT label buffer (L, M, C) and one IB buffer.
- **Packets:** only `WRITE_DATA` (memory, `WR_CONFIRM`) and `WAIT_REG_MEM` (memory, equal), encoded as the kernel's own ring tests do (cited in the file). No shader and no title memory.
- **The queues:**
  - **A**, index 0 (comp_1.1.0, pipe 1): waits for L == 1, then writes M = 1;
  - **C**, `--arm same`: index 4 (comp_1.1.1, A's pipe); `--arm other`: index 1 (comp_1.2.0, the control);
  - **B**, index 2 (comp_1.3.0): writes L = 1.
- **Sequence:**
  1. A, then 20 ms later C. C must end within 500 ms while A still waits.
  2. Then B; A must end within 500 ms.
  3. If either is late, the CPU writes L = 1 itself, which ends A's wait, and everything is waited for at most 3 s more.
  - The whole run is bounded at about 4.5 s, under the box's `lockup_timeout=10000`. So no outcome of the test itself makes a ring time out.
- **Results:**
  - **exit 0 PASS:** C ran beside the waiting A;
  - **exit 1 C BLOCKED:** C ran only after the release, so a polling queue does block its pipe neighbour, and the queue map must keep waiters off shared pipes (at most 4 waiters, one per pipe);
  - **exit 3 STUCK:** a job did not end even after the release;
  - **exit 2:** refused.

**The run** (privileged steps by the top session, on its word):
1. `--arm other` (the control), then `--arm same`, each once.
2. Before and after each run, `sudo cat /sys/kernel/debug/dri/0/amdgpu_fence_info`. The emitted fence counts must rise exactly on comp_1.1.0, comp_1.3.0 and comp_1.2.0 (other) or comp_1.1.1 (same). That proves the pinning.
3. The journal is streamed as with every GPU run.

**Expected kernel lines:** the module's ordinary amdgpu probe lines at boot, the same as with the stock module (compute_pin adds none), and **no amdgpu line during the test** (no `ring ... timeout`, no reset, no page fault).

**Stop rule (R55):** a kernel line from amdgpu during the test, or exit 3, ends GPU work on that boot. The next boot is stock anyway, because nothing is armed any more. Exit 1 is a result, not a fault: record it and stop the series there.

### 11.5 The trial, in order (each step on the top's word; it does the privileged steps)

1. **Preconditions:**
   - the top holds BOX-LOCK, no emulator runs;
   - `rpm-ostree status` shows no staged deployment;
   - the power plug proven, or the maintainer at the box;
   - the build of §11.2 done, with its PIN noted.
2. `sudo bash ~/bc5-work/exp0443/kit/pin-once.sh check ~/bc5-work/exp0443/pin-735ogc2`: every check passes (`05959325`, plus `pin-once-boot.sh` `e72bf54c` beside it).
3. `sudo bash … arm …`, then right after, `sudo systemctl reboot` (warm).
4. After the boot: `pin-once.sh status` must show this boot as the PIN boot, `compute_pin=1`, the entry and the arm file gone, and no counter. `sudo dmesg | grep -i amdgpu` must look like a stock boot's.
5. `pinwait` dry run, then `--submit --arm other`, then `--submit --arm same`, with `amdgpu_fence_info` before and after each (§11.4).
6. `sudo systemctl reboot`: the next boot is stock by itself. Then `sudo bash pin-once.sh disarm` removes the units and `/var/lib/bc5-pin-once` (logs kept).
- **Any hang, at any step:** the power plug or the watchdog, and the next boot is stock (§11.1).

**From exp 0439** (the top asks that session once its runs end): a writer-per-label census, and the `[bc5-gc] map compute queue` lines.

### 11.6 The build slot of 2026-11-25 18:48-18:54, and the trial's privileged commands

**Build** (the top's GO; `box0443.sh` with `LOCK=claim` and `UNTIL=19:03`; `FACTS=0`, a new switch that skips `facts-pin.sh`'s 18 minutes):
- BOX-LOCK was empty and no emulator ran. Claimed 18:48:39, released 18:53:48 (BOX-QUEUE lines).
- `pin-735ogc2`: source `v7.3.5-ogc2` = `e330c7ba`, host GCC 16.2.1. **Every check `ok`**: vermagic, depends, firmware list, imported CRCs against `Module.symvers`, stock = installed, and parameters = installed + `compute_pin`.
- **PIN `c0f3f9a782ff6d6f9f94b9586c1722b6`**, vermagic `7.3.5-ogc2.1.fc45.x86_64 SMP preempt mod_unload`.
- The directory carries `pin-once.sh` `05959325` and `pin-once-boot.sh` `e72bf54c` (v3.1).
- Trimmed to 92 MB with `trim0443.sh`; 21.9 GB free afterwards.
- **`pin-once.sh check` without root: no refusal.** Two items UNREAD without root (grub.cfg, grubenv). Booted entry ostree-3 is first, `/boot` is ext4 rw, 16 threads, md5 = PIN, vermagic = `uname -r`. Notes on bc250-8core-autoreboot and greenboot as in §8.10.

**pinwait: not built.** The host has no `libdrm-devel`: there is no `libdrm_amdgpu.pc`, and no `/usr/include/libdrm/amdgpu.h`. Only the runtime `libdrm_amdgpu.so.1` is installed. Under the host-native rule it was not built in a distrobox.
- **Option, for the top's word:** put libdrm 2.4.134's public headers (`amdgpu.h`, `amdgpu_drm.h`, `drm.h`, `drm_mode.h`; MIT, the same version as the installed library) into `kit/libdrm-include/`. Then build on the host with `gcc -O2 -Wall -Ikit/libdrm-include -o pinwait pinwait.c /usr/lib64/libdrm_amdgpu.so.1`. That needs no package, but it is a new vendored header set (CLAUDE.md: ask before a new dependency).

**The privileged commands of §11.5, in order.** Each is run by the top session. Every path is on the box, and `K=~/bc5-work/exp0443/kit`, `P=~/bc5-work/exp0443/pin-735ogc2`.

| # | Command | What it changes | Undo |
|---|---|---|---|
| 1 | `sudo bash $K/pin-once.sh check $P` | Nothing (read-only; now also reads grub.cfg and grubenv) | none needed |
| 2 | `sudo bash $K/pin-once.sh arm $P` | Creates `/var/lib/bc5-pin-once/` (`amdgpu-pin.ko`, `PIN`, `params`, `pin-once-boot.sh`, `armed`) and `/var/log/bc5-pin-once/`. Writes and enables `/etc/systemd/system/bc5-pin-once.service` and `bc5-pin-once-cleanup.service` (links in `multi-user.target.wants`). Writes `/boot/loader/entries/bc5-pin-once.conf` (version 999, the default). grubenv gets `boot_success=0 boot_counter=1`. No image change. | `sudo bash $K/pin-once.sh disarm`: removes the entry, our counter, both units and `/var/lib/bc5-pin-once`; keeps the logs. A failed arm undoes itself. |
| 3 | `sudo systemctl reboot` | A warm reboot into the pin entry. On that boot the unit removes the arm file, the counter and the entry, each synced, then loads `amdgpu-pin.ko` with `compute_pin=1` | Any hang: the power plug or the watchdog, and the next boot is stock (§11.1) |
| 4 | `sudo bash $K/pin-once.sh status` | Nothing (read-only). Expect: this boot the PIN boot, `compute_pin=1`, entry none, grubenv without `boot_counter`, and the boot log | — |
| 5 | `sudo dmesg \| grep -i amdgpu \| tail -60` | Nothing. Expect the same probe lines as a stock boot, and no error | — |
| 6 | `sudo ls /sys/kernel/debug/dri/` then `sudo cat /sys/kernel/debug/dri/<N>/amdgpu_fence_info > ~/bc5-work/exp0443/fence-<arm>-<before\|after>.txt` | Nothing (read-only). `<N>` is the amdgpu device's directory (debugfs is root-only, so the name is not read yet) | — |
| 7 | `~/bc5-work/exp0443/pinwait --submit --arm other`, then `--arm same` (**no sudo**), each between two reads of step 6 | GPU jobs on four pinned rings for about 4.5 s at most (§11.4) | R55: any amdgpu kernel line, or exit 3, ends GPU work on this boot |
| 8 | `sudo systemctl reboot` | Back to stock (nothing armed any more) | — |
| 9 | `sudo bash $K/pin-once.sh disarm` | Removes both units and `/var/lib/bc5-pin-once` (the entry and the counter are already gone); keeps `/var/log/bc5-pin-once` | — |

Step 7 needs `pinwait` built (above). Without it, steps 1-6, 8 and 9 still test the loader and the pinned module on a real boot.

## 12. Why 32 queues and not 64, and whether the console's 56 are reachable (2026-11-25, laptop; source K = v7.3.5-ogc2 `e330c7ba`)

**The chip has 64 compute HQDs:** `num_mec = 2`, `num_pipe_per_mec = 4`, `num_queue_per_pipe = 8` for GC 10.1.3 (`K:amdgpu/gfx_v10_0.c:4763-4775`). Five things in the source keep the kernel's compute rings and KFD on the first MEC.
1. **Queue acquisition is written for MEC1.** `amdgpu_gfx_compute_queue_acquire` sets bits for `i < max_queues_per_mec = min(4 x 8, num_compute_rings)`, and the comment says "make queues evenly cross all pipes on MEC1 only" (`K:amdgpu/amdgpu_gfx.c:208-236`). Bit numbering is mec x 32 + pipe x 8 + queue (`:50-61`), so `i < 32` never reaches MEC2.
2. **The ring count is capped at 8:** `num_kcq` above 8 is clamped to 8 (`amdgpu_gfx.c:1468-1477`), and `AMDGPU_MAX_COMPUTE_RINGS 8` (`amdgpu_ring.h:44`).
3. **KFD is cut to MEC1 on purpose:** `last_valid_bit = 1 /* only first MEC can have compute queues */ * pipes * queues` (`K:amdgpu/amdgpu_amdkfd.c:201-205`).
4. **MEC2 already holds the driver's own control queues.**
   - **The KIQ** is acquired from the top bit down. It skips MEC2 pipes 2 and 3 with the comment "Using pipes 2/3 from MEC 2 seems cause problems" and takes queue 0 only (`amdgpu_gfx.c:273-302`). It lands on MEC2 pipe 1 queue 0, which is the box's debugfs reading (the top session, today).
   - **KFD's HIQ** is `KFD_CIK_HIQ_PIPE 4`, `KFD_CIK_HIQ_QUEUE 0` (`K:amdkfd/kfd_priv.h:90-91`), i.e. global pipe 4 = MEC2 pipe 0 queue 0 (`kfd_device_queue_manager.c:4007`).
5. **Doorbells:** the Navi10 layout has exactly 8 kernel compute doorbells, `MEC_RING0..7` = 0x003-0x00A, followed by MES and the user-queue range (`K:amdgpu/amdgpu_doorbell.h:186-205`; a ring's doorbell is `mec_ring0 + ring_id`, `gfx_v10_0.c:4697`).

**What already supports MEC2** (so a patch would not be fighting the hardware path):
- **Firmware:** `cyan_skillfish2_mec2.bin` is requested and used when present (`gfx_v10_0.c:262`, `:4268-4277`). On the box it is a symlink to `cyan_skillfish2_mec.bin.xz` (read-only `ls /lib/firmware/amdgpu`, 2026-11-25 18:5x). MEC2 runs the same microcode as MEC1, and the KIQ already runs on it.
- **Halt and unhalt:** `gfx_v10_0_cp_compute_enable` halts or releases ME1 and ME2 together (`gfx_v10_0.c:6613-6650`).
- **`MAP_QUEUES`** encodes the engine: `PACKET3_MAP_QUEUES_ME(ring->me == 1 ? 0 : 1)` (`gfx_v10_0.c:3752-3754`). A ring with `me = 2` is mapped on MEC2.
- **`SET_RESOURCES`'** queue mask is 64 bits and covers both MECs (`amdgpu_gfx.c:750-763`).
- **The KIQ ring** is 1024 dwords (`amdgpu_gfx.c:336`). A MAP_QUEUES is 7 dwords (`gfx_v10_0.c:3881`), so 56 rings need 392 + SET_RESOURCES. This settles §10.4's KIQ TODO: it fits.
- **Ring creation** loops over all MECs (`gfx_v10_0.c:4936-4952`).
- **The EOP interrupt** index includes `(me - 1) x pipes` (`:4702-4704`), and the MEC2 pipe 0-3 EOP interrupt states are handled (`:9175-9184`).
- **The EOP buffer** is sized by `num_compute_rings` (`gfx_v10_0.c:4430`).

**How many queues a kernel patch could reach:**

| Where | HQDs | Taken | Free for kernel rings |
|---|---|---|---|
| MEC1, pipes 0-3 | 32 | none (today 8 of them are the kernel rings) | 32 |
| MEC2, pipes 0-1 | 16 | KIQ (pipe 1 q 0); HIQ (pipe 0 q 0) while KFD is initialised | 14 |
| MEC2, pipes 2-3 | 16 | none, but upstream's KIQ code avoids them: "seems cause problems", no detail | 16, risk unknown |

- **Without MEC2 pipes 2-3: 46** (32 + 14).
- **With them: 62.**
- The console's 56 lies between, so **56 needs MEC2 pipes 2-3**, or KFD and its HIQ disabled plus 10 of the 16 queues on pipes 2-3.

**What the patch would touch** (§10.4's list, extended to MEC2):
- **Acquisition:** a policy over both MECs that skips the KIQ's and HIQ's bits;
- **Limits:** the `num_kcq` clamp and `AMDGPU_MAX_COMPUTE_RINGS` to 56-62;
- **Entities:** `AMDGPU_MAX_ENTITY_NUM` and the compute entity count to the same;
- **Doorbells:** a new doorbell layout with room for 56-62 kernel compute doorbells. This is the risky part, as in §10.4;
- **KFD:** its bitmap is then empty. Better, KFD off (no HIQ on MEC2 pipe 0) while the patch is loaded.
- The EOP buffer, interrupt and MAP_QUEUES paths need no change (above).
- **Size:** about 100-150 lines.

**Is 56 reachable on this hardware? Not known.**
- The firmware, the packets and the interrupts all support MEC2 compute queues.
- But no upstream configuration has ever run compute rings on MEC2, and upstream's only note on MEC2 pipes 2-3 is the KIQ comment's "seems cause problems".
- **What would settle it:** the patch above in a test build, then a title-free test that maps one ring on each MEC2 pipe (0-3) and runs pinwait's `WRITE_DATA` / `WAIT_REG_MEM` jobs on each, at boot, under the trial rules of §11 (R55; the next boot stock).
  - 46 queues (no MEC2 pipes 2-3) is the safer first goal and covers what the third title runs at once (§10.5).
  - 56 one-to-one depends on that test of pipes 2-3.
- **Not a reason by itself:** the PS4's "8 pipes, #7 reserved by system software" (§10.1) suggests the console also keeps one pipe for its system. Which pipe that is on the PS5, and whether it is MEC2's, is not known.

**pinwait built (2026-11-25, the top's GO; a short slot):**
- Our own BOX-LOCK line was held for the compile only, then released (BOX-QUEUE lines). No emulator was running.
- **Headers:** the same libdrm headers the host-native backend build compiles against. `backend-ubuntu/compile_commands.json` names `-isystem ~/bc5-toolchain/sysroot-0097b8a0adb4/usr/include/libdrm`, which holds `amdgpu.h`, `amdgpu_drm.h` and `drm.h`. Nothing new was vendored, and the shared build was only read.
- **Command:** `gcc -O2 -Wall -Wextra -std=gnu11 -isystem <that path> -o ~/bc5-work/exp0443/pinwait kit/pinwait.c /usr/lib64/libdrm_amdgpu.so.1`, which links the installed libdrm 2.4.134.
- **Result:** rc 0, no warnings. Binary md5 `47f005c9` (source `ce0e98ca`). `ldd` resolves `libdrm_amdgpu.so.1` and `libdrm.so.2` from `/usr/lib64`.
- **Dry run on the stock boot:** "compute_pin absent … REFUSED", exit 2, as designed. The IB listing therefore shows only on the pin boot, where step 7 runs it first.

## 13. The first trial booted stock: blscfg orders entries by file name (2026-11-25 19:05; fixed in pin-once v3.2)

**What happened** (the top session's record):
- `check` and `arm` passed at 19:05, and the entry `bc5-pin-once.conf` was written with `version 999`.
- The warm reboot came up at 19:06:01 on `ostree-3`, without `bc5.pin_once=1`. The cleanup unit then removed the arm file, the counter and the entry.
- Stock and safe, with 0 GPU lines.

**Why.** The order is decided by Fedora's blscfg, from grub2 dist-git `src.fedoraproject.org/rpms/grub2` `ea8e937` (2.12-88; the box runs 2.12-83, and the changelog for 83-88 has no blscfg change), `0017-blscfg-add-blscfg-module-to-parse-Boot-Loader-Specif.patch`:
- `bls_add_entry` keeps the list newest first by `bls_cmp` (patch lines 416-480).
- `bls_cmp` is `split_cmp(filename without ".conf", has_name=1)` (`:384-429`). `split_package_string` (`:341-380`) cuts the name into name-version-release at the last two `-`. Then the rpm-style `vercmp` (`:204-330`) compares name, then version, then release.
- **The `version` key is not used.** An entry that compares equal to one already listed is dropped (`:453-455`).
- `bc5-pin-once` splits to name `bc5`, and `ostree-3` to name `ostree`. `vercmp("bc5", "ostree")` is −1, so the pin entry was listed **last** (entry 3). GRUB's default 0 was ostree-3: that is reading (a).
- **What that did to §11.1's fall-back:** with the old name, `default=1` would have been **ostree-2**, the older deployment, and not the newest. It never came into play: the counter went 1 → 0 with default 0.

**The fix (v3.2):**
- **The entry is renamed `zzz-bc5-pin-once.conf`.** It splits to name `zzz-bc5`, and `vercmp("zzz-bc5", "ostree")` is +1, so it is listed first and ostree-3 second. §11.1's table holds as written.
- `pin-once.sh` has `bls_order`, a Python port of `vercmp` / `split_package_string` / `split_cmp` / the insert order, with a 12-case selftest (`pin-once.sh order selftest`).
- **`check` and `arm` now refuse unless**, by that order:
  - the booted entry is entry 0 today;
  - with the pin entry added, the pin entry is 0 and the booted entry 1;
  - no two entries compare equal;
  - the selftest passes.
- `arm` verifies the order again after writing the entry.
- `disarm` also removes an entry left under the v3.1 name.
- `order` runs without root.
- `pin-once-boot.sh` names the same entry.

**Checked:**
- On the box (read-only, as the user), `pin-once.sh order` gives ostree-3, -2, -1. With the new name added: zzz-bc5-pin-once, ostree-3, -2, -1. With the v3.1 name added: ostree-3, -2, -1, bc5-pin-once, which matches what GRUB did at 19:06.
- `check pin-735ogc2` as the user: no refusal, the two root-only items UNREAD.
- **Stand-in** (`kit/standin-pin-once.sh`, its GRUB now using `pin-once.sh order`; `raw/pin-once-v32-standin-20261125.txt`):
  - S1 boots `zzz-bc5-pin-once.conf` as default 0, loads the pin build, and later boots are ostree-3;
  - S2 and S6 fall back to default 1 = ostree-3;
  - S3 defers once, then loads;
  - S7 loads stock with no arm file;
  - S8 refuses when another entry would sort first;
  - S9's selftest is ok.

**md5s on the box** (`kit/` and `pin-735ogc2/` alike): `pin-once.sh` `33f78edb`, `pin-once-boot.sh` `d23156ce`. The module is unchanged: `c0f3f9a7` = PIN.

## 14. Attempt 2 (v3.2, boot 19:18:24): the pin boot came, SELinux denied the insmod; fixed in pin-once v3.3

**What happened** (the top session's record):
- The kernel line had `bc5.pin_once=1` and both blacklists.
- At 19:18:37 the arm file, the counter and the entry were removed (§11.1, steps 2-4).
- At 19:18:38 `insmod /var/lib/bc5-pin-once/amdgpu-pin.ko …` failed with "Permission denied": `AVC denied { module_load } … scontext=system_u:system_r:kmod_t:s0 tcontext=system_u:object_r:var_lib_t:s0 tclass=system permissive=0`.
- The stock path loaded amdgpu at 19:18:52.
- Desktop up, 0 timeout or reset lines, nothing left armed. The fall-back worked as designed.

**The rule, from the box's loaded policy** (`/etc/selinux/targeted/policy/policy.35`, read with `python3` setools on the box, which has no `sesearch`, 2026-11-25 ~19:20):
- `allow kmod_t modules_object_t:system module_load;` is the only file type kmod_t may load from. (`can_load_kernmodule` has the same rule under `secure_mode_insmod`, which is False.)
- The stock module is `system_u:object_r:modules_object_t:s0`. `matchpathcon` gives `var_lib_t` for our copy under `/var/lib`, and `modules_object_t` for `/usr/lib/modules/*`. SELinux is Enforcing.
- The sudo shell (unconfined) may relabel to it: `allow files_unconfined_type file_type:file { … relabelto … }`.

**v3.3** (no `setenforce`, no policy module, no fcontext rule):
- **arm**, when SELinux is enforcing, runs `chcon --reference=$(modinfo -n amdgpu)` on the installed copy, so it gets the stock module's full context. It checks that the type took, and otherwise undoes itself. The label is an xattr that lives until a relabel.
- **check** refuses when SELinux is enforcing and:
  - `/.autorelabel` exists (the next boot would relabel and drop it);
  - `chcon` is missing;
  - the stock module is not `modules_object_t` (that is, the rule above no longer applies).
- **The boot script** logs the copy's label before `insmod`. If the type is not `modules_object_t` it takes the stock path, because the load would be denied.
- **Stand-in** (`raw/pin-once-v33-standin-20261125.txt`): S0-S9 as v3.2, and refusals only in S5 and S8.
  - **S10** (enforcing): arm labels the copy, the boot checks it and loads the pin build.
  - **S11:** the label is lost before the boot, so the stock path runs.
  - **S12:** chcon fails, so arm undoes itself.
- **md5s on the box** (`kit/` and `pin-735ogc2/` alike): `pin-once.sh` `348bceea`, `pin-once-boot.sh` `f0461086`. The module is unchanged (`c0f3f9a7`).

**The cost of the fall-back on that boot** (kernel log, read-only as the user):
- amdgpu was initialised at 27.5 s, against 13.7 s on the stock boot before it (`[drm] Initialized amdgpu` at `[27.515]` and `[13.738]`). That is **13.8 s later**: the unit's checks, the denied insmod, then `modprobe` of the stock module, all before the display manager.
- **The EDID lines are not caused by us.** "EDID err: 2, on connector: DP-1" and "No EDID read" appear on both boots, at 26.4 s here and at 12.66 s on the previous stock boot, each about 1.1 s before amdgpu's `Initialized` line. A second EDID err follows later on both (60.6 s and 55.7 s).

**Before the next attempt:** the box is now running the pin boot itself, after its stock fall-back. So `check` refuses with "this boot is already the pin boot". An ordinary `sudo systemctl reboot` first boots ostree-3 (nothing is armed); then `check`, `arm` and the reboot follow.

## 15. The boot-time trial passed (2026-11-25 19:24-19:27; v3.3, all privileged steps run by the top session)

**Sequence** (the top session's record; boots from `journalctl --list-boots`):
- **19:24:35, stock boot:** `check` and `arm` passed. "module copy labelled system_u:object_r:modules_object_t:s0". The entries in order: `zzz-bc5-pin-once`, ostree-3, -2, -1. grubenv `boot_success=0 boot_counter=1`.
- **19:26:00, pin boot:**
  - 19:26:12: the arm file, the counter and the entry were removed.
  - "SELinux enforcing; module label: …modules_object_t…", then `insmod … lockup_timeout=10000 compute_pin=1`.
  - 19:26:24: "pin build loaded: compute_pin=1 sched_hw_submission=2 lockup_timeout=10000".
  - The display manager was up, 16 threads.
- **19:27:41, a plain reboot:** stock, `compute_pin` absent. `disarm` removed both units and `/var/lib/bc5-pin-once`; the logs are kept in `/var/log/bc5-pin-once`.
- **Kernel lines:**
  - 0 amdgpu timeout or reset lines.
  - The EDID lines as on stock (§14).
  - Two `WARNING` lines at `dal_irq_service_ack.cold` / `dal_irq_service_set.cold`. **They are not from the pin module:** every boot of the day has exactly two of them, stock or pin (boots −4 … 0 counted read-only, 2 each).

**pinwait** (binary `47f005c9`, no emulator running):
- `--arm other`: **PASS.** C (index 1) finished while A waited. Total 20.2 ms.
- `--arm same`: **PASS, 4 of 4.** C (index 4, A's pipe) finished while A waited. 20.2 ms each.
- **Pinning, from the fence counters** (`~/bc5-work/exp0443/fence-{other,same}-{before,after}.txt`; "same-after" is from its first run):

  | Arm | comp_1.1.0 (index 0, A) | comp_1.2.0 (index 1) | comp_1.3.0 (index 2, B) | comp_1.1.1 (index 4) | every other compute ring |
  |---|---|---|---|---|---|
  | other | 1 → 3 | 1 → 2 (C) | 1 → 2 | 1 → 1 | unchanged |
  | same | 3 → 5 | 2 → 2 | 2 → 3 | 1 → 2 (C) | unchanged |

  - Every index ran on the ring §8.9's table names: index 0 → comp_1.1.0, 1 → 1.2.0, 2 → 1.3.0, 4 → 1.1.1. Nothing ran on another ring. **The pinning is proven.**
  - A's ring moves by 2 per run and the others by 1. That is very likely the VM flush's own fence on the first job of a new context's VMID: `amdgpu_vm_flush` emits `job->hw_vm_fence` at K `amdgpu/amdgpu_vm.c:884`, after the flush, PASID-mapping and GDS steps. TODO(verify) the early return that skips it when no flush is needed. B and C reuse the flushed VMID.

**What this shows:**
- The one-boot loader works as designed: arm, the pin boot, drop before load, the SELinux label, and back to stock. So do its fall-backs (attempts 1 and 2).
- With `compute_pin=1` a libdrm compute index is one fixed hardware queue.
- **A queue polling in `WAIT_REG_MEM` does not block another queue on the same pipe.** The HQD quantum switches away from the poll: C finished immediately beside the waiting A. This settles the open item of §8.9 and §10.3.

**What it does not show** (the title's case differs):
- `sched_hw_submission` was **2**, the default, not the 8 of §4. At most 2 jobs per ring were on the hardware; nothing here ran deeper.
- **One wait per queue, a few dwords:** no long IBs, no dispatches, no shader. Whether a queue in the middle of a large IB, with waves in flight, yields as readily is not shown.
- **No GFX ring:** the title's dcb waits on acb labels, and acbs wait on dcb labels (xq439). The GFX ring's behaviour beside pinned compute queues is not tested.
- **Two queues on one pipe only:** not the 4-5 busy queues at once of the title, and no ring shared by two waiting queues.
- No title memory, no page faults, and no run longer than 20 ms.

## 16. The next step: the third title on a pin boot (prepared 2026-11-25; nothing run, no box access)

**Aim:** the third title's cross-queue `WAIT_REG_MEM`s kept on the GPU, each wait-carrying guest queue on a hardware queue of its own, no host holds. That is the console's form (§10.1), as far as 7 queues allow.

### 16.1 The build (exp 0439's private build; that session builds it)
- Apply `kit/p443-bc5-side.diff` (§11.3; it applies to `exp/0439-third-title` at `f31de7f1`) and compile it into 0439's private normal build. The run is for diagnosis, so not lean; numbers from it are labelled as normal-build numbers.
- Before compiling, exp 0439 checks its own private code for a literal 4 or `% 4` in the ring rules (RING_BIND, XQ_RING, the census). `kComputeRings` becomes 8; the usable count comes from `w428_rings()`, which is 7 when pinned and at most 4 when not.
- **Every GPU-side wait is gated on `p443_pinned()`.** Where xq439 keeps a wait on the GPU, it must do so only when `p443_pinned()` is true. Otherwise today's host form stays. So the same binary is safe on a stock boot.

### 16.2 Which guest queues get the 7 indices

The facts (exp 0439 census, ZS1, 300 s):
- 56 guest queues.
- **8 carry waits:** 0, 16, 24, 40, 48, 49, 50, 51. 16, 24 and 40 carry one in 92 % of their jobs.
- At most 5 wait-carrying jobs are in flight at once.
- Steady frames keep 0, 16, 24 and 40 busy, and 50 at times.
- The GFX dcb waits on acb labels and is a hardware queue of its own.

**w428's present rule does not fit.** Every queue starts on index 0, and a queue moves after 256 acbs. A waiter that never reaches 256 (48, 49, 51?) would then share index 0 with the 48 cold queues. If one of those writes the label it waits for, that is a deadlock.

**The rule proposed for the pin boot (p443 v2, to be added to the diff once exp 0439's writer census is in):**
1. **Index 0 is for queues with no wait.** No job that carries a wait ever goes to index 0.
2. **A queue gets its own index, 1-6 in order, at its first wait-carrying job** (the census's scan at submit, 27.8 µs a job), not at 256 acbs.
   - The move happens once, after a drain of that queue's earlier jobs, so its order holds (w428's drain).
   - From then on the queue stays there; "a queue keeps its own index while its jobs are in flight" is automatic when pinned.
3. **The 7th and 8th wait-carrying queues share an index with one of the first six,** chosen so that no pair shares an index where one queue writes a label the other waits for.
   - That needs the **writer-per-label census** (§10.5; the top asks exp 0439).
   - Until it is in, pair the two least frequent waiters together (from ZS1's job counts per queue), and let the watchdog cover the rest.
   - Pipes do not constrain the choice: §15 showed a poll does not block its pipe neighbour.
4. **With `CAP_SYS_NICE`** (a file capability on the emulator, the maintainer's word), comp_1.0.0 would be an 8th fixed queue, and all 8 waiters would get one each. Not proposed for the first run.

### 16.3 Parameters
- **Kernel:** `compute_pin=1` (the loader adds it), `lockup_timeout=10000` (already on the kernel line), and `sched_hw_submission` left at **2**, the tested value.
  - A queue's third job then waits in the drm scheduler, not on the hardware. That keeps its order and costs only depth.
  - `sched_hw_submission=8` is a separate later run, after a clean 2.
- **Emulator:** `BC5_0443_PIN=1`, `BC5_DIRECT_ACB_RINGS` > 0 (`kSoft` already sets 4, which becomes 7 when pinned), exp 0439's switches that keep waits on the GPU, the census on, and **the watchdog v2 on**.

### 16.4 The run and its stop rules
- **Each pin boot is one arm:** `check`, `arm`, reboot (§11.6, steps 1-4). Several title runs may follow on the same pin boot until a stop rule fires. Then a plain reboot gives stock and `disarm` cleans up (§11.6 steps 8-9).
- **Before:** no emulator running, the top session holds BOX-LOCK, the maintainer at the box or the power plug proven, the journal streamed, and `pin-once.sh status` showing `compute_pin=1`.
- **First run:** a title start and the first scene, bounded like QT2 (about 5 min). Then the route.
- **Stop at once, and no further GPU run on this boot (R55):**
  - any amdgpu kernel line (ring timeout, reset, page fault);
  - exit 86 (GPU fault record);
  - exit 89 (the ring rule's stop);
  - or the watchdog firing (a job in flight past half the host's 2-s bound).
  - The watchdog must release every unmet wait, end every hold and wait for the job record to empty before the stop. That is exp 0439's v2 fix of QT2's two defects; check it is in the build.
- **Not a stop, but recorded:** `p443_pinned()` false at start (the boot is not the pin boot). The run then is the host form; end it and check the boot.
- **What to record:**
  - the census per queue: index, jobs, waits, the longest wait;
  - `amdgpu_fence_info` before and after (which rings ran);
  - jobs held on the host (should be 0);
  - the watchdog's releases (should be 0);
  - flips/s, labelled as normal-build numbers.

### 16.5 The night run, in order (for the top session to execute; written 2026-11-26 ~01:00)

**The maintainer's word** (relayed by the top, 11-26 ~00:50):
- Pinned-driver boots may run tonight without him at the box, **for the proven module only**: 0001, PIN `c0f3f9a7`, loader v3.3.
- 0003's first boot waits for him or the power plug (§17).

**Paths** (all on the box):
- `K=~/bc5-work/exp0443/kit`: `pin-once.sh` v3.3 `348bceea`, with `pin-once-boot.sh` `f0461086` beside it.
- `P=~/bc5-work/exp0443/pin-735ogc2`: `amdgpu-pin.ko` with PIN `c0f3f9a782ff6d6f9f94b9586c1722b6`, with the same two scripts.
- `F=~/bc5-work/exp0443/night-20261126` (`mkdir -p` first).
- The debugfs directory `<N>` is the one used on 11-25 (`sudo ls /sys/kernel/debug/dri/`; the one holding `amdgpu_fence_info`).

**Parameters:**
- `compute_pin=1`: the loader adds it (TRIAL_PARAMS default).
- `lockup_timeout=10000`: from the kernel line.
- `sched_hw_submission`: left at the default **2**, the tested value. 8 is a later run, after a clean 2.

| # | Who | Command | Pass / what to keep |
|---|---|---|---|
| 0 | top | Preconditions. Write the BOX-LOCK line for the whole sequence. No emulator runs (`pgrep -f kyty_emulator` empty). `rpm-ostree status` shows no staged deployment. **Exp 0439's binary is built** with the rebased p443 diff, its GPU-side waits gated on `p443_pinned()`, and watchdog v2; that session gives the exact launch line. Save work: a GPU hang can take the box down. | all true, or stop |
| 1 | top | `sudo bash $K/pin-once.sh check $P` | no REFUSED. The pin entry must sort first and the booted entry second; the module is labelled `modules_object_t` after arm |
| 2 | top | `sudo bash $K/pin-once.sh arm $P`, then at once `sudo systemctl reboot` | arm says "module copy labelled …modules_object_t…" and lists `zzz-bc5-pin-once` first |
| 3 | top | After the boot: `sudo bash $K/pin-once.sh status > $F/status.txt` and `cat /sys/module/amdgpu/parameters/compute_pin` | this boot is the PIN boot, `compute_pin=1`, no entry, no `boot_counter`. **If `compute_pin` is absent, the boot came up stock: stop, disarm, and send me `status.txt` and `/var/log/bc5-pin-once/boot-*.log`** |
| 4 | top | `journalctl -k -b > $F/kernel-boot.txt`; `grep -ciE 'amdgpu.*(timeout\|reset\|fault)' $F/kernel-boot.txt` | 0. The 2 `dal_irq_service` WARNINGs and the EDID lines are as on stock (§14, §15) |
| 5 | top | Smoke test: `sudo cat /sys/kernel/debug/dri/<N>/amdgpu_fence_info > $F/fence-smoke-before.txt`; `~/bc5-work/exp0443/pinwait --submit --arm same > $F/pinwait-smoke.txt; echo rc $?`; `sudo cat …amdgpu_fence_info > $F/fence-smoke-after.txt` | rc 0, "RESULT PASS". Exit 1 or 3, or any new amdgpu kernel line: stop (R55), go to step 9 |
| 6 | top | `sudo cat …amdgpu_fence_info > $F/fence-title-before.txt`. Stream the kernel log for the run: `journalctl -kf -o short-precise > $F/kernel-title.txt &` | — |
| 7 | top | **Exp 0439's title start**: that session's launch line on the third title, normal build, with `BC5_0443_PIN=1`, `BC5_DIRECT_ACB_RINGS` > 0 (`kSoft` gives 4, which becomes 7 when pinned), its GPU-wait switches, the census and watchdog v2 on. Through `systemd-run --user --scope` (LESSONS R65), `ulimit -c 0`. Bounded like QT2: the title start and the first scene, about 5 min. No pad input during the measured part. | the startup log has the p443 line saying pinned, 7 rings. **If it says not pinned, end the run**: the boot is not the pin boot (§16.4) |
| 8 | top | After the run: `sudo cat …amdgpu_fence_info > $F/fence-title-after.txt`; stop the journal stream; copy the emulator's log and its census and watchdog lines (`journalctl --user` or the log file 0439 names) to `$F` | see "what to read" below |
| 9 | top | `sudo systemctl reboot` | the next boot is stock by itself: `compute_pin` absent |
| 10 | top | `sudo bash $K/pin-once.sh disarm`; `sudo cp -a /var/log/bc5-pin-once $F/pin-once-logs; sudo chown -R $USER $F`; release BOX-LOCK | units and `/var/lib/bc5-pin-once` gone, logs kept |

**Stop at once, at any step from 5 on, with no further GPU run on this boot (R55); go to step 9:**
- any amdgpu kernel line (ring timeout, reset, page fault);
- pinwait exit 1 or 3;
- the emulator's exit 86 (GPU fault record) or 89 (the ring rule's stop);
- or the watchdog firing.
- The watchdog must release every unmet wait and wait for the job record to empty before it stops (0439's v2). A hang reboots the box through the watchdog or `bc5-gpu-watch`, and that boot is stock, because the entry was already dropped at step 3. Then step 10.

**Several title runs on one pin boot are allowed** (step 7 again) until a stop rule fires, each with its own fence snapshots.

**What to read after, and send me** (`$F`, plus 0439's own files):
1. **The fence counters, before and after the title** (step 6 against 8):
   - which compute rings moved, and by how much;
   - `comp_1.0.0` (the high-priority ring) should not move;
   - every waiting guest queue's ring should move, by its job count.
2. **The census per guest queue:** its index, jobs, wait-carrying jobs, and the longest wait. The 8 wait-carrying queues must sit on their own indices if 0439 applied §16.2 rule 2.
3. **Jobs held on the host:** expected 0. **Watchdog releases:** expected 0. Any non-zero count is the finding.
4. **The kernel lines of the run** (`kernel-title.txt`): expected none from amdgpu.
5. **flips/s**, labelled as normal-build numbers. The lean measurement is a later run.
6. **The third title's wl439 table**, if the census ran with `BC5_0439_WL_TABLE=1`. It decides §16.2 rule 3 (pairing waiters 7 and 8).

### 16.6 The night run: the third title on a pin boot (2026-11-26 02:08:20-02:18, run by the top session)

The top ran §16.5; its report of 02:20 is the source, and this session read the counter files and the kernel log on the box afterwards (lock slot x443b).
- **Boot and smoke test:** loader v3.3 clean, `compute_pin=1`, pinwait PASS in both arms (`other`, `same`). Back on stock at 02:19:03, disarmed with v3.3, logs kept.
- **The title start (exp 0439's priv67, `BC5_0443_PIN=1`):** the startup line said "7 pinned compute rings". One ring per guest queue: queue 16 → index 0, 24 → 1, 40 → 2, 0 → 3. With 3-4 wait-carrying queues in flight at the start, **no submit was held for lack of a ring**: 7 are enough for this start.
- **The title still stalled at about 4 s in every arm**, with every head waiting. The watchdog released the waits and drained each time, with no kernel line. 0439 reads the stall as a cross-ring wait graph whose root is a dcb wait on `0x20000082e0` with no submitted writer, i.e. a host-side hold of the title's thread, not the ring count. That analysis is 0439's; §17.8 answers its question about the scheduler.
- **Ring counters** (`~/bc5-work/exp0443/fence-night-before.txt` and `fence-night-after.txt`, last signaled = last emitted on every ring in both): `comp_1.1.0` 0x54a, `1.2.0` 0x2f1, `1.3.0` 0x28a, `1.0.1` 0x7e, `1.1.1` 0x3c, `1.2.1` 0x39, `1.3.1` 0x3; `comp_1.0.0`, the high-priority ring, stayed at 1; `gfx_0.0.0` 0x1c53. Every job emitted had finished by the after-snapshot (taken after the drain), so the snapshot cannot show the state during the stall.
- **Kernel log** (`dmesg-pinboot-20261126-0208.txt`): no amdgpu timeout, reset or fault line. A grep for those words matches 4 lines, none of them a fault: the command line twice (`lockup_timeout`), the TMZ notice and bc5-gpu-watch's start line.
- **Verdict for route 2 on the third title:** the pinned rings work with a title, and the ring count did not limit this start. The stall is the next thing to explain, and it is not a GPU fault.

## 17. Route 3: patch 0003, up to 32 kernel compute rings (2026-11-26; built, PIN 30632f08, nothing loaded)

**The order** (the top session, 11-25 ~23:40, from the maintainer: work on performance and on the 32 rings, or threads, to reproduce the next PS5-faithful element): patch 0003 on top of 0001 for 7.3.5-ogc2, its title-free test, BC5's side for more than 7 rings, MEC2 as a later step, and the performance side. Laptop and build-only work. **No boot trial without the top's word.** 0003 touches doorbells and the KIQ bring-up, so its first boot needs the power plug proven or the maintainer at the box: a hang there can come before the loader's sysrq guard can run.

Source K = OGC `v7.3.5-ogc2` = `e330c7ba` (§10), paths below relative to `drivers/gpu/drm/amd/`.

### 17.1 What the source settles

| Item | What K does today | What 0003 does |
|---|---|---|
| **The ring count** | `amdgpu_gfx_get_num_kcq` clamps `num_kcq` above 8 to 8 (`amdgpu/amdgpu_gfx.c:1468-1477`); `gfx_v10_0_early_init` takes `min(num_kcq, AMDGPU_MAX_COMPUTE_RINGS = 8)` (`gfx_v10_0.c:7852-7853`, `amdgpu_ring.h:44`) | The clamp is `AMDGPU_BC5_MAX_KCQ` = 32. gfx10 takes `min(num_kcq, 32)`. Every other generation still takes `min(.., 8)` (gfx_v7/8/9/9_4_3/11/12 use `AMDGPU_MAX_COMPUTE_RINGS`), so nothing else changes. **The selector is the existing parameter `num_kcq`:** unset (-1) stays 8, so one module serves route 2 (8) and route 3 (32) |
| **Arrays sized by `AMDGPU_MAX_COMPUTE_RINGS`** | `compute_ring[]` and `mqd_backup[]` are `AMDGPU_MAX_COMPUTE_RINGS * AMDGPU_MAX_GC_INSTANCES` = 64 entries (`amdgpu_gfx.h:120`, `:468`); the loops at `amdgpu_gfx.c:2604`, `:2773` run to 64; `deferred_end[9]` (`:2352`) is the MES reset path only | **No change.** gfx10 is single-XCC, so 32 rings use entries 0-31 of the 64. A `BUILD_BUG_ON` holds 32 ≤ 64. Not raising the define keeps every other generation's structs as they are |
| **Queue acquisition** | `amdgpu_gfx_compute_queue_acquire` sets `min(4 x 8, num_compute_rings)` bits on MEC1, ring *i* on pipe *i* % 4, queue *i* / 4 (`amdgpu_gfx.c:208-236`) | No change: 32 sets all of MEC1 |
| **Ring creation** | one ring per enabled queue, queue-major then pipe, so ring *k* = `comp_1.(k%4).(k/4)` (`gfx_v10_0.c:4938-4952`) | No change, except a refused doorbell above ring 7 (below) |
| **Doorbells** | ring *k*'s doorbell is `mec_ring0 + k` (`gfx_v10_0.c:4697`); Navi10 has 8 kernel compute doorbells 0x003-0x00A, then MES 0x00B-0x00C, then the user-queue range 0x00D-0x08A (`amdgpu_doorbell.h:186-207`, set in `nv.c:528-562`). The MEC's doorbell range is `[kiq, userqueue_end]` = 0x000-0x08A (`gfx_v10_0.c:7116-7120`). Nothing in K allocates in 0x00D-0x08A on gfx10: `userqueue_start/_end` are read only for that range register (grep over `amd/`). KFD and the user-queue code ring doorbells in **their own doorbell pages** (`kfd_doorbell.c`, per-process slices beyond the kernel's page, `amdgpu_doorbell_mgr.c:148-180`), and the HQD compares the full 26-bit dword `DOORBELL_OFFSET` (`gc_10_1_0_sh_mask.h:20295`, mask 0x0FFFFFFC), so an equal in-page offset in another page is not an alias | Rings 0-7 keep 0x003-0x00A. **Rings 8-31 take 0x00D-0x024**, the first 24 of the user-queue range, inside the MEC range and past MES. `gfx_v10_0_bc5_compute_doorbell` checks every index against its range, the KIQ's, and every earlier ring's, and **refuses loudly** (`dev_err` "BC5 0003: compute ring N: doorbell …"). A refused ring above 7 ends ring creation there: the rings made so far stay, the remaining queues go back to the bitmap (so to KFD), and the count is logged |
| **The doorbell self-test** | none: the ring test checks only the ring's own result, so two HQDs on one doorbell pass it | After the stock ring tests, with more than 8 rings, `gfx_v10_0_bc5_doorbell_selftest` rings each ready ring once more (its ring test) and reads **every** compute ring's read pointer before and after. The ring itself must reach its write pointer (within 1 ms), and no other ring may move. Any failure: rings 8-31 are made not ready, so a pinned index that names one fails with -ENODEV, and the kernel log says "doorbell self-test FAILED". A pass logs "doorbell self-test passed: 32 compute rings, each moved only itself". It runs at every `cp_resume` (boot, resume, reset) |
| **Ring tests of the new rings** | a failed compute ring test fails `cp_resume` and so the GPU's init (`gfx_v10_0.c:7281-7286`) | A ring above 7 that fails stays not ready (the helper already sets that, `amdgpu_ring.c:818`) and init goes on. Rings 0-7 fail as before |
| **KIQ map at init** | `amdgpu_gfx_enable_kcq` allocates `map_queues_size x num_compute_rings + set_resources_size` dwords on the KIQ and maps every ring in one commit (`amdgpu_gfx.c:769-789`); `SET_RESOURCES`' mask is 64 bits (`:750-763`) | No change. 32 x 7 + 8 = 232 dwords, under the KIQ's `max_dw` 1024 (`amdgpu_gfx.c:336`; its ring is 256 submissions deep, `amdgpu_ring.c:243-244`). The unmap at fini is 32 x 6 (`:605-606`) |
| **EOP buffers, interrupts, MAP_QUEUES** | EOP sized by `num_compute_rings x 2048` (`gfx_v10_0.c:4430`); the EOP interrupt per pipe (`:4702-4704`); `MAP_QUEUES` encodes me/pipe/queue (`:3752-3754`) | No change |
| **Entities per context** | 0001 made the compute entities and `AMDGPU_MAX_ENTITY_NUM` 8 (`amdgpu_ctx.c:35-46`, `amdgpu_ctx.h:37`); entities are made on first use (`amdgpu_ctx.c:466-470`) | Both 32. A context grows by 24 x 13 pointers (2.5 KB); entities still come on first use |
| **`available_rings`** | `(1 << num_rings) - 1` with an `int` (`amdgpu_kms.c:632`): undefined at 32 | 32 gives 0xffffffff |
| **The high-priority ring** | `compute_ring[0]` alone when there is more than one (`amdgpu_gfx.c:196-205`) | No change: comp_1.0.0 stays high; 31 normal rings. With `compute_pin=1` index *i* names normal ring (*i* % 31) + 1 |
| **KFD** | KFD gets the MEC1 queues amdgpu does not take, cut to MEC1 (`amdgpu_amdkfd.c:197-208`). KFD supports this chip (`kfd_device.c:150`); with an empty bitmap its HWS would get `SET_RESOURCES` with queue mask 0 (`kfd_device_queue_manager.c:1964-2006`), a state upstream never runs | With no HQD left, KFD is **not initialised**: `init_complete` stays false, which is the state upstream leaves a device in when `kgd2kfd_device_init` refuses it (e.g. "PCI rejects atomics", `kfd_device.c:776-785`); every KFD entry point checks it (`kfd_device.c:977-1823`, `amdgpu_amdkfd.c:928-974`). A warning names it. `/dev/kfd` then has no GPU: **ROCm on the box would not work with num_kcq=32.** Mesa and BC5 do not use KFD. With `num_kcq` ≤ 24 KFD keeps 32 − n HQDs and initialises as today |
| **Reset and suspend paths** | they iterate `num_compute_rings` or `AMDGPU_MAX_RINGS` (149; `amdgpu_ring.h:40`) | No change. The device's ring count grows by 24 and stays far under 149; `gpu_sched[COMPUTE][prio]` holds up to 64 (`AMDGPU_MAX_HWIP_RINGS`, `amdgpu_ring.h:41`) |

**What 24 more rings cost at idle:**
- **Ring buffers:** `roundup_pow_of_two(1024 dw x 4 x sched_hw_submission)` each (`amdgpu_ring.c:338`): 8 KB at the default 2, 32 KB at 8. 24 rings: 192 KB or 768 KB of GTT.
- **MQDs:** one page each in VRAM or GTT (`amdgpu_gfx.c:413-432`) plus a kmalloc'd backup; the EOP buffer grows by 48 KB.
- **Write-back slots:** about 5 per ring, 120 of `AMDGPU_MAX_WB` 1024.
- **Schedulers:** one `drm_gpu_scheduler` per ring, each with its own ordered `WQ_MEM_RECLAIM` workqueue (`scheduler/sched_main.c:1084-1089`; amdgpu passes no `submit_wq`, `amdgpu_device.c:2290-2296`), so 24 more rescuer kthreads, asleep while the rings are idle.
- In all, well under 2 MB and no CPU at idle.

**Size:** 7 files, 195 lines added and 10 changed (`backend/kernel-patches/0003-amdgpu-32-compute-rings.patch`, md5 `4fa2fd99`). `git apply --check` passes on K after 0001.

**Not shown by reading** (the title-free test and the boot trial settle them):
- that MEC1's HQDs 8-31 run as kernel queues on this firmware. Upstream never maps more than 8 kernel queues, though KFD maps user queues on the same HQDs every day on other boards;
- that the self-test's read-pointer read is timely. The CP reports the read pointer after the fetch; 1 ms is allowed;
- that the KIQ's one large commit of 32 maps completes inside its ring test's timeout.

### 17.2 The build

`build-pin.sh` with `PATCH="0001 0003"`, into its own work directory, so its own `amdgpu-pin.ko` and PIN. See 17.7 for the slot and the result.

### 17.3 The title-free test: `kit/pinwaitn.c`

pinwait.c's packets (only `WRITE_DATA` and `WAIT_REG_MEM`), its CPU release and its exit codes, over every ring. It reads the ring count from `available_rings`, so it also runs on the route-2 module (7 normal rings). It refuses without `compute_pin=1`.

1. **`--mode map`:** one job on each index 0 … R−1, each writing its own dword.
   - With `amdgpu_fence_info` read before and after (root: the top session), every compute ring 1 … 31 must advance exactly once and ring 0 not at all.
   - That proves the doorbell map from userspace, independent of the kernel's own self-test.
2. **`--mode wait`, 5 waiters** (the third title's most at once):
   - indices 0-4, i.e. rings 1-5 on pipes 1, 2, 3, 0 and 1: all four pipes, plus two waiters on pipe 1;
   - each waits on its own label;
   - meanwhile every other index but the last (25 runners on 31 rings) runs one job, which must finish within 500 ms beside the waiters;
   - then the last index writes all five labels.
   - `--waiters` up to 12 for more at once.
3. **`--mode soak`, 3000 jobs** (`--jobs`), round robin over all indices. Every 128 jobs the oldest is waited for, and at the end every dword must hold its index's last job number.

**Stop rules, as §11.5:**
- exit 3 (STUCK), any amdgpu kernel line, or the self-test's "FAILED" ends GPU work on that boot (R55);
- exit 1 (a late runner or waiter, released by the CPU) is a result and is recorded; the next mode does not run.
- **Order:** the kernel log's "BC5 0003" lines first (the self-test must say "passed"), then map, wait and soak, with the fence counters before and after each.

### 17.4 BC5's side for more than 7 rings (p443 v3, for the diff once 0003 boots)

- **The console:**
  - A title has 56 compute queue ids, 0x20-0x57 (`AnyPS5 core/libs/prx/libSceAgcDriver/Submit/src/Acb.cpp:12-26`, `27c88a8d`).
  - The console's map-compute-queue call names me (1 or 2), pipe (0-3) and queue (0-7) (RPCSX `rpcsx/iodev/gc.cpp:339-367`, `rpcsx/gpu/DeviceCtl.cpp:171-188`, `e8ae148`): 2 MECs x 4 pipes x 8 queues = 64 HQDs, of which titles get 56, i.e. 7 pipes.
  - **Which pipe and queue each id gets is chosen by the console's own driver library and is not in any public source.** BC5 runs its own re-creation of that library (D18), so a title's calls cannot show it either.
  - The natural reading, id 0x20 + *n* on pipe *n* / 8, queue *n* % 8 (7 pipes x 8 = 56 exactly), is TODO(verify); nothing below depends on it.
  - Under that reading the third title's waiters 0, 16, 24 and 40 sit on pipes 0, 2, 3 and 5, and 48-51 on pipe 6. §15 showed a polling queue does not block its pipe neighbour, so the pipe does not matter here, only the HQD.
- **Here:** 31 normal rings for 56 guest queues, so 25 must share.
- **What makes sharing safe:** only a queue that waits can block its ring. A shared ring is a deadlock only when a waiter shares it with the writer of its label. So:
  1. **Every wait-carrying guest queue gets an index of its own**, at its first wait-carrying job, in order, from indices 0-11. That is 12 reserved, against the third title's 8 and the first title's 2 (exp 0439 census).
     - The move happens once, after a drain of that queue's earlier jobs (w428's drain), and the queue keeps the index from then on.
     - Consecutive indices land on consecutive pipes (index *i* → ring *i* + 1 → pipe (*i* + 1) % 4).
  2. **The no-wait queues share indices 12-30** (19 indices), fixed by guest id: index 12 + (*n* % 19). The third title's 48 no-wait queues give at most 3 per ring.
     - They never block, so sharing costs only concurrency (their jobs queue behind one another), never correctness.
     - A no-wait queue whose first wait-carrying job comes later moves to the waiters' pool as in rule 1.
  3. **The writer-per-label table is not needed for correctness with 31 rings.** No waiter shares a ring with anything.
     - It is needed only beyond 12 waiters (none seen) and for the 7-ring route 2 (§16.2 rule 3).
     - wl439 exists (`wt0439/experiments/0439-third-title/k439/mkwl439.py`, `BC5_0439_WL_TABLE=1`, priv58). Its only recorded run is the first title's (0439 README "Item 4": queues 32 and 40 wait on dcb-written labels, the dcb on theirs). **The third title's table has not been recorded yet**, so the 7-ring pairing of §16.2 is still open.
  4. The GFX dcb is its own hardware queue in both routes.
- **The diff:**
  - `p443-bc5-side.diff`'s `kComputeRings` and the slot table go from 8 to 32;
  - `w428_rings()` returns `available_rings` popcount − 1 when pinned;
  - the rule above replaces w428's 256-acb move.
  - It is written after 0003 has booted once and pinwaitn has passed, so the diff matches what the module really gives.

### 17.5 MEC2: 46 or 62 queues (a later step; no code)

- **What it would add:**
  - MEC2 pipes 0-1 without the KIQ's and HIQ's HQDs: 14 more, 46 in all;
  - pipes 2-3: 16 more, 62.
  - 56 one-to-one, the console's count, needs pipes 2-3 (§12).
- **What it would need beyond 0003:**
  - acquisition over both MECs, skipping the KIQ (MEC2 pipe 1 queue 0) and, while KFD is on, the HIQ (MEC2 pipe 0 queue 0);
  - the clamp to 46-62, with `AMDGPU_MAX_COMPUTE_RINGS x AMDGPU_MAX_GC_INSTANCES` (64) still holding them;
  - 30-54 more doorbells (0x025-0x05A still lies inside the user-queue range, to 0x08A);
  - KFD off, since it would have no HQD;
  - and above all a title-free test of each MEC2 pipe, because upstream's only note on MEC2 pipes 2-3 is the KIQ comment's "seems cause problems" (`amdgpu_gfx.c:273-302`).
- **Order:** only after 0003 has run a title clean.

### 17.6 The performance side (to be measured on lean, on a pin boot with a title; §16.3 parameters)

| What changes with pinning and 32 rings | Expected effect | How to measure |
|---|---|---|
| **No entity re-pick:** stock re-selects the run queue when an entity is idle (`sched_entity.c:575-615`, `sched_main.c:958-983`) | a little less CPU per submit, and no two guest queues landing on one ring by load balance | flips/s and frame times, lean, against the same title on route 2 |
| **One drm scheduler per ring, 32 in all:** each its own ordered workqueue | the job push and the free run per ring in parallel instead of on 8 | CPU time of the `comp_1.*` kworkers (`ps -L` / `top -H`) |
| **`sched_hw_submission` per ring:** 2 jobs on the hardware per ring (tested), 8 later | with 2, a deep queue waits in the scheduler, which costs depth, not order | the 2 → 8 run after a clean 2 (§16.3) |
| **No host holds:** each waiter on its own HQD, so the GPU-side waits stay on the GPU | the main gain expected: today's host holds and CPU waits go | jobs held on the host (expect 0), the census' longest wait |
| **Memory:** under 2 MB (17.1) | none measurable | — |

Numbers only from lean (MangoHud log). The normal build is for diagnosis, and its numbers are labelled.

### 17.7 The build slot

**2026-11-26 02:20:46-02:34:34, stock boot, lock lines x443b and x443c; CPU only, nothing loaded.**
- **Before:** BOX-LOCK was held by exp 0439 from before 00:44, through its run of the first title, which hung the GFX ring at 00:51:47 (bc5-gpu-watch rebooted the box; not this work), and then through the top's pin boot (§16.6). The top gave the slot at 02:20.
- **Build:** `PATCH="kit/patches/0001-amdgpu-compute-pin.patch kit/patches/0003-amdgpu-32-compute-rings.patch" bash kit/build-pin.sh ~/bc5-work/exp0443/pin735-0003`.
  - Source v7.3.5-ogc2 = `e330c7ba`, with 0001 `c4e7133c` and 0003 `4fa2fd99` applied cleanly. Stock built at 02:21-02:23, pin at 02:23-02:25.
  - The only warning in `pin.make.log` is pahole's version notice, the same as in every earlier build. The 0003 code compiled with no warning.
  - **The lock line stayed after the build (a fault in this session's procedure, R73 again).**
    - The build ended at 02:25, but the x443b line was released by a separate manual step that never came: this session went on to reading and writing on the laptop.
    - The top found the line at 02:30 with no process and cleared it at 02:30:57. Exp 0439's ZT21 line is dated 02:21:08, during that slot.
    - **The fix:** `kit/lockrun443.sh TAG "what" CMD …` takes the lock only when it is empty and no emulator runs. It writes its pid into the line, runs CMD as its child, and an EXIT trap empties BOX-LOCK on every exit path (rc 0, rc ≠ 0, INT, TERM, HUP), but only while the lock still holds its own line. It then appends a release line with the rc to BOX-QUEUE.
    - A reboot or SIGKILL cannot be trapped. The next run then reports the line as STALE (its pid is gone) and refuses; such a line is cleared only by the top's word.
    - Stand-in test on the laptop (a fake HOME): rc 0, rc 3, TERM and HUP each released within about 1 s with the right rc; a held lock and a stale line were refused (exit 75). A SIGKILL left the line, and the next run called it STALE.
    - Every later box command of this experiment that holds the lock runs through it, started with `systemd-run --user` so that a dropped ssh does not end it.
  - **"ALL CHECKS PASSED"**: vermagic, depends, firmware list, imported CRCs, and parameters = installed + `compute_pin`. `amdgpu-pin.ko` **PIN `30632f08e2991cc46ed5801ac05e0a0e`**; stock rebuild `9c8d3539`, installed module `07caab50`.
  - The module holds all 8 "BC5 0003" messages, of the self-test and the doorbell checks. `num_kcq`'s help text is upstream's and still says "8 if greater than 8"; 0003 changed the clamp, not the text.
- **During the build:** exp 0439 ran a third-title start (ZT21) on the same stock boot, by the top's word. At 02:31 it hit K1 page faults and a `comp_1.2.0` reset, and the box was rebooted at 02:32:57. That run was not this work, and the build had finished at 02:25. After the reboot, the build files were all present with the same md5s.
- **Trim:** `trim0443.sh --do pin735-0003`, from 5609 MB to 93 MB. Kept with `MANIFEST`, `SOURCE`, `kernel.config` and both `Module.symvers`. The loader scripts in the directory are v3.3, `pin-once.sh` `348bceea` and `pin-once-boot.sh` `f0461086`.
- **`pin-once.sh check ~/bc5-work/exp0443/pin735-0003` as the user:** rc 0, no refusal. The pin entry would sort first. The module's md5 equals its PIN and its vermagic matches the boot. Two items are root-only and unread (`grub.cfg`, `grubenv`), so the top runs the check again with sudo before any arm.
  - The first 0003 boot also needs `TRIAL_PARAMS="compute_pin=1 num_kcq=32"`. The default adds only `compute_pin=1`, which would bring up 8 rings, i.e. route 2 on this module.
- **pinwaitn:** built on the host with pinwait's command (§11.6 headers), rc 0, no warning, md5 `8e5b2cb6` (source `aa9fe3fc`). On the stock boot `--mode map` and `--mode wait --submit` both say "REFUSED: needs compute_pin=1", exit 2, as designed.
- **Offline set:** `pin735-0003/` (93 MB), `pinwaitn` and the night's counter files and kernel log were added under `offline-20261126\exp0443\box\`. The MANIFEST now has 119 lines, all OK; the set is 227 MB.
- **Not done:** nothing has booted with 0003. The first boot waits for the maintainer at the box or the proven power plug (§17, the top's rule).

### 17.8 exp 0439's question: what the scheduler does after a head job is released, and whether a ring can stay stopped (2026-11-26; from source K = `e330c7ba`)

**The question** (relayed by the top, 02:20): on the night's pin boot, with every recorded wait met, 7 jobs on gfx and on rings 0-5 had still not finished a second later. With `sched_hw_submission=2` and pinned entities, what does the scheduler do after a head job is released? Can a ring stay stopped, with a CP still inside a `WAIT_REG_MEM` poll after a CPU write (the poll interval, and whether a CPU write is visible to the GPU)?

**What the source says:**
1. **Two jobs per ring on the hardware, the rest in the scheduler.**
   - Each ring's scheduler gets `credit_limit = ring->num_hw_submission` (`amdgpu_device.c:2322`), which is `sched_hw_submission` (`amdgpu_ring.c:255`, so 2 here, for gfx too). An amdgpu job costs one credit.
   - `drm_sched_can_queue` lets a job onto the ring only while credits are free (`sched_main.c:95-133`).
   - So of 7 jobs counted on gfx, at most 2 were on the hardware ring. The other 5 had not been given to the CP at all.
2. **A credit comes back only when the whole job's hardware fence signals**, i.e. the end-of-pipe fence the CP writes after the job's last packet. A released label is not enough.
   - The fence callback `drm_sched_job_done` gives the credit back and queues the free work (`sched_main.c:163-190`). The free work queues the run work (`:991-1008`), and the run work pops the entity's next job and calls `run_job` (`:1015-1072`).
   - The fence is signalled from the end-of-pipe interrupt. If an interrupt is missed, a fallback timer of `HZ / 2` = 500 ms re-checks (`amdgpu.h:275`, `amdgpu_fence.c:184-262`).
   - After the release, the next job reaches the ring within microseconds; a lost interrupt costs at most about 0.5 s per step.
3. **A job that passed one wait can stop at the next.** The CP runs the job's packets in order, its chained IBs included, and a later `WAIT_REG_MEM` in the same job stops it again. "Every recorded wait met" covers the waits BC5 recorded. The job ends only after all its waits and the work after them.
4. **A ring's queue is in order.** A job behind a waiting job on the same ring cannot start, even with its own waits met. With one guest queue per index, that is the guest queue's own order, as on the console. The GFX ring, however, carries every dcb.
5. **Kernel fence dependencies wait for the whole writer job when it is on another ring.**
   - If a job carries a dependency (as `BC5_DIRECT_XQ_FENCE` adds one, waiter → writer job), the scheduler keeps it off the ring until the fence signals; the wake-up is `drm_sched_entity_wakeup` (`sched_entity.c:433-442`, `:467-508`).
   - For a fence from another scheduler, i.e. another ring, that means the writer job's **finished** fence: the whole writer job, not its label write. Only a fence from the same scheduler is reduced to "scheduled" (`:474-496`).
   - So a met label does not release a job held by such a fence. If the writer job itself waits on something written behind the held job, the graph cannot resolve on the GPU. A root writer that was never submitted, as 0439 reports for `0x20000082e0`, can be released by nothing in the kernel.
   - Whether priv67 still adds these dependencies with `BC5_0443_PIN=1` is 0439's to state.
6. **The poll itself.**
   - The CP re-reads the memory dword every poll interval, the packet's last dword; the kernel's own `gfx_v10_0_wait_reg_mem` writes it as "poll interval" (`gfx_v10_0.c:4011-4031`), and pinwait uses 0x10. Its unit is TODO(verify): no public gfx10 PM4 document in hand gives it.
   - A title's `WAIT_REG_MEM` carries its own interval, and the compare is the packet's own: function, mask and reference. A label that BC5 counts as met but whose compare fails as the CP evaluates it (the mask, a 64-bit form, a different address or alias) stays stopped for good. A slow poll only delays.
7. **Visibility of a CPU write.**
   - A GTT BO with cached pages is mapped with `AMDGPU_PTE_SNOOPED` (`amdgpu_ttm.c:1440-1460`), so GPU reads snoop the CPU's caches. gfx10's default MTYPE is NC (`gmc_v10_0.c:488-493`).
   - Whether a CP memory poll can hit a stale GL2 line of an NC system page is TODO(verify).
   - **On this box:** the night's watchdog released the waits by CPU writes in every arm, and every ring then drained (§16.6: last signaled = last emitted). CPU writes therefore did reach the CP's poll at those addresses. A permanent invisibility is ruled out there, and no source line explains a delay of a second.
8. **No kernel line under 10 s.** The job timeout is `lockup_timeout` = 10000 ms on the job running on the ring (`amdgpu_job_timedout`, `amdgpu_job.c:88`). A stop that the watchdog ends sooner leaves no kernel line, as seen tonight.

**Answer:** after a head job is released, the scheduler does nothing until that job's whole fence signals. Then it frees the credit and puts the entity's next job on the ring within microseconds; a missed interrupt adds at most 0.5 s. A ring stays stopped after a CPU write in four cases:
- a later wait in the same job;
- a job behind a waiting job on the same ring;
- a job the scheduler still holds, by credit (more than 2 on that ring) or by a cross-ring fence that waits for a whole writer job;
- a compare that fails as the CP evaluates it.

Not from the poll interval, and not from a CPU write that is never seen (ruled out at the night's addresses).

**What tells these apart** (one stall, read before the watchdog acts; the reads are root, so the top runs them):
- `amdgpu_fence_info` per ring: emitted − signaled = jobs on the hardware (at most 2). BC5's in-flight count for that ring minus this = jobs still in the scheduler. A ring with emitted = signaled while BC5 counts jobs on it holds them in the scheduler, not in a CP poll.
- The tracefs events `gpu_scheduler:drm_sched_job_unschedulable` (it names the fence a held job waits for, `sched_entity.c:498-500`), `drm_run_job` and `drm_sched_job_done`, enabled for the run.
- For a ring with emitted > signaled: debugfs `amdgpu_ring_<name>`, whose read pointer gives the packet the CP is on, against the job's IB; and the label's value read by the CPU at that moment, against the packet's reference and mask.

## 18. Does a RELEASE_MEM land while its own queue then waits? `kit/relwait.c` (2026-11-26; the top's order of ~05:15)

**The question** (the top, from exp 0439's pin-boot record):
- The third title's queue-24 job stood in a `WAIT_REG_MEM` at dword 226, after passing a `RELEASE_MEM` at dword 211 that writes label `0x20000082e0` = N.
- A second later the label still held N−1, and the GFX job waiting for it never moved.
- One compute ring of the stock driver shows the same shape, with no title memory: IB = release(L1 = 1), wait(L2 == 1), marker(L3 = 1). The CPU polls L1 for 2 s while the queue waits, then writes L2 = 1 and waits for the fence.

### 18.1 The title's packets (exp 0439's dump `~/bc5-data/captures/play-20261126-0442/gc/rr-010863-acb-q24-r2.bin`, the title's dwords before the backend filter)

| dword | packet | decoded |
|---|---|---|
| 205-210 | `00000000 00000000` ×2, `00000019 00000300` | type-0 two-dword headers (exp 0439) |
| 211 | `c0064900 00000528 40010000 000082e0 00000020 0000030d 00000000 00000000` | `RELEASE_MEM`: event `0x28` `BOTTOM_OF_PIPE_TS`, index 5; dword 2 = `DATA_SEL 2` (64-bit data), `INT_SEL 0`, **`DST_SEL 1` = "TC/L2"** (`nvd.h:387-390`, `kfd_pm4_headers_ai.h:481-482`); address `0x20000082e0`, data `0x30d` |
| 219 | `c0017900 00000342 c2000000` | `SET_UCONFIG_REG` (0x79, `nvd.h:535-536`), offset 0x342 → `0xC342` = GC seg 1 (0xA000, `cyan_skillfish_ip_offset.h:67`) + 0x2342 = **`SQ_THREAD_TRACE_USERDATA_2`** (`gc_10_1_0_offset.h:7549-7550`) |
| 222 | `c0027900 00000342 c8010020 10484630` | the same register and `_USERDATA_3` (`:7551-7552`). These are thread-trace markers: they do nothing while thread trace is off. That is TODO(verify) on this box, though nothing in BC5 turns thread trace on |
| 226 | `c0053c00 00000013 10484630 00000020 00000001 ffffffff 00000019` | `WAIT_REG_MEM`, equal, memory, ME; address `0x2010484630`, ref 1, mask all, poll interval 0x19 |
| 233 | `c0017900 00000342 c8000000` | marker again |

- **BC5 submits dword 211 unchanged** (exp 0439):
  - The CS_DONE → BOTTOM_OF_PIPE rewrite (`policy.cpp:694`) needs event index 6 and `DATA_SEL 0`, and it is off on a compute ring.
  - `clear_int_sel` finds `INT_SEL` 0 and has nothing to clear.
  - The top's suspicion that BC5's rewrite causes this does not apply to this packet.
- **What is left is `DST_SEL 1`:** the release writes into the GPU's L2, not to memory. The packet's dword 1 asks for no L2 write-back (no GCR bits). With a GTT label mapped NC (`gmc_v10_0.c:488-493`), the line can stay in the GPU's L2.
  - The CPU reads memory, so it would still see N−1. That covers BC5's host-side reads and the CPU's view of the label.
  - Whether the GFX ME's `WAIT_REG_MEM` reads through the same L2, and so sees N, is TODO(verify).
  - On the console the CPU and GPU share memory, and whether its L2 is coherent with the CPU is not in any public source (TODO(verify)).
  - relwait's `title` arm (this packet exactly) against `title-mc` (the same with `DST_SEL 0`) measures the first part directly.

### 18.2 The run of 06:06 on the stock boot of 06:05:08, and the R55 break

- **The slot:** x443d through `lockrun443.sh`, lock line at 06:06:07, released by its trap at 06:06:18. The build was relwait.c `55cd6a30`, the first version, without the `title` arms; binary `f3fdb354`.
- **Arm `kernel` (the first GPU job of this session on that boot): STUCK.**
  - The kernel logged `ring comp_1.1.0 timeout, signaled seq=2, emitted seq=3` at 06:06:17, then `Ring comp_1.1.0 reset succeeded`. bc5-gpu-watch armed and disarmed.
  - The devcoredump is `~/bc5-data/captures/devcoredump/20261126-060617-devcd1.txt` (cited by path, not committed). Its block for MEC1 pipe 1 queue 0 (= `comp_1.1.0`) has `CP_HQD_IB_BASE_ADDR` = `0x1_00001000`, which is relwait's IB, and `CP_HQD_IB_RPTR` = 8: the CP had read dwords 0-7, the release, and its IB read pointer stood at the start of the `WAIT_REG_MEM`. **Corrected 06:20:** whether the CP was inside the wait or still inside the release cannot be told from this register alone. Whether IB_RPTR counts dwords fetched or dwords executed is TODO(verify). The block's MEC1 header dump (8 entries, as printed: `c0000b00 c0053c00 c0000900 c0000e00 c0000b00 c0053c00 c0000900 c0000e00`, a repeating group of four; a repetition would fit a poll loop, TODO(verify)) holds `c0053c00`, a WAIT_REG_MEM header, but the kernel's own ring also emits WAIT_REG_MEM (pipeline sync), and the dump's order and scope are not documented; it does not settle it either.
  - **The CPU had written L2 = 1 at the latest 2 s after the submit** (relwait writes it unconditionally and reached its end with rc 3). The CP still polled for about 8 s more, until the 10 s timeout.
  - The arm's own output file, which said whether L1 had landed, was lost: overwritten, see below.
- **The R55 break, this session's fault:**
  - At about 06:06:16 I scp'd a new `x443d.sh` and `relwait-run.sh` over the running ones, to add the `title` arms.
  - Bash reads a script as it runs, so when `relwait-run.sh` ended with its STOP, `x443d.sh` was read on at its old offset in the new file and ran its tail again: the dry runs, then `relwait-run.sh` once more.
  - Right after the reset, on the same boot, two more GPU arms ran:
    - `kernel`: L1 landed after 122 µs, job done at 11.8 ms;
    - `bop`: L1 landed after 7.2 ms, job done at 7.2 ms;
    - both with no new kernel line.
  - The third arm, `title-mc`, was unknown to the old binary and was refused (rc 2), which stopped the series. Those two arms should not have run; their results count only as "from a boot after a reset".
- **The fix:**
  - `x443d.sh` now copies relwait.c, relwait-run.sh and itself into `OUTDIR/kit` (read-only, with md5s) and runs only that frozen copy, so an edit in the kit cannot reach a running slot.
  - `relwait-run.sh` takes the binary by path and sets `noclobber`, and refuses (STOP) when an arm's file already exists.
  - Recorded in BOX-QUEUE at 06:08:40, and sent to the top at once.
- **IB bytes of the arms that ran** (first build: labels L1 `0x100000000`, L2 `+4`, L3 `+8`; IB at `0x100001000`, 24 dwords):
  - `kernel`: `c0064900 06603514 20000000 00000000 00000001 00000001 00000000 00000000` | `c0053c00 00000013 00000004 00000001 00000001 ffffffff 00000010` | `c0033700 00100500 00000008 00000001 00000001` | `ffff1000` ×4.
  - `bop`: the same with dword 1 `00000528`.

**What it shows so far:**
- On a fresh stock boot, one compute queue did not finish a job of release + `WAIT_REG_MEM` (on a CPU-written GTT label) for 8 s or more after the CPU's write, until the kernel reset the ring. Its IB read pointer stood past the release, at the wait (18.4 weighs where it stopped).
- The same IB, rerun just after the reset (which should not have happened), saw the CPU's write within 0.1 ms.
- That is one occurrence. Two causes are open:
  - a stale line the CP keeps polling: its first read cached in L2 (NC), later polls hitting L2 and never the CPU's write;
  - something particular to the first compute job after boot.
  It is the same class as 0439's stall: a queue waiting on a label whose new value it does not see.
- The CS_DONE question is moot for the title's packet, which already is `BOTTOM_OF_PIPE_TS`.

### 18.3 The next run (needs a clean boot; nothing more on the 06:05 boot; superseded by 18.5, which adds the label MTYPE, the late write and a GPU-side safety release)

- **relwait.c `064b53c0`:**
  - labels 16 bytes apart (a 64-bit release writes two dwords);
  - `DST_SEL` 0 or 1 allowed, 2-3 refused;
  - new arms `title` (`00000528`, `40010000`, exactly dword 211) and `title-mc` (the same with `DST_SEL 0`).
- **The series, in this order, through x443d:** `kernel bop title-mc title csdone csdone-int2`, then each of `kernel title-mc title csdone csdone-int2` with `--dispatch`. The dispatch is IGT's gfx10 compute setup and a lone `s_endpgm`. The first STUCK result or new kernel line ends the boot (R55).
- **The first arm is `kernel` again,** to see whether a fresh boot's first compute wait sticks again. If it does, each further data point needs its own boot. Whether to spend boots on that is the top's decision.
- **What to read for each arm:**
  - L1 landed while waiting, and after how many µs;
  - L3 = 1 only after the release;
  - for `title`, whether the CPU sees L1 at all before the job's end-of-job fence. The kernel's fence carries `GL2_WB` (`gfx_v10_0.c:8729-8735`), which would write the L2 line back.

### 18.4 The stuck run against the passing ones (written 06:25 for the top's questions; no box GPU work)

**Which arm, and its bytes:**
- The arm was `kernel`, the first arm and the first GPU job of this session on the 06:05:08 boot, binary `f3fdb354`.
- IB at `0x100001000`, 24 dwords (`relwait-20261126/dry-kernel.txt`, printed by the same binary):
  ```
  c0064900 06603514 20000000 00000000 00000001 00000001 00000000 00000000   RELEASE_MEM: CACHE_FLUSH_AND_INV_TS (0x14) idx 5, GCR SEQ|GL2_WB|GLM_INV|GLM_WB, CACHE_POLICY 3; DATA_SEL 1; L1 0x1_00000000 = 1
  c0053c00 00000013 00000004 00000001 00000001 ffffffff 00000010            WAIT_REG_MEM: equal, memory, L2 0x1_00000004 == 1, mask all, poll 0x10
  c0033700 00100500 00000008 00000001 00000001                              WRITE_DATA: memory, WR_CONFIRM, L3 0x1_00000008 = 1
  ffff1000 ffff1000 ffff1000 ffff1000                                       NOP padding
  ```
- No op-0x79 packet was in it (the `title` arms were not in that build). The title's two `SET_UCONFIG_REG` markers are therefore not what stuck this queue.

**Whether L1 appeared while the queue waited: unknown.** That arm's output file was overwritten (18.2). What is known:
- relwait writes L2 only after its L1 poll ends, either at once when L1 lands or after 2 s;
- it ended with rc 3, so it wrote L2 and then waited 3 s for the fence;
- the kernel's 10 s timeout came at 06:06:17, about 10 s after the submit (lock line 06:06:07).

**Why the CPU's release of L2 did not end the job: the safety rested on an assumption that BC5's own code already records as false.**
- **relwait's label BO:**
  - `amdgpu_bo_alloc` in GTT with flags 0, so TTM caches it (`amdgpu_ttm.c:1212-1215`: write-combined only with `CPU_GTT_USWC`). The CPU mapping is write-back cached, not write-combined.
  - GPU pages are `SNOOPED` (`amdgpu_ttm.c:1440-1460`).
  - It is mapped by `amdgpu_bo_va_op`, i.e. the default MTYPE, which gfx10 maps to NC (`gmc_v10_0.c:488-493`).
  - The CPU store is `L[OFF_L2] = 1` followed by `__sync_synchronize()` (a full fence). So a 4-byte store held in a write-combining buffer is ruled out for this buffer.
- **BC5's backend** (wt0439 `backend/src/direct.cpp:505-509`, `298fdccb`, from exp 0016) maps its scratch `AMDGPU_VM_MTYPE_UC`, because "a buffer read once by the GPU and then rewritten by the CPU is served from the GPU L2 on the next fetch (CPU-side coherence does not reach it)". That was found for IB fetches (eight resets).
- **The same mechanism fits this run.** The CP's first poll of L2 reads 0 into its L2 under NC. The CPU's later write goes to memory: the snoop covers CPU caches, not the GPU's L2. Every further poll then hits the stale line until it is evicted, which in an idle GPU may be never.
- **It also fits the passing runs.** They both wrote L2 early: at 122 µs (`kernel`) and at 7.2 ms (`bop`), right after L1 landed. They plausibly did so before the CP's first read of L2, so the line came in holding 1. The stuck run's write came late: if L1 did not land quickly, the write came 2 s after the submit, long after the first poll.
- This is an inference, not a measurement:
  - whether `WAIT_REG_MEM`'s memory reads go through L2 like IB fetches is TODO(verify);
  - the stuck run's L1 timing is lost.
- The poll interval is 0x10 in all three runs (the title's wait uses 0x19), so it does not differ between stuck and passing.
- **Where it stopped, release or wait:**
  - IB_RPTR 8 says the release had been read and the wait was next. The stale-line account puts it in the wait.
  - A release that never completes would also fit IB_RPTR 8. Against it, the same release completed in 122 µs in the next run.
  - Not settled; 18.5's arms separate the two.

**Which memory each label uses, before generalising:**

| Label | Memory | GPU mapping | CPU writes it? |
|---|---|---|---|
| relwait's L1-L3 | its own GTT BO (`amdgpu_bo_alloc`, cached, snooped) | default MTYPE = NC | L2: yes, the release |
| BC5's scratch / IBs | GTT, `CPU_GTT_USWC` (`direct.cpp:325`, `:1826`) | **MTYPE_UC** (`:505-511`, `:1828`) | yes, every submit |
| a title's labels, e.g. `0x20000082e0` | the title's guest memory, imported as **userptr** (`direct.cpp:780-812`, `amdgpu_create_bo_from_user_mem`) | `R|W|X` with no MTYPE flag (`:803-806`) = default **NC** | yes: the title's own CPU writes, and exp 0439's watchdog releases |

- The rule BC5 applies to its scratch is not applied to guest memory. A title's label that the GPU has polled once and the CPU then writes can stay stale in the GPU's L2, by the same mechanism.
- Conversely, a GPU write with `DST_SEL 1` (TC/L2), the title's release at dword 211, may sit in the L2 unseen by the CPU, and so by BC5's host-side reads, until written back.
- Both are TODO(verify), and both point at the same knob: the MTYPE of guest-memory mappings that carry labels.
- **On the console**, the CPU and the GPU share one memory. Whether its GPU L2 is coherent with CPU writes is not in any public source (TODO(verify)). If it is, BC5's NC mappings are a difference from the console, not a title bug.
- Exp 0439's watchdog drained the queues every time on the night's pin boot. Its CPU writes therefore did end those waits, perhaps by eviction or by other traffic. This run shows that this is not guaranteed on an idle queue.

### 18.5 The next relwait (a design, not yet written; it runs after exp 0446's runs on the 06:07:31 boot, and only on the top's word)

- **`--label-mtype nc|uc`:** map the label BO by `amdgpu_bo_va_op_raw` with the default (NC) or `AMDGPU_VM_MTYPE_UC`, as BC5's scratch.
- **`--late-ms N`:** the CPU writes L2 only N ms after it has seen L1. That guarantees the CP has polled first, which is the stuck run's suspected order.
- **A GPU-side safety release:** if the job has not finished 500 ms after the CPU's write, a second job on another compute ring writes L2 with `WRITE_DATA` (WR_CONFIRM). A GPU write goes through the L2 and so updates the stale line. That keeps every arm under 3 s whichever account is right. Whether it does update the line is the one open point (TODO(verify)). If even that does not end the job, the result is STUCK and the boot is spent, as before.
- **Arms:** `kernel` with `--label-mtype uc --late-ms 200`, the expected pass, first; then the same with `nc`, the expected stale line, released by the GPU-side write. Then the `title` / `title-mc` pair for `DST_SEL`, with L1 polled by the CPU, both mapped NC and UC.

## 19. Label visibility on the stock driver: `kit/relwait2.c` (2026-11-26, boot 06:13:35, clean; slots x443e 07:15:49 and x443e2 08:38:34)

**The question** (the top, ~06:55, after 18.4): does a value reach a queue that is already polling it, and the CPU? That is measured against two things:
- the label's GPU mapping: default MTYPE (NC) against `AMDGPU_VM_MTYPE_UC`;
- the release's destination: `DST_SEL` TC/L2, the third title's, against memory.

The test needs no title and no pin boot. The design is in the header of `relwait2.c` (`5dff002e`); the slot is `x443e.sh` (frozen copy, arm range, risk order).
- **Labels:** one 4 KiB GTT BO, each label in its own 256-byte slot: L1 `0x1_00000000`, LA `+0x100`, LB `+0x200`, L2 `+0x300`. IBs at `0x1_00001000`.
- **`rel` arms:**
  - B, on the GFX ring and submitted first, polls L1 for 20 ms.
  - Then A, on a compute ring, runs the title's `RELEASE_MEM` (dword 1 `0x00000528`, DATA_SEL 2, DST_SEL 1 or 0) of L1 = 1, and marks LA.
  - The CPU polls L1, LA and LB.
- **`cpuw` arms:** A, on a compute ring, polls L2; the CPU writes L2 = 1 plus a full fence 200 ms later.
- **Last-resort release, independent of any CPU write:** job C on the other engine runs the kernel's own `ACQUIRE_MEM` (GCR `0xC3B1`, `gfx_v10_0.c:9479-9500`), then a GPU `WRITE_DATA` of the label, 2 s after the release.

**IB bytes:**
- B: `c0053c00 00000013 00000000 00000001 00000001 ffffffff 00000010` | `c0033700 00100500 00000200 00000001 00000001` | `ffff1000` ×4
- A (`rel`): `c0064900 00000528 40000000` (DST_SEL memory) or `40010000` (TC/L2), then `00000000 00000001 00000001 00000000 00000000` | `c0033700 00100500 00000100 00000001 00000001` | `ffff1000` ×3
- A (`cpuw`): `c0053c00 00000013 00000300 00000001 00000001 ffffffff 00000010` | `c0033700 00100500 00000100 00000001 00000001` | `ffff1000` ×4
- C: `c0065800 00000000 ffffffff 00ffffff 00000000 00000000 0000000a 0000c3b1` | `c0033700 00100500 <label> 00000001 00000001` | `ffff1000` ×3

| # | Arm | CPU sees the value | The waiting queue passes | Result |
|---|---|---|---|---|
| 1 | `cpuw uc` | (CPU writes) | 78 µs after the CPU's write | SEEN |
| 2 | `rel uc mc` | 95 µs after A's submit | 95 µs | SEEN |
| 3 | `rel uc l2` | 101 µs | 101 µs | SEEN |
| 4 | `rel nc mc` | 98 µs | 98 µs | SEEN |
| 5 | `cpuw nc` | (CPU writes) | **not within 2 s**: only after C | **NOT SEEN** |
| 6 | `rel nc l2` | 79 µs | 79 µs | SEEN, but see the caveat |

- About 0.1 ms is the floor of the CPU's poll loop plus submit latency.
- No amdgpu kernel line in either slot: the boot's count stayed at 4, all of them the usual non-fault lines. Both locks were released by their traps.

**What it settles:**
- **A queue that is already polling a default-mapped (NC) label does not see a CPU write to it** (arm 5: 2 s and more). The same queue with the label mapped UC sees it in 78 µs (arm 1).
  - That is the mechanism behind 18.2's stuck run, and the one BC5's own exp 0016 note describes for IB fetches (`direct.cpp:505-509` in exp 0439's tree).
  - C both writes the GL2 line back and invalidates it, and writes the label from the GPU, so arm 5 does not say which of the two ended the wait.
- **A GPU release is seen by a polling GFX queue within about 0.1 ms** with either mapping and either destination (arms 2-4 and 6): the GPU's waiters share the GL2.
- **For the title:** guest memory is NC (18.4). So the labels its CPU writes for a GPU wait, and exp 0439's watchdog releases, can be invisible to a queue already polling them. A UC mapping of label-carrying guest memory is the fix to test first; exp 0439 has the switches (`LABEL_UC`).

**Caveat on arm 6:**
- A's job ends right after its release, and the kernel's end-of-job fence carries `GL2_WB` (`gfx_v10_0.c:8729-8735`), which writes the L2 line back to memory. The CPU's 79 µs may come from that write-back, not from the release itself.
- The title's job goes on after its release (to the wait at dword 226).
- So arm 6 shows that a GPU waiter sees a TC/L2 release at once. It does not show that the CPU, and so BC5's host-side reads, would see it while the releasing job keeps running.
- That needs an arm 7: A holds after its release, on a label only C releases, while the CPU polls L1. It is proposed to the top and not written.

**Runtime rule (the maintainer, 11-26):** a fix must not key on a title. A UC mapping for memory that carries labels, chosen from what the jobs carry (a `WAIT_REG_MEM` or release address), fits that rule; a per-title list does not.

### 19.1 The pin boot and exp 0439's every-mapping-uncached switch: nothing needed on the kernel side (2026-11-26 ~09:00)

- **The VA ioctl accepts the MTYPE bits.** `amdgpu_gem_va_ioctl`'s `valid_flags` include `AMDGPU_VM_MTYPE_MASK` (`amdgpu_gem.c:840-843`). The mapping's flags reach the PTE through `amdgpu_gmc_get_vm_pte` (`amdgpu_vm.c:1395`) and `gmc_v10_0_get_vm_pte`, which sets `MTYPE_UC` for `AMDGPU_VM_MTYPE_UC` (`gmc_v10_0.c:488-503`). The same path serves userptr BOs, i.e. guest memory, and GTT BOs.
- **Shown on this driver:** relwait2's arms 1-3 mapped their label BO UC with `amdgpu_bo_va_op_raw` on the stock module, and it took effect (§19, arm 1 against arm 5).
- **Patches 0001 and 0003** touch none of `amdgpu_gem.c`, `amdgpu_vm.c` or `gmc_v10_0.c` (grep of both patches: 0 hits). The pin module maps memory exactly as the stock module does, so exp 0439's switch needs nothing from the kernel or the loader.
- **Cost:** a UC mapping makes every GPU access to that memory bypass the GL2. Mapping all guest memory UC is a diagnosis setting. Its fps cost is to be measured on lean, and a narrower rule (only memory that carries labels, chosen from what the jobs carry) is the likely fix. That rule is exp 0439's to build.
- **Modules ready on the box (checked 09:00):**
  - route 2 (0001): `pin-735ogc2/amdgpu-pin.ko` `c0f3f9a7`;
  - route 3 (0001 + 0003): `pin735-0003/amdgpu-pin.ko` `30632f08`, MANIFEST OK, loader v3.3 `348bceea` beside it.
  - Kernel `7.3.5-ogc2.1`, unchanged since the build.
  - 0003's first boot still needs the maintainer at the box or the proven plug, with `TRIAL_PARAMS="compute_pin=1 num_kcq=32"`, and the top's sudo `check` first.

## 20. Design note: serving GPU write faults on lazily imported guest memory (2026-11-26; source reading only, nothing built or run)

**The problem** (the top, ~09:30):
- BC5 imports guest direct memory to the GPU lazily: a 2 MiB chunk becomes a userptr BO when the CPU first writes it. The GPU side of chunks never written is covered by a read-only mapping of zero pages.
- A title whose GPU writes a chunk first takes a permission fault. The third title did so this morning at 2.745 s: a shader store through the texture cache, `PROTECTION_FAULT_STATUS 0x00541041`. The job timed out 10 s later; the first ring reset succeeded and the second failed.
- Importing everything at map time fixes that title, but exhausts memory on another (12.4 GB of GPU-writable direct memory, mostly never touched).

**The question:** can the driver serve the fault instead, committing memory only where the GPU or the CPU really writes?

Source K = v7.3.5-ogc2 `e330c7ba`, as everywhere in this record. "This chip" is GC 10.1.3, Cyan Skillfish.

### 20.1 What happens today on a GPU VM fault

- **The status word decodes as a write permission fault by the texture cache.** By the field layout `gc_10_1_0_sh_mask.h:12143-12152`, `0x00541041` reads:
  - `MORE_FAULTS` 1;
  - `WALKER_ERROR` 0;
  - `PERMISSION_FAULTS` 0x4;
  - `MAPPING_ERROR` 0;
  - `CID` 8 = **TCP**, the texture cache (`gfxhub_v2_0.c:34-53`, the hub this chip uses, `gmc_v10_0.c:596-608`);
  - `RW` 1 = **write**;
  - `ATOMIC` 0;
  - `VMID` 5.

  That is a store to a page whose PTE is valid but read-only: the zero cover. The per-bit meaning of `PERMISSION_FAULTS` is TODO(verify); 0x4 = write is consistent with `RW`.
- **This chip runs with retry faults off.**
  - `amdgpu_gmc_noretry_set` sets `noretry = 1` for every GC ≥ 10.1.0 unless `amdgpu.noretry` says otherwise (`amdgpu_gmc.c:1000-1019`; the parameter, `amdgpu_drv.c:709-716`, defaults to -1).
  - The hub then programs `RETRY_PERMISSION_OR_INVALID_PAGE_FAULT = !noretry` = 0 in every `GCVM_CONTEXT1_CNTL`, "to suppress VM fault storm" (`gfxhub_v2_0.c:311-314`).
  - It also sets every `*_PROTECTION_FAULT_ENABLE_DEFAULT` to 1 (`:294-307`). In `GCVM_L2_PROTECTION_FAULT_CNTL` it sets the same defaults and clears `CRASH_ON_NO_RETRY_FAULT`, because `vm_fault_stop` defaults to 0, "never" (`gfxhub_v2_0.c:392-426`, `gmc_v10_0.c:942-946`, `amdgpu_drv.c:452-456`).
- **What the faulting access does:** with retry off and `ENABLE_DEFAULT` set, the hub completes it against the default page, the device's dummy page (`gfxhub_v2_0.c:177-179`, `:218`). A store goes there and is lost; a load returns the dummy page's contents.
  - The interrupt (`gmc_v10_0_process_interrupt`, `gmc_v10_0.c:99-168`) reads and clears the status, records it in the VM's fault cache and prints it. It does not touch the job.
  - **Why the job ran on into the 10 s timeout is therefore not the fault itself.** Two readings are possible:
    - after a lost store, something downstream waits for data or a label that never arrives: a `WAIT_REG_MEM`, or a shader polling memory;
    - or gfx10's SQ treats the no-retry XNACK as fatal for the wave.

    The source does not settle it (TODO(verify)). The devcoredump of that hang shows which: the queue's read pointer, `CP_HQD_IB_RPTR` against its IB, and the SQ wave state. That is exp 0439's file to read.

### 20.2 Retry faults on this chip, and what serves them

- **The interrupt side exists on gfx10.**
  - With `noretry=0` the hub raises retry faults. `gmc_v10_0_process_interrupt` sends them to `amdgpu_gmc_handle_retry_fault` (`gmc_v10_0.c:117-123`).
  - Without a retry CAM (gfx10 has none) that function filters duplicate faults by address and timestamp (`amdgpu_gmc_filter_faults`, `amdgpu_gmc.c:430-...`).
  - It then delegates the first fault to the software IH ring, because navi10's IH has no hardware ring 1/2 (`navi10_ih.c:619-625`, `amdgpu_gmc.c:569-588`, `amdgpu_irq.c:547-548`). The ring holds 16 KiB, "enough for 512 CAM entries" (`amdgpu_ih.h:31`).
  - The worker calls `amdgpu_vm_handle_fault` (`amdgpu_vm.c:3008-3100`).
- **What that handler does today:**
  - **For an ordinary DRM client's VM** (`is_compute_context` false) it serves nothing: it maps the faulting page to the dummy page read/write/execute, because `vm_fault_stop` is 0 (`:3070-3074`). The retry then succeeds against the dummy page: the same loss as today, by another route.
  - **For a compute VM**, a VM a KFD process has acquired, it calls `svm_range_restore_pages` (`:3032-3044`). Only if that fails does it write an invalid PTE combination, `AMDGPU_VM_NORETRY_FLAGS`, "to force a no-retry-fault" (`:3064-3069`). That turns an unservable fault back into today's dummy-page completion, which is a built-in guard against an endless retry.
- **What `svm_range_restore_pages` needs** (`kfd_svm.c:3067-…`):
  1. `KFD_IS_SVM_API_SUPPORTED`: a device-private pgmap or `apu_prefer_gtt` (`kfd_svm.h:209-210`). **This chip has it.** It is an APU (`amdgpu_drv.c:2177-2181`) whose VRAM carve-out (512 MiB) is smaller than its GTT, so `apu_prefer_gtt = true` (`amdgpu_ttm.c:2224-2226`), and `kgd2kfd_init_zone_device` returns early for such a device (`kfd_migrate.c:1056-1057`). The kernel is built with `CONFIG_HSA_AMD_SVM=y`, `CONFIG_HMM_MIRROR=y` and `CONFIG_DEVICE_PRIVATE=y` (the box's `kernel.config`).
  2. A KFD process for the faulting PASID, with **`xnack_enabled`**. Upstream refuses that on this chip: `kfd_process_xnack_mode` returns false for GC 10.1.1 up to before 12.1, because "GFXv10 and later GPUs do not support shader preemption during page faults. This can lead to poor QoS for queue management and memory-manager-related preemptions or even deadlocks" (`kfd_process.c:1632-1640`). XNACK is also global on gfx10, not per process (only `KFD_SUPPORT_XNACK_PER_PROCESS` devices choose per process, `:1624-1630`), so the module needs `noretry=0` too.
  3. A CPU mapping (VMA) at the faulting address. With no registered SVM range, the function creates an "unregistered" range from the VMA (`svm_range_create_unregistered_range`, line +109 of the function). It then faults the CPU pages in with HMM, at the range's granularity (2 MiB by default), and maps them. This fits BC5 exactly, because **BC5 maps guest memory at GPU VA = CPU VA** (wt0439 `backend/src/direct.cpp:803-806`).
- **Reusing it from a DRM client:**
  - A process can open `/dev/kfd` and hand KFD its render-node VM (`AMDKFD_IOC_ACQUIRE_VM`, `kfd_chardev.c:1047`). That runs `amdgpu_vm_make_compute`, after which faults in that VM go to SVM. Its page-table updates then run on the CPU on this device, because the whole carve-out is CPU-visible (`amdgpu_vm.c:2864-2879`, `:2726-2744`), not on SDMA.
  - It then sets XNACK on (`kfd_ioctl_set_xnack_mode`, `kfd_chardev.c:1761-`).
  - So the machinery can be reused without a new fault path. What blocks it on this chip is a policy line (item 2), not missing code.
- **A minimal DRM-only equivalent** (design B):
  - a userptr BO flagged "fault-populated", PTEs invalid until a fault, and a branch in `amdgpu_vm_handle_fault`'s non-compute path that runs `hmm_range_fault` for the faulting 2 MiB and writes the PTEs, with an `mmu_interval_notifier` clearing them on invalidation;
  - TTM populates a userptr BO all at once, so each lazy chunk would have to be its own BO, created in the fault path outside any CS BO list. Or the PTEs are written without a BO, as SVM does.
  - That reimplements a slice of `kfd_svm.c`: several hundred lines and new locking. **Design A reuses SVM; design B is the fallback** only if KFD itself is in the way.

### 20.3 The read side

- With SVM, the zero cover goes away: lazy chunks have **no** DRM mapping at all.
  - A GPU read faults like a write; `hmm_range_fault` without write access maps the CPU's shared zero page for untouched anonymous memory. TODO(verify) that SVM requests no write access on a read fault.
  - A later GPU write faults again as a write, the CPU side copies on write, and the notifier invalidates the old mapping.
  - So the cover and the write case become one mechanism, and memory is committed on the first write, CPU or GPU.
- **The rule that follows:** a lazy chunk must never also be imported as a userptr BO. SVM's later invalidation would clear the BO's PTEs, and an SVM fault in a BO-mapped range would map over them. BC5's lazy import on CPU write stops for the SVM-covered area: CPU writes just populate CPU pages, and the GPU faults them in.

### 20.4 Cost and risk

**Cost:**
- One served fault = interrupt, delegation to the soft ring (a work item), `svm_range_restore_pages`, `hmm_range_fault` over 2 MiB (populate and zero up to 512 pages), CPU PTE writes, a TLB flush, and the retry.
- **Not measured.** A guess of 0.1-1 ms per chunk, dominated by zeroing 2 MiB, is TODO(verify).
- Faults are served by one worker, so a level load that touches hundreds of chunks costs hundreds of these in series: 0.1-0.5 s at the guess. The faulting waves stall meanwhile, but are not lost.

**Risks:**

| What can go wrong | Guard |
|---|---|
| **Replay of xnack-off shader code.** A retried memory instruction must find its source registers intact. Code compiled without the `xnack` feature may reuse them in a clause. Whether the console's shaders are replay-safe is unknown (the LLVM AMDGPU docs describe the feature for GFX10.1; TODO(verify)). A wrong replay corrupts data silently. | The experiment uses a real shader store, IGT's `bufferclear_cs_shader_gfx10` (MIT, `lib/amdgpu/amd_shaders.c:294-309`, a `buffer_store_format_xyzw`), and checks every value written. A title run checks rendering. |
| **Upstream's stated reason:** no shader preemption during a fault on gfx10, so queue management or eviction that needs preemption can deadlock. | BC5 uses kernel queues only, with no KFD user queues and nothing that preempts them, and SVM memory is system memory (no VRAM migration, `best_loc` 0 on this APU). Remaining exposures: GPU reset and suspend while waves are stalled. |
| **A fault that cannot be served:** no VMA, or no write permission (`svm_fault_allowed`, function line +148). | `amdgpu_vm_handle_fault` writes `AMDGPU_VM_NORETRY_FLAGS` when SVM fails (`amdgpu_vm.c:3064-3069`): the access completes on the dummy page as today, with no endless retry. |
| **Fault storm:** many waves retry the same page; the IH ring overflows. | Faults are filtered by address and timestamp before delegation. The soft ring holds about 512 entries. Retries re-raise anything dropped. Upstream's reason for `noretry=1` (`gfxhub_v2_0.c:311`) stays a cost to measure. |
| **`noretry=0` is global.** The desktop and every RADV client get retry faults too. For their (non-compute) VMs the outcome stays a dummy-page mapping (`amdgpu_vm.c:3070-3074`), by retry instead of directly. | Only through the pin-once loader, one boot at a time. |
| **A ring the title waits on** stalls while its wave waits for the fault. Other queues go on (§15: a waiting queue does not block its pipe neighbour). A slow fault delays the title's waits, which is a frame-time cost, not a deadlock. | The guard is the 10 s lockup timeout, as now. |
| **KFD must be on.** With patch 0003 at `num_kcq=32` KFD is skipped (§17.1). | Design A runs on 0001 (8 kernel rings) or 0003 with `num_kcq` ≤ 31. |
| **The same chunk lazily imported as a BO and covered by SVM.** | 20.3's rule; the BC5 side must keep the two areas disjoint. |
| **A process exit or `munmap` during a fault.** | SVM's drain (`drain_pagefaults`) and the VMA-removed path (function lines +36, +142) handle it, as upstream. |

### 20.5 The smallest experiment

1. **Patch 0004 on top of 0001:**
   - a module parameter `bc5_gfx10_xnack` (default 0);
   - when it is 1, `kfd_process_xnack_mode` skips the GFX10 refusal (`kfd_process.c:1637-1639`).
   - About 10 lines.
   - Loaded by pin-once v3.3 with `TRIAL_PARAMS="compute_pin=1 noretry=0 bc5_gfx10_xnack=1"`. The 0001 module's `num_kcq` stays 8, so KFD is on.
2. **`kit/lazywr.c`, a stand-alone test like pinwait:**
   - mmap 64 MiB anonymous, untouched;
   - open the render node and `/dev/kfd`, `AMDKFD_IOC_ACQUIRE_VM` the render fd, `AMDKFD_IOC_SET_XNACK_MODE` 1;
   - submit IGT's gfx10 bufferclear dispatch with a buffer descriptor whose base is inside the mmap, at the same VA.
   - Arms:
     - (a) one store into an untouched chunk: the data must be there for the CPU after the fence, RSS up by one granule only, and submit-to-fence time recorded;
     - (b) read first, then write;
     - (c) one dispatch storing into 256 chunks: total time, the guess of 20.4 measured;
     - (d) a store to an address with no VMA: the job must complete, the store dropped, a fault line logged, and no hang;
     - (e) a control on the stock boot: the same program must refuse at SET_XNACK_MODE.
   - `--submit` off by default, every job bounded, stop rules as §16.4.
3. **Only after (a)-(d) pass,** a title run with the BC5 side changed: SVM for the lazy area, no zero cover, no lazy BO import there.

### 20.6 The console

- A title's direct memory on the console is physical memory, allocated and committed when the title allocates it, and mapped by its own calls. That is what the PS4 system calls of the same names do in public documentation (psdevwiki's PS4 kernel pages; TODO(verify) for the PS5).
- A GPU write to direct memory the title has mapped never faults there.
- Serving faults would therefore be a **host-side economy**, so that an emulator on a 16 GB box does not commit memory a title reserves but never touches. It is not console behaviour.
- BC5's guest memory stays at the addresses the title chose either way: only when the host backs it with pages changes.

### 20.7 What source alone could not settle

- What the SQ does on a no-retry fault on gfx10, and why this morning's job ran into the timeout (the devcoredump decides).
- Whether retried memory instructions of the console's shaders are replay-safe.
- The real cost of one served fault, and of a storm.
- Whether a read fault maps the zero page without allocating.
- Whether anything on this box preempts a queue whose wave is waiting for a fault (GPU reset and suspend aside).

## 21. Route 4 prepared: patch 0004, `kit/lazywr.c`, loader v3.4 (2026-11-26; the top's GO of ~13:00; nothing booted)

### 21.1 This morning's fault, from the records that survived (read-only, the top's GO)

- **What survived:**
  - no devcoredump of the 10:15:05 or 10:15:15 timeouts (the newest dump is from 06:12);
  - the previous boot's journal, which ends at 10:15:15;
  - exp 0439's fault record `faults/20261126-101456`;
  - the stall sampler's `gpu-stall/event-20261126-101456-gfx_0.0.0`: five register samples from 0.5 to 1.7 s into the stall, a summary and kmsg.
- **The journal:**
  - From 10:14:54.718: a series of `[gfxhub] page fault (src_id:0 ring:32 vmid:5 pasid:306)` lines from the emulator's `bc5-ring` thread, all with `GCVM_L2_PROTECTION_FAULT_STATUS 0x00541041` (TCP, write, permission). They hit pages `0x50cd640000`-`0x50cd6a7000`, and "79 callbacks suppressed" before the first printed line.
  - 10:15:05.21: `ring gfx_0.0.0 timeout, signaled 3857775, emitted 3857778`; "5064 callbacks suppressed" (fault lines not printed); `Ring gfx_0.0.0 reset succeeded`.
  - 10:15:15.64: the same timeout again; `reset failed`; bc5-gpu-watch crashed the kernel for the reboot.
- **The sampler** (exp 0377's), all five samples:
  - `SPI_CSQ_WF_ACTIVE_STATUS = 0`;
  - `GCVM_L2_PROTECTION_FAULT_STATUS = 0` (already cleared);
  - `CP_STALLED_STAT1 = 0x00000c00`: bits 10-11, "ME has active CE/DE buffer", and none of the stall-on bits (`gc_10_1_0_sh_mask.h:6425-6440`);
  - the GFX ME's last headers: `EVENT_WRITE` (0x46), `ACQUIRE_MEM` (0x58), `DISPATCH_DIRECT` (0x15), `SET_SH_REG` (0x76), `LOAD_SH_REG_INDEX` (0x63) (`nvd.h:61`, `:326`, `:447`, `:512`, `:525`);
  - the last dispatch's registers: `COMPUTE_DISPATCH_INITIATOR 0x41`, dim 8×32×8, threads 4×4×4.
- **What it decides (20.1's open point): not settled.** This section was first written as "the waves had ended"; it was corrected at about 13:40 after decoding the other registers with `gc_10_1_0_sh_mask.h`. Every sample shows:
  - `CP_STALLED_STAT2 = 0x00018000`: **`ME_WAITING_ON_PARTIAL_FLUSH = 1`** and `MEQ_TO_ME_NOT_RDY_TO_RCV = 1`;
  - `GRBM_STATUS = 0xa0403028`: **`SPI_BUSY = 1`**, `CP_BUSY`, `GUI_ACTIVE`, with `DB_CLEAN = 1` and `CB_CLEAN = 1`;
  - `CP_STALLED_STAT3 = 0x00000800`: `CE_WAITING_ON_CE_BUFFER_FLAG`, the constant engine waiting for the draw engine as usual;
  - the ME's last headers: repeated `EVENT_WRITE`.
- **Reading:** the GFX ME waited on a partial flush, an `EVENT_WRITE` that waits for earlier waves to finish, while the SPI still had waves alive.
  - `SPI_CSQ_WF_ACTIVE_STATUS = 0` probably counts compute-queue waves only, so it does not show that the waves had ended (TODO(verify)).
  - Waves that never finish are what 20.1's second reading predicts: waves of the faulting dispatch held by the no-retry fault. A shader spinning on memory that later work writes would look the same.
  - Telling the two apart needs a wave scan (PCs and `TRAPSTS`) at the stall; the sampler took registers only.
- It is also a fault storm: about 5,000 fault interrupts in 10 s from one job, all served today by printing and redirecting.
- **Driver side:** nothing preempts the GFX ring on this box. Mid-command-buffer preemption stays off on bare metal (`amdgpu_mcbp` -1, `amdgpu_device.c:3680-3692`). Sent to exp 0439 (its frame 0x11 question: an end-of-pipe release held back while the ME stands at a later wait).

### 21.2 Patch 0004 (on top of 0001)

`backend/kernel-patches/0004-amdkfd-gfx10-xnack-gate.patch`, `63e94f26`, 15 lines added in 3 files, LF. `git apply --check` passes on v7.3.5-ogc2 `e330c7ba` plus 0001.
- **`amdgpu.h`, `amdgpu_drv.c`:** the module parameter `bc5_gfx10_xnack` (int, 0444, default 0), with its DOC block.
- **`kfd_process.c`:** the GFX10 refusal in `kfd_process_xnack_mode` (`:1637-1639`) gains `&& !amdgpu_bc5_gfx10_xnack`. Nothing else changes.
- **With the parameter 0 the module behaves as 0001** and the refusal stands. The parameter does nothing without `noretry=0`: `kfd_process_xnack_mode` still returns false when `noretry` is set (`:1642-1643`).
- **A consequence to know:** with both on, every KFD process starts with XNACK on, because `kfd_process_create` sets `xnack_enabled = kfd_process_xnack_mode(process, false)` (`kfd_process.c:1704`). Nothing on the box uses KFD today.

### 21.3 Loader v3.4

`kit/pin-once.sh`, `635b6cd9`; v3.3 `348bceea` stays as `kit/pin-once.sh` on the box until the top installs v3.4. v3.4 is staged as `kit/pin-once-v3.4.sh`.
- **The parameters already reach the module:**
  - `TRIAL_PARAMS` is written to the armed directory's `params` (`pin-once.sh:44`, `:272`);
  - the boot script appends them to the kernel line's `amdgpu.*` values by name (`pin-once-boot.sh:126-131`);
  - the next boot is stock as before.
  - The route-4 boot is therefore `TRIAL_PARAMS="compute_pin=1 noretry=0 bc5_gfx10_xnack=1"`, with no new mechanism.
- **The one change:** `check` and `arm` now refuse any `TRIAL_PARAMS` word that is not `NAME=VALUE`, or whose NAME is not a parameter of the module being armed (`modinfo -F parm`). A misspelt or foreign parameter would otherwise make `insmod` fail at boot, after the reboot.
  - Stand-in test of the loop: the route-4 set passes, `bogus=1` and a bare `compute_pin` are refused.
  - The diff is 8 lines added, 1 changed (the version line).

### 21.4 `kit/lazywr.c`

`232047ab`; syntax-checked on the box against its libdrm headers and `linux/kfd_ioctl.h`.
- **Setup, before any BO is mapped:**
  - open the render node and `/dev/kfd`;
  - find the KFD node whose `drm_render_minor` matches; on this box node 1 (`gpu_id` 13480, `gfx_target_version` 100103, read 13:05);
  - `AMDKFD_IOC_GET_VERSION`, `AMDKFD_IOC_ACQUIRE_VM`, `AMDKFD_IOC_SET_XNACK_MODE` (query, then 1).
- **The GPU work is IGT's gfx10 compute path:** `bufferclear_cs_shader_gfx10` (a `buffer_store_format_xyzw`, a texture-cache store like the title's) and `buffercopy_cs_shader_gfx10`. Its state packets and descriptor words come from IGT `9d4b6ef` (MIT; sources in the file's header).
- **The lazy memory** is an untouched anonymous mmap, 2 MiB aligned, never a BO, reached at its CPU address. SVM refuses a fault inside a BO mapping and shrinks to one page near one (`kfd_svm.c:2886-2966`), so lazywr keeps its BOs elsewhere.
- **The seven arms:**

| Arm | What it does | What must hold |
|---|---|---|
| `control` (e) | on a boot without 0004, SET_XNACK_MODE 1 | refused (EPERM); no GPU job |
| `one` (a) | one store into an untouched chunk | data seen by the CPU, the process's anonymous memory up by one granule, submit-to-fence time |
| `readfirst` (b) | a copy from an untouched chunk, then a store into it | the copy reads zeros, the read alone commits nothing (or the number says how much), the store lands |
| `many` (c) | one IB of 256 dispatches, one per untouched chunk | total time, per-chunk time, committed KiB per chunk |
| `alias` (f, the top's) | a memfd mapped twice: GPU stores through A, CPU reads through B, then the reverse | both seen |
| `timing` (g, the top's) | 32 jobs in series into new chunks, against 32 into one populated chunk | the cost of a served fault, as a mean difference and a maximum |
| `novma` (d) | a store to an unmapped chunk | the job completes, with no hang; one kernel page-fault line expected, so it runs last |

- **Safety:** every job is waited for at most 5 s (exit 3 = STUCK, stop by R55); `--submit` is off by default. Without it, the KFD setup runs and the IB is printed.
- The submit-to-fence times include the job's own overhead. "Interrupt to completion" cannot be separated from user space without root tracing; the difference against the populated-chunk jobs is the served fault's share.

### 21.5 The constraints (the top's list)

- **0003 at 32 rings: the conflict is KFD initialisation, not the VM handover or the parameters.**
  - 0003 skips `kgd2kfd_device_init` when amdgpu owns every MEC1 queue (`amdgpu_amdkfd.c`, §17). Then `/dev/kfd` has no device for this GPU, and `ACQUIRE_VM` and SVM are impossible.
  - Route 4 itself needs no KFD user queue: it needs KFD initialised, the process created, the VM acquired and XNACK on.
  - So 0003 with `num_kcq` ≤ 31 leaves KFD at least one HQD, KFD initialises as upstream, and route 4 works. That gives 30 pinned normal rings plus the high-priority ring, against the 31 normal rings route 3 would give.
  - Making 0003 initialise KFD with no queue at all is the other option. Upstream never runs it (§17.1), so it is not proposed.
- **0001's 7 pinned rings coexist with KFD.** 0001 keeps `num_kcq` 8. KFD gets the other 24 MEC1 HQDs, as on stock (the acquire bitmaps are disjoint, `amdgpu_amdkfd.c`, §17.1), and the 11-26 02:08 pin boot's kernel log has `kfd kfd: added device 1002:13fe` (`dmesg-pinboot-20261126-0208.txt`, 15.03 s). Pinning only changes which of amdgpu's own rings an entity uses.
- **What `noretry=0` changes for the desktop:**
  - It is global: every VMID's context gets `RETRY_PERMISSION_OR_INVALID_PAGE_FAULT = 1` (`gfxhub_v2_0.c:311-314`, for contexts 1-15).
  - For an ordinary DRM client (the compositor, RADV games, the browser), a GPU fault no longer completes at once against the default page. It becomes a retry fault that waits for the interrupt path, which then maps the faulting page to the dummy page read/write (`amdgpu_vm.c:3070-3074`), and the retry succeeds there.
  - So a correct program sees no change, and a faulting one sees a slower fault and a page that stays mapped to the dummy page (later accesses no longer fault or print).
  - The fault storm upstream avoids (`gfxhub_v2_0.c:311`) becomes possible for any process.
  - XNACK replay also applies to their shaders. Mesa's shaders for this chip may not be replay-safe either (TODO(verify)), but that matters only in a program that faults.
  - All of it lasts one boot (pin-once).
- **Replay safety of console-compiled shaders is the open risk.** So the first title test, after lazywr passes, is a log-and-compare run, not a play:
  - the same title start twice, once on the stock route with eager import and once on route 4;
  - frames and the labels the title's queues wait on compared, with the census;
  - no player input.

### 21.6 What happens next

1. **x443f (queued, CPU only, no GPU job):** build `pin735-0004` (`PATCH="0001 0004"`), trim it, compile lazywr, run its dry runs (arm `control` must say REFUSED on the stock boot), and `pin-once.sh check` of the new directory as the user, with the route-4 `TRIAL_PARAMS`. It runs from a frozen kit copy and waits for no lock, no emulator and no compiler.
2. **The top:** read the 0004 diff, loader v3.4's diff and the md5s; install v3.4; `check` with sudo.
3. **The first boot of the 0004 module:** with the maintainer at the box or the plug proven, like 0003.
4. **lazywr's arms on that boot,** in the order `one`, `readfirst`, `alias`, `timing`, `many`, `novma`. Stop at the first STUCK or new kernel line, except `novma`'s one expected page-fault line.

### 21.7 x443f ran (2026-11-26 13:19-13:25:59, stock boot, CPU only, lock released by its trap)

- **`pin735-0004` built**, `PATCH="0001 c4e7133c, 0004 63e94f26"` on v7.3.5-ogc2 `e330c7ba`:
  - **"ALL CHECKS PASSED", PIN `cf00ec7b8ee739e5d22478d56751a39d`**; the stock rebuild is `bea61d7e`;
  - the module's parameters are the installed module's plus `compute_pin` and `bc5_gfx10_xnack` (`noretry` is upstream's);
  - the only build warning is pahole's version notice;
  - trimmed to 93 MB, MANIFEST OK, loader v3.4 (`635b6cd9`) and `pin-once-boot.sh` (`f0461086`) beside it.
- **lazywr** `1342b219` (source `232047ab`), built with no warning:
  - arm `control` on this stock boot: **"XNACK refused"**, PASS;
  - the six other arms' dry runs set KFD up (VM acquired, XNACK query) and printed their IBs.
- **`pin-once.sh check` (v3.4) as the user** with `TRIAL_PARAMS="compute_pin=1 noretry=0 bc5_gfx10_xnack=1"`: **no refusal**. The three parameters passed v3.4's new check. Two root-only items are unread, so the top's sudo check comes before arm.

## 22. eopwait: does a waiting compute queue hold back the GFX ring's end-of-pipe release? (2026-11-26; built, not run)

**The question** (the top, ~13:20, from exp 0439's pin-boot record):
- The third title stalled in the first frame in which index 0 (queue 16's buffer) stood in a `WAIT_REG_MEM` poll. From then on, none of the frame's GFX end-of-pipe `RELEASE_MEM`s landed.
- In the 16 frames before, with indices 1-3 polling, they landed in 2-4 ms.
- pinwait (§11.4, §15) tested a waiting compute queue against its compute neighbours only.

**Index 0 on this chip with 0001:**
- It is `comp_1.1.0` = **MEC1 pipe 1 queue 0** (§8.9's table, proven on the pin boot, §15). That is the kernel's compute ring 1. Ring 0, `comp_1.0.0` (MEC1 pipe 0 queue 0), is the high-priority ring and is not pinned to any index.
- The KIQ is on MEC2 (`kiq_0.2.1.0`: MEC2 pipe 1 queue 0), so index 0 is not beside it.
- **Nothing in `gfx_v10_0` ties the GFX ring to a compute pipe.** `gfx_v10_0_eop_irq` (`gfx_v10_0.c:9193-9231`) sends ME 0's end-of-pipe interrupts to the GFX ring's fence and the MECs' by me/pipe/queue, and compute EOP interrupts are enabled per pipe (`:9098-`). A user IB's `RELEASE_MEM` with `INT_SEL 0` raises no interrupt at all: its write does not go through the driver.
- **The 10:14 stall's registers** (21.1, decoded) show the GFX ME waiting on a partial flush with the SPI busy. Whatever holds the GFX pipe back there is on the GPU side, which eopwait tests directly.

**`kit/eopwait.c`** (`251ce0f4`, binary `f7df656c`, built on the box with no warning; dry run on the stock boot: "REFUSED: needs compute_pin=1", exit 2):
- Per waiting set (index 0..6 one at a time, then 0,1,2,3 together):
  - each A_i, on compute index i, polls L == 1;
  - 20 ms later G, on the GFX ring: optionally one `s_endpgm` dispatch (IGT's gfx10 state with `CONTEXT_CONTROL`), then `RELEASE_MEM` M = 1 with `BOTTOM_OF_PIPE_TS` index 5, then `WRITE_DATA` G = 1;
  - the CPU polls M for 50 ms (the bound) and on to 500 ms.
- `--form mc` (DATA_SEL 1, memory) or `l2` (the title's dword 2, `0x40010000`).
- **Verdict per set:** LANDED (within 50 ms while every A still waited), LATE, NOT WHILE A WAITED, or STUCK.
- **Safety:**
  - labels mapped `AMDGPU_VM_MTYPE_UC`, so the CPU's write of L reaches a polling queue (§19 arm 1);
  - if an A has not ended 1 s after it, C on a compute index not in the set writes L from the GPU;
  - every job is waited for at most 2 s more: under 4 s per set;
  - exit 3 = STUCK, stop by R55.
- **One risk to know:** if a waiting compute queue does hold the GFX end-of-pipe back, G's own job fence (also end-of-pipe) waits until the CPU releases A, which is within 0.5 s. If it then still never lands, the GFX ring times out at 10 s and is reset: that is the finding, and the boot is spent.
- **Run line** for the next pin boot, after pinwait and before any title:
  - `~/bc5-work/exp0443/eopwait --submit --set all`
  - then `--set all --form l2`
  - then `--set all --dispatch`
  - each with the fence counters before and after; stop at the first exit 3 or new amdgpu kernel line.

## 23. The first route-4 boot (2026-11-26 14:07:24-14:08:51), and patch 0005

**The boot** (run by the top with the maintainer at the box; files under `exp0443/route4-20261126/`):
- `compute_pin` 1, `noretry` 0, `bc5_gfx10_xnack` 1; the insmod line carried all three; `kfd kfd: added device 1002:13fe`; no bad kernel line.
- pinwait `--arm same`: PASS.
- **lazywr `one`:**
  - "XNACK before: 1". That is expected: with the gate open and `noretry=0`, every KFD process starts with XNACK on (`kfd_process.c:1704`). §21's sheet wrongly expected 0.
  - Then STUCK. At 14:08:31: `ring comp_1.1.0 timeout, signaled 4, emitted 5`, reset succeeded.
  - **No gfxhub or page-fault line** anywhere in the boot's log.

**The devcoredump** (`devcoredump-lw-one.txt`, the 14:08:31 one):
- **The dispatch ran:** the HQD of MEC1 pipe 1 queue 0 (`comp_1.1.0`, `HQD_VMID` 7) had read the whole 64-dword IB (`CP_HQD_IB_RPTR 0x40`); the header dump ends with the kernel fence's `RELEASE_MEM` (`c0064900`); `PQ_RPTR` = `PQ_WPTR`.
- **The store faulted:** `GCVM_L2_PROTECTION_FAULT_STATUS 0x00741050` = CID 8 (TCP), RW 1 (write), VMID 7, `PERMISSION_FAULTS` 0x5, `MAPPING_ERROR` 0.

**Reading:**
- `gmc_v10_0_process_interrupt` prints only a retry fault it could not hand off (`gmc_v10_0.c:117-123`). A retry fault was therefore raised, taken by `amdgpu_vm_handle_fault`'s compute branch, and `svm_range_restore_pages` returned 0.
- That function returns 0 silently in four cases:
  - success;
  - no KFD process for the PASID (function line +28);
  - page-fault draining;
  - "already restored", a fault within 2 ms of the range's last validation (+130, `kfd_svm.c:52`).
- Not the PASID: `pdd->pasid` is the acquired DRM VM's own PASID (`kfd_process.c:1876-1883`).
- **The likely gap:**
  - SVM invalidates the GPU TLB by PASID. On gfx10 that goes through the KIQ (`flush_pasid_uses_kiq`, `gmc_v10_0.c:963`); the MMIO fallback looks the VMID up in `ATC_VMID_PASID_MAPPING` (`:205-216`, `:332-357`).
  - amdgpu's kernel rings program only `IH_VMID_LUT` for their VMIDs (`gmc_v10_0_emit_pasid_mapping`, `:407-419`). A job of a KFD-acquired DRM VM on a kernel ring (VMID 7, not a KFD VMID 8-15) is therefore probably missed by the PASID flush. The GPU keeps its stale translation, and every retry looks "already restored".
  - TODO(verify): this is read from source; 0005's trace decides it.

**Patch 0005** (`backend/kernel-patches/0005-amdgpu-svm-fault-trace-vmid-flush.patch`, `37a1f037`; on 0001 + 0004; 39 lines added, 2 removed, in `amdgpu.h`, `amdgpu_drv.c`, `amdgpu_vm.c`):
- `bc5_svm_trace` (0644, default 0): one rate-limited line per fault handed to SVM, with PASID, VMID, address, read/write and SVM's return.
- `bc5_svm_vmid_flush` (0644, default 0): when SVM returns 0, also `amdgpu_gmc_flush_gpu_tlb(adev, vmid, GFXHUB, 0)`. That is the direct MMIO invalidation of the faulting VMID (`amdgpu_gmc.c:710-743`), safe from the fault worker.
- Both are writable at run time, so one boot can run with the flush on and then off.

**The next route-4 boot (4b):**
- `TRIAL_PARAMS="compute_pin=1 noretry=0 bc5_gfx10_xnack=1 bc5_svm_trace=1 bc5_svm_vmid_flush=1"`.
- As root before lazywr: `echo 'file kfd_svm.c +p' > /proc/dynamic_debug/control`. SVM's own pr_debug then names the silent path; `CONFIG_DYNAMIC_DEBUG=y`.
- Order: pinwait, lazywr `one` (flush on), then the rest. Optionally, after `novma`, `one` again with the flush set to 0, to prove it is needed; that spends the boot if it is.
- Build slot x443h (`fa7e3132`) is queued behind the gate.

### 23.1 The 0005 module (x443h, 2026-11-26 to 14:28:06, the top's build window)

- **Build:** `pin735-0005` (0001 `c4e7133c` + 0004 `63e94f26` + 0005 `37a1f037` on `e330c7ba`): **ALL CHECKS PASSED, PIN `f298b8e98d552c3e52a30d5b77697209`**.
  - The parameters are the installed module's plus `compute_pin`, `bc5_gfx10_xnack`, `bc5_svm_trace` and `bc5_svm_vmid_flush`.
  - The only warning is pahole's.
  - Trimmed to 92 MB, with loader v3.4 and `pin-once-boot.sh` beside it.
- **lazywr control on stock:** refused, PASS.
- **check as the user** with the five route-4b parameters: no refusal.
- **Run sheet:** `kit/RUNSHEET-0005.txt` (`0d9218a5`), on the box and here.

## 24. The first 0003 boot (2026-11-26 14:20:20-14:21:32, run by the top): 32 rings pass the doorbell test, then run out of VM invalidation engines

- **The boot:** `compute_pin=1 num_kcq=32`, loader v3.3, module `30632f08`.
  - The kernel logged "BC5 0003: doorbell self-test passed: 32 compute rings, each moved only itself", then "no compute queue left for KFD (num_kcq=32); KFD not initialised".
  - Then: "no VM inv eng for ring comp_1.2.3", `gmc_v10_0` late_init -22, MODE1 reset, probe failed -22. No DRM device and no desktop; ssh stayed up.
  - The top saved the logs (`exp0443/ring32-20261126/`) and rebooted to a clean stock boot. pinwaitn never ran.
- **Why:**
  - `amdgpu_gmc_allocate_vm_inv_eng` hands each ring one VM invalidation engine of its hub from `AMDGPU_VMHUB_INV_ENG_BITMAP` = `0x1FFF3`: engines 0, 1 and 4-16, i.e. **15 per hub**. Engines 2 and 3, and 17, are outside the mask (`amdgpu_gmc.c:640-687`).
  - The log: `gfx_0.0.0` eng 0, `comp_1.0.0` eng 1, `comp_1.1.0` … `comp_1.1.3` engs 4-16, then no engine for the 16th ring of the hub.
  - So **14 compute rings fit as the driver is**: `num_kcq` = 14 runs on 0003 unchanged. That gives 13 pinned normal indices plus the high-priority ring, and leaves KFD 18 MEC1 HQDs.
  - §17.1's source table missed this limit.
- **Beyond 14** (a design for later): rings would have to share an invalidation engine. Two rings flushing through one engine at once race on its request and ack registers, so sharing needs a lock or semaphore around the flush. gfx10 uses the invalidation semaphore only on some hubs (`gmc_v10_0_use_invalidate_semaphore`).
- **The third title's need, measured so far:**
  - at most 5 waiters at once (§16.2);
  - 7 pinned rings sufficed at its start (§16.6);
  - eopwait on pin boot 4 showed a waiting compute queue does not hold back the GFX end-of-pipe (every index 0-6 and 0-3 together: M landed in 0.10-0.11 ms).

  A `num_kcq=14` route 3 is therefore the next sound target, not 32.

### 23.2 Route 4b (2026-11-26 14:33:00-14:34:09): §23's reading does not survive

- **The boot:** the 0005 module, all five parameters as intended, KFD added, dyndbg `file kfd_svm.c +p` set. pinwait PASS.
- **lazywr `one`:** STUCK, and the kernel's 10-s timeout on `comp_1.1.0` followed.
- **Zero "BC5 0005" lines** on the whole boot, no gfxhub line, and no SVM pr_debug except the KFD process's own set-up and its drain at exit (14:33:53.87: lazywr giving up after its 5 s).
- The devcoredump (`20261126-143359-devcd1.txt`) again latched the store's fault: `GCVM_L2_PROTECTION_FAULT_STATUS 0x00641050` = TCP, write, VMID 6, `PERMISSION_FAULTS` 0x5.

**Correction:**
- With `bc5_svm_trace=1` the compute branch of `amdgpu_vm_handle_fault` would have logged any fault handed to it, and it logged none.
- So §23's "taken silently by SVM" is wrong: **the fault never reached the driver's handler.**

**The reading that replaces it** (TODO(verify): one register read decides it):
- The hub latches a retry fault's status and keeps the wave retrying, but raises **no interrupt** for it.
- `GCVM_L2_PROTECTION_FAULT_CNTL2.ENABLE_RETRY_FAULT_INTERRUPT` (bit 19, `gc_10_1_0_sh_mask.h:12130`) is never set by gfx10.1's `gfxhub_v2_0.c`. `gfxhub_v12_1.c:242-248` does set it.
- The neighbouring `ACTIVE_PAGE_MIGRATION_PTE_READ_RETRY` is set by gfx9's hub (`gfxhub_v1_0.c:137`), upstream's XNACK/SVM chip, and by gfx11.5 and 12, but not by gfx10.
- If bit 19 resets to 0, no IV reaches the IH, `gmc_v10_0_process_interrupt` never runs, and both route-4 boots look exactly as they did.

**The read, and the run-time test:**
- The register's byte offset is `0xA124` (`(0x1260 + 0x15e9) * 4`). The formula checks: STATUS computes to `0xA130`, the stall sampler's address.
- The top reads it through debugfs `amdgpu_regs` on stock (root).
- If bit 19 is 0, a third 0005 boot sets it at run time with one `amdgpu_regs` write before lazywr, and the 0005 trace then shows whether faults arrive and what SVM does with them. No new module is needed.
- If bit 19 is 1, the next module traces every IV at the top of `gmc_v10_0_process_interrupt`, before any filter.

## 25. 0003 at 14 and at 11 rings (2026-11-26 14:38-14:42, run by the top), and the ring ceiling on this chip

**num_kcq=14** (14:38:41):
- The self-test passed for 14 rings. Then engines 0, 1 and 4-16 went to `gfx_0.0.0` and the 14 compute rings, and the next ring found none: "no VM inv eng for ring kiq_0.2.1.0". `gmc_v10_0` late_init failed with -22, so no device.
- §24's count left out the KIQ and the two SDMA rings: the 15 engines go to GFX 1 + KIQ 1 + SDMA 2 + compute N, so **N ≤ 11**.

**num_kcq=11** (14:41:29):
- Self-test "passed: 11 compute rings, each moved only itself", KFD added, desktop up, 11 `comp` rings in fence_info.
- pinwaitn `--mode map`: available_rings `0x7ff`, 10 normal indices. Indices 0-7 ran; "submit on index 8 failed"; no kernel line.
- Fences: `comp_1.0.0` unchanged, indices 0-7 each +2, indices 8-9 unchanged.

**Readings:**
- **Index 8:**
  - The kernel accepts compute indices below `amdgpu_ctx_num_entities[COMPUTE]` (`amdgpu_ctx.c:473-476`), which 0003 sets to 32.
  - The refusal is libdrm's: `amdgpu_cs_submit` and `amdgpu_cs_query_fence_status` cap the ring at the internal `AMDGPU_CS_MAX_RINGS` of 8. TODO(verify): libdrm's source is not here; an strace shows whether the ioctl was made.
  - BC5's backend uses the same calls (wt0439 `direct.cpp:1766`, `:1794`). Indices 8+ need the raw CS ioctl and `DRM_AMDGPU_WAIT_CS`: a user-space change, no kernel change.
  - pinwaitn's exit 3 there was a mislabel: no job was stuck. pinwaitn (`f537bfe8`) now prints the errno and exits 2.
- **+2 per ring:** a job that needs a VMID flush emits the flush's own fence (`amdgpu_vm.c:884`) before the job's. §17.3's "exactly 1" was wrong; the real check, every pinned ring moved and the high-priority ring did not, held.
- **The ceiling:**
  - 11 compute rings, i.e. 10 pinned indices, as the driver is.
  - Beyond that, rings must share an invalidation engine. Concurrent REQ/ACK flushes on one engine can be lost, so sharing needs every flush on it serialised: gfx10's invalidation semaphore, or a lock.
  - Cheap in steady state (flushes happen on VMID changes), but new code on the flush path.
- **Need:** the third title runs at most 5 wait-carrying queues at once, 7 rings sufficed at its start, and eopwait showed a waiting compute queue does not hold back the GFX end-of-pipe. **10 is enough for the titles we have.**

**For the maintainer's "do 32 rings work":**
- 7 proven (route 2).
- 10 within reach: the kernel side runs at `num_kcq=11`; it needs the user-space raw-ioctl change for indices 8 and 9.
- 32 only with invalidation-engine sharing, a deeper kernel change.

## 26. Route 4c (2026-11-26 14:45:14-14:46:31): the retry interrupt delivered, SVM served, the wave did not resume

**The register:**
- On stock: `GCVM_L2_PROTECTION_FAULT_CNTL` (byte `0xA120`) `0x3ffffffc`; `CNTL2` (`0xA124`) `0x60000`, i.e. bits 17-18 (`ACTIVE_PAGE_MIGRATION_PTE`, `…_READ_RETRY`) set and **bit 19 `ENABLE_RETRY_FAULT_INTERRUPT` clear**; `STATUS` `0`.
- §23.2's reading is confirmed: `gfxhub_v2_0` never sets bit 19, so on both earlier route-4 boots the retry fault raised no interrupt.

**The boot:**
- The 0005 module, the five route-4b parameters.
- Before lazywr: one `amdgpu_regs` write, `0x60000 -> 0xe0000`, no kernel line. dyndbg on `kfd_svm.c`. pinwait PASS.

**lazywr `one`** (files in `exp0443/route4c-20261126`):
- At 14:46:09.125 the whole path ran **once**:
  - SVM dma-mapped pages, then "mapping to gpu";
  - range `[0x7f9bae000 0x7f9bae1ff]` (512 pages, the 2 MiB granule) "readonly 0" mapped "on domain: CPU" with PTE flags `0x3000000000067` (VALID | SYSTEM | SNOOPED | READABLE | WRITEABLE, MTYPE 3);
  - then "BC5 0005: retry fault pasid 27 vmid 7 addr 0x7f9bae000000 write: svm 0, vmid TLB flushed".
- Exactly one such line on the boot. Then nothing until lazywr gave up (14:46:14.5), and the 10-s timeout on `comp_1.1.0` (14:46:19.63), reset OK.
- Registers after: `CNTL2 0xe0000`, `STATUS 0x741050`.

**What it shows:**
- The interrupt enable was the missing piece for **delivery**. With it, the fault reaches SVM, SVM maps a writable range covering the faulting address and returns 0, and 0005 flushes VMID 7's TLB on the GFX hub.
- **The wave still did not finish.**
- **No second fault was seen.** The filter drops a repeat only within `AMDGPU_GMC_FAULT_TIMEOUT` (5000 timestamp ticks, `amdgpu_gmc.c:430-487`), and SVM did not ask to keep the address filtered. So a wave replaying its store against a still-invalid translation for 10 s would have produced more trace lines.
- **The latched `STATUS 0x741050` is not evidence of a second fault.** `gmc_v10_0_process_interrupt` returns before its read-and-clear of the status whenever it hands a retry fault on (`gmc_v10_0.c:117-123` against `:125-141`), so the first fault's latch stays.
- The ten pages in the dma-map lines against a 512-page range are not explained by the log alone (TODO(verify): whether only the pages present were mapped). The faulting page is the range's first.

**Limit or missing step: not settled.** Two readings remain:
1. **The replay never happens.** After a retry fault on this generation the access is not reissued on its own once the PTE is valid, or something must signal it. Upstream's stated reason for refusing XNACK on GFX10 is narrower: "do not support shader preemption during page faults" (`kfd_process.c:1632-1636`), not "never resumes". But no upstream path runs retry faults on this generation, so it is untested territory.
2. **The replay happens and faults again silently.** Then the mapping is not visible to the walker despite the PTE write and the VMID flush.

**The next boot decides it with no new module** (route 4c again, the maintainer or the plug):
- During lazywr's 5-s wait, root clears the fault status: `CNTL` bit 0 `CLEAR_PROTECTION_FAULT_STATUS_ADDR`, one `amdgpu_regs` write of `0x3ffffffd` to `0xA120`.
- Then root re-reads `STATUS` (`0xA130`) every 0.5 s:
  - if it re-latches with the same VMID and write, the access is being replayed and still faults: reading 2;
  - if it stays 0, nothing is replayed: reading 1.
- The hang-dump helper (`sudo -n bc5-gpu-hang-dump`) at the same moment gives the wave's PC and `TRAPSTS`: whether the wave sits at the `buffer_store`.
- Reading 2 would then point to 0006: a heavyweight flush (type 2) and a read-back of the PTE through debugfs.

**If it is reading 1, route 4 as designed is dead on this chip.** What remains is the no-retry path:
- the fault prints, the store is lost to the dummy page, the job completes;
- the emulator can learn the faulting address (`AMDGPU_INFO_GPUVM_FAULT`, fed by `amdgpu_vm_update_fault_cache`), import that chunk, and re-run the job.

A re-run is only correct for jobs whose effects are idempotent, and a title's jobs in general are not: partial writes, atomics, label releases already made. So it is a diagnostic aid, not a general fix. The general answer would then stay with the command-stream rules or eager import.

## 27. More than 8 pinned indices from user space; the route-4d script (2026-11-26, laptop and a gated compile)

### 27.1 libdrm's cap, verified

- `objdump -d /usr/lib64/libdrm_amdgpu.so.1` on the box (libdrm 2.4.134-2) shows both checks before any ioctl:
  - `amdgpu_cs_submit_one` (`0x8e10`): `cmp $0x9` on the IP type, then `cmp $0x7,%r9d; ja` on the request's ring field (offset `0x10`) → error;
  - `amdgpu_cs_query_fence_status` (`0x83e0`): `cmpl $0x7,0x10(%rdi); ja` on the fence's ring → error.
- So libdrm refuses compute ring indices 8 and above. The kernel's bound is `amdgpu_ctx_num_entities` (32 with 0003, `amdgpu_ctx.c:473-476`).
- The same disassembly shows no such compare in `amdgpu_cs_submit_raw2`, `amdgpu_cs_fence_to_handle` or `amdgpu_cs_wait_fences`. That is a heuristic reading; TODO(verify) the full functions.

### 27.2 The tests

`kit/pinwaitn.c` (`efdf583a`) and `kit/eopwait.c` (`5818d71c`), built as `pinwaitn2` and `eopwait2` (x443i, gated):
- **Raw path:** with more than 8 compute rings (or `--raw`), they submit and wait with the kernel's ioctls directly:
  - `DRM_AMDGPU_CTX` and `DRM_AMDGPU_BO_LIST` (kms handles from `amdgpu_bo_export`);
  - `DRM_AMDGPU_CS` with one `AMDGPU_CHUNK_ID_IB` chunk;
  - `DRM_AMDGPU_WAIT_CS`, which takes an absolute timeout (`amdgpu_gem_timeout`, `amdgpu_gem.c:649-665`), and whose `out.status` 1 means still busy (`amdgpu_cs.c:1544-1559`).
- **pinwaitn** `--waiter-base K` places the waiters on indices K … K+W-1 (mod R) and the writer on K+W. A refused submit now prints its errno and exits 2.
- **eopwait** takes the index count from `available_rings` (up to 16) and `--set N,N,…`.
- Run sheet: `kit/RUNSHEET-0003-k11.txt`. It covers map, wait with waiters on 5-9, soak, then eopwait `--set 6,7,8,9`.

### 27.3 For exp 0439: what BC5's backend must change for more than 8 indices

A note only; nothing is built before the title runs cleanly on 7 rings. The lines are those of wt0439 `298fdccb`.
1. **Submit:** `amdgpu_cs_submit` (`direct.cpp:1766`) goes through `amdgpu_cs_submit_one` and its ring ≤ 7 check. Replace it with `amdgpu_cs_submit_raw2(dev, ctx, bo_list_handle, n, chunks, &seq)`:
   - one `AMDGPU_CHUNK_ID_IB` chunk per IB (`ip_type`, `ring`, `va_start`, `ib_bytes`, `flags`, as `req`'s IBs now);
   - the dependencies (`direct.cpp:1739-1756`) as one `AMDGPU_CHUNK_ID_DEPENDENCIES` chunk, filled per fence by `amdgpu_cs_chunk_fence_to_dep` (it supplies the context id);
   - the BO list as a kernel handle (`amdgpu_bo_list_create_raw`), or an `AMDGPU_CHUNK_ID_BO_HANDLES` chunk.
2. **Wait:** `amdgpu_cs_query_fence_status` (`direct.cpp:1794`, `:1851`, `:1867`, and the fences `fence_of` builds at `:456`) has the same check. Replace it with `amdgpu_cs_wait_fences(&fence, 1, true, timeout, &status, &first)`, which goes through the kernel's `DRM_AMDGPU_WAIT_FENCES`. TODO(verify) its libdrm side has no ring cap (27.1).
3. **The backend's own ring count:**
   - `kComputeRings = 4` (`direct.hpp:24`; p443's diff makes it 8) sizes `next_comp[]`, `last_seq_comp[]` (`direct.cpp:392-395`), the dependency array (`:1739`, `kComputeRings + kMaxNextDeps`), the per-ring slot pools (`kCompSlots`, `:280`) and the bound check at `:1139`.
   - It must become the module's count read at start: `popcount(available_rings) - 1` normal indices, at most the kernel's 31. The arrays become sized to a compile-time maximum (e.g. 32), and the pools are split by the runtime count.
4. **p443's own table:** the guest-queue → index rule (§17.4) and `w428_rings()` take the same runtime count.
- No change for the GFX ring, for the context (the libdrm context handle stays; `submit_raw2` takes it) or for the kernel.

### 27.4 Route 4d: `kit/route4d.sh` (`fa7f5cc4`) and `kit/RUNSHEET-0005d.txt`

- **One call as root** on a booted 0005 module: `sudo bash kit/route4d.sh OUTDIR`. The GPU jobs run as the invoking user. The root parts are the register reads and writes, dyndbg, fence_info, the hang dump and the saves.
- **The sequence:**
  1. Preconditions: the five parameters `10111`, KFD added, no bad kernel line. Otherwise exit 2 before any GPU job.
  2. `CNTL2 |= bit 19`; dyndbg; fence before.
  3. pinwait: must PASS, otherwise exit 3.
  4. lazywr `one` in the background.
  5. At +1.0 s: the first latch, the `BC5 0005` trace line, and `umr --vm-decode VMID@ADDR 1` (a read-only page-table walk: the PTE the walker sees). Then the status clear (`CNTL` bit 0).
  6. `STATUS` every 0.5 s, 8 times, with the hang dump at +1.5 s.
  7. It waits to +13 s and saves everything.
- **The verdict line:**
  - REPLAYED: reading 2, a 0006 next;
  - NOT REPLAYED: reading 1, route 4 dead as designed;
  - PASS;
  - NO DELIVERY.
- Syntax-checked only. On a stock boot it stops at its parameter check.

## 28. Route 4d decides it; 10 pinned indices work title-free (2026-11-26 afternoon, the top's boots)

### 28.1 Route 4d (0005 boot 15:56:20; `exp0443/route4d-20261126`)

- **The run:**
  - The script first refused on three false hits of its bad-line check: the kernel command line twice (`amdgpu.lockup_timeout`) and bc5-gpu-watch's start line. The top ran a copy with only that line filtered. Fixed here in `route4d.sh` (`d6115367`) with a case-sensitive `ring .* timeout|reset (failed|succeeded)|GPU reset|page fault|gfxhub|BC5 0005`, which counts exactly the four real lines of a test log. The same fix is in `RUNSHEET-0005.txt` and `RUNSHEET-0003-k11.txt`.
  - `CNTL2 0x60000 -> 0xe0000`; pinwait PASS.
  - At +1.0 s: `STATUS 0x00741050` (TCP, write, VMID 7) and "BC5 0005: retry fault pasid 27 vmid 7 addr 0x7f5803400000 write: svm 0, vmid TLB flushed".
  - The clear gave 0, and **all eight reads to +5.0 s were 0**. lazywr STUCK; the `comp_1.1.0` timeout at 15:57:37, reset OK. VERDICT NOT REPLAYED.
- **The walker's view** (`vm-decode.txt`, `umr --vm-decode 7@0x7f5803400000 1`, read-only):
  - root PD, PDE2, PDE1 and PDE0 all valid;
  - **PTE `0x00030001329ee067`: V=1, S=1 (system), C=1, R=1, W=1, MTYPE UC**, physical `0x1329ee000`.
  - The mapping SVM wrote is valid and writable where the walker reads it.
- **The wave** (`hang-dump.txt` at +1.5 s, `se0.sa0.wgp0.simd0.wave0`, decoded with `gc_10_1_0_sh_mask.h`):
  - `SQ_WAVE_STATUS 0x0081a000` = VALID, **HALT, FATAL_HALT**;
  - `SQ_WAVE_TRAPSTS 0x50000100` = **EXCP 0x100 (MEM_VIOL), XNACK_ERROR = 1**;
  - PC `0x1_00100020` = dword 8 of the shader, `s_endpgm` (`INST_DW0 bf810000`), the instruction after the store;
  - SGPR 0-3 = the descriptor of the lazy chunk (`0x7f5803400000`);
  - `SQ_SHADER_TBA`/`TMA` 0: no trap handler installed.
- **What happened:** the store's fault came back to the shader as an XNACK **error**, not a retry. The SQ raised MEM_VIOL, found no trap handler, and halted the wave for good. The hub also raised its retry fault, and the driver served it: the page was mapped, writable and flushed. But the wave was already dead, so nothing could replay the store. That is why no second fault came, and why the queue hung until the timeout.

### 28.2 Conclusion for the maintainer (route 4)

On this chip, a shader store that faults on kernel compute queues is not suspended while the page is supplied: the shader core receives it as an error and stops the wave for good. We proved every other part of the path works:
- the GPU raises the retry fault, once a hub bit that the driver never sets is turned on;
- KFD's SVM catches it and maps the page with the right permissions;
- the translation cache is flushed.

The faulting wave is already halted by then. Nothing in the kernel can resume a fatally halted wave; only a GPU trap handler running in the wave could, and none is installed on these queues. So **route 4 as designed, serving GPU write faults instead of importing memory up front, is dead on this chip.**

Upstream's refusal of XNACK on this generation says the GPU "cannot preempt a shader while it waits for a page fault". What we see goes further: here the shader does not wait at all. The fault is an error to it.

What could still work is not a driver change but GPU code:
- a trap handler that catches the memory violation, waits for the page and re-executes the instruction;
- KFD installs such handlers only for its own user queues, and whether the gfx10 handler can replay a store is TODO(verify).

Writing one for BC5's kernel queues would be a large new piece of GPU code, so it is not proposed. The memory question stays with eager import and the command-stream rules.

### 28.3 0003 at num_kcq=11, indices 8-9 (boot 15:59:32; `exp0443/r3k11b-20261126`)

- Self-test passed, 11 rings, desktop up. One `BC5 0003` line, no GPU kernel line.
- **pinwaitn2 map** ("submit path: raw ioctls"): 10 jobs, PASS. Fences: `comp_1.0.0` 1→1; the rings of indices 0-7 1→3; **`comp_1.1.2` and `comp_1.2.2` (indices 8, 9) 1→2**.
  - They moved 1 less than the others: they were used for the first time in this boot. The rings of 0-7 had already run a job of another context, so this context added a VM-flush fence plus the job's own. TODO(verify): the exact accounting.
- **wait** `--waiters 5 --waiter-base 5`: waiters on 5-9, writer on 0, 0 early, runners 4 done 0 late, released 0.1 ms after the writer, PASS.
- **soak** 3000 jobs in 20.7 ms, PASS.
- **eopwait2** `--set 6,7,8,9`: the GFX end-of-pipe release landed after 0.11 ms while 6-9 waited, PASS.
- **10 pinned indices work, through the kernel's ioctls.**

### 28.4 The short answer on rings (for the maintainer)

- **7 rings proven with a title** (route 2, patch 0001).
- **10 proven title-free** (patch 0003 at `num_kcq=11`, the raw-ioctl submission). For BC5 that needs the backend change of 27.3, planned for once the third title runs cleanly on 7.
- **More than 11 compute rings needs invalidation-engine sharing:** the hub has 15 engines, and GFX, KIQ and the two SDMA rings take four. That is a deeper kernel change on the TLB-flush path.
- The titles we have use at most 5 waiting queues at once.

### 28.5 Decision (2026-11-26, the maintainer, relayed by the top): 10 pinned compute rings

- The target is **10 pinned compute rings**: patch 0003 at `num_kcq=11`, i.e. 10 normal indices plus the high-priority ring. The maintainer agreed to "the minimal version, 10 rings".
- There will be **no invalidation-engine sharing design**, and nothing beyond 11 kernel compute rings. That closes §25's and §28's open end.
- **Next:** BC5's backend takes the ring count at run time and submits indices 8 and above through the kernel's ioctls (§27.3; the patch is in §29). Its first title run is the first title on 0003 at 11, integrated by exp 0446 in its stage 2.

## 29. cr443: BC5's backend takes the ring count at run time and the raw ioctls above 8 rings (2026-11-26 evening; a patch for exp 0446's stage 2, not built into any kit)

**The order** (the top, after the maintainer's decision, 28.5): §27.3 turned into a backend patch against exp 0446's s3 sources, with:
- one run-time choice: libdrm's path when the kernel offers 8 or fewer compute rings, the raw ioctls above that; the same binary on stock, on 0001 and on 0003 at 11;
- `kComputeRings` and its arrays following the run-time count;
- nothing title-specific, and no new environment word.

It also asks for a title-free check that drives the backend's own submit path, and a list of every place that assumed the count.

**The correction to 27.3, from the box's libdrm** (`objdump -d /usr/lib64/libdrm_amdgpu.so.1`, 2.4.134):
- `amdgpu_cs_wait_fences` ALSO refuses a ring above 7 (`cmpl $0x7,0x10(%rax); ja`, `+0x2c`); 27.3's suggestion to wait with it was wrong.
- `amdgpu_cs_submit_raw` and `amdgpu_cs_submit_raw2` have no ring check.
- `amdgpu_cs_chunk_fence_to_dep` copies the context's kernel id into the dependency (`mov 0x30(%rax),%eax; mov %eax,0xc(%rsi)`). That is the only public way to learn it, and it lets the backend wait with the kernel's own `DRM_AMDGPU_WAIT_CS`.

**Files** (all in `kit/`):

| File | md5 | What |
|---|---|---|
| `cr443-backend.patch` | `f9115d2f` | `direct.hpp` + `direct.cpp`, against s3 (export backend + `s3/be`; s3's `direct.cpp` `d2c84495`) |
| `cr443-host.patch` | `0fee221d` | the `BC5_DIRECT_ACB_RINGS` clamp in s3's `bc5LleAgc.cpp` |
| `cr443check.cpp` | `17d0f336` | the title-free check |
| `cr443build.sh` | `c632d68f` | the private build on the box |
| `cr443-NOTES.txt` | — | hunk by hunk, and the full list of assumptions |

**The run-time choice** (at `Device::open`):
- compute indices = `compute_pin == 1 ? popcount(available_rings) - 1 : min(popcount, 4)`, at most 16;
- the raw path when `popcount > 8`.
- Stock (`0xf`): 4, libdrm, as today. 0001: 7, libdrm. 0003 at `num_kcq=11` (`0x7ff`): 10, raw.

The hunks are listed in `cr443-NOTES.txt`. In short:
- **Slots:** 24 slots per ring for up to 16 rings. Rings 0-3 keep their exact slots and VAs. The slot preallocation covers only the rings in use, so stock is again 128 buffers and 32 MiB.
- **Submit:** `amdgpu_cs_submit`, or `amdgpu_cs_submit_raw` with IB chunks plus a dependency chunk, on the same libdrm BO list.
- **Waits:** the three waits go through one `fence_wait`: libdrm's, or `DRM_AMDGPU_WAIT_CS`.
- **Bounds and loops:** they use the run-time count.

**Dry run against s3** (`cr443build.sh`, slot x443j, the box, CPU only, a private tree; nothing shared touched):
- **First build (17:02):** one error under the shared build's `-Werror`, a 64-to-32-bit conversion of the IB flags. Fixed with a cast.
- **Second build (17:09):** clean, but the preallocation still looped over all 416 slots. Fixed.
- **Third build (17:29:11-20):**
  - the tree is export + s3, `direct.cpp` `d2c84495`; the patch applies;
  - **37 of 37 backend sources compiled with the shared build's own commands** (clang++ 21, `-Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wsign-conversion -Werror`);
  - archive `26d0d4f5`; `cr443check` `45ca1206`;
  - on the stock boot: "available_rings 0xf (4), compute_pin 0: 4 compute indices, submit path libdrm", "slot prealloc: 128 buffers … 32 MiB of GTT in all", "dry run: nothing submitted".

**The check on a 0003 boot at `num_kcq=11`** (as the user): `~/bc5-work/exp0443/cr443c-20261126/cr443check --submit`. It runs four arms through `Device::submit`, `finish` and `wait_idle`:
1. sync, one job per index;
2. async, one per index, then finish;
3. a kernel dependency: A on index 0, then B on index 9, which waits on A's label;
4. `wait_idle`.

Expect "compute indices 10, submit path raw ioctls" and RESULT PASS. The same binary on 0001 (7, libdrm) and on stock (4, libdrm) checks the libdrm path. Not run on the GPU yet.

## 30. eopwait3: the title's GL2 acquire before the l2 release, against 1-5 polling compute queues: NEGATIVE (2026-11-26 18:48, the top)

- **The test:** `kit/eopwait3.c` (`a04b5910`, binary `409e9c51`, built on the 0001 pin boot in slot x443k), from eopwait.
  - G on the GFX ring:
    - the title's ACQUIRE_MEM: `c0065800 86007fc0 fffffffe 00000000 00000001 00000000 0000000a 0000c3e1`, i.e. COHER_CNTL `0x86007fc0` (CB/DB actions) and GCR_CNTL `0xc3e1` (GLI_INV, GLM_INV, GLK_WB, GLK_INV, GLV_INV, GL1_INV, GL2_INV, GL2_WB);
    - the l2-form RELEASE_MEM (`528`, `40010000`) writing M;
    - with `--gwait`, a wait on the label A_0 writes after its own wait is met, as the title's dcb does.
  - For k = 1 … 5, compute indices 0 … k-1 each stand in a WAIT_REG_MEM poll.
- **Result** (`exp0443/pin8-20261126/eopwait3-1.txt` … `-4.txt`, with fence files; GPU kernel lines 0): **every k from 1 to 5 PASS in all four lines.**
  - Plain: M after 0.08-0.11 ms.
  - `--gwait`: M after 0.11 ms; G passes its later wait only after the release, as designed.
  - `--form mc` and `--no-acq`: the same as plain.
- **What it rules out:** a full-range GL2 write-back and invalidate on the GFX queue, followed by an end-of-pipe release through TC_L2, completes normally while up to five pinned compute queues poll memory.
  - The third title's first stall (shape S1, the first frame with four polling compute queues) is **not a hardware limit of pinned queues for this pattern.**
  - Together with §22 (eopwait: a waiting compute queue does not hold the GFX end-of-pipe back), the GPU side of that frame's pattern is cleared.
  - The live reading moves to the kernel's submission path (§31).

## 31. Note for exp 0439: what a GEM VA unmap makes later submissions wait for (2026-11-26 evening; source v7.3.5-ogc2 `e330c7ba`)

**Every CS fences the VM's root page directory:**
- A CS adds its job's finished fence to every locked object with `DMA_RESV_USAGE_WRITE` (`amdgpu_cs.c:1353-1369`).
- The VM's root page directory is among those objects (locked by `amdgpu_vm_lock_pd`, `:942`).
- The fence's owner is the VM: `amdgpu_job_alloc(adev, vm, entity, vm, …)` (`amdgpu_cs.c:308`), and `drm_sched_job_init(…, owner)` (`amdgpu_job.c:237`).

**What an unmap does:**
- An unmap (also REPLACE, CLEAR, or freeing a mapped BO) moves the mapping to `vm->freed`.
- Without `AMDGPU_VM_DELAY_UPDATE`, the VA ioctl then calls `amdgpu_vm_clear_freed(adev, vm, &vm->last_update)` (`amdgpu_gem.c:790`, `:999-1003`).
- That syncs to the root reservation with `AMDGPU_SYNC_EQ_OWNER` and owner = the VM (`amdgpu_vm.c:1596-1602`). The sync walks KERNEL, WRITE and READ fences (`amdgpu_sync.c:253`) and keeps this VM's (`:216-220`).
- **So the PTE clear depends on every job of this VM in flight at that moment: every ring, every entity.**

**What later submissions then wait for:**
- The clear's fence becomes `vm->last_update`, and every later CS of the VM syncs to it (`amdgpu_cs.c:1204`).
- After an unmap, every new job of the VM is therefore held in the scheduler until all jobs in flight at the unmap have finished.
- On a graphics VM the update is an SDMA job (`vm_update_mode` 0), so no ioctl blocks. The jobs are accepted but not given to the ring.
- An in-flight job that waits for something only a held job writes never ends: a deadlock made by implicit sync.
- It is the same for every ring and entity of the VM.

**No way out within the uAPI:**
- `AMDGPU_VM_DELAY_UPDATE` only moves the clear into the next CS (`amdgpu_cs_vm_handling` → `amdgpu_vm_clear_freed`, `amdgpu_cs.c:1149`).
- REPLACE, CLEAR and BO free use the same list.
- `AMDGPU_GEM_CREATE_EXPLICIT_SYNC` does not touch `vm->last_update`.
- The CS has no flag to skip it, and `vm_timeline_syncobj_out` is an output fence only.

**What BC5 can do:** it must not unmap or remap while a job of the VM may be waiting on later work. It can defer the unmap until those queues have drained, or keep the VA mapped and retire it later. `BC5_DIRECT_UNMAP_NOWAIT` (exp 0432) removes only BC5's own CPU wait.

**To see it at a stall:**
- `gpu_scheduler:drm_sched_job_unschedulable` names the held job's dependency; it should be the SDMA page-table update.
- sdma0/1 should show emitted > signalled in `amdgpu_fence_info`.

### 30.1 The title's exact dwords (exp 0439, from PQ7's kept dcb #187 root and kept acbs), for the record and a rerun

- **ACQUIRE_MEM, root dword 1603:** `c0065800 86007fc0 fffffffe 000000ff 00000001 00000000 00000019 0000c3e1`.
  - It differs from what §30 ran in two dwords: COHER_SIZE_HI `0xff` (ran: 0) and poll interval `0x19` (ran: `0xa`).
  - The range was already full-scale and the GCR bits identical, so §30's negative result is not expected to change. A rerun with the exact form costs one line.
- **RELEASE_MEM, root dword 1627:** `c0064900 00000528 40010000 00008000 00000020 0000000f 00000000 00000000`. That is BOTTOM_OF_PIPE_TS index 5, no GCR bits, DST TC_L2, 64-bit data `0xf` to `0x2000008000`: the form §30 ran.
- **q16's WAIT_REG_MEM, acb dword 64:** `c0053c00 00000013 10444450 00000020 00000001 ffffffff 00000019`. q24's, at acb dword 81: `c0053c00 00000013 00008000 00000020 0000000e ffffffff 00000019`, whose reference is the frame.
  - Both have the same control as eopwait's (`0x13`: equal, memory, ME) and poll interval `0x19` (eopwait's: `0x10`).
- **The exact-form rerun line:**

  ```
  ~/bc5-work/exp0443/eopwait3 --submit --ks 1,2,3,4,5 --gwait --acqdw 86007fc0,fffffffe,000000ff,00000001,00000000,00000019,0000c3e1 --relw 00000528,40010000 --wctl 00000013 --wpoll 19
  ```

### 30.2 The exact-form rerun (the top, 2026-11-26 18:57:02): PASS

`eopwait3 --submit --ks 1,2,3,4,5 --gwait` with the title's exact ACQUIRE_MEM, release and wait dwords (30.1): all five k LANDED, M after 0.10-0.11 ms, G fence done, rc 0, GPU kernel lines 0 (`exp0443/pin8-20261126/eopwait3-5-exact.txt`). The negative result is closed exactly.

## 32. Note for exp 0439: what a compute ring holds around each job (0001, `compute_pin=1`; source `e330c7ba`)

Per job, in ring order (`amdgpu_ib_schedule`, `amdgpu_ib.c:124-`; `amdgpu_vm_flush`, `amdgpu_vm.c:783-919`; the gfx10 compute ring functions, `gfx_v10_0.c:9900-9927`):

| # | Part | When | Packet | Can wait for ever |
|---|---|---|---|---|
| 1 | pipeline sync | explicit sync fence, another context last on the ring, VM flush needed, GDS switch, VMID reset (`amdgpu_vm.c:749-769`) | `c0053c00 00000013 <ring fence addr> <sync_seq> ffffffff 00000004` (`gfx_v10_0.c:8754-8762`): this ring's own last emitted seq | yes, if an earlier job's fence on the same ring never lands |
| 2 | VM flush | the VMID needs it | WRITE_DATA × 2 to `CTX<vmid>_PAGE_TABLE_BASE`, then WAIT_REG_MEM operation 1, register space (`…00000043`), REQ/ACK of the ring's invalidation engine, ref = mask = `1 << vmid`, poll `0x20` (`gmc_v10_0.c:359-406`, `gfx_v10_0.c:9038-`); no semaphore on the gfxhub (`gmc_v10_0.c:198-203`) | yes, if the engine never acks |
| 3 | PASID mapping | the VMID's PASID changed | one register write to `IH_VMID_<n>_LUT` (`gmc_v10_0.c:407-419`) | no |
| 4 | the VM block's fence | with 2 or 3 | RELEASE_MEM (`amdgpu_vm.c:884`, `hw_vm_fence`): the "+2" of §25 | as 8 |
| 5 | GDS switch / mem sync | GDS differs / `AMDGPU_IB_FLAG_EMIT_MEM_SYNC` (BC5: flags 0) | register writes / ACQUIRE_MEM | no / as an acquire |
| 6 | HDP flush, COND_EXEC | never here: an x86 APU skips the HDP flush (`amdgpu_device.c:6538-6541`), and the compute ring functions have no `init_cond_exec` | — | — |
| 7 | the IB | always | `c0023f00 …`; `CP_HQD_IB_CONTROL` bit 31 set while inside | the title's own waits |
| 8 | the job's fence | always | RELEASE_MEM with the kernel's GCR bits and `CACHE_FLUSH_AND_INV_TS` | only until earlier work reaches end of pipe |

**An HQD that is active, outside an IB, with its fence unsignalled and no waves alive** stands in one of three places. The ring dword at `CP_HQD_PQ_RPTR` says which:
- **1, the pipeline sync:** `0x13 … 0x4`. Then compare the polled seq with the ring's last signalled seq in fence_info.
- **2, the TLB-invalidation ACK poll:** `0x43 … 0x20`. Then it is the ring's invalidation engine, VM inv eng 4-10 on 0001.
- **8, the fence:** `c0064900`.

## 33. Design note for patch 0006: replacement without a hole, deferred true unmaps, and the other implicit waits (2026-11-26 night; source v7.3.5-ogc2 `e330c7ba`, `drivers/gpu/drm/amd/amdgpu/` unless named)

This is the note only. No patch code is written yet. The build waits for the design to hold.

### 33.1 Where the hole and the wait come from

**What BC5 itself does.** BC5 maps inside a PRT window with `AMDGPU_VA_OP_REPLACE` over the PRT pages, and unmaps there by a REPLACE back to PRT pages (`backend/src/direct.cpp:92-107`, as RADV's sparse binds). Outside a window it uses MAP and UNMAP. So in BC5 most unmaps are replacements.

**What a REPLACE does in the kernel:**
- `amdgpu_vm_bo_replace_map` (`amdgpu_vm.c:1941-1977`) first calls `amdgpu_vm_bo_clear_mappings` (`:2054-2159`).
- `amdgpu_vm_bo_clear_mappings`:
  - moves every old mapping in the range to `vm->freed`, cut to the range (`:2114-2126`);
  - re-inserts the uncovered head and tail of a cut mapping as new mappings on their BO's `invalids` (`:2086-2105`, `:2128-2156`).
- Then the new mapping is inserted (`:1974`).

**What the ioctl then runs.** The ioctl's `amdgpu_gem_va_update_vm` (`amdgpu_gem.c:790-830`) runs, in this order:
1. `amdgpu_vm_clear_freed(…, &vm->last_update)`.
   - It syncs to every fence of the VM's own CS on the root resv: `AMDGPU_SYNC_EQ_OWNER`, owner = the VM, usage READ (`amdgpu_vm.c:1596-1602`, `amdgpu_sync.c:253`).
   - It writes zero PTEs with `flush_tlb = true` (`:1611`).
   - Its fence becomes `vm->last_update`.
2. `amdgpu_vm_bo_update(bo_va, false)` for the new mapping.
   - It syncs only to the BO's moving fences (`AMDGPU_SYNC_EXPLICIT`, `:1346-1348`). For the PRT form (no BO), it syncs to nothing (`:1324-1327`).
   - It writes the valid or PRT PTEs into `bo_va->last_pt_update`, or into `vm->last_update` for a per-VM BO (`:1370-1373`).
3. `amdgpu_vm_update_pdes`, explicit only (`:1024`, sync NULL), into `vm->last_update` (`:1038`).

**Both page-table jobs go to the same scheduler entity,** `vm->delayed`:
- `immediate` is false in both calls (`amdgpu_vm.c:1611`, `:1400`), and the entity is chosen by `p->immediate` (`amdgpu_vm_sdma.c:47-58`).
- An entity runs its jobs strictly in order: `drm_sched_entity_pop_job` peeks the head, waits for that job's dependencies, and only then pops it (`scheduler/sched_entity.c:536-562`).
- So the new mapping's valid PTEs cannot land before the clear. The clear cannot land before every job of the VM that was in flight at the call has ended.
- Every later CS syncs to the page-table fences of its BOs and to `vm->last_update` (`amdgpu_cs.c:1157`, `:1170`, `:1190`, `:1204`). So it is held behind the same wait. That is §31's cycle, and it is what exp 0439's trace shows.

**The CS path has the same coupling.** `amdgpu_cs_vm_handling` also calls `amdgpu_vm_clear_freed(adev, vm, NULL)` (`amdgpu_cs.c:1149`), for DELAY_UPDATE leftovers. With a NULL fence the clear does not become `last_update`. But it still sits at the head of `vm->delayed`, in front of this CS's own updates (`:1166`, `:1186`, `:1196`), which the CS then syncs to. **Any clear queued with a dependency on user jobs blocks every page-table update queued after it.** That holds for the clear's own ioctl and for every later one. 0006 must therefore never queue a page-table job that depends on user jobs while the parameter is on. That one rule drives all of 33.2 and 33.3.

### 33.2 Replacement without a hole

**Rule.** For a freed range that a mapping now in the VM's interval tree covers completely, do not clear: the covering mapping's update overwrites those PTEs. A covering mapping is the new mapping, or a PRT mapping as in BC5's unmap form. A range covered only in part is split. The covered part follows this rule, and the rest is a true unmap (33.3).

**What changes, function by function** (all behind `amdgpu.bc5_vm_nohole`, default 0; with 0 every path is byte-for-byte today's):

- **`amdgpu_vm_bo_clear_mappings`.**
  - For each mapping it moves to `vm->freed`, it keeps a reference to the old BO (`amdgpu_bo_ref(tmp->bo_va->base.bo)`, taken before `bo_va` is set to NULL at `:2123`). This goes into a new field `bc5_old_bo` of `struct amdgpu_bo_va_mapping`.
  - The cut head and tail are unchanged (`:2128-2156`): they are still valid PTEs of the old BO, and a later `bo_update` rewrites them with the same values.
- **`amdgpu_vm_bo_replace_map`.** No change; it inserts the new mapping (`:1974`) before the ioctl reaches `clear_freed`. With `AMDGPU_VM_DELAY_UPDATE` the clear runs at the next CS (`amdgpu_cs.c:1149`), also after the insert. So "covered" can always be decided against the tree.
- **`amdgpu_vm_clear_freed`.**
  - For each freed mapping it walks `amdgpu_vm_it_iter_first(&vm->va, start, last)` and splits the mapping into covered and uncovered pieces.
  - **Covered pieces:** no PTE write. The mapping moves to a new list `vm->bc5_covered`, and the covering `bo_va` is marked to flush (next item).
  - **Uncovered pieces:** they go to 33.3. They are never cleared here with a sync to the VM's jobs.
  - The `EQ_OWNER` sync at `:1596-1602` is not taken while the parameter is on.
- **`amdgpu_vm_bo_update`.**
  - `flush_tlb` is today `clear || bo_va->base.moved` (`:1302`, `:1375-1377`). A mapping written over valid PTEs of another BO must flush, or the UTCL2 keeps the old translation for as long as no other update flushes the VMID. The stock path got the flush from the clear (`:1611`, `flush_tlb = true`).
  - 0006 adds `bc5_needs_flush` on `struct amdgpu_bo_va`, set by `clear_freed` for a covering `bo_va`. `bo_update` ORs it into `flush_tlb` and clears it.
  - The flush itself is the stock mechanism. `params.needs_flush` raises `vm->tlb_seq` when the update's fence signals (`amdgpu_vm.c:1043`, `:1055-1098`, `:1258-1260`). The next job of the VM that grabs a VMID then gets `vm_needs_flush` (`amdgpu_ids.c:374`) and flushes in its preamble (§32 row 2).
- **Old BO lifetime (covered pieces).**
  - The old pages stay reachable through the old PTEs until the covering update has landed. So the old BO must outlive that update's fence, which is not known when `clear_freed` runs.
  - `amdgpu_gem_va_update_vm` computes the fence that covers both page-table updates (`amdgpu_gem.c:816`, `dma_fence_unwrap_merge(vm->last_update, bo_va->last_pt_update)`). After that, 0006 empties `vm->bc5_covered`: for each mapping it calls `amdgpu_bo_fence(old_bo, fence, true)`, then `amdgpu_bo_unref(&old_bo)`, then `amdgpu_vm_free_mapping(…, fence)`. The last call keeps the PRT count right (`:1538-1546`).
  - For the CS path (DELAY_UPDATE leftovers), 0006 falls back to today's clear for that mapping. BC5 passes no DELAY_UPDATE (`direct.cpp:103-107`: flags are only the page flags).
- **The old BO's own fences.**
  - The old BO's own fences already hold its memory for the jobs that had it in their BO list (`amdgpu_cs.c:1353-1369`). The added fence holds it for the PTE window.
  - A job that reaches the old BO only through its VA, without a BO-list entry, is covered as today. A per-VM BO shares the root resv, which carries every CS fence. Whether every userptr BO BC5 uses is in each job's BO list is TODO(verify) in `direct.cpp`'s submit.
  - TODO(verify): an individual BO used by a job only through its VA is not protected by a fence. Today the clear's wait protects it. In 0006 the old pages of such a BO could be freed while a running job still reads them through a stale TLB entry. The covered rule must therefore also add a snapshot of the VM's CS fences to the old BO. That is `amdgpu_sync_resv(…, EQ_OWNER)` into a `dma_fence_array`, attached with `amdgpu_bo_fence`. It is a CPU-side attach and creates no job dependency, so it costs nothing on the GPU. **Include it.** It makes the old BO's memory live as long as stock guarantees.
- **Huge-page PDEs and freed page tables.**
  - A valid update with a fragment at least as large as a PD level writes a PDE-as-PTE. It hands the page tables below to `params->tlb_flush_waitlist` and sets `needs_flush` (`amdgpu_vm_pt.c:916-929`). They are unreferenced right after the commit (`amdgpu_vm.c:1262`, `amdgpu_vm_pt.c:559-575`).
  - Page tables share the root resv. Their memory is kept until every CS fence of the VM and the update's own fence have signalled: the commit adds the update's fence to the root resv with BOOKKEEP (`amdgpu_vm_sdma.c:130-132`). A running job that walks an old PT therefore reads valid, unchanged memory until then. No change is needed.
  - The PRT form of a replacement writes PRT entries at the level the fragment allows. It is the same path.
  - On this APU, userptr pages are seldom contiguous, so PTE-level fragments are the common case (`amdgpu_vm.c:1208-1238`).
- **A running job and the old translation.** A job already running keeps the old translation until a flush. After the covering update lands, its next access may see the old pages or the new ones: whatever its TLB holds.
  - Both are live memory: the old pages are kept by 33.2's fences, and the new ones are the mapping. So it never faults and never reads freed memory.
  - The zero cover turning into data is this case. A job that reads a PRT window while BC5 binds memory into it reads zeros or the new data, never garbage. The guest asked for a change while its own job runs.
  - TODO(verify): the PS5's ordering for a remap under a running job is not sourced. On today's kernel the job would wait instead (the clear's sync). So this is a behaviour change, and it is why the parameter defaults to 0.

### 33.3 True unmaps (and the uncovered tails)

**A flag "user space guarantees no job in flight uses this range"** would be a new bit in `drm_amdgpu_gem_va.flags`. It would make `clear_freed` skip the `EQ_OWNER` sync and clear at once.
- What it must still do: attach the snapshot of the VM's CS fences to the BO, as in 33.2. Otherwise a lying or buggy user space frees pages that a running job still reaches through its VA. That is a use-after-free of physical memory across processes, which today's wait prevents.
- With the attach, a wrong guarantee only faults the process's own job (a VM fault, possibly a ring timeout and reset): safe to offer.
- **Not recommended for 0006 anyway.** It needs a uAPI bit, BC5 cannot know which jobs read a guest range, and the deferral below needs no promise.

**The deferral (recommended).** A true unmap's clear waits for exactly the jobs in flight at the unmap, as today. The difference is that the wait happens on the CPU side, so that no job in `vm->delayed` ever stands on a user fence.

At `clear_freed` time (parameter on), for each uncovered piece:
1. Take the snapshot: the `EQ_OWNER` fences of the root resv as a `dma_fence_array`.
2. Move the mapping, with its `bc5_old_bo` reference, to `vm->bc5_deferred`.
3. Give `clear_freed`'s caller a **bc5 deferred-clear fence**: a `dma_fence` of 0006's own, signalled once the real clear job's fence signals.
   - `amdgpu_gem_object_close` then attaches it to the BO, as it does with today's clear fence (`amdgpu_gem.c:355-362`).
   - The VA ioctl does **not** put it into `vm->last_update`. No later CS needs the clear: a later job that touches the range reads the still-live old pages, which is what stock would have it read before the clear landed.
4. When the snapshot signals, a `dma_fence_add_callback` queues a work item. The work item reserves the root PD (`amdgpu_bo_reserve(vm->root.bo, true)`) and clears every deferred piece whose snapshot has signalled, with no sync (its dependencies are done). It does this through the stock `amdgpu_vm_update_range(…, flush_tlb = true, …)` on `vm->delayed`.
5. It then attaches the job fence to each old BO and drops the reference. It signals the deferred-clear fence from a callback on the job fence, and then unreserves the root PD.

**A new mapping over a deferred range:**
- Before its clear is queued: the overlap is covered (33.2). The overlap leaves `bc5_deferred` and joins `bc5_covered`. That trimming is done in `clear_freed` and in a hook at `amdgpu_vm_bo_insert_map` (`:1814`), so a pending clear can never wipe the new PTEs.
- After its clear is queued: the clear is ahead in the same entity, so it lands first. Its dependencies are already signalled, so the new update waits only for one short SDMA job.

**Teardown.** `amdgpu_vm_fini` cancels the work item. It clears or drops what is left (the VM dies; its page tables go with the root resv), drops the old-BO references and signals the deferred-clear fences.

**Partially covered tails, the answer to the question.** They can be cleared separately and later. They are exactly the uncovered pieces above. Nothing else in the VM needs them cleared at once, because the old BO's pages stay live until their clear lands.

**exp 0439's "defer until all rings are idle"** would also break the cycle. It is coarser than the snapshot, though:
- A busy title may never let all rings go idle. The freed list, and the memory of every unmapped BO, would then grow without bound.
- It also waits for jobs submitted after the unmap, which have nothing to do with the range.

The snapshot waits only for the jobs stock waits for, so it is never later than stock.

**Locking risk.** A work item that takes the root resv is new for a gfx VM. It nests no lock under the resv and holds it only for the CPU-side job build, so it is the same pattern as the CS. TODO(verify) with lockdep on the first boot (`CONFIG_PROVE_LOCKING` is not in the box's kernel: read the boot's config).

### 33.4 Other places where a CS waits for earlier jobs of the VM

**1. Userptr invalidation (the MMU notifier).** It holds back the CPU, not the GPU:
- `amdgpu_hmm_invalidate_gfx` waits with no timeout for every BOOKKEEP fence on the resv (`amdgpu_hmm.c:64-87`, `dma_resv_wait_timeout(…, MAX_SCHEDULE_TIMEOUT)`). It does so in the thread that changes the mapping: munmap, mprotect, madvise, mremap, a page migration, or khugepaged collapsing a THP.
- TODO(verify): the source reads `bo->parent->tbo.base.resv` (`:80`). For a userptr BO `parent` is not set by `amdgpu_gem_userptr_ioctl` as far as read. This must be read once more before 0006 relies on it.
- If that thread is the emulator's and a job in flight on that userptr waits for a job this thread has yet to submit, the thread hangs. This is a cycle like §31's, but on the CPU.

**2. The next CS after an invalidation:**
- It finds `user_invalidated` and validates the BO to the CPU domain (`amdgpu_cs.c:975-985`). That is a TT→SYSTEM move, which waits on the CPU for the BO's fences (`amdgpu_ttm.c:557-566`, `ttm_bo_wait_ctx`).
- Then it validates back: SYSTEM→TT, `ttm_bo_move_null` (`:551-556`).
- `amdgpu_vm_handle_moved` then updates the userptr's `bo_va`. For a userptr BO the update is a **clear** whenever the BO is not reserved by this CS's ticket (`amdgpu_vm.c:1674-1689`: userptrs are never trylocked). A clear syncs to all of the VM's jobs (`:1312-1316`) and becomes `vm->last_update` (`:1370-1371`).
- So an invalidated userptr that is not in this CS's BO list brings back exactly §31's wait. 0006 must give `bo_update(clear = true)` the same deferral as 33.3 when the parameter is on. This is the third path: the PTEs of a BO whose pages are going away.
- Its lifetime rule is the stock one: the notifier has already waited, on the CPU, for the BO's fences.

**3. The `amdgpu_bo_move` events of exp 0439's trace** (60 MB and 4 MiB, on the game's main thread, just before the unmaps). BC5 makes every userptr with `AMDGPU_GEM_USERPTR_VALIDATE` (`direct.cpp:812-818`). There are two readings, and the trace's `old`/`new` placement fields tell them apart:
- **(a) Imports being made:** a single SYSTEM(0)→TT(1) per BO, from `amdgpu_gem_userptr_ioctl`. It is a null move: no copy, no GPU job, no fence wait.
- **(b) An invalidated userptr re-validated in a CS:** a TT(1)→SYSTEM(0) and then a SYSTEM(0)→TT(1) on the same BO, from `amdgpu_cs_ioctl`. The first move waits on the CPU for the BO's fences.
- Reading (a) is the likelier one: new guest memory imported right before the old one is unmapped, which is BC5's import-then-retire order (exp 0432 D, `BC5_DIRECT_UNMAP_NOWAIT`).
- The ask for exp 0439: the `old_placement`/`new_placement` columns of those two events, plus `amdgpu_mn_invalidate` or `mmu_notifier` events and munmap/mprotect from the emulator around them (`syscalls:sys_enter_munmap`, `sys_enter_mprotect`). If any is (b), its cause (which mapping change invalidated the range) is a separate host-side fix.

**4. `vm->last_update`.** Its writers:
- `amdgpu_gem_va_update_vm`'s clear (`amdgpu_gem.c:790`);
- `bo_update` with `clear` or of a per-VM BO (`amdgpu_vm.c:1370-1371`);
- `update_pdes` (`:1038`).

Every CS syncs to it (`amdgpu_cs.c:1204`). With 0006 on, only explicit-only jobs reach it (valid PTEs, PDEs), so a CS waits there only for the page-table work itself.

**5. Unchanged: the VMID grab.** A job that needs a VMID that is busy for another VM waits for it (`amdgpu_ids.c`, `amdgpu_vmid_grab_idle`). That one is per VMID, not per range: it is the ring's own matter (§32) and 0006 does not touch it.

### 33.5 The title-free test: `vmrepl` (pinwaitn family, raw ioctls, `--submit` only)

**Setup.** One context in one VM:
- label BO `L` (UC), data BOs `D0` and `D1` (4 KiB; `D0` filled with 0, `D1` with a marker);
- a VA `X`, first mapped to `D0`.

**Steps:**
1. **A** on compute index 0: WAIT_REG_MEM on `L.a == 1`, then WRITE_DATA `L.done_a = 1`. A's BO list has `L` only; `X` is not in it.
2. Wait 50 ms for A to stand in its wait (as pinwaitn).
3. Replacement:
   - `--mode replace`: `AMDGPU_VA_OP_REPLACE` of `X` with `D1`.
   - `--mode prt`: map `X` as PRT, then REPLACE it with `D1` (BC5's form).
   - `--mode unmap`: UNMAP `X` from `D0`, then MAP it to `D1`.
4. **G** on the GFX ring, BO list `L` + `D1`: COPY_DATA from `X` to `L.seen`, then WRITE_DATA `L.a = 1`, which is what A waits for.
5. Wait up to 2 s for `L.done_a == 1` and G's fence.

**Expected:**
- **Stock:** STUCK, rc 3. A never ends by itself, because G is held behind the clear, which waits for A. That is §31's cycle in four jobs. The host release at 2 s ends it, under the box's 10 s lockup timeout, so no reset is expected. Any GPU kernel line still means R55.
- **0006 on, `replace` and `prt`:** PASS, `L.seen` = `D1`'s marker, with no host-side release.
- **0006 on, `unmap`:** also PASS. The MAP's update waits for nothing, and the unmap's clear is deferred until A ends.
- **Extra check `--late`** (after PASS): read `X` through a third job once A's snapshot has signalled. It must read `D1`, which proves that the deferred clear did not wipe the new PTEs.

**The release.** A host-side release (the CPU writing `L.a`) only after the 2 s timeout, so a STUCK run ends without a reset. The timeout itself is the result.

### 33.6 What 0006 is, and what is open before the build

**Patch.** 0006 goes on top of 0001 (it does not need 0003/0004/0005): one parameter `bc5_vm_nohole` (0444, read once at VM init into `vm->bc5_nohole`, so a VM never mixes modes) and the paths of 33.2-33.4. The estimate is 250-350 lines, mostly in `amdgpu_vm.c` and `amdgpu_gem.c`, plus two fields and a work item in `amdgpu_vm.h`.

**Open before the build:**
- the `bo->parent` reading at `amdgpu_hmm.c:80`;
- whether the box kernel has lockdep, for 33.3's work item;
- the trace columns of 33.4 item 3 (not needed for the build).

**Not changed:** the stock wait for any VM with the parameter at 0; KFD VMs (`vm->is_compute_context`), whose clears keep today's path; and the VMID grab.

**First boot.** Any new module build needs the maintainer at the box or the proven plug (the standing rule). The test then runs as in 33.5, stock first (expected STUCK, so on its own boot), then 0006.

### 33.7 exp 0439's confirmation at an S3 stall (traces `exp0443/pin8-20261126/trace-185649`, `trace-190118`)

What the v4 dumps show:
- One compute HQD is inside an IB (`IB_CONTROL 0x80300027`), standing in the title's WAIT_REG_MEM, and every other HQD's ring is empty.
- The SDMA page-table job has `add_dep` on that standing job. BC5 made it by replacing a mapping in place: a merge, or the k1r cover giving way to data.
- Every later job of the VM is `drm_sched_job_unschedulable` on the page-table fence.

That is §31's cycle exactly. Its trigger is a replacement that fully covers the old range, which is 33.2's covered case. So 33.2 alone should end S3, without 33.3. S1 is not yet traced again.

### 33.8 The form BC5 should issue: one REPLACE (exp 0439's VA sequences of 2026-11-26)

**What BC5 issues today.** Outside PRT windows, BC5 replaces with an UNMAP ioctl, then a MAP ioctl, each without DELAY_UPDATE:
- **cover → data:** one UNMAP of the zero cover (flags 2) per piece, then a MAP of the data userptr (flags 0x8e);
- **merge:** 7 UNMAPs of the chunk mappings, then one MAP of the merged BO over the span, then the old BOs are freed.

**Why two ioctls defeat the no-hole rule.** The UNMAP's own ioctl runs `clear_freed` before the MAP exists (`amdgpu_gem.c:790`), so no covering mapping can be seen at that point. Under 0006 that clear can only be deferred (33.3), and the MAP then trims it. That works, but it needs the whole of 33.3.

**Decision: form (a), one `AMDGPU_VA_OP_REPLACE` of the new BO over the old range.**
- One REPLACE per cover range; one REPLACE over the merge span.
- In a single ioctl, `replace_map` cuts the old mappings to the range (`amdgpu_vm.c:1960`, `:2054-2159`) and inserts the new one (`:1974`) before `clear_freed` runs. So every freed piece is covered and 33.2 applies in full.
- Nothing is cleared. The new BO's PTE job syncs only to its moving fences (none for a fresh userptr). The TLB flush is forced. Each old BO, the cover or a chunk, gets the update's fence plus the VM fence snapshot before its handle is freed.

**Without 0006** the same REPLACE behaves exactly as today's pair: one clear with the full sync, then the map. So BC5 can switch to REPLACE now, with no behaviour change on 0001.

**0006 in two steps:**
1. **Phase 1 (tonight's patch):** 33.2 only, the covered case, plus the forced flush and the old-BO fences. With the parameter on, every true unmap keeps stock behaviour. That covers lazy release, userptr release and scratch regrow, which are rare and absent from every stall traced.
2. **Phase 2:** 33.3's deferral, and 33.4's userptr clear, only if a stall is ever traced on a true unmap. The "user space takes responsibility" flag stays unrecommended: it would need a uAPI bit and the same fence attach.

**The test:** `vmrepl --mode cover`. A 2-MiB VA is mapped to a READABLE zero BO. A on a compute index stands in a WAIT_REG_MEM. The VA is REPLACEd by a 2-MiB data BO with flags 0x8e. G on the GFX ring reads the data through the VA and writes A's label.
- **0001:** stuck until the 2-s host release. This is the title-free reproduction.
- **0006 on:** PASS with no CPU release.

`--mode pair` (UNMAP + MAP) is kept as the second control: STUCK on both modules in phase 1.

### 33.9 Patch 0006 phase 1, vmrepl, the build slot (written 2026-11-26 night; not built yet)

**Patch** `backend/kernel-patches/0006-amdgpu-vm-nohole-replace.patch`, md5 `04c12f76` (`44424e62` before the 0644 change), on top of 0001: 6 files, +209/-5. Parameter `bc5_vm_nohole` (default 0), 0644: writable at run time, because it is read once per REPLACE ioctl and nothing it sets outlives that ioctl. So one 0006 boot covers 0 and 1.
- **The ioctl:** it arms `vm->bc5_nohole_armed` around `amdgpu_vm_bo_replace_map`. It does so only when the parameter is 1, the VM is not a compute VM, `debug_vm` is off and there is no DELAY_UPDATE.
- **`__amdgpu_vm_bo_clear_mappings`:** when armed, each removed (cut-to-range) mapping goes to `vm->bc5_covered` with a hold that takes a reference on the old BO. If the hold's allocation fails, that mapping takes the stock `vm->freed`.
- **`replace_map`:** it marks the new `bo_va` `bc5_needs_flush`. `amdgpu_vm_bo_update` ORs that into `flush_tlb`.
- **`amdgpu_gem_va_update_vm`:** right after the new mapping's `bo_update`, `amdgpu_vm_bc5_covered_done` runs. `keep` = merge(root PD singleton up to READ, the update fences). Each hold drops its BO reference from a work item once `keep` signals. The mapping is freed with `keep`, which keeps the PRT count right.
- **Before any new PTE is written** (VM not ready, `clear_freed` or `bo_update` failed), `amdgpu_vm_bc5_covered_abort` gives the covered mappings back to `vm->freed`. The ioctl's end and `amdgpu_vm_fini` call it too, as a guard (`WARN_ON` in fini).
- **Not touched:** UNMAP, CLEAR, BO free, the CS path, KFD VMs.
- **A change from 33.2:** the old BO is held by a reference until `keep`, not by a fence added to its resv. That needs no lock on the old BO's resv (it is not locked in the VA ioctl) and adds no fence that implicit sync of other submissions could pick up.

**Test** `kit/vmrepl.c` (libdrm, compute 0 and GFX 0; `--mode cover` = one REPLACE, `--mode pair` = UNMAP + MAP, both BC5's 2-MiB cover → userptr form, flags 2 then 0x8e). Exit 0 PASS, 4 HELD (done only after the CPU release), 1 FAIL, 2 refused, 3 STUCK (R55). The build and dry runs go in `kit/x443k.sh`, a box slot through `lockrun443.sh`, CPU only.

**Expected results:**

| Module | `cover` | `pair` |
|---|---|---|
| stock or 0001 | HELD: the title-free reproduction of §31 | HELD |
| 0006, `bc5_vm_nohole=1` | PASS | HELD |
| 0006, `bc5_vm_nohole=0` | HELD | HELD |

**Confidence.** The design follows the source line by line. The code is not compiled yet. Risks:
1. **The build itself:** headers, and `dma_resv_get_singleton` / `dma_fence_unwrap_merge` in this tree.
2. **A job reaching the new BO only through its VA, without a BO-list entry:** the job does not sync to the PTE update and can read the old PTEs (the cover) for a short time. The stock pair has the same property for its MAP, so BC5 must list the data BO, as vmrepl's G does.
3. **The old BO's memory if it is evicted** while the reference is held and before the update lands: TTM moves it, and the stale PTEs then point at freed pages for that window. The BOs concerned are GTT or userptr on this APU; VRAM is TODO(verify).
4. **Module unload while a hold's work item is pending:** never done on the box (the module is loaded at boot, pin-once).

The first boot needs the maintainer at the box or the plug (the standing rule).

**Run sheets:** `kit/RUNSHEET-vmrepl-0001.txt` (the control on the proven 0001 module: cover and pair HELD) and `kit/RUNSHEET-vmrepl-0006.txt` (the first 0006 boot: the parameter at 0 gives HELD/HELD, at 1 it gives cover PASS and pair HELD, then exp 0439's title run with VA_DEFER=3).

### 33.10 The 0006 build (x443k2, 2026-11-26 19:39-19:44, the top's slot)

- **First try** (x443k, 19:31): `amdgpu_vm.c:1969: implicit declaration of '__amdgpu_vm_bo_clear_mappings'`. The forward declaration sat after `replace_map`, its caller. It was moved before it. Patch md5 `7e8e304ebb5d0280f67cbf53a04baa08`, which supersedes `04c12f76`. The failed directory was kept as `pin735-0006-fail1`.
- **Build:** `~/bc5-work/exp0443/pin735-0006`, **PIN `a22f66f0734d60e0f6ef22506c0c078c`**. build-pin reports ALL CHECKS PASSED: parameters = installed + `compute_pin` + `bc5_vm_nohole`. The make log has no compiler warning: its 2 hits are pahole's version note and the file name `amdgpu_vf_error.o`. Stock rebuild `acf6675a`. Trimmed to 92 MB; loader v3.4 `635b6cd9` beside it.
- **vmrepl** `87a7c666` (source `c7728941`): both dry runs rc 0 on stock, with the maps made and the plan printed.
- **`pin-once.sh check` as the user:** rc 2, no refusal. Two root-only items are unread (`grub.cfg`, `grubenv`), so the check runs again with sudo before the arm.

### 33.11 The first 0006 boot (the top, 2026-11-26 19:48:18; record `exp0443/vmrepl0006-20261126`, `vmrepl-stock-20261126`)

**vmrepl:**

| Run | `cover` | `pair` |
|---|---|---|
| Stock control (before the boot) | HELD rc 4 | HELD rc 4 |
| 0006, parameter 0 | HELD | HELD |
| 0006, parameter 1 | PASS rc 0 ("after G's submit 0.1 ms: A done, G done, seen 1"); runs 2-6 all PASS | HELD rc 4 |

- The stock control is the cycle of §31, reproduced title-free.
- The kernel log has nothing new and no WARN from `amdgpu_vm_fini`. The only lines are the two known dc/irq_service WARNINGs of every late-insmod boot.
- So phase 1 does what 33.2 designed.

**The title run** (exp 0439's arm R, VA_DEFER=3, trace on). Its stalls ended in "ring comp_1.2.0 timeout" plus a successful ring reset at 19:50:36 (R55).

`kit/pt443.py` reads `trace-k6aR.txt.zst`, 734,013 events, page-table context 473:
- **Unmap events:**
  - **REPLACE cuts (bo=0):** 28,943 in all: bc5-ring 24,550, game-main 4,385, bc5-chainwd 8.
  - **Plain (with a BO):** BC5's own threads during the run, 7. The rest is teardown and other processes: bc5-rr-watch 29,436 (all at 137.49 s, the process teardown after the reset), plus the desktop's and the presenter's.
- **Page-table jobs with a user dependency:** 1,026, every one after a plain unmap and none after a REPLACE cut. 1,023 are the teardown (they ran 35 ms later).
- **The three stalls of the run:**
  - **113.99 s, bc5-ring:** UNMAP of 0x40 pages at `106300000`, then MAP of 0x80 pages at the same start. The clear waited 1.98 s, until the jobs drained.
  - **127.35 s, bc5-ring:** UNMAP of 0x40 at `105700000`, then MAP of 0x80. The clear waited 10.0 s, until the timeout.
  - **127.35 s, game-main:** UNMAP of 0x40 at `101200000`, then MAP of 0x400.
- **Every other hold on a page-table fence:** 342 user jobs in all, median 0.15 ms, none of the rest above 8 ms. They are page-table jobs with no user dependency, running in order.

**What the three are.** The addresses are BC5's submission slots: `kScratchVa = 0x1000'0000'0000` (`direct.cpp:292`), slot `cur` at `kScratchVa + (cur << 32)` (`:520`), in GPU pages `0x1_0000_0000 + cur * 0x10_0000`. Slots 0x63, 0x57 and 0x12 were each resized 256 KiB → 512 KiB or → 4 MiB, exp 0432's slot growth. `scratch_free()` (`:570-578`) issues the UNMAP through `amdgpu_bo_va_op_raw` directly, and the new slot is mapped with MAP (`:536`). Neither goes through `va_unmap`/`va_map`, so VA_DEFER=3 never sees them.

**Reading.** The top's reading holds:
- every stall of this run is a slot regrow, and is a plain UNMAP + MAP;
- no REPLACE got a dependency;
- REPLACE page-table jobs queued behind the stuck clear waited with it. That is the in-order entity of 33.1. At 127.394 a REPLACE's job 473:104431 held four compute jobs behind 473:104415.

Nothing in the trace speaks against 0006 itself.

**BC5 fix for the slot regrow (no kernel change):** REPLACE the slot.
- Allocate the new BO, then `AMDGPU_VA_OP_REPLACE` it over `[slot_va, slot_va + new_size)`, then free the old BO; under 0006 the kernel holds it. Growth by powers of two always covers the old range.
- `list_gen++` as now.
- In exact-size mode (`s432_grow` off) a smaller slot must keep its old size, or the old tail is a true unmap.
- This is safe only because the slot is free when it is resized: no in-flight job reads that slot's IB, since the CPU is about to write a new one there. TODO(verify) in `direct.cpp` that every resize is reached only for a slot whose last job has signalled.

### 33.12 Phase 2: the unmaps that cannot be a REPLACE, and their kernel side (design only)

**BC5's plain unmaps** (`direct.cpp`, main):

| # | What | Code | As a REPLACE? |
|---|---|---|---|
| 1 | slot regrow | `scratch_free()` from the resize at `:497` (UNMAP at `:574`), then the MAP at `:536` | yes (33.11) |
| 2 | teardown at device close (`Device::~Device` `:740-775`: userptrs, mappings, PRT windows, slots, shadow, args slot) and the snap ring (`:361`, `:407`) | `:746-774` | not needed: no new job follows |
| 3 | userptr release (`:853-854`, with its aliases), unmap of a mapping (`:1023`), mappings of a freed BO (`:1076`, `:1088`), lazy release after 30 s (exp 0439's VA_DEFER path) | `va_unmap` → UNMAP | yes, if a cover takes its place |
| 4 | PRT window removal (`:752`, CLEAR) | CLEAR | at device close only |

**For row 3:** nothing has to take the place, but something can, at no cost. REPLACE the range with PRT pages: `amdgpu_bo_va_op_raw(dev, nullptr, 0, size, va, AMDGPU_VM_PAGE_PRT, AMDGPU_VA_OP_REPLACE)`. That is BC5's own PRT-window unmap form (`:106`) and RADV's sparse unbind.
- In the kernel it is a covered REPLACE on `prt_va` (33.2's case): no clear, and the old BO is held until the in-flight jobs end.
- **What it costs:** the range stays in the VM's interval tree as a PRT mapping. A stray access reads zeros and writes are dropped, where stock would fault.
- **The rule it imposes:** any later map of that VA must be a REPLACE, not a MAP (`amdgpu_vm_bo_map` refuses an overlap with -EINVAL). BC5's `va_map` would then use REPLACE whenever the range is under such a PRT cover. VA_DEFER=3 already keeps that table.
- The PRT ranges never have to be cleared during play. At device close, one CLEAR over each (row 4) is fine.
- **With this rule BC5 issues no plain UNMAP during play,** and phase 2 needs no kernel change.

**Kernel phase 2, only if a stall is ever traced on a plain UNMAP that BC5 cannot avoid** (a BO freed while still mapped, or a userptr invalidation, §33.4 item 2):
- the deferred clear of 33.3: a fence snapshot, a callback, a work item that clears once the snapshot has signalled, and trimming by later maps;
- the same for `amdgpu_vm_bo_update(clear = true)` of an invalidated userptr in `amdgpu_vm_handle_moved` (`amdgpu_vm.c:1674-1689`).
- Neither is needed by anything traced so far.

**How long the holds live (the question of 28 thousand REPLACEs).**
- A hold lives until its `keep` signals: its update plus every CS fence on the root PD at the REPLACE. So the number alive is bounded by the REPLACE rate times the longest job in flight: about 700/s × the longest standing wait.
- Each hold pins an old BO:
  - a userptr's pages are not pinned by amdgpu (HMM), only the BO object;
  - a GTT slot BO keeps its pages, up to 4 MiB each;
  - a merged chunk BO, up to 60 MB.
- So the risk is memory during a long standing wait, not a leak. A leak would show as memory not returning after the run.
- **Measure on the next boot** (no rebuild):
  - sample `/sys/class/drm/card*/device/mem_info_gtt_used` once a second during the run (the gtt-watch line of the sheet);
  - check it is back at its pre-run value within 2 s of the game's exit;
  - read `kmalloc-96` and `kmalloc-128` in `/proc/slabinfo` before, during and after (root). A hold is 72 bytes: `dma_fence_cb` 24 + `work_struct` 32 + 2 pointers.
- If an exact count is wanted, a counter parameter (`bc5_vm_nohole_holds`, 0444) is a 6-line change for the next build.

### 33.13 Stall 1 of run k6aR (≈105-106 s), no page-table dependency: what the registers say, and eopwait4

**exp 0439's quick dump** (`~/bc5-data/captures/dt439/lsk6aR-sh/quick-1.txt`, read by the top): `CP_IB1` `0x1000_0000_2a60`, `CP_ME_HEADER_DUMP` `0xc0065800` (ACQUIRE_MEM), `CP_PFP_HEADER_DUMP` `0xc0053c00` (WAIT_REG_MEM), `GRBM_STATUS` `0xa0003028`, `GL2C_STATUS` `0x1`, gfx fences `0x1709`/`0x170b`, compute waves 0.

**Decoded from the source** (`drivers/gpu/drm/amd/include/asic_reg/gc/gc_10_1_0_sh_mask.h`, v7.3.5-ogc2 `e330c7ba`):
- **`GL2C_STATUS` bit 0 = `NONCACHEABLE_FLOAT_ATOMIC`** (`:29831`, mask `:29835`). The other named bits are `BC_COMPRESSED_WRITE_ATOMIC`, `COMPRESSED_GEN1_INVALID_SIZE` and `COMPRESSED_GEN0` (`:29832-29834`). Register `mmGL2C_STATUS` `0x2e02`, base index 1 (`gc_10_1_0_offset.h:8135`).
- **`GRBM_STATUS` `0xa0003028`** = `ME0PIPE0_CMDFIFO_AVAIL` 8, `RSMU_RQ_PENDING`, `DB_CLEAN`, `CB_CLEAN`, `CP_BUSY`, `GUI_ACTIVE`. No TA, SPI, SX, PA, SC, BCI, GE, CB or DB busy bit is set.
- **The ACQUIRE's `COHER_CNTL` `0x86007fc0`:** `CB_ACTION_ENA` (bit 25) and `DB_ACTION_ENA` (bit 26) are named (`:27368-27369`). Bits 6-14 and 31 are not named in this header; TODO(verify): Mesa's `sid.h` calls 6-13 CB0-7 DEST_BASE_ENA and 14 DB_DEST_BASE_ENA.
- **Its `GCR_CNTL` `0x0000c3e1`:** GLI_INV, GLM_INV, GLK_WB, GLK_INV, GLV_INV, GL1_INV, GL2_INV, GL2_WB, with GL2_RANGE 0, i.e. the whole cache (`nvd.h:456-501`).

**Inference (no AMD document available here; mark it as such):**
1. **`NONCACHEABLE_FLOAT_ATOMIC`:** by its name, a sticky status that a float atomic reached GL2 for memory it may not cache. The float atomics of RDNA1 are done in GL2, so on a UC/noncacheable line they cannot be done there.
   - BC5 maps every data chunk under `LABEL_UC=2` with `MTYPE_UC` (flags 0x8e: `AMDGPU_VM_MTYPE_UC` is `4 << 5` = 0x80, `amdgpu_drm.h:900`). A title float atomic into such a chunk would set this bit.
   - Whether the atomic is then dropped, or answered at all, is not known from a source. **eopwait4 measures it:** F[0] after the dispatch.
2. **What the ACQUIRE waits for.** `CB_CLEAN` and `DB_CLEAN` are set, so the CB/DB part of the ACQUIRE is done, and no wave is alive. What is left is the GCR part: a full GL2 write-back plus invalidate, and the GL1/GLK/GLV/GLI invalidates.
   - It cannot complete while GL2 holds a request it cannot retire. Candidates:
     - (a) a request that GL2 cannot serve, such as an atomic on a noncacheable line that waits for a memory-side atomic, if `EA` does not do one for that type;
     - (b) a write-back whose translation does not come back (`UTCL2`);
     - (c) a power or clock request outstanding (`RSMU_RQ_PENDING` is set: a pending request to the RSMU, the RLC's SMU interface).
   - **None of this is sourced.** `GRBM_STATUS2` (`:5560-5586`: `UTCL2_BUSY`, `UTCL2_RQ_PENDING`, `EA_BUSY`, `RLC_RQ_PENDING`, `TCP_BUSY`) in the next dump would split (a)-(c). Ask exp 0439 to add it.
3. **The PFP at WAIT_REG_MEM while the ME is at ACQUIRE_MEM** fits the PFP having parsed ahead to the next packet: the dcb's WAIT for the label. That label is what q24's release would set.

**Why eopwait3 passed:** its labels were already mapped `MTYPE_UC` (since §30, `eopwait3.c:346`), with the title's exact ACQUIRE, release and wait dwords, so "UC labels" is not the difference. What the title had and eopwait3 lacked is work before the ACQUIRE, and possibly a float atomic on UC memory (point 1).

**eopwait4** (`kit/eopwait4.c`, from eopwait3; `kit/fatom.s`; built by `kit/x443l.sh`): `--dispatch --shader fatom.bin --fmtype uc|nc|cc|default` runs a real shader on the GFX ring before G's ACQUIRE.
- The shader: every lane does `global_atomic_fmax` of 1.0 into F[0], a 4-KiB GTT buffer mapped with that MTYPE and passed in `COMPUTE_USER_DATA_0/1` (`gc_10_1_0_offset.h:4643`). The IGT dispatch state's `RSRC2` `0x90` loads 8 user SGPRs (`USER_SGPR` bits 5:1, `gc_10_1_0_sh_mask.h:17168`).
- F[0] is printed after each set: `0x3f800000` = done, 0 = dropped.
- That `global_atomic_fmax` exists on gfx1013 is what llvm-mc's assembly for `-mcpu=gfx1013` shows. If it refuses, the build stops.
- A real draw before the ACQUIRE would need the whole graphics state and is not done; the dispatch with the atomic is the cheaper and more targeted form.

**Build (x443l, 2026-11-26 20:19:59-20:20:02, CPU only):**
- **First try (20:06):** stopped, because the box toolchain has no `llvm-mc` or `llvm-objdump`. Its `clang` 21 has the amdgcn target and assembles `fatom.s` for `-mcpu=gfx1013` with its integrated assembler, which is the source that `global_atomic_fmax` exists on this chip.
- **`fatom.bin`** `e4fc7313`: `7e000280 7e0202f2 dd008000 00000100 bbfd0000 bf810000`.
- **`eopwait4`** `aaeee33c` (source `06b81e40`).
- **Dry runs on the stock boot:** both rc 2, "needs compute_pin=1", as eopwait3 refuses on stock. The plan and dwords print on the 0006 boot.

### 33.14 Stall 1 decoded: the dcb stands at its label wait, not in the ACQUIRE; the submitting threads were silent 1.96 s

**The registers of exp 0439's quick dumps of run k6aR**, decoded with `gc_10_1_0_sh_mask.h` (e330c7ba):

| Register | quick-1 (stall 1) | quick-2 (stall 2, slot regrow) | quick-3 (stall 3) |
|---|---|---|---|
| `GRBM_STATUS2` (`:5532`) | `0x50110008` / `0x50100008`: ME0PIPE1_CMDFIFO_AVAIL 8, EA_LINK_BUSY, CPF_BUSY, CPG_BUSY, EA_BUSY in one read of two | the same two values | `0x10100008`: EA_LINK_BUSY, CPF_BUSY |
| `CP_STAT` (`:6551`) | `0x9c008600`: ROQ_RING_BUSY, ROQ_INDIRECT1_BUSY, PFP_BUSY, CE_BUSY, ROQ_CE_RING_BUSY, TCIU_BUSY, CP_BUSY. **ME_BUSY (`0x20000`, `:6587`) is clear** | `0x94008600`: the same without TCIU_BUSY | 0 |
| `CP_BUSY_STAT` (`:6518`) | `0x400000`: CE_PARSING_PACKETS | the same | 0 |
| `CP_STALLED_STAT1` (`:6424`) | `0xc00`: ME_HAS_ACTIVE_CE_BUFFER_FLAG, ME_HAS_ACTIVE_DE_BUFFER_FLAG. None of ME_STALLED_ON_TC_WR_CONFIRM, ME_STALLED_ON_ATOMIC_RTN_DATA, ME_WAITING_ON_TC_READ_DATA or ME_WAITING_ON_REG_READ_DATA | the same | `0xc00` |
| `CP_STALLED_STAT3` (`:6383`) | `0x800`: CE_WAITING_ON_CE_BUFFER_FLAG. None of GCRIU_WAITING_ON_FREE, UTCL1_WAITING_ON_TRANS or UTCL2IU_* | the same | 0 |
| `CP_CPF_STALLED_STAT1` (`:6253`) | `0x1`: RING_FETCHING_DATA | the same | 0 |

**Reading** (the fields are from the source; what they imply is inference):
- **The ME is not busy,** and no ME stall bit (memory write confirm, atomic return, TC read, register read) is set. No GCR or translation wait bit is set either. So **the ME is not executing the ACQUIRE_MEM.** `CP_ME_HEADER_DUMP` holds the last header the ME took, not a packet in progress. The PFP is busy with the WAIT_REG_MEM header it holds, i.e. the dcb stands at its label wait (control `0x13`, as in §30.1).
- **All three candidates of 33.13 fall:** no ME wait on memory, `UTCL2_BUSY`/`UTCL2_RQ_PENDING` clear, and `RLC_RQ_PENDING`/`RLC_BUSY` clear.
  - `EA_LINK_BUSY` is set even in quick-3, where the CP is idle: background traffic.
  - `GL2C_STATUS` `0x1` is in all three: sticky, as the top says. It does not mark stall 1, though the float-atomic question stays open.
- **The CE bits** (waiting on the CE buffer flag, both buffer flags active in the ME) fit a CE that has run ahead of a DE (the ME) that stands still.
- **Stalls 1 and 2 have the same hardware shape:** the dcb at its label wait while the compute queues wait too. In stall 2 the job that would release them is held by the page-table clear. In stall 1 it is held elsewhere.

**The trace at stall 1** (`trace-k6aR.txt.zst`, 106.02-108.0 s):
- The game's last jobs before it are dcb `492:1249`, acbs `477:1223`, `479:647`, `482:619`, `484:47`, `486:38` and `490:33`. All were queued and **run at once**, with no scheduler hold and no dependency. All were done 1.96-1.97 s later, at 107.987-107.999.
- **Between 106.032 and 107.987 there is not one event of the game's process:** no CS ioctl from game-main or bc5-ring, no VA op, no job run. Then the waits end, with no job start before them.
- So the cycle was closed on the host: both submitting threads waited and submitted nothing, while the jobs in flight waited for a job they would have submitted.
- The release after about 2 s, without a GPU event before it, fits a CPU-side release by BC5's own watchdog. Stall 2's 1.98 s fits the same.
- The REPLACE of a cover piece at 106.0308, 5 ms after these jobs started, is not the cause:
  - a CPU write into the data BO released the waits, so the pollers' translation was right;
  - with 0006 at 1, a running job keeps the old cover translation until the next VMID flush (`amdgpu_vm.c:1081-1100`: for a graphics VM only `tlb_seq`, flushed in a later job's preamble). This is a 0006 hazard if a standing job polls a label inside a range replaced under it. It would not be released by such a CPU write.
- **Stall 1 is a host-side wait.** The next step is BC5's watchdog record at about 107.98 s: which thread waited where, and which label it released.

**The 0006 hazard just named** (a standing job reading a replaced range through a stale TLB entry) is new with 0006. TODO for exp 0439: does BC5 ever replace a cover piece that holds a label a job already in flight polls? Data with labels mapped after the job that polls them was submitted. If yes, that REPLACE needs an immediate VMID flush. Patch option for a later build: `amdgpu_gmc_flush_gpu_tlb_pasid` after the update fence, for an armed REPLACE only.

### 33.15 Patch 0007: `bc5_vm_nohole=2` flushes the VM's VMIDs after a covered REPLACE; vmrepl `--mode hazard`

**The hazard (33.14, exp 0439):** BC5 maps a chunk in the submit path of the job that needs it, and a GPU-written label can sit in a chunk the cover still holds while its poller already stands on a pinned ring. For a graphics VM the stock update only raises `tlb_seq` (`amdgpu_vm.c:1081-1100`), which a *later* job's preamble flushes (§32 row 2). So under 0006 a standing poller keeps the cover's translation of the replaced range until another job of the VM starts.

**Patch** `backend/kernel-patches/0007-amdgpu-vm-nohole-flush.patch` (on 0006; 4 files, +101/-5), md5 `e817d5b5`:
- `bc5_vm_nohole=2` = 1 plus the flush; 1 is 0006 unchanged, 0 is stock. The ioctl reads the parameter once (`READ_ONCE`) and arms `vm->bc5_flush_armed` with the REPLACE.
- **When `amdgpu_vm_bc5_covered_done` runs with the flush armed:** it stores the update fence as the VM's pending flush fence (the newest replaces the older one, since page-table updates land in order in one entity) and queues `vm->bc5_flush_work` on `system_unbound_wq`.
- **The work:**
  1. takes the fence and `dma_fence_wait`s it;
  2. under `id_mgr->lock` (GFX hub), calls `amdgpu_gmc_flush_gpu_tlb(adev, vmid, AMDGPU_GFXHUB(0), 0)` for every VMID whose `owner` is the VM's `immediate.fence_context` (`amdgpu_ids.h:43-72`, `amdgpu_ids.c:509`).
  - It flushes by VMID because a PASID flush does not reach a graphics VM's VMIDs on GFX10 (0005, §23).
  - On GFX10 with the KIQ up, that is one KIQ register write plus a wait on the invalidation engine's ack, and a CPU poll of the KIQ fence (`gmc_v10_0.c:235-263`, `amdgpu_gmc.c:868-906`).
- **Teardown:** `amdgpu_vm_fini` `cancel_work_sync`s it and drops the fence.
- **Counters** (read-only parameters): `bc5_vm_nohole_holds` (old BOs held now; this answers 33.12's measurement) and `bc5_vm_nohole_flushes`.

**What it waits for:**
1. The covering update's fence. That is a page-table job whose own dependencies are the new BO's moves, plus any page-table job queued before it in `vm->delayed`. Behind a stock clear stuck on a standing job (a plain UNMAP's), the flush is late by exactly as long, but it holds nothing else: it runs in a worker, not in the ioctl or the CS.
2. The KIQ: its own ring, the kernel's, and the hub's ack. Neither waits on a user job.
- The `id_mgr` mutex is held for the flushes. `amdgpu_vmid_grab` takes the same mutex, so a CS's VMID grab can wait for at most that loop (a few KIQ round trips). TODO(verify) the round-trip time on the box: read `bc5_vm_nohole_flushes` against time.

**Cost.** One KIQ write-and-wait per VMID the VM holds, per coalesced flush. At about 700 REPLACEs per second, at most 700 flushes per second, fewer when they coalesce, each a few microseconds of KIQ work plus the worker's poll (inference; to be measured).

**Test** `vmrepl --mode hazard`:
1. A on compute 0 polls X[0] == the marker while X maps the cover Z. In this mode Z is mapped READABLE + UC, so a CPU write into Z can end the test.
2. X is REPLACEd by D (D[0] = 0).
3. 20 ms later the CPU writes the marker into D[0]. No other job of the VM starts.
4. A done within 1 s = PASS. Otherwise the CPU writes the marker into Z[0], A ends through its old translation, and the result is HELD (rc 4). Not done 3 s later = STUCK (R55).

| `bc5_vm_nohole` | Expected | Why |
|---|---|---|
| 0 | HELD | the clear waits for A |
| 1 | HELD | if the hazard is real; PASS if the TLB re-walks by itself, in which case 0007 is not needed |
| 2 | PASS | the flush |

The test never ends on a kernel timeout: both CPU releases are UC writes that A polls.

**Build:** `kit/x443m.sh` (from x443k: `PATCH="0001 0006 0007"` into `~/bc5-work/exp0443/pin735-0007`, trim, vmrepl with the hazard mode, dry runs, check). It is a new module: its first boot is with the maintainer at the box.

### 33.16 Stall 1: opcode 0x64 in the root before the release that never landed

- **Source:** 0x64 is **LOAD_UCONFIG_REG_INDEX**. `tools/bc5-agc/regdb/extra-opcodes.tsv` takes it from AMD PAL `src/core/hw/gfxip/gfx9/chip/gfx9_plus_merged_pm4_it_opcodes.h` (`IT_LOAD_UCONFIG_REG_INDEX = 0x64`), already seen in the first title's DCBs (exp 0011). The kernel's `nvd.h` defines 0x60-0x63 and 0x68 on, not 0x64 (`nvd.h:509-519`). Mesa's `pkt3.json` (vendored, fe554882) has no field layout for it.
- **Source** (vendored Mesa `gfx10.json`, VGT_EVENT_TYPE): the root's EVENT_WRITEs are 0x2e **FLUSH_AND_INV_CB_META**, 0x2c **FLUSH_AND_INV_DB_META**, and 0x38 **PIXEL_PIPE_STAT_CONTROL** (index 1).
- **Inference** (by analogy with LOAD_SH_REG_INDEX; TODO(verify) against PAL's gfx10 packet typedefs, not in this repo):
  - the dwords `10223000 00000020 80000000 00000001` = address `0x20_1022_3000`; DATA_FORMAT (bit 31) 1 = (offset, value) pairs, register offset field 0; one pair.
  - So the CP reads one (offset, value) pair from guest memory at `0x2010223000` and writes that UCONFIG register.
- **Can the ME stand at it with ME_BUSY clear?**
  - **Inference: no.** A register load waiting for its memory read would show a TC read wait. `ME_WAITING_ON_TC_READ_DATA` is clear in `CP_STALLED_STAT1` (§33.14).
  - In PAL the LOAD_*_REG_INDEX packets are PFP packets. The CE/DE "active buffer" flags only say the ME holds both buffer flags.
- **The cheap next step for exp 0439:** read the 8 bytes at `0x2010223000` in the kept copy. The offset names the UCONFIG register the title writes right before the release. Check whether BC5 passes the packet through or filters it, and whether that page is mapped at the time (a cover, or a chunk not yet imported).

### 33.17 The second 0006 boot's crash (the top, 2026-11-26 20:43; record `exp0443/vmrepl0006b-20261126`): decode, a diagnostic for 0007, and a trace that survives

**What the top reports:** arm R, priv97 (VA_DEFER=4) ran 53 s and 1,336 flips without a watchdog record: 18 slot grows as one REPLACE, 0 plain UNMAPs. Then at 20:43:20.077 came a gfxhub page fault (vmid 7, pasid 33, thread game-main, address `0x000000aa4d740000`, `GCVM_L2_PROTECTION_FAULT_STATUS` `0x00701011`, 16 callbacks suppressed), and at 20:43:30 "ring gfx_0.0.0 timeout", reset failed, and gpu-watch's crash.

**Decode from the source** (`gc_10_1_0_sh_mask.h`; `gfxhub_v2_0.c`):
- **Fault status `0x00701011`:** MORE_FAULTS, PERMISSION_FAULTS 0x1, CID 8, VMID 7. WALKER_ERROR 0, MAPPING_ERROR 0, RW 0 (read), ATOMIC 0 (`:12153-12162`). CID 8 = "TCP" in `gfxhub_client_ids[]` (`gfxhub_v2_0.c:35-43`): a shader's vector memory read.
- **`GRBM_STATUS` `0xe5712028`:** ME0PIPE0_CMDFIFO_AVAIL 8, RSMU_RQ_PENDING, CB_CLEAN, GE_BUSY_NO_DMA, GE_BUSY, SX_BUSY, SPI_BUSY, SC_BUSY, DB_BUSY, CB_BUSY, CP_BUSY, GUI_ACTIVE. A draw is in the pipe and not finishing.
- **`CP_STAT` `0x94039600`:** ROQ_RING_BUSY, ROQ_INDIRECT1_BUSY, ROQ_STATE_BUSY, PFP_BUSY, MEQ_BUSY, **ME_BUSY**, CE_BUSY, ROQ_CE_RING_BUSY, CP_BUSY.
- **`CP_STALLED_STAT2` `0x00030002`:** PFP_TO_MEQ_NOT_RDY_TO_RCV, MEQ_TO_ME_NOT_RDY_TO_RCV, STQ_TO_ME_NOT_RDY_TO_RCV: back-pressure in front of a busy ME.
- **Header histories** (names from `tools/bc5-agc/regdb`, Mesa sid.h + PAL extras):
  - ME: `c0005200` (0x52, not in either table), `c0017900` SET_UCONFIG_REG, `c0027600` SET_SH_REG, `c0016300` LOAD_SH_REG_INDEX, `c0167600` SET_SH_REG (23 dwords), `c0005300` (0x53, not in either table), `c0017900` SET_UCONFIG_REG, `c0012700` DRAW_INDEX_2.
  - PFP: `c0039f00` LOAD_CONTEXT_REG_INDEX, `c0002f00` NUM_INSTANCES, `c0036300` LOAD_SH_REG_INDEX, `c0127600` SET_SH_REG, `c0002f00` NUM_INSTANCES, `c0042700` DRAW_INDEX_2, `c0036400` LOAD_UCONFIG_REG_INDEX, `c0002f00` NUM_INSTANCES.
  - A coherent draw stream.

**Inference:**
- **PERMISSION_FAULTS 0x1 with RW 0, no walker or mapping error:** the walk reached a PTE and the fault is on its permission bits. The field's bit meanings are not defined in any header here; TODO(verify). In AMD's usual order (bit 0 valid, 1 read, 2 write, 3 execute), 0x1 is "the PTE is not valid".
- **Not a PRT page:** on GFX10 a PRT PTE has VALID clear plus the PRT bit (`gmc_v10_0.c:510-516`, `AMDGPU_PTE_PRT` bit 51, `amdgpu_vm.h:73`), and a PRT read returns zeros without a fault: RADV's sparse residency rests on that.
- **So the TCP read hit a PTE with neither VALID nor PRT:** a cleared PTE, or a range never mapped.
- **The halt.** A fault without XNACK halts the wave (§24: FATAL_HALT with MEM_VIOL), so the draw never ends and the ring times out 10 s later. That fits GRBM_STATUS and CP_STAT.

**Does it speak against 0006's own code? Inference: no.**
- 0006 writes no invalid PTE on its own path. A covered piece is never cleared, and the covering update writes valid PTEs.
- If a hold were freed early, or a PTE of the old BO left behind, the PTE would still be *valid* and point at freed or old memory: silent corruption, no fault.
- The only 0006 path that writes invalid PTEs is `amdgpu_vm_bc5_covered_abort` → `vm->freed` → the stock clear, taken only on an error before the new PTEs are written. Such an error is printed ("Couldn't update BO_VA") and the top saw none.
- **What does write invalid, non-PRT PTEs under VA_DEFER=4:**
  - (a) a range BC5 has not mapped yet when the draw reads it (an import made after the job that needs it);
  - (b) the stock CS path for an invalidated userptr (§33.4 item 2: `amdgpu_vm_handle_moved` updates an invalidated userptr's PTEs with `clear = true` when the CS does not hold its reservation, `amdgpu_vm.c:1674-1689`): a CS that does not list that userptr clears its PTEs while other jobs read them;
  - (c) device-close teardown, not relevant here.
- **The top's reading** (a slot regrown under a job still fetching from it) would show as the CP reading the new BO's contents: valid PTEs, no TCP fault. The histories show a coherent draw stream. So a regrown slot is not what faulted, though it may have fed the CP another job's packets.
- **To tell (a) from (b):** whether `0xaa4d740000` was in exp 0439's mapping table at 20:43:20, and whether any MMU notifier fired for it. That is `amdgpu_mn_invalidate`/`mmu_notifier` events, or munmap/mprotect/madvise of that guest range by the emulator, and THP collapse (`khugepaged`).

**Diagnostic for 0007 (design note only): report a REPLACE over a range an in-flight IB lies in.**
- **What the kernel knows:** each `amdgpu_job` keeps its `vm` and `ibs[i].gpu_addr`/`length_dw` (`amdgpu_job.h:69-105`, `amdgpu_ring.h:102-103`). Jobs on the hardware are on each scheduler's `pending_list` under `job_list_lock`.
- **The check:** for an armed REPLACE of `[saddr, eaddr]`, walk every ring's `pending_list` and test each job of this VM for an overlap of `[gpu_addr, gpu_addr + 4 * length_dw)`. On a hit, count it (a read-only parameter `bc5_vm_nohole_ib_hits`) and print one rate-limited line with the ring, job seq, IB address and the REPLACE range.
- **Cost:** about 12 rings × a few pending jobs × 1-4 IBs per REPLACE, under a spinlock: microseconds. Off unless a second switch value asks for it (`bc5_vm_nohole_check=1`).
- **Limits:**
  - only IB1 addresses, so the dcb pieces BC5 chains inside its slot (IB2 / CP_IB1 into the slot) are covered only where they lie inside the job's IB1 range;
  - jobs still queued in a context's entity (not yet run) are not on `pending_list`, and walking those needs the entity's spsc queue, which has no safe iterator;
  - a hit does not prove a fetch: the job may be past that part.
- **A refusing mode** (`-EBUSY`) is possible with the same check, but a refused REPLACE would leave BC5 without its mapping. As a diagnostic, report only.

**A trace that survives the crash.**
- **(1) Cheapest, no boot change:** `kit/tstream443.py` (root) streams `trace_pipe` to `OUTDIR/trace-NNN.txt`.
  - 256 MiB per file, the newest 4 kept, fdatasync at most every 0.5 s. A crash loses at most about 0.5 s.
  - **Cost:** the kernel formats each event as text for the pipe (the same work as a final `cat trace`, spread over the run), plus one Python reader. A few percent of one core at about 15,000 events/s (inference), and a few MB/s of NVMe writes.
  - It consumes the ring buffer, so it replaces the end-of-run `cat trace`.
- **(2) Better, needs a kernel argument:** ftrace's persistent ring buffer, `reserve_mem=64M:2M:trace trace_instance=boot_map@trace`, in kernels since 6.12. TODO(verify) that 7.3.5-ogc2's config has it: `CONFIG_RING_BUFFER` and the `reserve_mem` early param.
  - The instance's buffer survives a warm reboot and is read under `/sys/kernel/tracing/instances/boot_map` on the next boot.
  - **Cost:** 64 MiB of RAM reserved, no streaming overhead. But it is a `rpm-ostree kargs` change and a reboot: the maintainer's decision.
  - It survives gpu-watch's SysRq crash only if the firmware does not clear RAM on that reboot (inference; test it once).

### 33.18 0007 at process exit: what bounds `cancel_work_sync`, the counter checks, the exit run, sheet RUNSHEET-0007

**Order in `amdgpu_vm_fini`** (`amdgpu_vm.c:2992-`, 0006 + 0007 applied):
1. reserve the root PD;
2. wait for `vm->last_unlocked`;
3. **wait for `vm->last_tlb_flush`** (stock);
4. 0006's covered guard;
5. **0007's `cancel_work_sync(&vm->bc5_flush_work)`**;
6. the freed mappings;
7. the root freed;
8. `amdgpu_vm_fini_entities` (the entity teardown) last.

**What bounds the wait:**
- **The work's own fence is already signalled by the time step 5 runs.** The pending flush fence comes from a covering update made with `flush_tlb` forced. Its commit sets `params.needs_flush`, and `amdgpu_vm_tlb_flush` makes that update's fence `vm->last_tlb_flush` (`amdgpu_vm.c:1081-1100`).
  - Every later armed update replaces both the same way, and page-table jobs complete in order in `vm->delayed` (33.1).
  - So the stock wait of step 3 has already waited for every fence the work can hold, and the work's `dma_fence_wait` returns at once.
  - `cancel_work_sync` then waits at most for one pass of KIQ flushes over the VM's VMIDs: microseconds each (inference).
- **The bound of step 3 itself is stock's.** It is how long the newest flushing page-table job takes.
  - Before `amdgpu_vm_fini`, the file's flush (`amdgpu_flush`, `amdgpu_drv.c:3068`) has called `amdgpu_vm_wait_idle` → `drm_sched_entity_flush` on both entities, with `MAX_WAIT_SCHED_ENTITY_Q_EMPTY`, killing them for an exiting process (`scheduler/sched_entity.c:351-377`).
  - A covering update has no user dependency, so only a stock clear queued before it (a plain UNMAP's) could make step 3 long. That is the same on 0001.
- **No lock order against fini:** the work takes no reservation. Fini holds the root PD's reservation across steps 2-7, and the work never asks for it. The work takes `bc5_flush_lock` (spin), the fence wait, `id_mgr->lock` (mutex) and the KIQ ring lock. Fini holds none of these at step 5.

**`vmrepl --mode exit`:** no job. It maps the cover, REPLACEs it with D (at 2 that queues the flush), then `_exit`s at once, so the file's close runs `amdgpu_vm_fini` with the flush possibly still pending. On the sheet it runs 3 times with `/usr/bin/time`: each must end in well under 1 s, and holds must read 0 two seconds later.

**The counter checks the top asked for** (`kit/RUNSHEET-0007.txt`):
- `bc5_vm_nohole_holds` must be back at 0 within 2 s after every vmrepl run and after the title's exit.
- `bc5_vm_nohole_flushes` must stay at 0 at parameter 0 and 1, and rise at 2.

**The hazard mode's verdict at 1 decides the title run:**
- HELD at 1 and PASS at 2: 0007 is needed, and the title runs at 2.
- PASS at 1: the TLB re-walked by itself. Say so, and the title stays at 1.

The trace streams through `tstream443.py`, and pt443 reads it afterwards.

### 33.19 Third boot's records: tstream443's proof, the persistent ring buffer command, and what fires the notifier for BC5's userptrs

**tstream443.py** (`kit/`, 85 lines, run as root by the top):
- **What it opens and writes** (header):
  - it reads only `trace_pipe` and, once, `options/overwrite`;
  - it writes only `OUTDIR/trace-NNN.txt` (new, mode 600) and deletes its own oldest files beyond `--keep`;
  - it enables nothing.
- **If the disk stalls:** ftrace's ring buffer is in overwrite mode by default (`options/overwrite` = 1, which the script prints at start). The writer side, the traced code, never waits for a reader, and when the reader falls behind the oldest events are overwritten. Source: the kernel's ftrace documentation, `Documentation/trace/ftrace.rst`, "overwrite"; not in this repo's sparse clone, so TODO(verify) by the printed value. `trace_pipe` then carries "LOST n EVENTS" lines, which the script counts.
- So a stalled disk loses events, and it never slows the title. The Python reader itself may block in `write`/`fdatasync`. That is its own thread of time only.

**Stock proof, before the boot** (the top runs it, with exp 0439's stock proof of priv98 running):
```
sudo sh ~/bc5-work/exp0443/kit/top-trace.sh on
sudo python3 ~/bc5-work/exp0443/kit/tstream443.py $F/tproof 2> $F/tproof.err & TS=$!
#   ... priv98's stock proof runs; about half-way through:
date +%T.%N > $F/tproof.kill; sudo kill -9 $TS
sudo sh ~/bc5-work/exp0443/kit/top-trace.sh off
tail -1 $F/tproof/trace-*.txt | awk '{print $4}'      # the last event's time (trace clock: seconds since boot)
cat /proc/uptime                                        # read right after, to map the kill's wall time to the trace clock
```
- **Expect:** the last event within about 0.1 s of the kill, as trace-clock time. The reader sleeps 50 ms when the pipe is empty and writes each chunk at once.
- **What this does not prove:** a kill -9 loses nothing already written. Data is in the page cache, so this shows the reader's lag, not crash safety.
- **The crash bound** is the fdatasync interval, `--sync 0.5`: at most 0.5 s of data is not on the NVMe when the box dies. Only a real crash shows it.
- `tproof.err` must show `options/overwrite = 1`. Its last line ("stopped ...") is missing after a kill -9.

**The persistent ring buffer** (the maintainer's decision; not staged, not run):
- **Arm:** `sudo rpm-ostree kargs --append-if-missing=reserve_mem=64M:2M:trace --append-if-missing=trace_instance=boot_map@trace`, then a reboot.
- **Undo:** `sudo rpm-ostree kargs --delete-if-present=reserve_mem=64M:2M:trace --delete-if-present=trace_instance=boot_map@trace`, then a reboot.
- **Use:** the instance is `/sys/kernel/tracing/instances/boot_map`.
  - Its events are enabled under its own `events/` (`top-trace.sh` with `T=/sys/kernel/tracing/instances/boot_map`).
  - After a crash and reboot, the previous boot's buffer is read from `instances/boot_map/trace` before tracing is turned on again.
- **Cost:** 64 MiB of RAM reserved at boot; no run-time cost beyond ordinary tracing.
- **TODO(verify) on the box before arming:** `reserve_mem` and `trace_instance=` with `@` exist in 7.3.5-ogc2: `grep -c reserve_mem /proc/kallsyms` and the kernel config's `CONFIG_TRACING`. The firmware must also keep RAM across the gpu-watch SysRq reboot; test it once with a dummy event.

**What fires the MMU notifier for BC5's userptrs:**
- **Source:** BC5 creates every userptr with `AMDGPU_GEM_USERPTR_ANONONLY` (`direct.cpp:812-818`), so the memory is anonymous. exp 0439 names whether it is mlocked.
- **The registration** is an `mmu_interval_notifier` on the range (`amdgpu_hmm.c:64-90`). Its `invalidate` runs for every `mmu_notifier_invalidate_range_start` over that range.
- **From the mainline mm code** (`mm/rmap.c`, `mm/mprotect.c`, `mm/madvise.c`, `mm/khugepaged.c`, `mm/migrate.c`, `mm/huge_memory.c`, `mm/ksm.c`, `kernel/fork.c`; not in this sparse clone, so TODO(verify) against 7.3), the callers for anonymous memory are:
  1. munmap and mremap;
  2. mprotect (any protection change);
  3. madvise (DONTNEED, FREE, PAGEOUT, COLD);
  4. swap-out under reclaim (`try_to_unmap`), which does not apply to mlocked pages;
  5. **page migration**: compaction, including mlocked pages when `vm.compact_unevictable_allowed` = 1 (as on the box), and NUMA balancing (one node here, so none);
  6. THP collapse by khugepaged and THP split;
  7. KSM merging;
  8. fork, by write-protecting the parent's anonymous pages for copy-on-write.
- **For BC5 the likely ones are 4 and 5.** The first swap of the run came at 60 s with 2.3 GiB available, plus compaction. If the guest memory is mlocked, 5 (compaction) is the only reclaim-side one.
- **Each firing has three effects:**
  - the notifier waits on the CPU for the BO's fences (`amdgpu_hmm.c:80`);
  - the next CS that lists the BO re-validates it: TT→SYSTEM→TT `amdgpu_bo_move`, `amdgpu_cs.c:975-985`;
  - a CS that does not list it clears its PTEs (`amdgpu_vm.c:1674-1689`), which is candidate (b) of §33.17.
- **Tracepoints on this kernel:**
  - There is no tracepoint in `amdgpu_hmm.c`. The amdgpu tracepoints are listed in `amdgpu_trace.h:40-712`, and none is in the notifier. Mainline has no `mmu_notifier` or `hmm` tracepoint (inference: none known).
  - **Shown instead by its causes:** `vmscan:mm_vmscan_write_folio` (or `mm_vmscan_writepage` on older names) for swap-out, `migrate:mm_migrate_pages`, `compaction:mm_compaction_migratepages`, `huge_memory:mm_collapse_huge_page`.
  - **Shown by its effects:** `amdgpu:amdgpu_bo_move` (the re-validation pair on a CS thread) and `amdgpu:amdgpu_vm_update_ptes` (`amdgpu_trace.h:324-366`: start, end, flags, nptes, pid). Filtered to PTE writes without `AMDGPU_PTE_VALID` (bit 0), these are the clears, including candidate (b), and the PRT entries.
  - Each of these events shows only if it exists under `/sys/kernel/tracing/events`; `top-trace.sh` prints "no event …" otherwise.
- **The proposed diff** to `kit/top-trace.sh`: `kit/top-trace-ev.diff`, against the box's copy `db052f4e`. It adds those events to `EV` and the filter `!(flags & 1)` on `amdgpu_vm_update_ptes`, and clears the filter in `off`.
  - The filter syntax (`&` on a numeric field, `!` on a group) is ftrace's event-filter syntax; TODO(verify). If refused, the script prints "filter refused" and the event runs unfiltered.

### 33.20 The 0007 build (x443m2, 2026-11-26 21:24-21:29, the top's slot)

- **First try** (x443m, 21:18-21:23): the module built (`cbaa8d06`), but build-pin's parameter check said BAD. It took the new parameters only from `+module_param_named(` lines, and 0007's two counters are `module_param_cb`. `kit/build-pin.sh` now reads both forms; its md5 on main was `994b1dbe` before. The failed directory is kept as `pin735-0007-fail1`.
- **Rebuild:** `~/bc5-work/exp0443/pin735-0007`, **PIN `cbaa8d063af6391fd690e8e1f898d3e0`** (the same md5: the build is reproducible). ALL CHECKS PASSED: parameters = installed + `compute_pin`, `bc5_vm_nohole`, `bc5_vm_nohole_holds`, `bc5_vm_nohole_flushes`. Trimmed to 92 MB; loader v3.4 `635b6cd9`.
- **vmrepl** `730a89a6` (source `84e751e3`): dry runs of cover, pair, hazard and exit, all rc 0.
- **`pin-once.sh check` as the user:** rc 2, no refusal. `grub.cfg` and `grubenv` are unread without root.
- **`RUNSHEET-0007.txt`:** VR = `~/bc5-work/exp0443/x443m2-20261126/vmrepl`.

### 33.21 The 0007 boot (the top, 2026-11-26 21:37:42; record `exp0443/vmrepl0007-20261126`): the hazard is real, 0007 fixes it, and arm V's fault is a REPLACE by a BO that was not resident

**The sheet passed in full:**

| `bc5_vm_nohole` | cover | hazard | other |
|---|---|---|---|
| 0 | HELD | HELD | |
| 1 | PASS, flushes 0 | **HELD**: the stale-TLB hazard is real on this chip | |
| 2 | PASS (flushes 1) | **PASS** (flushes 2) | exit ×3 in 0.004 s each, holds 0; pair HELD |

- Holds read 0 two seconds after every run.
- **Title, arm R, priv98:**
  - at 1: 0 stalls, 2,611 flips at 171 s, holds peak 97;
  - at 2: 0 stalls, 2,522 flips at 171 s, holds peak 240;
  - holds 0 after each run, 0 LOST events in both traces.
- **The flush rate at 2** (`counters.txt`): from 2 to 29,510 over the run, about 160 per second on average, at most 3,740 in one second.
- **Arm V (mode 4) at 2** faulted 7 s into its run: 21:47:36.928, vmid 6, `0x9000020000`, status `0x00601011` (TCP read, PERMISSION_FAULTS 1).

**The top's hypothesis (a page-table split under a huge PDE), from the source:**
- **Real in principle under 0006:**
  - If the old mapping was written as PDE-as-PTE (a fragment of at least the PDE level), a smaller update descends below it. `amdgpu_vm_ptes_update` calls `amdgpu_vm_pt_alloc` (`amdgpu_vm_pt.c:496-527`, called at `:813`), which creates a page table and clears it with `amdgpu_vm_pt_clear` (`:361-428`). For a PTB that is value 0 with `EXECUTABLE | init_pte_flags`: no VALID.
  - Only the replaced range is then written. The old mapping's head and tail go to its `bo_va`'s `invalids` (`amdgpu_vm.c:2086-2105`, `:2128-2156`) and are rewritten only at that BO's next `amdgpu_vm_bo_update`: a CS listing it (`amdgpu_cs.c:1186`) or `handle_moved`.
  - The PDE switch follows in the same ioctl (`update_pdes`). Under 0006, a job in flight would then read the tail through invalid entries.
- **But it is not what happened here.** The range `0x9000000-0x90001ff` (pages) was mapped as sixteen 128-KiB pieces at 590.996694-590.996828 by bc5-chainwd (bo `32a835d5`), with FRAG 5 (128 KiB), i.e. at PTE level: no huge PDE to split.

**What trace3 shows:**
- The `!(flags & 1)` filter on `amdgpu_vm_update_ptes` caught the first MAP at 590.996 and every REPLACE piece at 594.502 (bo `ee3c92b3`, offsets 0x200000-0x3e0000).
- All of them carry flags `0x30000000002f0`: MTYPE 3 (UC) at bit 48, FRAG 5, WRITEABLE, READABLE, EXECUTABLE, with **VALID, SYSTEM and SNOOPED clear** (`amdgpu_vm.h:57-70`, `:114`).
- `amdgpu_ttm_tt_pde_flags` sets VALID only when the BO's resource is not `TTM_PL_SYSTEM`, and SYSTEM/SNOOPED only for TT (`amdgpu_ttm.c:1440-1462`).
- **So both BOs were not resident when BC5 mapped them:** no resource, or SYSTEM, i.e. a userptr not validated. The REPLACE wrote invalid PTEs over the cover's valid ones.

**Why stock survives this and 0006 does not:**
- On stock a MAP of a non-resident BO also writes invalid PTEs, but two things make it safe:
  - it comes after a clear that waited for every job in flight;
  - every later job that lists the BO validates it in its CS (SYSTEM→TT, `amdgpu_cs.c:975-985`) and rewrites valid PTEs before it runs.
- Under 0006 the cover's valid PTEs become invalid under jobs already running. At 1 the stale TLB hides it until a TLB miss; at 2 the immediate flush exposes it at once.
- That fits: R clean at 1 and 2, V (more REPLACEs, mode 4) faulting at 2 within 7 s.

**What phase 1 must do** (patch 0008; design):
1. **Arm the covered path only when the new PTEs will be valid.** That means a PRT REPLACE (no BO), or a BO whose `tbo.resource` exists with a type other than `TTM_PL_SYSTEM`, i.e. `amdgpu_ttm_tt_pde_flags()` gives VALID.
   - Otherwise this REPLACE takes the stock path (the clear, with its wait), counted in a read-only `bc5_vm_nohole_unresident`.
   - Better, but more code: keep the old PTEs and holds until the BO's first valid update (a list of holds on the new `bo_va`, released by the `bo_update` that writes VALID PTEs, with that update's fence).
2. **The split case:** take the covered path only when no head or tail of an old mapping is cut off (`before`/`after` not created), or else rewrite those remainders in the same ioctl before `update_pdes`. That needs the old BO reserved (`dma_resv_trylock`, stock path on failure).
   - The simple rule (any remainder → stock path) costs only the partial covers, which BC5's REPLACEs do not make: its pieces are whole mappings.
- **BC5 side** (exp 0439): find why `32a835d5` and `ee3c92b3` were not resident at their VA op. Candidates: created without `AMDGPU_GEM_USERPTR_VALIDATE`, or evicted or invalidated between creation and mapping. Validate before the REPLACE.

**vmrepl modes for 0008** (design; **never to be run on 0007**: on 0007 both produce a GPU page fault under a polling CP, i.e. a ring timeout and R55):
- `--mode unres`: the data userptr is created with ANONONLY|REGISTER but without VALIDATE, then REPLACEs the cover under A's poll. 0008: HELD (stock path, counted). 0007: fault.
- `--mode split`: Z is a 2-MiB VRAM BO with `AMDGPU_GEM_CREATE_VRAM_CONTIGUOUS`, so its mapping can be a huge PDE. The first 128 KiB is REPLACEd while A polls inside the second 128 KiB. 0008: HELD (stock path, a remainder exists). 0007: fault, if the PDE was huge.

**pt443 over trace and trace2:** not run yet. Reading 157 + 187 MB on the box would load its CPU and disk during exp 0447's measurement, and copying them would load its network. It runs when the window ends.

**The second boot's fault** (`0xaa4d740000`, 0006 at 1, arm R) fits the same class: a REPLACE by a non-resident BO over a valid cover, read by a running job after a TLB miss. If exp 0439's tables show the address was never mapped at 20:43:20, it is the other class (an import made after the draw). That boot had no trace, so only exp 0439's own records can tell.

### 33.22 Every merge REPLACE writes PTEs without VALID, in R as in V: the new BO is not resident yet; 0008 = keep the old PTEs until the first valid update

**The trace's flags, as recorded.** `amdgpu_vm_update_ptes` carries `upd_flags = flags | AMDGPU_PTE_FRAG(frag)` (`amdgpu_vm_pt.c:884-897`), taken before `amdgpu_vm_pte_update_flags` adds anything. So bit 0 is the VALID bit `amdgpu_vm_bo_update` computed. The top's helper keeps only events with `!(flags & 1)`.
- **trace3 (V):** 1,637 such events, including every piece of the merge at 594.502273-594.502715 (trace clock; exp 0439's 594.3937 is its monotonic clock). Flags `0x30000000002f0`: VALID, SYSTEM and SNOOPED clear. The top's grep looked at 594.385-594.400 of the trace clock, before the merge.
- **trace (R at 1) and trace2 (R at 2):** 62,622 and 63,277 such events. R's identical merge at 353.852684-353.852798 (trace2) also has flags `0x30000000004f0`, i.e. without VALID.
- **So in R too every merge REPLACE wrote non-valid PTEs over valid ones.** R just did not fault: no job read those pages through a re-walked TLB inside the window.
- `amdgpu_ttm_tt_pde_flags` sets VALID only for a resource that is not `TTM_PL_SYSTEM`, and SYSTEM/SNOOPED only for TT (`amdgpu_ttm.c:1440-1462`). So the new BO had no resource, or was in SYSTEM, at the REPLACE.
- That matches exp 0439's earlier `amdgpu_bo_move from=-1 to=0` at each such BO's creation: created into `TTM_PL_SYSTEM` (0). The first CS that lists it moves it to TT (1) and rewrites its PTEs (`amdgpu_cs.c:975-985` for userptrs; validation in the CS for others).

**Answers to the top's three questions:**
1. **Is any PTE of the range not valid in the covered path? Yes, and it is the update itself.** Nothing in the update mechanics or the page tables clears entries first for these pieces: they are written at PTE level, FRAG 5/9, into existing page tables. The PTEs are written non-valid because the new BO is not resident at the ioctl. Under 0006 that window opens under jobs in flight. It closes at the first CS that lists the BO: it validates the BO, `amdgpu_vm_bo_invalidate` marks the `bo_va` moved, and the CS rewrites it with VALID.
2. **REPLACE over nothing versus MAP: no difference in tracked state.** `amdgpu_vm_bo_replace_map` with an empty range removes nothing, so `bc5_covered` stays empty, `bc5_needs_flush` is not set, and no hold is made. It inserts the mapping exactly as `amdgpu_vm_bo_map` does (`amdgpu_vm.c:1941-1977` against `:1882-`), and the update path is the same `amdgpu_gem_va_update_vm` → `amdgpu_vm_bo_update`. V and R differ in timing, not in kernel state.
3. **`0x00601011`:** MORE_FAULTS, PERMISSION_FAULTS 0x1, CID 8 (TCP), VMID 6, RW 0 (`gc_10_1_0_sh_mask.h:12153-12162`, `gfxhub_v2_0.c:35-43`). The bit meanings of PERMISSION_FAULTS are in no header here. Inference: bit 0 = not valid (§33.17). That is consistent with the non-valid PTEs the trace shows for that range.

**Why stock never shows it:** the clear before the MAP waited for every job in flight, and the jobs after it list the BO, so their CS validates it before they run.

**Patch 0008 (design; replaces the guard of 33.21):** keep the old PTEs until the new mapping's first valid update.
- In `amdgpu_vm_bo_update`, when a `bo_va` has covered holds pending and the update would write PTEs without VALID (the BO not resident), skip the PTE write for that `bo_va`'s invalids.
  - The mappings stay on `invalids`, and the old valid PTEs and the old BOs stay as they are.
  - The holds move to a list on the new `bo_va` instead of being released with this update's fence.
- **The first `amdgpu_vm_bo_update` of that `bo_va` that writes VALID PTEs** (the CS's re-validation path, which syncs the job to it) releases those holds with a fence = that update + the root PD's fences at that moment, as in 0006. `bc5_needs_flush` stays set until then, so that update flushes (and 0007 flushes at 2).
- **If the BO is freed before any valid update** (GEM close → `amdgpu_vm_bo_del`), its mappings go to `vm->freed` (the stock clear, with its wait), and the holds are released with that clear's fence.
- **Cost:** none on the GPU. Covered `bo_va`s keep a small list. The skip is one `flags & AMDGPU_PTE_VALID` test.
- A guard that sends such REPLACEs to the stock path would bring back the stall, because every merge here has a non-resident BO.

**BC5 side, cheaper and possibly enough:** make the new BO resident before the REPLACE.
- For a userptr that means `AMDGPU_GEM_USERPTR_VALIDATE` at creation. The `from=-1 to=0` move says these BOs were not validated: `direct.cpp`'s `map_userptr` passes VALIDATE, so the merge and chunk paths of priv98 should be checked.
- For an imported dma-buf there is no validating ioctl short of a CS that lists it.
- The coalescer of exp 0439 narrows the window to one REPLACE, but it does not close it.

### 33.23 Patch 0008 (written, not built): the covered path only with VALID new PTEs, an imported BO validated inside the ioctl, no cut mappings

**exp 0439's fact** (relayed by the top): tonight's merged BOs are dma-buf imports, a udmabuf over a range of the guest's memfd (`Device::import_memfd`); only the anonymous rest of the guest memory uses userptrs. A merged BO is a new udmabuf over the same memfd pages, so the old and the new translation reach the same data, and only an invalid entry can hurt.

**Source:**
- An import is created in the CPU domain: `amdgpu_dma_buf_create_obj` → `amdgpu_gem_object_create(..., AMDGPU_GEM_DOMAIN_CPU, ..., ttm_bo_type_sg, resv=dma_buf->resv)`, with allowed and preferred domains GTT (`amdgpu_dma_buf.c:476-485`). It is attached with `dma_buf_dynamic_attach` (`:614`).
- **So every cover→data REPLACE of tonight's runs wrote its PTEs without VALID first.** That is the ~63,000 filtered events per run of §33.22.
- It gets its GTT resource at its first validation in a CS. `amdgpu_cs_bo_validate` (`amdgpu_cs.c:828-875`): GTT placement and `ttm_bo_validate` with `no_wait_gpu = false`.
- The binding maps the attachment: `amdgpu_ttm_backend_bind` → `dma_buf_map_attachment` for `TTM_TT_FLAG_EXTERNAL` (`amdgpu_ttm.c:952-962`), under the BO's reservation, which is the dma-buf's.

**0008** (`backend/kernel-patches/0008-amdgpu-vm-nohole-valid-only.patch`, on 0007; 4 files, +72), md5 `189e5f27`. The ioctl's REPLACE arms the covered path only if `amdgpu_vm_bc5_ready_for_cover(abo)` (`abo` is reserved there, and NULL for a PRT REPLACE):
- (a) **no BO** (PRT) → yes;
- (b) **resource not `TTM_PL_SYSTEM`** → yes;
- (c) **a dma-buf import** (`drm_gem_is_imported`, `ttm_bo_type_sg`, not pinned, GTT allowed): GTT placement and `ttm_bo_validate` with `{interruptible, no_wait_gpu = true, resv = its own}`, as the CS does but **without waiting for the GPU** → yes if that succeeds with a non-SYSTEM resource (`bc5_vm_nohole_validated` +1);
- (d) **anything else**, e.g. a userptr not validated → no: the stock path (`bc5_vm_nohole_unresident` +1).
- **Plus:** `__amdgpu_vm_bo_clear_mappings` drops the covered path for the whole REPLACE when it cuts an old mapping (`tmp->start < saddr || tmp->last > eaddr`), counted in `bc5_vm_nohole_remainder`. That is the page-table split hazard of §33.21; it costs nothing for BC5's whole-piece REPLACEs.

**Is (c) sound?**
- **Locks:** the BO's reservation (held: the ioctl's `drm_exec` locked `gobj`). That is also the dma-buf's resv, which `dma_buf_map_attachment` asserts. TTM takes its LRU spinlock and the GTT manager's lock inside `ttm_bo_validate`.
  - No `mmap_lock`, so no inversion with the fault path. That is why a userptr, whose pages the CS takes under `mmap_lock` before any reservation (`amdgpu_cs.c:921-938`), is **not** validated here.
- **Waits:** with `no_wait_gpu`, TTM returns an error instead of waiting for a fence. That covers both an eviction that would be needed to make room in GTT and a busy BO of its own; the REPLACE then takes the stock path.
  - **SYSTEM→TT of an import** is `amdgpu_ttm_backend_bind` plus `ttm_bo_move_null` (`amdgpu_ttm.c:551-556`), with no copy and no fence.
  - **A udmabuf has no move fence of its own:** its pages are the memfd's, pinned when the udmabuf is created (inference from the udmabuf driver; `drivers/dma-buf/udmabuf.c` is not in this sparse clone, TODO(verify)). The only fences on that resv are those of jobs that used the BO, and a new BO has none.
  - **So (c) cannot wait on a job in flight.**
- **Cost per REPLACE** (inference; to be measured):
  - one `ttm_bo_validate` to GTT: a GTT-manager accounting step, with no GART range for a VM-only BO;
  - the attachment mapping: for an exporter without dynamic support, the dma-buf core maps it at attach time and caches the table (inference; `dma-buf.c` not in the clone, TODO(verify)), otherwise one `map_dma_buf` of udmabuf;
  - `drm_prime_sg_to_dma_addr_array` over the pages: O(pages), e.g. 15,000 for a 60-MB merge, tens of microseconds;
  - `amdgpu_bo_move_notify` → `amdgpu_vm_bo_invalidate`, which marks the `bo_va` moved, so the update that follows writes VALID PTEs with a TLB flush.
  - The first CS that lists the BO would have paid the same at once; it now finds the BO resident and moves nothing.
- **What it changes for user space:** the import is resident in GTT from its REPLACE on instead of from its first CS. It counts against GTT a little earlier, with the same total.

**Not chosen, the longer form** (a design note): keep the old PTEs and holds until the new BO's first VALID update.
- In `amdgpu_vm_bo_update`, skip the PTE write of a covered `bo_va` whose PTEs would lack VALID. The mappings stay on `invalids`, and the holds move onto that `bo_va`.
- The first `bo_update` writing VALID releases the holds with its fence plus the root's fences, and `bc5_needs_flush` stays set until then.
- A free before that sends the mappings to `vm->freed` (the stock clear) and releases the holds with that clear's fence.
- **It would need:** a holds list on `struct amdgpu_bo_va`; the skip in `bo_update` (one VALID test); the release in `bo_update` and in `amdgpu_vm_bo_del`; and care that `handle_moved`'s `clear = true` path (a BO in use elsewhere) also skips rather than clears.
- It covers userptrs too, but it is longer, and (c) already covers tonight's imports.

**The 33 holds standing at the V fault are expected.** A hold lives until the in-flight jobs at its REPLACE end. After the fault the faulting job's wave halted, the gfx reset succeeded, but comp_1.2.0's reset failed. The holds whose `keep` includes a job on that ring never signal. They are released at the box's crash and reboot, not leaked.

**REPLACE over nothing versus MAP (the top's question 2), in one line:** no difference in tracked state: nothing is covered, so no hold and no `bc5_needs_flush`; it inserts the mapping as `amdgpu_vm_bo_map` does and takes the same update path.

**vmrepl's new modes** (`kit/vmrepl.c` md5 `7f752263`, not built): `--mode unres`, `--mode import`, `--mode split`.
- **They refuse to run unless the module has `bc5_vm_nohole_unresident`** (0008), and the usage text says why: on 0006/0007 they fault the GPU under a polling CP.
- **unres:** as hazard, D a userptr made with `DRM_AMDGPU_GEM_USERPTR` without VALIDATE. 0008: stock path, `unresident` +1, HELD at 1 and 2.
- **import:** D a udmabuf over a sealed memfd, imported through `amdgpu_bo_import(dma_buf_fd)`, i.e. BC5's import form. 0008: validated in the ioctl, `validated` +1; HELD at 1 (the stale TLB), PASS at 2.
- **split:** Z a 2-MiB `VRAM_CONTIGUOUS` BO (its PTEs may be one PDE-as-PTE). A polls Z's second 128 KiB, the first 128 KiB is REPLACEd by a 128-KiB userptr, and the CPU then writes the marker into Z's second 128 KiB. 0008: stock path, `remainder` +1, PASS at 0, 1 and 2.
- Each prints the three counters after its run.

### 33.24 Patch 0008 as written (the top's GO): `bc5_vm_nohole=3` keeps the old PTEs while the new BO is not resident

**Choice, in two lines.** I chose the deferral (old PTEs and holds kept until the new BO's first VALID update) over validating the import inside the VA ioctl (33.23's (c)):
1. It needs no TTM validation in ioctl context, no GPU-wait policy, and no import-versus-userptr split. It covers userptrs too, and it leaves 1 and 2 exactly as booted.
2. Its cost is in the other direction: an old BO stays held as long as no job lists the new one.

33.23's version of 0008 (`…-valid-only.patch`, `189e5f27`) is withdrawn and removed from the tree.

**Patch** `backend/kernel-patches/0008-amdgpu-vm-nohole-defer.patch` (on 0007; 5 files, +123/-18), md5 `a560792d`.
- **The parameter:** `bc5_vm_nohole=3` = 2 plus the deferral. 0, 1 and 2 behave as before. For them the new code adds one `bc5_hold = NULL` store per inserted mapping, an empty-list test in `bo_update`, and the refactor of `covered_done` into `amdgpu_vm_bc5_release`, which runs the same steps.
- **The ioctl:** `mode == 3` arms `vm->bc5_defer_armed` with the REPLACE (cleared at the ioctl's end), along with 0006's arm and 0007's flush arm.
- **`amdgpu_vm_bo_update`:** if not `clear`, the BO exists, the computed `flags` lack `AMDGPU_PTE_VALID`, and either this ioctl's REPLACE covered pieces in defer mode or this `bo_va` already holds pending pieces, it **skips** (`bc5_skipped`, `bc5_vm_nohole_skipped` +1) before writing anything.
  - The new mapping stays on `invalids`. `bc5_needs_flush` stays set, so the later write flushes.
- **`amdgpu_vm_bc5_covered_done`** (after that update): if it skipped, the covered pieces move to `bo_va->bc5_pending` (`bc5_vm_nohole_pending` += n) with their holds unarmed. The old PTEs stay valid and the old BOs referenced.
- **The release:** the first `amdgpu_vm_bo_update` of that `bo_va` that is not skipped releases `bc5_pending` with that update's fence plus the root PD's fences (as 0006), counted in `released`. That is a VALID write after a CS validated the BO, or a `clear`, which waits for the VM's jobs itself. It **queues 0007's flush worker from that update** when the REPLACE was made at 2 or 3.
- **A new BO freed before any such update** (`amdgpu_vm_bo_del`): the pending pieces go to `vm->freed`, i.e. the stock clear with its wait for the VM's jobs. `amdgpu_vm_clear_freed` releases each hold with that clear's fence. `amdgpu_vm_fini` releases any left at once, since the VM is gone.
- **Counters** (read-only): `bc5_vm_nohole_pending`, `bc5_vm_nohole_skipped`, `bc5_vm_nohole_released`.

**What it costs the other way:**
- **How long an old BO can stay held:** until the first CS that lists the new BO (it validates it, the move marks the `bo_va` moved, and that CS's `bo_update` writes VALID), or a `handle_moved` update after it is validated elsewhere, or the new BO's free, or the VM's end.
- **If no job ever lists the new BO,** the old BO and its pages stay held for the new BO's lifetime. For a merge that is the old chunk BOs, up to the merged size. For BC5 the window is short, because the job that needed the data is submitted right after its REPLACE (exp 0439: about 0.9 ms).
- **What a standing poller sees, and when:** the old page (the cover's zeros, or the old chunk), until that first VALID update has landed and the TLB is flushed. At 3 the flush comes from 0007's worker, queued by that update and run after its fence. Without it the flush waits for a later job's VMID flush, i.e. 1's hazard.
- **The label case:** the writer's own CS lists the new BO, so its CS writes VALID and the writer job waits for that update. The flush worker runs after the same fence. A poller on another ring may keep the old translation for that worker's latency (a KIQ round trip) after the writer has written, and then sees the label. That is a delay, not a loss.
- **The merge case:** the old and the new import cover the same memfd pages, so the poller sees the same data either way.

**Not in this 0008:** the remainder rule (a REPLACE that cuts an old mapping, 33.21's split hazard). BC5's REPLACEs cut none, which pt443 can show. If wanted, it would be a value 4 that sends such REPLACEs to the stock path. vmrepl's `split` runs at 0 only, as the stock control.

**vmrepl** (`kit/vmrepl.c` md5 `79969550`):
- `unres` and `import` refuse unless the module has `bc5_vm_nohole_pending` **and** the parameter reads 0 or 3. `split` refuses unless it reads 0. At 1 and 2 a non-resident REPLACE writes non-valid PTEs under the polling CP: a GPU fault.
- **unres and import at 3:** A must *not* see D for 1 s. Then a GFX job that lists D runs, and A must see D within 1 s of it: PASS. A seeing D before that is a FAIL.
- **At 0:** HELD (the clear waits for A, so the lister is held behind it).
- The counters are printed after each run.

**Build** `kit/x443p.sh` (from x443m; `PATCH="0001 0006 0007 0008"` into `pin735-0008`). Its dry runs on the stock boot include unres, import and split, which must print REFUSED: that is the refusal check.

**Sheet:** `kit/RUNSHEET-0008.txt` (0, 1, 2 and 3 with the expectations, the refusals, the counters after every run, and the title at 3 with the records on). It is a new module: the maintainer's word before its first boot.

**Crossed messages (2026-11-26 night).** The top read and cleared the *withdrawn* valid-only 0008 (`189e5f27`). The tree's 0008 is the deferred form it then asked for (`a560792d`, §33.24), which has no cut rule and no in-ioctl validation, so it needs its own reading before the build. The top's two questions, for the deferred form:
1. **exp 0439's coalescer with mode 4** (one mapping for contiguous pieces, then a single view released by a PRT REPLACE). That REPLACE cuts the coalesced mapping.
   - Under the deferred 0008 there is no cut rule. The PRT piece takes the covered path (no BO, so never skipped; PRT entries read as zeros, no fault), and the head and tail keep their old, valid PTEs on the old `bo_va`'s `invalids`.
   - That is safe unless the coalesced mapping was written as a PDE-as-PTE. Then the PRT update allocates a page table that leaves head and tail invalid until the old BO's next update (§33.21's split).
   - A udmabuf over memfd pages is physically contiguous over 2 MiB only if the memfd uses shmem huge pages. Inference: `/sys/kernel/mm/transparent_hugepage/shmem_enabled` is "never" by default; read it on the box.
   - **So the longer form for remainders** (rewrite head and tail in the same ioctl) is needed only if shmem THP is on. Until then, the simpler rule is for **BC5 not to coalesce across views it may release one by one**, or to release a coalesced mapping only whole.
   - The valid-only 0008's `bc5_vm_nohole_remainder` does not exist in the deferred one. To watch it there, pt443 can list REPLACE events whose range is smaller than the mapping it cuts (the unmap events with bo=0 and a partial range).
2. **The counters to watch** (the deferred form has no unresident counter, so no interrupted-validation case):
   - `skipped` rises with every non-resident REPLACE: expected, not a finding.
   - `released` rises when those BOs are first listed.
   - `pending` is the held pieces now. It should track the REPLACE rate × the time to the first listing job, i.e. tens, at most a few hundred (0007's holds peaked at 240).
   - **A finding:** `pending` above 1,000 or rising for more than 10 s without falling (BOs replaced but never listed), or not 0 two seconds after the title's exit.

### 33.25 The top's read of the deferred 0008: one endless loop (fixed), swapped old BOs (closed by a guard), and the answers

**The loop: confirmed and fixed.**
- `amdgpu_vm_handle_moved` takes `individual.needs_update`'s first entry in a `while (!list_empty(...))` loop. It relies on `amdgpu_vm_bo_update` to move that entry off the list, which the update's tail does: `amdgpu_vm_bo_idle`, or evicted/idle for a per-VM BO. The loop stops only on an error (`amdgpu_vm.c:1666-1706`).
- The first version's skip left through `error_free` and bypassed that tail. So a `bo_va` on `needs_update`, whose BO is not resident and which has pending pieces, would make every CS of the VM spin under the VM's reservation. One way there: a BO evicted to SYSTEM, whose `move_notify` → `amdgpu_vm_bo_invalidate` (`:2611-2627`) puts it on `needs_update`, then given a further view by a covered REPLACE at 3.
- The per-VM loop (`always_valid.needs_update`) is `list_for_each_entry_safe`, so it cannot spin. It would just retry at every CS.
- **The fix:** the skip now jumps to the tail's list placement (`bc5_place`): idle, or evicted for a per-VM BO outside its preferred domain, exactly as a written update. It then resets `base.moved` and leaves with `r = 0`, keeping the mappings on `invalids`.
- So `amdgpu_vm_bo_invalidate`'s `if (bo_base->moved) continue` no longer keeps the `bo_va` off the list. The BO's next move (its validation, in a CS or elsewhere) puts it on `needs_update` again, and `handle_moved` writes it. Not only a CS that lists it.

**Smaller points:**
1. **The tail's "back on the evicted list" step** applies only to per-VM BOs (`amdgpu_vm_is_bo_always_valid`); an import is an individual BO, for which the tail only calls `amdgpu_vm_bo_idle`. The skip now runs the same placement, so both kinds are as after a written update.
2. **A `bo_update` with `clear = true`** (`handle_moved` when the trylock fails) is not skipped. It syncs to the root PD's `EQ_OWNER` fences (`amdgpu_vm.c:1312-1316`), i.e. it waits for every job of the VM in flight, then writes cleared entries and releases the pending pieces. That is safe, only slow: it is stock behaviour for that update.
3. **An old BO whose pieces are pending:**
   - those PTEs live outside its `bo_va`, so a move of the old BO does not rewrite them;
   - a TT→SYSTEM eviction keeps the `ttm_tt` pages (`amdgpu_ttm.c:557-566`: unbind, resource freed, pages kept);
   - but TTM's swap-out under system memory pressure frees them (inference from TTM's swap path; not in this clone, TODO(verify)), and a pending PTE would then point at a freed page.
   - A dma-buf import's pages are the exporter's: a udmabuf pins its memfd pages, which is inference, TODO(verify). A pinned BO is not swapped.
   - **Closed by a guard:** at 3 the ioctl arms the deferral only if `amdgpu_vm_bc5_defer_safe()` finds every old BO in the range to be an import or pinned. It also returns true at once for a resident new BO, which is never deferred. Otherwise that REPLACE takes the stock path (`bc5_vm_nohole_native` +1).
   - **The consequence:** a REPLACE of a non-resident import over a *native* old BO is deferred only if BC5 makes that old BO an import. The open question for exp 0439: what is the k1r cover? If it is a native GTT BO, cover→data REPLACEs at 3 go stock, and S3's cycle can return for them. The cheap BC5 change is a cover that is a udmabuf over a zero-filled memfd.
   - **A scratch slot's REPLACE is never deferred:** its new BO comes from `amdgpu_bo_alloc` (GTT) and is resident at creation, so `flags` have VALID.

**Patch** `0008-amdgpu-vm-nohole-defer.patch`, now md5 `6995e58f` (5 files, +187/-18; supersedes `a560792d`). New since `a560792d`:
- the `bc5_place` exit of the skip;
- `amdgpu_vm_bc5_defer_safe` and its call in the ioctl;
- the counter `bc5_vm_nohole_native`.

**vmrepl** (md5 `a705b33c`): in unres and import the cover Z is also a udmabuf import, and A's BO list names Z, so A's CS makes Z resident before A polls it. Over a native cover, 0008 would correctly take the stock path and the test would show HELD.

**Add to the sheet's counters:** `bc5_vm_nohole_native`. A non-zero rate in the title shows REPLACEs over native old BOs going to the stock path. Their stalls are stock ones, expected until the cover is an import.

**shmem THP is off on the box** (the top read it on 2026-11-26 at 22:11: `shmem_enabled` [never], `enabled` [madvise]). The caveat stands, though: the fragment comes from the run of contiguous DMA addresses (`amdgpu_vm_update_range`, `amdgpu_vm.c:1206-1238`; `amdgpu_vm_pte_fragment`), not from THP. So 512 aligned pages that the allocator happened to hand out contiguously would still be written as a PDE-as-PTE: rare, but not "cannot happen". `pt443.py` now counts `amdgpu_vm_update_ptes` by fragment, FRAG = flags bits 7-11, and reports those of fragment 9 or more. In the filtered traces that covers only the updates without VALID.

### 33.26 A deferred mapping that is itself REPLACEd (the top's chain): one more fix, and vmrepl `--mode chain`

**The case:** mapping M (bo_va B) was deferred over A. The table still holds A's entries, and A is held on B's `bc5_pending`. M is REPLACEd by C before B ever got a valid update.

**My reading against the 6995e58f code** (worse than the top's, in one case):
- **C resident:** C's update writes valid entries over the range, and M's own hold (on B's BO) is released with it. But A's pieces stay on B's `bc5_pending`, whose range now belongs to C.
  - If B is deleted before a valid update, `amdgpu_vm_bo_del` sends those pieces to `vm->freed`. The stock clear then writes zeros **over C's valid entries**.
  - C's `bo_va` has its mapping on `valids` and is not rewritten, so the range stays invalid under a live mapping: a fault for every later job, not only for jobs that don't list C.
  - A valid update of B releases the pieces with a fence and clears nothing, so that case is only late, as the top says.
  - The same holds for an UNMAP of M followed by a new mapping D of that range.
- **C not resident:** deferred again. The table keeps A's entries, and B's deletion clears the range under C's still-unwritten mapping after the clear's wait. As the top says, a job that reads the range without listing C then faults: stock behaviour.

**Fix** (in 0008, md5 now `27ddb381`): `amdgpu_vm_bc5_pending_follow()`. When a mapping leaves the VA tree, the pending pieces of its `bo_va` that lie inside its range go with it:
- in `__amdgpu_vm_bo_clear_mappings` (a REPLACE or CLEAR): to `vm->bc5_covered`, if the removed mapping took the covered path, else to `vm->freed`;
- in `amdgpu_vm_bo_unmap`: to `vm->freed`.

So A's held pieces are released with C's update, deferred again onto C if C is not resident, or cleared together with M by the stock path. They never stay behind on B.
- A piece only partly inside the removed range stays on B. That cannot occur for BC5's whole-piece REPLACEs, because a piece is always cut to the REPLACE range that became M.

**Should `defer_safe` look through to A? Not needed:**
- A was checked as an import or pinned when its pieces were deferred.
- With the fix A's pieces move with M, so their safety does not depend on B.
- `defer_safe` checks the BOs whose mappings are in the tree (B here). If B is native, C takes the stock path, M goes to `vm->freed`, and A's pieces follow it into the stock clear.

**vmrepl `--mode chain`** (md5 `151f99a3`): as import, but first B (another import, never listed) REPLACEs the cover, then D REPLACEs B.

| `bc5_vm_nohole` | Expected |
|---|---|
| 3 | A sees the cover for 1 s after both REPLACEs; a job listing D runs; A then sees D: PASS rc 0. Afterwards pending 0 and holds 0. A non-zero pending would mean B's pieces were stranded. |
| 0 | HELD |
| 1, 2 | REFUSED |

It is added to `RUNSHEET-0008.txt` (`07cbfb28`) and to x443p's dry runs (`993c0f99`).

**The cover** (exp 0439): k1r's zero cover is made through `import_memfd`, i.e. an import, so it passes `defer_safe`. `bc5_vm_nohole_native` must stay 0 in the title run for cover→data and merges.

### 33.27 0008's state table (0008 md5 `1d47e33f`), checked against the code, with its tests

**Notation:**
- **Objects:**
  - **m**: a mapping of a `bo_va` B, in the VA tree **T** and on B's **V** (`valids`) or **I** (`invalids`);
  - **o**: an old mapping a REPLACE removes;
  - **p**: a *held piece*, a mapping struct out of T with a hold `h` (a reference on the BO whose PTEs are under it).
- **Lists:** **C** = `vm->bc5_covered` (only inside one VA ioctl); **P** = a `bo_va`'s `bc5_pending`; **F** = `vm->freed`.
- **Hold states:** **H** = a hold armed with a fence, its mapping struct already freed; it drops its BO reference when the fence signals.
- **Who holds what:** "holds X" = a hold has a reference on X.
- **Default mode:** mode 3 unless a row says otherwise. Rows marked "1/2" run the same there, without the deferral.
- **Code:** `vm.c` = `amdgpu_vm.c`, `gem.c` = `amdgpu_gem.c`, as patched (0001+0006+0007+0008).
- **Tests:** the vmrepl modes that exercise a cell are in brackets.

| # | Event | Code | Where the objects go | Who holds which BO | Page table for the range afterwards | Test |
|---|---|---|---|---|---|---|
| 1 | MAP | `amdgpu_vm_bo_map` → `insert_map` (sets `bc5_hold = NULL`); `amdgpu_gem_va_update_vm` → `bo_update` | new m → T + B.I; update → I→V | nothing new | B's PTEs, VALID if B is resident, else written without VALID: stock | [pair, the cover's own MAP in every mode] |
| 2a | REPLACE, armed, new BO N resident | `__amdgpu_vm_bo_clear_mappings` (cover path), `replace_map`, `bo_update`, `covered_done` → `bc5_release` | each o → C as p (hold on O's BO); O's P-pieces wholly inside o → C (`pending_follow`); new m → T + N.I → V; C → H (fence = update + root snapshot); flush queued at 2/3 | H holds each O (and each older BO under follow-ed pieces) until its jobs end | N's VALID PTEs; old translation until the flush (2/3) or a later job's VMID flush (1) | [cover, hazard at 1/2/3, exit] |
| 2b | REPLACE, armed at 3, N not resident, `defer_safe` true | as 2a, but `bo_update` skips (`bc5_skipped`, list placement at `bc5_place`, `moved = false`); `covered_done` → C spliced to N.P | o and follow-ed pieces → N.P (pending += n); new m → T + N.I, unwritten | N.P's pieces hold O (and older BOs) | the old BOs' entries, unchanged and VALID | [import, unres, chain, drop, unmapdef, cutdef] |
| 2c | REPLACE at 3, N not resident, `defer_safe` false (an old BO native and not pinned) | `gem.c` disarms (`native` +1) → row 3 | as row 3 | as row 3 | as row 3 | none: every title-free cover here is an import; a native cover would take this row (sentence, not a test) |
| 3 | REPLACE, not armed (mode 0, DELAY_UPDATE, compute VM, debug_vm, 2c) | `clear_mappings` (bc5_cover false); `clear_freed` in the same ioctl; then `bo_update(N)` | each o → F; O's P-pieces inside o → F (partial ones too); `clear_freed`: F cleared, each p's hold → H with the clear's fence; m → T + N.I → V | H holds the older BOs until the clear has run | zeros after the clear (which waits for the VM's jobs: `EQ_OWNER`), then N's PTEs: stock | [all modes at 0, pair, split] |
| 4 | CLEAR op | `amdgpu_vm_bo_clear_mappings` → as row 3 without a new mapping | o → F; P-pieces inside → F | as row 3 | zeros: stock | none: same code as row 3's `clear_mappings` with bc5_cover false; BC5's mode-3 CLEARs are of rests (sentence) |
| 5 | UNMAP of m | `amdgpu_vm_bo_unmap` | a written m → F; an unwritten m (on I) → freed at once (stock); B.P-pieces inside m → F (follow) | follow-ed pieces → H at the clear | m's range cleared (waits for jobs); a never-written m with pieces: the pieces' clear zeros the range | [pair (written m), unmapdef (deferred m with pieces)] |
| 6 | an update that would lack VALID, at 3, while B has pieces in P or this REPLACE covered pieces | `bo_update` skip → `bc5_place`: idle (or evicted for a per-VM BO not in its domain), `moved = false`, mappings stay on I | P unchanged; `skipped` +1 | unchanged | unchanged (old VALID entries) | [import, unres, chain: the REPLACE's own update; later CSs before the lister: none, sentence: no job lists D before the lister] |
| 7 | B's first update with VALID (a CS that lists B, or `handle_moved` after B's validation) | `bo_update`, end of loop → `bc5_release(B.P)`; flush queued if `pending_flush` | B.I → V; P → H (fence = this update + root snapshot); `released` +1 | H holds the older BOs until their jobs end | B's VALID PTEs; the poller sees them after the flush | [import, unres, chain: the lister's CS] |
| 8 | a clear update (`handle_moved`, trylock failed, or a userptr) | `bo_update(clear = true)`: not skipped; syncs root `EQ_OWNER` (`vm.c:1312-1316`) | B.V → I → written as cleared → V; P → H with the clear's fence | H holds the older BOs until the clear (which waited for every job) | zeros: stock | none: needs another thread to hold B's reservation during a CS; same release code as row 7 (sentence) |
| 9 | B deleted (GEM close of its last handle) | `amdgpu_vm_bo_del`: P → F (pending −1 each), V → F, I → freed at once | pieces and written mappings → F; the stock clear later; pieces → H with the clear's fence | H holds the older BOs until the clear | zeros after the clear (waits for jobs) | [drop] |
| 10 | `covered_abort` (VM not ready, `clear_freed` or `bo_update` error in `va_update_vm`, or the ioctl-end guard) | `vm.c` `amdgpu_vm_bc5_covered_abort` | C → F. **At 3 the hold stays with its piece and `clear_freed` arms it with the clear's fence.** At 1/2, as booted, the hold is dropped at once. | at 3, the old BOs until the clear; at 1/2, none after the abort | the old entries until the stock clear, then zeros | none: needs an update error (sentence) |
| 11 | a REPLACE (or CLEAR, UNMAP) over a *deferred* m (the chain) | `clear_mappings` / `bo_unmap` → `pending_follow(m's bo_va, m's range, dest)` | B.P-pieces wholly inside m → C (armed) or F; partly inside → F | covered: released or deferred with the new update; F: with the clear | as rows 2a, 2b or 3 for the new mapping | [chain (wholly inside, 2b); cutdef (partly inside → F)] |
| 12 | VM fini | `amdgpu_vm_fini`: guard abort (C empty), `cancel_work_sync(flush)`, F loop: `hold_put(NULL)` | everything left freed; holds drop at once | none | page tables freed with the VM | [exit] |

**The cell the top asked about: `covered_abort` with pieces from a pending list.**
- **What 1d47e33f's predecessors did:** they dropped every hold at once and sent the pieces to F, while the old BO's entries were still in the table until the stock clear ran.
- **Why that is worse than stock:** stock's freed mapping keeps its BO alive through the BO's handle, and a GEM close attaches the clear's fence (`gem.c:355-362`). An old BO under a pending piece has usually lost its last handle already: BC5 frees it after the REPLACE, relying on the hold. Dropping the hold could free it with its entries still mapped.
- **Fixed:** at 3 the hold stays with its piece on F and `clear_freed` arms it with the clear's fence, so the old BO lives until its entries are gone. That is the same lifetime as stock.
- **At 1 and 2 nothing changed,** as booted. Their covered pieces never come from a pending list, so their old BOs still have their handles at the time.

**Also fixed while checking:** a piece only partly inside a removed mapping (row 11) used to stay on the old `bo_va`. It now goes to F, because its range is no longer one mapping's.

**New vmrepl modes** (`kit/vmrepl.c` md5 `b8b67482`): `drop`, `unmapdef` and `cutdef`. Each is the import flow, then D leaves before any job lists it: its BO freed (row 9), its mapping UNMAPped (row 5), or its first 1 MiB REPLACEd by a resident userptr (row 11, partial). **Expected at 3:** A keeps seeing the cover (the stock clear waits for A) until the CPU writes Z: HELD rc 4; afterwards pending 0 and holds 0. A seeing D at any point is a FAIL.

**0008** is now md5 `1d47e33f` (5 files, +227/-21), with `pending_follow`'s partial rule and the abort's kept holds at 3.

### 33.28 The 0008 build (x443p, 2026-11-26 22:43-22:48, after the 0007 boot's stock notice)

- **Module:** `~/bc5-work/exp0443/pin735-0008`, **PIN `cfd7ac186a702f514c98b43f27e313a6`**, patches 0001 + 0006 `7e8e304e` + 0007 `e817d5b5` + 0008 `1d47e33f`.
  - ALL CHECKS PASSED: parameters = installed + `compute_pin`, `bc5_vm_nohole` and the six counters.
  - No compiler warning. Trimmed to 92 MB; loader v3.4 `635b6cd9`.
- **vmrepl** `b747b455` (source `b8b67482`):
  - dry runs of cover, pair, hazard and exit: rc 0;
  - unres, import, chain, drop, unmapdef, cutdef and split: all **REFUSED rc 2 on the stock boot** ("needs patch 0008"), i.e. the refusal works.
- **pin-once check as the user:** rc 2, no refusal. The two grub files are unread without root.
- **pt443:** not run. The box rebooted at about 22:49 (ssh: "System is booting up") while exp 0447 held the lock, so the runs over tonight's traces wait. `kit/pt443.py` is now `6700bc36`: fragment counts by VALID and by address class, and R/W writes without VALID.

### 33.29 pt443 over the 0007 traces (2026-11-27 07:25), the zstd, and linewb (the label mechanism, title-free)

`pt443.py` (`46ea17ce`; R/W/X without VALID = a non-resident BO's mapping) over every trace of 11-26/27. Full output: `~/bc5-work/exp0443/pt443-20261127.txt`.

| Trace | Maps without VALID | Fragment ≥ 9 writes: guest V / guest − / bc5+other V / − | R groups | Held > 50 ms |
|---|---|---|---|---|
| trace (k6s, R at 1) | 31,911 | 0 / 4,017 / 0 / 103 | 0 | 0 |
| trace2 (k6t, R at 2) | 32,550 | 0 / 4,027 / 0 / 93 | 0 | 0 |
| trace3 (k6v, V, fault) | 515 | 0 / 623 / 0 / 11 | 0 | 0 (the 1,023 page-table jobs at 604 s are the crash teardown) |
| k7r (residency on) | **0** | 510 / 293 / 130 / 83 | 0 | 0 |
| k7v (on) | **0** | 993 / 293 / 114 / 75 | 0 | 0 |
| k7s (on) | **0** | 258 / 301 / 111 / 76 | 0 | 0 |
| k7n (control, off) | 537 | 945 / 727 / 115 / 74 | 0 | 0 |
| k7p (priv98, 180 s) | 32,034 | 608 / 3,962 / 115 / 88 | 0 | 0 |
| k8u (arm U, on) | **0** | 264 / 600 / 165 / 102 | 0 | 0 |
| k8n (off) | 32,243 | 495 / 3,925 / 112 / 103 | 0 | 0 |

- The k6 traces carry valid writes only since the top's new filter, so their V columns are 0 by construction.
- "bc5+other" is any GPU page ≥ 0x1_0000_0000. That is BC5's scratch, but also the other processes' VMs at 0x8001…: pt443 does not split by `vm_ctx`.

**Readings:**
1. **With exp 0439's residency CS, maps without VALID are 0 in every run, and 30-32 thousand without it.** This confirms the top's counts. 0008 keeps its purpose for any run where an import is mapped before its first CS.
2. **The split hazard is live in principle: VALID guest writes of fragment 9 or more occur in every run with the new filter (258-993 per run).** Those are 2-MiB PDE-as-PTE entries of guest imports, from DMA addresses that happened to be contiguous, as the top warned. A REPLACE that cuts such a mapping would leave the remainder invalid under jobs in flight (§33.21). Under 0008 that applies at 1/2/3, because 0008 has no cut rule.
   - BC5's REPLACEs are of whole pieces, and the coalescer releases views whole. A REPLACE that cuts a mapping shows up in pt443 as an unmap event with bo=0 over part of a mapping. A cut-detection column is the next pt443 addition, once a run with the coalescer exists.
3. **No REPLACE got a page-table dependency in any run** (R groups 0). The page-table jobs with user dependencies are all the desktop's or the teardown's P groups, which ran within 2.7 ms. No user job was held on a page-table fence for more than 50 ms in any run.
4. **The flush rate at 2** (`counters.txt`, per active second):
   - R/priv98 (k7p): 26,099 flushes in 34 s, about 770/s, holds peak 319;
   - U (k8u): 11,519 in 35 s, about 330/s, holds peak 8;
   - the residency-off control (k8n): 29,394 in 33 s, about 890/s, holds peak 2.
   - The flushes come in the first ~35 s of each run (the loading phase); later the counter barely moves.

**zstd:** the ten traces went from about 1 GB to 60 MB, compressed in place (`trace-000.txt.zst`). The disk is still at 88 % (409 of 475 GB), because these traces were a small part of it.

**linewb** (`kit/linewb.c` `13afd4c6`, binary `8600cda9`, built by `kit/x443s.sh` into `x443s2-20261127`).

Per iteration n = 1..N (default 2000):
- **P (compute index 0, pinned):** WAIT_REG_MEM (the title's control 0x13, poll 0x19) until line+0 == n, then WRITE_DATA ack = n into a UC label.
- **W (GFX ring):** two RELEASE_MEMs with the title's dwords (BOTTOM_OF_PIPE_TS index 5, DATA_SEL 64-bit, DST_SEL TC_L2): n to line+0, and 0 to line+0x20, in the same 64-byte line. Then the title's ACQUIRE_MEM (GCR 0x0000c3e1, which includes GL2_WB; `--gcr` to change it).
- **CPU:** samples line+0 from W's submit until ack == n, and counts every sample lower than the last one.
- **Arms:** `--mtype default` and `--mtype uc` (the line buffer's mapping).
- **Expected by the reading:** decreases only with uc.
- **Safety:** if P is not done 1 s after W, the CPU writes n into line+0 (counted); a job still not done 2 s later is STUCK (rc 3, R55). rc 1 = decreases seen, a finding.
- **Dry runs on stock:** both arms print the IB dwords. `--submit` refuses on stock (needs compute_pin=1).
- **The run, on the next pinned test boot:** `linewb --submit --mtype default --n 2000`, then `--mtype uc`.

### 33.30 Cuts in the traces (cut443): BC5 keeps its cover in whole pieces; no cut of a fragment-9 mapping in any run

**`kit/cut443.py`** follows every mapping through the trace:
- an `amdgpu_vm_bo_map` (bo set) inserts one;
- a REPLACE or CLEAR piece (an `amdgpu_vm_bo_unmap` with bo=0, clipped to the new range by `__amdgpu_vm_bo_clear_mappings`) removes one; a piece smaller than the mapping it removes from is a **cut**, and the head and tail stay (no event);
- an UNMAP or delete (bo set) removes a whole mapping;
- a VALID `amdgpu_vm_update_ptes` of fragment 9 or more marks the mapping it falls in.

It reads the trace through `zstd`, or Python 3.14's `compression.zstd` on the laptop. It ran on the laptop over copies of the `.zst` traces, because the box was in exp 0439's priv100 compile.

| Trace | REPLACE/CLEAR pieces | whole: cover (flags 2) / data | **CUT** | cut of a mapping with a VALID fragment ≥ 9 write |
|---|---|---|---|---|
| k8u (U, residency on) | 28,360 | 27,452 / 906 | **2** (flags 0xe) | **0** |
| k7p (priv98) | 30,223 | 27,354 / 2,869 | **0** | **0** |
| k8n (residency off) | 30,226 | 27,018 / 3,208 | **0** | **0** |
| k7r (short) | 130 | 104 / 26 | **0** | **0** |

The leftovers come from mappings made before tracing started: 5-10 unmaps of a range the trace never saw mapped, and 9-33 maps over a range it still held.

**Reading:**
- **BC5's cover-to-data REPLACE does not cut the cover.** Every one of the 27-thousand cover pieces is removed whole, so k1r keeps its cover in per-view pieces, as the top asked exp 0439 to confirm.
- **Two cuts in four runs, both of non-cover data mappings (flags 0xe), and neither of a mapping with a fragment-9 write.**
- **So the split hazard is not live in these runs.** The 2-MiB PDE-as-PTE entries exist (§33.29), but nothing cut them.

**What closing it in the kernel would need:**
- **(a) The remainder rewrite in the same ioctl.** Before `update_pdes`, `amdgpu_vm_bo_update` would have to run for the cut mapping's own `bo_va`, which needs its BO reserved (`dma_resv_trylock` in the VA ioctl; the stock path on failure). It would write the head and tail as PTEs into the page table the new update allocated.
  - The old BO's placement is known, so the entries are VALID if it is resident. For a non-resident old BO, the head and tail would be invalid anyway (stock).
  - It is about 40 lines and a reservation in ioctl context.
- **(b) Simpler: the covered path refuses a cut**, as the withdrawn valid-only 0008 did (`bc5_vm_nohole_remainder`). A REPLACE that cuts any old mapping takes the stock path: it is cleared together with the new update, with the stock wait.
  - It cannot tell a PDE-as-PTE from PTEs without walking the page table, so it refuses every cut. At the measured rate (0-2 per run) that costs nothing.
- **Recommended: (b) at 3 only,** so that 1 and 2 stay as booted, as a small addition to 0008 with its counter. That is cheaper and simpler than (a), and nothing BC5 does needs (a).

### 33.31 The cut rule in 0008 (the top's decision), and k8u's two cuts for exp 0439

**0008** is now md5 `a88d73d5` (5 files, +243/-21).
- At 3, `__amdgpu_vm_bo_clear_mappings` drops the covered path for the whole REPLACE when it cuts an old mapping (`tmp->start < saddr || tmp->last > eaddr`, with `vm->bc5_defer_armed`), counted in the new `bc5_vm_nohole_remainder`.
- 1 and 2 stay as booted.
- The stock path on such a cut can stall, which is recoverable; the covered path could fault under a split PDE-as-PTE, which needs a reboot.
- **The sheet** (`RUNSHEET-0008.txt`): `cnt()` prints `remainder`. It must be 0 with exp 0439's coalescer off; with the coalescer on, its count is a finding for exp 0439.

**k8u's two cuts** (`cut443.py` `e5058703`, which now lists every cut; page numbers ×4096 = VA). Both are by thread bc5-ring at trace time 30331.853589 and 30331.853603, 14 µs apart:

| Cut | Old mapping (pages) | Old mapping's BO | Size | Piece removed |
|---|---|---|---|---|
| 1 | `0x9021880`-`0x90218df` | `c2e43cdc`, flags 0xe (R/W/X, default MTYPE), mapped at 30314.381596 | 0x60 pages = 384 KiB, i.e. three 128-KiB views coalesced | `0x9021880`-`0x902189f` (the first 128 KiB) |
| 2 | the remainder `0x90218a0`-`0x90218df` | same BO | 256 KiB | `0x90218a0`-`0x90218bf` (the next 128 KiB) |

So that is one coalesced mapping released view by view, at VA `0x9021880000`. Neither mapping had a fragment-9 write.

**0008 rebuilt on `a88d73d5`** (x443p2, 2026-11-27 07:38-07:41, ALL CHECKS PASSED): `~/bc5-work/exp0443/pin735-0008`, **PIN `d0a167378a3c9b7756b90ed6b6e83481`**, parameters = installed + `compute_pin`, `bc5_vm_nohole` and seven counters, `remainder` among them. The `1d47e33f` build is kept as `pin735-0008-1d47e33f`. The sheet's VR is `~/bc5-work/exp0443/x443p2-20261127/vmrepl`. This is the 0008 that waits for the maintainer's word.

### 33.32 Greenboot and the pin boot; the maintainer's note on 0008

**Greenboot is already closed by the loader's design, not by experience** (`kit/pin-once.sh` v3.4 `635b6cd9`):
- **arm** writes `boot_success=0 boot_counter=1` into grubenv and relies on greenboot's own counter block in `grub.cfg` (checked word for word: `GB1`-`GB5`, `:59-65`). The next boot is the pin entry (entry 0); if that boot dies before its first step, greenboot's block makes the boot after it `default=1`, the booted ostree entry, i.e. stock (`:20-25`).
- **The pin boot deletes its entry and unsets `boot_counter` before anything risky** (`:23`). From then on greenboot has no counter of ours, and a failed health check finds no counter to act on.
  - Inference from greenboot-rs: its health-check failure path reboots for a fallback only while a boot counter is set; otherwise it records the failure. The two units were not re-read now (the box is in exp 0439's lock), so this is TODO(verify) from `/usr/libexec/greenboot` once the lock is free.
- **check and arm refuse while greenboot's rollback trigger could act:**
  - a staged deployment, whose finalize would rewrite the entries and whose rollback trigger would set its own `boot_counter` (`:176`, `ostree admin status | grep staged`);
  - any greenboot state in grubenv: `boot_counter`, `fallback`, `greenboot_next_deployment_id`, `greenboot_rollback_trigger` (`:188-190`).
- **The two NOTE lines are the loader's own report** of what is enabled (`:238`), not a refusal. No line needs adding. `greenboot-set-rollback-trigger` acts at shutdown after a staged deployment's finalize, which arm already refuses.

**The note for the maintainer:** `kit/NOTE-0008-maintainer.txt`, in five points (what 0008 changes, how it was checked, the title-free tests, what can go wrong, the cost).

**The maintainer's note on 0008** (also `kit/NOTE-0008-maintainer.txt`; his word for today's test boots, 2026-11-27: yes to the test):

```
BC5 exp 0443 - patch 0008, for the maintainer's decision on its first boot (module pin735-0008, PIN d0a16737, patch a88d73d5)
1. What it changes: one new value, bc5_vm_nohole=3 (0, 1, 2 behave exactly as 0007, booted four times on 11-26/27). At 3,
   when BC5 replaces a mapping with memory the GPU driver has not made resident yet, the kernel keeps the old valid page
   entries until the first job that uses the new memory, instead of writing invalid ones under running jobs (the fault of
   11-26 20:43 and 21:47). It refuses that path, and falls back to the normal one, for unsafe cases (old memory that could be
   swapped, a mapping cut in two).
2. How it was checked: the top read every version (six revisions, each found a case, all fixed); a 12-row state table in the
   README checked line by line against the kernel source; the build passed every check; nothing of it has run on the GPU yet.
3. Title-free tests for the first boot (vmrepl, 13 modes): at 0, 1, 2 the 0007 results again; at 3 the new cases (a
   non-resident import, a chain of two, an import freed/unmapped/cut before use) with the expected result written down
   first; seven of the modes refuse to run on any older module.
4. What can go wrong: a kernel bug in the new path, seen as a GPU page fault or hang (the box resets itself, R55: no further
   run that boot), or held memory not released (counters must read 0 after every run; a non-zero value is a stop).
5. Cost if it misbehaves: one reboot back to stock; the module is loaded once, by pin-once, and the next boot is stock.
```

### 33.33 The first 0008 boot (the top, 2026-11-27 07:43:25-08:04:45; record `exp0443/vmrepl0008-20261127`)

**The boot:** clean. compute_pin 1, nohole 0, all seven counters 0, only the two known WARNINGs.

**vmrepl** (`x443p2`, `b747b455`):

| Value | Results |
|---|---|
| 0 | cover, hazard, import, chain, drop, unmapdef and cutdef all HELD |
| 1 | cover PASS, hazard HELD, flushes 0; the 0008-only modes REFUSED |
| 2 | cover PASS, hazard PASS; import REFUSED |
| 3 | cover PASS, hazard PASS; drop, unmapdef and cutdef HELD; exit ×3 in 0.004 s each; pair HELD |

At 3:
- **import:** "A still sees the old page after 1 s (pending 1, skipped 1)", then "lister done; A done (saw D) within 1 s of it": **PASS**.
- **chain:** "pending 2, skipped 3": **PASS**.

Holds and pending were 0 after every run. Counters after the series: flushes 6, released 2, remainder 1 (cutdef), skipped 6, native 0. No kernel line. **Every expectation written down beforehand held.**

**Two modes could not build their buffers, at every value:**
- **unres** ("REFUSED: userptr (no VALIDATE)"): the kernel accepts a userptr without VALIDATE as long as REGISTER is set (`amdgpu_gem.c`, `amdgpu_gem_userptr_ioctl`: only READONLY-or-REGISTER is required). So the failure is either the ioctl's errno or libdrm's `amdgpu_bo_import` of the KMS handle.
  - Inference: libdrm imports a KMS handle by exporting it, and amdgpu refuses to export a userptr BO. That is not verified, because the test printed no errno.
  - vmrepl now prints which step failed and its errno. BC5 itself makes every userptr with VALIDATE, so unres tests a class BC5 does not produce. The import mode covers the non-resident case BC5 does produce.
- **split** ("REFUSED: cover buffer"): the 2-MiB `VRAM_CONTIGUOUS` + `CPU_ACCESS_REQUIRED` cover could not be made, from the 512-MiB carve-out. Which call failed is not shown either.
  - vmrepl now makes it a 2-MiB GTT BO aligned to 2 MiB. TTM's pool often gives an order-9 page, i.e. a PDE-as-PTE candidate, and a trace's fragment count tells whether it was one.
  - Each failing step is now named.
- vmrepl is now `01977328`, not built. The modes run at 0 only (split) or 0/3 (unres).

**linewb's alternation is the test's own bug (exp 0016's trap), not the GPU.**
- In both arms, every second iteration timed out (2, 4, 6, … and after a shift 51, 53, …), with no decrease line.
- The IB buffer was mapped with the default MTYPE and rewritten in place each iteration, so the CP could fetch an IB through a stale GL2 line. Exp 0016 found exactly this for BC5's scratch, and `direct.cpp` maps it UC for that reason.
- Then P of iteration n runs n-1's IB: it waits for n-1, which is already in the line, and acks n-1. The CPU, waiting for ack n, times out and writes n. W's ACQUIRE_MEM (GL2 invalidate) clears the stale line, so the next iteration is clean. Hence the strict alternation.
- **Fix** (`linewb.c` `0e620b41`): the IBs are mapped UC and rotate over 16 slots of 1,024 dwords. A timeout line now also prints the ack and line+0 values, which shows whether a stale IB ran. Not built.

**The title at 3** (records on, 0 LOST):

| Run | Time | Flips | Stalls | Counters | Maps without VALID (top's count) |
|---|---|---|---|---|---|
| **k9d** (priv99, arm U, residency OFF, so every import is non-resident) | 180 s | 4,007 at 171 s | 0 | play phase 07:56:54-07:57:34: **skipped 29,828, released 1,230, pending peak 190, holds peak 16, flushes 1,189 (about 29/s)**; after: pending 0, holds 0, native 0 | 0 (about 32,000 for the same arm on 0007) |
| **k9e** (priv100, residency on) | 180 s | 4,033 at 170 s | 0 | nothing deferred; flushes 46,348 in 45 s (about 1,030/s); holds peak 4 | 0 |

- At 3 with the deferral, a REPLACE's flush is replaced by one flush per first VALID update. That is why k9d flushes about 40 times less than 0007 at 2 (770-890/s).
- **At the end of k9e:** the 180-s bound's quit left two compute jobs waiting, and the kernel logged comp_1.2.0 and comp_1.1.0 timeouts (both resets succeeded). That is exp 0439's exit path, not the module; R55 ended the boot.
- **pt443 and cut443 over trace-k9d and k9e** wait for exp 0439's lean series to end.

**The maintainer's note,** updated with this boot (`kit/NOTE-0008-maintainer.txt`):

```
BC5 exp 0443 - patch 0008 for the maintainer (module pin735-0008, PIN d0a16737, patch a88d73d5); first boot 2026-11-27 07:43-08:05
1. What it changes: a new value bc5_vm_nohole=3 (0, 1, 2 = 0007 as booted). At 3, when BC5 maps memory the driver has not
   made resident yet, the kernel keeps the old valid page entries until the first job that uses the new memory, instead of
   writing invalid ones under running jobs (the GPU faults of 11-26). Unsafe cases (swappable old memory, a mapping cut in
   two) take the normal path.
2. How it was checked: six revisions, each read by the top and each finding a case, all fixed; a 12-row state table checked
   against the kernel source; the build passed every check.
3. First boot (yours, yes to the test): clean. 11 of 13 title-free tests ran and passed as written down beforehand at 0/1/2/3;
   two could not build their buffers (a test problem, not the module; fixed for the next boot). Counters 0 after every run.
4. The title at 3, 180 s twice, clean: with every import non-resident on purpose, 29,828 updates were deferred and released
   with 0 page entries written without VALID (32,000 per run on 0007) and no stall; with BC5's residency on, nothing to defer.
5. One thing at the end of the second run: two compute jobs still waiting when the game quit timed out (resets succeeded);
   that is the game's exit path, not the module, and it ended that boot by our rule. Next: 0008 at 3 as the default to test.
```

### 33.34 x443v (2026-11-27 08:12:07-08:12:22): builds, pt443/cut443 over k9d and k9e, zstd

**Builds** (`x443v-20261127`, from a frozen copy):
- **linewb** `c0707ff2` (source `0e620b41`): dry runs of both arms rc 0.
- **vmrepl** `109e23bd` (source `01977328`): cover, pair, hazard and exit dry runs rc 0; the seven 0008-only modes REFUSED on stock, as designed.
- Both go on the next pinned boot before the title.

**pt443 + cut443** (full output `x443v-20261127/pt443-k9.txt`):

| | k9d (residency OFF, 0008 at 3) | k9e (residency on) |
|---|---|---|
| REPLACE/CLEAR pieces | 29,924, all whole (27,342 cover, 2,560 data 0xe, 22 data 0x8e) | 29,236, all whole |
| Cuts | **0** | **0** |
| R groups | 0 | 0 |
| P groups | the desktop's and the emulator's own small clears, run within 2.8 ms | one: the exit's 1,024 page-table jobs at 1213.5 s, behind the two compute timeouts (10.2 s) |
| User jobs held over 50 ms | 0 | 0 |
| Writes without VALID but R/W/X set | 1,845 | 0 |

**The 1,845 in k9d, followed per thread** (a laptop pass over the `.zst`):
- 1,825 + 19 come right after a plain `amdgpu_vm_bo_map` (bc5-ring, bc5-chainwd) over an empty guest range, e.g. at 786.553, page `0xfe0000`. One comes after an UNMAP+MAP.
- **None comes after a REPLACE's cut piece.** These are first maps of a non-resident import over nothing: no valid entry is overwritten, and no job reads an unmapped range. That is stock behaviour, which 0008 rightly leaves alone, because it defers only covered REPLACEs.
- The top's "0" counts REPLACE-path writes. Both readings agree.

**Valid fragment ≥ 9 writes (guest):** 1,945 in k9d, 832 in k9e. They exist, as in every run, and none was cut.

**zstd:** trace-k9d and trace-k9e went from about 230 MB to 21 MB (`trace-000.txt.zst`).

**linewb's bug is itself an instance of the mechanism it was written to test.** The CP read IBs that the CPU had rewritten through a GL2 line that was stale with respect to them; only an invalidating ACQUIRE_MEM let the next fetch see the new data. That is a write that bypasses GL2 meeting a stale GL2 copy of the same line: the family of the title's label stepping back under UC. The test's first build showed the effect on its own IBs before it ever measured the labels.

### 33.35 Correction (the top's count) and the empty-range question

**Correction.** k9d's "0 maps without VALID" (§33.33's table and the maintainer's note) was the top's figure, and it was never read off a count: the line of its command that carried it was cut from its output. The count is **1,845** (§33.34). Every one is a first map of a not-yet-resident import over an *empty* range; none is over a covered piece. Against about 32,000 for the same arm on 0007, the difference is the REPLACEs the deferral took. `kit/NOTE-0008-maintainer.txt` point 4 is corrected to this.

**Can a job in flight read such a range before its first lister?**
- "Empty before" means no mapping was in the tree there. In mode 4 every unmap during play is a PRT REPLACE, and a later map over a PRT range is a covered REPLACE, so an empty range is one never mapped, or plainly unmapped.
- A job in flight that read such a range would already be reading an entry without VALID or PRT *before* the map, i.e. faulting, on stock as on 0008. The map does not make it worse, because it writes another non-valid entry. Nor does it make it better.
- So "empty before" does not guarantee there is no reader. It guarantees that a reader there is already broken, independent of this patch.
- **BC5's order:** the view a job needs is mapped in that job's own submit path, before its CS (exp 0439), and the CS lists the import (the full list names every mapped shared BO, `direct.cpp:1641-1646`), so it is validated before the job runs.
  - A job already in flight that reads a view added later would be a title-side race that faults on stock too.
  - **Exp 0439's residency CS** makes the entries VALID at the map itself, so a reader that starts after the map but does not list the BO also sees valid entries. That closes the remaining window on the BC5 side.
- The kernel has nothing to hold on to there: there is no old valid entry to keep.

### 33.36 The module the layout ends on: 0001 + 0003 (num_kcq=11) + 0006 + 0007 + 0008; the ten-ring port for exp 0439; the exit path

**1. The combined stack (prepared, not built).**
- **The patches apply together.** In a clean `e55829e` (0001) worktree, `git apply` takes 0003 `4fa2fd99`, then 0006 `7e8e304e`, 0007 `e817d5b5` and 0008 `a88d73d5`, with no reject and no fuzz (13 files, +721/-15).
  - 0003 touches `amdgpu_amdkfd.c`, `amdgpu_ctx.c/.h`, `amdgpu_gfx.c/.h`, `amdgpu_kms.c` and `gfx_v10_0.c`. 0006-0008 touch `amdgpu.h`, `amdgpu_drv.c`, `amdgpu_gem.c`, `amdgpu_object.h` and `amdgpu_vm.c/.h`.
  - Only `amdgpu_drv.c` and `amdgpu.h` are shared, in different hunks.
  - The worktree must be checked out with `core.autocrlf=false`: a CRLF checkout makes every patch fail, which is a laptop pitfall only.
- **num_kcq=11 and 0007's flush worker.**
  - The ring-flush engines come from `AMDGPU_VMHUB_INV_ENG_BITMAP 0x1FFF3` (`amdgpu_gmc.c:640`): bits 0-1 and 4-16, 15 engines (GFX 1, KIQ 1, SDMA 2, compute 11 at num_kcq=11, the high-priority ring included).
  - 0007's worker does not take one of them. `amdgpu_gmc_flush_gpu_tlb(adev, vmid, GFXHUB, 0)` goes, for a VMID other than 0, to `gmc_v10_0_flush_gpu_tlb`, which uses **engine 17**, "Use register 17 for GART" (`gmc_v10_0.c:241-242`), through the KIQ. Bit 17 lies outside the 0x1FFF3 bitmap, so it is the GART's engine, shared only with the kernel's own GART flushes and serialized by the KIQ's `ring_lock`.
  - More rings can hold more of the VM's VMIDs at once. The worker's loop is bounded by the GFX hub's VMIDs, 1-7 (`num_ids = first_kfd_vmid` = 8, `amdgpu_ids.c:661`, `gmc_v10_0.c:871`): at most 7 KIQ flushes per pass.
- **0008 and num_kcq=11:** nothing. 0008's code (`bo_update`'s skip, the pending lists, `defer_safe`, the cut rule) touches no ring, scheduler or VMID state. Its only GPU work is 0007's flush, as above.
- **Build:** `kit/x443w.sh`. `PATCH="0001 0003 0006 0007 0008"` into `~/bc5-work/exp0443/pin735-k11-0008`, then the trim, then pin-once's check with `compute_pin=1 num_kcq=11 bc5_vm_nohole=0`. The tools are the existing builds.
- **Sheet:** `kit/RUNSHEET-k11-0008.txt`.
  1. r3k11's boot checks: the desktop up, `num_kcq` 11, the 0003 self-test line "11 compute rings", KFD added, every counter 0.
  2. The ten indices by raw ioctls: pinwaitn2 map, wait and soak; eopwait2 on indices 6-9; cr443check.
  3. vmrepl at 3, then at 0.
  4. linewb in both arms.
  5. Only then a title.
- **It is a new module:** build only on the top's word, and boot only on the maintainer's.
- **Built 2026-11-27 09:30:47-09:35:55** (slot x443w, `~/bc5-work/exp0443/x443w-20261127`; the maintainer's word for the first boot came through the top the same morning).
  - Against the running kernel `7.3.5-ogc3.1.fc45` (vermagic; the recorded 7.3.4 is out of date).
  - Patches as applied: 0001 `c4e7133c`, 0003 `4fa2fd99`, 0006 `7e8e304e`, 0007 `e817d5b5`, 0008 `a88d73d5`.
  - build-pin: ALL CHECKS PASSED. The parameters are the installed ones plus `compute_pin`, `bc5_vm_nohole` and its seven counters.
  - **PIN `45644fd523cdc20214c3b7b37f2dd4ae`** (`pin735-k11-0008/amdgpu-pin.ko`). The trim freed 5.5 GB, leaving 92 MB.
  - pin-once's check as the user: no refusal, two root-only files unread (grub.cfg, grubenv). The sheet's step (1) runs it again with sudo.
- **Indices 0-6 on this boot** (sheet step 6): a title using only indices 0-6 through libdrm may run as it is.
  - With `compute_pin=1` the index i takes the normal ring (i % R) + 1 (§17). R = 10 here, so 0-6 take rings 1-7, as on the 0001/0008 boots, and libdrm's ring > 7 refusal is never reached.
  - First check that the build's start-up line reports its ring count from `available_rings` 0x7ff without an error.

**2. For exp 0439: what its private build must do to use indices 8 and 9** (README §29, `kit/cr443-backend.patch` `f9115d2f` against exp 0446's s3 backend, `kit/cr443-NOTES.txt`):
- **Ring count at run time** (`Device::open`): `available_rings` from `amdgpu_query_hw_ip_info(dev, AMDGPU_HW_IP_COMPUTE, 0, &info)`, and `compute_pin` from `/sys/module/amdgpu/parameters/compute_pin`.
  - The count is `n = compute_pin == 1 ? popcount(available_rings) - 1 : min(popcount, 4)`, i.e. 10 at num_kcq=11.
  - The raw path is taken when `popcount > 8`, because libdrm 2.4.134's `amdgpu_cs_submit_one`, `amdgpu_cs_query_fence_status` and `amdgpu_cs_wait_fences` refuse ring > 7 (objdump on the box).
- **Submit:** replace `amdgpu_cs_submit(ctx, 0, &req, 1)` (s3 `direct.cpp:1801`) by `amdgpu_cs_submit_raw(dev, ctx, bo_list, nchunks, chunks, &seq)`.
  - One `AMDGPU_CHUNK_ID_IB` chunk per IB: `struct drm_amdgpu_cs_chunk_ib {flags, va_start, ib_bytes, ip_type, ring}`.
  - When the job has dependencies, one `AMDGPU_CHUNK_ID_DEPENDENCIES` chunk, each entry from `amdgpu_cs_chunk_fence_to_dep(&fence, &dep)`.
  - The BO list stays the libdrm handle (`amdgpu_cs_submit_raw` takes it).
- **Wait:** replace `amdgpu_cs_query_fence_status` (s3 `direct.cpp:1826`, `:1883`, `:1899`) with `DRM_IOCTL_AMDGPU_WAIT_CS`: `union drm_amdgpu_wait_cs {in.handle = seq, in.ip_type, in.ring, in.ctx_id, in.timeout}`.
  - `in.timeout` is an absolute `CLOCK_MONOTONIC` time in ns; `AMDGPU_TIMEOUT_INFINITE` passes through. `out.status` 1 = still busy.
  - The context's kernel id comes from `amdgpu_cs_chunk_fence_to_dep`, which copies `context->id` into the dep. libdrm has no other accessor.
- **Sizes:**
  - `kComputeRings` becomes a compile-time maximum of 16 (`direct.hpp:24`).
  - Slot pools: 24 per ring (`kSlots = 32 + 24 × 16`; rings 0-3 keep today's VAs).
  - The slot prealloc covers only the rings in use (128 slots at 4, 272 at 10).
  - The ring bound is `ring < n` (`direct.cpp:1233`); the GFX job's ring dependencies and `wait_idle` loop over `n`.
  - Host: `w428_rings()` clamps `BC5_DIRECT_ACB_RINGS` to `Device::compute_rings()` (`kit/cr443-host.patch` `0fee221d`).
- **Check:** `cr443check` on a k11 boot should print "compute indices 10, submit path raw ioctls" and PASS; on stock "4, libdrm" (the regression check of the libdrm path).

**3. The exit path seen from the kernel** (design note).
- **Who decides "reset succeeded" or "failed":** `amdgpu_job_timedout` (`amdgpu_job.c:88-`) first tries `amdgpu_ring_soft_recovery`, which kills the VMID's waves, then the ring's own reset.
  - **A compute ring:** `gfx_v10_0_reset_kcq` (`gfx_v10_0.c:9584-`) sends the KIQ an UNMAP_QUEUES with `RESET_QUEUES` for that HQD, then polls `CP_HQD_ACTIVE` bit 0 for up to `usec_timeout`, then re-maps the queue (MAP_QUEUES). Finally `amdgpu_ring_reset_helper_end` runs a ring test (`amdgpu_ring.c:928`): a NOP and a fence that must come back.
  - **The GFX ring:** `gfx_v10_0_reset_kgq` (`:9517-`) writes `CP_VMID_RESET` for the job's VMID and queue through the KIQ, waits for it to clear, and ring-tests in the same way.
  - "Succeeded" = the HQD left ACTIVE in time and the ring test came back. "Failed" = either did not, and the driver then goes to a full adapter reset, which on this box ends in gpu-watch's crash.
- **Inference, why the two cases differ:**
  - A queue standing in WAIT_REG_MEM with no waves (this morning's pa, k9e's end) dequeues at once, so the reset succeeds.
  - In k6aR and k6v a page fault had halted waves (no XNACK: FATAL_HALT, §24). An HQD with halted waves of a faulting dispatch does not leave ACTIVE until those waves are gone, and soft recovery's kill did not clear them, so the reset failed.
  - TODO(verify) with `CP_HQD_ACTIVE` and `SQ_WAVE` status in the next failed reset's dump.
- **Dropping a standing wait cheaply at process exit:**
  - The entity kill in `amdgpu_flush` (`drm_sched_entity_flush`, `scheduler/sched_entity.c:351-377`) only drops jobs still queued in the entity. Jobs already on the hardware run until their fence or the 10-s timeout, and the exit waits on them (k9e: quit at 08:03:40, timeouts at 08:03:49.84, exit at 08:03:50).
  - **Cheap design:** at the file's flush, after the entity flush, look on each ring's `pending_list` (under `job_list_lock`) for jobs of the exiting VM (`job->vm == vm`). Give them a short grace (a parameter, say 200 ms), then call `drm_sched_fault(&ring->sched)`. That starts the ring's existing timeout handler at once: soft recovery, then the per-queue reset above.
  - It changes *when* the reset runs, not *what* it does: its success has the same conditions as a timeout, and it saves up to 10 s per exit.
  - **Cost:** a list walk per ring at exit, and one reset per standing queue.
  - **Risk:** a reset that fails, which fails the same way after 10 s anyway.
  - Off by default; for a later patch only if exp 0439's exit path keeps leaving standing jobs.

### 33.37 The combined module's first boot (k11v8); linewb does not step back; what a patch series still needs

**1. First boot, 2026-11-27 09:42:46-09:49:19** (the top's run of `kit/RUNSHEET-k11-0008.txt`; records `~/bc5-work/exp0443/k11v8-20261127`; PIN `45644fd5`).
- **Step 2, the boot:**
  - compute_pin 1, num_kcq 11, nohole 0, and the module's md5 = the PIN;
  - "BC5 0003: doorbell self-test passed: 11 compute rings, each moved only itself", and KFD added;
  - no bad line, only the two known WARNINGs, Plasma up;
  - 11 "ring comp … uses VM inv eng" lines and 15 rings in fence_info; every counter 0.
- **Step 3, raw ioctls:**
  - pinwaitn2: map PASS (10 jobs, "11 rings, 10 normal-priority indices"), wait PASS (5 waiters on 5-9, 0 early, late or stuck), soak 3,000 PASS;
  - eopwait2 on 6-9: LANDED, PASS;
  - cr443check: "compute indices 10, submit path raw ioctls", sync and async 10/0/0, deps 0/0, PASS.
- **Step 4, vmrepl at 3:**
  - PASS: cover, hazard, import ("pending 1, skipped 1") and chain ("pending 2, skipped 3");
  - HELD: drop, unmapdef, cutdef and pair; exit rc 0;
  - unres: "REFUSED: amdgpu_bo_import of the userptr's handle: -1 (Operation not permitted)". That is a test limit (§33.33): the kernel will not hand out a handle to a userptr BO for import.
- **Step 4, vmrepl at 0:** cover, hazard and import HELD; split PASS. Holds and pending were 0 after every run; at the end, flushes 4, released 2, remainder 1 (cutdef), skipped 6.
- **Step 5, linewb:** 2,000 iterations in each arm, 0 decreases of line+0 and 0 CPU releases, rc 0 (default 114 ms, 2,130,204 samples; uc 106 ms, 2,113,067 samples). See 2.
- **Step 6, a title:** exp 0439's priv102 normal, arm U, at 3, with 7 pinned rings, as the sheet expected.
  - 180 s, 0 stalls, 4,019 flips at 170 s, a clean exit, no kernel line.
  - Counters afterwards: flushes 45,728; holds, pending and native 0; remainder 1.
  - The trace is `trace/trace-000.txt` (0 LOST).
- **Not exercised:** indices 7-9 under a title; the cut path under a title; a title at 0-2 on this build; a long play.

**2. Why linewb cannot step back, and what would make its line stale.**
- **Every write to line+0 in linewb goes the same way:** W's RELEASE_MEM through TC_L2, with increasing values.
  - The CPU only reads line+0, and the safety write never fired (0 CPU releases).
  - With one writer through one cache, every copy of the line that GL2 holds is the newest. A writeback, whole or byte-masked, can only write the newest value or one already overtaken in GL2, never an older value over a newer one in memory.
  - So the test, as built, cannot show the mechanism, whatever the mapping. The two arms differ only in where the reader looks.
- **What the reading needs:** a second writer of line+0 that bypasses GL2, landing between GL2 taking the line and GL2 writing it back.
  - That writer can be a CPU store or a UC write from another queue.
  - Only if GL2 writes back the whole 64-byte line does a write through GL2 to a *neighbour* (line+0x20) carry GL2's old line+0 back over the newer bypassing value.
  - TODO(verify): whether gfx10's GL2 writes back dirty bytes only or whole lines. No public source is in hand. If writeback is byte-masked, the reading fails as stated, because a write to line+0x20 cannot carry line+0.
- **The title has such a second writer.**
  - BC5's host writes labels from the CPU: a label preset to busy at the writer's submit (exp 0430; TODO(verify) which of its parts is still in the shared build), the CPU's own releases, and resets of labels on reuse.
  - The step comes once, at the film-to-load change (lp439, about 20.8 s). That fits a first use: a label page newly taken into GL2 through a cached access, by a CP read, a shader, or the WAIT_REG_MEM's ME poll, with a CPU store to the same line landing before that line's writeback.
- **The test arm that would decide it** (not built; it needs the top's word for a GPU test):
  - W writes only line+0x20 through TC_L2 (n), so GL2 holds the line.
  - Then the CPU stores n to line+0 through a UC mapping of the same BO.
  - Then W's ACQUIRE_MEM with GL2_WB.
  - Decreases there with the default mapping prove the whole-line writeback. None prove byte-masked writeback, and the title's step would then be an ordering race between two writers of line+0 (for example the CPU preset against a late RELEASE_MEM), not a cache effect.
  - A second variant puts a WRITE_DATA from P on another ring (DST_SEL memory, UC) as the bypassing writer, in place of the CPU.
- **The title-side result stands** without the test: 0 backward steps at UC off in six pinned runs.

**3. Before the patches could be offered as a series** (an upstream reader's view; none of this changes the module that runs here):
- **The parameters:**
  - The `bc5_*` names, and the seven counters as module parameters, would be rejected.
  - Behaviour switches do not go in module parameters: compute_pin and nohole would become a per-context or per-VM flag through the uapi (a ctx-op flag, or a GEM_VA flag next to `AMDGPU_VM_DELAY_UPDATE`), with libdrm support.
  - The counters belong in debugfs or tracepoints.
- **0003:**
  - The file name says "32 compute rings", but the code gives 11.
  - The boot-time doorbell self-test is debug code.
  - Raising num_kcq past 8 has to be argued against the KFD's queue share and the inv engine budget (§33.36).
- **0006-0008, the semantics:**
  - After a REPLACE returns, the GPU may still see the old BO until the new one is resident. That changes the ioctl's contract, so it must be opt-in per call.
  - The argument why the hold is safe has to be in the commit message: the holds keep the old BO alive, same process, and defer_safe excludes swappable BOs.
- **0007:** the worker-driven KIQ flush on engine 17 has to be justified against the existing `amdgpu_vm_tlb_flush` paths.
- **0008:** the cut rule and the 2-MiB split are only lightly tested (remainder 1 in a test, 0-2 per run in the title).
- **Form:**
  - Rebase onto drm-misc-next or amd-staging-drm-next, not the distribution kernel.
  - checkpatch, Signed-off-by, one change per patch, no "BC5" in comments, and IGT tests in place of vmrepl, pinwaitn2 and cr443check.
- **Provenance:** every hardware fact in the messages needs its cited source (README §33.36's citations hold for the code paths).

**4. pt443 and cut443 over both traces** (slot x443t, `~/bc5-work/exp0443/x443t-20261127b`; the first attempt at 09:57:04 was cut off at once by the top's reboot, rc 129, with nothing written).
- **k10-20261127** (0008 at 3, the pinned lean run of 09:36):
  - 985,306 events.
  - 0 updates without VALID but with R/W/X set.
  - Fragment ≥ 9: 3,522.
  - 30,322 REPLACE/CLEAR pieces, 27,438 of them covers.
  - 0 cuts of a mapping with a VALID fragment-9 write.
  - User jobs held on a page-table fence: 10, none longer than 50 ms.
  - One group: at t 225.4, 1,023 page-table jobs of bc5-ring ran 5,220.9 ms after their user dependency. This run is the one with the stall: at 09:40:22, comp_1.1.0 and gfx_0.0.0 timed out and both resets succeeded (`kernel-run.txt`). The counters went from 3 to 0 at 09:41:19.
  - So the page-table jobs waited behind the stuck compute job, not the reverse. The stall is a GPU wait that was never met, not a VM-clear wait.
- **k11v8-20261127** (the combined module at 3, the title run):
  - 978,139 events.
  - 0 updates without VALID but with R/W/X set.
  - Fragment ≥ 9: 2,086.
  - 30,913 pieces, 27,396 of them covers.
  - 0 cuts with fragment 9.
  - 9 user jobs held, none longer than 50 ms.
  - Every page-table job with a user dependency ran within 2.9 ms; at the exit (t 292.3, bc5-pl-exit, 68 jobs) they ran at once.
- **Both traces are compressed** (`trace-000.txt.zst`, 10.2 and 10.1 MB).

### 33.38 The stall's label line: what the sources say, and linewb2 to decide it

**The record (the top, from exp 0439's `heads.txt`, run LUt3; the ten-ring module at 3, labels mapped with the default MTYPE).**
- Four heads stood in a cycle.
  - The dcb waits for `0x20000081c0` == 0xeab (it reads 0xeaa); its writer is q40's acb.
  - q40 waits for `0x2000008020` == 0xa15 (it reads 0xa14).
  - q24 waits for `0x2000008000` == 0xeac (it reads 0xeab).
  - q16 waits on another of the dcb's labels.
- The dcb writes all three labels the acbs wait for. Its root RELEASE_MEM of `0x2000008000` (BOTTOM_OF_PIPE_TS, DST_SEL TC_L2, 64-bit) precedes every piece, so it had executed; `0x2000008020` lies in the same 64-byte line.
- Both words read old from the CPU and from the compute rings' pollers.
- **The top's reading:** the release leaves the new line in GL2 until a write-back. In most frames a later ACQUIRE_MEM with GL2_WB flushes it in time; here the dcb reached a wait first.

**What the sources say.** The kernel sources are the box kernel's amdgpu (7.3.x), as used for the pin builds; Mesa is `refs/mesa_mesa` at `ab2374a`.
- **RELEASE_MEM:**
  - DST_SEL is 2 bits at 16: 0 = MC, 1 = TC/L2 (`nvd.h:387-390`; Mesa `sid.h:158-160` `EOP_DST_SEL_MEM 0`, `EOP_DST_SEL_TC_L2 1`).
  - Its CACHE_POLICY is 2 bits at 25: 0 LRU, 1 stream, 2 NOA, 3 bypass (`nvd.h:367-372`). The release's own GCR bits (GL2_WB at 21, GL2_RANGE at 17, SEQ at 22) are at `nvd.h:357-366`.
  - The sources name the values only. What TC/L2 does to the data path, and whether GL2 holds it until a write-back, is inference: TODO(verify).
- **What the two drivers use for a label another ring polls:**
  - The kernel's own fence on gfx10 (`gfx_v10_0.c:8877-8905`) is a RELEASE_MEM with DST_SEL 0 (dword 2 carries no DST_SEL), CACHE_POLICY 3, and GL2_WB + GLM_WB/INV with SEQ.
  - Its pipeline sync polls that fence with a plain memory WAIT_REG_MEM (`:8910-8917`).
  - Mesa's RADV writes its cross-queue gang semaphore with `EOP_DST_SEL_MEM` (`radv_queue.c:1468`, `radv_cmd_buffer.c:2034`).
  - Mesa never emits `EOP_DST_SEL_TC_L2`: it is only defined (grep over `src/`).
  - So neither driver publishes a cross-queue label through TC_L2 without a write-back.
- **WAIT_REG_MEM:**
  - It has OPERATION (2 bits at 6: 0 wait, 1 write-wait-write, 3 WAIT_MEM_PREEMPTABLE) and, on gfx10, CACHE_POLICY (2 bits at 25: LRU, stream, NOA, bypass; `nvd.h:176-216`).
  - On GFX8, RADV sets `WAIT_REG_MEM_UNCACHED_VI_MEC` (bit 10, `sid.h:96`) for a compute (MEC) wait (`radv_cmd_buffer.c:2081-2082`, `radv_queue.c:1440-1441`, `:1462-1463`). On GFX9+ it sets OPERATION 3 instead and no cache bit.
  - **Source:** a field selects the poll's cache policy, and the default 0 is LRU.
  - **Inference, not source:** an LRU poll reads through GL2. If GL2 were the only copy for every GPU client, a TC_L2 release would be visible to the poller even without a write-back, and the title's pollers would not have read old. Either the poller's read does not see GL2's line (the MEC's own path, as the GFX8 bit suggests for that generation), or the release had not yet written. linewb2 separates the two.
- **The default MTYPE** for a GTT mapping on gfx10 is NC (`gmc_v10_0.c:488-492`: DEFAULT and NC both map to MTYPE_NC). The title's labels are therefore cached in GL2 and not coherent with the CPU until a write-back. That is why the CPU read old, and it is source, not inference.
- **ACQUIRE_MEM:**
  - Its GCR_CNTL has GL2_RANGE (2 bits at 11: 0 all, 1 vol, 2 range, 3 first-last) and GL2_WB (bit 15) (`nvd.h:447-501`).
  - The kernel and Mesa only ever emit it with the full range (`gfx_v10_0.c:9635-9656`, Mesa `ac_cmdbuf_cp.c:419-429`).
  - CP_COHER_BASE/SIZE units for a ranged one: TODO(verify), taken as 256 bytes in linewb2.

**linewb2** (`kit/linewb2.c`, sheet `kit/RUNSHEET-linewb2.txt`, slot `kit/x443u.sh`: build and dry runs, CPU only).
- **One iteration:**
  - W (the GFX ring) releases n to line+0 exactly as the title does, then stands in a WAIT_REG_MEM on a UC ack.
  - P (a pinned compute ring) waits for line+0 == n, then writes the ack.
  - There is no write-back unless an arm adds one.
- **Arms:** mapping default or UC; the release's DST_SEL tcl2 or mem and its cache policy; after the release none, a ranged GL2_WB, GL2_WB alone, or the title's full 0xc3e1; P's poll with cache policy bypass or OPERATION 3.
- **The CPU's view:** it records when memory first shows n, relative to P's ack.
- **Safety:**
  1. After 1 s without an ack, a TIMEOUT is counted and the CPU writes n through memory.
  2. After 1 s more, the CPU writes the ack itself (FORCED), and a GFX rescue job follows W: the full ACQUIRE_MEM, then WRITE_DATA n with cache policy bypass.
  3. A job still not done 2 s later is STUCK (exit 3, R55).
  - 20 TIMEOUTs end an arm.

### 33.39 linewb2's result (11:15), RELEASE_MEM's cache policy in the sources, and the next two tests

**The run** (the top's, on the ten-ring module at 3, 11:14; `~/bc5-work/exp0443/lw2-20261127-1115/`; the figures are the top's reading).
- **Every arm:** 200 of 200 iterations were acked by P alone, 0 TIMEOUTs, with a median ack of 0.042-0.045 ms. A compute poller therefore sees a TC_L2 release with no write-back (a1), and the stall reading of §33.38 is not reproduced title-free.
- **The CPU's view of memory** ("before the ack" / "not even then"):

  | Arm | Before the ack | Not even then | Note |
  |---|---|---|---|
  | a1 | — | 200 | |
  | a2 (UC) | 200 | — | 0.011 ms |
  | b-mem | — | 200 | |
  | b-pol3 | 200 | — | 0.010 ms |
  | c-range | 1 | 199 | |
  | c-gl2wb | 4 | 196 | |
  | c-title | 2 | 198 | |
  | d-pollpol3 | 1 | 199 | |
  | d-pollop3 | 0 | 200 | |

**The top's three consequences, checked:**
1. **The CPU's view is controlled by the release's CACHE_POLICY, not DST_SEL.** Agreed for the CPU's view: b-mem against b-pol3. For the GPU pollers nothing was needed in any arm. So exp 0439's priv106 (DST_SEL MEM) changes neither view on this evidence. It is not proven harmless: the title's own pattern (several labels in one line, several writers) is linewb3's question.
2. **heads.txt's values are the CPU's view on an NC mapping, so they are blind.** Agreed. The default MTYPE is NC (`gmc_v10_0.c:488-492`), and a1 shows the CPU never sees a policy-0 release before a later write-back. The "cycle" must be re-read from the pollers' side or the hardware's (the top's umr helper v5).
3. **The c arms:** agreed that it is unknown which of the two it is. One inference narrows it:
   - The ACQUIRE_MEM in W is processed by the ME right after the RELEASE_MEM is *issued*.
   - A BOTTOM_OF_PIPE_TS release writes its data only when the event leaves the pipe, and nothing in W waits for that.
   - So the write-back most likely ran *before* the data write. The rare "before the ack" hits fit an occasional ordering in which the data write came first.
   - The kernel avoids this by putting the write-back in the release itself with SEQ (below). Arm e-gcr tests that.
   - TODO(verify): whether ACQUIRE_MEM waits for prior EOP events (no source in hand).

**RELEASE_MEM's CACHE_POLICY in the sources:**
- **The field:** dw1 bits 25-26, "0 lru, 1 stream, 2 noa, 3 bypass" (`nvd.h:367-372`). The GCR bits are also in dw1: GLM_WB 12, GLM_INV 13, GLV_INV 14, GL1_INV 15, GL2_US 16, GL2_RANGE 17, GL2_DISCARD 19, GL2_INV 20, GL2_WB 21, SEQ 22 (`nvd.h:357-366`).
- **The kernel's gfx10 fence** (`gfx_v10_0.c:8877-8905`): dw1 = SEQ | GL2_WB | GLM_INV | GLM_WB | CACHE_POLICY(3) | EVENT_TYPE(CACHE_FLUSH_AND_INV_TS_EVENT) | EVENT_INDEX(5). dw2 = DATA_SEL and INT_SEL only (DST_SEL 0).
  - It sets the GCR bits in dw1. The title's dw1 0x528 sets none (BOTTOM_OF_PIPE_TS, index 5, policy 0).
  - The fence address is in the driver's write-back page, which the GART maps UC (`gmc_v10_0.c:738`; TODO(verify) that the fence page is GART-mapped on this path).
  - So the kernel uses all three at once: bypass policy, a write-back in the release, and a UC page.
- **RADV** (Mesa `ac_cmdbuf_cp.c:472-519`, `ac_emit_cp_release_mem`):
  - dw1 = event type, index and the caller's GCR flags, with **no CACHE_POLICY** (0). dw2 = `EOP_DST_SEL` (MEM in every caller found), INT_SEL and DATA_SEL.
  - Where it needs a write-back before another engine reads, it passes GL2_WB in the release (`radv_cmd_buffer.c:2021-2025`, the ACE fence for the transfer queue: "Wait for L2 cache writeback on ACE because it isn't coherent with SDMA").
  - So RADV relies on the write-back in the release, not on the policy.

**The next tests** (`kit/RUNSHEET-linewb3.txt`; slot `kit/x443x.sh`, CPU only, to build after the top's stock notice):
- **linewb2 v2:**
  - After the ack, memory is re-read at +1 ms and at +10 ms, after W's fence, and after a separate GFX job with the title's full ACQUIRE_MEM. A new line gives the first stage at which memory showed n.
  - Arm `--relgcr` puts the kernel fence's GCR bits (SEQ | GL2_WB | GLM_INV | GLM_WB) in the title's release.
- **linewb3, the mixed-path hazard:** A = line+0 is released with policy 3; B = line+0x20 goes through GL2. The modes are:
  - rel: B by a policy-0 RELEASE_MEM in the same job, order ba or ab;
  - wd: B by a policy-0 WRITE_DATA;
  - ring: B by a compute job on another ring, with no order;
  - cpu (the reverse): A through GL2 and the CPU writing B; a poller waits for B, then the write-back runs.
- **After each iteration** a full ACQUIRE_MEM forces the write-back. The CPU then checks A (a STEP BACK) and B (DESTROYED or not written back), and a poller must see the word.
- **The CPU samples A throughout** for decreases.
- **Safety:** a poller not done in 1 s gets a GFX rescue write (full ACQUIRE_MEM, WRITE_DATA policy 3, full ACQUIRE_MEM); still not done after 2 s more is STUCK (R55).

### 33.40 Mapping types (MTYPE) on gfx10: sources, and the tests per type

**Why now** (the top, 11:30):
- priv106 lean with DST_SEL MEM stalled at 171 s (LUu11), so the change is a no-op, as linewb2 predicted.
- The hardware's own record (`~/bc5-work/exp0443/stall-20261127/`, from the umr watcher) places the compute rings far from where the CPU-view record had them.
- The title's game-main spins on timed loops (rdtsc) over GPU-written words.
- **The hypothesis:** BC5's NC mappings hide GPU writes from the CPU until the title's next write-back. The mapping type is therefore the main question.

**What the kernel does with each type** (the box kernel's amdgpu source).
- **uapi** (`include/uapi/drm/amdgpu_drm.h:889-902`), bits 5-8 of the VA flags:
  - DEFAULT 0 ("Recommended for newer ASICs");
  - NC 1 ("Non Coherent");
  - WC 2 ("Write Combine");
  - CC 3 ("Cache Coherent");
  - UC 4 ("UnCached");
  - RW 5 ("Read Write").
- **gfx10's translation** (`gmc_v10_0.c:488-503`, `gmc_v10_0_get_vm_pte`):

  | Requested | PTE MTYPE |
  |---|---|
  | DEFAULT | MTYPE_NC |
  | NC | MTYPE_NC |
  | any other value, **RW included** | MTYPE_NC |
  | WC | MTYPE_WC |
  | CC | MTYPE_CC |
  | UC | MTYPE_UC |

  The MTYPE lands in PTE bits 48-50 (`amdgpu_vm.h:114-118`).
- **Nothing is refused.** The whole mask is a valid flag (`amdgpu_gem.c:862`), and RW and 6-15 silently become NC on gfx10.
- **Overrides:** a BO created with `AMDGPU_GEM_CREATE_COHERENT`, `EXT_COHERENT` or `UNCACHED` is forced to UC whatever was asked (`gmc_v10_0.c:518-520`; uapi `amdgpu_drm.h:164-183`).
- **Snooping is separate from MTYPE.**
  - A GTT page of a BO whose TTM caching is `ttm_cached` gets `AMDGPU_PTE_SYSTEM | AMDGPU_PTE_SNOOPED` (`amdgpu_ttm.c:1447-1455`).
  - A GTT BO is `ttm_cached` unless created with `AMDGPU_GEM_CREATE_CPU_GTT_USWC` (`amdgpu_ttm.c:1212-1215`).
  - So the GPU's own memory accesses to these pages are snooped against the CPU's caches. The CPU-visibility question is about **GL2**, which MTYPE controls: an NC line written through GL2 stays there until a write-back.
- **What CC means:**
  - The kernel's only statement on gfx9/APU is the old ATC default PTE: `SYSTEM | SNOOPED | ... | MTYPE_VG10(MTYPE_CC)` (`amdgpu_vm.h:106-111`), the IOMMUv2 (APU) path.
  - The `mtype_local` parameter's text (`amdgpu_drv.c:844`, for local memory on later chips) lists RW, NC and CC.
  - TODO(verify): what MTYPE_CC does in gfx10's GL2, in particular whether a CC write is kept coherent with memory, by write-through or by probes from the CPU side. Whether the BC-250 counts as an APU in amdgpu's sense (`AMD_IS_APU`) is also TODO(verify). I have no public AMD document for gfx10 MTYPE semantics in hand.
- **The console's coherent and non-coherent memory types:** I have no public source in hand. TODO(verify), and per the hard rules, nothing from SDK material.

**The tests** (slot `kit/x443x.sh`, 11:35, built and dry-run; binaries in `~/bc5-work/exp0443/x443x-20261127/`: linewb2 `da7be1a1`, linewb3 `04834e0c`, mtcost `b9fe58e5`; sheet `kit/RUNSHEET-linewb3.txt`):
- **linewb2 and linewb3** take `--mtype default|uc|nc|wc|cc|rw`.
- **The sheet:**
  1. Memory's first view of a release, the a1 shape per type. NC and RW should behave as default.
  2. The mixed-path hazard per type: default, CC and UC, the last being the title's single 0x255 → 0x254 step under blanket UC.
  3. **mtcost**: one job takes the GPU clock, runs N pairs of WRITE_DATA (WR_CONFIRM) and a dependent COPY_DATA read-write over the buffer, then takes the clock again; the result is ns per pair, the median of 10 jobs. Default, UC, WC and CC are each measured on one line and on a 1-MiB buffer.
     - This is command-processor traffic only, not shader traffic.
     - With N = 2000 the 1-MiB case touches 2,000 lines (the source header's "16,384" is wrong).

### 33.41 The third ten-ring boot (11:49): what each mapping hides and for how long; the 11:21:45 stall; linewb2 --hold

**The run** (the top's, 11:48:52, nohole 3; every arm rc 0, no kernel line). Evidence `~/bc5-work/exp0443/lw3-20261127-1149/`, read in full by this session.
- **linewb2 v2, "memory first showed n"** (200 iterations each):

  | Arm | Before the ack | +1 ms |
  |---|---|---|
  | a1 | 0 | 200 |
  | t-nc | 0 | 200 |
  | t-rw | 1 | 199 |
  | t-wc | 2 | 198 |
  | b-mem | 1 | 199 |
  | e-gcr | 1 | 199 |
  | c-title | 1 | 199 |
  | t-uc | 200 | — |
  | t-cc | 200 | — |
  | b-pol3 | 200 | — |

  No iteration fell later than +1 ms; the before-the-ack cases took 0.008-0.011 ms. P acked alone in every iteration of every arm. Iterations on the arms that hid the release took about 1 ms each (209-211 ms per run, against 10-12 ms for the others), which is the +1 ms wait itself.
- **linewb3:** nothing seen in all nine arms: 0 step backs, decreases, poller timeouts, destroyed CPU writes, blind polls and cached words not written back. The arms were rel ba/ab, wd and ring on default; rel on CC and UC; cpu on default, CC and UC. The cpu arms ran 30 iterations. The mixed-path hazard did not appear, under UC or CC either.
- **mtcost** (CP traffic only, ns per WRITE_DATA + dependent COPY_DATA pair, median of 10 jobs):

  | Mapping | 64 B | 1 MiB |
  |---|---|---|
  | default | 340.7 | 414.6 |
  | wc | 340.6 | 414.5 |
  | uc | 604.6 | 614.9 |
  | cc | 619.5 | 619.4 |

  CC costs what UC costs, about 1.8× default on one line.
- **The title** (the top): priv107 lean on stock with CC on every guest mapping plus the release policy ran at 11.73 flips/s, against 15.4-16.3. A blanket CC is expensive, as mtcost predicts.

**What the run settles:**
1. **NC, RW and WC behave as default**, as the kernel's translation says (§33.40). WC changes nothing for GL2 on this path.
2. **The release's own GCR bits do not publish its data.** e-gcr (SEQ | GL2_WB | GLM_INV | GLM_WB in the title's release) shows what a1 shows.
   - Inference: a RELEASE_MEM performs its cache actions at the event, *before* its data write, and the data write through TC_L2 with policy 0 then lands in GL2.
   - That is why the kernel's fence also sets CACHE_POLICY 3 on the data (`gfx_v10_0.c:8884-8890`).
   - This corrects §33.39's guess that e-gcr would order the write-back after the data.
3. **What makes memory show n within 1 ms on an idle GPU** is most likely W's end. Every amdgpu job ends with the kernel's fence RELEASE_MEM carrying GL2_WB (`gfx_v10_0.c:8877-8905`), and W ends right after P's ack.
   - That is an inference.
   - The --hold variant below tests it.
   - If it holds, inside one long job (the title's dcb runs tens of ms after a release) nothing writes the line back before the dcb's next write-back that runs after the data write.

**The stall of 11:21:45, as exp 0439 decoded it** (relayed by the top; evidence `~/bc5-work/exp0443/stall-20261127/`, `stall-112145.txt`, heads and kernel log; the hardware positions are from the umr watcher):
- The dcb D stood at piece p91 + 18, waiting for q24's release.
- q24 stood at dword 3542, waiting for a write by the *next* dcb.
- game-main never submitted the next dcb.
- No release was stuck.
- So the cycle ran through the title's CPU and never closed on the GPU: game-main did not submit, which fits the top's spin-loop hypothesis (game-main's three hot spots are timed spins on GPU-written words; one has a direct-memory address and a counter in its registers). If the words game-main spins on are written by policy-0 releases into NC mappings, the CPU does not see them until a write-back after the data. That would be the stall's mechanism. Not yet shown: which word game-main waits for, and who writes it.

**linewb2 --hold MS** (`kit/linewb2.c`; slot `kit/x443y.sh`; sheet `kit/RUNSHEET-hold.txt`):
- **How it works:** after P's ack, W waits for a second ack (ack + 0x40) that the CPU writes MS later. W's job, and the kernel's fence after it, cannot end before then, and the CPU samples line+0 throughout.
- **The new stage:** "during the N-ms hold (W still running)", with the median time after the ack.
- **The sheet:**
  - default at 20 and at 50 ms;
  - `--relgcr` and `--wb title` at 20 ms;
  - controls: policy 3, and CC.

### 33.42 One word, two paths: a bypass release under a word written through GL2 (the stall of 11:53:50); linewb4

**The record** (the top: priv107 lean with CACHE_POLICY 3 on every data-writing RELEASE_MEM stalled 4.7 s after start; `~/bc5-work/exp0443/stall-20261127c/stall-115350.txt`, fault record 20261127-115352):
- CP_EOP_DONE_ADDR was 0x20_1037c448 with DATA 1.
- The dcb stood at a WAIT_REG_MEM == 1 on that very word, right after its own RELEASE_MEM. The ME history, newest first, is c0053c00 then c0064900.
- Two compute pollers stood on other "done" words of the same dcb.
- **The title's pattern per word:** WRITE_DATA 0 (policy 0, through GL2), later RELEASE_MEM 1. With the release bypassing GL2, the cached 0 stays in GL2, and every poller, which reads through GL2 (§33.39), reads it.
- linewb3 missed this because its A and B were *different* words of one line.
- **The CC arm of the title:** 16.28 flips/s with every frame 66.65 ms, against 22.2 flips/s and 50 ms with neither: CC is costly on the GPU side, as mtcost said.

**linewb4** (`kit/linewb4.c`; slot `kit/x443z.sh`; sheet `kit/RUNSHEET-sameword.txt`; not built yet, the box went to the top's pinned boot at 11:58):
- **`--mode same`:** W (GFX) writes A = 0 with policy 0, releases A = n with the title's RELEASE_MEM (`--relpol`), then waits for A == n itself, as the title's dcb does. A compute poller waits for A == n too.
  - A side not acked within 1 s is BLIND.
  - The rescue is a WRITE_DATA of n with policy 0 on compute index 1, through GL2 where the pollers read.
  - The arm stops after 5 blind sides.
  - Arms: default with policy 0 (control), CC and UC with policy 3, and default with policy 3 last (the expected blind case).
- **`--mode remap`:** the 0x255 → 0x254 family.
  1. Write A = 2n-1 through GL2 under the default mapping.
  2. REPLACE the VA with the same BO as UC (or CC).
  3. Write A = 2n through the new mapping, then poll for 2n.
  4. Force a write-back, then read A from the CPU. 2n-1 is a STEP BACK: a line cached under the old mapping, written back over the newer write.
  5. REPLACE back to default.
  - The output records `bc5_vm_nohole`, because at 0 the stock clear job's fence carries a GL2 write-back.

### 33.43 The fourth ten-ring boot (11:59): the release reaches memory within microseconds; the mapping-type line refuted as a cause

**The run** (the top's, 11:58:28; all rc 0; `~/bc5-work/exp0443/lwh-20261127-1159/`).
- h-default, h-default50, h-gcr and h-title: "during the hold (W still running)" 100 of 100, a median of 0.002 ms after P's ack (max 0.009).
- h-pol3 and h-cc: 100 of 100 before the ack.
- **So:** memory shows a policy-0 TC_L2 release on a default mapping within microseconds of P's ack while W's job still runs. The "+1 ms" of 11:49 was only where the next sample stood, and §33.41's inference (that W's end-of-job fence publishes it) is **refuted**. On an idle GPU, title-free, the CPU's blindness on a default mapping lasts tens of microseconds.
- **Still open:** whether P's poll or P's WRITE_DATA triggers the write-back. linewb2 `--nop` (no P; W releases and stands 20 ms; the CPU alone samples from W's submit; built in slot x443z, 12:23, linewb2 `ebd798a3`) decides it, as item 2b of `kit/RUNSHEET-sameword.txt`.

**The mapping type as a cause of the cadence and the mid-run stall: refuted**, on two results:
1. The CPU's blindness lasts microseconds, not frames (above).
2. game-main's spin loops read only the title's own data: a TSC-rate word, a flag, and a counter advancing once a frame, most likely the flip count. It does not wait on a GPU-written word at all (the top's watch on the title).

The CC and policy-3 builds (priv107) cost the title fps: CC on every guest mapping gave 16.28 flips/s, 66.65-ms frames. The policy-3 build also stalled (§33.42).

**What stays from it:** the same-word hazard.
- The stall at 11:53:50 showed that a bypassing release over a copy cached in GL2 blinds GPU pollers.
- BC5 must never do that by accident. The soft CP's CPU writes are exactly such bypass writes when they hit a word GL2 holds.
- linewb4 (§33.42; built in x443z, `13ee8076`) and `kit/RUNSHEET-sameword.txt` (`31a40b92` on the box) are for a later pinned boot.

### 33.44 The ten-ring port for exp 0439

The patch exists and passed its title-free check on the combined module's first boot (§33.37: cr443check "compute indices 10, submit path raw ioctls", PASS).
- **What exp 0439 has to do:** carry it into its private tree. The description is `kit/PORT-10rings-0439.txt`, built on `kit/cr443-NOTES.txt`, `kit/cr443-backend.patch` `f9115d2f` and `kit/cr443-host.patch` `0fee221d`.
- **The rule:** n = compute_pin ? popcount(available_rings) − 1 : min(popcount, 4), and the raw path above 8 rings. It is decided at run time, with nothing per title.
- **Steps:** seven hunks.
- **Checks:**
  - cr443check on stock, 0001 and k11 (4/7/10 rings; libdrm, libdrm, raw);
  - the title on k11 at 3 with indices 7-9 in use;
  - the libdrm path's regression check on stock and 0001.
- **Not covered:** the cross-ring wait structure on rings 7-9 under the title, and a ring timeout on the raw path.

### 33.45 Study: the flip without Vulkan (direct display), what the kernel and the compositor can give the frame's latency chain

**Goal** (the top, from the maintainer's target): the frame is displayed directly, with no Vulkan in its path. This machine is always Linux on this hardware. Today BC5 presents through a Vulkan FIFO swapchain. The study is CPU only and design only.
- **Kernel sources:** the box kernel's DRM tree, as used for the pin builds.
- **Wayland protocols:** cited by their upstream file in wayland-protocols. TODO(verify) the versions installed on the box and which of them the running KWin advertises (`wayland-info` in the session), before any code.

**What a flip must deliver to the guest:**
- The PS5 title submits a flip, and later receives a flip event.
- BC5 has to put the guest's display buffer on screen at a vblank, and deliver the guest's flip event from **that vblank's real time**, not from a CPU wake-up.
- Two things decide latency:
  - how late before a vblank a buffer can still be latched (the deadline);
  - whether anything copies the buffer on the way (composition).

**Way 1: a Wayland client of KWin, with no Vulkan.** This keeps the desktop.
- **Buffer:**
  - The amdgpu BO of the guest's display buffer is exported as a dma-buf (`amdgpu_bo_export`, dma_buf_fd) and wrapped once per buffer in a `wl_buffer` through `zwp_linux_dmabuf_v1` (`unstable/linux-dmabuf/linux-dmabuf-unstable-v1.xml`), with format and modifier.
  - Version 4's feedback lists the formats and modifiers the compositor can **scan out**.
  - A fullscreen surface with a scanout-capable buffer lets KWin put it on the primary plane: direct scanout, no composition copy. TODO(verify) KWin's conditions on this box: fullscreen, no overlapping window, no effects.
- **Sync:**
  - `wp_linux_drm_syncobj_v1` (`staging/linux-drm-syncobj/`) gives the compositor an acquire timeline point, signalled by BC5's own GPU job through the amdgpu CS syncobj chunks. No CPU wait for the render is needed.
  - The release point says when the buffer may be rendered into again.
  - Without it, implicit sync on the dma-buf applies.
- **Pacing:**
  - `wp_fifo_v1` (`staging/fifo/`) gives FIFO semantics per surface without the client blocking.
  - `wp_commit_timing_v1` (`staging/commit-timing/`, `set_timestamp`) names the presentation time a commit targets.
  - Together they give "this buffer at that vblank".
- **Timing:**
  - `wp_presentation` (`stable/presentation-time/presentation-time.xml`) sends `presented(tv_sec, tv_nsec, refresh, seq, flags)` per commit. The time is when the frame turned to light, in the protocol's clock (`clock_id`; CLOCK_MONOTONIC on KWin is TODO(verify)).
  - The flags include `vsync`, `hw_clock`, `hw_completion` and `zero_copy`. `zero_copy` says whether the buffer was scanned out directly.
  - `discarded` reports a frame that never showed.
  - This is the guest's flip event, timed from the real vblank.
- **Cost:**
  - KWin latches its own atomic commit some time before the vblank. TODO(verify): KWin's latency setting and its predicted render time; the margin is about a millisecond or two, by inference.
  - A client commit after that latch waits a whole refresh.
  - With direct scanout there is no copy. Composited, there is one extra GPU pass (KWin's) per frame.
- **Tearing:** `wp_tearing_control_v1` (`staging/tearing-control/`) allows async flips for a surface. That is not wanted for console behaviour, which shows each frame at a vblank.

**Way 2: a DRM lease** (`wp_drm_lease_device_v1`, `staging/drm-lease/`; kernel `DRM_IOCTL_MODE_CREATE_LEASE`, `drm_lease.c:475`).
- The compositor hands a client the connector and CRTC to drive with KMS.
- Compositors offer it for connectors marked `non-desktop` (VR headsets; the connector property, `drm_connector.c:1895`). TODO(verify) that KWin leases only those.
- So it is not a way to the desktop's own monitor unless the maintainer declares that output non-desktop, which removes it from the desktop. **Not recommended.**

**Way 3: direct KMS, the compositor not in the path.** This gives up the desktop for the play.
- BC5 holds DRM master on the card node, which requires that no compositor holds it: a session without KWin, started for the play.
- **One atomic commit per flip:**
  - FB_ID on the primary plane: a framebuffer made once per display buffer from its GEM handle with `drmModeAddFB2WithModifiers`.
  - `IN_FENCE_FD` = the render job's sync_file (`drm_atomic_uapi.c:1353-1390`): the kernel waits for the GPU, BC5's CPU does not.
  - Flags `DRM_MODE_ATOMIC_NONBLOCK` (`drm_mode.h:1297`) and `DRM_MODE_PAGE_FLIP_EVENT` (`drm_mode.h:1099`).
- **The event:**
  - `struct drm_event_vblank {user_data, tv_sec, tv_usec, sequence, crtc_id}` (`drm.h:1412-1418`), CLOCK_MONOTONIC (`DRM_CAP_TIMESTAMP_MONOTONIC`, always 1 since 4.15, `drm.h:715-725`).
  - The time is the vblank's, computed from the scanout position (`drm_crtc_vblank_helper_get_vblank_timestamp`, `drm_vblank.c:860`). It is sent for the vblank the commit latched in (`drm_crtc_arm_vblank_event` and `drm_crtc_send_vblank_event`, `drm_vblank.c:1122-1160`).
- **A chosen vblank:**
  - `DRM_IOCTL_CRTC_QUEUE_SEQUENCE` (`drm.h:1052-1057`, `drm_vblank.c:2069`) gives an event at a target sequence, so BC5 can wake just before the vblank it aims at.
  - The legacy flip takes `DRM_MODE_PAGE_FLIP_TARGET_ABSOLUTE/RELATIVE` (`drm_mode.h:1117-1119`).
- **Adaptive sync** is the CRTC's `VRR_ENABLED` property (`drm_atomic_uapi.c:421`).
- **Cost:**
  - The deadline is the driver's own programming time before the vblank (amdgpu DC; TODO(verify) its margin).
  - There is no compositor latch and no copy.
  - It loses the desktop for the play.
- **Scanout format:** the display engine must accept the guest buffer's tiling. If it does not, BC5's own compute job detiles into a scanout-format buffer (one GPU pass, no Vulkan). Which of the guest's tile modes this chip's display engine scans out is TODO(verify), from the modifiers the plane's `IN_FORMATS` property lists.

**Comparison:**

| | Way 1 (Wayland, direct scanout) | Way 1 (composited) | Way 3 (KMS) |
|---|---|---|---|
| Copy | none | one GPU pass | none (or a detile) |
| Deadline | KWin's latch, about 1-2 ms before vblank (TODO(verify)) | the same | the driver's programming time |
| Flip event time | `presented` (vblank, `hw_clock`) | the same | `drm_event_vblank` (vblank) |
| CPU waits for the render | none with syncobj | none with syncobj | none (IN_FENCE_FD) |
| Desktop during play | kept | kept | given up |

**The guest's flip event in either way:**
- The host takes the vblank timestamp from the event, converts it to the guest's time base (the title's process time and TSC rate, as the guest reads them), and queues the guest's flip event then.
- A discarded frame (Wayland `discarded`, or a KMS commit that latched one vblank later, seen in `sequence`) is reported as the console would: a flip shown at the later vblank.

**Recommendation** (the proposal for the maintainer: `kit/PROPOSAL-direct-display.txt`):
- Way 1 with linux-dmabuf v4 direct scanout, drm-syncobj, fifo + commit-timing, and presentation feedback. It keeps the desktop and the two shortcuts unchanged, removes Vulkan from the frame's path, and, with direct scanout, costs only KWin's latch margin.
- Way 3 as a later "play-only session" option, if the latch margin shows in the measurements.
- **First step** (title-free, a small client; no box work until the top's GO):
  1. Read the box's protocol versions.
  2. Put an amdgpu BO on screen through linux-dmabuf.
  3. Read `presented` with `zero_copy` and `hw_clock`.
  4. Measure commit-to-vblank margins against the deadline.

### 33.46 The direct-display test, step 1 (dpy443): build inputs found; the display buffer at the hand-over

**The tool** (`kit/dpy443.c`; slot `kit/x443d.sh`; libwayland-client and libdrm_amdgpu only, no Vulkan, no EGL):
- **Default mode, list:** the globals and their versions; zwp_linux_dmabuf_v1's default feedback, with every tranche, its flags, SCANOUT marked, and the formats as fourcc + modifier; wp_presentation's clock; the presence and versions of drm-syncobj, fifo, commit-timing, tearing-control, drm-lease and xdg_wm_base. Nothing goes on screen and there is no GPU work.
- **`--show`:** for the top, on his word only.
  - A fullscreen xdg_toplevel with two CPU-filled amdgpu BOs of the configured size, XR24 LINEAR by default, in two flat colours.
  - Phase A: N commits paced by frame callbacks, with presented time, seq, refresh and flags, and the share of zero_copy.
  - Phase B: commits placed T = 8, 4, 2, 1, 0.5 ms before a predicted vblank. The deadline is the smallest T with at least 90 % hits.
  - It reports the refresh period and the jitter of `presented` against seq.

**Build inputs on the box** (no package install):
- **wayland-scanner** is linuxbrew's.
- **wayland-client.h** comes from the toolchain sysroot; `libwayland-client` 1.26.0 is the host's. KWin is 6.8.3 (`rpm -q`).
- **The host has no wayland-protocols package.**
  - Qt6's copies (`/usr/share/qt6/wayland/protocols`) have xdg-shell v6 and presentation-time v1, but linux-dmabuf only at **v3**, without the v4 feedback. The 13:24 build against them failed for that reason.
  - The installed GNOME Platform flatpak runtimes carry the upstream tree read-only: runtime 51 has stable/linux-dmabuf v6, presentation-time v2, staging/fifo, commit-timing and linux-drm-syncobj.
  - The kit takes the newest of these and records each XML's path and md5 in its output.
- **The rebuild** waits for a free slot; the top took the box for a pinned boot at 13:25.
- **`wayland-info`** is installed on the host (`/usr/bin/wayland-info`). It is a second source for the list.

**BC5's display buffer at the hand-over, against scanout** (from HANDOFF F131 and F434: both titles, measured 10-13 and 10-28):
- **The buffer:** 3840×2160, guest tile mode 27, 33.4 MB.
- **What KytyPlus does with it:** it reads and detiles it on every flip. `ResolveSurface` takes 1.42 ms of a 2.0-ms preparation on the second title, before its Vulkan present.
- **The kernel's AMD modifier tile value 27** is `AMD_FMT_MOD_TILE_GFX9_64K_R_X` (`drm_fourcc.h:1728`), used with `AMD_FMT_MOD_TILE_VER_GFX10` (`:1690`) and a PIPE_XOR_BITS field (`:1799`).
  - TODO(verify), from exp 0439: that the guest's AGC tile mode field uses the same swizzle enumeration as addrlib, so that 27 = SW_64KB_R_X.
- **If it does:**
  - The buffer can be scanned out as it is when the scanout list contains XR24 or AR24 with `AMD_FMT_MOD | TILE_VERSION GFX10 | TILE 27 | PIPE_XOR_BITS <this chip's>` and no DCC.
  - The XOR bits must match the guest's addressing. Same silicon is likely, but TODO(verify).
  - It also needs the memory behind the buffer to be exportable as a dma-buf. amdgpu does not export userptr BOs, so if BC5 backs guest memory with userptr, a GPU copy into an exportable BO is needed. That is one job of BC5's own, cheaper than today's CPU read and detile, and the backing is TODO(verify) from exp 0439.
- **Otherwise:** one detile job of BC5's own on the GPU into an XR24 LINEAR or tiled scanout BO.
- **Resolution:** the top's message names 1920×1080; F131/F434 measured 3840×2160 (the titles' own setting at the time). TODO(verify) from exp 0439 which size the current runs use.

### 33.47 dpy443's list on the running KWin (16:07); the exit hang of 16:04:36 seen from the driver

**dpy443, list mode** (slot x443d, 16:07:04, stock; built `d36fb18e` from `ecfb7792`; nothing on screen, no GPU work; output `~/bc5-work/exp0443/x443d-20261127c/list.txt`).
- **The XMLs used** (md5 in `x443d-20261127c.out`) are from the GNOME Platform 51 flatpak runtime: xdg-shell v7, presentation-time v2, linux-dmabuf v6. KWin is 6.8.3.
- **What KWin advertises:**

  | Global | Version |
  |---|---|
  | `zwp_linux_dmabuf_v1` | 6 |
  | `wp_presentation` | 2, `clock_id` 1 = CLOCK_MONOTONIC |
  | `wp_linux_drm_syncobj_manager_v1` | 1 |
  | `wp_fifo_manager_v1` | 1 |
  | `wp_tearing_control_manager_v1` | 1 |
  | `wp_drm_lease_device_v1` | 1 |
  | `xdg_wm_base` | 6 |
  | `wl_compositor` | 6 |
  | **`wp_commit_timing_manager_v1`** | **absent** |

  Without commit-timing, "this buffer at that vblank" needs fifo plus BC5's own timing of the commit against the presented times.
- **dmabuf default feedback:**
  - main device 226:128 (renderD128); 437 (format, modifier) pairs in the table; three tranches of 30, 106 and 291 entries, all on 226:128, **none with the SCANOUT flag**.
  - XR24 and AR24 appear only in tranche 1, with the modifiers 0x0 (LINEAR), 0x00ffffffffffffff (INVALID, implicit), 0x0200000000000901, 0x0200000000801602, 0x0200000000801b02 and 0x020000000096bb02.
  - Decoded field by field with the shifts and masks of `drm_fourcc.h:1689-1804` (AMD vendor 0x02):
    - `0x901`: version 1 (GFX9), tile 9 = `GFX9_64K_S` (`:1716`).
    - `0x801602`: version 2 (GFX10), tile 22 = `GFX9_4K_D_X` (`:1725`), PIPE_XOR_BITS 4, no DCC.
    - `0x801b02`: version 2 (GFX10), tile 27 = **`GFX9_64K_R_X`** (`:1728`), PIPE_XOR_BITS 4, no DCC.
    - `0x96bb02`: version 2, tile 27, PIPE_XOR_BITS 4, with DCC: pipe-aligned, independent 128 B, max compressed block 1, constant encode.
  - **So** a GFX10 64K_R_X modifier with PIPE_XOR_BITS 4 is among the formats KWin accepts. Whether it can be *scanned out* is not shown here: KWin's default feedback carries no scanout tranche, and scanout tranches come in a surface's own feedback (`get_surface_feedback`) once a surface is a direct-scanout candidate.
  - **`--show` now also requests the fullscreen surface's own feedback.** It prints its tranches as they come and, after the run, whether XR24 with the chosen modifier was in any SCANOUT tranche. Rebuilt in slot x443d at 16:09 as `~/bc5-work/exp0443/x443d-20261127d/dpy443` (`15fae795`); its list output is unchanged.

**The exit hang of 16:04:36** (the top's run on the ten-ring module with 0008 at 3; boot 15:20:29; `~/bc5-work/exp0443/stall-20261127k/kernel-boot-1520-crashed.txt`):
- **The sequence, within 8 ms:**
  - comp_1.2.0 timed out (signaled 141101, emitted 141102); its reset succeeded.
  - comp_1.1.0 timed out with signaled = emitted (266851): its job's fence had signalled by the time of the print, i.e. it ended once comp_1.2.0 was reset. Its reset succeeded.
  - gfx_0.0.0 timed out (418891 of 418893); its reset began at .170 and **failed at .357 (187 ms)**.
  - Then "GPU reset begin", and gpu-watch's SysRq crash at .373-.427.
- **No VM fault on this boot:** no page-fault or protection-fault line anywhere in the log.
  - That differs from 11-26 20:43 and 21:47 (§33.17, §33.27). Both of those GFX reset failures followed a gfxhub page fault, with waves halted by it (no XNACK).
  - So today's failure is not the halted-by-fault case.
- **The GFX reset path** (`gfx_v10_0_reset_kgq`, `gfx_v10_0.c:9673-9741`):
  1. Through the KIQ, under its `ring_lock`: write `CP_VMID_RESET` for the job's VMID and queue.
  2. Poll the MQD's `cp_gfx_hqd_active` until 0, then wait for `CP_VMID_RESET` to clear.
  3. KIQ ring test; re-init the queue; map it again; KIQ ring test.
  4. `amdgpu_ring_reset_helper_end`, a ring test on gfx.
  - There is no "fail to init kgq" line, so the failure is in a KIQ ring test (the queue did not leave ACTIVE, or the VMID reset did not clear) or in the final gfx ring test. The log does not say which.
- **Bearing of BC5's patches:** none found in that path.
  - **0001** (compute ring pinning) and **0003** (more KCQs, the doorbell self-test) touch the compute queues and the KCQ mapping at init. The GFX queue and `reset_kgq` are untouched.
  - **The KIQ is the one shared resource:** 0003 maps more queues through it at init, and 0007's flush worker submits TLB flushes on it (engine 17) under the same `ring_lock`. A stuck KIQ would have failed the two KCQ resets that ran through it 2-5 ms earlier, and they succeeded.
  - **0006-0008** change only page-table updates. With no fault on the boot and the counters at pending 0, nothing points at them.
  - So this is, by inference, the stock behaviour of gfx10's per-queue GFX reset when the GFX queue does not go idle under `CP_VMID_RESET`. The likely reason is a dcb standing in a wait for a label its reset compute partners will never write, or a long-running draw. That is inference: without the IP state dump, the CP's position is unknown.
- **What would decide it next time:**
  - The devcoredump was created at .163, but gpu-watch crashed the kernel 70 ms after "reset failed", before `bc5-save-devcoredump` copied it. The newest saved dump is 14:33.
  - Letting gpu-watch wait for that copy (a few hundred ms, bounded) before SysRq would keep the dump, with CP_GFX_HQD state and the IB position. That is the top's to decide, since it is a system unit.
- **Exit-path design:**
  - §33.36's idea (a `drm_sched_fault` at process exit) only brings the same reset forward.
  - **What would avoid it:** BC5 releasing, at exit, every label a standing job of its own waits for, so the jobs end without any reset. On the console a process exit takes its queues down; here a reset of a standing GFX queue can fail, as today.
  - TODO(verify) from exp 0439 whether the job at 16:04:36 was such a wait.

### 33.48 dpy443 --show made safe to watch; the pacing rule without commit-timing

**dpy443 changes for --show** (the top's request, before it runs the window):
- **Pattern:** two nearly equal dim greys, 0x101010 and 0x121212, so the alternation does not flicker. A small marker sits 16 px from the top-left corner: a 24x24 square at 0x404040, left in buffer 0 and right in buffer 1, so a stuck frame can be told apart in a photo.
- **Defaults:** `--frames 120`, `--trials 20`, so phase A is about 2 s and phase B is 5 x 20 commits.
- **Way out:** Esc or a mouse click closes the window. `wl_seat` is bound at v1, with `KEY_ESC` = 1 per evdev. It also still ends by itself, and an early close is printed with what was counted until then.
- **Fixes:**
  - The waits for a buffer release now stop on a close.
  - Phase B's feedback record is static, so a feedback still pending at a close does not land on a dead stack frame.

**The pacing rule** (KWin 6.8.3 has fifo but no commit-timing, §33.47). It is written so that the --show numbers plug straight in.

**Inputs, all read at run time from this run's own feedback.** Nothing is kept across runs, and no table or stored constant is used.
- From each `presented`: `t` (ns, CLOCK_MONOTONIC), `seq`, the refresh `R` and the flags.
- The model is `V(s) = t_ref + (s - seq_ref) * R`, re-anchored at every `presented` that carries `vsync`.
- `σ` is the rms of `t - V(seq)` over the run so far (phase A's "jitter rms").
- `D` is the compositor's deadline, the latest time before a vblank at which a commit still makes that vblank (phase B's result).
- `M` is the margin: 4σ plus the wake-up overshoot of `clock_nanosleep`. BC5 measures that overshoot on its own pacing thread.

**The guest's flip:**
- The guest asks for its buffer at the vblank after its flip, with a flip interval `k`: 1 for every vblank, 2 for 30 fps on a 60 Hz output.
- The last shown flip is at seq `s_last`. The target is `n = s_last + k`, that is `t_target = V(n)` = the last presented + k x refresh.

**When to commit.** A commit for target `n` has a window:
- **Opens at `V(n-1)`:**
  - Committed before KWin latches vblank `n-1`, the frame would show one vblank early, before the console would show it.
  - KWin latches before `V(n-1)`, so a commit after `V(n-1)` cannot make `n-1`.
  - This needs no `D`, so a wrong `D` cannot make a frame early.
  - For `k = 1` the window is already open when the previous frame shows.
- **Closes at `V(n) - D - M`.** After that the frame shows at `n+1`.
- **The rule:** commit at max(the guest's flip, `V(n-1)`). Commit the moment both hold, never later, because waiting only adds latency.
  - Use fifo (`wp_fifo_v1` `set_barrier` and `wait_barrier`) on every commit.
  - Keep at most one commit pending with KWin. Further guest flips wait in BC5's own flip queue, with the guest's queue depth.
  - With drm-syncobj, BC5 commits as soon as the guest submits the flip. The GPU's acquire point holds KWin until the frame is rendered, and no CPU waits for it. TODO(verify) whether KWin 6.8.3 leaves a surface's previous buffer on screen for a vblank in which the acquire point is still unsignalled (the expected behaviour).
- **Late:**
  - The guest's flip or its render ends after `V(n) - D - M`. The target becomes `n+1`, and after that the next `n` is counted from the seq that `presented` reports, as the console counts the next interval from the flip that actually happened.
  - `D` and `M` are used only to know this in advance, for the log. The flip event always comes from `presented`, so a wrong `D` changes no behaviour.

**The guest's events:**
- **Flip event:** at `presented.t`, converted to the guest's time base (§33.45), with seq = `presented.seq`.
- **Vblank events with no commit pending** (the off vblanks of `k >= 2`, or a guest that does not flip):
  - Timed from `V(s)` on BC5's pacing thread and corrected at each `presented`.
  - With `R` from `presented` and one clock, the drift between two commits is the clocks' own rate drift, by inference about a µs.
  - TODO(verify) from the --show numbers, as the rms of `t - V(seq)` over a long run.

**`discarded`:**
- With fifo and one pending commit, KWin replaces no commit. So a `discarded` means the compositor did not show the surface at all: output off, window hidden, or a mode change.
- **Rule:**
  - The flip is not lost; the console in vsync mode never drops one. Its buffer stays the guest's current buffer.
  - Its flip event is delivered with the next real `presented` (the next commit's). If none comes within 2R, it is delivered at `V(n+1)`, predicted.
  - The event is logged, but there is no automatic re-commit: the next guest flip commits as usual.
- Repeated `discarded` (no `presented` for 1 s) means the output is gone. The vblank events run on from the model, and the log says so.

**What --show must give for this:**
- `R`, and whether `presented` carries `vsync` and `hw_clock`, which anchoring needs.
- `σ` from phase A.
- `D` from phase B, as the smallest T with at least 90 % hits.
  - The 90 % threshold only locates `D`. For the margin, phase B's counts at T = D and T = D/2 show how sharp the edge is.
- `zero_copy`, which says whether this is direct scanout or composited. Composited adds KWin's render to `D`.

### 33.49 dpy443 --show, first run (the top, 17:52, stock): what it says, the jitter line, the next two runs

The run: `x443d-20261127f/dpy443 --show` (45670bf1) by the top. The output is on the box, `~/bc5-work/exp0443/dpy-20261127/show-1.txt` (957 lines).
- **Setup:** fullscreen 1920x1080; two buffers, XR24 LINEAR, VRAM.
- **Phase A:** 120 commits, 119 presented, 0 discarded, 105 zero_copy (88 %). Refresh 16.667 ms. The first record's flags are 0x7: `vsync | hw_clock | hw_completion`, without `zero_copy` (0x8).
- **Phase B:** at 8, 4, 2 and 1 ms before the vblank, 20 of 20 made it; at 0.5 ms, 0 of 20. So the deadline `D` lies between 0.5 and 1.0 ms.

**The jitter line (rms 1156964.6 µs, max 1983332.0 µs) is not an arithmetic slip in the time fields:**
- The max is 1.983 s, which is 119 x 16.667 ms; the rms is 1.157 s, which is about 1.983 s / √3, the rms of a straight ramp.
- So `t - t0 - (seq - seq0) * refresh` grew by one refresh per frame: **`seq` did not advance between the records.** That points to KWin sending a fixed `seq`, by inference from the numbers; the raw `seq` was not printed.
- `seq` is not to be trusted on this KWin, even with `vsync` set. The pacing of §33.48 counts vblanks from the time instead: `n = round((t - t_ref) / R)`.
- **Fixed in dpy443** (source `567222444`):
  - The residual is computed against `n` from the time.
  - `seq` is printed raw per record, with a count of the records whose seq differs from the first.
- **Not recomputable from show-1.txt:** that run printed no per-commit records.

**(1) The 14 commits without zero_copy cannot be placed from show-1.txt**, which has only the totals. The first record was composited (0x7). Whether the other 13 are the first ones or scattered stays open until the next run. The new build prints one line per commit with its flags, time, residual and commit-to-presented time, and one line per phase-B trial.

**(2) Direct scanout without a SCANOUT tranche:**
- The surface's own feedback arrived once, at creation, before the fullscreen configure. It was the same as the default: three tranches of 30, 106 and 291 entries, flags 0, no SCANOUT.
- No update came later, although phase A and B dispatched events for about 10 s. Updates would have printed as tranche 6 and up, and the file has 854 tranche lines = 2 x 427, i.e. the default plus the one surface feedback.
- **So KWin scanned the buffer out with no scanout hint to the client.** By inference, KWin tries the client's buffer on the primary plane with an atomic test commit, and XR24 LINEAR passes it. Linear is in the primary plane's `IN_FORMATS` on DC, TODO(verify) on this box.
- **The SCANOUT tranche only steers a client** to a format the plane takes. Its absence means KWin sends no such hint here, not that scanout is refused. TODO(verify) in KWin's source (the feedback code under `src/wayland/linuxdmabufv1clientbuffer.cpp`) when it adds a scanout tranche.

**(3) The two runs asked for.** Each one is a check of whether KWin can still scan the buffer out directly.
- **The display buffer's tiling:**
  - The modifier is GFX10 64K_R_X with pipe-XOR 4 and no DCC, `0x0200000000801b02`, from KWin's own list (§33.47).
  - That is tile 27, if the guest's tile mode 27 is the addrlib `SW_64KB_R_X`. That equality is TODO(verify), a question to exp 0439.
  - The new build pads a tiled buffer to whole 64 KiB blocks: 128x128 px at 32 bpp, by inference from the block size.
  - The CPU fill is linear bytes in a tiled layout, so the screen shows the same dim grey with the marker scattered, still dim.
- **GTT:**
  - The guest's display buffer lives in guest memory, which is system memory, so this asks whether DC scans out from GTT on this chip.
  - That depends on `amdgpu_display_supported_domains` for this ASIC, TODO(verify) in the box kernel's source.
  - If it doesn't, KWin's framebuffer creation fails and it composites: zero_copy 0 %.
  - Whether BC5's buffer is a GEM BO or userptr memory is also a question to exp 0439.

**(4) The pacing rule with these numbers:**
- **Inputs:** `R` = 16.667 ms. `D` lies between 0.5 and 1.0 ms; the new build steps 1.5, 1, 0.9 ... 0.5 ms to place it to 0.1 ms. `σ` is not known yet. `M` is assumed at about 0.2 ms (4σ with hw_clock, plus the timer overshoot), TODO(verify) from the next run.
- **The window for target vblank `V(n)`:** it opens at `V(n-1)` and closes at `V(n) - D - M`, i.e. at about `V(n) - 1.2 ms` with D = 1.0. So a guest frame flipped and rendered within the 15.5 ms after the previous vblank shows at `V(n)`.
- **BC5 commits** at the guest's flip, or at `V(n-1)` for flip interval `k >= 2`.
- **The flip event:**
  - Its time is `presented.t`, converted to the guest's time base. With `hw_clock` that is the display's own flip timestamp, not a CPU wake-up.
  - It reaches the guest when the `presented` event arrives. That delay comes on top of `t`, and its size is TODO(verify).
  - The new build prints commit-to-presented per commit, which bounds the path BC5 sees.
- **Latency, guest flip to light, with direct scanout:**
  - The guest's flip at a uniform point `f` of the frame shows at the next `V(n)` that is at least D + M away.
  - The wait is uniform between D + M and R + D + M: about 1.2 to 17.9 ms, mean about 9.5 ms. There is no copy and no CPU wait, since the GPU's acquire point is checked by KWin.
- **Today's path, by inference, to be measured:**
  - The guest's flip waits for BC5's own host-timer tick: a mean of R/2 if that tick is not locked to the vblank. TODO(verify) whether it is, in the patch's present thread.
  - The Vulkan present then returns in 0.8 ms (the top's figure).
  - Then KWin latches at its deadline: a further wait uniform up to R.
  - So the mean is about R/2 + 0.8 + R/2 + D, about 18.5 ms, against about 9.5 ms for way 1, which saves about half a frame to a frame on average.
  - Also, today's flip event is timed from the tick, not from the vblank; way 1 times it from the vblank.
  - **These are inferences.** A measurement of today's path needs flip-to-light on the same scene, e.g. Vulkan `VK_KHR_present_wait` with present ids, or KWin's own presented times, which Vulkan does not hand back.

### 33.50 dpy443 tile 27 and GTT runs (18:01); the integration design for BC5 (way 1)

The runs: `x443d-20261127g/dpy443 --show` (6bd51618) by the top, on stock. The files are on the box: `~/bc5-work/exp0443/dpy-20261127/show-2-tile27.txt` and `show-3-gtt.txt`.

| | tile 27 (`0x0200000000801b02`), VRAM | LINEAR, GTT |
|---|---|---|
| buffer | stride 7680, 1152 rows, 8,847,360 B | stride 7680, 1080 rows, 8,294,400 B |
| presented / zero_copy | 119 / 105 (88 %) | 119 / 105 (88 %) |
| deadline (≥ 90 % hits) | 0.8 ms (0.7: 13 of 20; 0.6 and 0.5: 0 of 20) | 0.7 ms (0.8: 19 of 20; 0.7: 20 of 20; 0.6: 1 of 20) |
| residual of `presented` against the time grid | rms 1.1 µs | rms 1.2 µs |
| commit to presented, phase A | mean 17.511 ms (7.058-37.258) | mean 17.407 ms (11.509-26.142) |

**KWin scans out a client's dmabuf directly on this box.** That holds both in the tile layout of BC5's display buffer (if tile 27 = `SW_64KB_R_X`, TODO(verify) from exp 0439) and from system memory (GTT). It latches 0.7-0.8 ms before the vblank. Way 1 is viable without way 3.

**(1) The 14 commits without zero_copy are commits 0-13 in both runs:**
- Commits 0-13 carry flags 0x7 (`vsync | hw_clock | hw_completion`). Every commit from 14 on carries 0xf, which adds `zero_copy`. None is scattered.
- So KWin composites a new fullscreen surface for its first 14 frames, about 230 ms, then moves it to the primary plane. That this is a fixed wait in KWin's direct-scanout code is TODO(verify) in its source.
- **`seq` was 0 in all 119 records of both runs.** KWin sends no vblank counter, and the time grid stands in for it (§33.49).
- `t` is always a whole microsecond, because KWin passes µs. The residuals 0, -0.7, -0.3 µs repeat with period 3, since 16666666 ns is 1/3 ns short of the true period. So the "jitter" is the clock's quantisation, not display jitter.

**Why phase A's commit to presented is about 17.5 ms:**
- A client paced by frame callbacks commits right after KWin sends its callback, and KWin sends it after its own commit for the coming vblank. So the client's commit is already past that vblank's latch and shows one refresh later.
- **Direct scanout** (commits 14-119): 16.90-16.93 ms = R + 0.23-0.27 ms. The callback arrived and the client committed about 0.25 ms before vblank `k`, after that vblank's latch at about 0.8 ms, so the frame showed at `k+1`.
- **Composited** (commits 1-13): 20.1-20.3 ms in the tiled run, and 21.9-26.1 ms in the GTT run. The client committed 3.4-3.7 ms before a vblank and still missed it. By inference, KWin's composited latch is more than 3.7 ms before the vblank (its render-time estimate plus its margin), against 0.8 ms with direct scanout.
- **Commit 0** was not paced by a callback: 7.1 ms and 11.5 ms.
- **The mean:** (13 x about 20.2 + 105 x about 16.9 + the first + one max) / 119 = about 17.5 ms. The max of 37.3 ms in the tiled run is one commit that showed two refreshes late; the per-commit lines name it.
- **So the 17.5 ms is how frame callbacks pace, not KWin's latency.** For a client that commits on its own clock, the latency is what phase B measured: a commit 0.8 ms before the vblank shows at that vblank.

**(2) The integration design.** The short form is ADR 0017 (proposed), `docs/decisions/0017-direct-display-wayland.md`.

**Where the commit goes:**
- **Today:**
  - `VideoOutDriver::Impl::PresentThread` (patch `videoOut.cpp`, thread "kyty-present") runs a free host timer at `Config::GetVblankFrequency()`.
  - At each tick it raises the pre-vblank events (`VblankBegin`), presents one due flip (`m_flip_queue.Flip(0)`, which calls `Presenter::Present` through the SDL window's Vulkan swapchain), and raises the vblank events (`VblankEnd`).
  - The guest's buffer reaches the swapchain through `Presenter::PrepareFrame`. In direct mode it re-reads guest memory into a Vulkan image after `InvalidateMemory`.
- **Way 1 keeps `FlipQueue`:** the guest's flip queue, its depth, its states, and `IsFlipDueLocked` for the flip rate. It replaces two pieces:
  - **The clock.**
    - The thread sleeps to the vblank model `V(s) = t_ref + (s - s_ref) * R` (§33.48). The model is anchored at each `presented` and counted from the time, since `seq` is 0 on KWin.
    - Vblank and pre-vblank events, with `vblank_status.count`, `processTime` and the TSC, are raised at `V(s)` converted to the guest's time base.
    - The pre-vblank event leads the vblank by the console's gap. TODO(verify) the guest-visible gap between the two events.
    - With no window, or no `presented` yet, the model runs free at the configured rate, as today.
  - **The present.** `Flip(0)` hands the due request's buffer to `wl_surface.attach` + `commit` on BC5's own surface, instead of to `Presenter::Present`. There is no `PrepareFrame` copy and no swapchain image.
- **The window:**
  - The SDL window stays, for input and for the menu (below).
  - The game's frames go to a `wl_subsurface` of SDL's `wl_surface`, taken from `SDL_PROP_WINDOW_WAYLAND_SURFACE_POINTER`, on the same `wl_display`. The subsurface is desynchronised, sits at the window's origin, and is sized with `wp_viewporter`.
  - With the menu closed, the subsurface is the only content: the direct-scanout case measured here.
  - TODO(verify) that KWin scans out a fullscreen window whose content is one opaque subsurface, as it does a toplevel's own buffer. dpy443 has tested the toplevel case only. If it does not, the game's buffers go on the toplevel surface itself, and SDL's own Vulkan surface is not used.

**The guest's buffer as a `wl_buffer`**, made once per registered buffer (`VideoOutRegisterBuffers`), never per flip:
- **The memory:**
  - The BO under the guest's display buffer is exported as a dma-buf fd (`amdgpu_bo_export`, `amdgpu_bo_handle_type_dma_buf_fd`).
  - If BC5 maps guest memory as userptr, amdgpu refuses to export it as a dma-buf. TODO(verify) the userptr check in the box kernel's `amdgpu_dma_buf.c`, and ask exp 0439 which one BC5 uses.
  - In that case the registered range gets its own GEM BO in GTT (measured here to scan out). It is mapped into the guest's address space and the GPU VM at the buffer's address, in place of the userptr pages, and the guest renders straight into it.
  - The fallback is BC5's own copy job per flip into a scanout BO: one compute pass, no Vulkan.
- **The format:**
  - The guest's pixel format gives the fourcc: 8:8:8:8 UNORM becomes XR24/AR24, and 2:10:10:10 becomes XR30/AB30, which KWin also lists.
  - The tile mode gives the modifier: `AMD_FMT_MOD | TILE_VERSION(GFX10) | TILE(mode) | PIPE_XOR_BITS(4)`, with no DCC. Tile mode 0 gives LINEAR, `0x0`.
  - BC5 offers a modifier only if KWin's feedback table lists it. That is checked at run time, not from a per-title table.
- **DCC:** the buffer handed over is plain, because dc439 decompresses it today.
- **Size:** the stride and height are padded to whole tiles, as the guest's own layout already is.
- **Creation:** with `zwp_linux_buffer_params_v1.create`, not `create_immed`, so a refusal comes as `failed` and does not end the connection. On `failed`, BC5 takes the fallback path (below).

**Sync, with no CPU wait for the render:**
- **Acquire:**
  - The guest's flip comes from the dcb's end-of-pipe (`SubmitFlipFromGpu`, `FlipRequestSource::GpuEop`).
  - The fence of the kernel submission that carries that dcb becomes a timeline point: `amdgpu_cs_fence_to_handle(..., AMDGPU_FENCE_TO_HANDLE_GET_SYNCOBJ)`, then `drmSyncobjTransfer` to point `N` of the surface's timeline syncobj.
  - `wp_linux_drm_syncobj_surface_v1.set_acquire_point(N)` goes with the commit. KWin waits on it and BC5's thread does not, so the commit is made at the guest's flip request, not after the GPU has finished.
- **Release:**
  - `set_release_point(N)` sits on the same timeline, a second point per commit. KWin signals it when the buffer is no longer read; with direct scanout, that is after the next flip has latched.
  - The guest's "buffer free" (the flip status and the next flip's event) already comes at the next `presented`, which is the console's order.
  - The release point is checked against it. A guest write into a buffer KWin still holds is logged as a hazard (diagnostics, compiled out of lean).

**Pacing** (§33.48, with these numbers):
- `R` comes from `presented.refresh`. `D` = 0.8 ms, the worse of the two layouts.
- The margin `M` is 0.2 ms: about four times the measured 1 µs quantisation, plus the present thread's sleep overshoot. TODO(verify) that overshoot on the box with SCHED_OTHER, and that it stays under 0.2 ms.
- So the window for target `V(n)` runs from `V(n-1)` to `V(n) - 1.0 ms`.
- The guest's flip, at flip rate `k`, is committed at max(flip request, `V(n-1)`), with fifo.
- A flip after `V(n) - 1.0 ms` targets `n+1`, and `presented` reports it so.

**The flip event:**
- It is raised at `presented`. `flip_status.processTime` and the TSC are `presented.t` converted to the guest's time base. `flipArg` comes from the request, and `count` from the time grid.
- The event is triggered when `presented` arrives, a CPU delay after `t` (TODO(verify)). The time the guest reads is the vblank's, not the delivery's.

**Lost or changed:**
- **The emulator's menu and settings overlay** (ImGui, drawn today into the swapchain image, `settingsOverlay.cpp` and `hostMenu.cpp`):
  - They move to SDL's own surface above the game's subsurface, keeping their Vulkan swapchain and ImGui's Vulkan backend.
  - That Vulkan is outside the frame's path: it presents only while the menu is open.
  - While the menu is open KWin composites the two surfaces. That is unlike the console, but only in the menu.
  - Drawing ImGui in software into a `wl_shm` buffer would remove Vulkan entirely, at a CPU cost. TODO(verify) that cost, if the maintainer wants no Vulkan at all.
- **MangoHud** (exp 0301: an implicit Vulkan layer that hooks `vkQueuePresentKHR`):
  - It sees no game frames, so its on-screen numbers and its log are lost.
  - The lean measurements need a replacement before way 1 is shared: they take fps and frame time from the MangoHud log (the rule "perf on lean only").
  - The replacement is BC5's own frame log from `presented`. It gives a time per shown frame, at the real vblank, with zero_copy, in the same columns as MangoHud's CSV.
  - The emulator's own title-fps counter (`Bc5OsdTitleFps`) stays.

**Windowed mode:**
- The subsurface is scaled to the window by `wp_viewporter` and composited by KWin: one GPU pass, KWin's, and still no Vulkan in BC5.
- The deadline is KWin's composited latch, more than 3.7 ms by the phase-A numbers above.
- So pacing takes `D` from the run's own `presented` misses, not a constant. A commit that misses `V(n)` raises the run's `D` to that commit's lead plus `M`. This is a run-time detection, kept only in memory for the run.

**The fallback, when the buffer is refused or never scanned out:**
- **`create` returns `failed`** (format, modifier or memory refused): BC5's copy job into a LINEAR GTT scanout BO, measured to scan out, at one compute pass per flip.
- **No `zero_copy` after KWin's first frames** (composited while fullscreen): it still works and is still Vulkan-free, with KWin's pass and its larger deadline. It is logged once, with the flags.
- **No `zwp_linux_dmabuf_v1` v4, no `wp_presentation`, or a non-MONOTONIC clock:** today's Vulkan presenter, as the last path during the change. It is removed once way 1 has run on both titles. Nothing per title chooses it; only the run-time checks above do.

**(3) To measure before code:**
- **The title's video-out buffers:**
  - Size and format are a question to exp 0439, relayed by the top: the `VideoOutRegisterBuffers` attributes of both titles (width, height, pitch, pixel format, tile mode, DCC).
  - Also ask whether the guest memory under them is userptr or a GEM BO.
  - The display mode is 1920x1080 at 60 Hz (the runs above).
- **If a buffer is 3840x2160:**
  - The question is whether KWin scans a 4K buffer out scaled to the 1080p mode, with the plane's scaler, or composites it.
  - dpy443 needs `--size WxH` and `wp_viewporter` (`stable/viewporter/viewporter.xml`, in the same flatpak runtime) to set the destination to the output size.
  - Then the same runs at 3840x2160, tile 27, in VRAM and in GTT: zero_copy, `D` and commit to presented.
  - If KWin composites, the scaling pass is KWin's, and the deadline is the composited one.
- **The subsurface case** of the window design, the game's buffer on a subsurface of a fullscreen toplevel:
  - zero_copy or not decides whether the menu can stay on SDL's surface.
  - dpy443 can test it with one added `wl_subcompositor` path.
- **The sleep overshoot** of a SCHED_OTHER thread on the box, for `M`: a 1000-sample `clock_nanosleep` loop, CPU only.

**Addendum (evening of 11-27): the third title's display buffers, from exp 0439's records, and what they change in the design.**

**Its video-out buffers:**
- 3840x2160, 32 bpp, 6 indices on 2 distinct buffers.
- Registration groups 0x8000000022000000 and 0x8100000022000000, "option 8", `dcc_control` 0x208.
- DCC-compressed at the flip: the title's last draw into the surface has `COMPRESSION_EN` 1 with its own `DCC_BASE`. BC5's dc439 decompresses in place at every flip.
- The display mode is 1920x1080@60 at scale 1. Today's Vulkan present scales the image to 1080p.
- Today's per-flip cost: `Presenter::PrepareFrame` re-reads the whole surface, 33.2 MB, from guest memory into a Vulkan image, after dc439's pass over the same 33 MB. The time is not measured; `BC5_DIRECT_TIMING` prints it in a normal run.

**The pixel formats.** These come from a public KytyPlus fork's video-out table (`refs/Coder787-source_KytyPlus`, commit 3eee96a, `src/graphics/host_gpu/renderer/image/imageInfo.h:330-347`):
- 0x8100000022000000 = `A2B10G10R10_UNORM_PACK32`, `k10_10_10_2UNorm`. R sits in bits 9:0 and B in bits 29:20, so the DRM fourcc is **XB30** (AB30 with alpha).
- 0x8000000022000000 = `R8G8B8A8_SRGB`, which is 8 bits per channel, not 10: DRM **XB24**. The sRGB encoding goes to the display as stored, which is right for an SDR output.
- The `0x22` byte selects R-first order. 0x8100000000000000 is A2R10G10B10 (XR30), and 0x8000000000000000 is B8G8R8A8 (XR24).
- So the two groups are one 10-bit and one 8-bit view, not two 2_10_10_10 ones. Which group a flip uses is TODO(verify) from exp 0439: the buffer index's group at the flip.
- **The tile mode:** the same table's video-out path fixes `TileMode::kRenderTarget` = 0x1b = 27 for every video-out surface, with a 64 KiB block (`src/graphics/guest_gpu/gpu_defs.h:198`, `videoOut.cpp:563-578`). In addrlib's GFX10 numbering, 27 is `SW_64KB_R_X`. TODO(verify) that the console's and addrlib's enums agree beyond this one value. The DRM modifier is then `0x0200000000801b02`.
- **In KWin's list (§33.47, tranche 1):** XR30, XB30, AR30 and AB30 are each listed with `0x0200000000801b02` (64K_R_X, no DCC) and with `0x020000000096bb02` (64K_R_X with DCC), as XR24 is. So the 10-bit format with tile 27 is offered.

**DCC:**
- `dcc_control` 0x208 is `DCC_256_64_64` in the same fork's table (`imageInfo.h:290-291`): 256-byte uncompressed blocks, 64-byte maximum compressed blocks, independent 64-byte blocks.
- KWin's only DCC modifier decodes as follows (`AMD_FMT_MOD` fields, drm_fourcc.h): DCC on, pipe-aligned, independent 128-byte blocks (bit 17) with no independent 64-byte blocks (bit 16 clear), maximum compressed block 128 B (bits 18-19 = 1), constant encode, pipe-XOR 4.
- **That is not the title's layout,** so the buffer cannot be handed over compressed. It is handed over after dc439, as today, with the plain modifier `0x0200000000801b02`.
- Whether the display engine of gfx1013 reads 64-byte independent DCC at all is TODO(verify), from the kernel's modifier list for GFX10.1 (`amdgpu_display.c`).

**The backing** (the key question; `backend/src/direct.cpp` in this worktree, and the patch's direct mapper):
- **Two paths map guest memory into the GPU VM:**
  - `Device::import_memfd` (`direct.cpp:938-975`): a range of a memfd becomes a dma-buf through `/dev/udmabuf` (`UDMABUF_CREATE`), which is imported as a GEM BO (`amdgpu_bo_import`, dma-buf fd) and mapped with `map_shared` at the view's address.
  - `Device::map_userptr` (`direct.cpp:787-846`): `amdgpu_create_bo_from_user_mem`.
- **Who uses which:**
  - The patch's sync of the **direct-memory memfd** imports its chunks through `import_memfd`, for eager, lazy and data views (`ls415_import`, patch lines 40184-40191, 41374 and 41430).
  - The userptr path is the resident scan of **anonymous** ranges, with no memfd behind them (patch lines 43354 and 44662).
- **So guest direct memory, the title's display surface included, is a udmabuf-backed dma-buf imported by BC5.** That holds by the source, if 0x5000860000 lies in a view of the direct memfd, as exp 0439's "guest direct memory in the eager view" says. TODO(verify) at run time from the journal: a "shared map" at that address, not a userptr "map" line.
- **Consequences:**
  - A dma-buf exists already. BC5 can hand it to KWin with no new BO and no copy: the udmabuf fd of the chunk that holds the surface, at the surface's offset in it (`zwp_linux_buffer_params_v1.add(fd, plane, offset, stride, mod)`).
  - BC5 closes that fd after the import today (`direct.cpp:963`). It would keep it, or re-export it with `amdgpu_bo_export` of the imported BO, which by DRM PRIME returns the same dma-buf (TODO(verify) in the box kernel's `drm_prime.c`).
  - The userptr case does not arise for direct memory. amdgpu refuses to export a userptr BO (TODO(verify) the check in `amdgpu_dma_buf.c`).
- **The open point is the display engine reading udmabuf pages:**
  - The pages are ordinary, cacheable system memory. Whether KWin's KMS import pins them and DC scans them out, or KWin composites (or refuses), is what `dpy443 --domain udmabuf` now measures.
  - Its CPU fill is flushed with `clflush` before the hand-over. In BC5 the GPU writes the surface, with no CPU cache involved.

**For the design, (2) above:**
- **Fourcc:** XB30 for the 10-bit group and XB24 for the 8-bit one, chosen at run time from the flip's group.
- **Modifier:** tile 27, no DCC, after dc439.
- **Memory:** the udmabuf dma-buf of the direct memfd at the surface's offset, which replaces "a GEM BO for the registered range".
- **Size:** 3840x2160, scaled to the 1080p mode with `wp_viewporter`.
- If KWin composites a scaled 4K buffer, way 1 costs one KWin pass, but still has no 33 MB CPU copy and no Vulkan. If KWin scans it out scaled, the plane's scaler does it.

**The next dpy443 runs** (source `064713ea`, adds `--format` and `--domain udmabuf`), in this order:
1. 4K XB30 tile 27, VRAM, scaled.
2. 4K XB30 tile 27, udmabuf, scaled. This is BC5's real case.
3. The subsurface case.
4. The timer runs.

### 33.51 dpy443, three more modes for the top's next slot (source only, built after exp 0439's series)

The top accepted ADR 0017 (renumbered from 0015, since 0015 and 0016 are taken on main and by exp 0439) as the proposal for the maintainer. Its decision 6 now says that the menu and MangoHud keep Vulkan in the process, that the frame log from `presented` is a precondition, and that "no Vulkan at all" is a later decision. Its latency line cites exp 0439's measured chain.

dpy443 source `e8148bf9`; `kit/x443d.sh` `2a48c1d9` now also generates `stable/viewporter`. The three modes:
- **`--show --size 3840x2160`:**
  - The two buffers are 4K, scaled to the fullscreen size by `wp_viewporter.set_destination`.
  - The question is whether `zero_copy` is set, i.e. a scaled scanout on the plane, or KWin composites, with its deadline and commit-to-presented.
- **`--show --subsurface`:**
  - The toplevel gets one black LINEAR dmabuf, attached once.
  - The two dim buffers go on a desynchronised `wl_subsurface` at (0,0) covering it.
  - Both surfaces are marked opaque.
  - The question is whether KWin scans out the child: ADR 0017 decision 1.
- **`--timer [--rr PRIO] [--samples N]`:**
  - No Wayland and no GPU.
  - It runs `clock_nanosleep(TIMER_ABSTIME)` to 1.0 ms before each point of a 60 Hz grid, 1000 samples by default, about 17 s.
  - It prints the lateness distribution: min, median, mean, p90, p99, p99.9, max, and counts over 50, 100, 200 and 500 µs.
  - `--rr` asks rtkit for SCHED_RR through `busctl` (`MakeThreadRealtimeWithPID`), with RLIMIT_RTTIME soft 20 ms and hard 200 ms, the patch's exp 0429 values. It refuses if the thread did not become SCHED_RR.
  - It must start through `systemd-run --user --scope` so that rtkit's polkit check passes (LESSONS R65).
  - The patch maps guest priorities to RR 1-20 (`RrOf`, `kRrMax` = 20). The runs use 20, the best case, and 1, the worst RR case.

### 33.52 The presenter module (ADR 0017 way 1 as code): files, interface, harness, tests, and the integration note for exp 0439

The top's order of 11-27 evening: the direction is the maintainer's and the way is chosen, so the code is written now and built later on the box. It was written on the laptop only. The pure part was compiled and run there. The Wayland part was only syntax-checked against stand-in declarations, because the laptop has no Wayland headers. The first real build is the box slot `x443q`, at the top's notice.

**Files** (all GPL-2.0, C++20):
- `backend/include/bc5/display/pacing.hpp`, `backend/src/display/pacing.cpp`: the pacing arithmetic of §33.48. No Wayland, no clock reads, in `libbc5_backend.a`.
- `backend/include/bc5/display/frame_log.hpp`, `backend/src/display/frame_log.cpp`: the frame log CSV, also in `libbc5_backend.a`.
- `backend/include/bc5/display/wl_presenter.hpp`, `backend/src/display/wl_presenter.cpp`: the presenter class. It needs libwayland-client and the generated protocol code, no libdrm and no Vulkan. It is its own library, `bc5_display_wl` (CMake `BC5_WITH_WAYLAND`, default off), so the backend archive stays free of Wayland.
- `backend/experiments/display-min/main.cpp`: the title-free harness (libdrm_amdgpu for its buffers, as dpy443).
- `backend/tests/display_pacing_test.cpp`, `backend/tests/display_frame_log_test.cpp`: Catch2, in the stub build.
- `kit/x443q.sh`: the box build, as `x443d.sh` built dpy443.

**The interface** (`bc5::display`, all plain types; the header needs no Wayland headers):
- `WlPresenter::create(Config, Callbacks, &why)`.
  - `Config.display`: an existing `wl_display` (SDL's), or none to connect and own the connection.
  - `Config.mode`: `OwnToplevel` (a fullscreen xdg_toplevel, used by the harness), `Subsurface` of `Config.surface` (SDL's window), `UseSurface`, or `ListOnly` (no surface).
  - Options: `dest_width`/`dest_height` (scaled by wp_viewporter), `use_fifo`, `explicit_sync`, `allow_unlisted`, the D floors 0.8 ms (direct) and 3.7 ms (composited), M 0.2 ms, the `frame_log` path.
  - The class uses its own `wl_event_queue` and an event thread, so it shares SDL's connection without touching SDL's default queue.
- `add_buffer(Dmabuf{fd, fourcc, modifier, width, height, offset, stride}, &why)` returns a buffer id.
  - It is `zwp_linux_buffer_params_v1.create`, waiting for `created` or `failed`.
  - It refuses a (fourcc, modifier) pair the compositor's default feedback does not list, unless `allow_unlisted` is set. That is ADR decision 2's run-time check.
  - The fd is borrowed: the caller keeps it.
- `import_timeline(syncobj_fd, &why)` returns a timeline id (`wp_linux_drm_syncobj_manager_v1.import_timeline`).
- `commit(buffer, const SyncPoints*, target, flip_id)` returns `{ok, error, target, late, commit_ns}`.
  - `target` is a vblank index or `kNext`.
  - It plans by `plan_commit`, sleeps to the window's open, and plans again if the sleep overshot the window's close (the late-flip rule).
  - It then sends `wait_barrier`/`set_barrier` (fifo), the acquire and release points, attach, `damage_buffer`, one `wp_presentation_feedback`, and the commit.
  - `SyncPoints{acquire_timeline, acquire, release_timeline, release}`. The two timelines may differ: the producer signals the acquire points and the compositor the release points, so one timeline would get points out of order.
- `hide()`: attach of no buffer, for the menu.
- `grid()` and `deadline_ns()`: V(s) and D, for the guest's vblank events.
- `capabilities()`, `listed(fourcc, modifier)`, `width()`/`height()`, `closed()`, `drain(ms)`.
- **Callbacks** (on the event thread):
  - `presented(PresentEvent)`: flip_id, buffer, shown, presented_ns, refresh_ns, vblank (from the time), target, commit_ns, flags, zero_copy, late, outcome.
  - A discarded flip is held and reported at the next `presented` with `shown = false` and that frame's time (ADR decision 5). `discarded(flip_id)` is also called at once.
  - `released(buffer)`.

**Pacing** (`pacing.hpp`; rules of §33.48):
- The grid is re-anchored at each `presented`. Its index is counted from the time (never from seq, §33.49) and starts at 0.
- The window for target n is [V(n−1), V(n) − D − M].
- `kNext` picks the first n whose window is still open. Each target is at least the previous commit's + 1, so at most one commit is pending.
- An explicit target whose window has closed moves to the first reachable n and is marked late.
- Before the first `presented` there is no grid: one commit at a time, each after the previous one's feedback.
- **D from the run's own feedback:** one value for direct and one for composited frames, chosen by the last frame's `zero_copy`.
  - Each starts at its floor (0.8 and 3.7 ms, §33.50) and only grows: a frame that missed its target though committed with slack s raises D to s + 0.1 ms.
  - D is capped at half a refresh.
  - It lives for the run only: nothing is stored.

**The frame log** (`frame_log.hpp`):
- MangoHud's two system lines, then a row starting with `fps`.
- Columns: `fps,frametime,elapsed` (ms and ns, as MangoHud's per-frame log; `mh0438.py` reads columns by name), then BC5's `vblank,zero_copy,late,discarded_with`.
- One row per shown frame, from the second one on.
- MangoHud's load, temperature, clock and memory columns are left out. TODO(verify) its full column list against a box log.

**What was checked on the laptop:**
- The pure part, compiled with VS clang 22 and `-Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wsign-conversion`:
  - It has no warnings.
  - The two test files ran against a stand-in of the four Catch2 macros: 12 cases, 0 failures.
  - `bc5_backend` builds with MSVC `/W4 /WX`.
- The Wayland class and the harness were checked with `-fsyntax-only` and the same warnings plus `-Werror`, against hand-written stand-ins of the libwayland, scanner, libdrm and POSIX declarations they use: clean.
- That check found two things a C++ build hits and dpy443's C did not:
  - The request function `wp_presentation_feedback()` has the same name as its struct, so the type is written `struct wp_presentation_feedback*`.
  - Designated initializers of `wl_keyboard_listener`, `wl_pointer_listener` and `xdg_toplevel_listener` miss the fields added by newer libwayland or XML versions. They are now value-initialised and filled by name.
- **Not checked:**
  - the real generated headers and the real libwayland, libdrm and glibc;
  - Catch2 itself (the backend CI job runs it);
  - anything at run time, notably fifo and syncobj, which dpy443 never used.

**The harness, `display-min`:**
- Default: list. It prints the capabilities and whether `--format`/`--modifier` is listed. Nothing on screen, no GPU work.
- `--show` is dpy443's dim pattern on a fullscreen toplevel through the class's pacing. Esc or a click closes it.
- Options: `--frames N` (300), `--size WxH`, `--format xr24|xb24|xr30|xb30`, `--modifier`, `--domain vram|gtt|udmabuf`, `--log PATH`.
- `--sync`: two DRM timeline syncobjs. The CPU signals acquire point i+1 once the pattern is complete. The harness waits on each buffer's release point before reuse.
- `--no-fifo`.
- `--stall-every K`: every K-th flip asks for the vblank after the last one, then sleeps 20 ms, so the late-flip rule must move it on.
- Per flip it prints `P` lines (shown or held, vblank, target, outcome, late, flags, commit→presented), `D` lines for discarded flips and `S` lines for stalls.
- It ends with `RESULT`: shown, held, discarded, zero_copy %, on-time, missed, early, late, refused, refresh, mean commit→presented, and the D in use.

**The box build, `kit/x443q.sh OUTDIR`** (through `lockrun443.sh`, frozen per OUTDIR as x443d):
- It expects `~/bc5-work/exp0443/kit/display/` to hold a copy of `backend/include/bc5/display`, `backend/src/display` and `backend/experiments/display-min` at the same relative paths.
- It takes the XMLs from the GNOME flatpak runtime's tree. That tree must also have `staging/fifo` and `staging/linux-drm-syncobj`.
- It compiles the generated C with gcc `-w` and our code with g++ and the backend's warnings. `-Werror` is off for this first build: the warnings are counted.
- It runs the list mode with `--format xb30 --modifier 0x0200000000801b02`.

**The integration note for exp 0439.** Three calls, in the patch's videoOut (`src/graphics/presentation/videoOut.cpp`), behind one switch, default off. Suggested name: `KYTY_BC5_WL_PRESENT`, read once at start.

0. **At start:** take SDL's `wl_display` and `wl_surface` from `SDL_GetWindowWMInfo` (`info.info.wl.display`, `.surface`, subsystem `SDL_SYSWM_WAYLAND`; the patch links SDL 2.33.0). Create `WlPresenter` with mode `Subsurface` (`commit_parent_once`) and the window's size as destination.
   - If `create` fails, today's Vulkan presenter stays (ADR decision 7).
   - Open point: the subsurface sits above SDL's surface. While the menu is open, call `hide()` and present the menu through Vulkan, as today. Putting the overlay above the game (`below_parent` with a transparent parent) is for later.
1. **Buffer registration** (`VideoOutRegisterBuffers`, per index and per registration group): one `add_buffer` per (group, index). Two groups over the same memory give two `wl_buffer`s on one dma-buf.
   - fd: the udmabuf dma-buf of the direct-memfd chunk that holds the surface, with `offset` = the surface's offset in the chunk (§33.50 addendum).
   - Today the backend closes that fd after the import (`direct.cpp:963`). Exp 0439 needs either to keep it per chunk, or to re-export the imported BO with `amdgpu_bo_export(..., dma_buf_fd)`, which by DRM PRIME returns the same dma-buf. TODO(verify) the latter in `drm_prime.c`.
   - fourcc from the group's pixel format: 0x8100000022000000 → `kXBGR2101010`, 0x8000000022000000 → `kXBGR8888`, 0x81…00 → `kXRGB2101010`, 0x80…00 → `kXRGB8888`.
   - Modifier: tile 27 → `kModGfx10_64KRX`.
   - width, height, and stride (the pitch in bytes; for a tiled surface, the tiled pitch, TODO(verify) against the kernel's check).
   - A refused buffer means the fallback of ADR decision 7 for that buffer, never per title.
2. **The flip** (the present thread "kyty-present", where `FlipQueue::Flip(0)` reaches `m_presenter.Present(*r.frame)`):
   - After dc439's in-place decompress of the surface (DCC must be off at the hand-over, §33.50), call `commit(id, &sync, kNext, flip_arg)` instead of `PrepareFrame`/`Present`.
   - `commit` blocks until its window opens, so the host timer and its sleep go: the thread's pace is the display's.
   - **sync.acquire:** the dcb's kernel fence as a timeline point, with no CPU wait. Path by inference: `amdgpu_cs_fence_to_handle(..., AMDGPU_FENCE_TO_HANDLE_GET_SYNCOBJ)` gives a binary syncobj, and `drmSyncobjTransfer` moves it to point N of BC5's acquire timeline. TODO(verify) both in libdrm 2.4.134.
   - **sync.release:** point N of a second timeline. It is waited on, or polled, before the guest is told the buffer is free. TODO(verify) against the guest's buffer-free order (ADR decision 3).
   - Without explicit sync, KWin relies on the dma-buf's implicit fences. The CS on the imported BO adds one, by inference: TODO(verify).
3. **The event** (the `presented` callback, on the presenter's event thread):
   - Raise the guest's flip event with `presented_ns` in the guest's time base, for each `PresentEvent` in order, held flips included.
   - The vblank and pre-vblank events (`VblankBegin`/`VblankEnd` today) come from `grid()`: V(s) and V(s) − D − M. A small timer on that grid replaces the free host timer.

**What exp 0439 must provide:** the dma-buf (fd and offset) of each display buffer after dc439's decompress; the dcb's fence as a syncobj point; the pixel format and tile mode per group; SDL's display and surface. The presenter needs nothing else from BC5.

**The next box steps** (at the top's notice, in a lock gap):
1. `x443q` build + list.
2. `display-min --show --size 3840x2160 --format xb30 --modifier 0x0200000000801b02 --domain udmabuf --log …`, the real case through the class.
3. The same with `--sync`, and with `--stall-every 30`.

These follow dpy443's show-4 and show-5, which answer the scanout question first.

### 33.53 The scene-switch freeze (third title, ten-ring module `45644fd5`, nohole 3): what a burst of VA operations does, a capture plan, and debug patch 0009 (2026-11-27 night; laptop only, no box access)

**The report (the top).**
- The maintainer played the third title for 47 minutes on `pin735-k11-0008` at `bc5_vm_nohole=3`, and it was stable.
- Then he triggered the title's instant scene switch, a reload of the whole scene, and the screen went black at once. He cut the power within about 40 s.
- Nothing was logged: journald was unsynced, and there is no pstore and no devcoredump. The reset reason has no CF9 bit.

**Sources.**
- The kernel line numbers are those of v7.3.5-ogc2 `e330c7ba`, as cited in §31-§33.37. The laptop has no kernel tree.
- Anything not cited there is from the upstream driver as I know it, and is marked TODO(verify) in `e330c7ba`.
- The patch code is 0006 `7e8e304e`, 0007 `e817d5b5` and 0008 `a88d73d5`, as built into `45644fd5`.

#### 33.53.1 What the 40 s already rule out

- **The kernel did not panic or hit a lockup within 40 s.** The kernel reboots 10 s after a panic, an oops, or a soft or hard lockup (watchdog-setup), so a panic or a detected lockup would have rebooted the box by itself before the power cut. So the kernel was alive, and threads or GPU queues were waiting.
- **A ring timeout fires 10 s into a stuck job** (`amdgpu.lockup_timeout=10000`), but only for a job already on the hardware. A job held in the scheduler on an unmet dependency never times out.
  - **If the queue reset after it succeeds**, the next stuck waiter times out 10 s later, so 40 s is up to four such steps.
  - **If it fails**, gpu-watch crashes the box 60 s after the timeout line. The power cut at about 40 s came before that.
  - So the box's own way out was not reached, and all its lines were in an unsynced journal.
- **"Black" does not prove the display died.** The title draws black during its reload. A game that stops at that moment leaves a black fullscreen surface on a live KWin. What tells them apart is whether the cursor moves, Alt+Tab works and ssh answers. Ask the maintainer what he saw.

#### 33.53.2 What a burst does at nohole 3

A scene reload is thousands of VA operations in a second or two. Each goes through the ioctl with the VM's root PD reserved (and the new BO's resv) for the whole call. By kind (row numbers from §33.27's table):

| VA operation in the burst | Path at 3 | Page-table job queued on `vm->delayed` | Waits for user jobs? |
|---|---|---|---|
| REPLACE, new BO resident | 2a: covered, holds armed, a flush queued | the VALID update | no: only the new BO's moves |
| REPLACE, new BO not resident (a new import before its first CS) | 2b: skipped, pieces → the new `bo_va`'s pending list | none | no |
| REPLACE over a native old BO, or one that cuts a mapping | 2c / the remainder rule → stock (`native`, `remainder` counters) | the stock clear | **yes, every job of the VM in flight** (`EQ_OWNER`, `amdgpu_vm.c:1596-1602`) |
| UNMAP, or a BO freed (GEM close) with mappings | row 5 / row 9: stock | the stock clear (`amdgpu_gem.c:355-362` for the close) | **yes** |
| **A deferred mapping dropped before its first lister** (its BO freed, unmapped, or cut) | rows 9, 5, 11: its pending pieces → `vm->freed` | the stock clear | **yes** |
| A CS that finds an invalidated BO it cannot trylock | `handle_moved` with `clear = true` (`amdgpu_vm.c:1674-1689`, `:1312-1316`) | a clear | **yes** |

- **In steady play** the "yes" rows are rare: k10 and k11v8 had 0 cuts, native 0, and P groups only from small clears (§33.34, §33.37).
- **A scene reload is where they gather.** The views the old scene mapped are released, and imports made for the new scene may be dropped again before any job lists them. That is §33.27's `drop` and `unmapdef`, which run the stock clear by design.
- **Each such clear** sits at the head of `vm->delayed` and waits for every job of the VM in flight, while every later page-table job of the VM queues behind it (§33.1). That is §31's cycle, whenever one of those jobs waits for a label that a later job would write.

**What the counters do in a burst:**
- `skipped` and `pending` rise with the new imports, and `released` with their first listers.
- `holds` rises with the covered REPLACEs. Each hold is released from a `dma_fence` callback through a work item on `system_wq` (0006).
- `flushes` rises by at most one coalesced pass per update fence (0007).
- None of 0006-0008's counters counts the stock clears. 0009 adds that count (33.53.6).

#### 33.53.3 Where it can stall, how long, and whether it takes the display

**KWin's place.** KWin has its own DRM file, its own VM and its own root PD. Today it shares no BO with BC5's backend: the frame reaches KWin through RADV's swapchain in the emulator's Vulkan device, a separate VM, which the presenter fills by a CPU copy. So KWin's ioctls never wait on BC5's VM locks or reservations. What it does share with BC5 is device-wide:
- the GFX ring (one hardware FIFO);
- the `DELAYED` IB pool of page-table jobs;
- the GFX hub's VMID manager and its mutex;
- the KIQ;
- GTT/VRAM space and eviction;
- the reset domain.

The candidates below are each one of these.

| # | Candidate | Mechanism | How long | Display |
|---|---|---|---|---|
| **K1** | §31's cycle on BC5's VM | A stock clear from 33.53.2's "yes" rows heads `vm->delayed`. It waits for a standing job; that job waits for a label whose writer is held behind the clear. | Until that job's 10-s timeout, then the next waiter's: steps of 10 s. A failed queue reset (halted waves, §33.36 3) means a full reset, then gpu-watch at 60 s. | **Yes, if the standing job is on the GFX ring** (the dcb at its label wait, §33.14's shape). KWin's GL jobs queue behind it on the same ring until the timeout. Otherwise only the game stops, on its black frame. |
| **K2** | The `DELAYED` IB pool is full | Every non-immediate page-table job takes an IB from the device's `DELAYED` sub-allocator pool (`amdgpu_vm_sdma.c:47-58` picks it by `p->immediate`). The IB is freed only when that job's fence signals. Behind a stuck K1 head, about 1,024 jobs fill the pool. Then **every** later allocation, in any process, waits in `drm_suballoc_new` for a fence that needs that head. | As K1 | **Yes, whenever KWin, Xwayland or the emulator's RADV device needs a page-table update:** a new buffer mapped, or a BO revalidated after an eviction. The thread blocks in D. |
| **K3** | 0007's pass under the VMID lock | The flush work holds the GFX hub's `id_mgr->lock` across up to 7 KIQ write-and-waits (`amdgpu_gmc.c:868-906`, `gmc_v10_0.c:235-263`). `amdgpu_vmid_grab` takes the same mutex for every job of every process before it reaches a ring. If the KIQ does not answer (busy with a queue reset's UNMAP_QUEUES, or engine 17 never acks), each write-and-wait retries until its bound. | TODO(verify) the bound (`MAX_KIQ_REG_TRY` × (`MAX_KIQ_REG_BAILOUT_INTERVAL` + `MAX_KIQ_REG_WAIT`)). As I recall it, that is 1000 × about 10 ms ≈ 10 s per VMID, so up to about 70 s per pass. Each failure prints "failed to write reg … wait reg …". | **Yes:** no GFX or compute job of any process starts, KWin's included. **Made by 0007:** no stock path I know of holds `id_mgr->lock` across a KIQ wait (TODO(verify)). |
| **K4a** | 0006/0008's out-of-memory fallbacks | If `dma_fence_unwrap_merge` or `dma_resv_get_singleton` fails, `amdgpu_gem_va_update_vm` and `amdgpu_vm_bc5_release` wait on the CPU, uninterruptibly and with no timeout, for the root PD's READ fences, holding the root PD's reservation. | K1's cycle, on the CPU | Only through K1/K2. Rare: the allocations are small, `GFP_KERNEL`, and reclaim first. But a reload is BC5's memory peak. |
| **K4b** | The MMU notifier for a userptr | `amdgpu_hmm_invalidate_gfx` waits with no timeout for the BO's fences, in the thread that munmaps or mprotects, holding its `mmap_lock` (`amdgpu_hmm.c:64-87`). Every page fault of the emulator then waits on `mmap_lock`. | Until the fences signal (K1's steps) | No; the whole emulator stops. It matters only if the title's memory still has userptr BOs. Guest direct memory is udmabuf (§33.35); TODO(verify) that nothing else is. |
| **K4c** | Eviction under GTT pressure | Both scenes resident for a moment, against the 13-GiB GTT. A CS that validates a new import evicts another BO and waits on the CPU for its fences (`ttm_bo_wait_ctx`), holding the CS's reservations. **If KWin is the one evicting, KWin waits on BC5's fences.** | K1's steps | **Yes, when KWin allocates or revalidates under pressure** |
| **K5** | `handle_moved` spinning | §33.25's loop, fixed by the `bc5_place` exit. Listed so the capture can rule out a variant: a CPU spinning in `amdgpu_vm_handle_moved` / `amdgpu_vm_bo_update` under BC5's root PD. | Unbounded; a soft lockup only if it never sleeps | No, except through K2 if the spin allocates |
| **K6** | A pending entry that never gets its first VALID update | Not a stall by itself: the old BO and the old PTEs stay held (`pending`, `holds`). In a reload, it adds memory to K4c, and when the new BO is dropped it becomes a K1 head (row 9). | — | Through K4c and K1 |

**Lock order.** These are all the nestings 0006-0008 add:
- **root PD resv (+ the new BO's resv) → `kzalloc(GFP_KERNEL)`:** allowed, because dma_resv's lockdep priming puts `fs_reclaim` inside a reservation, and shrinkers only trylock.
- **root PD resv → `bc5_flush_lock` (spinlock) → `queue_work`.**
- **flush work → `id_mgr->lock` → the KIQ's `ring_lock` (spinlock).** The work holds no reservation (§33.18).
- **hold work → `amdgpu_bo_unref`:** for an import's last reference this may take the dma-buf's resv in `dma_buf_detach` (TODO(verify) in `e330c7ba`), with no other lock held.

None of these is taken in the opposite order by a stock path that I know of. So the new code adds **no lock cycle**. What can last is a **fence wait under a lock**: K3 (a mutex that every job of every process needs) and K4a (the root PD).

**The evidence already in hand for K2.**
- k10's stall left "1,023 page-table jobs of bc5-ring ran 5,220.9 ms after their user dependency" (§33.37 4).
- k9e's exit left "1,024 page-table jobs … behind the two compute timeouts" (§33.34).
- 1,024 is exactly a 1-MiB pool of 1-KiB IBs. TODO(verify) in `e330c7ba`: that `AMDGPU_IB_POOL_SIZE` is 1 MiB for `DELAYED` (`amdgpu_ib.c`), and that a page-table IB is at least 256 dwords (`AMDGPU_VM_SDMA_MIN_NUM_DW`, `amdgpu_vm_sdma.c`).
- **If both hold, the pool was full in both of those stalls.** Then any page-table update on the device waited, KWin's included. Ask the top: did the desktop freeze at k10's 09:40:22, and during k9e's exit at 08:03:40-50?

**Ranking, before the capture:**
1. **K1, with K2 on top of it, is the likeliest.** It needs nothing new: the burst is the first time drops and stock clears come in the thousands while standing waiters exist, and K2's cap has been seen twice.
2. **K3 is the one made by the patches** that can stop the display by itself.
3. **K4c** if the reload peaks GTT.
4. **K4a, K4b and K5** are the long shots.

**The "deprecated workqueue" line at every emulator start.** I cannot place it without its text. Two readings:
- **A deprecation notice.** Recent kernels rename `system_wq`/`system_unbound_wq` to `system_percpu_wq`/`system_dfl_wq`, and warn about a workqueue allocated without `WQ_PERCPU`/`WQ_UNBOUND`. That is printed once and harmless, and 0006/0007 allocate no workqueue.
- **"hogged CPU … consider switching to WQ_UNBOUND".** That would be a work item running for long on a per-CPU worker: a candidate is 0006's hold release.

**The test:** its exact text, and whether it also appears on a stock-module boot (an 0001-only boot's journal). `preflight` greps for both forms.

#### 33.53.4 The capture plan (root, on the box, every line streamed to the laptop)

**Files:**
- `kit/capstall443.sh` runs on the box as root.
- `kit/capstall443-laptop.sh` runs on the laptop and opens four ssh streams into local files: `pre.txt`, `kmsg.txt`, `sample.txt` and `kprobe.txt`.
- A box freeze keeps everything up to its last second, so no fsync is needed. Copy the box script to `~/bc5-work/exp0443/kit/` in a lock gap, then run:

```
QUICK_CMD='<the quick v5 command line>' bash kit/capstall443-laptop.sh <laptop dir>
```

Start it before the reproduction. ^C stops the streams and removes the kprobes.

**The streams:**

| Stream | What | Why |
|---|---|---|
| `kmsg.txt` | `sudo dmesg -w` | Every kernel line as it is printed: ring timeouts, resets, "failed to write reg", 0009's lines, and the sysrq output |
| `sample.txt` S lines, 1 Hz | `bc5_vm_nohole*` and `bc5_dbg_*` counters; per ring signalled/emitted (`amdgpu_fence_info`); allocations per sub-allocator pool (`amdgpu_sa_info`); GTT and VRAM used, MemAvailable; for the emulator and `kwin_wayland`: threads in D and S, and each D thread as comm@wchan | The run's shape up to the stall |
| `sample.txt` D lines | the dump, below | The stall itself |
| `kprobe.txt` | the bc5/* kprobes (33.53.5) | Who waits in which call, and for how long |
| `pre.txt` | preflight, kprobes-on/off | What this boot has |

**The VM's mapping count:**
- No stock file gives it without the VM's root reservation. `amdgpu_vm_info` lists BOs by state and reserves each root PD.
- **So take it from the trace:** with the amdgpu events on (`tstream443.py`, as in every run), the count is `amdgpu_vm_bo_map` minus `amdgpu_vm_bo_unmap` events, exact up to cuts, which `cut443.py` counts. Count it on the laptop afterwards.
- On a stall, the dump reads `amdgpu_vm_info` once, in the background (below).

**Triggers** (the top's, refined):
- **gfx signalled unchanged for `TRIG_S` = 1 s while emitted ≠ signalled.** During a load the GFX ring may simply be idle, which is not a stall.
- **or an emulator or KWin thread in D for `DSTATE_S` = 3 samples.**
- At most 3 dumps, at least 60 s apart. A D state during the reload's own disk reads may spend one: that dump is useful too.

**The dump, in this order:**
1. the quick v5, in its own process, killed after 20 s;
2. `echo w` and `echo l` to `/proc/sysrq-trigger` (into `kmsg.txt`);
3. the stack of every D task in the system, then of every thread of the emulator, KWin and Xwayland in any state;
4. `amdgpu_fence_info` and `amdgpu_sa_info` in full, the counters, memory;
5. last, in the background: `amdgpu_vm_info` (killed after 3 s) and the emulator's DRM `fdinfo` (after 2 s).

**What each would show, per candidate:**

| | `kmsg.txt` (incl. sysrq w/l) | S lines | stacks (dump) | kprobes |
|---|---|---|---|---|
| **K1** | after 10 s "ring … timeout" for the waiter; sysrq-w often empty for BC5 (its fence waits are interruptible, so S) | gfx and/or comp emitted > signalled and flat; sdma emitted = signalled (nothing given to SDMA); `DELAYED` allocations rising; 0009: `clears_pending` ≥ 1, `clear_max_ms` growing | BC5 threads in S in the CS wait or fence wait | `clear_freed` entries just before; then the `sa_new` rate climbs |
| **K2** | as K1 | `DELAYED` ≈ 1,024 and flat | **D threads with wchan `drm_suballoc_new`** (or its wait helper) in the emulator, and in KWin, Xwayland or kworkers if they needed one | `sa_new` with no `sa_new_ret` for > 1 s, from several PIDs |
| **K3** | "failed to write reg …"; sysrq-w: **drm_sched submit kworkers in `mutex_lock` ← `amdgpu_vmid_grab`**, and the flush kworker in `msleep` ← `amdgpu_gmc_fw_reg_write_reg_wait` | every ring flat with **emitted = signalled** (jobs never reach a ring) while CSes go on; 0009: `flush_running` 1, `flush_pass_max_us` large | the same in the D list | `flushw` with no `flushw_ret`; `kiqrw` calls of 5 ms or more, repeated; `vmid_grab` with no return |
| **K4a** | 0009's "no memory for a fence merge" | MemAvailable low; 0009 `oom_waits` +1 | a D thread in `dma_resv_wait_timeout` ← `amdgpu_vm_bc5_release` or `amdgpu_gem_va_update_vm` | — |
| **K4b** | sysrq-w: an emulator thread in `amdgpu_hmm_invalidate_gfx`, others in `rwsem_down_*` (mmap_lock) | the emulator's D count jumps | the same | `hmm_inv` with no `hmm_inv_ret` |
| **K4c** | — | GTT used near its size | a CS thread (S) in `ttm_bo_wait_ctx`; **a KWin thread there too** | `ttm_wait` with no return, from the emulator or `kwin_wayland` |
| **K5** | **sysrq-l: one CPU in `amdgpu_vm_handle_moved` / `amdgpu_vm_bo_update`** | `skipped` rising by thousands per second, `released` flat | the spinning thread in R | `bo_upd` (filtered to `clear == 1`) only if it is the clear path |
| **K6** | — | `pending` and `holds` rising without `released` | — | — |

**Can a read itself block on these locks?**

| Read | Lock taken | Verdict | How it runs |
|---|---|---|---|
| `/sys/module/amdgpu/parameters/*` | none (atomic reads) | safe | inline |
| `mem_info_gtt_used` / `mem_info_vram_used` | the TTM manager's usage (spinlock) TODO(verify) | safe | inline |
| `/proc/*/stat`, `comm`, `wchan`, `stack` | no driver lock | safe | inline, bash builtins, no fork per thread |
| `amdgpu_fence_info` | ring fence values, no sleeping lock TODO(verify) | safe | inline |
| `amdgpu_sa_info` | the sub-allocator's spinlock for a walk of ≤ ~1,024 entries | safe | inline |
| sysrq `w`, `l` | printk only; `l` by NMI | safe | inline |
| `dmesg -w`, `trace_pipe` | none | safe | own ssh stream |
| **`amdgpu_vm_info`** | **reserves every client's root PD (interruptible), holding the DRM file-list mutex** TODO(verify) | **blocks on K1/K2/K4a's root PD, and while it waits every DRM open and close waits too** | background, last, killed after 3 s, once per dump |
| emulator DRM `fdinfo` | the context manager's mutex (short) TODO(verify) | low risk | background, killed after 2 s |
| the quick v5 | the top's (register reads) | the top knows | background, killed after 20 s |
| `amdgpu_gem_info` | the file-list mutex for a walk of every BO | not needed | not read |
| `amdgpu_evict_*`, `amdgpu_gpu_recover`, `amdgpu_test_ib` | they **act** | never | not read |

`timeout -s KILL` cannot end a read in D. The script therefore never waits for the background reads: their lines arrive when they arrive.

**Cost of the sampler:**
- One fence and one sub-allocator read per second, and one `awk` each.
- A `/proc` walk for the PIDs every 10 s; thread states by bash `read`.
- On the laptop stand-in, a sample took 0.3-0.8 s of a slow MSYS shell. The box is faster.
- This is not a measurement run: performance numbers come from lean runs only.

#### 33.53.5 Guards that need no rebuild

- **What is not in this kernel:** lockdep (`CONFIG_PROVE_LOCKING`) and the hung-task detector. `preflight` reads the config to confirm both, along with `CONFIG_KPROBE_EVENTS` and `CONFIG_OPTPROBES`.
- **The stand-in for the hung-task detector** is the sampler's D-state trigger, plus sysrq-w.
- **Kprobes** (`kit/capstall443.sh kprobes-on`, into their own trace instance `bc5stall`, 2 MiB per CPU; separate from `tstream443.py`'s top-level buffer). Entry and return, with `maxactive` sized for blocking callers:

| Probe | Shows |
|---|---|
| `drm_suballoc_new` (+ret) | K2: who waits for a page-table IB, and for how long |
| `amdgpu_vmid_grab` (+ret) | K3: the VMID-mutex wait of every job |
| `amdgpu_vm_bc5_flush_work` (+ret), `amdgpu_gmc_fw_reg_write_reg_wait` (+ret) | K3: 0007's pass and each KIQ round trip |
| `amdgpu_vm_clear_freed` (+ret) | K1: every stock clear queued, from which thread |
| `amdgpu_vm_bo_update` with `clear == 1` only | K1 via `handle_moved`'s clear path |
| `amdgpu_hmm_invalidate_gfx` (+ret) | K4b |
| `ttm_bo_wait_ctx` (+ret) | K4c, and whether KWin is the waiter |

- **What preflight checks:** that each symbol is in `/proc/kallsyms` (a static function can be inlined away), and it prints `kprobe_profile` (missed hits). The kprobes cost about 0.1 µs per hit with optprobes. `amdgpu_vmid_grab` and `drm_suballoc_new` fire per job, a few thousand per second.
- **Arms that split the candidates, with no rebuild:**
  - **3 with BC5's residency on** (k9e's arm): nothing is deferred, so no drop becomes a stock clear. If it still freezes, 0008's deferral is not needed for it.
  - **2 with residency on:** no deferral code runs at all, but the flush work still does. If it still freezes, it is not 0008.
  - **0:** stock. A freeze there is §31's, as before 0006.
  - The parameter is 0644 and read per REPLACE, so it can change between runs on the same boot.
- **Not recommended:** `drm.debug` (floods the log) and a lower `lockup_timeout` (it changes the reproduction).

#### 33.53.6 Patch 0009 (debug only; written, not built)

`backend/kernel-patches/0009-amdgpu-vm-nohole-debug.patch`, on 0008 (3 files, +127/-3, md5 `bb9f5128`). **No behaviour change, no new wait, no new lock.** Ten read-only parameters `bc5_dbg_*` (the sampler reads them as `dbg_*`), plus rate-limited lines:

| Parameter | What | Line |
|---|---|---|
| `clears`, `clears_pending`, `clear_max_ms` | every stock clear (`amdgpu_vm_clear_freed`), timed from queueing to its fence by one `dma_fence` callback: the count, those not yet signalled, the longest | a stock clear of 1 s or more, with its address range |
| `dropped` | pending pieces sent to the stock clear: BO freed (row 9), unmapped (row 5) or cut (row 11) before a VALID update | — |
| `oom_waits` | the out-of-memory CPU waits of 0006/0008 (K4a) | each one, with its place |
| `flush_running`, `flush_wait_max_us`, `flush_pass_max_us` | 0007's work: running now, its longest fence wait, its longest pass under the VMID mutex with its KIQ flushes (K3) | a pass of 100 ms or more, with its VMID count |
| `hold_works`, `hold_work_max_us` | 0006's hold releases on `system_wq`: queued and not run, the longest | a release of 100 ms or more |

- **Cost:** an atomic per event, plus a 40-byte `kmalloc` and a fence callback per stock clear, and two `ktime_get` per work.
- **Checked on the laptop:**
  - **How it was made:** generated from the new sides of 0006-0008, so every context line is the patched text, with each line mapped through the later patches.
  - **Synthetic tree:** I built a tree holding 0006-0008's new sides at their final line numbers, and the three patches agree at every mapped line. `git apply --check`, then `git apply`, pass on it: 13 hunks, 3 files, at least 3 lines of context on each side.
  - **Compile check:** the new helpers, `pending_follow`, the flush work and the hold works compile with `clang -std=gnu11 -Wall -Wextra -Wdeclaration-after-statement -Wmissing-prototypes -Wformat=2` against stand-in kernel types. The only errors are two of 0008's counters that the excerpt cut off from their users.
- **Not checked:** the real tree, the real headers (`ktime_ms_delta`, `atomic_long_try_cmpxchg` and `pr_warn_ratelimited` exist upstream; TODO(verify) in `e330c7ba`), and the build.
- **Build** (only on the top's word): the x443w recipe with `PATCH="0001 0003 0006 0007 0008 0009"` into a new directory. First `git apply --check` there. It is a new module, so its boot needs the maintainer's standing permission for the ten-ring module to extend to it, or his word.

#### 33.53.7 What would settle it fastest

1. **The maintainer's view at the freeze:** did the cursor move, did Alt+Tab work? That splits "the game stopped" (K1 alone, K4b) from "the device stopped" (K1 on the GFX ring, K2, K3, K4c).
2. **The top's records of k10 09:40:22 and k9e 08:03:40-50:** did the desktop freeze while the 1,023/1,024 page-table jobs were held? If so, K2 is real today.
3. **The "deprecated" line's text**, and whether a stock boot prints it.
4. **The reproduction with the capture on, at 3.** If it reproduces, repeat at 3 with residency on, then at 2.

**What fixes would look like, for each verdict** (sketches; nothing written):
- **K1/K2:** BC5 must not let a stock clear meet a standing waiter. That means:
  - no drop of a not-yet-listed import while waiters stand: keep it until its first lister, or until the queues drain;
  - cut nothing;
  - make every cover an import.
  - On the kernel side, §33.3's deferral of true unmaps (the clear waits on the CPU side, so it never heads `vm->delayed`) would take K1's heads off the entity, and so K2's cap too.
- **K3:** do the 0007 flush without holding `id_mgr->lock` across the KIQ wait (read the owners under the lock, flush after), or skip VMIDs whose owner changed.
- **K4c:** BC5 releases the old scene's imports before it imports the new one, as far as the title's order allows.

#### 33.53.8 The kit made ready (the top's list of 11-27 night), and 0009's role

- **Every stream is now written twice.**
  - On the laptop, through ssh, as before.
  - On the box, through `kit/fsynctee443.py`, into `BOXOUT` with `fdatasync` every 0.2 s. A dead laptop or a dropped ssh loses at most 0.2 s of the box copy, and the box side keeps writing.
- **The call** is now `bash kit/capstall443-laptop.sh <laptop dir> <new box dir>`.
  - It refuses a `BOXOUT` that already holds a `sample.txt`.
  - Its ^C path ends the box-side loops (`pkill -f capstall443.sh`, `dmesg -w`) and removes the kprobes.
  - The kit is `capstall443.sh`, `capstall443-laptop.sh` and `fsynctee443.py`, to be copied to `~/bc5-work/exp0443/kit/`.
- **Laptop dry run:**
  - Setup: `SSH_CMD="bash -c"`, no sudo, and the fence and sub-allocator stand-ins of §33.53.4. The sampler's own run used a stand-in trigger of 2 s.
  - The four streams came out byte-identical in both copies, and one dump fired.
  - **Two stand-in artefacts were fixed:** Windows Python has no `fdatasync` (it falls back to `fsync`), and `os.open` there needs `O_BINARY`; both are no-ops on the box.
  - **Not exercised on the laptop:** `pkill` (absent in MSYS), sysrq, and the kprobes. On the box, `preflight` shows the kprobe support and the symbols first.
- **0009: not needed for the first reproduction.** The capture can tell the candidates apart:
  - K1 from K2 by the `DELAYED` pool count and the D threads in `drm_suballoc_new`;
  - K3 by `flushw`/`kiqrw`/`vmid_grab` and by emitted = signalled on every ring;
  - K4a-c by their stacks and kprobes;
  - K5 by sysrq-l.
- **What only 0009 adds** is each stock clear's queue-to-signal time, and the dropped-piece count: the K1 head's identity, beyond the `clear_freed` kprobe's "a clear was queued".
- **So 0009 stays a patch file, unbuilt.** It is for the case where `preflight` finds no kprobe support, or the first capture leaves K1's head unnamed.

#### 33.53.9 The workqueue line, placed

The top read the crashed boot's journal. There is one line, at 20:36:21.377660, 1 s after the play's start:

```
workqueue: work func amdgpu_vm_bc5_flush_work [amdgpu] enqueued on deprecated workqueue. Use system_{percpu|dfl}_wq instead.
```

- **It comes from 0007's own `queue_work(system_unbound_wq, &vm->bc5_flush_work)`** (`amdgpu_vm_bc5_flush_after`). It is the first of 33.53.3's two readings: the kernel's notice that `system_unbound_wq` has been renamed `system_dfl_wq`. It is printed once per work function, at the first queueing.
- **The work runs as before.** The line says nothing about blocking, and K3 stays as written.
- **Hold releases are not named:** 0006's `schedule_work` goes to `system_wq`, and no line names them. TODO(verify) whether the notice covers `system_wq` too, or only one notice is printed per boot.
- **For a later rebuild** (not for the reproduction): `system_dfl_wq` in 0007, if the box's headers define it, which removes the line. It changes nothing else.

### 33.54 The direct-display slot as one script (the top's call of 11-27 night, stock, at most 20 minutes)

**Files:**
- `kit/dpyslot443-deploy.sh`, run on the laptop from the worktree's root, packs the slot's own kit into a **new** box directory, `~/bc5-work/exp0443/slot-dpy-20261127/`. It refuses if that directory exists, and checks the md5 list after unpacking. The kit is:
  - `dpyslot443.sh`;
  - `x443d.sh` and `dpy443.c` `064713ea`;
  - `x443q.sh`;
  - the presenter sources at 0e73508c.
- **On the box**, the slot's own script:
  - `bash ~/bc5-work/exp0443/slot-dpy-20261127/kit/dpyslot443.sh --dry` runs only the checks and prints the cases;
  - the same command without `--dry` is the run.
- `x443d.sh` and `x443q.sh` take their base from `X443_E`, which defaults to `~/bc5-work/exp0443` as before. So the slot builds from its own frozen copy and touches nothing else in the kit.

**What it refuses on (exit 75):**
- a BOX-LOCK that is held or stale;
- a running emulator;
- any GPU kernel line since boot (ring timeout, reset, page or protection fault, gpu-watch), from `sudo -n dmesg`, else `journalctl -k`, and if neither is readable;
- a patched module (`bc5_vm_nohole` present): this slot is stock only;
- no Wayland socket;
- a missing kit file;
- `slot4-*` files already in `~/bc5-work/exp0443/dpy-20261127/`.

**The lock.** It is checked and written under `flock` on `~/bc5-work/.BOX-LOCK.flock`, then read back: the take fails if the line changed. The EXIT, INT, TERM and HUP traps empty it only while it holds this run's line, and append the rc to BOX-QUEUE. Writers that do not use the flock are covered by the read-back only.

**The run:**
1. Build dpy443 (x443d) and display-min (x443q), 300 s each at most.
2. The cases, each under a timeout, output in `dpy-20261127/slot4-<case>.txt`. Before each, a new GPU kernel line or an emulator start ends the series (R55/R60). Dim near-identical greys only.

| Case | Command | Timeout |
|---|---|---|
| d-show4 | `dpy443 --show --size 3840x2160 --format xb30 --modifier 0x0200000000801b02` (VRAM) | 120 s |
| d-show5 | the same with `--domain udmabuf` (BC5's real case) | 120 s |
| d-show6 | `dpy443 --show --subsurface` | 120 s |
| d-timer, d-timer-rr20, d-timer-rr1 | `systemd-run --user --scope dpy443 --timer [--rr 20 \| --rr 1]` | 60 s each |
| m-show, m-sync, m-stall | `display-min --show` 4K XB30 tile 27 udmabuf, plain / `--sync` / `--stall-every 30`, each with `--log slot4-m-*.csv` | 60 s each |

**Expected length:** about 1 minute of builds, 3 × about 45 s of dpy443 shows, 3 × 17 s of timers and 3 × about 6 s of display-min. About 5 minutes, at most 15 by the timeouts.

**Laptop dry run** (stand-ins: shims for `sudo`, `dmesg`, `pgrep`, `flock` and `systemd-run`, fake build scripts that produce fake binaries, and a fake socket path through `DPY_SOCK`, which is a stand-in hook only):

| Run | Result |
|---|---|
| `--dry` | the checks pass, and the nine cases are listed |
| a held lock | REFUSED, rc 75 |
| the full run | lock taken, both builds, all nine cases (a case cut by its timeout gives rc 124 and the series goes on), lock released, both lines in BOX-QUEUE |
| a second run | REFUSED: the `slot4-` prefix is used |
| a GPU line after the first case | STOP before the second, rc 3, lock released |
| a GPU line at start | REFUSED |
| TERM during a case | rc 143, lock empty, BOX-QUEUE "released by its trap, rc 143" |
| HUP during a case | rc 129, the same |

**Not exercised on the laptop:** the real builds, the Wayland runs, `flock` itself (absent in MSYS, shimmed), and rtkit.

**One laptop-only lesson:** a TERM sent to a backgrounded shell *function* that runs the script reaches the function's subshell, not the script. The script then died without its trap and left a stand-in lock line. On the box the script runs as its own process, under ssh or in a terminal, so its traps get the signal.
