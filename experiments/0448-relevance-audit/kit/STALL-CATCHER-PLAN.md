# A catcher for a reproduced stall: plan only (2026-11-30)

No code, nothing on the box. The aim is a record for ourselves that names the wait which never ends, taken before
the kernel's timeout (10 s on this box) and the reboot that follows. A catcher is not a fix and stays out of lean.

## Step 0: read what the box already saved (no run)

Each stall ended with kernel lines and a reboot, so two existing savers may already hold a record of it:

- the kernel's devcoredump, copied by the udev rule to `~/bc5-data/captures/devcoredump/` (repo `CLAUDE.md`, machine
  context); `TODO(verify)`: whether this kernel's dump for this chip holds the compute queues' HQD registers and the
  rings' contents, by reading one;
- `/usr/local/bin/bc5-gpu-hang-dump` (version 3) and the fault records under `~/bc5-data/captures/faults/`.

For the five stall times: is there a file, and what does it hold. If the devcoredump already has the ring contents
and the per-queue read pointers, parts D and E below are done and only the host's view (A to C) is missing. These
files hold a title's command buffers: read on the box, only numbers leave it.

## What must be known at the moment of the stall

The stock hangs read so far are a wait cycle: a dcb waits on a label, the label's writer is an acb, and the acb in
turn waits (`GATE-OPENER.md`). The record has to show, for every job that is submitted and not finished:

| part | content | from | size | leaves the box |
|---|---|---|---|---|
| A | per ring: the unfinished jobs in order (ring index, guest queue, sequence, dcb or acb part, time since submit), and the last 64 finished ones | the host's own submit lists | small | yes |
| B | for each unfinished job: every label it waits on (address, compare value, mask) with the value the CPU reads there now, and every label it will write; the same for the job that last wrote each waited label | the host's wait and write tables (exp 0438, exp 0430) | small | yes, numbers |
| C | the dwords of the unfinished jobs as submitted (the host's prefix and the part) | the submit buffers | up to MBs | no; off the box only a packet histogram and the wait and write packets' fields |
| D | per kernel ring: last emitted and last signalled sequence, and the ring's content with its read and write pointers | `amdgpu_fence_info` and the per-ring debugfs files (root) | small | pointers and counts yes, content no |
| E | per hardware compute queue: active or not, the queue's read and write pointers, the indirect buffer's base and read pointer | the HQD registers through umr or the hang-dump script (root); `TODO(verify)` names and reach on this chip | small | yes |

E's indirect-buffer read pointer set against C names the packet each stuck queue stands on. D's ring content holds
the address of every indirect buffer the kernel queued, and the host knows the address of every buffer it
submitted, so D also gives what no host record has today: which hardware ring each of our jobs really went to (a
libdrm ring index is not a fixed hardware queue, exp 0427). The per-queue SH registers cannot be read back from
outside as far as our records go (`TODO(verify)`); the record carries the host tracker's view of them instead, and
the census of 2026-11-30 found no register left to a queue.

## Two triggers, independent

1. **Outside the emulator** (a root unit, the top session's to install): once a second read `amdgpu_fence_info`; when
   a ring has emitted more than it signalled and its signalled sequence stood still for 4 s, save D and E with fsync
   into a new directory under `~/bc5-data/captures/`, then go on sampling. It needs no build, so it works with the
   kept pair, with lean runs and with the replay that is running now; it changes nothing the emulator does. Its cost
   is one small read per second; `TODO(verify)` that reading these files takes no lock the submit path waits on, by
   one clean A/B before trusting any run made under it.
2. **Inside the emulator, normal builds only, one switch, off unless "1"**: the oldest unfinished job is older than
   4 s -> write A, B, C with fsync, then end the run through the existing fault record path. Until then it keeps
   only an in-memory ring of the last events and writes nothing, since a diagnostic that writes during the run has
   made its own symptom before (repo `CLAUDE.md`, run hygiene).

Four seconds: no clean run in our records holds a job that long (`TODO(verify)` against the wait census's longest
wait before fixing the number), and it leaves six seconds before the kernel's timeout.

## Order of work, cheapest first

1. Step 0, a read.
2. Trigger 1, offline as a script with a stand-in run, then one clean A/B on the box. It can ride along with every
   later series.
3. Trigger 2 only when a stall is reproduced in a form that a normal build also shows (two of the stalls were normal
   runs), as a patcher on the census chain with a word of its own; lean holds no word of it.

## What it does not give

A lean stall gets D and E only. Nothing here reads the queues' SH registers from the hardware. The record shows
where the queues stand, not why the writer was ordered after its waiter; that is read from A and B afterwards.

## Step 0 done: what the box holds, and what it says (2026-11-30)

The top session's read: no devcoredump for any of the five stalls (the reset fails 0.19 s after the dump is made and
the watchdog reboots before the saver runs). The stall sampler of exp 0377 wrote an event for each, with five or six
register samples. Decoded here from those records; bit names from `gc_10_1_0_sh_mask.h` (torvalds/linux master
`fe6ff8d5d675`), opcode names from amdgpu `nvd.h` and Mesa `sid.h` (main `92fc4eca907b`), all read 2026-11-30.

The five are not one event.

| group | events | GRBM_STATUS | CP_STALLED_STAT2 | compute | the hung job's thread |
|---|---|---|---|---|---|
| A | 11-28 11:50, 11-29 00:00, 11-29 08:58 | `0xa2713028` (once `0xa2712028`): PA, SPI, GE, SX busy | `0x00218000`: ME_WAITING_ON_PARTIAL_FLUSH, MEQ_TO_ME_NOT_RDY_TO_RCV, EOPD_FIFO_NEEDS_SC_EOP_DONE | one compute ring pending; CP_CPF_BUSY_STAT `0xc0002006`: HQD_PQ_BUSY, HQD_IB_BUSY, HQD_IQ_TIMER_BUSY | bc5-ring |
| C | 11-30 01:03 | `0xa2713028`, the same | `0x00230000`: MEQ_TO_ME_NOT_RDY_TO_RCV, STQ_TO_ME_NOT_RDY_TO_RCV, EOPD_FIFO_NEEDS_SC_EOP_DONE; no flush wait | none pending | bc5-chainwd |
| B | 11-29 01:22 (a third-title run) | `0xa0403028`: SPI busy only | `0x00018000`: ME_WAITING_ON_PARTIAL_FLUSH | none pending | bc5-ring |

- **A**: the graphics pipeline never drains. The gfx micro engine waits for a partial flush and an end-of-pipe
  event waits for the scan converter; no semaphore or wait bit is set (CP_BUSY_STAT `0x448400`: RCIU_ME_BUSY,
  GFX_CONTEXT_BUSY, EOP_DONE_BUSY, CE_PARSING_PACKETS). The compute queue that is pending sits in a buffer on its poll
  timer, so it is the one waiting. For these three the order is "the gfx job's draws do not end, the compute job
  waits behind it", not a gfx wait on a label. ME instruction pointer `0x77b` in all three.
- **C**: the same pipeline picture under it, but the micro engine stands elsewhere (instruction pointer `0x956`, no
  flush wait, ROQ_STATE_BUSY set), no compute queue is involved, and the last packet headers are the host's own
  (PFP_SYNC_ME, WRITE_DATA, COND_WRITE twice, WRITE_DATA). Whether it has A's root cannot be told from registers.
- **B**: another event: gfxhub page faults (write, permission, the texture client) 0.56 s before the stall began,
  then only SPI busy; the first ring reset is reported as succeeded, the second fails. It belongs to the third
  title's list.

So the rate "four stalls in ten chain smokes" counts at least two events. And the registers cannot say why the
pipeline stays busy: that needs the draws in flight and the waves.

## Trigger 1 as made

Not a new tool: two additions to the sampler of exp 0377 (`tools/scripts/gpu-stall-sampler/`), both off unless
their word is given, both only at an event.

- `--ib-capture`: the event also gets `jobs.txt` (numbers) and `ibs.bin` (the buffers, box only). The stalled
  rings' debugfs files give the kernel's pointers and every INDIRECT_BUFFER packet; the buffers are read from the
  emulator's memory through `/proc/<pid>/mem`, which works because the backend maps a title buffer at GPU address
  = CPU address (`backend/src/direct.cpp`, `Device::map_userptr`). `jobs.txt` lists the draws and dispatches, the
  packets around the CP's place and every WAIT_REG_MEM with the value its label holds at that moment. Made in the
  writer thread; the ring files are not read once a kernel timeout line came. No register read or write is added,
  no umr, no process start.
- `--late-wave-scan N` (5 to 8): one wave scan when a stall that has its event is N s old, still stands and no
  kernel line came. Reason: in A and C the cause is in the waves. Exp 0374's fear was a scan that causes a hang;
  whether a stall of 5 s ever resolved on this box is to be read from `stalls.log` before the word is set.

Tests: the sampler's own 12 scenarios and 44 unit tests unchanged and passing; `test_ib_capture.py`, 14 tests on a
made-up ring file and process directory. Not tested: the box's ring file layout, a real process, a real stall
(`TODO(verify)` lines in the source).

## Decisions and the recount (2026-11-30, later)

The top session's decisions: group A is the hunt; C stays beside it ("the same busy pipeline, another place of the
micro engine"); B leaves this hunt for the third title's list. The late wave scan is built in for 7 s and later
(`--late-wave-scan` takes 7 to 8.5): `stalls.log` holds stalls of up to 5.92 s that resolved by themselves, all on
the trial modules of 11-26/27, and none past 3 s on the stock module. It is switched on only after one clean A/B of
the capture without it. The box's installed sampler is `257b896a`, the copy these additions were made on.

**A and C are old.** All 258 event directories of the sampler since 2026-10-29 were read (first register sample,
summary, kernel lines). Events whose pipeline is busy the same way (GRBM_STATUS with PA_BUSY, values `0xa271x028`)
and whose ring reset failed:

| words | dates |
|---|---|
| A: CP_STALLED_STAT2 `0x00218000`, ME instruction pointer `0x779`-`0x77b` | 10-29 18:08, 11-02 00:11, 11-11 22:32, 11-14 03:25, then 11-28 11:50, 11-29 00:00, 11-29 08:58 |
| C: CP_STALLED_STAT2 `0x00230000` or `0x00030000`, ME instruction pointer `0x955`/`0x956` | 11-03 08:53, 11-03 16:32, 11-03 22:54, 11-05 06:40, 11-06 22:54, 11-17 16:15, 11-20 00:59, 11-23 23:57, then 11-30 01:03 |
| near them | 10-31 17:04 (`0x00238001`), 11-04 19:54, 11-25 19:34 (`0x00018000`) |

Nineteen of the 48 events with a failed reset have this busy pipeline; fifteen of them are older than the first
chain of this experiment. One event with A's words resolved by itself (11-25 22:03, two compute rings waiting behind
the gfx ring). What is new in the three recent A events is only the compute ring pending behind the gfx ring, and
compute rings carry work only since exp 0428 and exp 0431.

So the stalls of the chain smokes are the old pipeline-stuck class (F403), seen about every second day for a month
on many builds, not something the chain form or cut 2 made. Counted for this experiment: of about ten chain smokes,
three ended in A and one in C; before, the same words came at about one failed reset in two days, with far fewer
runs a day than the series of the last three days. The arms that looked for a trigger in the chain's form (order,
pressure, compile, fresh copy, queue registers, the replay) measured a coincidence of small numbers. What they are
still good for is run count: each further stall is a chance for the capture.

Consequence for cut 2: the stalls are no evidence against block es. Its own evidence stands as it was (arms and es
24 of 24 clean). The decision to restart cut 2 is the top session's.

## Which run each event hit (the box's fault records and captures, read 2026-11-30)

Twenty events with the busy pipeline (PA_BUSY): the fault record of exp 0412 beside the event (since 2026-11-13)
names the title, the build and the time into the run; before that only a normal build's capture exists, and its
log does not name the title.

| event | words | title | build | into the run | kernel thread | compute pending | end |
|---|---|---|---|---|---|---|---|
| 10-29 18:08 | A | not in the records | not in the records | | bc5-ring | no | reset failed |
| 10-31 17:04 | near | not in the records | not in the records | | bc5-ring | no | reset failed |
| 11-02 00:11 | A | not in the records | not in the records | | bc5-ring | no | reset failed |
| 11-03 08:53, 16:32, 22:54 | C | not in the records | not in the records | | bc5-ring (one unnamed) | no | reset failed |
| 11-04 19:54 | near | not in the records | not in the records | | bc5-ring | no | reset failed |
| 11-05 06:40 | C | not in the records | normal | | bc5-chainwd | no | reset failed |
| 11-06 22:54 | C | not in the records | normal | | bc5-chainwd | no | reset failed |
| 11-11 22:32 | A | not in the records | normal | | bc5-ring | no | reset failed |
| 11-14 03:25 | A | not in the records | normal | | bc5-chainwd | no | reset failed |
| 11-17 16:15 | C | second | normal | 45.9 s | bc5-ring | no | reset failed |
| 11-20 00:59 | C | not in the records | normal | | bc5-ring | no | reset failed |
| 11-23 23:57 | C | second | lean | 336.1 s | bc5-ring | comp_1.3.0 | reset failed |
| 11-25 19:34 | near | third | normal | 54.8 s | bc5-ring | no | reset failed |
| 11-25 22:03 | A | **first** | normal | 183.0 s | DrawThread | comp_1.1.0, comp_1.2.0 | came back by itself |
| 11-28 11:50 | A | second | lean | 379.6 s | bc5-ring | comp_1.2.0 | reset failed |
| 11-29 00:00 | A | second | normal | 432.4 s | bc5-ring | comp_1.1.0 | reset failed |
| 11-29 08:58 | A | second | lean | 330.0 s | bc5-ring | comp_1.3.0 | reset failed |
| 11-30 01:03 | C | second | lean | 218.8 s | bc5-chainwd | no | reset failed |

A's words hit the first title once (11-25 22:03), and that is the one event of the twenty that came back by
itself; the host had ended the run at its own 2 s limit. Every event with a named title and a failed reset is the
second title's, but one (the third title's "near" event). Lean and normal both. The four captures of 11-05 to 11-20
hold the host's own probe of the timed-out jobs.

Two facts from these records that the capture has to respect:

- **The emulator ends its own run 2 s after a submission stops** (the fault record: "a submission timed out after
  2 s"). With the process its memory goes, so a capture made at the sampler's event (1.9 s) can come too late. The
  capture is therefore made when the stall is 1.4 s old, in a thread of its own, kept in RAM and written with the
  event; `jobs.txt` begins with the stall clock it was made at.
- **A normal build already records much of this itself**: its probe dumps the timed-out jobs and lists every
  wait, label write, draw and dispatch with "ran" or not. For the event of 11-29 00:00 every listed packet of the
  gfx job ran, and the compute job's wait at dword 58 was not met. That agrees with the registers: the gfx job's
  buffer was consumed, its draws never finished, the compute job waits behind it. A lean build writes the fault
  record without that journal, so the sampler's capture is what a lean stall adds.

A wave scan costs 26.9 to 41 ms on the box (exp 0374's README, its table and F518: the forced scans 26.9 and
39.3 ms, the stall scans 40 to 41 ms).

## What in our submission can leave the gfx pipeline busy for good: candidates, and what one record decides

Given: the gfx buffer is consumed, the micro engine waits for a partial flush, an end-of-pipe event waits for the
scan converter, and PA, SPI, GE and SX stay busy. In order of how much the present records favour them:

1. **A draw whose counts come from memory another job writes.** The second title draws with DRAW_INDIRECT_MULTI
   (the probe's "op 2c" lines), its counts read by the GPU at draw time from a buffer; if that buffer is filled by
   a compute job, a draw that runs before the fill reads whatever is there, and a huge count is a draw that does
   not end in any time we wait. The host orders the two only through the title's label waits, and the host drops
   or defers some of them (the probe's "DROPPED" lines, the gate of exp 0438, the cross-queue rules of exp 0430).
   *Decided by:* `jobs.txt` now prints, for every indirect draw, the five argument dwords as they are in memory at
   the stall. An absurd count there, in the draw at or just before the CP's place, is this candidate. A console
   runs the two in the title's order because every wait is kept.
2. **A wave that never ends** (a shader loop over data another job is still writing: the class exp 0430 fixed
   once for the acceleration structure). *Decided by:* the one late wave scan: live waves whose program counters
   lie inside one program, with sane draw arguments in `jobs.txt`. The program's address is then matched to the
   pixel or compute program named in the draw's state.
3. **An end-of-pipe that cannot complete because of the state our prefix or the job's end leaves** (a predication
   or conditional region left open, a context roll with every context busy: GFX_CONTEXT_BUSY is set in all of
   them). *Decided by:* no live wave in the scan and sane arguments; then the packets around the CP's place in
   `jobs.txt` (a COND_EXEC or SET_PREDICATION without its end, the last EVENT_WRITE kinds).
4. **The kernel's own tail of the job** (its fence packet after our buffer). Least likely: the same tail ends every
   other job. *Decided by:* nothing above fitting, and the ring content showing the CP inside the kernel's packets.

C is read as A with another job queued behind the stuck one: the same busy pipeline, the micro engine inside a
host-made job (thread bc5-chainwd, WRITE_DATA and COND_WRITE packets) instead of at the flush wait.

`TODO(verify)`: that the indirect draws' argument buffers are written by compute jobs of the same frame (read from
a normal run's journal: the writers of those addresses), before candidate 1 is called more than a candidate.

## The stuck draw of 2026-11-29 00:00, from the host's own probe (read on the box, 2026-11-30)

A correction first. In the probe's lines "ran" means the packet was in the stream the host submitted and "DROPPED"
that the host's filter took it out; it does not mean the GPU executed it. The sentence above, "every listed packet
of the gfx job ran", therefore says less than it was read to say. How far the GPU got is read from the label
writes instead: an end-of-pipe write whose label holds the written value has happened.

The gfx job (7552 dwords, the second title, normal build), its end-of-pipe label writes in order:

- up to dword 4972 every write's label holds its value (the last: the write at 4972, then the wait on the same
  label at 4984, met);
- from dword 5107 on none does (5107, 5128, 5136, 5144 ... 7544: each label still holds an older value).

Between 4984 and 5107 the buffer holds one piece of work: a SET_BASE at 5092 and a **DRAW_INDIRECT at dword
5096**, its arguments at an address outside the frame's CPU arena, read 2 s later as 16 vertices, 1 instance. The
pipeline never reported the end of that draw. The 44 multi-draws elsewhere in the buffer have sane arguments that
sit beside index data in the CPU arena; they are not the ones.

The compute job behind it (991 dwords) stands at its wait at dword 58 on a label that still holds a counter value;
none of its own writes after it happened.

So for this event candidate 1 and candidate 2 are both still open, and both now name one draw: either its
arguments were not yet the 16 and 1 when the GPU read them (they are written by something this record does not
name), or its pixel program does not end. `TODO(verify)`: the writer of that argument buffer.

## Where the host and a console differ on such a wait

A console's command processor evaluates every WAIT_REG_MEM when it reaches it. The host does not: in the submit
path of the patched unit (`src/libs/bc5LleAgc.cpp`, unit `49237a33`, the loop from line 9446) a wait on a label
that the same buffer did not write before it is

- passed to `ho430::at_wait` (line 9463: exp 0430's rules, the writer's job made a dependency);
- if the CPU reads it as met at that moment, **removed from the buffer** (decision 4, "met at submit (dropped)",
  lines 9116 and 9749; the probe's DROPPED);
- else kept for the GPU when ring order allows (decision 3, line 9548), served by a CPU wait (5), or given up
  (6; line 15094 then drops the indirect draws after it);
- and exp 0438's gate decides earlier, on bc5-ring, whether the buffer goes at all (line 6792).

The labels of this title behave like locks: a counter value while a job is in flight, zero at its end. A wait that
is met when the CPU looks can be unmet again before the GPU reaches that dword, and the removed wait then orders
nothing. In the stuck job one wait was removed this way (dword 1285, a 64-bit wait for zero); whether that label
guards the draw at 5096 is not shown by this record.

That is a difference between the two machines whatever its part in this stall: a wait the title wrote is not in
the stream the GPU runs. The faithful form keeps every wait in the stream and lets the host only add ordering.
What it costs (the splits of exp 0428, the deadlocks the removal was made against) has to be read from those
experiments before a plan is written.

## Read (a): where the gfx micro engine stands in the stall of 2026-11-29 00:00, from the dumped buffer

The dumped gfx buffer was walked on the box (packet names, places, addresses and counts only left it). Around the
stuck draw, in the title's own order:

| dword | packet | what it is |
|---|---|---|
| 4951-4955 | EVENT_WRITE types 7, 16, 44 | compute and pixel partial flush, a depth flush |
| 4967, 4972, 4984 | WRITE_DATA 0, RELEASE_MEM (event 43) 1, WAIT_REG_MEM == 1 | the title's own "wait until all of that is through"; done (the label holds 1) |
| 5010 | EVENT_WRITE type 7 | compute partial flush |
| 5092, 5096 | SET_BASE, **DRAW_INDIRECT** | the draw; arguments at their own address, 16 vertices and 1 instance when read 2 s later |
| 5107-5204 | RELEASE_MEM (event 40) x7 | end-of-pipe label writes; none happened |
| **5217** | **EVENT_WRITE type 16** | pixel partial flush |
| 5272-5371 | DRAW_INDEX_AUTO x4, then the multi-draws | never reached |

The registers of that event say the micro engine waits on a partial flush and an end-of-pipe event waits for the
scan converter. That is this picture exactly: the micro engine stands at the pixel partial flush of dword 5217 and
waits for the pixel work of the one draw at 5096, which never ends; the end-of-pipe writes queued behind that draw
(5107 on) wait with it. The prefetcher ran on to the buffer's end, which is why its header history shows the
ring's filler.

What this settles and what not:

- The wait removed from this buffer by the host (dword 1285) is far before the last completed end-of-pipe write
  (4972): everything between it and the draw finished. A removed wait is therefore **not** what stops this buffer
  at this place; if it matters, it is through data (the draw reading what another queue had not finished).
- Candidate 1 in its simple form (a count not yet written) loses ground: the draw's arguments are not in the
  compute job's buffers that were dumped, no other packet of the gfx buffer names their address, and the title
  itself flushed compute (dword 5010) right before the draw.
- Candidate 2 gains: a 16-vertex draw whose pixel work does not end. Whether its pixel program loops over data
  that the compute job waiting behind it (eight dispatches, none run) or another job was to write cannot be read
  from these records: the probe does not decode that program's buffers, and the program's code does not leave the
  box. It is decided by the late wave scan of the next stall (live waves, their program counters inside the pixel
  program at `0x11d090d900` or not) and, on the box, by reading that program for a loop whose bound is loaded
  from a buffer.

## "Keep the met wait" is a closed experiment; the records, and why it is not built again here

Read from the experiment records, `docs/HANDOFF.md`, the ADRs and the shared lessons file (2026-11-30).

- **Where the removal comes from.** Not from a decision of its own. ADR 0005 (amendments xvi and xviii) and F31,
  F34: every guest queue ran on the one GFX ring, where the command processor cannot honour a wait on another
  queue without blocking that queue's writer; so the host waits on the CPU and the filter takes the wait out. The
  filter's rule keeps a wait on another buffer's label only when the host lists it (F263, ADR 0013); the keeps
  (exp 0055, exp 0132) were added as exceptions. A met wait is simply never listed.
- **Keeping a met wait was tried: exp 0430, items F6 and F6b.** One run was clean at full rate with half a million
  keeps and one 1.1 s hold of the game thread; it was judged failed in a later run, where the kept wait ran on the
  GPU while the label still held the frame before's zero and the junk grids followed, and its row in that
  experiment's table says "remove". The root found afterwards was the host's chain hold reordering the two kinds
  of buffer.
- **Keeping unmet waits** hung the GFX ring (exp 0438's k438, F866), deadlocked against the host's own hold and by
  head-of-line on shared compute rings (exp 0439, F902, F917, F918), and hung hard with a watchdog that wrote the
  awaited value (exp 0133 to 0135, F181).
- **The whole console way** (every wait evaluated by the command processor) is exp 0443's step (b), a design, and
  exp 0444, prepared and not run; both expect the host's holds to deadlock against it on the stock kernel and
  need pinned rings (D32; this experiment's README rows 10, 12, 15).

So a switch "a met wait stays in the stream" is exp 0430's F6 again. The rule for a closed experiment asks for a
written reason: a named change that removes the old reason for failure. There is none for the met wait alone: the
stale zero that defeated F6 is read by the GPU as well as by the CPU, compute rings do not change that, and the
kernel dependency of exp 0430 (F4) already orders a met wait behind a writer that is known. **It is not built
here.** The console's behaviour as a whole stays where D27 put it: exp 0444, on pinned rings.

Every place where the submitted stream differs from the title's in waits and their order (the patched unit
`src/libs/bc5LleAgc.cpp`, `49237a33`; only waits on memory whose label the same buffer did not write before):

| what the host does | lines | switch | console | possible with ring order as it is |
|---|---|---|---|---|
| a wait not listed as kept is taken out by the filter (the default; a met wait is never listed) | 14939-14946 | none | evaluates it | only as exp 0444 |
| an acb is held at bc5-ring's gate while its wait is unmet and no pending write will meet it, or a writer is in flight or in an open chain; packets before the wait go ahead as a job of their own; 10 s bound | 6771-6899, 1492-1534 | `BC5_0438_INFLIGHT_NG`, `BC5_0438_OPEN_NG` | the queue's own processor waits; nothing is split | no: the hold is the host's order (D32 closed line) |
| the thread's open chain is submitted first when a wait is unmet | 9469 | none (the chain itself `BC5_DIRECT_CHAIN`) | no such reorder | yes, falls away with the chain |
| a wait on a flip label: the CPU sleeps up to 100 ms, then the host writes the label | 9484-9511, 14839-14865 | `BC5_0439_FLIP_LABEL_PIECES` | the flip writes it | no: the host is the display here |
| an unmet wait is kept for the GPU when the last pending write on its ring (any ring with compute rings on) will meet it | 9232-9296, 9544-9555 | `BC5_DIRECT_ACB_RINGS`, `BC5_0438_EARLYREG` | same result | this is the console's way already |
| dcb on the game thread with compute rings: keep, poll 8 ms, or split the head off | 9571-9691 | `BC5_DIRECT_ACB_SPLIT_LATE` | no split | partly |
| else the CPU polls (acb 2 s, dcb on the game thread 8 ms) and the buffer goes without the wait | 9697-9757 | none | the processor waits | only as exp 0444 |
| a cycle with bc5-ring's blocked acb: no wait at all | 9697-9714 | none | cannot arise | n/a |
| the buffer is split at the wait and its rest sent behind a state prefix | 9721-9774 | none | no split | only as exp 0444 |
| given up: the buffer goes without the wait, and its indirect draws are removed | 9747-9751, 15088-15098 | `BC5_DIRECT_INDIRECT_DRAWS` | never gives up | only as exp 0444 |
| exp 0430: before all that, the writer's chain is flushed or waited for (2 ms, 50 ms); a met wait with a registered, unfinished write on another ring gets a kernel dependency on that job | 8874-8922 | none | not needed | stays |

## The stuck draw against exp 0430's rule, and the pointer into the command buffer's own data

Exp 0430 fixed a loop over data still being written by ordering the reader's job behind the writer's: a wait that
is met at submit but has a registered, unfinished write to its label on another ring makes the submission depend
on that job (lines 8877-8916; early-registered entries are skipped, line 8882). Its reach is a label wait with a
writer the host already knows. The draw at dword 5096 is outside it on both counts: the nearest wait before it
(4984) is on the buffer's own label and is not touched by any rule, and the one cross-buffer wait of the buffer
(1285) was met with nothing recorded about a pending writer (the wait record covers compute buffers only). A writer
that is not yet submitted when the gfx buffer goes (still in its guest queue, or held at the gate) is invisible to
that rule; that is the case the rule cannot order.

The seventh pointer of the draw's user-data table, the one outside the frame's CPU arena, is not a compute
output: eighty dword pairs of the gfx buffer hold addresses of the same 8 KiB neighbourhood, among them the tables
its LOAD_SH_REG_INDEX and LOAD_CONTEXT_REG_INDEX packets read. It is the command buffer's own data area, written
by the CPU with the buffer. The dumped compute buffer names no address of it, and neither dump holds a DMA_DATA or
COPY_DATA onto it. So no buffer the draw's table names directly is written by another job; what its pixel program
reads through the descriptors inside those tables is not in any record.

## The reader for a program's loops (`census/psloops448.py`)

The pixel program's code is in none of the dumps of 2026-11-28 (they hold command buffers only), so it has to be
written once by a normal run with the existing `BC5_DIRECT_SHADER_DUMP=<dir>` (the unit's lines 14227 on: each
program a buffer points at, 64 KiB, `<dir>/<address>.bin`). The reader then prints: whether the decode is
consistent, the loops, and per loop the memory reads inside it, the register group of each resource and where its
descriptor was loaded from, and whether a compare inside the loop reads a register a load of that loop wrote. No
code byte and no instruction text is printed; its listing of places and classes goes to a file on the box. The
host has no disassembler, so the decoder is the script's own; it tests itself against the box's assembler first
and says so when it cannot. Checked on the laptop on made-up words only.

## The reader's decoder is checked against the box's assembler (2026-11-30)

The first self-test could not run: the test program's vector compare needs the wave size named
(`-mwavefrontsize64` with `vcc`, or `vcc_lo` without it). With that the box's clang (LLVM 21, `amdgcn`,
`gfx1013`) assembles the test program, and the decoder reads its 21 words as the twelve instructions written:
scalar load, scalar move with a constant word, buffer load, multiply-add with a constant word, vector compare,
conditional branch back, vector move, image sample with one extra address word, a three-operand vector
instruction, scalar buffer load, scalar compare with a constant word, end. Two facts of the first version were
wrong and are corrected from those words: a scalar load's offset register is in the second word's bits 31:25
(0x7d: none), and buffer opcodes 4 to 7 are stores. The words are kept in the script as a check that runs anywhere.
What the self-test does not cover: every other instruction form of a real program. The two checks on each input
(the decode ends on an end-of-program instruction, every branch target is an instruction boundary) are what says
whether a real program was decoded in step.

## If the loop's bound comes through the command buffer's own data: how our side could make it wrong (plan only)

What the host changed between dwords 4984 and 5217 of the stuck buffer, by the probe of the 11-28 capture: nothing
among the kinds it lists. The label writes at 4967 and 4972, the wait at 4984, the SET_BASE at 5092, the draw at
5096 and the seven end-of-pipe writes are all marked as submitted; no line of that range is marked DROPPED. The
probe does not list EVENT_WRITE, ACQUIRE_MEM, the LOAD_*_REG_INDEX packets and opcode 0x64, so for those "not
changed" is not shown; and whether the dump is the title's buffer or the copy the host submitted is not stated in
the record.

Ways the data a LOAD_SH_REG_INDEX, a LOAD_CONTEXT_REG_INDEX or the program itself reads at draw time could be
wrong on our side and not on a console, most likely first:

1. **The title reuses the data area while the GPU still reads it, because a label told it the frame was done.**
   Both machines read those tables when the command processor reaches the packet, not at submit. A title frees
   and refills a frame's areas when its labels say the GPU is through. The host writes labels itself in two
   places: a flip label, after a CPU sleep of at most 100 ms (`bc5LleAgc.cpp` 9484-9511, and 14839-14865 for
   chained pieces), and the soft CP's executed-on-the-CPU marks for packets taken out of the stream (the calls at
   9443 and 9757). A console writes a label only from the GPU, at the place reached. *Decided by:* the reader (is
   the bound read through the data area at all), then at a stall the data area's content against the buffer's own
   packets (a table that no longer matches the registers the buffer loads from it was rewritten).
2. **A state prefix of ours sets a register the title's LOAD packet had set.** When the host splits a buffer or
   sends a head ahead, the rest follows behind a replay of tracked state (9763-9774, the gate's prefix 10794-10803,
   the compute prefix of exp 0424). A register replayed from the tracker's older value after the title's own
   load would point the program at an old table. In the stuck range no split is recorded (no cross-buffer wait
   there), so this needs a split earlier in the same buffer to matter. *Decided by:* the journal's piece and
   prefix lines of that buffer in a normal run.
3. **A page of the area changes under the mapping.** The area is title memory mapped by address (userptr); the
   kernel may move a page under memory pressure and the mapping is rebuilt at a later submit. A console has no
   such layer. Nothing in the records points at it; it is listed because the second title runs with about 1 GB
   free. *Decided by:* nothing cheap; only if 1 and 2 are excluded.
4. **Packets dropped between the wait and the draw.** Excluded for the kinds the probe lists (above).

Order of work: the reader's answer first. If the stuck program has no loop that depends on memory, all four fall
and the question goes back to the draw's state.

## The stuck draw's programs do not loop (the box's dump of 2026-11-30, read there)

A normal run of the second title with `BC5_DIRECT_SHADER_DUMP` wrote 1419 programs. The reader's first pass called
the pixel program inconsistent: one branch pointed past the end. The program has two end-of-program instructions
and the branch goes to the second part; the decoder now reads on past an end while a branch reaches beyond it.
With that every program named in the capture of 2026-11-28 decodes consistently (it ends on an end-of-program
instruction, every branch target is an instruction boundary):

| program | role on 11-28 | instructions | branches (all forward unless said) | loops |
|---|---|---|---|---|
| `0x11d090d900` | the stuck draw's pixel program | 142 | 5 | 0 |
| `0x11d0134500` | the stuck draw's geometry-side program | 1070 | 46 | 0 |
| `0x11d0288a00` | the compute program the gfx queue's registers held | 7 | 0 | 0 |
| `0x11d0288800`, `0x11d036b400`, `0x11d0323100`, `0x11d03e1f00`, `0x11d03f8c00`, `0x11d03f9200` | the waiting compute job's | 13 to 1741 | 0 to 50 | 0 |
| `0x11d0322b00` | the waiting compute job's (two dispatches) | 46 | 4, two backward | 2, around one image read each; no compare of a loaded value |

Is it the same program as on 11-28: the capture of that day names programs by address only; no size, hash or
content was logged, so identity is not proven. All ten addresses it names hold a program in today's dump, so the
layout is the same.

**Candidate 2 is out for this draw**: neither of its programs can run for ever. What is left for a draw of 16
vertices and one instance, as its argument buffer read 2 s later, to keep PA, SPI, GE and SX busy:

1. **The counts the draw ran with were not the ones read later.** An indirect draw takes its counts from memory
   when the command processor reaches it. With GE and PA busy, a huge vertex or instance count through loop-free
   programs is the plainest reading. It returns candidate 1, now in the form "the argument buffer held other
   values at that moment" (written late, or reused early because a label said the frame was through).
2. **The draw's own state**: a viewport or scissor, a render target, sample or rate setting that makes the work
   huge or blocks it. Not readable from the 11-28 dump: the title sets its context registers with
   LOAD_CONTEXT_REG_INDEX from tables in memory (no SET_CONTEXT_REG at all between dwords 4440 and 5110), and that
   memory is gone. The probe's own line for the draw shows only the stage, primitive and instance words, nothing
   absurd.
3. A state of ours in front of it (a prefix or replay): no split is recorded in that range.

The sampler now takes what decides between these at the next stall, in the same record:

- five more registers in every sample: VGT_NUM_INDICES, VGT_NUM_INSTANCES, VGT_PRIMITIVE_TYPE, VGT_INDEX_TYPE and
  GE_CNTL (Mesa's register database for this generation, `tools/bc5-agc/regdb/gfx10.json`): the counts the
  geometry engine holds, against the argument buffer's values in `jobs.txt`. `TODO(verify)`: that a plain read
  returns the running draw's values on this chip;
- in `jobs.txt`, the context registers the stuck buffer loaded from its tables up to the CP's place (register
  offset, value, loading packet), the tables themselves in `ibs.bin`;
- one census line per capture made (`capture ep=N age=... buffers=... bytes=... ms=...`), and `ep=N` at the end of
  the stall's own line, so a capture in a clean run and its cost are visible.

## Testing candidate (a) without a stall: what is sound (plan, 2026-11-30)

The proposal: in a normal build, remember every indirect draw's argument dwords at submit, read them again when the
job ends, and count the draws whose arguments changed. Read against the code, it would not show what it is meant
to show:

- The host reads those arguments at submit already (`src/libs/bc5LleAgc.cpp` of the patched tree, lines
  15191-15213) and its own comment says why they cannot be trusted there: earlier GPU work of the frame writes
  them (exp 0038, exp 0041's failure). For such a buffer "changed between submit and the job's end" is the normal
  case, in every frame of a clean run. The count would be large and would say nothing about a rewrite by the
  title.
- An absurd count is also bounded at the GPU already: exp 0052 and exp 0054's check
  (`backend/src/indirect_check.cpp`; `BC5_DIRECT_GPU_CHECK`, on by default in `switch_defaults.hpp`, F106) puts a
  short sequence in front of an indirect draw or dispatch so that the command processor itself skips one whose
  counts at that moment exceed the limits (4,194,304 vertices or indices, 1024 instances; line 14960). So
  candidate (a) can only be a draw inside those limits; 4 million vertices times 1024 instances is still far more
  than any time we wait.

What tests the mechanism directly is the other half of the proposal: **a label written by the host while the job
that carries the title's packet for that label is still in flight.** If that never happens in clean runs, the
title cannot have been told too early and the reuse reading falls; if it happens, the count, the lead time and the
writing site are the finding, with no argument values to interpret. The census, normal builds only, one switch,
off unless "1", no change of the stream:

- at each site where the host writes or releases a label (the flip-label write after its sleep, lines 9484-9511
  and 14839-14865; the soft CP's writes for packets the filter took out, reached through the calls at 9443 and
  9757): the label's address, the site, and whether the buffer that holds the title's own write of that label has
  a job submitted and not yet completed (the pending-write table that `forget_label_writes`, line 9036, clears at
  a job's end already knows this);
- one line per second: host writes in all, host writes ahead of their job, the longest lead, per site.

Its cost is a table look-up under a mutex the path already takes at a few sites per frame. The sites must be read
line by line before the patcher is written; that is the next step and it is not done.

What a console does at each host-written label, and what exp 0444 would change:

| host-written label | console | removed by exp 0444 |
|---|---|---|
| a flip label, written by the host after a CPU sleep of at most 100 ms | written when the flip has happened | no: the host is the display; the faithful form is to write it at the real flip, with no time bound |
| labels the soft CP writes for packets the filter took out of the stream | the GPU writes them at the place reached | yes for everything taken out because of a wait; a dropped draw's own writes stay the host's |

## Group C stands inside the host's own check sequence

The header history of the event of 2026-11-30 01:03 (and the C events before it) ends PFP_SYNC_ME, WRITE_DATA with
3 body dwords, COND_WRITE with 7 twice, WRITE_DATA with 3, then SET_BASE. No title buffer read so far holds
COND_WRITE; the sequence is the one `backend/src/indirect_check.cpp` emits in front of an indirect draw or
dispatch (its packet constants at lines 20 to 30). So in group C the micro engine stands in the host's count
check of the NEXT indirect draw or dispatch, with the same busy pipeline behind it as in group A. That fits "C is
A at another place" and adds one fact: a console has no such packets, and whether the check's own writes (a
confirmed WRITE_DATA, a PFP_SYNC_ME) can wait on a pipeline that is busy is not known. `TODO(verify)`: the exact
packets of the check and which of them waits for what, from `indirect_check.cpp`, before this is called more than
an observation.

## The host's count check in front of an indirect draw: what it is, and the stalls read against it (2026-11-30)

Read from `backend/src/indirect_check.cpp`, `backend/include/bc5/indirect_check.hpp`, `backend/src/direct.cpp` and the
caller in the patched unit. No run.

1. **The packets, for DRAW_INDIRECT and DRAW_INDEX_INDIRECT on the GFX ring** (35 dwords, `indirect_check.cpp`
   203-264): WRITE_DATA to memory, flag = 1; two COND_WRITE (function "greater", poll memory, write memory): if the
   vertex or index count, or the instance count, exceeds its limit then flag = 0; WRITE_DATA with write confirm of a
   second word; PFP_SYNC_ME; COND_EXEC on the flag over the title's five dwords. The writes and the compares are
   the micro engine's; PFP_SYNC_ME holds the prefetcher until the micro engine has done them; COND_EXEC and the
   draw's own fetch of its arguments are the prefetcher's (the header's statement, `indirect_check.hpp` 11-16). A
   dispatch has three compares, and with the product rule a second such group with a second PFP_SYNC_ME.
   The multi-draws (0x2c, 0x38) are **not** covered: the host only drops one whose draw count exceeds 65,536
   (unit 15158-15161); nobody checks their per-draw arguments.
2. **The skip** is COND_EXEC over the title's own packet, which is copied unchanged. The default path emits no
   SET_BASE and no register write; the inserted packets sit directly in front of the draw, so after the title's
   SET_BASE. One mismatch found in passing: the unit counts a draw as checked by the GPU when its carried base is
   non-zero, and carries the base across buffers (14979-14986, 15201, 15208), while the backend starts every buffer
   with no base (`direct.cpp` 1439); a draw whose SET_BASE was in an earlier buffer would get the PFP_SYNC_ME alone
   and neither check. Not this draw (its SET_BASE is four dwords before it); recorded as a defect to verify.
3. **Check time against use time: nothing ties them.** The micro engine reads the title's argument memory, then
   the prefetcher reads the same address again for the draw. Exp 0380's copy of the arguments exists for the
   dispatch form only and is dead in this tree (its options are constants false, `direct.cpp` 112-135); F568 records
   that it launched garbage and took the box down. The record already says what the check cannot stop: F555 and
   F667, memory that holds sane arguments while the fetch returns other data.
4. **The scratch words are per job**: eight dwords behind the job's last piece in that job's own slot, zeroed per
   job, slots refused while their previous job is unfinished (`direct.cpp` 1238-1249, 1493-1513). Two jobs in
   flight never share them. No host-made race there.
5. **Limits**: the host sets 1,048,576 vertices or indices and 64 instances for draws (unit 14934-14938; the
   backend's defaults are four times and sixteen times that); a dispatch 2^20, 2^10, 2^10 a dimension.

**The stalls against it.**

- A COND_WRITE reaches the GPU only from this check: the title's own are taken out and run by the soft CP (unit
  536, 1342). So the two COND_WRITE of group C's histories are ours, and the group of four (WRITE_DATA, two
  COND_WRITE, WRITE_DATA) is the draw form of the check.
- The histories have eight entries and no marked start, so their order is not certain. Read either way, group C's
  micro engine stands within one packet of a check: at its second WRITE_DATA or at the PFP_SYNC_ME beside it, next
  to a DRAW_INDIRECT. Group A's histories hold no check packet: there the micro engine is past it, at the title's
  pixel flush.
- "Standing on the WRITE_DATA and waiting for its write confirm" does **not** fit group C's status words: the two
  bits that say so (ME_STALLED_ON_TC_WR_CONFIRM, EOPD_FIFO_NEEDS_WR_CONFIRM) are clear, and so is the bit for a
  pending memory read. What is set is "the micro engine takes nothing from its two queues" with a steady
  instruction pointer: it is busy inside one packet's own routine and no status bit names what for. With the
  pipeline busy behind it and a context update in its history, a draw waiting for a free context is the first
  guess; the bit that would say so (GFX_CNTX_NOT_AVAIL_TO_ME) is clear too. Not decided.

**The console has no such packets; could "no check" be tried again?** What the records say was seen without it:
exp 0041, arguments read at submit were stale (the dispatches that write them had not run) and trusting them hung
the GPU; exp 0052 and F106, the host saw absurd group counts because the GPU writes the arguments earlier in the
same frame, and the prefetcher read them ahead of the micro engine, past the title's own flush; exp 0054 and F108,
indirect draws let through with the check and the machine still went down twice at a scene change; exp 0057, the
draw limits lowered because the old ones let a draw on stale arguments run for seconds; F414 and F415, the
product rule stopped the runaway grids. No record says the base check itself caused a hang or a wrong skip. So the
check answers a real difference of ours, the prefetcher reading arguments ahead of work that a console's ordering
has finished, and no named change removes that reason: compute rings, kept waits and exp 0430's dependency order
jobs, not the prefetcher inside one buffer. **No written reason exists for "no check"; it is not proposed.**

What the check adds as a suspect of its own is narrower: each indirect draw now has a PFP_SYNC_ME and a
confirmed write in front of it that a console's stream does not have, and both tie the prefetcher to the micro
engine at a moment when the pipeline may be full. Whether that can turn a long draw into one that never drains is
not known and is not shown by any record.

## The carried-base defect is real: tens of thousands of indirect draws and dispatches a run go unchecked (2026-11-30)

No new build was needed to verify it. The unit already journals the check's totals once in a while
(`src/libs/bc5LleAgc.cpp` 15560-15565: "gpu check: N dispatches checked by the CP, M without a base"); `M` is the
backend's count of indirect draws and dispatches that got the PFP_SYNC_ME alone because their buffer held no
SET_BASE before them (`backend/src/indirect_check.cpp` 271-273). Read from normal runs' logs on the box:

| run | checked by the CP | without a base |
|---|---|---|
| second title, 2026-11-28 23:53 (the run that stalled at 00:00) | 12,560,689 | 38,850 |
| second title, 2026-11-30 16:41 | 10,233,668 | 30,407 |
| first title, 2026-11-30 16:29 | 82,179 | 0 |

For those the unit believes the GPU checks them: it carries the base across the buffers of a kind (14979-14986,
the write-back at 15224-15228) and treats a draw with a carried base as checked (15201, 15208), so it does not
drop on its own read either. The backend starts every buffer with no base (`backend/src/direct.cpp` 1439). So
about 30,000 times a run an indirect draw or dispatch reaches the GPU with neither check, in the second title only.

It is worse than a missing check. A console keeps SET_BASE as state of the queue's command processor, so a buffer
may rely on the base of the buffer before it. Here every guest queue's graphics-form buffers go through ONE
command processor on the GFX ring, and the unit keeps two carried bases (draw buffers, compute buffers). A buffer
that relies on its kind's earlier base runs with whatever base the last buffer on the ring set. If that was the
other kind's, the draw or dispatch reads its arguments from another buffer's memory. That is a way for "the counts
the draw ran with were not the ones in its argument buffer" that needs no late write and no reuse at all.

Whether the stuck draw of 2026-11-29 00:00 is one of them: no, it has its own SET_BASE four dwords before it. So
this is a defect found on the way, with the right shape for the class, not the shown cause of that event.

**The fix, as a plan** (a change of the stream, so behind its own switch, default off in the test build,
universal, lean and normal):

1. the unit hands the kind's carried base to the backend with the buffer (a new field of the filter's options,
   beside `mec_indirect_base`), and the backend starts its walk with it, in the check and in the argument journal;
2. when a buffer's first base-relative indirect draw or dispatch comes before any SET_BASE of its own, the backend
   puts a SET_BASE (index 1, the carried base) in front of it, so the command processor holds the queue's base
   whatever ran on the ring before; the check then covers the packet like any other;
3. the backend's unit tests get the two cases (carried base checked; no carried base: as today).

The console-true half is 2: the queue's base persists. Half 1 alone would check the right memory while the GPU
reads from another base.

## The check-time and use-time counter exists already

Exp 0381's argument journal (`backend/src/direct.cpp` 493-546, `backend/src/draw_args.cpp`; switch
`BC5_DIRECT_DRAW_ARGS_JOURNAL=1`, off by default) reads every indirect draw's arguments at submit and again at the
job's completion and prints the totals: draws read, without a base, outside the limits at submit, outside at
completion, changed between the two, jobs timed out. That is the number asked for, without a new build: one
normal run of the second title with that word. It was not set in any run of the last days (no such line in the
captures read). The flag word of the check itself (was a skip taken) is not read back by anything; that part
would be new code.

## Correction: who shares the graphics queue's command processor (2026-11-30)

The section on the carried base says that "every guest queue's graphics-form buffers go through one command
processor on the GFX ring". That is wrong in what it implies and is corrected here from the runs' own counters
(the periodic line of exp 0428 in normal runs):

| run | jobs on the GFX ring | jobs on compute rings 0 to 3 | compute buffers kept on the GFX ring | guest queue -> compute ring |
|---|---|---|---|---|
| second title, 423 s | 116,736 | 118 / 265,010 / 37,850 / 0 | none | 0 -> 1, 8 -> 2 |
| first title, 190 s | 21,976 | 7,425 / 53,947 / 36,626 / 447 | none | 26 -> 3, 32 -> 1, 38 -> 0, 40 -> 2 |

Since exp 0428 and exp 0431 every compute guest queue runs on a compute ring of its own for all its buffers, in
both titles; no compute buffer goes through the GFX ring. The GFX ring carries the title's graphics queue only. A
libdrm ring index is a fixed hardware queue only with the pinned module (exp 0427).

What shares the graphics queue's command processor is something else:

1. other processes on the same ring, the compositor first: the kernel does not keep a context's SET_BASE, and a
   desktop driver sets its own before each use;
2. the host's own jobs on the GFX ring (state prefixes, heads split off, the chain watchdog's submissions).

On a console the graphics queue's processor is the title's alone and its state persists from buffer to buffer.
A title buffer that relies on the base its earlier buffer set therefore runs, here, with whatever base the last
foreign job left. The fix of `kit/mkcb448.py` stands as built, with this reason instead of the one given above;
the unit's second carried slot (compute kind) is a leftover from before exp 0428 and is not used on this path, so
"per kind" is per queue today.

SET_BASE is then only the first item of a list: every piece of command-processor state the title expects to
persist across its buffers and the host does not put back after a foreign job. That list is being read.

## The graphics queue's persistent state: what the host puts back, and what it does not (2026-11-30)

Read from the patched unit (`src/libs/bc5LleAgc.cpp`, lines of unit `49237a33`), `backend/src/full_state.cpp` (fs),
`backend/src/direct.cpp`, `backend/src/policy.cpp` and the policy table. No run.

**How it works today.** One tracker follows every buffer of the graphics queue in submission order (unit 10126-10128,
10624-10627): config, context, SH and uconfig registers including what the LOAD packets read from memory tables at
submit (fs 186-229), SET_BASE for every index (fs 231-232), INDEX_BASE, INDEX_BUFFER_SIZE, INDEX_TYPE and
NUM_INSTANCES (fs 233-240). In front of a draw buffer that DRAWS at its top level the host puts the whole tracked
state back as one job with the buffer (unit 9340, 9390-9400; `emit_prefix`, fs 254-292), unconditionally: nothing
detects whether a foreign job ran in between (no preamble flag, no context query; `direct.cpp` 702, 1760-1778). The
record of why: F204, state left by other processes on the ring showed in the picture; on every buffer the prefix
halved the frame rate, so it is on drawing buffers only (unit 7619-7633).

So the first reading of the carried-base defect was too wide a second time: a drawing buffer DOES get its SET_BASE
back, inside the prefix, and the backend's check then sees a base. The packets "without a base" are in buffers
that get no full prefix, or follow a base of 0.

**The gaps, each a place where the title's graphics queue does not see its own state:**

| gap | what is missing | lines | what can follow |
|---|---|---|---|
| a draw buffer that only dispatches | it gets the compute SH registers 0x204-0x3ff back and nothing else: no SET_BASE, no context or uconfig state | unit 8301-8345, 9367-9377 | its DISPATCH_INDIRECT reads arguments at the base the last job on the ring left: wrong group counts, a long or endless dispatch. This is what `kit/mkcb448.py` closes for the base |
| draws only in chained or called pieces | the prefix comes only with `BC5_DIRECT_PREFIX_CHAINS=1` | unit 8361-8375 | a draw on foreign state; the word's default has to be read |
| a buffer with neither draw nor dispatch | nothing | unit 9776 | none for registers (the next drawing buffer's prefix has them) |
| SET_PREDICATION | not tracked and not passed: the policy's default drops it, so it never reaches the GPU | policy table row 11 | a predicated draw always runs: a difference from the console in its own right, picture and load, not a hang |
| uconfig registers written in the indexed form (0x7a) | replayed as the plain form, the index field dropped | fs 64, 141, 187, 268 | wrong primitive or index type or instance count in the replay; effect not verified |
| CONTEXT_CONTROL | the title's value is tracked and never replayed; the policy forces one value | fs 241-242, `policy.cpp` 633-637 | F926: the processor's register shadowing is off |
| registers loaded from tables | read on the CPU at submit and replayed as plain writes | fs 191-229 | a table the GPU fills later, or one not mapped at that moment, gives old or missing values in the prefix |
| the host's own decompress job before a present | the SH and uconfig registers it writes are not restored (its header says so) | unit 15856-15861 | foreign SH state until the next drawing buffer's prefix |
| the rest of a split buffer sent as a "state" job of its own | a foreign job can run between it and the rest | unit 9767-9773 (the hazard is named at 9386-9389) | state lost between the two |

The kernel restores none of this per context for us: the host uses one context and no preamble buffer.

**The other half: do foreign jobs come at all.** How many jobs of other processes land between two title buffers
is in no record: the emulator counts its own jobs, the sampler does not log the ring's sequence over time. One
read on the box settles it (the ring's emitted sequence from `amdgpu_fence_info` twice, some seconds apart, during a
run, against the emulator's own "jobs gfx" count over the same seconds; once with the desktop shell up, once from
the lean shortcut). If nothing foreign submits to the GFX ring while a title runs, the whole class is removed at
its source and the unconditional prefix, which costs frame rate, has nothing left to repair except the host's own
jobs. That is the 11-26 target, the frame displayed directly with no compositor on the ring, seen from this side.

**The console's model, as far as the records go.** 56 compute queue ids, each registered like a hardware queue,
a wait stopping only its own queue (exp 0443's reading of public code, F19, F20); "each guest queue is its own
hardware queue" is marked there as an inference. What the console's graphics queue keeps between two buffers has
no external source in the records; it is read off the title's own streams (the comments at unit 230-233 and
7637-7640).

**Steps, smallest first** (plan; each a universal switch in a test build):

1. the read above (foreign jobs a frame); no build;
2. the carried SET_BASE (`BC5_DIRECT_CARRIED_BASE`, built, queued): expected, the journal's "without a base" falls
   to the base-0 ones and "bases set again" takes the rest;
3. the same small put-back for the other base and index state on a dispatch-only buffer (index base, size, type,
   instances): a few packets, not the full prefix;
4. the indexed uconfig form replayed as written;
5. SET_PREDICATION passed and tracked: first the closed register has to say why it is dropped;
6. the guest queue id travelling with each buffer (the chain segment and the direct call): the base every further
   per-queue state needs; today only the graphics queue passes the GFX ring, so it changes no count by itself;
7. no foreign process on the ring (direct display): another line of work; when it stands, measure the prefix off;
8. exp 0444, every wait evaluated by the GPU: needs the pinned ten-ring module; its "the host's holds deadlock on
   the stock kernel" stands for the reasons its record gives (an idle entity re-picks a ring, four compute
   entities a context, a polling job blocks its ring).

## The stuck buffer holds the host's prefix, and the stuck draw's primitive type comes from it in the plain form (2026-11-30)

Read on the box from the dumped gfx buffer of 2026-11-29 00:00 (packet places, register offsets and command
values only).

- The dump is not the title's bare buffer, as an earlier section says. It starts with CONTEXT_CONTROL
  `0x80000000 0x80000000` and CLEAR_STATE command 0, and the same pair stands again at dwords 3077 and 3080: the
  head of the host's full prefix (`emit_prefix`, `backend/src/full_state.cpp` 254-292), twice. The job is two
  prefixed buffers. It is the stream as the unit hands it to the backend; the backend's own insertions (the count
  check) are not in it.
- The second prefix runs to about dword 4420: its uconfig block sets the primitive type and the index type at
  4264, the instance count at 4275 and GE_CNTL at 4278, all in the **plain** form (0x79); its NUM_INSTANCES packet
  is at 4410, INDEX_BASE at 4415, INDEX_BUFFER_SIZE at 4418. Before dword 5096 the whole job holds 73 plain
  uconfig packets and 3 indexed ones (0x7a).
- Between the end of that prefix and the stuck draw at 5096 the title's own packets set the index type once, in
  the **indexed** form (dword 4524), and neither the primitive type nor the instance count.
- So the draw that never ended ran with a primitive type last written by the host's prefix in the plain form.
- `BC5_DIRECT_PREFIX_CHAINS` is "1" in the defaults (`switch_defaults.hpp` 154), so chained pieces with draws
  get the prefix too; that gap is closed by default.

Why this may matter (a candidate, not a finding). The tracker stores an indexed uconfig write by its register
offset alone and replays every uconfig register with the plain packet (fs 64, 141, 187, 268). The title, like the
public desktop drivers for this chip generation, writes the primitive type, the index type and the instance count
with the indexed packet. `TODO(verify)`: the public source and its reason (as remembered: the indexed form also
updates the command processor's own copy of the value, which its draw handling uses; a plain write changes the
register only). If that holds, then after our prefix the register says the title's primitive type while the
processor's own copy still holds the last INDEXED write on the ring: the title's from an earlier buffer when
nothing else ran in between, another process's when the compositor did. A draw whose geometry engine and command
processor disagree about the primitive type is a way for 16 vertices to keep PA, GE and SX busy, and it would
come and go with the compositor's jobs, which fits a stall every second day.

What decides it, cheapest first: the public source read (no run); then a census word in the next build that
counts, per run, drawing buffers where the prefix replays a register in the plain form that the title last wrote
in the indexed form (expected: every prefix); then the fix, step 4 of the list above (the tracker keeps the form
and the index, the prefix replays as written), which is two fields and one branch in `full_state.cpp`; then run
count with the sampler.

Against the other gaps for this draw: registers loaded from tables are loaded by the title's own LOAD packets
right before the draw (5020, 5030), on the GPU, so the prefix's copy of them does not matter here; the forced
CONTEXT_CONTROL applies to every buffer of every run; the separate "state" job is not used for a drawing buffer.
One more host change sits before the draw: a CLEAR_STATE with command 2 at dword 4384 inside a COND_EXEC range of
11 dwords (4379), in the prefix's tail; what emits it and what it leaves was not read.

## The public sources on the indexed uconfig packet: the reason given above is not supported (2026-11-30)

Fetched: Mesa main at `f55756e65f30` and Linux master at `fe6ff8d5d675`, both 2026-11-30.

- The helper that chooses the packet: `src/amd/common/ac_cmdbuf.h` 349-356 (and radeonsi's
  `si_build_pm4.h` 273-275 with the same condition): SET_UCONFIG_REG_INDEX on this generation and later, the plain
  packet only before it or on old firmware; the index goes into bits 31:28 of the offset dword.
- Written through it: VGT_INDEX_TYPE with index 2 by both drivers (`radv_cmd_buffer.c` 7907,
  `si_state_draw.cpp` 1546); VGT_PRIMITIVE_TYPE with index 1 by the Vulkan driver (`radv_cmd_buffer.c` 3958, 4709),
  while the GL driver writes it with the **plain** packet on this generation (`si_state_draw.cpp` 1302-1303);
  IA_MULTI_VGT_PARAM with index 4 on the generation before only. No site uses index 3 (the instance count).
- **No reason is stated anywhere in the fetched sources**, and nothing says what a plain write does on this
  generation. The only text is an availability note at `sid.h` 217.

So what was written above as "as remembered" (the indexed form also updates the command processor's own copy) has
no public source, and one public driver writes the primitive type plainly on this very generation. The candidate
"the stuck draw's primitive type was replayed plain" is weakened to: a difference from the title's stream, of
unknown effect. For the index type the two drivers agree on the indexed form, and there the title's own indexed
write came after the prefix in the stuck buffer. The fix stays what it was built as: the prefix puts back what the
title wrote, in the form it wrote it.

## The CLEAR_STATE at dword 4384 is the title's own, and the host does not restore that kind of pop

No host code emits a CLEAR_STATE with command 2 or a COND_EXEC in a prefix (the unit holds neither packet as a
constant; the prefix writes CLEAR_STATE command 0 once, at its head). The COND_EXEC at dword 4379 and the
CLEAR_STATE command 2 inside its range are the title's packets; the second prefix therefore ends before 4379, and
the NUM_INSTANCES, INDEX_BASE and INDEX_BUFFER_SIZE packets at 4410 to 4418 are the title's as well.

Command 2 is the pop of a saved context. The backend turns every CLEAR_STATE into command 0 and keeps the saved
contexts itself, restoring a pop with plain context register writes (`backend/src/policy.cpp` 701-703,
`direct.cpp` 1342-1343); its header says a pop inside a COND_EXEC range is **not** restored
(`include/bc5/state_stack.hpp` 40; F926). So in the stuck job, 700 dwords before the stuck draw, the title pops its
saved context under a condition, the host replaces that with a clear to the defaults and puts nothing back, and
every draw after it runs on default context registers except what the title's own LOAD packets set afterwards
(eight LOAD_CONTEXT_REG_INDEX between 4450 and 5020). A console's command processor restores the saved context
itself. This is a recorded difference (F926, known for its effect on the picture) standing right in front of the
draw that never ended; whether a draw on default context state can keep the pipeline busy is not known.

Does the prefix cover everything its own CLEAR_STATE resets: it replays every context register the tracker ever
saw the title set, from the first buffer on, so a register set once at start-up is put back each time. Left out:
a register that came from a table the reader could not read at that moment (counted, not replayed), the
LOAD_CONFIG_REG packet (not tracked), and anything the title relies on from the processor's defaults differing
from the kernel's clear state, which no one has compared.

## Census chain v11

`kit/mkui448.py`, `census/dechain448v11.sh`: v10 with the indexed uconfig replay (`BC5_DIRECT_UCONFIG_INDEXED`,
off unless set; lean and normal) and the census word `BC5_0448_UCFORM` (normal only): once a second the prefixes
made, those holding a uconfig register the title last wrote indexed, how they were replayed, and the same for the
primitive type, the index type and the instance count. Unit `6f8f9ec2` -> `458b89c1`; the tracker, its header and
its test `c49ae21f 4ce01be5 1d41edb1` -> `28498481 f1ea908a 5be4e577`. Checked on the laptop: `full_state.cpp`
compiles and a harness with the test's cases passes (plain replay byte for byte as before, indexed replay as
written, the replay restoring its own form, a later plain write forgetting it); the chain's stand-in run goes to
its end. Not checked: the unit as a whole, the Catch2 build, a real run. Not built: the count of draws that ran
on a plain replay (it needs the tracker's state at every draw; the per-prefix count answers the same question).

## Two withdrawals: the title reloads all its state after the conditional clear (2026-11-30)

Read on the box from the same dump: every packet between dwords 4360 and 5100 that sets or loads register state
(places, table addresses and counts).

| dword | packet | registers |
|---|---|---|
| 4379 | COND_EXEC over 11 dwords, holding the CLEAR_STATE command 2 at 4384 | |
| 4395 | LOAD_CONTEXT_REG_INDEX, one block of tables outside the buffer | 921 |
| 4400 | LOAD_SH_REG_INDEX, the same block | 174 |
| 4405 | LOAD_UCONFIG_REG_INDEX, the same block | 57 |
| 4450 to 5020 | LOAD_CONTEXT_REG_INDEX x8, tables in the buffer's own data area | 1, 47, 33, 33, 83, 33, 97, 87 |
| 4599, 5025 | LOAD_UCONFIG_REG_INDEX, the data area | 3, 3 |
| 4575, 4604, 5030 | LOAD_SH_REG_INDEX, the data area | 10, 12, 12 |

No SET_CONTEXT_REG in that span.

1. **The unrestored conditional pop is withdrawn as a suspect for this draw.** The conditional CLEAR_STATE is the
   head of a full reset that the title's driver emits at the start of its buffer: directly after it, without a
   condition, all 921 context, 174 SH and 57 uconfig registers are loaded from tables, and each draw group then
   loads its own. Nothing is left at a default by our not restoring the pop. F926 stays a recorded difference.
2. **"The primitive type came from our prefix in the plain form" is withdrawn for this draw.** That read looked
   at SET packets only. The title loads its uconfig state with LOAD_UCONFIG_REG_INDEX, the last time 71 dwords
   before the stuck draw; those loads run on the GPU after our prefix. The fix of `kit/mkui448.py` stays right for
   a buffer that does not reload; it is not a suspect here.

What the stuck draw's state does depend on is the content, when the GPU executes each LOAD, of tables in the
command buffer's own data area (87 context, 3 uconfig and 12 SH registers loaded between 5020 and 5030) and of its
argument buffer. A title that refills that area for a later frame while the GPU still reads it, because a label
said the frame was through, is the one reading left that fits everything read so far: state taken from memory at
GPU time, programs without loops, arguments sane two seconds later. The census word of v9 (a label written by the
host while a job carrying the title's own write of it is in flight) tests whether that can happen; the sampler's
capture prints the registers those tables hold at a stall.

## Was the title told too early that the stuck job was through: what the capture shows (2026-11-30)

From here on every candidate in this note is marked **checked** (its own read of a dump, a log or a source came
back and says it) or **unverified**.

Read on the box from the capture of the run that stalled on 2026-11-29 00:00 and its fault record.

- **Checked: nobody had written the stuck buffer's last labels when the probe ran.** The buffer ends with five
  end-of-pipe label writes (dwords 7504 to 7544); two seconds after the stall began each of those addresses still
  held an older value (a frame counter one below the value to be written, a flag at 0 that was to become 1, a
  flag at 1 that was to become 0). So neither the GPU nor the host had told the title through those labels that
  this job was done.
- **Checked: the journal holds no line of a host write to any label of that buffer** outside the probe. That is
  weak: the journal does not log the soft CP's writes at all, so only the values above are evidence.
- **Checked: the host itself cleared a flip label 7,780 times in that run** (the journal line "flip label ... still
  set at the wait: cleared", `src/libs/bc5LleAgc.cpp` 9509-9510), about eighteen times a second over 432 s, that
  is at nearly every frame's wait on a flip label. Each of those is the host telling the title that a flip has
  happened, at the moment the title's stream asks, whether or not it has. A console writes that label when the
  flip is done.
- **Checked: the stuck job was submitted at about t = 430.33 s**, 0.04 s after the last flip line of the journal
  (430.287 s); its fence was waited for 2008 ms.
- **Unverified: that such a clear comes before the real flip, and what the title does on it** (reuse of a display
  buffer, of the frame's data areas, or nothing harmful). The census word `BC5_0448_HOSTLABELS` in the build that
  is queued counts exactly these writes (site 3) and says for each whether a job that carries a write of the same
  label was still in flight.

## The context push and pop, the forced CONTEXT_CONTROL, and F926: the records read (2026-11-30)

All **checked** against the files named unless marked.

- **The commands.** CLEAR_STATE's command field: 0 clear, 1 push, 2 pop, 3 push and clear (the public AMD driver
  layer's packet header, cited in `backend/include/bc5/state_stack.hpp` 11-14 and F35). A console's driver
  brackets its own internal draws with CONTEXT_CONTROL (shadowing off), a push, the draw, CONTEXT_CONTROL
  (shadowing on) and a pop (exp 0016's README 615-622).
- **Why the backend turns 1 and 2 into 0.** F27 (exp 0016, runs 16 to 20): executed as written, the command
  processor finished that submission and stopped 5 to 100 ms later on whatever came next; a firmware stall takes
  the box down (F28). They were dropped first, then rewritten to command 0 (`backend/src/policy.cpp` 701-704), and
  the pops emulated (`state_stack.cpp`). The stated cause: the kernel sets up no shadowing for the command
  processor on this generation.
- **Never tested in the right setting.** The runs that hung already had CONTEXT_CONTROL forced to one value
  (shadowing off). Whether push and pop work with the title's own CONTEXT_CONTROL is not in any record
  (**unverified** either way).
- **The emulation.** One tracker a device, on the root buffer of GFX jobs only; context registers only. An
  unconditional push saves the tracked context; an unconditional pop replaces the packet with plain writes of the
  saved registers. A CLEAR_STATE inside a COND_EXEC range is only counted: the stack is untouched, nothing is
  restored, and the GPU runs a full clear when the flag is set (`state_stack.cpp` 71-83; its test 65-82). The
  reason given is one sentence in exp 0016's README (636-637). The backend's other tracker and the unit's walker
  treat the same packets as unconditional, so the host's trackers disagree at that point.
- **The journal** has a line per submit with pushes, pops and the conditional count (unit 15695-15698), but only
  when a push, a pop or an unmatched pop is there: a submit whose only CLEAR_STATE is conditional prints nothing.
- **F926** (the third title's blocks at object borders, open): forcing CONTEXT_CONTROL to `0x80000000 0x80000000`
  switches the command processor's register shadowing off, so the driver's per-frame loads of context and SH
  registers from the shadow area load zeros; with the title's own value 163 of 960 and 15 of 641 dwords are
  non-zero. The sequence is the system driver's, so every title has it. A switch to pass the title's
  CONTEXT_CONTROL exists (`backend/src/direct.cpp` 1302-1307, default off); F932 ran a private build with it clean
  on three titles; the open question Q47 names the build that still has to be played.

**What follows for the stuck job** (the full reload at dwords 4395 to 4405 is that driver sequence: 921 context,
174 SH and 57 uconfig registers from one block):

- **Checked:** with the forced CONTEXT_CONTROL in front (the dump has it at dwords 0 and 3077), those loads read
  the shadow block as it is, in every frame of every run, not only in the one that stalled.
- **Unverified:** what that block held in the stalled frame, and whether a draw can hang on it. It is the same in
  clean runs, so it cannot be the whole cause of a stall that comes once in two days; it can be the standing
  condition under which something rare becomes fatal.

**The conditional pop's console-true form is not a small change.** The restore would have to run under the
title's own condition: the saved registers inserted inside the COND_EXEC range, whose count the backend already
knows how to grow (`indirect_check::insert_before`). But the host does not know whether the flag was set, so after
such a pop its own picture of the context and of the stack's depth has two values; a conditional push pairs with
a conditional pop only if nothing writes the flag between; and the most common case in the records is a pop with
an empty host stack, for which what a console restores is not known. Before any of it: per-run counts of
conditional pushes and pops and their flags, which only a private kit of exp 0439 printed. It stays in the step
list as its own item, after the title's CONTEXT_CONTROL is passed, which is the larger and already prepared half
of the same difference.

## The title's CONTEXT_CONTROL as a test step; the flip label's life; what "jobs gfx" counts (2026-11-30)

Marks as before: **checked** means the line or record was read.

**The pass switch.**

- Checked: `BC5_0439_PASS_CONTEXT_CONTROL` is read with a plain getenv in `backend/src/direct.cpp` 1302-1307 and
  F934 says it "is compiled in and off" in the shared build; nothing guards it for lean. So the shared normal and
  lean both read it.
- Checked: the record of the one played run with it (exp 0439's README 2144-2151, the third title, arm N2): the
  maintainer saw the blocks at the borders gone, and the run ended in a freeze of the whole machine with no kernel
  line, read there as memory reclaim under pressure (its own `TODO(verify)`). A guarded form and a version with
  locked imports were prepared after it in that experiment's private kit.
- Correction: an earlier section says F932 ran a build with the switch clean on three titles. F932 is about frame
  pacing; no record of such a three-title run was found. Withdrawn.
- Checked: the host's prefix writes its own CONTEXT_CONTROL, the forced value, in front of every drawing buffer
  whatever the switch says (`backend/src/full_state.cpp` 264-265; the tracker keeps the title's value and does not
  replay it). In the stalled job no CONTEXT_CONTROL of the title stands between that prefix and the driver's big
  reload. Unverified: whether the title's own value, once passed, comes late enough in each buffer to govern those
  loads; if not, the pass alone changes less than F926 suggests and the prefix has to replay the title's value.
- Evidence that it took effect: each submit line of the journal ends its counts with "cc N", the CONTEXT_CONTROL
  packets rewritten in that submit (unit 15660); with the pass on, no line may have a non-zero count. The quiet
  journal writes only part of the submit lines, so it is a sample.
- The stuck draw's registers, by count only (checked arithmetic, unverified content): the big reload sets 921
  context registers; the seven per-draw tables before the stuck draw set at most 413 if no two overlap; so at
  least 508 context registers had only the big reload's value at that draw. A render target, a viewport with its
  scissor and a depth target together need a few tens of registers, so they can all be among the 87 of the last
  table; whether they are is not readable.

**The flip label.**

- Checked: the label is set by the title's own stream and cleared by the host in three places at or after the
  flip (unit 17029, 17067, 17085). A count of flips outstanding exists only for deferred flips (16998-17000).
- Checked: at a top-level wait the host sleeps only while that count is above zero, then clears the label itself
  if it is still set (9484-9511). The second title runs with undeferred flips (its launcher turns the deferral
  off; F141 to F143), so the count is always zero there and every such wait that finds the label set is cleared at
  once by the waiter. That is the line seen 7,780 times: one a flip.
- Checked: in that mode the flip in question has been submitted and waits in the host's queue for its
  presentation; the host's own later clear, at the presentation, then lands on a label that is already zero.
- So on the second title the flip label does not gate the title at all: the wait the title wrote to hold a frame
  until the flip before it has happened ends at once. A console's wait ends when the flip writes the label, with no
  bound (F930 says so in the same words). Unverified: which buffer index that wait names and what the title does
  with the time it gains.
- The record against leaving the wait to the GPU (exp 0071, F130): the label page was not mapped for the GPU in
  one run and lost its mapping in the other; both ended in a machine down. Those two reasons belong to a wait held
  by the GPU; a wait served on the CPU and released by the host's own flip event has neither. F930 already ran
  the nearest form in a private build (wait only while a flip is pending, a 2 s bound): it ended none.
- What a console-true CPU form needs, from the code: a flips-outstanding state for undeferred flips too, raised
  before the title's wait can look; an event at each of the three clears; and care at the second wait site, which
  runs under the device mutex (unit 14602), where an unbounded block would hold it.

**"jobs gfx".**

- Checked: it counts every submission the direct path makes to the GFX ring, one per call, the host's own
  decompress job included (unit 15478-15480); a retry after a fault and the self-test jobs are not counted; lean
  has no counter.
- Checked: the emulator's Vulkan presenter is outside it: one submit and one present per presenter tick, and the
  presenter ticks at every display refresh whether or not the title flipped (`videoOut.cpp` 837-902), plus the flip
  preparation per title flip.
- So the 180 jobs a second the ring saw beyond "jobs gfx" are at least in part the emulator's own presenter (about
  60 a second by that code, unverified as a count) besides the compositor and the shell. Per-process engine time
  from the kernel's fdinfo splits it. The direct-display plan (ADR 0017, proposed, not wired) replaces that
  presenter; menu and overlay stay on Vulkan in it.

## Are the title's buffers a ring of several frames or reused every frame (2026-11-30)

Read on the box from the fault record of 2026-11-29 00:00 (the last 400 wait lines, which carry each compute
buffer's guest address and time) and from the dumped gfx job.

- **Checked: the second title's compute buffers are a fixed set reused every frame.** Sixteen buffer addresses,
  128 KiB apart (0x11e0e2.... to 0x11e100....), and the same address comes again one frame later: the buffer at
  0x11e0f0.... is named at 1798.908 s, 1798.912 s, 1798.952 s and 1798.957 s of the run, the one at 0x11e100....
  at 1798.915 s and 1798.957 s. The cycle is about 40 to 44 ms. So for a compute buffer one frame of GPU lag
  reaches its reuse; there is no ring of several frames to absorb a late job.
- **Checked: the gfx buffer's per-draw tables lie in one area**, 0x11e0b0bb80 to 0x11e0b0fe88 for the second
  buffer of the stuck job (the first buffer of that job has no table there).
- **Unverified: that this area too is the same every frame.** The capture holds one gfx job only, and the journal
  names no address of that area. By the compute buffers' pattern it is likely; it is not read.
- **Unverified: what tells the title that a buffer may be refilled.** Each compute buffer opens with a wait for
  zero on a label of its own queue and ends with end-of-pipe writes, the shape of a lock on the buffer; whether
  the title also reads those labels on the CPU before it refills, and which label guards the gfx data area, is in
  no record.

What this gives the remaining reading: with buffers reused every frame, a single early "done" is enough for the
title to refill memory a running job still reads; it needs no build-up over frames. It does not show that an
early "done" happens.

## The flip wait: design and the build (2026-11-30)

Target: the title's flip wait ends when the flip has happened. Marks as before.

**The old attempt (checked, exp 0439's README 2982-3046).** `BC5_0439_FLIP_WAIT_PENDING=1` made the wait hold
while the buffer's flip was pending whatever the label read, with `BC5_0439_FLIP_WAIT_MS` as its bound. On the
third title, a 1,200 s ride with a bound of 2,000 ms: 20,858 flip-label waits, 2 passed with the flip pending (at
the start), none ended by the bound, no GPU line. It lived in that experiment's private build and was not carried
into the shared one. It worked on the count of DEFERRED flips, the only count there is; the second title's flips
are not deferred, so that form would change nothing for it.

**The pieces.**

1. A count of undeferred flips outstanding, per buffer index: raised in the title's flip call when the flip was
   accepted, before its request can reach the clearing thread (unit, the undeferred branch after
   `VideoOutSubmitFlip`); lowered by that thread after it cleared the label at the presentation. The title's wait
   for that buffer comes in a later submit of the same thread, so the count is up before the wait can look.
2. The wait (the top-level site): with the switch it holds while a deferred or an undeferred flip of the buffer is
   outstanding and the label is still set, up to the switch's bound instead of 100 ms. It still polls every 50 us,
   as the code there does; the release is the flip thread's own clear of the label.
3. The wait in chained pieces is left as it is: it runs inside the submit under the device mutex (unit 14602), and
   a long block there holds every other submit. Moving it out is a change of its own.

**What the wait must not do, and how the build answers.**

- Block for ever when the flip failed: a failed flip call clears the label at once and is not counted (checked in
  the code: the count is raised only on the accepted branch). No other exit was found; the bound covers one.
- Block while the presenter is stopped (a hidden window, the form the lean shortcut runs in): unverified whether
  the presenter then still completes flips. If it does not, every wait runs to the bound; the counters show it at
  once ("ended by the bound"), and the bound keeps it a slow run, not a freeze. This has to be looked at in the
  first lean run before the word goes into any shortcut.
- Block the chain watchdog: the thread's open chain is flushed before the wait is decided (unit 9469), so nothing
  of this thread is held back while it waits.
- A stuck wait becomes a record, not a freeze: on the bound the old clear runs, as today, and the line counts it.

**Expected effect.** The title gets back the pacing it asked for: a frame that renders into a buffer waits until
that buffer's previous flip was presented. Exp 0162's note in the code says what the missing gate does on the
second title: its frames ran at whatever the GPU allowed, 22 to 31 ms against the 33.3 ms of its flip rate. So
the frame rate should not fall below the flip rate and should stop exceeding it; fewer frames are in flight at
once. For "buffers reused every frame, one frame of lag reaches the reuse" it removes one way for the title to
run a frame ahead of the GPU; whether that is the way that matters is unverified.

**The test.** `kit/mkfw448.py`, the unit only: `BC5_DIRECT_FLIP_WAIT_EVENT` (off unless set and not "0"; "1" is a
bound of 2,000 ms, another number the bound in ms; lean and normal; no title key). The two counts are kept whether
the switch is set or not (two atomics); behaviour changes only with the switch. Normal builds print once a second
"[fw448] sum": waits entered, ended by the flip, ended by the bound, the longest. With it on, the host-label
census's site 3 (the waiter's own clear) should fall to the waits that ran to the bound, zero in a healthy run.
`census/dechain448v12.sh`: v11b plus this, unit `458b89c1` -> `61b87b3e`; a run gets the word with
`DE448_FLIP_WAIT=1`. Checked on the laptop: the patcher applies and refuses a second run, the patched places read
back as intended, the chain's stand-in run goes to its end. Not checked: any compile of the unit, any run.

## The carried-base fix is WITHDRAWN: it is exp 0345 again (2026-11-30)

**Checked** (`docs/HANDOFF.md` F417 and F91, `experiments/0345-gfx-dispatch-window-base/README.md`, its Verdict
at line 200):

- Exp 0345 gave the title's unbased GFX-form indirect dispatches a base. Its first build put SET_BASE 1 in front
  of every such dispatch with no SET_BASE earlier in its buffer and checked the arguments there; its second
  carried both base registers across jobs. Both took the box down about 100 s into a route: the command processor
  read a page it had no right to, the ring reset failed, the device reset followed, and the second time the box
  did not come back by itself. Verdict: "Failed, twice, in the same way, and withdrawn." The conclusion recorded
  with it (D16): new polls by the command processor at addresses the host only infers turn a wrong guess into a
  dead box.
- The same record explains the "without a base" count: the title keeps one base 1 per shader type (bit 1 of the
  packet header) and carries it across buffers; a draw buffer there had 5,009 graphics-type dispatches with small
  offsets before its only, compute-type SET_BASE 1, while the backend's check has tracked a single base since exp
  0052.
- F91: the SET_BASE of a dispatch's base needs the compute shader-type bit; without it run 64 hung.

`kit/mkcb448.py`'s fix puts a SET_BASE in front of a buffer's first unbased indirect packet and then lets the
check poll through it. That is exp 0345's mechanism. It also emits the SET_BASE without the shader-type bit and
takes its base from the unit's single carried value, which mixes the two types. It was built without this check
of the closed register, against the rule of 2026-11-30, and no named change removes exp 0345's reason for
failure. **The switch `BC5_DIRECT_CARRIED_BASE` must not be set in any run.** With it unset the build's behaviour
on that path is unchanged (tested: the same bytes as before). What stays useful from that patch is the journal's
split of the unbased packets into those behind their buffer's own SET_BASE to 0 and the rest.

The earlier sections that call the unbased packets a defect of ours with a fix are superseded by this one: the
packets are real, the reading that the host should give them a base was tried and closed. The record's own next
design was a host-side check of the arguments through the mapping, before any packet is changed.

For the same reason the step "put the base and index state back on a buffer that only dispatches" is not built:
it would replay SET_BASE through the tracker, which drops the header's type bit and keys the base by its index
alone (`backend/src/full_state.cpp`, `put_header` and the SET_BASE branch). The full prefix in front of every
drawing buffer does replay SET_BASE in that form today; whether that is right for a title with one base per
shader type is an open point of its own (**unverified**).

## The other steps' register check (the helper's read, 2026-11-30)

- SET_PREDICATION (**checked**): no row in the policy table, so the table's default drops it; no decision about
  it. Exp 0405 lists it as a difference ("predicated work always runs"). It was passed once behind a private
  switch (exp 0401, series e6p): the filter saw none in any arm. Every count in the records is zero (exps 0088,
  0275, 0385, 0387, 0401, 0428, 0439). An older note warns that on older console GPUs a command processor "never
  finishes" that packet. So: a difference on paper that no recorded title buffer exercises; passing it changes
  nothing until a title sends one, and should then run with the stall record on.
- The flip wait in chained pieces (**checked** for the lines named): it runs inside the submit under the device
  mutex, the ring's mutex, on the chain path the slot's flush mutex, and when the watchdog submits also the chains
  mutex (unit of the test build 15585-15586, 7696, 7797), for up to 100 ms a wait. The pieces are readable on the
  submitting thread before any of those locks: the tracker's walk reads nested buffers there, and the
  prefix-for-chains test collects the pieces (unit 9005-9009, 10301). The top-level wait is already served at
  that earlier point, after the thread's open chain was flushed (10435). Nothing between that point and the mutex
  was found to read the piece wait's result. **Plan:** serve piece waits in the same place as the top-level one
  (collect the pieces with a mapping snapshot, flush the open chain when a wait is unmet, wait as the top-level
  site does), and leave the block under the mutex only as a fallback for a wait found there that was not served
  before. **Unverified:** that the piece memory cannot change between the early collect and the later one, and
  the threads of four other callers of the submit path.

## Register check before the first runs of the two stream-changing switches (2026-11-30)

Method: a search for the packet name and its opcode over `docs/HANDOFF.md`, `docs/decisions` and every experiment
README, each hit read, plus the prefix rows of the findings table that name a hang or a reset. It is a keyword
search, not a full read of every record.

- **Indexed uconfig replay in the prefix (`BC5_DIRECT_UCONFIG_INDEXED`): checked, nothing closed touches it.** No
  record tried it and none ties a stall to the indexed packet. The titles send the indexed form themselves for the
  index type (exp 0016 README 150, exp 0160 README 50). The host has sent the indexed packet in front of every gfx
  buffer once: exp 0016 run 62, a prologue with index 1 (primitive type), result "no change", no stall (README
  465-469). The same record says the first title's primitive type reaches the GPU only through load tables, so the
  census count for "primitive type" is expected near zero. Neighbour: F601/F608, a prefix boundary rule that "can
  fail when a stored UCONFIG 0x261 is replayed"; it is about where a split boundary is found. **Unverified:** that
  no code measures the prefix by its register runs (an indexed register is now a packet of its own).
- **The flip wait (`BC5_DIRECT_FLIP_WAIT_EVENT`): checked, nothing closed forbids it.** Exp 0071 / F130 left the
  wait to the GPU (two machine-downs): a different form. Exp 0162 / F212 moved the clear of the label from the
  submission to the presentation and was kept; its row says the label never gates the second title. It did not
  touch the clear made by the waiter, which is why the label gates nothing today. Exp 0070 (the comment at the
  deferred path): waiting for the flip to be SHOWN gave 30 fps on the first title in one level, so they wait for
  the copy; the deferred path is not changed here, but it is a warning for reading the run: a lower frame rate with
  the switch is a result, and the bound keeps it from being a freeze.

## The full prefix and the base registers (a read only, 2026-11-30)

**Checked (the code):** `backend/src/full_state.cpp` 254-255 stores a SET_BASE by its base index alone
(`set_base[p[1] & 0xf] = body()`): the header, and with it the shader-type bit, is not kept. `emit_prefix` (310,
through `put_header` 64-67) writes each stored base back with a header that has no type bit, the graphics type.
`backend/tests/full_state_test.cpp` 128-129 tests graphics-type packets only. `backend/src/indirect_check.cpp`
140-143 also takes any SET_BASE index 1 as the one base, whatever its type.

**Checked (the records):** F417 (probe reads of exp 0345): the second title keeps one base 1 per shader type and
carries it across buffers; a drawing buffer there had 5,009 graphics-type dispatches before its only,
compute-type SET_BASE 1. F91: a dispatch base set without the compute type bit hung run 64.

**What follows, if the command processor holds one base per type (unverified beyond those two records):** in
front of every drawing buffer the prefix sets the graphics-type base 1 to the value of the title's LAST SET_BASE
1 of either type. When that last one was compute-type, the graphics-type base gets the compute value, and the
compute-type base is not put back at all (it stays as the ring's last job left it, ours or another process's).
An indirect packet of that buffer that relies on a carried base then reads its arguments from the wrong place.
A packet with its own SET_BASE in front is not touched; the stuck draw of 2026-11-29 00:00 has its own SET_BASE
four dwords before it (**unverified** which type its header carries; the capture's job list can say).

**Not a fix to build now.** Keeping the type with the base (a key of index and type, the header written back as
the title wrote it) replays only the title's own packets, so it is not exp 0345's inferred base; but it changes
which address the command processor reads for unbased packets, the place where 0345 took the box down, and no
count says how often the case occurs. **First a count** (census, normal build only, one switch): per drawing
buffer that gets a prefix, the type of the last SET_BASE 1 the tracker saw, and how many indirect packets of
each type the buffer runs before its own first SET_BASE 1 of that type. Zero mixed cases closes the point.

## The base type in the stalled job, and the count (2026-11-30)

**Checked** (the dumped gfx job of 2026-11-29 00:00, headers only, read on the box): the SET_BASE at dword 5092
has the header 0xc0021100, type bit 0 (graphics); the DRAW_INDIRECT at 5096 has 0xc0032400, type bit 0. So the
stuck draw and its own base are of the same type: the type mix is not that draw. In the whole dump: SET_BASE
index 1 of the graphics type 53 times, of the compute type once; 6 DRAW_INDIRECT and 44 DRAW_INDIRECT_MULTI, all
graphics-type, each with a graphics-type SET_BASE 1 as the last one before it; 43 DISPATCH_DIRECT, no indirect
dispatch. The dump holds two host prefixes, whose SET_BASE packets are graphics-type by construction, so part of
the 53 are ours. One job is no distribution.

**The count** (`census/mkbt448.py`, tag bt448, the unit only, normal build only, `BC5_0448_BASETYPE=1`): in the
walk that feeds the shared tracker, before the host edits anything; it changes no packet. Once a second a line
"[bt448] sum": drawing buffers, those entered while the last SET_BASE 1 of the stream was compute-type, those
holding a mixed packet (no SET_BASE 1 of the packet's own type earlier in the buffer, and the buffer entered
behind a base of the other type); SET_BASE 1 per type; and for indirect dispatches and indirect draws per packet
type: where and of which type the last SET_BASE 1 before the packet was, how often the packet directly in front
was a SET_BASE 1 (per type), and the packets without an own-type base with the mixed ones among them.
`census/dechain448v13.sh`: v12 plus this, unit `61b87b3e` -> `f9b5d1fb`; the word is set in every run.
Checked on the laptop: the census code compiled alone with a harness and gave the expected counts on five made-up
buffers (own base, carried base of each type, a nested buffer, a buffer that is not a drawing buffer); the
patcher refuses a second run; the chain's stand-in run goes to its end and prints the line. Not checked: a
compile of the whole unit, any run.

## The indirect draws' arguments: the journal run of 2026-11-30 and the stalled job (2026-11-30)

Sources: the journal run on the shared normal build (480 s, second title, no GPU line; the run's play log on the
box), the dumped gfx job of 2026-11-29 00:00, the backend source.

**What the journal can and cannot say (checked, `backend/src/draw_args.cpp` 26-57, `backend/src/direct.cpp`
508-535).** It reads the four argument words of DRAW_INDIRECT and DRAW_INDEX_INDIRECT at the top level of a gfx
job, on the CPU, when the job is submitted and again when it has ended. The MULTI forms are not read (44 of the 50
indirect draws of the stalled job are DRAW_INDIRECT_MULTI). It prints the first 256 flagged draws and then one in
4,096. The second read is made after the job, not when the command processor read the arguments.

**The 484 flagged at completion (checked).** All 484 arose between the summaries at 1,703,117 and 1,803,236
draws, about 176 to 188 s into the run, and none in the 2.7 million draws after. In that window the count of
changed arguments rose by 13,414 against 38,000 to 48,000 in every other window of 100,000 draws, and the flip
rate had just risen from about 15-30 to about 50 a second: one phase of the run, not a spread. It is not at the
scripted keys (those end near 60 s). Their packets and bases are not in the record: no printed line carries a flag
at completion (all 270 printed lines are DRAW_INDIRECT with clean arguments when the job had ended). **Unverified:**
that any of the 484 was drawn or skipped with those values; the area is used again (at submit it holds other
data), so a value read after the job can be the next use's.

**What the host's check does with such a draw (checked, `backend/src/indirect_check.cpp` 196-264).** The command
processor skips the draw when, at the check, the vertex count is over 1,048,576 or the instance count over 64. The
host is not told: no result is read back per draw, and the shared build's "gpu check" lines count dispatches
only. A console has no such limit: the draw runs with what the memory holds.

**The stalled job: the title's own order in front of the stuck draw (checked, packet names and places).**
No packet of the job's gfx buffers or of the captured compute buffer names an address of the argument area except
the SET_BASE at 5092, so the arguments are not written by a copy or a write packet there; a program writes them
through a bound buffer (**unverified** which: the dispatch at 4586, the five indirect draws at 4666 to 4834, the
42 dispatches of the first buffer, or a job of a compute queue). In front of the draw the title's stream has:
partial flushes (EVENT_WRITE 7, 16, 44 at 4951-4955), a label set to 0 (WRITE_DATA at 4967), an end-of-pipe write
of 1 to that label (RELEASE_MEM at 4972), a wait on the GPU for that label to be 1 (WAIT_REG_MEM at 4984), two
ACQUIRE_MEM, a compute partial flush (5010), an ACQUIRE_MEM, the state loads, SET_BASE at 5092 and the draw at
5096. The same group stands at 4460-4511. So the title makes its own end-of-pipe wait on the GPU before the draw
reads its arguments. The whole job holds no PFP_SYNC_ME. The record of that stall says the end-of-pipe writes
were done up to 4972: the command processor had passed this wait.

**What the host does with those packets (checked).** `backend/policy/pm4-policy.tsv`: EVENT_WRITE pass (39),
ACQUIRE_MEM pass (44), PFP_SYNC_ME pass (38), WAIT_REG_MEM and WAIT_REG_MEM64 pass (35, 56), COND_EXEC pass (21),
SET_BASE pass (15), RELEASE_MEM rewrite (41: the interrupt select cleared, the write kept). A wait on a label the
same buffer writes stays in the stream for the GPU (`backend/src/policy.cpp` 529-545; the unit collects the
written labels and serves on the CPU only waits on labels the buffer did not write earlier, the test build's unit
10417-10423); register polls and waits on labels nobody in the buffer writes are dropped there. **Unverified:**
whether the unit sets bits to clear in ACQUIRE_MEM (`gcr_clear`, policy.cpp 639-640; 0 in the header).

**The two reads.** The host's check stands directly in front of the draw, behind the title's wait, and ends with
PFP_SYNC_ME: the draw's own read of the arguments comes after the command processor has passed the title's wait.
With the check the draw cannot read earlier than the title's own order allows. Two cases are left
(**unverified**, both): a writer that the buffer's own wait does not cover (a compute queue's job, ordered only
by a cross-queue wait that the host serves); and the MULTI draws, which get no check and no PFP_SYNC_ME, on a
ring whose prefetch was once seen to read indirect arguments ahead of a flush (F91, for dispatches). In the
stalled job every MULTI draw lies behind the point where the command processor stood (none between 4380 and
5230, the last at 7482), so the second case is not that stall.

## The stalled job ran after the host gave up its cross-queue wait (2026-11-30)

Sources: the fault record of 2026-11-29 00:00 (its journal tail), that run's direct log, both dumps, and a count
over every direct log of November on the box (1,550).

**The labels (checked, packet places and addresses).** The compute buffers' labels form one table, 0x400 apart.
A compute buffer waits at its head for its "c8" label to be 0 (the captured one: dword 58, 0x12004b53c8) and
writes 0 to its "38" label with its last end-of-pipe write (dword 880, 0x12004b5438). The gfx buffer waits for a
"38" label of that table to be 0 (dword 1285 of the dump, the title's 1005, on 0x12004b4438): it waits for a
compute buffer to end. Earlier in the run the host's own lines name the writer of that label as a job on compute
ring 1. No packet of the gfx job names an address of that table except this wait, so the gfx job is not the
writer of 0x12004b53c8. **Unverified:** who writes 0 to a "c8" label (the host's registry showed no writer in
flight at each of those waits, and they were met 5 to 10 ms later); whether 0x12004b4438 belongs to the compute
buffer that fills the stuck draw's argument area.

**What the host did with the gfx job's wait (checked, the journal tail's lines just before the job).** After
"425486 chains submitted": the wait at 1005 found no pending writer; the label still held its busy value; the
CPU poll was GIVEN UP after 20.6 ms; the buffer went to the GPU without the wait; one DRAW_INDIRECT_MULTI behind
the wait (the title's 1385) was dropped. The next submit line is job 425487, the one that timed out. It is the
only give-up of that run ("the waits then: 1613 kept for the GPU, 27 served on the CPU, 1 given up"). The probe's
"met, dropped" for that wait is the label two seconds later: the writer did end in between. So this gfx job ran
before the compute buffer it was ordered behind had ended. A console waits there for as long as it takes and
drops no draw.

**Is the give-up the trigger? The counts say no (checked).** Of 1,550 direct logs, 642 hold a give-up, 87 a
timeout, 23 both: timeouts come with a give-up less often (26 %) than runs in general (41 %). Recent clean runs
hold one give-up each (2026-11-29 02:10: the same busy value, 21.2 ms, an indirect draw dropped, the run went on
to its end). So the give-up is a standing difference from a console that most runs survive; that it caused this
stall is **unverified**, and the other stalls of the class have no log to compare.

## The journal extended (v14) and the descriptor walk as a plan (2026-11-30)

**v14** (`census/mkda448.py`, tag da448; `census/dechain448v14.sh`): the indirect draw argument journal of
experiment 0381, extended in the backend's direct.cpp only (the journal's other files are not among those the
private build takes from the kit). CPU reads only; no packet is added or changed. With the journal word at 2:
the MULTI forms are read (up to 8 argument sets a packet); every draw flagged after its job is printed (the first
50,000, then one in 4,096) with the time, the job's sequence number, packet, base, address and for a MULTI packet
the set; each summary gets a second line with the MULTI packets and sets read and the draws over the check's
limits at submit and after the job, single and MULTI apart. With the word at 1 the journal is as before. A run of
the chain gets the word only with `DE448_DRAW_JOURNAL=1`. Checked on the laptop: the new reading and line code
compiled alone against the real journal source and gave the expected records on a made-up buffer (a MULTI packet
of 3 sets, one of 20 sets cut to 8 with the default stride, an unbased one); the patcher applies to the box's
form of direct.cpp (`f88d1c2b` -> `73e7008f`) and to this branch's, and refuses a second run; the chain's
stand-in run goes to its end with and without the word. Not checked: a compile of direct.cpp as a whole (it
needs the box's headers), any run.

**Which program writes an argument area: a plan, not built.** Size: about 250 to 350 lines in the unit, normal
build only, one switch, and a summariser of about 100 lines. For one frame in N (the walk is too dear for every
frame): collect the argument ranges of the frame's indirect draws (base + offset, 16 or 20 bytes a set); at every
dispatch and draw of every queue's buffers read the program's user-data registers from the tracked state, follow
the pointers that lie in mapped memory to the resource tables, and test each buffer descriptor's range against
the argument ranges; print per hit the queue, the buffer's place, the packet's place and whether the buffer's
own wait or a cross-queue wait orders it before the draw. The timeout probe already reads user-data buffer bases
for the dispatches of a stuck job, so the descriptor reading is not new code. Limits: it finds a writer only
through a buffer descriptor reachable from user data; a write through an image, or by a program whose tables are
not readable at the walk, is missed, and a descriptor that covers the range does not prove a write.

## The give-up against the timeouts, by time (2026-11-30)

One pass over every direct log of November on the box (1,551). The sentence above that the counts lean against the
give-up as a trigger compared whole runs and is withdrawn; by time the picture is this (**checked**):

- 23 logs hold both a give-up and a timeout; in one the give-ups come only after the timeout. Of the other 22, in
  11 the last give-up is in the last frame before the timeout (no frame line between them), in 4 it is 1.2 to
  1.6 s before (two of those are a start failure of another kind), in 7 it is 3.9 to 80 s before. Those runs hold
  1 to 30 give-ups in 44 to 532 s, so a give-up in the last frame by chance is well under one run in a hundred.
- In 3 of the 23 the timed-out job's own probe lists a wait on the given-up label, dropped (2026-11-14 03:16,
  2026-11-17 16:14, 2026-11-28 23:53), each at the same place of the dump. For the other 8 of the 11 it is
  **unverified** whether the given-up buffer is part of the timed-out job.
- 619 logs hold give-ups and no timeout: 18,821 give-ups, given up after 12.1 ms at least, 16.4 ms in the middle.

So a give-up alone almost never stalls, and half of the stalls of runs that have give-ups follow one at once.
**Unverified** which way it goes: the run-ahead is the cause when the buffer really reads what was not yet
written, or one slow moment of the GPU makes both the late writer and the stall.

## The give-up's history in the register (checked, 2026-11-30)

It is a known and open bug, "the F262 give-up": the list of open items names "given-up game-thread waits and the
indirect draw dropped after them ... A bug, not a fix, still open".

- The bound: 8 ms since run 124, set for true single-ring cycles; a switch until exp 0419 made it a constant
  (the unit's comment at the limit). With the way-2 phases in front of it the logs show about 16 to 21 ms.
- The drop of indirect draws behind a given-up wait is exp 0054's: such draws "read arguments and data the other
  queue has not produced yet; with them the GPU hung" at a scene change, three runs, one machine-down. The guard
  marks only the buffer whose wait was given up (the mark is reset at each buffer). In the stalled job of
  2026-11-28 the probe shows it: the two MULTI draws of the given-up buffer dropped, every indirect draw of the
  next buffer of the same queue, the stuck draw among them, "ran".
- Who releases the label (F263, F279, F282, F283): the GPU, by a compute buffer near its end; the CPU only arms
  it. At a give-up nothing of ours is in flight: the wait is for work not yet submitted.
- Why it is not yet submitted (F284): the host runs the wait on the CPU inside the title's submit call, which
  holds the thread that would ring the writer's doorbell (7 of 13 give-ups), or the ring consumer is held the same
  way in a compute buffer's own CPU wait (5 of 13). "Waiting longer cannot release such a wait; the fix is to stop
  holding the submitting thread."
- A longer bound (F264, F270, F271, F285): at 100 ms 16 of 17 and then 0 of 13 give-ups; at 400 ms none; no
  measurable frame-time cost in five runs, more long frames in one. Never made the default.
- F866: the hang of 2026-11-20 was this give-up (a wait at the same place, 20.9 ms, "no pending write").
  Two fixes refuted, one hang in one run each: keep the wait for the GPU (k438): the graphics ring hung at the
  kept wait while its writer, already in the kernel, did not run until the graphics job was reset (a dependency
  inside the kernel driver, its cause a TODO); hold the tail on the way-2 path (k438b): host-made cycles of 12 s,
  because the hold as built took a buffer whose release comes before its wait into the held part. "The correct
  hold (ADR 0013 point 4: submit up to the first unmet wait) is not built."
- F867: the source fix that was deployed (r438): the label writes of compute buffers a ring slice takes are
  registered before the kernel call, and a wait on such a label is kept in ring order: 0 give-ups in its runs.
- F887: what r438 does not cover: a writer in a compute buffer that the ring thread holds at its own unmet wait
  is in no table, so the graphics wait finds no writer and is given up. Registering held buffers early (HELD_EARLY)
  moved the cycle into the host and is not a fix. The claim that this give-up breaks the title's order was
  withdrawn there for lack of a tie to a hang.
- Exp 0443 / 0444: every wait decided by the GPU needs one hardware queue per guest queue; on the stock module at
  most two can be pinned. The pin modules are built and not loaded; exp 0444's test program is prepared, not run.

For 2026-11-28 (**checked** in the fault record): "no pending write" at the split; among the last 256 compute
wait decisions (the last quarter second) no buffer waits on the label one would expect of the writer's buffer
(0x12004b43c8, by the pattern of the captured buffer); the label was 0 two seconds later. That fits F284 (the
writer was submitted only after the thread was let go). **Unverified:** that the buffer of 0x12004b43c8 is the
writer.

## Plan: the graphics queue waits as long as the title's order needs (not built)

Target: a graphics buffer with an unmet cross-queue wait does not reach the GPU before the wait is met, nothing
of that queue overtakes it, nothing is dropped, and the title's thread is not held (on a console the submit call
returns and the queue waits).

1. **The wait kept in the stream for the GPU.** This is k438, refuted on the stock module (F866). It may be run
   again only with the named change that removes its reason for failure: one hardware queue per guest queue
   (the pin module of exp 0443), so that a polling graphics job cannot keep the writer's job from running. Needs
   the pinned module; its first step is exp 0444's prepared test program, which needs no title. Not possible on
   the stock module.
2. **The queue held by the host, the thread let go** (stock module). At an unmet cross-queue wait the head up to
   the wait goes to the GPU, the rest of the buffer and every later buffer of that guest queue are kept in order
   by the host, and the submit call returns; a ring-side thread sends them on when the label is met. This is ADR
   0013's point 4, never built in this form; k438b's failure has a known cause (it held a buffer whose release
   comes before its wait) and the rule "nothing in front of the first unmet wait is held" removes it. What it must
   get right: the buffer's memory may be reused by the title after the submit returned (the title keeps a
   submitted buffer until its job is done, F121; the labels at its end are then written late, which is the
   intended effect); flips of the held queue wait with it; the compute queue's hold (the ring thread's own) and
   this one must not wait on each other without a record. A stuck hold becomes a record after a bound in seconds
   and the run ends as a fault, not as a silent run-ahead.
3. **Until 2 exists: the guard made whole, and the bound longer** (stock module, small). (a) The indirect-draw
   guard of exp 0054 marks every later buffer of the same queue until the given-up label is met, not only the
   given-up buffer: today the next buffer's draws run unguarded, as on 2026-11-28. (b) The bound as a run word
   again (100 to 400 ms served every wait in the old runs). Both are recoveries, not the fix; they are named
   because the stalled job would have been covered by either, and they cost a few lines.

Order proposed: 3 and 2 behind their own switches in one test build, then the test; 1 with the pin module when a
boot trial is possible. First, before any code: a count in the runs already queued of how many graphics buffers
follow a given-up one in the same queue before the label is met, and what they hold (the waits census names every
give-up with its time).

## A defect of the census chain: the second title stands still from about 100 s (2026-11-30)

**Checked** (the control step of v13 and every earlier census file of the second title on the box): the
start-declarations census (`BC5_0448_DECL=1`, set by the chain in every run) writes a summary 100 s after the first
sync; the summary walks every mapping inside a sync of the direct pool. On the first title it ends. On the second
title the line "summary 1 begins" is the last line of every census file of it, with no "ends"; the play log's
last frame-rate line is at 101.9 s where a run of the shared build has them to 479.6 s; the runner reports "too
few frames" and frame counts per 10 s that stop at 90 s. The run then ends at 480 s by the runner's signal with
exit 0 and no GPU line, so it looked clean.

What it means for the record above and in DEAD-CODE-BAKE.md:

- Every census number of the second title is of the first 100 s (120 s in the oldest form) of a run: the menu, the keys and the
  start of the load. None is of gameplay. That includes census v8's "queue registers left = 0", on which the
  queue-start-state candidate was withdrawn: for gameplay that withdrawal is **unverified** again. It includes the
  host-label, uconfig-form and base-type lines of v13's control step.
- A fix arm run with this chain on the second title exercised its switch for those 100 s only.
- The first title's runs are whole.

A second defect, since v10 (**checked**): the chain's lines "gpu check" and "context control" read the capture
named in `last-play-capture`, which only the first title's launcher writes; for the second title they printed
another run's log. And "context control" counted journal lines that the quiet journal does not write, so it could
show nothing for any title.

**v14b** (`census/dechain448v14b.sh`, `census/mkcc448.py`): the start-declarations census is off in the runs
unless `DE448_DECL=1`; the capture is the run's own (the newest whose direct log is newer than the run stamp); a
line per run names that capture and the last frame-rate line, so a run that stands still shows; "gpu check"
prints the last "dispatches checked by the CP" line of that capture; "context control" prints the last line of a
count in the backend's direct.cpp (jobs, CONTEXT_CONTROL packets in the filtered top-level stream, rewritten to
the forced value, sent on with another value), which runs when `BC5_0439_PASS_CONTEXT_CONTROL` is in the run at
all, so no new word enters the builds.

## The base types in the control step (the first 100 s; 2026-11-30)

**Checked** (the census line): all 104,051 indirect dispatches carry a graphics-type header and the last
SET_BASE 1 before each is compute-type (41,546 in the same buffer, 62,505 in an earlier one); all 308,668
indirect draws are graphics-type behind a graphics-type base (36 of them from an earlier buffer). So the base a
packet uses follows the packet's kind, not its header's type bit, as F91 and F417 say; the census's word "mixed"
is the dispatches' normal form. No draw without its own base stood in a buffer entered behind a compute-type
base (0 of 36), so the prefix writing that value into the graphics-type base hurt no draw in these 100 s.

**Checked** (Mesa main f55756e65f30, `src/amd/vulkan/radv_cmd_buffer.c` 12461-12469, 15722-15736): RADV writes a
compute-type SET_BASE 1 on the gfx queue in front of every indirect compute dispatch. So a foreign job between
two of the title's buffers can change the compute-type base that 62,505 dispatches carried over; the prefix never
writes that base, and the host's check leaves those dispatches unchecked ("without a base"). **Unverified:** that
any other process on the box does an indirect dispatch during a play; the same for the GL driver.

## Which records rest on the frozen runs (2026-11-30)

The frozen runs are not "since v7": **checked** against every second-title run's play log on the box (the last
frame-rate line against the last audio line), they are the run of 2026-11-29 02:51 (census v4 and v4b; the summary's
older form fired at 120 s), the runs of v5d and v6, the twelve of v7, the two of v8 and the two of v13: eighteen
runs, every second-title run of a build with the start-declarations census on. The cut-state census runs, every lean
run, every run of a shared build and the first title's census runs presented to their end.

| Record | Worth now |
|---|---|
| v4 / v4b: the second title's start-declarations table | Whole as a table, but of the first 120 s |
| v5c / v5d: the title arms the gate labels from its CPU, the GPU releases them | The first 100 s; the same is on record from whole runs (F282, F283) |
| v6: every gate label's writes are executed and registered, none unknown to the host | The first 100 s only; for gameplay to be redone |
| v7: the gate latch rule dropped on the F0 / F1 lines (43 passes, 0 late waits) | The first 100 s only; the rule was never tried in gameplay |
| v7's twelve runs, v8's two, v5d, v6, v4 counted as clean second-title runs | Nothing: a run that presents for 100 s cannot stall where the stalls came (146 to 432 s) |
| v8: the second title's queue registers "left at a first dispatch 0", and the lead dropped on it | The first 100 s only (one guest queue dispatched); the lead is unverified again for gameplay. The first title's row stands |
| The gate-opener note's hold times (214 to 898 ms) | The load only |
| v13: host labels ahead = 0, the base types, the uconfig form on the second title | The first 100 s only |

Not touched: what was measured on lean or shared builds (the arms, the compile cycles, the stage-4 replays, the cut
smokes), the reads of the sampler's records, the fault records and captures, the journal run of 17:55, and the count
over the direct logs (the eighteen frozen runs are among its logs without a timeout and should not be).

The mistake: a run's exit code and an empty kernel log were read as the run's result, and whether the title was
still drawing was never looked at, although the runner printed "too few frames" each time. It is "0 in N read as
proof" again. The chain now prints per run how far the title presented and fails the step when it stopped more
than 30 s before the run's end.

## F887's withdrawn claim, reopened (2026-11-30)

F887 withdrew the claim that a give-up of the game thread's wait breaks the title's order, for lack of a tie to a
hang. Two things now stand against the withdrawal, marked as found: **checked**, in the stalled job of 2026-11-28
23:53 the give-up is on the job itself, the buffer ran before the compute buffer it was ordered behind had ended,
and the indirect draws of the next buffer of the same queue ran unguarded (exp 0054's guard marks only the buffer
whose wait was given up); **checked**, in 11 of 22 logs with both, the give-up is in the last frame before the
timeout. **Unverified:** that the run-ahead caused any of those stalls. The guard's gap is recorded as a fact; it is
not to be widened (it would drop more of the title's draws).

## The first whole census run of the second title (v13, the declarations census off; 2026-11-30 18:32)

480 s, presenting to the end, no GPU line, no give-up. Read on the box from the run's own files and its own
capture (`play-20261130-1832`, which does hold a direct log).

**Host label writes "ahead" (checked as numbers; the reading is unverified).** 340 of 38,660 host label writes
found a pending write of the same label in the table. They are not spread: the 201 written lines fall into ten
bursts of 1 to 60 lines within about 2 ms each, all on one thread, all the soft CP's RELEASE_MEM (a packet the GPU
did not run, executed by the host), at 35, 35, 41, 48, 130, 135 and 139 s of the run, with about 140 more unwritten
ones later (282 at 151 s, 337 at 301 s, 340 at the end). In a burst every line names the same graphics job as the
last pending writer of its label (ring -1 is the graphics ring; the sequence number is that job's, so the same
number in every line of a burst is one job, not a stale row), with up to 120 pending writes of one label, and for
the end labels the value the host writes equals that job's own pending value (47 of 201 lines). Eight labels,
among them two of the five end labels of the job that stalled on 2026-11-29. The frozen control run had none
because it ended before the first burst.
What it looks like: the soft CP replays in full the buffers of a job that is still in flight, so the title reads
its end labels as written before the GPU has run the job. That is the "told too early" case, about ten times a
run, mostly in the menu and the load. **Unverified:** which buffers, and why their packets were not marked as run
(the post rule of bake 0448a is on in this build; no "replayed in full after a failed submission" line; nothing
special in the direct log at those times). The census line does not name the replayed buffer; that is the next
thing it must print.

**The writers census, whole run (checked).** 1,115,995 packets of 133 kinds on six pages; 29 waited addresses.
Every `..c8` gate label is written by a RELEASE_MEM of a graphics buffer, every `..38` label by a RELEASE_MEM of a
compute buffer on a compute ring, all executed and registered. Not registered: timestamp writes (380,000,
executed) and the title's RELEASE_MEM on the two flip labels (13,870, not executed: host memory). So in gameplay
too no write of a gate label is unknown to the host. Limits: the packet lines written one by one stop at 200,000
(88 s), so the time order of waits and releases ("a wait that came a cycle late": 0) is of the first 88 s; the
tables, the gate's holds and the latch lines are of the whole run. No give-up happened in this run, so "no pending
write" at a give-up is not answered by it.

**The compute gate, whole run (checked).** 6,591 holds, median 2.3 ms, longest 145.9 ms; ended by the label
satisfied 3,773 times, by a writer in flight 2,820. Latch lines 151: in all of them the label read what the
release had written and the gate held for a writer not yet registered; the label "written again" before the gate
looked: 0. So the case the candidate latch rule was made for did not occur once in a whole run; the rule stays
dropped, now on a run with gameplay. The same number bears on the hold design: a label armed again before the
host looks was not seen at the compute gate.

**The queue registers, whole run (checked):** 56 guest queues, 40 registers written, left at a first dispatch 0.
The second title's row of census v8 holds for a whole run.

**The base types in gameplay (checked):** 881,232 drawing buffers, 92,282 entered behind a compute-type base;
no indirect draw without its own base in such a buffer (0 of 694); 127,095 indirect dispatches rely on a
compute-type base of an earlier buffer.

**The check's own line for this run:** 13,874,254 dispatches checked, 27,155 without a base, none behind their
buffer's own SET_BASE to 0.

## Which census can stop a title (read of every periodic part, 2026-11-30)

Only the declarations census walks the mappings inside a sync of the pool. The others, read in their patchers:
the waits census and the host-label census take a mutex and look at their own or the pending-write table per
event; the write watch makes a label's page read-only and traps the CPU's stores to it; the writers census writes
a table of its own kinds every 60 s; the gate census writes the watch's stores every 5 s and keeps at most 64
holds; the queue-register census reads one tracker under its mutex at a part; the uconfig, base-type and
flip-wait lines count. All of these but the last were on in the run above and it presented for 480 s. Not yet in a
whole run: the latch rule's word (it changes the gate), the extended argument journal, the CONTEXT_CONTROL count.

## The two-base prefix: the register line, and who of ours writes a compute-type base (2026-11-30)

**Checked, nothing closed tried it:** no record has the prefix write the last compute-type SET_BASE 1 back with
its own header. The nearest: F91 (a dispatch base written WITHOUT the compute type hung run 64; with it runs 80
and 83 were clean), and exp 0345, whose second build "carried both registers across jobs". Exp 0345 differs in
three things: it put a SET_BASE in front of dispatches inside buffers, it let the host's check poll the
arguments through that base, and it used a window address where the title's value was 0. A prefix replay writes
only the title's own last value and adds no read. **Unverified** whether those three are what took the box down:
F417 says which read faulted was not decoded.
**Checked, ours:** the rebuild of a compute-form indirect dispatch for the graphics ring writes a compute-type
SET_BASE 1 in front of each such dispatch (the test unit 16329-16360), only for a compute buffer that runs on the
graphics ring; with way 2 the periodic line says none is kept there. The check's argument copy writes a
graphics-type SET_BASE around a dispatch and is off by default (`backend/src/indirect_check.cpp` 170, 277-305).
**Unverified:** the presenter and any other helper of ours that submits through the Vulkan driver (the driver
writes a compute-type base in front of an indirect compute dispatch on the graphics queue).
One thing does not fit and is left open: the argument copy of exp 0380 sets and restores the base with a
graphics-type packet for a dispatch, while the title sets a dispatch's base with a compute-type one. Either the
command processor keeps one base 1 whatever the header says, or that copy never fed the dispatch it was written
for. No record decides it.

## The night's census lines read (runs of 2026-11-30 19:14 to 20:49; read on the laptop 2026-12-01)

Source: text outputs of six whole 480 s runs of the second title on the census build (normal `ea0c31da` and the
v16 build), copied by the top session; every run ended with exit 0, presented to its end, no GPU line, no new
fault record. All counts below are **checked** from those lines by this session; what a count means beyond the
line is marked. The frames per 10 s are not in the copies (the chain's frame line is cut after its first
clause), so nothing is said here about frame rate between the runs.

### Hold compare (hq448): no give-up in either run

| | bound 8 ms | bound 100 ms |
|---|---|---|
| unmet cross-queue waits of the game thread | 83,320 (about 183 a second) | 101,803 (about 213 a second) |
| the thread kept the wait for the GPU | 82,043 | 100,107 |
| the thread was served while it looked | 1,276 | 1,696 |
| GIVEN UP | **0** | **0** |
| holder test first met by: a writer pending | 81,483 | 100,291 |
| ... a release ended | 1,268 | 1,265 |
| ... the label read met | 568 | 247 |
| ... none in 2 s | 0 | 0 |
| the label read unmet again after its release ended | 0 | 0 |

From the written wait lines (every 64th and the special ones; 1,697 and 1,984 lines): the thread keeps the wait
after a median of 0.07 and 0.05 ms (99th percentile 3.5 and 3.1 ms); the label read is met after a median of 2.2
and 1.9 ms (99th percentile 6.7 and 5.4 ms; over 8 ms in 2 and 5 lines, over 33 ms in none). The longest look
before the wait was kept: 9.1 ms under the 8 ms bound, 27.6 ms under the 100 ms bound; that second one had no
writer registered at all and its release ended at 27.8 ms. Waits with no registered writer: 26 and 32 of the
written lines (about 1.5 %); all were kept or served.

What it says and does not say:

- The question "does a 100 ms bound remove the give-ups" has no answer from these runs: **there was no give-up to
  remove**, under either bound, in 185,123 unmet waits. A give-up is a rare event of the scenes that stall, not
  of this scripted route. The compare form on this route cannot test the holding rule against the give-up.
- The one 27.6 ms case has the shape of the stalled job of 11-28/29 (no writer registered, the release late):
  under an 8 ms bound it is the candidate for a give-up. One written line; how many unwritten ones is unknown.
- Holder test a is not contradicted: in no wait was the label read unmet again after the job of its registered
  write had ended. Test b carries 98 % of the waits: a writer is pending, the wait is left to the GPU, which is
  what the thread does today within 0.1 ms.
- For the design: a real hold changes nothing for 98 % of the waits (they are kept already) and decides only the
  few without a writer. Its cost on this route would be small; its benefit cannot be shown on this route. The
  build of step 3 needs a run that reaches a give-up: the scenes of the frozen-run list, or the maintainer at
  play, not this route.

### Flip label events (fl448): the arm lands after the flip was cleared

| | run 1 | run 2 (the title CONTEXT_CONTROL passed) |
|---|---|---|
| the waiter found a flip label set and cleared it | 7,714 | 7,509 |
| the two events before it "D A" | 7,657 | 7,450 |
| "A D" | 50 | 51 |
| "F A" | 7 | 8 |

Events (checked in the unit): F is the flip call accepted; D is the flip thread of the host, after the flip was
presented, writing 0 to the label; A is the soft CP executing the non-zero write of the label that the title put
in its buffer. In the frames before a clear the order is F, A 3.4 ms later, D 10 ms after F (173 and 171
frames). In the cleared frame D comes at the same 10 ms after F, and A comes after it, a median of 20 and 23 ms
later; the waiter then finds the label set a median of 17 and 18 ms after A, with no flip outstanding in every
written line.

So one order explains 99.2 % of the clears: **the host clears the label without ordering that clear behind the
write the title made of it.** The flip is presented and its label cleared about 10 ms after the call whatever
the state of the buffer that arms it; when the soft CP reaches the arm late, it sets a label whose flip is
already over, and nothing will clear it but the waiter. "A D" (1 in 150) is the same order with the two events
written within microseconds of each other (the written cases show A and D at the same time). "F A" (7 and 8 in
a run) is the only wrong clear: the flip was accepted and not yet presented when the waiter cleared the label.

Which fix: the clear by the waiter repairs an order the host itself broke, and the flip-wait switch of v12 could
gate nothing because the flip was no longer outstanding. The clear at D has to stand where it stands on a
console: behind the buffers the title submitted before the flip call. A flip remembers the last buffer submitted
on its queue when it was called, and its label is cleared (and, to be decided by a read, the flip presented)
only after the soft CP has executed through that buffer. No bound, no heuristic; the clear by the waiter then
stays only as a counted diagnostic and should fall to the "F A" handful, which the same order removes if the
flip wait is real. **Unverified**: whether the buffer that carries the arm was submitted by the title before the
flip call (the lines give the time of the soft CP, not of the submit; a console could not work otherwise, since
a late arm would hang the title there too); and whether the present itself runs ahead of the GPU work of that
buffer, which would be a picture question and not only a label one. Both are reads of the unit and the video-out
code, no box.

### Host label writes "ahead" (hl448): what the bursts are, and what the lines cannot tell

Five runs, 98 to 200 written lines each, all at the RELEASE_MEM of the soft CP. Two kinds:

- kind "dcb" (94 to 147 lines a run): one thread; buffers of 140, 186, 199 dwords and one of 688 to 1,941; every
  line of a burst carries the same count of GPU marks (341 to 415); the last pending write of the label is on the
  GFX ring; the host value equals the value of that pending write in 20 to 30 % of the lines. The posting mark,
  new in v16: **every one was posted through a chain post with the chain empty, its owner not inside a submit, no
  submit of the slot in flight, and the submission not failed.**
- kind "?" (4 to 84 lines): another thread; no buffer (0 dwords) with 6 to 39 marks, not through a chain post;
  the last pending write on a compute ring (ring 1, or an early entry of ring 0); equal values in about 64 %.

The bursts: 6 to 23 a run, the largest of 40 to 58 lines inside 7 to 8 ms, the same few labels in the same
order each time (the two end labels among them). A burst is one replay pass that carries about 400 GPU marks:
the soft buffers of one large chained job, replayed together.

What the posting mark rules out: a post from inside a submit, a post while a submit of the slot is in flight, a
replay after a failed submission. What the lines cannot tell is whether the write is ahead at all: the census
calls a host write "ahead" when any registered GPU write of the same label is pending, and that is also true
when the pending write belongs to a LATER job than the one the replayed buffer waited for. Only the last pending
write is printed, and the values are tokens, not counters, so earlier and later cannot be told apart. To settle
it the line needs the sequence number of the job the replayed buffer waited for beside the lowest pending
sequence of the label: ahead only if a pending write is not later than that job. A small census change, for the
next census build; not built.
