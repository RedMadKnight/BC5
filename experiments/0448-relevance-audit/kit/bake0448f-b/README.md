# bake 0448f (b): the faithful form, built part by part on 0448f (a) (kit/PLAN-0448F-FAITHFUL.md)

- `mkf12.py <unit>`: parts 1 (tag uf448, one path for lean and normal) and 2 (tag wd448, no watchdog). Base: the (a) unit
  `2d2e28cb` (patch `7b5cf4df`); result unit `64d490a6`.
- `check/`: the checks every step passes, for BOTH builds:
  - `pp.py <unit> <out> KYTY_BC5_DIRECT [BC5_LEAN]`: keeps only the lines that build sees;
  - `depth.py <out>`: brace depth 0 at the end, no definition at column 0 inside a body (it finds the 0448f (a) lean
    bug of 00:00 at its two lines);
  - `dups2.py <out>`: no name defined twice.

Parts 1 and 2 pass all three for normal and lean.
- `mkf34.py <unit>` (after mkf12.py): parts 3 (tag ex448, the exit: the gate, every submit and every job completes, no
  bound of ours, a job the GPU does not finish is the fault record; `BC5_0448_EXIT_LADDER=1` the stand-in for one A/B) and 4
  (tag pr448, the present waits for the decompress job's completion behind its fence, no 2 s bound;
  `BC5_0448_PRESENT_POLL=1` the stand-in for one A/B). Result unit `fbdfc215`; both builds pass the three checks.
  Not changed here: a failed decompress still presents the surface compressed with a line (the audit asks for a fault
  record; a failed GPU job already ends in one through the completion thread when its fence times out).
- `PART7-CLASSES.md`: the 57 code tags the new lean build compiles and the shared one does not, classed B (behaviour),
  M (behaviour with diagnostics inside), S (a stand-in a later part rewrites), R (a refuted or off-by-default switch), D
  (diagnostic), with unit line ranges (a sub-agent's reading, 2026-12-02; `check/leantags.py` makes the list).
- `mkf7a.py <unit>` (after mkf34.py): part 7, slice a (tag ln448): out of lean with their code: the acb record a109 (a global
  mutex per acb submit, fence, doorbell move and replay), the CPU-write ring cw107 (its call stays, empty in lean),
  ro112's address lists and their mutex, ts113's kind, the backend counter declarations, the refuted SOFT_HOLD arm.
  The normal build is unchanged (its preprocessed text identical); both builds pass the checks. Result unit `6d4a26b5`.
  Left for slice b: the dt439 cluster (dead in lean: its words are read through `BC5_DIAG_ENV`, which is null in lean),
  fo439, sr439b/c, bl439, the R switches (with the four kept lines they touch), and the one-line start messages.
- Part 6 (the EOP flip's completion off the title's thread), read 2026-12-02 on the (a) unit: with the ten-ring module's
  defaults (`BC5_0439_EOP_FLIP=1`, `BC5_DIRECT_FLIP_DEFER=1`) that is already so. `ef_run_due` on the title's thread
  flushes the chain, submits the decompress job without waiting for it (part 4 waits behind its fence) and posts the
  flip; the drain is skipped under the deferral, `VideoOutSubmitFlip` runs on the posting thread and the copy wait,
  which clears the pending and marker counts, is its own thread. No code change, no switch; the 07:16 FL_CATCH run is
  the evidence that no served wait waited for work still due on its own thread (every bound hit had the flip pending
  elsewhere). On the stock module (no EOP flip) the old flip path stays as it is.
- `mkf5a.py <unit>` (after mkf7a.py): part 5a (tag fl448). A CPU-served flip-label wait (top level and in pieces) for a
  buffer whose flip marker is in the stream waits until that flip is done, with no 100 ms bound; the 07:16 run's 25
  forced clears were all this case. A flip requested whose marker is not yet in the stream keeps the bounded wait, and
  so does the stock module. `BC5_0448_FLIP_LABEL_BOUND=1` is the stand-in (the bound everywhere) for one A/B; it leaves
  after acceptance. Result unit `f91c2db4`; both builds pass the three checks.
- `mkf7b.py <unit>` (after mkf5a.py): part 7, slice b (tag ln448), text-anchored. Out of BOTH builds (R switches):
  `BC5_0439_PROMOTE` (pm439), `BC5_0439_LABEL_UC` (uc439), `BC5_0439_DT_DEPTH`/`DT_IMAGES`/`DT_STRICT` (dt412's level-2
  walk back to its baseline form, `take(a2, bytes2, 2, k)`), `BC5_0439_REL_MEM` (rm439, the top's yes of 12-02: off in
  what he saw, off everywhere; its pair in the pinned table goes) with `BC5_0439_REL_POL` (rp107) in the same block,
  `BC5_0439_NO_MERGE` (nm439, whose line printed in lean), `BC5_0439_REPLAY_OBSERVE` (ro110). Out of LEAN with their
  code: the whole host part of dt412 and exp 0439's extras on it (compiled and unreachable in lean; an empty
  `dt412_pass` is left), the fo439 flip-order record and its calls (with the diagnosis-only resubmit of the decompress),
  sr439b/sr439c's calls and stubs, bl439's `ncomp` count and `SOFT_LINES` word (lean keeps the constant 2000). Kept in
  lean: `bc5_sr439b_pad`, an empty function, because `src/libs/controller.cpp` calls it in every build. Result unit
  `c347dfc1`; both builds pass the three checks, and no lean static is left unused that was not before (three fewer).
  Lean lines that are not blank after preprocessing: 19,103 before, 17,911 after; normal 23,562 before, 23,176 after.
  Left for slice c: xh439/xi439/xc439 (XQ_HOST, about 600 lines and two calls in the flip), ph439 and pw439 (the
  backend's mode-3 hook to check first), k6439, uc439's backend half (`Device::uc_counts`), xw439's marks, fl439/ew439's
  diagnostic lines, the start-up lines of kept behaviour.
- `mkf7c.py <unit>` (after mkf7b.py): part 7, slice c (tag ln448). Out of BOTH builds: `BC5_0439_XQ_HOST` (xh439 with
  xi439's counting and xc439's `XH_CALLS`; the flip's and `SubmitEopFlip`'s calls go with it), the host half of
  `PIECE_WAITS=3` (pw439's `extern "C"` hook, which the backend declares weak, and ph439's dcb hold), `BC5_0439_K1R_FORCED`
  (k6439's split; its fault-record line stays), `BC5_0439_PL_FORCE` (pl439's stock proof). Out of LEAN: fl439's catcher
  (`FL_CATCH`: ring, counters, notes; its two words stay, silent), the new tags' counters (ro112, ts111, xq439, pl439,
  xw439, dca439, dp113) and start-up lines, the unused xq439 helpers, ew439/ew2439 declarations. Kept in lean: error and
  fault lines, tr448f's one start line naming the module and layout, the fault record's contents (run only at a
  fault), the exit ladder's lines (an A/B stand-in). Result unit `d4aef734` (`8cc9c6db` before the B1 round-1 fix); both builds pass the checks and `check/undecl.py`; the
  lean has two unused statics (both from before the bake), the normal five (as before). Lean lines not blank after
  preprocessing: 17,911 before the slice, 17,347 after; normal 23,176 before, 22,408 after. `stderr` lines left in lean:
  27, every one either an error, a fault, the module line or older than exp 0439.
- `mkf6b.py <unit>` (after mkf7c.py; the top's decisions of 12-02 08:05 after B2's first F run, two compute ring
  timeouts at about 70 s and exit 137 with no fault record; reading in the notes, B2-reading.txt):
  - **The cycle** (part 6's note above was wrong where it mattered): the title thread waited, unbounded since 5a, for its
    flip; the flip's post sat in the title thread's completion queue behind a compute job; that job waited on the GPU for
    a label a later dcb of the title writes. A no-marks dcb's host replay, which writes the flip label, sat in the same
    queue. The 100 ms bound had broken this cycle (FL_CATCH's 25 bound hits).
  - **cs448 (part 6 for real):** with the ten-ring layout (pinned and XQ_ACB: compute jobs keep their waits on the GPU) a
    thread's completion queue is split into graphics and compute. A fence goes to its job's ring's queue, a post to the
    queue of the thread's last fence, and the EOP flip's post always to the graphics queue, behind the marker dcb, its
    replay and the decompress only. `BC5_0448_CQ_ONE=1` is the stand-in for the A/B. The stock path keeps one queue.
  - **ep448:** 5a's unbounded wait is for a flip whose post is queued (`g_ep448_queued`, from the post to the presenter's
    copy) and ends at the exit flag. A flip requested whose post is not queued yet keeps the bounded wait.
  - **ex448b (part 3):** served CPU waits end at the exit flag; a submit that has not returned within the kernel's own
    lockup timeout after the flag is named (thread id and name) in a fault record (exit 86); a fence that comes back with
    an error (the kernel reset its ring: -ECANCELED, -ETIME, -ENODEV, -EIO) ends the run through the fault record; the
    exit line prints in lean too.
  Result unit `06b21bad`, patch `e5ee0f48`. Checks: depth, dups, `check/undecl.py` (0), `check/declorder.py` (a name used
  before its column-0 declaration, new against the unit before: it found `g_ex448_tid` used in `pl439_gate` before its
  declaration in the first draft, fixed). Lean lines not blank: 17,418; normal 22,476.
  Listed for the next bake (the backend's lean form): the backend's diagnostic words are in the one archive that normal
  and lean link: `BC5_0439_FN_RECORD`, `VA_LOG`, `CC_CENSUS`, `CS_COUNT`, `REGTAB_DUMP`/`REGTAB_AT`/`REGTAB_MIN_DW`
  (cs0439.hpp), and uc439's backend half, refuted (`LABEL_UC`, `MTYPE`, `REL_DST_MEM`). Behind `BC5_0448_BE_PROBES` they
  leave the normal build too (one archive), unless a second archive is built for lean.
- `mkf6c.py <unit>` (after mkf6b.py; B2's second F run: exit 65 at 44 s, KytyPlus "compressed video-out read requires
  clean native GPU contents", no GPU line): what the one queue had given for free. The decompress job's callback (the
  surface's `plain`, read by VideoOut at the flip as its mark) went to the queue of the thread's last fence; now the
  graphics queue, before the flip. And the flip's post waited, with one queue, until every earlier job's fence had been
  processed (the texture cache's view of what the GPU wrote), compute jobs included. Now each compute ring has its own
  completion queue (a ring runs in order), and the flip's post first waits until each has processed every job the GPU
  has finished; it stops at a job the GPU has not finished (the first run's cycle). Tag cs448b; unit `ce3a7805`.
- `mkf6d.py <unit> <videoOut.cpp>` (after mkf6c.py; B2's third and fourth runs: F normal clean 240 s, F lean exit 65
  twice at a compressed present, F lean with `BC5_0448_CQ_ONE=1` a GPU hang like the first run). The flip, decompress
  and present paths of lean and normal differ only in diagnostics (preprocessed views compared): a race the lean's speed
  opens. Lean had no line about it; now a present about to hand the texture cache a compressed display surface prints
  one (fm448b, lean only, before the exit 65 it precedes), with `pending` added to `bc5_dc439_describe`. And the one
  queue cannot go with an unbounded flip wait (run 4), so `BC5_0448_CQ_ONE=1` now brings 5a's bound with it (ep448b).
  Unit `ef1111ec`, videoOut.cpp `a0fa044e`.
- `mkf6e.py <unit> <videoOut.cpp>` (after mkf6d.py; three lean runs of 10:08-10:18: one clean, one exit 65 with the new
  line "mark kept for this request 0, the latest state 1; last flipped index 2 seq 3937, mark 1", one GPU hang: a compute
  job at a wait on a label no submitted job writes).
  - fm448b: the mark VideoOut kept for a request was read at VideoOutSubmitFlip from the INDEX's state, one slot per
    index, which a later flip of the same index resets, and into which an earlier flip's decompress callback wrote its
    result whatever flip was current. Now each flip's outcome is recorded by its flip_seq; the callback touches the
    index's state only while it is still its flip; the flip's post hands its own outcome to VideoOut.
  - dca448: the decompress waited up to 2 s for one of 8 buffers and then fell back to drain(), which waits until every
    completion queue is empty, compute queues included, whose jobs may wait on the title's next dcb (the hang's shape).
    The buffers are now a pool that grows; the pinned path never waits or drains (the stock path keeps its drains).
  - pr448b: the present called bc5_dc439_plain(), which waits, with no bound since part 4, for the NEWEST flip of the
    surface's address (another flip); with its request's mark kept it no longer asks.
  Unit `cb9f388a`, videoOut.cpp `22494bfe`.
- `mkf6f.py <unit>` (after mkf6e.py; the lean series of 10:29-10:38: play clean in both runs, the second run's exit a GPU
  hang: at the gate a dcb waited on a per-frame counter in guest memory, 0x20000081c0, not a flip label, written by the
  title's next job, which the gate never let through; two acbs likewise). Part 3's exit as the console's queue teardown
  (tag ex448c), the top's decision: gate; wait for everything that can finish; only when every ring's oldest live job
  stands at an unmet memory wait and no host work can still run on a completion queue (a post in hand, or a post at the
  head of an idle queue), each such head's wait is released by writing the value it waits for (on the CPU and through
  a host GPU job on a free ring, tag ex113's form), once per (job, label, value); repeat until no job is left; no time
  bound. The stand-in for the OS ending a dying process's queues (amdgpu cannot preempt a waiting job without a ring
  reset), only after the gate, never in play; the exit line counts it and heads.txt says so. A wait whose writer is in
  flight and does not finish still ends in the fence timeout's record; a stuck CPU thread in its own (ex448b).
  Unit `05b5fa91`.
- `mkf6g.py <unit>` (after mkf6f.py; B4 of 11:24 stopped by its own rule: the runner's SIGTERM gave exit 143 on F, 0
  on bake 0448d): pl439's signal handler ended with 128 + the signal after the exit drain, while on the stock path the
  window library turns SIGTERM into a quit (exit 0). A requested end (SIGTERM, SIGINT) now ends with 0 after the drain,
  on both paths (tag ex448d). Unit `3ac8bbf4`.
- `mkf6h.py <unit> <videoOut.cpp>` (after mkf6g.py; B4 of 11:40: in the third title's normal run two compute rings
  stuck from about 41 s; our fence timeout started the fault path (the hang helper's quick dump at 11:36:01), the kernel
  reset the rings at 09, and at 10 the presenter, reading a surface whose decompress had failed in the reset, ended the
  run with the texture cache's exit 65 before the record was written). fp448: from a fence timeout or an error fence on
  the completion thread, and from the record's start, the presenter waits, so the record ends the run. gw448: the
  record names where the game thread waits and for how long (drain, wait_jobs, the compute-ring placement, 5a's
  flip-label waits); a compute job waiting on a label no submitted job writes means the game thread did not submit the
  writer, and the records so far could not say why. Unit `1cd86f35`, videoOut.cpp `8397ec88`.
- `mkf6i.py <unit>` (after mkf6h.py; B4 of 12:01: the first title (lean) hung with an acb at a wait on a label no
  submitted job writes, 83 s old; our 2-s fence timeout came 80 s late, so that compute queue's thread was held). Read:
  a post goes to the queue of the thread's last fence, and that class was never reset: after a submission that pushed
  no fence of its own, a dcb's host replay (a no-marks dcb's label writes and EOP events) went to the compute queue of
  the thread's last acb, behind a job that may wait on the GPU for the title's next dcb, and its CPU waits held that
  queue's thread. Tag cs448c: every submit_now starts with the graphics class; its own fence, if any, sets the class.
  Not confirmed by the record (it has no queue contents); the gw448 line of the play log says where the game thread
  was. Unit `b2d352b5`.
- `mkf6k.py <unit>` (after mkf6i.py; xk448 reverted: the hang's label lies on a writable mapping of the title's
  memory). The first title's t-runner hang of 11:56 printed "the game thread is in none of the named waits": the list
  held four of our waits. gw448b adds the title's wait for its GPU event queue (kevent on /dev/gc: the EOP events the
  host fires from its completion queues; any title thread, its own slot), sync_mappings, direct_sync_one, chain_flush,
  a soft-CP wait served on the CPU and submit_now. The record's line only. Unit `ee3dbaa5`.
- `mkf6l.py <unit>` (after mkf6k.py; the first title's 13:20 stop: a gfx job of the bc5-ring thread, the doorbell
  consumer of the title's ring path, never completed at 12.98 GiB gtt and ~270 MiB free). gw448 kept one slot for "the
  game thread" taken as on_game_thread() (t_cq == 0), which the completion threads also satisfy and the bc5-ring thread
  does not. Tag gw448c: one slot per thread (32; id and name in the record); the fault's lines list every thread in a
  named wait. Unit `5cd18639`.
