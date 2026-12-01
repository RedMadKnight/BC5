# 0448 cut W, the step after: what replaces the two clock constants (design, 2026-11-29; nothing built)

The two constants cut W kept as detectors: the 10 s of a deferred queue ("cross-queue wait unsatisfied") and the
game thread's give-up limit (8 ms for a dcb, the acb's own limit, 2 s elsewhere). `CUT-W.md` proposed a deadlock
test in their place. This file corrects that proposal and gives the design that follows from the correction.

## A correction to the proposal in CUT-W.md

`CUT-W.md` said: a wait is hopeless when no job, chain or queue holds a writer **and every submitter is blocked**,
and called that a proof. It is not one, for two reasons found on reading the kernel layer:

- A blocked submitter can be woken by a thread that never submits. The title's waits are semaphores, event flags,
  event queues, conditions and joins (`semaphore.cpp`, `eventFlag.cpp`, `eventQueue.cpp`, `pthread.cpp`); any guest
  thread can signal them. The test would have to cover every guest thread, not the submitters.
- Host-side sources wake guest waits without any guest thread: the vertical-blank and flip events delivered to
  event queues, timed waits and sleeps that end by themselves, audio output, pad input, file completion. A title
  always has threads that wake by the clock (audio, a frame pacer). So "every thread is blocked for good" is close
  to never true in a title that still plays sound, and the test would almost never fire.

So the registry test catches only a whole-process deadlock, and the stalls these two clocks exist for are not that
kind. It is not a replacement. What the clocks really guard is something else, below.

## What the clocks guard: a wait the host put on the wrong party

The unit says it itself at the give-up (the comment above the cycle test): on the console the two queues run side
by side and a buffer blocks **at its wait, on the GPU**, while the thread that submitted it goes on; here the buffer
cannot reach the GPU before its wait is served, so the **game thread** waits in its submit call.

That changes who is blocked:

| | Console | BC5 today |
|---|---|---|
| Who waits on the label | The GPU, inside the buffer | The game thread, inside the submit call (or the queue consumer for a deferred queue) |
| The submitting thread | Returns and goes on; it may be the one that later submits the writer | Blocked; if the writer is its own later work, it waits for itself |
| A label nobody ever writes | That queue hangs on the GPU (a title bug, visible as a freeze) | The give-up fires and the buffer goes without its wait (before cut W), or the run ends (cut W) |

The give-up is therefore not a detector of a title's deadlock. It breaks a deadlock **the host created** by making
the thread wait for work that only the same thread (or a thread waiting on it) will submit. The table of `CUT-W.md`
already had the evidence: the wait is "for a writer that is later work of another thread, or of this buffer itself".

## The design: the thread does not wait; the buffer parks in its queue's lane

1. **A submit call never waits on a label.** A buffer whose wait is neither met nor covered by a writer in flight
   is parked: it and everything submitted to the same guest queue after it stay in that queue's lane, in order, and
   the call returns. The deferred-queue path does this today for compute queues (the path the 10 s belongs to); the
   design extends the same lane to every guest queue, the dcb's included.
2. **A lane resumes on an event, not on a poll.** The places that already register a label's writer (the pending
   label-write table's three insert sites, the open chains' write sets, the queue's unready record) check the parked
   lanes for that label and release the one that waits on it. When the writer is in flight the wait goes to the GPU
   as it does today ("kept for the GPU"). No sleep loop, so no polling period either.
3. **A lane that never resumes stays parked.** That is the console's behaviour for a label nobody writes: that queue
   stops, the rest goes on. Nothing times out, nothing is dropped, nothing ends the run. The cycle test goes too: a
   cycle between two lanes is two lanes parked on each other, which is what the console would show.
4. **The clocks leave the behaviour.** What remains is a record, in the normal build only: when a lane has been
   parked for a long time (or no flip completed for one), write the fault-style record naming each parked lane, its
   label and value, and whether any writer is registered. It changes nothing in what the emulator does; lean has
   none of it (lean carries no diagnostics) and simply shows the freeze, as the console would.

**What this does to the two constants:** the 10 s and the give-up limit are deleted as behaviour. One time remains
in the normal build, and it only decides when a diagnostic record is written.

## What must be true for it to be right, and how to find out first (one measured step)

The design rests on one claim: **at the expiries seen so far, the writer came later from a thread that was blocked
by the wait itself or by the thread that was.** If instead the writer never comes at all, parking turns today's
"goes on a frame late" into a parked lane, and the cause is a missing write on the host side that has to be found.

That is countable with a census, logged only, no behaviour changed:

- at every game-thread wait that lasts over 1 ms and every deferred queue held over 100 ms: one line with the
  label, the waiting thread, the queue and the buffer kind;
- at each of the three writer-registration sites: when the label is one of those, one line with the submitting
  thread (the same as the waiter, or another), the queue, and the delay since the wait began;
- at the end: per label class, how many waits got their writer from the waiter's own later submit, from another
  thread, or never.

Readings: "own later submit" is the host-made deadlock and parking removes it by construction; "another thread,
after the limit" means the limit was simply too short for a correct wait and parking is right there too; "never" is
a write the host does not make (a label the soft-CP replay or a compute ring should have written) and is a bug to
fix at its source, which parking would only make visible.

The second title's hang of 2026-11-29 is the case to look at with it: a give-up fired 4 s before a dcb timed out on
the GPU with an acb waiting on a label that had "writer in flight 0".

## Order

1. The census above (a normal private build, switch default off, three titles): who writes the label, and when.
2. The lane for the dcb queue behind a switch, default off: parked buffers, event-driven resume, the record. Private
   build, lean A/B on the three titles, the second title's route for the fight scene.
3. Default on; the give-up, the cycle test and the 10-s proceed removed with their code; the two-ring 8 ms polls
   read again (they choose a path today; with lanes the head split may have nothing left to do).
4. The record's time is the only number left, in the normal build.

## What is not known

- Whether a parked dcb lane can keep its order against flips: a flip submitted after a parked dcb must park behind
  it, so a title that waits for the flip's completion on the same thread would stop. On the console that is what
  happens; whether the titles rely on the host's early going-on today is what step 1 and 2 show.
- The soft-CP replay runs a buffer's CPU-side effects at the post. A parked buffer's replay must park with it; the
  post rule (`post_rule.hpp`) decides posts at a submit's tail today and would need the parked state as an input.
- How often the two-ring path's "kept for the GPU" already covers the wait: the census's counts say (the summary
  lines show about 2,000 head splits between two summaries of the second title).
- No public source says what the console's GPU does at a wait whose label is never written, beyond the wait packet's
  own definition (it polls until the comparison holds). TODO(verify): no source known for a timeout on the console.
