# Experiment 0448: box test series, one entry per series

What every series of box runs showed. The raw records (fault records, logs, screenshots) stay off git; record ids are
the names of their folders on the box (`~/bc5-data/captures/faults/<id>`). "Clean" means the run presented to its end
with exit 0 and no GPU kernel line. Titles are "first", "second" and "third" (`README.md` names them). Runs are the
za runner (first title, 200 s), the zs runner (second title, 240 s, keys at 70 s) and t3run (third title, 180 s, lean,
screenshots at 60/120/170 s). Since 2026-12-04 a title's first failure ends its runs in a series.

## 2026-12-03

| Series | Build and words | First title | Second title | Third title | Verdict |
|---|---|---|---|---|---|
| kitRd acceptance | fw448 + eo448 v2 | normal 0/3 (faults 16.8 s, 17.1 s, one box-down), lean 0/3 (154 s, 36 s, 6 s); `FLIP_WAIT=0`: 0/3 box-down | lean 2/2, normal 1/1 | clean 29.4 fps | fw448 no help |
| kitRe (no bounds, nb448) | every timed bound off | normal 0/3 (26-32 s), lean 0/3 | — | — | no other wait held 1 s; the bounds did not hide the bug |
| kitRe + `FLIP_WAIT=0` | | normal 0/3 box-down | — | — | |
| kitRf (head first at a flip-label wait) | fh448 | normal 3/3 no GPU line but flips stopped at 758 (not clean), lean 0/3 | lean 2/2, normal 1/1 | fault 116 s | rejected |
| kitRf third-title A/B | `FLIP_HEAD=0` / `NO_BOUNDS=0` | — | — | faults 69 s, 65 s | not the two parts |
| kitRg / kitRh | catchers | normal: flip-label wait held (Rg); fault 74 s (Rh) | — | normal fault 49.6 s (lost early writes, r438) | data for 0448 |
| kitRi | lw448 | normal 3 of 7 clean, lean 1/3 | lean 2/2, normal box-down (page fault) | clean, colours OK | first clean first-title runs |
| kitRi A/B | `LOST_WRITES=0` | normal 1/3 | normal 1 fault at exit, 1 clean | — | lw448 neither helps nor harms |
| kitRk (who zeroes the slot set) | zw448 | caught on run 2 (box-down) | — | — | the acb never wrote; not a zeroing |
| kitRk + stall sampler | | caught on run 1 | — | — | a stuck CP wait, no waves |
| kitRm | ip448, pm448, rl448 | normal 0/3, lean 1/3 | 3/3 | fault at exit | worse |
| kitRo | five "everything on the GPU" words | 0/6 | lean faults 231 s, 241 s | — | stopped; much worse |
| kitRo one word at a time | each of the five alone | each box-down; all off clean | — | — | inconclusive, one run each |
| kitRo memory baseline | all five off, hostshare | 1/3 clean; the clean run's lowest MemAvailable 0.19 GB | — | — | memory is not the cause |
| kitRp / kitRq (rule 2, import on a seen GPU write) | `WRITE_PROMOTE` | 0/3 at 5.5-5.9 GB free | page faults 8.9 s, 9.7 s | page fault 2.6 s / 5 fps | laid aside |
| kitRq + post-filter catcher | `PF=1` | caught on run 1 | — | — | the acb never started |
| kitRr (F4 order) | `F4_ORDER` | 0/5 box-down | lean and normal clean | clean | not F4 |
| kitRr + VA log | `BC5_0439_VA_LOG` | caught on run 1 | — | — | no-op REPLACEs with a dcb in flight |
| **kitRt** | VA_SAME (nr448) | **normal 3/3, lean 3/3 (58-59 fps)** | lean 1/1, normal 1/1 | clean 28.5 fps | the first title's hang found (F948) |
| kitRu (swap candidate) | defaults | normal 3/3, lean 2/3 | normal box-downs 2 of 3 | clean | not swapped |
| kitRu A/B | arm K (all old) / `NO_BOUNDS=0` | — | K 2/3, `NO_BOUNDS=0` 3/3 | — | nb448 broke the second title |
| kitRu + `NO_BOUNDS=0` | | normal 3/3, lean 3/3 | normal and lean: fault at the stop | — | |
| exit comparison | shared (k) / kitRv | — | (k) 2/2 clean; kitRv hang at 229.9 s | — | regression in kitRv |
| kitRv + `REL_L2=0` | | normal 2/2, lean 2/2 | 3 of 4 (one exit fault) | — | rl448 broke the second title (F949) |
| **kitRw re-acceptance** | defaults | normal 3/3, lean 1/2 | normal 4/4, lean exit fault (old, F950) | clean 28.8 fps | **swapped 2026-12-04 00:07** |

## 2026-12-04

| Series | Build and words | First title | Second title | Third title | Verdict |
|---|---|---|---|---|---|
| shared kitRw smoke | | lean exit fault, normal exit 65 at 188 s (the title's own assertion) | lean clean | — | |
| kitRx (exit fix) | EXIT_QUEUED, EXIT_REAP | lean 3/3, normal 2/2, every exit clean | lean 2/2; normal 3 of 5 (two mid-game F946 hangs) | clean | not swapped |
| **kitRy** | + SUBMIT_GATE (F951) | lean 2/2, normal 2/2 | normal 6/6 without a mid-game hang (one exit fault), lean clean | clean 28.3 fps | **swapped 02:28** |
| shared kitRy smoke | | lean clean 59 fps; normal assertion at 198 s | — | — | |
| kitRz (assertion catchers) | TITLE_ASSERT, WAIT_TRACE | normal 6/6 clean | — | — | assertion rare (2 in ~16) |
| kitS0 (exit walk ex448g) | defaults | 4/4 | normal 4 of 6 (F946 at 208.6 s and 168 s), lean fault 5.4 s | clean | F946 still there; not swapped |
| kitS0 + slot trace | SLOT_TRACE, ZW_RANGE | — | normal 5 of 8 (faults 12.9 s, 72 s, 10.4 s: a kernel hold after a VA change) | — | data for kitS1 |
| kitS1 (deferred unmaps, VA_HOLD) | defaults | — | normal: clean, then fault 78.8 s (a CS ioctl stuck in the kernel, record 20261204-094316) | — | stopped at the first failure |
| kitS1 + cs448w (kernel stacks of a stuck submit) | defaults | normal: ended by itself at 39 s after the opening video, no record (play.log only); probably F935's class (the kernel's OOM kill at the memory floor), made likelier by VA_HOLD's held unmaps (up to 1 GiB at once); the kernel's OOM line would confirm | normal 5 clean, then run 6 a junk-read fault at 209.5 s (record 102341: the stale-0 face, F848's class) | lean: hang at 51.9 s, record 102724 (an old early third-title shape: kitRg 49.6 s, kitRf 65/69 s) | stopped at each title's first failure; VA_HOLD left out of kitS2 |
| kitS2 (F3 restored, XQ_PRESET) | defaults; second title with SLOT_TRACE | lean: the box went down at 7 s (run za-SW1-111855, record 20261204-111905, a hang with no fault, no journal in lean); it started on the fresh boot after the 11:18 reboot, with 12.4 GiB of direct memory pinned, 854 MB available and memory PSI full about 6 %: the memory-wall shape or L09, not separable from the record; the kernel log of the 11:18 boot would decide | normal 5 clean (no F946), then run 6 a hang at 12.6 s with no keys (record 20261204-111727): dcb #840 stood on the +0x038 slot (L07's fingerprint) but its writer, acb #842, stood with every wait met, right after about 540 new GPU mappings: read as L09 (kernel hold behind a page-table update), not F946; no kernel line read | clean, 29 fps | kitS3 adds fk450 (L09: ReleaseFlexibleMemory keeps the range mapped) |
| kitS3 (kitS2 + event flags decided at Set EVF_SETTIME, semaphore queue head SEMA_HEAD, flexible-release catcher FLEX_LOG; + exp 0450 items 2-4: ring order RING_DEPS=dcb with the stand-off guard, bound counter GIVEUP_COUNT, grid copy ARGS_COPY; + fk450: a released flexible range stays mapped, FLEX_KEEP; unit dace7578, memory.cpp fa5f2a1a, export direct.cpp 8b628407; built normal aecf016f, lean b3ca247a, archive 9db38479, backend tests passed) | defaults | every title hung within seconds (second normal 11.3 s, first lean 11.4 s, third lean 3.3 s); bisect on the third title: RING_DEPS=0 played 130 s (an exit hang after), + FLEX_KEEP=0 clean (FLEX_KEEP had no call to act on); rd450's guard missed the submit gate's prologue wait: fixed in mkr450c.py, unit d6b70e5b, to be rebuilt | | | |
| fixed kitS3 (unit d6b70e5b: rd450's guard with the submit gate rule; built normal 52c571d1, lean c718865c, archive a5591c48) | defaults (RING_DEPS=dcb) | normal: hang at 14.3 s (record 20261204-123706: a dcb on `0x12004b5838`, its writer the next acb on ring 0 with no wait never ran; 0 gate skips) | lean: hang at 44.9 s (record 20261204-123945) | hang at 3.3 s (record 20261204-124136) | RING_DEPS off by default from kitS4 (L06: not restored, guard incomplete) |
| kitS4 (kitS3 with RING_DEPS off unless set, unit a732714d, mkr450d.py; FLEX_KEEP, EVF_SETTIME, SEMA_HEAD on; + the FIFO mutex hand-off MUTEX_FIFO, KytyPS5 e87fb8c8, pthread.cpp 6327b09f) | built from 6105e468 (normal f236e2c1, lean 35d86c38) and run with RING_DEPS=0 and TITLE_ASSERT=1 | normal run 1 clean to 200 s; series continuing | normal run 1: fault at 195.0 s (record 20261204-125436): SQC (inst) at VA 0 (F405), the acb's part starts with three zero dwords behind a queue-state prefix of program 0; L22 | | kitS5 adds pg450 (L22) |
| kitS5 (kitS4 + the acb part guard PART_GUARD, unit 0980509b, mkr450e.py) | defaults; first title normal with TITLE_ASSERT=1; read the pg450 lines of every normal run | normal 2/2 clean; the remaining runs going | 2 clean, then the early hang at 12.0 s (record 20261204-133706): the GFX head dcb at a `== 0` wait on `0x12004b5838`, its writer the next ring-0 acb never done, +4 mappings from that acb's own sync; L09's class, L23 | clean at 32.3 fps (about 29 on earlier kits) | the early hang is not pg450's (no pg450 line fired); kitS6 adds wf450 (L23) |
| kitS6 (kitS5 + writer first WRITER_FIRST, unit e254ab8a, mkr450f.py) | defaults; first title normal with TITLE_ASSERT=1; on the second title's normal runs the gpu_scheduler, amdgpu and dma_fence tracepoints; read the wf450 lines of every normal run; built normal e08bdaba, lean f4d4477c | normal 2/2; lean 1 clean (59.47 fps), lean 2 box-down at about 69 s (record 20261204-150029): a gfxhub page fault in kwin_wayland's VM (CPG, `0x800000003000`, status `0x00700C30`), then gfx_0.0.0 timed out on kwin's job and its reset failed; no F-row has this fingerprint | normal 4 runs with tracepoints, no early hang; run 3 (zs-NW1-143054) presented to its end, then comp_1.1.0 timed out at the stop (exit class, F950; trace lost) | lean hang at 34.2 s (record 20261204-150238): gfx_0.0.0, comp_1.2.0 and comp_1.1.0 timed out together; comp_1.1.0 polling a WAIT_REG_MEM (devcoredump 150247): F946's shape | not swapped; the hold opened the submit gate (F951) at every hold; kitS7 removes that (wf450b) |
| kitS7 (kitS6 with the hold keeping the submit gate closed, unit 1541d432, mkr450g.py) | defaults; third title normal first, then lean; first title lean at least 3; second title with tracepoints; built from 7518cb96 (normal fdc45188, lean 76ad8479) | lean 1 clean (59.06 fps); lean 2 (za-SW1-153116) hang at 180.5 s (record 20261204-153421; frame time up to 5402 ms before it): only comp_1.1.0 and comp_1.2.0 timed out, both resets succeeded, no GFX timeout and no page fault; devcoredump 153431: compute queues of the title's VM polling WAIT_REG_MEM64 inside their IBs; not the shape of kitS6's 150029 (a fault in the compositor's VM, GFX reset failed); A/B with WRITER_FIRST=0 running | normal 6/6 with tracepoints (traces kept), lean 2/2 | normal clean, lean clean 27.23 fps | not swapped; first title stopped at its first failure |
| kitS7 A/B, `BC5_0450_WRITER_FIRST=0` (same binaries) | first title lean only | 4/4 clean (161431, 161812, 162213, 162609; 58.8 / 56.2 / 48.7 / 56.9 fps); a GPU-idle stall of 18.9 s at 120 s in 162213 that recovered | — | — | the multi-second GPU-idle stalls at the memory wall (90-120 s, up to 17.3 s) are in most first-title lean runs since 12-03 on every kit, kitRw and kitRy included (MangoHud): old, F941's "stalled on memory"; the WF=1 timeout of 153421 is not shown on any earlier kit |
| kitS8 (kitS7 with no hold that a job on the GPU waits on, unit 0f294bee, mkr450h.py) | the top's acceptance; built from 66ed9329 (normal 67c4cf71, lean af7ea8ac) | lean 4/4 clean (57.8 / 54.5 / 58.8 / 53.4 fps; frame-time max 1017, 8405, 284, 11418 ms: F941 stalls, no timeout); normal 1 clean; normal 2 (za-NW1-171341, record 20261204-171618) hang at 147.1 s: only comp_1.1.0 timed out (17:16:08, reset succeeded), devcoredump 171608 with the compute queue in its IB, header dump cycling `c0079300`: 153421's shape. With the journal: the head acb #27950 (q32) stood at its last wait, on 0x400202f80, unmet at the host's 2-s timeout and met after the reset. The game thread spent 10,204.7 ms inside one kernel CS call (frame profile at 137.079 s), from 126.856 s until the ring reset; nothing was on the GFX ring. MemAvailable 554 MiB, swap 2.06 GB, GTT 13,013 of 13,312 MiB | normal 1 clean; normal 2 (zs-NW1-172254) presented to its end, exit 0; at the stop comp_1.1.0 timed out (17:27:07, thread bc5-ring, reset succeeded). Trace: the last emulator compute job (fence 5578:26928) was queued by bc5-ring 8 ms after the last dcb, after the exit drain had found every job done ("every job completed after 0.006 s", EXIT_QUEUED 1). F950's remainder | normal clean, lean clean 28.92 fps | not swapped. First title: the hang is the class of 153421 and not wf450's (wf450c in force, no hold involved). The one GPU-mapped userptr BO of the run is the submit gate's page (layout-mappings.txt: one non-shared mapping, 4 KiB at the emulator's own address). That points at a cycle through the MMU notifier: the notifier waits for the GPU job, the job waits for a label, and the label's writer is the game thread's CS, blocked on the notifier. Second title: F950 |
| kitS9 (kitS8 + the gate page pinned GATE_PINNED, the CS wchan catcher CS_WCHAN, the exit drain after bc5-ring's passes EXIT_QUEUED_DRAIN; unit fbed7a8f, mkr450i.py) | the top's acceptance; built normal 9b7135e1, lean 5bf8959c, archive 26d34fd0 (the first B1 stopped at boxf4448.sh's word check: the chain's EXTRA_GAINED lacked the three new words; fixed, chain 3ade9fa3) | lean 4/4 clean (49.2 / 57.5 / 57.8 / 57.4 fps; an F941 stall of up to 20.1 s in run 1, recovered, no timeout); normal 2/2 clean | normal 6/6 clean, no GPU line at the stop; lean 2/2 clean | normal clean, lean clean 29.32 fps | ALL CLEAN 16/16; SWAPPED 2026-12-04 19:19:25 (tree diff 56c441ae, unit fbed7a8f, export direct.cpp 8b628407; undo `undo0448frs9.sh` to kitRy). 171618's class (L24) and F950's exit fault did not come back in these runs; neither is proven gone by 16 runs |

Fault record ids by series (2026-12-03/04, for 0448's readings): kitRd 110509, 110650, 110849, 111313, 111526, 111722,
113649, 113930, 114157; kitRe 115318, 115521, 115734, 120528; kitRe/FLIP_WAIT=0 121222, 121445, 121744; kitRf 123910,
124145, 124359, 130117, 130951, 131229; kitRh 135144; kitRg third title 132505; kitRi 140922, 141201, 141815, 142434,
143842, 144625, 144852, 145503, 150050; kitRk 152220, 152846; kitRm 155306-162357; kitRo 163522-165414, 170358-171628;
kitRp 173527-174255; kitRq 175815-180715; kitRq+PF 181116; kitRr 182835-183829; kitRr+VA 190249; kitRu 202718,
204612, 210014, 212023, 220810, 221343; kitRv 223029, 225037; 2026-12-04: kitRw smoke 001714; kitRx 010236, 012521;
kitRy 020228; kitS0 075911, 082157, 082340; slot trace 090603, 091321, 091459; kitS1 094316, 102341, 102724.

## Today's classes against the history (2026-12-04)

The second title's labels and symptoms of 2026-12-03/04 were found before under other row numbers. Before a new F-row
is named, grep `docs/HANDOFF.md` and `experiments/` for its label addresses, owner values and program addresses.

**The slot rows.** The slot words step by 0x400 from `0x12004b33c8` (F853) and form two words per slot:
- **+0x3c8**: `…33c8`, `…37c8`, `…4bc8`, `…4fc8`, `…77c8`, owner value `0x9076d6d8c`. An acb waits on it `== 0`; a
  dcb frees it.
- **+0x038**: `…3c38`, `…4438`, `…4c38`, `…5438`, `…7838`, owner value `0x907616589`. A dcb waits on it `== 0`; an acb
  frees it.

The title's CPU arms both, about once a frame (F282, F283), and the GPU frees them with a RELEASE_MEM.

| Today's class | Records | The same in the history | What the history says |
|---|---|---|---|
| **F946, the stand-off** (acb on +0x3c8 reading `0x9076d6d8c`, dcb on +0x038 reading `0x907616589`, each the other's writer) | kitRu 204612, 210014, 220810; kitRx 010236; kitS0 075911, 082157 | **F262, F263, F264, F270, F279, F283** (2026-10-21..25: the GFX wait on `0x12004b3c38` reading `0x907616589`, "cleared by nothing the host tracks"; the compute label `0x12004b4fc8` still armed with `0x9076d6d8c`); **F866** (2026-11-20: the dcb's give-up on `…3c38`, `…4438`, `…4c38`, `…5438`, and k438b's 12-s host-made cycle on `…77c8` and `…7838`) | Then, the CPU-side 8-ms give-up (`BC5_DIRECT_DCB_WAIT_MS`) let the dcb run ahead, which hid the stand-off and made a race (F262's machine-downs). r438 (F867) removed the give-up by ordering writers first. Since exp 0443 the waits are kept for the GPU with no give-up, so the stand-off now stands. F283 left open whether the title rings late or the host submits late. |
| **The junk read in the queue-0 acb** (TCP READ at `0x420400570000` or `0xdfac00000000`; indirect dispatches of `0x909936c00` with grids up to 1.8e19 groups) | kitRi 143842, kitRx 012521, kitS1 102341 | **F848, F852, F853, F858, F865** (2026-11-16..20: an acb's `== 0` wait on a +0x3c8 slot word passed on a stale 0, then `0x909936c00` ran indirect dispatches on junk grids up to 1.8e19 and read junk addresses). **F403** (the GFX-form `DISPATCH_INDIRECT` that never ends) is probably the same face; not verified. F92's junk top byte (October) is not this: its low 40 bits were valid heap addresses. | F848's cause: the wait met a 0 left from the previous use, because the title's CPU had not yet re-armed the slot. The fix then was F3, `BC5_DIRECT_XQ_ACQUIRE` (preset a stale label to busy at the writer's submit), with F4 (a kernel fence from the waiter on the writer). F859 baked F10, F2, F4, F16 and F18 and **removed F3** ("no tested run had it"). F852 and F853 showed F3's limits: the waiter submitted before its writer, and labels learned only from a met wait. |
| **The kernel hold, E1** (one half held in the scheduler after a mapping change) | slot trace 090603, 091459 | **F948** (the first title, no-op REPLACEs); exp 0439's S1/S3 traces and exp 0443 §31 (a page-table clear syncs to every job of the VM) | Fixed for unmaps by kitS1's `BC5_0448_VA_HOLD`: 0 in 6 runs. |
| **The kernel hold, E2** (a CS ioctl stuck in the kernel for about 10 s, until the kernel's job timeout ends the running dcb) | slot trace 091321, kitS1 094316 | **F866's u438sK2** (2026-11-20: "its writer … was already in the kernel and did not run until the GFX job was reset … amdgpu's VMID flush is the candidate, TODO(verify)") | Open. cs448w (kernel stacks at a stuck ioctl) is the catcher; it has not fired yet. |
| **The exit fault** (F950) | kitRy 020228, kitRx and earlier exits | exp 0439's exit drain (pl439); nothing older | ex448g (kitS0) for the walk; kitRx for the queued work. |

**The two slot faces are one race.** The title submits the frame's dcb (which frees the slot at its end) and re-arms
the slot from its CPU after the submit call; the acb waits for the slot to be 0.
- **The GPU frees before the CPU re-arm:** the owner value overwrites the 0 and the acb stands. That is F946's
  stand-off, which the submit gate (F951) closes by holding the call's GPU work until the call returns.
- **The acb's wait runs before the CPU re-arm:** it sees the previous use's 0 and runs before its data is ready. Junk
  grids follow: F848 and today's junk read. This side is what F3 closed. F3 has not been in any build since F859
  (2026-11-18), and the gate does nothing for it.

**Checked in the current unit (`ef4ade1e`, and kitS0's `15924f6a`):**
- F10, F16 and F18 (ho430) are present, and so is F4 (`add_next_submit_dependency`).
- F3 is absent: no `XQ_ACQUIRE`, no preset code. It was removed by decision in F859, not lost in a refactor.
- The XQ switch words are gone as F859 says.
- TODO(verify): how much of F10, F16 and F18's CPU-decided path still runs now that waits are kept for the GPU.

**Proposed fix (kitS2): put F3 back, without learning, next to the gate.**
- At a job's submit, before its kernel call: for each 64-bit label the job releases to 0 (RELEASE_MEM or WRITE_DATA
  of 0), if the label reads 0 now, write a busy value first. That is F3's preset, keyed on the writer's own packets
  rather than on labels learned from earlier met waits, so it covers every slot (F853) with no table.
- With the gate (lost 0) and F3' (stale 0), both sides of the race are held as on the console. Word
  `BC5_0448_XQ_PRESET`, on unless "0".
- Bring the catchers too:
  - `SLOT_TRACE` (shows a preset, a CPU arm and a GPU 0 in order);
  - a per-dispatch copy of the indirect arguments the CP read, for the MEC form (says at once whether a junk grid was
    read).
- Test: the second title normal to the first failure, SLOT_TRACE on.

Open question for the design: F852's case, where the waiter was submitted 11 jobs before its writer. A preset at the
writer's submit comes after the waiter is already in the kernel. The waiter's own submit would need the same check
(the label reads 0, and a release of it to 0 is expected later in the frame). That is the part F3 never covered.
