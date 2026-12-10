# Experiment 0454: split completion queues (per ring), titles 1-3

Claimed by the top session on 2026-12-08 (box: `~/bc5-work/exp0454`).

## Question

BC5's completion thread `bc5-cq0` retires the fences of every GPU ring in one submission-ordered queue.
The PS5 has no such cross-ring order. Can the per-ring split (`BC5_0448_CQ_ONE=0`, tag cs448) become the default
on titles 1-3, and what does its faithful form need?

History: exp 0448 kitF (F943). The split brought back an early hang of the second title at 8 s (zs-SW1-201250).
Two missing pieces were named and never written: (1) a host post (a replay's label write) must never queue behind
an unrelated waiting job's fence; (2) no unbounded flip-label wait (fl448/ep448b).

Why the closed arm is run again (written reason, the top's plan): much has changed since 0448's cq448d: pl448r's
reaps (kitR r1), kitS0-S9, ce451, mb451 and bake 0453. The 8-s hang was seen on bake 0448f (d), before all of them.

## Setup

- Box: the ten-ring module (compute_pin 1, num_kcq 11), boot `fcd81618`, no GPU kernel line on the boot before or
  during the series.
- Builds: the shared bake 0453, unchanged: normal `32024220`, lean `b0c8428e`, unit `81e2e825`, archive `b2fc1766`.
  mb451 is baked: every normal play log says `bc5_sh_mem_bases 0x80007000: the console's apertures, the flat-aperture
  rewrite is off`, so no flat-aperture word was given. Settings: `~/bc5-work/bc5-run.env` (`64263beb`, no
  flat-aperture or title word) plus the arm's word.
- Arms: one queue = no word (the default since cq448d); split = `BC5_0448_CQ_ONE=0`. The split needs
  `p443_pinned() && xq_acb_on()`: every normal log of the series shows both (`7 pinned compute rings`,
  `BC5_0439_XQ_ACB=1`). The lean runs record the emulator's `bc5-cq<n>` threads 90 s after its start
  (`raw/cq-threads.txt`) as the proof of the arm.
- Runner: `box/run454.sh` (one step) and `box/seq454.sh` (steps with a 60-s idle gap; a title's first unclean step
  ends that title), modelled on exp 0453's chain step: exp 0448's runners `za114t.sh` / `zs114t.sh` as private copies
  without their stock-module refusal line; each runner takes BOX-LOCK for its run. Routes as exp 0453: the second
  title 480 s from the NAS package with the save-slot keys at 70 s (cold package cache, freed by the top at 02:31);
  the first title 200 s from its image with the scripted route; the third title 180 s, no keys. The kernel log is
  streamed per run (`journalctl -k -f`), `sudo -n dmesg` is read after it.
- Clean: exit 0 at the runner's stop, no GPU kernel line, no new fault record, and the run presented to its end
  (normal: the last fps-counter second against the run's end; lean: MangoHud's log span against its length).
- fps: lean only, from MangoHud's log (`mhstat439.py`: the second title 260-460 s, the first 40-170 s, the third
  40-170 s of the run).

## Result

Details in `RUNS.md`.

- **Step 1, normal, split:** the second, first and third title all clean, presenting to the end (479/479, 199/200,
  179/179 s). The second title's 8-s hang of exp 0448 (zs-SW1-201250, bake 0448f (d)) did not come back.
- **Step 2:** not needed (no hang); nothing was written. The two named pieces (posts never behind another ring's fence,
  a bounded flip-label wait with the split) stay unwritten; the data gave no case for them.
- **Step 3, lean A/B:**
  - first title: one queue 58.38 / 56.91, split 57.35 / 58.01 flips/s (means 57.65 / 57.68): no difference. The
    split's second run ended with exit 65 at its SIGTERM, the title's own teardown null write, seen before on one-queue
    builds (2026-12-04, three runs); it presented to the stop.
  - third title: one queue 27.93, split 31.30 flips/s (+12 %, one pair; 101 against 272 frames over 50 ms). The split
    run then hit the exit fault of F950's class at its 180-s stop (`comp_1.2.0` timeout in `bc5-pl-exit`, ring reset
    succeeded): the same shape as exp 0453's one-queue t3-l of 02:27 on this bake. A GPU line: the series ended.
  - second title: no A/B. Its first lean run, the ONE-QUEUE control on the shared lean, hung at 162 s (our 2-s fence
    timeout, no kernel line, no page fault, exit 86).

## Verdict

The split is not the second title's hang cause any more: on bake 0453 it played the 480-s route clean on normal, and
the one failure of the second title today came in the one-queue arm. Over the series the split shows no fault that
the one-queue path does not show too (the two split failures are exit-path classes already recorded on one-queue
builds), and a hint of a gain on the third title. That is not enough to change the default: one third-title pair, no
second-title lean run with the split, and the series stopped on a GPU line. Proposed next: after the reboot, finish the
A/B (t3 o2/s2, the second title o/s/o/s), then decide the default. The F950 exit fault and the second title's
one-queue mid-game hang (t2-o1) are open and separate.
