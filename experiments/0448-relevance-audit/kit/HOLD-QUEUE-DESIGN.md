# The graphics queue held by the host: design (exp 0448, 2026-11-30; not built)

Second form, after the top session's read. Lines are of the test unit of census v12 (`bc5LleAgc.cpp`, md5
`61b87b3e`) unless a file is named. **Checked** means the line was read for this note; **unverified** means it
was not.

**Two things a later reader must not "fix" back.** (1) At the gc ioctl "submit done" the submitting thread does
NOT wait for held parts, against ADR 0013's point 7: a console thread does not wait there (RPCSX e8ae148
`rpcsx/iodev/gc.cpp` 279-285), so a wait would be a block that exists only in the host. (2) When a part is
released because its release has executed (test a below), the kept wait is taken OUT of the part. That is a host
edit of the title's stream, counted as its own number in the "[hq448] sum" line. It equals what a console's
processor did at that wait: it passed it when the release executed, and it never looks at the label again; left
in, the GPU would look later and could stand at a label the title has armed for its next use. The one remaining
difference is written with the test.

## What it is for

A graphics buffer with a cross-queue wait that is not met does not reach the GPU before the wait is met; nothing
of that guest queue overtakes it; nothing is dropped; the thread that submitted it is not held. That is what a
console does: the submit call returns and the queue's command processor stands at the wait.

Today (**checked**, `submit_split` 10284 on): the wait is polled on the title's thread for the constant 8 ms of
10486-10492 behind the way-2 phases (10544-10612), then the wait is given up (10721, 10730), dropped from the
stream, and the rest of the buffer goes. The indirect draws of that one buffer are dropped (16092); later
buffers of the queue run unguarded.

## What exists already

ADR 0013 ("hold the tail, not the thread") is this decision. Its first test build (exp 0226) passed its A/B
(F312), was on by default from 2026-10-24 and left with the compute ring (F412, F415; build W of exp 0419).
Way 2 brought the compute rings back without it (exp 0428 README 46). Put back on the way-2 path as it was built
(k438b) it failed: one held chain with all its conditions, into which a later buffer's release went together with
that buffer's own wait (F866).

**Checked**, still in the unit and dormant: the condition (`HoldCond`, 7459-7464), the slot's lists
(`ChainSlot::hold`, `hold_writes`, 7475-7476), `hold_release` (7553-7604), `hold_note_writes` (7529-7549), and
the places that respect a held chain: `chain_submit` (7695), the watchdog (7788, 7802), `chain_end` (7950-7951),
the F10 observe (9579-9585: "a writer under the ADR 0013 hold is left to it") and its bound loop (9663-9665).
Nothing adds a condition; the holder thread is gone.

A chain copies each buffer when it is appended (`chain_append` 7918-7919), so a held buffer's own dwords cannot
be changed by the title afterwards. Its label writes are registered when it is submitted
(`register_label_writes` 9375), which is ADR 0013's point 5.

**Checked, the registry** (`g_plw`, 8018-8027): one entry per label write of a job that is submitted and not
ended (label, value, kernel sequence, ring, a running order number). Entries come at the submit (9410-9417), or
early for a ring slice that is taken and not yet in the kernel (F867; 9865-9872), and leave when the job's fence
has signalled (`forget_label_writes` 9922-9941). A waiter can sleep on `g_plw_cv`, which is signalled at a
registration and when a slice's early entries go (9434, 9919).

## The design

Switch `BC5_DIRECT_HOLD_QUEUE`, read in lean and normal, no title key, off unless set:

| value | what it does |
|---|---|
| unset, empty, `0` | today's path, byte for byte in behaviour |
| `compare` | today's path decides everything; the parts, the conditions and the holder's test run beside it and only count and log (step 2) |
| `record:<s>` | the hold is real; a part unmet after `<s>` seconds: a fault record, and the game ends as at a GPU fault (the test form, with the stall record armed) |
| `go:<s>` | the hold is real; a part unmet after `<s>` seconds: the same record, then the old give-up path is taken for that one wait (dropped from the stream, the part goes), counted |

Neither real form may reach a shortcut or a default without the maintainer's word: `record` ends a play at its
bound (his rule of 2026-11-11 against a hard stop), `go` keeps the run-ahead it is meant to remove. Which form
each step uses is in the work order.

1. **Parts, in order.** A slot gets a queue of sealed parts in front of its open chain. A part is a chain (its
   copied dwords, segments and kept waits), the one condition at its head, the order number of the registry at
   the moment it was sealed, and the list of label addresses its packets write. The open chain is the last part
   being filled.
2. **At an unmet cross-queue wait of a game thread's graphics buffer** (the place of 10544-10735, after the
   existing tests "written earlier in this buffer", "writer on a ring", "satisfied" have failed, and instead of
   the polls of 10560-10700): the head up to the wait is appended to the open chain; the open chain is sealed as
   a part; a new open chain begins with the wait kept for the GPU as its first packet and a condition on it. The
   thread goes on walking the buffer and returns from the submit call. If nothing is held and the head has no
   condition, the head part goes to the GPU at once, as `chain_flush(1)` does today.
3. **A later wait while something is held**: if its label is written by a held part or by the open chain
   earlier, it is kept for the GPU without a condition (ring order on one ring, as `hold_note_writes` gives it
   today); otherwise it is a new boundary as in 2. This is ADR 0013's point 4, and what k438b lacked.
4. **The holder** (a thread, `bc5-hold`) looks at the front part only and releases it by the test below. It
   submits through `chain_submit`'s path (the same lock order: `flush_mu`, then the device), and only after that
   submit has returned does it look at the next part.
5. **Nothing else submits a held slot out of order.** The watchdog, `chain_end` and the F10 paths already skip a
   slot with conditions; they skip one with parts. A call that must flush (ring or class change 6925, size,
   COND_EXEC past the end 7929) seals a part instead of submitting.
6. **The bound** per the switch's value. No label is ever written by the host.
7. **Back-pressure.** At 64 parts or 4 MiB held the submitting thread waits for the holder, as a full queue
   would make it wait.

## The holder's test: the release has executed, not "the label reads met now"

The risk on record (census v7's latch case; F887's run B): the title's CPU arms a label again; a console's
processor passed the wait when the release executed; the host looks later and finds the label armed for the next
use. A test that only reads the label can miss a met window and hold for ever. So the condition of a part is met
by the first of three, looked at in this order:

a. **A registered write of the label, with a value that satisfies the wait, whose job ENDED after the part was
   sealed.** The registry gives the moment: the entry leaves the table in `forget_label_writes` when the job's
   fence signalled (the hook the gate census already uses, 9925-9929). The release has executed, whatever the
   label reads now. The kept wait is taken out of the part (it was served; left in, the GPU would stand at a
   label armed again) and the part goes.
b. **A registered write of the label that satisfies the wait is pending** (the writer is in the kernel and has
   not ended): the part goes with its wait kept for the GPU, behind its writer. This is the rule the way-2 path
   uses today for every kept wait (`ring_will_satisfy`, 10193-10240); it never puts a wait on the GPU before its
   writer, which is what hung k438. A writer that registers AFTER the part was sealed is covered: the test is
   made again at every registration and every job end. This is the case of 2026-11-28 ("no pending write" at
   the split: the writer was submitted only after the thread was let go).
c. **The label reads met now** (a writer the registry does not know: none was found for the gate labels in a
   whole run, but the rule stays for labels outside that family): the wait is taken out and the part goes.

An early entry (F867) counts as "not yet": the holder waits for the real registration, as the game thread does
today (10199-10233).

Where this differs from a console, stated and counted: a release that ends after the part was sealed but before
the console's processor would have reached the wait (because earlier work of the same queue was still running
on the GPU), followed by a new arm, passes here and would hold there. The compare form counts the releases that
end while earlier work of the queue is in flight.

**What the holder waits on:** not a poll. It sleeps on `g_plw_cv`; `forget_label_writes` gets a signal too (it
has none today), so every registration and every job end wakes it. For test c alone a timed wake of 1 ms stays
while a part is held and neither a nor b can apply (no registered writer of that label seen in the run). Idle,
the thread sleeps. Cost against the old poll of 20 to 50 us: F312's build polled and still cut the seconds with
a frame gap over 100 ms from 44/36 to 10/12; a thread that spins every 20 us on a box whose worker threads run
under the real-time class (exp 0429, reserve of 4) would be scheduled behind them and could take a core; the
condition variable removes that question. The holder itself runs at the game thread's class, not real-time
(**unverified** what class the submitting thread has under exp 0429; read before code).

## Where the title can observe the GPU

A thread that asks about work that is held waits until the parts have gone (or the bound). Each place, what the
title asks there, and whether a console thread waits there too:

| Place | What the title asks | A console thread | Today |
|---|---|---|---|
| gc ioctl "wait idle" (17256-17262) | that the GPU has run what was handed over | waits (RPCSX e8ae148 `rpcsx/iodev/gc.cpp` 287-293, as the unit's comment cites it) | `chain_observe`, no wait for the jobs |
| gc ioctl "submit done" (the same lines) | nothing about completion | does not wait (the same file 279-285: the wait is commented out there) | `chain_observe`: a held chain is submitted first. With parts this would be a host-only wait; the design does NOT wait here, it only wakes the holder |
| an event-queue wait with graphics events (17430-17445, 17700) | the end-of-pipe events of its jobs | waits for the event, which cannot come before the work ran | `chain_observe` first |
| the flip, not deferred (18004 -> `drain` 15074-15080) | to show a finished frame | **unverified** whether the console's flip call returns at once; the host waits here already today until every submitted job has ended | waits for all jobs |
| `wait_jobs` before an unmap (15090-15096, 4349) | nothing; the host needs the GPU off the memory | no such wait | host-only, exists today |

The compare form counts, per place, how often a thread would have waited for a held part and for how long.

## Memory the held packets point to

The dwords are copied; the tables, argument areas and data they name are not. **Checked** earlier: the compute
buffers are a fixed set used again every frame, about 40 ms apart. **Unverified:** which label guards a graphics
buffer's data area (the buffers' own end labels and the flip wait are the candidates; no record names it). On a
console a queue that stands at a wait keeps its end labels unwritten, so a title that waits for them cannot
rebuild that frame's data; a title that does not wait breaks there too. The compare form measures it instead of
assuming it: for every boundary it samples the first words of the data the held part's indirect draws and load
packets name (the argument journal's reads) when the part is sealed and when its condition would have been met,
and counts the parts whose data changed in between.

## The acb gate and the compute hold

**Checked:** the gate and F10 read a slot's `f10_writes` (the open chain) and `f10_flight` (a chain being
submitted) at 9536-9537, 9579-9585, 9618, 9663-9665, 9972, 9999, 10044-10045, and leave a writer under a hold
alone. A compute buffer that waits on a label a held part writes must stay at its gate, as a console's compute
queue would wait. So a sealed part's write list stays in the slot as a third list, "held": it counts as an open
writer for the gate's "not ready" tests and never as a reason to make the chain due (`open_ns = 1`) or to ask
its owner for a flush (`f10_wanted`). **Unverified:** what a compute buffer does when F18's bound runs out on a
held writer (9655 on); read with the build.

## The flip wait of v12

With nothing held it stays where it is (10435-10470). While parts are held, a flip-label wait is a boundary
like any other and its condition is the wait's own (the flip pending or outstanding, or the label met), looked
at by the holder; the thread would otherwise judge it earlier than a console's processor reaches it.

## What every count in this build costs, and where it runs

| Word | Thread, lock | When | Worst cost |
|---|---|---|---|
| `BC5_DIRECT_HOLD_QUEUE=compare` | the submitting thread at a boundary (slot mutex); the holder (registry mutex) | per unmet cross-queue wait (about one give-up a run today; some thousands of short polls) | a copy of the tail's dwords and up to 64 argument reads per boundary |
| the "[hq448] sum" line | the holder | once a second, counters only | one line |
| the give-up census | the submitting thread, no lock beyond the slot's | per buffer while a given-up label is unmet | a header walk of that buffer |
| the game thread's wait bound as a word | none | read once | none |

Nothing periodic walks a table inside a sync on the game's path. The chain's guard for a run that stopped
presenting stays on for every step.

## What is recorded (normal build)

Once a second "[hq448] sum": boundaries; conditions met by a, by b, by c; windows that test c alone would have
missed (a release ended and the label read unmet at the next look); releases that ended while earlier work of
the queue was in flight; the longest and mean hold; parts ended by the bound; the deepest queue; per observe
place the waits and their length; parts whose data changed while held. Per boundary, in compare form, one line:
the label and its value at the wait, each change of it until the condition would have been met (value, time,
and whether a registered write's end or a CPU store explains it), and what the thread did today (kept, served,
given up, after how long).

## Work order, and the switch form each step uses

1. The reads still marked unverified above (the scheduling class, F18's bound on a held writer, the console's
   flip call). No switch.
2. `compare`: parts, conditions, the holder's test and the counts, with today's path deciding. Runs on the
   shared route with the freeze guard; the numbers above decide whether test a is needed (missed windows) and
   whether any observe place would wait long.
3. `record:<s>` on the box with the stall record armed, the top session's slot, not a shortcut.
4. `go:<s>` only if a longer series is wanted where a bound exit must not end the run.
5. Lean, for frame time: seconds with a frame gap over 100 ms and flips a second against the same build with
   the switch unset; F312's 44/36 -> 10/12 is the expectation.

## Not in this design

Leaving the wait to the GPU before its writer is submitted (k438, refuted on the stock module; needs one
hardware queue per guest queue). Widening exp 0054's drop of indirect draws. Any write of a label by the host.

## The compare form as built, first cut (`census/mkhq448.py`, `census/dechain448v15.sh`; 2026-11-30)

Word `BC5_DIRECT_HOLD_QUEUE=compare`, normal build only, the unit only. The path of today decides everything.

What it does: at every cross-queue wait of a game thread's graphics buffer that is not met when the thread
reaches it, a record is opened; a watcher thread follows the label until one of the holder's three tests has held
and the thread is done with the wait (then 5 ms more, to see the label armed again), or 2 s. One line per record
(the first 400, then every 64th, and always for a give-up, a label read unmet again after its release ended, and a
record that met no test), and a sum once a second. After a give-up, each buffer the thread hands over while the
label is still unmet is counted with its indirect draws, and one line is written when the label is met as seen at
the thread's next buffer.

Where it runs and what it costs: the open and close of a record on the submitting thread (one pass over the
registry under its mutex, as `ring_will_satisfy` makes anyway); a hook in `forget_label_writes`, under the
registry's mutex, over at most 64 open records and only while the word is on; the watcher only while a record is
open, one look every 500 us that takes the registry's mutex and passes over the registry for the records with no
pending writer yet. A run has some thousands of such waits, each open a few ms, so the watcher takes the
registry's mutex some tens of thousands of times in a run: it can shift timing a little and is a census build's
cost, not the design's.

What this cut does NOT count yet, against the list above: the waits a thread would make at the observe places;
the data a held part names changing while it would be held; later boundaries of the same queue behind a first one
(every unmet wait is followed on its own, as if nothing were held in front of it); releases that end while
earlier work of the queue is in flight. Times are of the watcher's looks, so a label that is met and armed again
within 500 us between two looks is not seen by test c; test a does not depend on a look (it is set by the hook).

Checked on the laptop: the block compiled alone against stubs of what it uses (clang, -Wall -Wextra) and gave the
expected records for a wait kept for the GPU behind a writer that registered later, a give-up whose writer and
release came after it with a buffer counted in between, a wait served by a label that read met, and three waits
that must not be followed (a compute buffer, the consumer thread, a met wait); the patcher applies to the v13
unit (`f9b5d1fb` -> `e10f3152`) and refuses a second run. Not checked: a compile of the unit, any run.

With the same patcher: `BC5_DIRECT_DCB_WAIT_MS=<1..2000>` (lean and normal; the game thread's wait bound, 8 ms
unless set; a test lever), and the host-label line names the buffer the soft CP replays and its GPU marks.

## Step 1's reads (2026-11-30)

- **The scheduling class (checked,** KytyPlus tree of the test build, `src/kernel/pthread.cpp` 3820-3856, 467-468,
  1334**):** exp 0429's rule gives the real-time class only to guest threads of a worker family (two or more
  threads whose names differ by a trailing index) that sleep on a semaphore their family shares; the runtime's main
  thread is never promoted. A thread with a single name, as the submitting render thread is by the records, stays
  in the ordinary class, and so do the host's own threads. The holder runs in the ordinary class like the thread
  it serves; asleep on a condition variable it competes with no one. **Unverified:** the second title's render
  thread name on the box (one line of the run's log says it).
- **F18 against a held writer (checked,** 9655-9703**):** a compute buffer whose label an open or in-flight chain
  writes waits there at most 50 ms, then falls to its ordinary wait path. A hold longer than 50 ms would send it
  there. The real hold therefore needs "held" as its own state at the gate: the buffer stays at its gate with no
  bound of its own, as a console's compute queue would stand; the hold's bound is the only one.
- **The flip call (checked for the host's base only):** KytyPlus f266548 `src/graphics/presentation/videoOut.cpp`
  567 returns "flip queue full" instead of waiting, so the base models the call as one that returns at once. The
  wait until every submitted job has ended (the unit 18004 -> 15074-15080) is the host's own. **Unverified** on a
  console. It is a difference of its own and on the list after this one.

## The flip label: the census before any fix (`census/mkfl448.py`, `census/dechain448v16.sh`; 2026-11-30)

The flip wait of v12 held 5 of about 7,600 waits in a whole run: at the others the label read set while no flip
of that buffer was outstanding. The arm is the title's own packet, a RELEASE_MEM of 1 on the flip label near the
start of a small buffer at the end of the frame; the GPU cannot run it (the page is host memory), the soft CP
executes it when that buffer is replayed. Which order makes "set, nothing outstanding" is not known, so v16
counts it: per flip label the last twelve events (the arm, a soft-CP write of 0, a flip accepted, a flip done
and cleared, the waiter finding the label set), a line per case with the events before it, and the cases counted
by the two events in front. The rule for whatever fix follows: the host writes a label only where a console's
GPU or system would have written it at that moment.

## What the census of the night changes here (2026-12-01; the reads are in `STALL-CATCHER-PLAN.md`)

- The compare form met no give-up in 185,123 unmet waits of two whole runs (bounds 8 ms and 100 ms). Holder
  tests a, b and c covered every wait within 2 s, and test a was never contradicted. The route is no test of the
  hold against the give-up: the acceptance of step 3 needs a run that reaches one.
- 98 % of the unmet waits are kept for the GPU by the thread within 0.1 ms today. A real hold therefore decides
  only the waits without a registered writer (about 1.5 % of the written lines; the longest 27.6 ms).
- The flip belongs in the queue as an entry of its own: its label clear, and by a read still to make its
  present, stands behind the buffers submitted before the flip call. That is the same rule as for a part
  ("in order behind what was submitted before it") and replaces the clear by the waiter; the "held" state a flip
  needs is the one the 50 ms bound of F18 needs.
- The "ahead" lines do not yet show an order fault of the chain post; they need the job sequence of the replayed
  buffer beside the lowest pending one of the label before anything is built on them.
