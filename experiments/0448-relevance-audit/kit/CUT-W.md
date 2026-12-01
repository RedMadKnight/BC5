# 0448 cut W: the fixed bounds (2026-11-29; inputs, not built)

**The rule:** a bound that waits a fixed time and then goes on hides a bug. Where the condition it guarded against
really happens, the run ends with the fault record, and the record names the condition.

## A finding first: one of these bounds fired, and what followed

The stock census counted all five as never firing on three titles. That was true of every clean run. In the second
title's hang of 2026-11-29 (`../E-RESULTS.md`, the correction) the journal holds one line the first reading missed:

- **426.6 s:** a dcb's wait at dword 1005 on label `0x12004b4438` (non-zero, "no pending write") was GIVEN UP after
  20.6 ms; the indirect draw after it was dropped, and the run went on. It is the only give-up in the journal (18
  summary lines, 17 with 0).
- **430.3 s:** dcb #425487 was submitted and never completed; **432.3 s:** its fence timed out, the fault record, the
  ring timeout, the reboot.

So the first sign of that hang was a bound that continued silently, 4 s before the ring hung and on the same label
page. With tag g the run ends at 426.6 s with a record naming that wait and the state of that moment. It does not
show that the give-up caused the hang: both may be symptoms of a label that stopped being written.

## Each bound: what it waits for, and what is right

| Bound | What the wait is for | Is "unbounded" right? | The cut |
|---|---|---|---|
| The -EFAULT resync and retry (a submission refused because a buffer of its list lost its pages) | Nothing: it is a recovery | Not a wait | **Tag e:** gone. -EFAULT ends the run with the record. No constant was involved |
| The 10-s "proceeding" of a deferred queue (its buffer waits on another queue's label) | Work of another queue that may never come | No. Nothing is submitted while it waits, so no fence timeout watches it; without a time a stuck queue is a silent stall | **Tag q:** at 10 s the run ends with the record (queue, label, value) instead of submitting the buffer anyway. The 10 s stays as the detector |
| The game thread's give-up (8 ms for a dcb, the acb's own limit, 2 s elsewhere) | A writer that is later work of another thread, or of this buffer itself | No, for the same reason: the writer may not exist, and the host has no proof of a deadlock | **Tag g:** at the limit the run ends with the record (buffer, wait, label, value, "no writer came") instead of going on without the wait. The limit stays as the detector |
| The cycle test (40 polls of 50 us; "cycle broken ... not waited for") | It is a logical test: the queue that would write the label waits on a label this buffer writes | Not a wait: a detected cycle cannot be waited out | **Tag g:** the same place: the run ends with the record saying "a cycle". The 40 x 50 us is how long the test looks for evidence before the ordinary wait starts; it is not a bound on anything |
| The two 8 ms polls of the two-ring path (before and after the head split) | The writer arriving on a ring | Not cut | Their expiry only chooses the next path, the head split, which a run takes thousands of times (about 2,000 between two summary lines of the second title). Where that path then fails is the give-up above |

**What the cut therefore does not do, and why:** the times of the second and third rows stay. The order was "no new
constants, and the constant goes"; no constant is added, but these two cannot go today. Each wait is for work of
another thread or queue that may not exist yet; nothing on the GPU side guarantees it ends, so "unbounded" would turn
a host bug into a silent stall, which is worse than the record. A time is the only detector the host has there. What
would let the constants go: a deadlock test in place of the clock, namely "no thread that could submit the writer is
running" (every game thread and queue is itself blocked in a wait). That needs the blocked state of every submitter
in one place; it is a design step, not a cut, and is proposed as the cut after.

**The risk the cut takes on purpose:** a legitimate wait that outlasts its limit under load now ends the run. The
counts say that does not happen in clean runs (0 give-ups in the census of three titles and in every summary line of
tonight's journals but one); the one time it happened the run hung 4 s later.

## The bounds that do fire: what removes the need (the plan for the cut after)

| Bound | How often | What it is | What removes it |
|---|---|---|---|
| The soft-CP replay's wait to its 8 ms (then "continuing") | Third title: 310 and 237 per 180 s (Performance, Ray Tracing); second: 1 in 480 s | A replay waits on the CPU for a label, although the GPU ran the buffer and waited itself | The replay must not wait for what the GPU ran. Tonight's census says where the uncovered replays come from: they are posted while a submit of their chain is in flight, so they run without their marks and repeat the buffer's waits on the CPU (`../census/RESULTS.md`). With the post left to the submit's tail (the candidate behind `BC5_0448_POST_AFTER_FLIGHT` in the census's second form) the replay has its marks and skips the wait. The third title's counts must then be read again: the census's first form shows its uncovered replays at 3 and 1 per 10 s, far fewer than its timeouts, so part of its replay waits are in replays WITH marks, on packets the marks do not cover (the chained pieces). That part needs the marks to cover chained pieces, which is exp 0439's line of work |
| The flip label "still set at the wait: cleared" after 100 ms | Second title: 7,896 lines in 480 s | The host clears a flip's label itself when the title waits on it and the flip has not completed | The flip must complete at its marker: the label is cleared by the flip's own completion (the end-of-pipe event of the flip's buffer), not by a timer. That is the display path exp 0443 is rebuilding (`../FLIP-HOOK-NOTES.md`): once the flip is a job on the GFX ring whose completion writes the label, the 100 ms clear has nothing to do and becomes a bound of this cut's kind (end with the record if it ever fires) |

## Checked off the box

- `mk0448w.py` applies to cut 1's unit (8 edits, +20 lines; `6c191c41` -> `2dd93665`); the names its messages use
  were read in the unit (the unready-wait record's fields, the ring, the wait's start time, the cycle flag).
- Not compiled. The edits are small and local; the declaration stands ahead of its first use and the definition
  after the record's function.
- No word changes. A smoke in which a bound fires is not clean by its fault record, which is the point.

## Accepted form, and the designed cut after (2026-11-29)

**Constants kept as detectors until the deadlock test exists.** The top session accepted the form of this cut: the
10 s of a deferred queue and the give-up limit stay; what happens at them changes (the run ends with a record naming
the wait).

**What lets the two constants go: a deadlock test in place of the clock.** A wait on a label is hopeless, and only
then, when nothing that could write the label can still happen. The host can know three of the four things that
means, and must learn the fourth:

| What must be false for the wait to be hopeless | Does the host know it today? |
|---|---|
| A job in flight writes the label | Yes: the pending-write table that the wait decisions already read ("writer in flight") |
| An open chain holds a write of the label | Yes: each slot's write set ("in an open chain") |
| A queue has a buffer pending that writes it | Yes: the queue consumer's pending ring and its unready record |
| A thread that submits work is still running and may submit the writer later | **No.** This is the missing piece |

**The piece to build:** one registry of the submitters (every game thread that has a chain slot, the queue consumer,
the flip thread), each with a state it sets itself: running, blocked in a host wait on label L, or blocked in a guest
wait (a semaphore, an event queue, a condition: the kernel layer's wait calls already pass through the host). Then:

- a wait asks the registry instead of the clock: if no job, chain or queue holds a writer **and every submitter is
  blocked**, nothing can change any more: the run ends at once with a record that lists who waits on what. That is a
  proof, so it needs no time, and it fires at the first moment the deadlock exists instead of 8 ms or 10 s later;
- otherwise the wait goes on, unbounded: either a writer exists (the GPU side guarantees it ends, and a hung writer
  is ended by its own fence timeout), or a submitter is still running.

**What that test does not catch, said now:** a submitter that keeps running without ever submitting the writer (a
livelock, or a title that waits for something the host never delivers). With the clock gone that is a silent stall
again, for that case only. So the last step of the designed cut is a count, not a deletion: run with both detectors
in place and the registry's verdict logged beside them, and take the clocks out only when every expiry the clocks
would have caught was also a deadlock by the registry.

**Order of the designed cut:** (1) the registry and its three states, logged only; (2) the deadlock verdict at the
two waits, logged beside the clock's; (3) the verdict ends the run and the clocks become the fallback; (4) the
clocks go, if step 3's runs showed none of them firing first.

**Corrected 2026-11-29:** the registry test above is not a proof (a blocked submitter can be woken by a thread that
never submits, and by host-side events), and it is not what replaces the clocks. See `DEADLOCK-TEST.md`: the wait
moves off the submitting thread into its queue lane, and the clocks leave the behaviour.

## The wait that ended the smoke, and the same one in the stock hang (read 2026-11-29; a plan, no code)

Cut W went into a combined build and failed the second title's lean smoke at 146 s: "dcb 864 dwords: the wait at
223 on `0x12004b5438` ... was not served, kept for the GPU or met after 20.6 ms: no writer came" (fault record
`20261129-031312`). Cut W is out of the swap until this is understood. Read here: that record, and the two stock
hangs' records of 2026-11-28 11:50 and 2026-11-29 00:00 (the second has a journal tail of 22,867 lines).

**What the label is.** In all three records the address lies in the same view of the title, a small GPU read-write
heap of 36 MiB mapped at `0x1200000000`, imported eagerly. The journal shows a table of such labels at one address
range, in two families 0x400 apart: the dcbs wait on addresses ending `..38`, the acbs wait at their start on
addresses ending `..c8`. Every such wait is a 64-bit compare for equal to 0. While not released a label holds a
token: `0x907616589` in the dcbs' family, `0x9076d6d8c` in the acbs' family (the values have the shape of addresses
in the executable's own range; who stores them is not in the records, presumably the title's CPU when it arms the
object).

**Who writes `0x12004b5438`.** A compute buffer. The stock hang's dumped acb of 991 dwords holds, at dword 880, a
RELEASE_MEM that writes the 64-bit value 0 to `0x12004b5438` (and 8 dwords on, a timestamp to `0x12004b54f0`). The
same acb begins with a wait, at dword 58, on `0x12004b53c8` for 0. So the chain is: something releases `..53c8`,
the acb runs and at its end releases `..5438`, the dcb that waits on `..5438` goes on.

**Why no writer was registered within 20.6 ms.** The writer of `..5438` is known only once that acb is submitted,
and the acb's own start depends on `..53c8`. In the stock hang the acb WAS submitted, kept for the GPU with its wait
on `..53c8` unmet and "writer in flight 0", and it hung there until the 2-s limit; the dcb beside it hung on the
other family's label. In the journal's acb-gate lines the `..c8` labels are almost always found released with
"writer in flight 0": nothing BC5 tracks as a GPU write releases them (one line of the tail shows a tracked
writer). **So the `..c8` family is released by something outside the pending-write table. What, is not in the
records.** The two candidates:

| Candidate | What fits | What would show it |
|---|---|---|
| The title's CPU stores the 0 (a gate the CPU opens for a compute job submitted ahead) | "Writer in flight 0" at nearly every gate line; the value changing between two gate lines 0.2 ms apart with no submit between | The thread that stores to the `..c8` label, and what that thread was doing when the dcb's wait began: if it is the waiting thread itself, or a thread waiting on it, this is the host-made deadlock of `DEADLOCK-TEST.md` (on the console the submit call returns and the thread goes on to open the gate) |
| A GPU write BC5 does not register (a write inside a buffer the scan does not follow, or one the soft CP replays on the CPU) | The pending-write table is built by a scan of submitted buffers; chained pieces and replays are its known gaps | A write packet to a `..c8` address in any submitted buffer of the frame |

**What is common to the three events.** All are the same object (`..5438` with `..53c8`, or its neighbour `..4438`),
so one particular compute job of the title. The stock give-up of 00:00 came in a frame with a 163-ms gap between
flips and 28.7 ms of the game thread inside the direct sync, at 11.8 GiB pinned: the order of the title's submits
shifts when a frame is late. The give-up then let the dcb go without its wait (the journal's next line drops an
indirect draw "after a given-up wait"); 4 s later two jobs hung on these labels.

**What a run would need, to settle it** (the second title's usual route reaches it: 146 s in the smoke, 380 and
426 s in the stock hangs):

1. The waits census on (`BC5_0448_WAITS=1`, built: the waiter's thread, and the thread and delay of the first
   writer registered after). It answers "the waiter itself or another thread" for the `..38` family.
2. One addition to it for the `..c8` family: at the acb gate (the place of the journal's gate lines) and at the
   dcb wait's start, the label's value; and a record of the LAST thread that stored to a watched label, taken where
   the host can see a store: the soft CP's own writes are already hooked; a store by the title's CPU needs a write
   watch on the label's page for the time of the wait (the pages are few: one 36-MiB view, a handful of labels).
   That watch is the new piece; about 80 lines with the fault handler's existing page-protection path.
3. The journal not at its minimum, so that the fault record carries its tail.
4. On the box only (the dumped buffers hold the title's commands and do not leave it): a decode of the two
   timed-out buffers of the 00:00 hang with the repository's own decoder, listing every wait and every memory write
   with its address. If any write to a `..c8` address is in them, the second candidate is the answer without a run.

**What follows for the cut.** If the gate is opened by a thread the host is holding in a wait, the fix is the lane
(the submit returns; `DEADLOCK-TEST.md`), and cut W's give-up becomes unreachable instead of fatal. If it is an
unregistered GPU write, the fix is the scan, and the wait is then served by "kept for the GPU" as the others are.
Either way the give-up was covering a real ordering defect of the host: on stock it costs a dropped draw at best and
a hung ring at worst (two hangs in about 35 runs).
