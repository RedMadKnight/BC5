# Bake 0448f, the faithful form: the plan (2026-12-01 23:58)

The maintainer's decision of 23:40, through the top session: (b), **rewrite the stand-ins first**. The ten-ring path of
the old shortcut (priv113 lean) goes into the shared build with each stand-in replaced by its faithful form, and the lean
build without any diagnostic. Everything else stays as agreed for 0448f:
- the run-time decision from `compute_pin` and `num_kcq`, no launcher word, title-free;
- arm c out;
- 0448e's parts in, with the failed-submission rule.

The starting point is the merged candidate of commit 833d8842 (`kit/BAKE-0448F.md`): that is "S", the stand-in
build. The rewrite is "F". Method (the standing rule "fixes first, then test"): ONE private test build F, then the runs.
A rewritten part keeps a switch back to its stand-in only where a one-run A/B is needed to prove it. The switches leave
after acceptance.

## What reading the merged code found first

On the ten-ring module **priv113's lean and normal builds take different paths**:
- **lean**: its own ring placement (`pl439_ring_for`), job record and F4 gate (`pl439_*`), exit drain with the CPU
  ladder (`pl439d`) and the GPU ladder (`ex113`).
- **normal**: exp 0439's diagnosis path: `xq_ring_for`, `rb439`, the job table `rr439` with the watchdog and its label
  releases, `xq_gate`, the censuses.

His clean picture came from the **lean** path, so that path is the one the shared build gets, in BOTH builds. The normal
build adds only lines and counters on top of it, and never a different behaviour. Without this step, "normal" runs
would test something other than what lean ships.

## The parts, in order

| # | Part | Today (priv113 lean) | The faithful form | Switch | What the test proves |
|---|---|---|---|---|---|
| 1 | **One path for lean and normal** | normal takes the xq439/rr439 diagnosis path, lean the pl439 path | the pl439 path in both; the normal build's diagnosis-only code (`xq_ring_for`, `rb439`, `xq_gate`, proofs, censuses) deleted with its words | none | normal and lean place the same acbs on the same rings (a placement count line in normal; lean is checked by its flips/s and picture) |
| 2 | **No watchdog label release** | normal only: the watchdog writes labels to free a stuck job | deleted. A stuck job ends at the kernel's timeout in the fault record (exp 0412's path) | none | compile only (lean never had it) |
| 3 | **The exit** | `pl439_exit_drain`: gate new submits, wait for in-flight submits with a 3 s bound, then write the waited-on labels from the CPU (ladder, `pl439d`) and through host jobs on a free ring (`ex113`), 5 s bounds | gate new submits (kept); wait for every in-flight job's fence with no bound of ours; a job still standing when the kernel's own timeout fires goes to the fault record, as any fault does; no label is written by the host | `BC5_0448_EXIT_LADDER=1` brings back the stand-in for the A/B, off by default | the exit of each title, by SIGTERM and by the title's own quit: jobs left 0, no kernel line, exit code 0. **Open risk, stated:** on 11-27 (h12) an exit with jobs still waiting led to a kernel ring reset that failed and rebooted the box. If a title's last jobs wait on labels that only a job never submitted would write, the faithful exit leaves the kernel to time them out (10 s here) and reset. The console's OS ends the process's GPU queues; Linux has no user call that ends a queue stuck in a CP wait. Whether this happens at all is the first thing the run shows. If it happens, the answer to look for is the kernel's queue reset for this chip, not a host write. Needs his restart ready |
| 4 | **The present after the decompress** | the async decompress runs as a GPU job (dca439); the present waits up to 2 s, polling, for its callback (dp113) | the present waits on the decompress job's **kernel fence** (`amdgpu` fence wait, no bound of ours; a fence timeout is the kernel's, which ends in the fault record). Later step, not in this build: the fence handed to the Vulkan presenter as a sync file, so the GPU orders it | `BC5_0448_PRESENT_POLL=1` brings back the 2 s poll for the A/B | third title, all three graphics modes from his saves: exit 65 at the compressed video-out read 0 (h7's race), presents at a bound 0 |
| 5 | **Flip labels** | the title's flip-label waits in chained pieces are taken off the GPU and served by the host: 50 µs polls up to 100 ms, then the host clears the label itself ("forced clear") | the console's flip label is written by the display side when the flip is done, and the GPU's own WAIT_REG_MEM waits for it. So: the wait stays on the GPU (the label is in GPU-visible memory since vl439), and the host writes the label exactly when its presenter has finished with that buffer (the flip's completion), never on a time bound. A wait that never ends is a GPU timeout and a fault record | `BC5_0448_FLIP_LABEL_SERVED=1` brings back the served form for the A/B | third title: forced clears 0 (the counter stays in normal), no ring timeout, flips/s within the stand-in's spread, the shots clean |
| 6 | **The EOP flip on the right thread** | when the marker buffer's submit returns, the title's thread flushes its chain and runs the whole old flip: decompress, post, copy, two drains. The thread waits for the frame's last GPU job (KIT-AUDIT row 1: once measured 12 against 22 flips/s) | the flip request is queued in stream order; its completion (decompress job, present, label write) runs on the completion thread behind the marker job's fence. The title's thread returns at once, and nothing flushes or drains on it | `BC5_0448_EOP_FLIP_THREAD=0` brings back the title-thread form for the A/B | third title lean: flips/s and the median frame time at least the stand-in's (the reference old-230854: 32.9 fps at t 60, 26.3 at t 200); the end-of-submit flush no longer sets off the marks loss (normal: no-marks dcb replays per 10 s fall) |
| 7 | **Lean without diagnostics** | about 20 diagnosis tags leave code in lean (`KIT-AUDIT.md`: the CPU-write ring, the acb record, the mapping busy probe, the VA log's store, piece and state-stack counters, decompress timers, flip-label counters, a mutex per marked-replay CPU wait), and refuted words are compiled in (uc439, rm106, rp107, mt107, the census and catcher words) | every diagnostic inside `#ifndef BC5_LEAN` with its code, the refuted ones deleted; the backend's busy probe in each mapping out of lean (a backend build option, as `BC5_0438_A2_CHECK_BUILD`) | none (compile time) | the chain's strings check: the lean binary holds none of the diagnostic words (a list in the kit); lean flips/s at least F's own build before the cut |
| 8 | **VA_DEFER=3** | unmaps kept and done inside the next submit; a map over a kept unmap becomes a REPLACE | kept as the shortcut ran it on the module (`KIT-AUDIT`: "only together with the kernel's in-place REPLACE"; the ten-ring module's support for it is to be read in its source first); its busy probes out of lean (part 7) | none | part of the chain |
| 9 | **The 0448e parts** | host-only replays, kept timestamps, the films, the piece filter | as in 833d8842, with the failed-submission rule | none | the chain; the third title's opening films play |

Arm c: out (compiled out of priv113 lean; F917's reading kept).

## What each box step proves, and how many there are

| Step | On the box | Needs | Proves |
|---|---|---|---|
| B1 | **compile** F (normal and lean), the backend's unit tests over the changed backend | none (no run) | it builds. **Expected 2-3 rounds**: the merged unit has never been compiled, and parts 1-7 change it further. Each round is a build of about 10 min and the errors sent back |
| B2 | **A/B on the ten-ring module, third title**, his save copy, 240 s each, shots at gl448's moments: F against F with each stand-in switch (parts 4, 5, 6: three pairs, 6 runs), plus the stand-in build S once as the reference | the module booted, no play of his in progress | each rewritten part at least as good as its stand-in: the counters above, flips/s, the shots against old-230854 |
| B3 | **the exit**, ten-ring module: each title ended by SIGTERM and by its own quit (6 exits); then `EXIT_LADDER=1` once for comparison | **his restart ready** (part 3's open risk) | part 3 |
| B4 | **the three-title chain with no word** on the module (`f4chain448.sh`, rebuilt on F), shots of the third title at gl448's moments | the module | the candidate for the swap: three titles present to their ends, no fault, no GPU line; the first title within its memory |
| B5 | **the stock-boot smoke** of the third title (`F4448_STOCK=1`), then back to the module | two reboots | the fallback runs (its picture is the stock path's, see `BAKE-0448F.md`) |

Expected in all: **2-3 compile rounds and 4 box sessions** (B2 to B5), about 3 to 4 hours of box time, all of it
before his play and never during it. Steps B2 and B3 may repeat once if a rewritten part loses its A/B. The laptop work
comes before B1: parts 1-7 are about a day, and parts 6 and 5 are the largest. Each part is committed as it is written,
and I report every few parts.

## Not in this bake (named so that nobody waits for them)

- The marks fix (exp 0448 README row A0, point 4). It would make REPLAY_HOST_ONLY and TS_KEEP unnecessary.
- The decompress fence handed to the presenter as a sync file (part 4's later step).
- The faithful exit's kernel side, if B3 shows the queue problem.
