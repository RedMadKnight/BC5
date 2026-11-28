# Bake 0439t: what the replay rule changes for the second title (11-28 night, off-box reading)

The question from the top session: the candidate gave 31.26 / 32.27 flips/s against the shared 32.84 / 32.70 (order
C S S C, warm cache). What does the rule change per frame for this title, and does an end-of-pipe event now fire before
its data? Sources: the live shared patch on main (`backend/kytyplus-patches/0001-bc5-lle-agc.patch`) and `mkbake439.py`;
the priv113 normal census of the second title (`zs114/runs/zs-PN05-1931`, `zs-PN16-1939`; captures play-20261127-1931,
-1939).

## What "no marks" means on the shared tree

- **The rule** (`mkbake439.py`): a dcb replay whose `t_gpu_done` is empty counts as "the GPU ran it, without per-packet
  marks". Such a replay then neither waits on memory nor writes guest memory. Host words and the EOP events stay.
- **On the shared tree, an empty `t_gpu_done` means the opposite.** In `Direct::submit`, `set_gpu_executed` runs (through
  `chain_mark_executed`, or for each nested buffer) only when the submission succeeded or is pending (`r.ok` or
  `r.pending`). A buffer the GPU took always gets an entry, even when the filter left none of its packets
  executed. In that case the replay correctly runs every packet on the CPU.
- **The marks stay empty only when the GPU did not take the buffer at all:**
  - `submit` returned before the device: `g_stage == Stage::Off`, no device, an empty buffer;
  - a submission that failed: `Direct::post(failed)` sets `t_gpu_done = {}`, and its journal line says "replayed in full
    after a failed submission";
  - a submission that was refused or timed out.
  In each case the CPU replay is the buffer's only execution. The rule then drops all of its waits and guest writes, so
  nothing writes them at all.
- **On the private kit**, the third title's no-marks replays were buffers the GPU did run. ts110 read the GPU's own six
  timestamps in them, spanning 27-31 ms. The kit's queue, ring and record paths submit without per-packet marks. That is
  where the rule was built and where it is right. TODO(verify): which kit path that is (the record's "not traced" item).

## The second title: the buffers the rule acts on are ones the GPU did not run

- **Census** (priv113 normal, no kit words, the shared paths; c109): 23-31 dcb replays with no marks per 10 s, of
  15,000-17,300. Also 2-3 cc and 4-6 hib replays with no marks, which the rule does not touch because it acts on dcbs only.
- **ts110 on the same run:** 3 replays per 10 s with two or more GPU-timestamp writes, and "3 found 0": at each replay
  the GPU-timestamp words still read 0, so the GPU had not written them. The replay then wrote the host clock.
- **What stops happening with the rule, per 10 s,** for those ~23-31 dcbs:
  - their WAIT_REG_MEM waits;
  - their WRITE_DATA, COPY_DATA and ATOMIC_MEM to guest memory;
  - the data of their RELEASE_MEM and EVENT_WRITE_EOP. This includes the three buffers' timestamps, which now stay 0, and
    every label value those buffers release.
  The census does not split the CPU write counts by marks, so how many writes that is per 10 s is not measured.
- **The EOP event before its data:** yes, in a form worse than "early". The event still fires from the replay, now with
  no wait before it, so sooner than before. But the data it announces is never written: the GPU did not run the packet,
  and the rule skips the CPU write. A title that polls the label after the event sees the old value until something else
  writes it, or until its own timeout. A steady pacing loss of about one frame per second fits that.
  TODO(verify): the second title's reaction (which wait it then spends time in) is not measured.

## Reading, and what follows for the swap

- **On the shared tree the rule acts only on buffers the GPU did not run,** and there it removes the buffer's whole
  effect. That is a defect of the rule's condition, not of the idea. "No marks" was meant to say "the GPU ran it, marks
  unknown"; on the shared tree it says "the GPU never had it".
- **Why the other two titles do not show it:** the first and third titles have few or no such replays on the shared tree.
  The candidate's normal runs of the third title showed 0 failed-submission replays, 0 refused, 0 timed-out submits, and
  0 "marks empty" timeouts.
- **The fix at the source:** a positive flag set by the submit path that really ran the buffer on the GPU without
  per-packet marks (the kit's paths), never inferred from empty marks.
  - On the shared tree no such path exists today, so the rule has nothing it may act on there. Bake 0439t would then
    carry no behaviour change at all.
  - The rule belongs with the pinned-layout bake, together with the paths that need it.
- **Not yet shown:** why the second title has 23-31 buffers per 10 s that the GPU does not take.
  - Kernel-side failures would leave "failed submission" lines; I have not counted them on that title.
  - A normal run's journal answers it. The candidate normal run (PN1) queued after the S C C S runs will be read for the
    "replayed in full after a failed submission", "REFUSED" and timeout lines.
- **I would not swap 0439t as it is.** The cause above is read from the code and the census, and the eight-run series
  will show whether the loss is real.
