# Parts 5 and 6 of bake 0448f (b): what the code does today, and the evidence needed before the rewrite

Written 2026-12-02 00:20 after reading the merged unit (F after parts 1-4).

## Part 5: the flip labels, today

`sceVideoOutGetBufferLabelAddress` hands the title a label per display buffer. The labels live in an anonymous host page
(`g_labels`), and the page is not in GPU memory: `xq_label_ok` refuses it on purpose. The frame's last RELEASE_MEM sets
the label, and the next frame that renders into that buffer waits for it to be 0. VideoOut clears it when the flip has
happened (`fl439` 'D' at the flip's completion).

Two places take that wait off the GPU and serve it on the CPU, in the submitting thread:
- **Top level** (the filter, "experiment 0069"):
  1. With the EOP flip and the label met, it waits while the buffer's flip marker is in the stream (ew2439).
  2. If the label is still set, it waits while the buffer's flip is pending.
  3. If the label is still set after that, the host clears it itself ("forced clear", with a journal line and, in
     normal, a dump).
  Both waits have a 100 ms bound.
- **In chained and called pieces** (vl439 b): the same wait, with `fl439_bound_ns` (the `FLIP_WAIT_MS` word).

The record already warns once: "Experiment 0071 left this wait to the GPU instead: two machine resets" (the stock
single ring, 2026-10).

## Part 6: the EOP flip, today

`ef_request` registers the title's flip. When the marker buffer's submit returns, `ef_run_due` runs ON THE TITLE'S
THREAD: it flushes the chain and calls the old flip (decompress, present, label handling, with two drains).

## Why the two parts are coupled

The CPU-served wait in part 5 runs on the submitting thread, and today the flip it waits for is completed by part 6
on that same thread, after the submit returns. An unbounded wait there would wait for itself whenever the flip's
completion is still due on the waiting thread. So:
- the 100 ms bound in part 5 cannot simply be removed before part 6 moves the completion off the title's thread;
- after part 6 the CPU wait can be unbounded, because the completion thread clears the label behind the marker's fence.

## The faithful forms

- **Part 6 (first):** the flip request is queued in stream order. Its completion runs on the completion thread behind
  the marker job's fence: the decompress job is submitted there, the present waits on its completion (part 4), and
  VideoOut's label clear follows. The title's thread does not flush or drain for it.
- **Part 5 (after part 6), two steps:**
  - **5a.** The CPU-served wait stays, with no bound and no forced clear. It waits for the flip's completion as long
    as a flip of that buffer is requested. A label still set with NO flip requested is a fault record, not a clear:
    on the console nothing would ever clear it. One stand-in less, and no GPU-side risk.
  - **5b.** The wait kept on the GPU, the console's form. It needs the label page in GPU memory (a small BO, or the
    label array moved into the direct memory) and the flip's completion independent of the GFX ring's order. That
    second condition is exactly what exp 0071's resets lacked. 5b is the step after 5a, behind its own switch, and
    only after 5a has run clean.

## The evidence that decides how much of this is needed (one run, no build)

The (a) reference's **normal** binary (priv448f normal `47478daa`) on the ten-ring module, through `gl448.sh`
(`GL448_EMU=.../priv448f/normal/kyty_emulator GL448_LEAN=0`), 240 s from his save copy. Then read from its log:
- `ew439`'s line: the served waits, how many held, **forced clears (must be 0)**, bounds hit;
- `vl439`: piece waits served on the CPU, and how many were cleared while still set;
- `fl439`: flip-label waits that reached the bound;
- `ef439`'s report: how long the title's thread spent completing flips.

If forced clears and bound hits are 0 on the module, the stand-ins never fire there. 5a then changes behaviour only in
a case that does not occur, and it is safe to write as above. If they do fire, the run names the buffer and the case,
and 5a waits for part 6.
