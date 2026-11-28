# 0448: the private kit of exp 0439, read as a candidate for porting (2026-11-28)

**Status: reading only.** No box access, no build. The kit exists here only as its patch scripts
(`experiments/0439-third-title/k439/mk*.py` on that experiment's branch: 89 scripts, about 18,600 lines, the inserted
C++ as string literals); the finished source of a private build was not available. `script:n` below is a line of a
script. `AGC:n` is the tree of this audit's README (series + the withdrawn 0004; subtract 29 above line 1400).
Evidence marks as in the README: `v` read by this session, `s` by a sub-agent only, `u` unverified.

## The questions (the top session, 11-28)

1. Which kit paths submit without per-packet marks?
2. What do they cost per frame on stock? Like for like (third title, Performance, stock, lean, same harness, boot and
   save): private lean 20.65 / 20.79 flips/s, median 49.99 ms, the title's main thread 56 % busy; shared lean 25.99 /
   25.93, median 33.35 ms, 90 % busy. The render size of the shared run is not known yet.
3. Which of them does the marks fix make unnecessary?

## The recipe

- **Base:** the stage-1 shared tree (the series 0001-0003). **priv113** = 66 scripts plus one backend patch, in a fixed
  order (`prep439f.sh`, then `slot439cs.sh:56-67`); priv114 adds 2, priv115 adds 1. The maintainer's test shortcut pins
  priv113's lean build. (s)
- **20 scripts are in no current build** (superseded by the shared tree, old diagnostics, helpers). (s)
- **Words the harness passes on stock** (`zlb439.sh:30`, v): `BC5_0443_PIN=1`, `BC5_0439_XQ_GFX=1`, `XQ_ACB=1`,
  `XQ_RING=1`, `RR_RECORD=1`, `LABEL_UC=0`, `BC5_0439_EOP_FLIP=1`, `BC5_DIRECT_EAGER_GPU_WRITE=1`,
  `BC5_0439_VA_DEFER=3`; from its inner runner also `BC5_0439_PIECE_WAITS=1`, `BC5_0439_PASS_CONTEXT_CONTROL=1` and the
  words the shared defaults already set (s). `BC5_0439_REPLAY_HOST_ONLY=1` is passed only by the test shortcut's own
  launcher, not by this harness (s). `BC5_0439_TS_KEEP` is on unless "0" in the build itself (`mkts112.py:41-46`, v).
- Whether the shared-lean run of the comparison got the same words is unverified; the kit's own words mean nothing to
  the shared binary.

## Answer 1: no kit path submits without marks; one kit path sets off the shared tree's loss every frame

- **By the scripts' text, the kit does not change how marks are made.** Of the 89 scripts only one writes a mark
  (`mkxq439.py:147`, a mark FOR a wait kept on the GPU, pinned rings only) and two read `t_gpu_done.empty()` for the
  census (`mkp109.py:139`, `mka109.py:126, 130`) (v). The rules built on empty marks are `mkts111.py:55` and
  `mkts112.py:116` (s).
- **The loss is the shared tree's own** (README, row A0, point 4): at a moment when a chain slot posts the replays it
  holds, it clears all its marks, and a buffer whose replay is pushed afterwards is replayed with none.
- **The kit's EOP flip reaches that moment once per frame.** `ef_run_due` runs when a title thread's submit returns,
  after the slot's guard, and calls `chain_flush(1)` so that the marker's job reaches the kernel before the flip
  (`mkef439.py:162-185`, v). That flush submits the held chain; the slot then posts the replays of the frame's earlier
  buffers and clears its marks (AGC:7319-7323, 7245-7258, v); the marker buffer's own replay is pushed only after
  `Direct::submit` returns (AGC:16244-16246, v) and goes out with empty marks. Needed: at least one earlier buffer of
  the frame still held in the same chain. With none held, the slot returns before clearing (AGC:7246) and the marks
  survive.
- **It fits the record:** "a dcb replay with no GPU marks ... one per frame" (exp 0439 README 5441) and 63 of 126 dcb
  replays per 10 s without marks on stock (its bake record). It is **not verified in a run**; the count that settles it
  is one private normal run with `BC5_0439_EOP_FLIP=0` (the census is already in that build): the no-marks dcb replays
  should fall to the shared tree's level.
- **Two more places where a marks vector misleads** (s): the flip's decompress job is submitted with no chain, so its
  host buffer's mark entry stays in the thread's vector and joins the next title buffer's marks (shared code too): a
  vector can be non-empty and cover nothing. And the host-cut form (`mkxh439.py`, word `BC5_0439_XQ_HOST`, off in every
  harness) keys marks to host copies while the replay is of the guest buffer.

## Answer 2: what runs in the private lean on stock, and where the title's thread can wait

**Inert on stock in lean** (s; the kit's README agrees: stock lean 15.94 against 15.99 fps before and after the
placement code): every XQ path (`mkp443.py:86-103` takes `XQ_GFX` / `XQ_ACB` out of the environment when the module is
not the pinned one, v), the ring rule, the lean placement, job record and F4 gate (all behind "pinned and XQ"), the
watchdog, SERIAL, RR_RECORD, the censuses, the exit drain's ladder (armed only when pinned), the present's wait for the
decompress (never pending without the asynchronous decompress).

**Active on stock, by likely cost:**

| # | Path | Evidence | What it does to a frame on stock | Class |
|---|---|---|---|---|
| 1 | The EOP flip completed on the title's thread | `mkef439.py:162-185` (v); the word is not gated on the pinned layout (`mkef439.py:48`, v) | When the marker buffer's submit returns, the title's thread flushes its chain and runs the whole old flip, whose decompress waits twice for the completion queues to empty (the shared flip's two drains): the thread now waits for the frame's LAST and largest GPU job, where the shared layout drains one buffer earlier and overlaps that job with the next frame's CPU work. The record measured this form once: about 12 against 22 flips/s (exp 0439 README 4781-4786) | Console order, carried out by a host stand-in |
| 2 | The marker buffer's replay with no marks (Answer 1) | as above | The frame's heaviest dcb is executed again by the CPU: its waits (8 ms each on the first completion queue, then "continuing"), its writes. Without `REPLAY_HOST_ONLY` (this harness) the waits are all served. (Corrected below: the replay is pushed after the flip's drains of its own frame, so it is the NEXT frame's drain that waits for it) | The shared tree's defect, set off by row 1 |
| 3 | `TS_KEEP` (on by default) | `mkts112.py:41-46` (v) | Not a wait: the title sees the GPU's own times and runs its dynamic resolution (2432x1368 to 2560x1440 in the record) where the shared build's false times hold it at 1920x1080. More pixels, the same CPU work: fewer flips and an idler thread. **Until the shared run's render size is read, the two figures are not like for like** | Console behaviour (the GPU is the only writer of its clock), on the wrong condition |
| 4 | Flip-label waits served by polling | `mkvl439.py:78-97`, `mkfl439.py:107-139`, `mkew2439.py:42-53` (s) | 50-us sleeps up to 100 ms on the submitting thread, then the host clears the label. With row 1 the buffer's pending count is released one dcb and a drain later, so the window "pending and label set" is longer than in the shared tree. Whether the run sat in these loops: counters exist in the normal build only | Host stand-in (a time bound and a CPU label write) |
| 5 | `VA_DEFER=3` | `mkvd439be.py:27-205` (s) | Unmaps are kept and issued inside the next submit, under the backend's mutex, on the submitting thread; a map over a kept unmap becomes a REPLACE and forces the full BO list on the next submit. The record's own trace: jobs held behind the page-table clear, median 0.87 ms, up to 26 ms | Layout code for the patched kernel; on stock it only moves the cost |
| 6 | A busy probe in every shared mapping, no word | `mkvd439be.py` about line 530 (s) | Up to 1 + the ring count fence queries under the device mutex per mapping, only to bump a counter | Diagnostic in lean |
| 7 | The acb record and the CPU-write ring, no word | `mka109.py`, `mkcw107.py` (s) | One global mutex per acb submit, fence, doorbell move and replay, with a 512-entry walk per replay; per CPU write an atomic, a clock read, a thread-name call | Diagnostics in lean |
| 8 | `PIECE_WAITS=1`, backend half | `pw439patch.py` (s) | A piece's filter loses the root's drop and keep lists: another packet set reaches the GPU in pieces than in the shared build | Fix candidate, effect on stock unmeasured |

**Reading.** Rows 1 and 2 together are the first suspect for "56 % busy against 90 %": a thread parked at the end of
the frame until the GPU's last job and its CPU replay are done fits a median that moves from two vblanks to three.
Row 3 says the comparison may not be equal in pixels. None of this was measured here.

**The runs that separate them** (no build; the private lean and normal already on the box; stock; Performance; the
same harness with one word changed per arm, order control / arm / arm / control):

| Arm | Change | If the suspect is right |
|---|---|---|
| a | `BC5_0439_EOP_FLIP=0` | lean: the median returns towards 33 ms and the main thread's busy share rises; normal: no-marks dcb replays per 10 s fall to the shared level |
| b | `BC5_0439_TS_KEEP=0` | the title drops to its fixed 1920x1080 and gains flips: the size of row 3 alone |
| c | `BC5_0439_VA_DEFER` unset | the size of row 5 |
| d | one normal run of each build | the render size (the colour-target lines), so that every figure above can be read per pixel |

## Answer 3: what the marks fix makes unnecessary

The fix meant here: the slot keeps the marks of the buffer just submitted (README row A0, point 4), the failed flag
covers every replay of a failed job (point 3), a fence failure becomes a fault record (point 2).

| Becomes unnecessary | Why |
|---|---|
| `TS_KEEP` as a rule and a word | A timestamp release the GPU ran is a marked packet and is skipped like any other; one the filter took off the GPU is unmarked and is the CPU's to write |
| `REPLAY_HOST_ONLY`, `REPLAY_OBSERVE`, the constant guest-address bound | The same: with the right marks the replay skips exactly what the GPU did |
| The censuses that tried to tell the empty-mark populations apart (ts110-115, the replay census) | Nothing left to tell apart; one per-cause counter in the normal build remains |
| The exit drain's "no fault path once the exit flag is set" and the 2-s and 1-s escapes (placement, the present's wait, the flip with no marker) | Each becomes "record and end" |
| The watchdog's label release as a way to survive | The record replaces the recovery |

**Needs the fix before it may be ported:** the waits kept on the GPU (`XQ_GFX`, `XQ_ACB`, the piece rule). With a slot
that clears marks, the replay serves a cross-queue wait on the CPU behind the GPU.

**Independent of the fix:** the pinned layout's ordering (pin test, ring rule, placement, F4 gate, job record), the
asynchronous decompress, `VA_DEFER`, the EOP flip's order itself.

## Verdicts for porting

| Path (last script) | Verdict | What must change, or why not | Proof |
|---|---|---|---|
| The pin test and ring count (`mkp443.py`) | port as it is | One run-time host test, no title key; the environment scrub becomes a test inside each path | The stock builds unchanged by it (lean A/B) |
| F4 gate and the lean job record (`mkxw439.py`, `mkpl439.py`) | port as it is, with the pinned layout | It observes and removes a real dependency cycle. Decide whether a per-submit buffer copy in lean fits "no diagnostics in lean": it is the fault record's content | A provoked fence failure on the test module names the head and its wait |
| One chain walk per submit (`mkc105b.py`) | port as it is, only with code that adds walks | The shared tree has two walks in all: alone it caches almost nothing | Normal: cache hits checked, 0 mismatches |
| The small library fixes: APR result order, pad touch and time, video decoder sizes and fill, the window title (`mkap439`, `mktc439`, `mkvd439`, `mkvf439`, `mkwt439`) | port as they are | Universal, on by default, no title key (s; not read by this session) | One smoke per title; the film of the third title |
| Waits kept on the GPU (`mkxq439.py:99-158, 517-527`) | port after change | After the marks fix; pinned rings only (the stock path stays the host's) | Pinned: soft-CP timeouts 0, no CPU-served cross-queue wait in the census |
| Lean placement (`mkpl439.py:146-200`) | port after change | The 2-s bound becomes a fault record; the 20-us poll under one mutex becomes a condition wait | Pinned lean series: placements at the bound = 0 |
| The EOP flip (`mkef439.py`, `mkew3439.py`) | port after change | The flip's work leaves the title's thread: the decompress as a GPU job behind the marker's job, post, copy and clear behind that job's fence; no 1-s fallback; no 100-ms bound and forced clear; the same rule for the chained-piece wait, which no script covers today (s); the end-of-submit flush must not set off the marks loss | First and third titles, lean: flips/s, median, main-thread share; normal: no-marker 0, bound endings 0, forced clears 0. It must not repeat the halving |
| The asynchronous decompress and the present's order (`mkxw439.py:492-554`, `mkdp113.py`) | port after change, as one unit with the EOP flip | The present ordered behind the decompress job's fence in place of a 2-s wait; a failed decompress is a fault record; no stale mark entry from the host buffer | Third title, three modes: exit 65 count 0 |
| Flip labels in GPU-visible memory (`mkvl439.py:31-66`) | port after change | Only with the EOP flip (else the old cycle); the host's clear must go through the GPU | Against the served form: forced clears 0, ring timeouts 0 |
| `VA_DEFER=3` (`mkvd439be.py`) | port after change | Only together with the kernel's in-place REPLACE; without its busy probes in lean | Arm c above first |
| The exit drain and its ladder (`mkpl439d.py`, `mkpl439e.py`, `mkex113.py`) | do not port | A recovery: the host writes label values the title's jobs should write, from the CPU and through a host job, with 3-s and 5-s bounds, and switches the fault record off while it runs | The faithful exit instead: stop new submits, wait for the fences, a job still standing is a fault record |
| `TS_KEEP`, `REPLAY_HOST_ONLY`, `REPLAY_OBSERVE` (`mkts111.py`, `mkts112.py`, `mkro110.py`) | do not port in this form | Keyed on "empty marks means the GPU ran it"; the marks fix replaces them | With the fix: the title's render sizes move (dynamic resolution), soft-CP timeouts 0 |
| The host-side order (`mkxh439.py`, `mkxc439.py`, `mkxo439.py`, `mkxi439.py`) | do not port | A host stand-in for the GPU's wait; it breaks marks; superseded | - |
| Watchdog releases, the chained-piece mode 3 hook, the pending-wait form with a settable bound (`mkxq439.py:367-569`, `mkpw439.py`, `mkfl439.py`) | do not port | CPU label writes, a wait dropped on lock contention, a tunable time bound | - |
| The refuted words (`mkuc439`, `mkrm106`, `mkrp107`, `mkmt107`) | do not port; delete from the kit's builds | Refuted in the record, yet compiled into every private build with a test per submit, per mapping or per release | - |
| Diagnostics (censuses, timelines, catchers, records, dumps: about 25 scripts) | stay in the kit, normal build | Eleven of them leave code in the private LEAN build (list below) | - |

## Other findings

- **The private lean build carries diagnostics** (s): the CPU-write ring, the acb record, the mapping busy probe and
  the busy test before every plain unmap, the VA log's line store, the submit record's test, the piece counters with a
  line every 4,096 pieces, the state-stack counters per GFX submit, the decompress timers and their lines, the
  flip-label counters, a mutex on every CPU wait of a marked replay. The maintainer's test shortcut runs this build.
- **Title-keyed or learned code in the live recipe:** none found in code. One hard-coded address range of one title's
  view sits in a log line (`mkdt439.py:700, 703`, off by default). No file from an earlier run is read back. (s)
- **Two universal questions the kit raises for the shared tree,** beyond the marks: the flip's decompress leaves a mark
  entry that belongs to no title buffer (shared code), and the EOP flip's stream-order rule is not implemented for the
  chained-piece waits, where the third title's flip-label waits are. (s)

## Limits

- Only the scripts were read, not a finished source: anything that depends on the order of patches is unverified.
- Answer 1's mechanism is read from code. The EOP-flip arm (a) decides it.
- The per-frame costs are not measured; the table ranks by reading.
- This session read `mkef439.py:160-186`, `mkp443.py:86-104`, `mkts112.py:41-46`, `zlb439.sh:30` and the mark-related
  lines of all scripts; the rest is three sub-agents' reading.

## Re-check against the finished source (2026-11-28, after the first commit of this file)

The top session put priv113's finished sources beside the checkouts (41 files; the main unit has 25,144 lines, md5
`9f7ec3c3`, the build of the test shortcut). `P:n` is a line of that unit. Read by this session:

| Row | Result | Evidence |
|---|---|---|
| Answer 1: the flip arm runs after the slot's guard and flushes the chain | **confirmed in the finished source.** `EfAtEnd` is declared before the slot's guard in `Direct::submit`, so it is destroyed after it; `ef_run_due` calls `chain_flush(1)`; the slot's post clears its marks | P:15816, 15820; P:15608-15632 (the flush at 15621); P:10940-10953 |
| The word is not gated on the pinned layout | **confirmed**, with one more condition: it needs `BC5_DIRECT_FLIP_DEFER` on and the asynchronous mode, both true in the harness's run environment | P:15492-15500 |
| On stock the completion runs the old flip with its drains on the title's thread | **confirmed.** The completion calls the flip entry again; the decompress without drains exists only on pinned rings; otherwise two drains (a third in one branch) | P:24811, 24818; P:23462-23467; drains at P:23666, 23672, 23679 |
| Row 2, "the drains of row 1 wait for that replay" | **corrected.** The marker buffer's replay is pushed after `Direct::submit` returns, that is after the flip's drains of its own frame. The drains wait for the marker's GPU job and for the earlier replays; the marker's own no-marks replay then runs on the completion queue beside the next frame, and the next frame's drain waits for whatever is left of it | P:15616-15631 against the push after the submit's return (the shared form, AGC:16244-16246) |
| The acb record's global mutex is in lean | **confirmed**: no lean guard around it | P:822-851 |
| The backend has no lean form; the busy probes are in it | **confirmed**: 0 occurrences of the lean macro in the private backend unit; the probe at six sites | the private `direct.cpp`: 390, 477, 520, 523, 946, 1088, 1135 |
| `TS_KEEP` on by default, the XQ scrub on stock | not re-read in the finished source (read in the scripts) | - |

Nothing in the re-check changes a verdict. Row 2's cost is smaller per frame than first written (it does not sit
inside the same frame's drain) and overlaps the next frame instead.

## Review of exp 0439's marks fix for the shared tree (its `sf439` directory, commit `e99f42e8`)

Read: `mksf439.py`, `include/bc5/sf439.hpp`, `NOTE.md`. Not built, not run (the note says so too).

| # | Remark | Why | Suggestion |
|---|---|---|---|
| 1 | **The guard fix closes the main path, not every path to the same clear.** The slot's marks are cleared by `chain_post_soft_locked` wherever it is called: the guard (fixed), the chain's submit itself (AGC:7323), `chain_end` (AGC:7520), the two pushes (AGC:7418, 7427) | A chain left open by `Direct::submit` can be submitted by another thread (the 2000-us hold watchdog, a flush of all chains at an observe point or a flip) in the few instructions between the owner's return and its push. That foreign submit posts the earlier replays and clears the marks at AGC:7323; the owner's push then goes out empty. The new flag is thread-local to the owner, so the foreign thread cannot see it. Rare, but the same defect | Put the condition where the clear is: a slot field "the owner has a submitted buffer whose replay is not pushed yet", set and cleared under the slot's mutex, tested inside `chain_post_soft_locked` (or before each of its five calls). Or keep marks per buffer and clear only those of the replays posted |
| 2 | **The same hole on the owner's own thread when the EOP flip is ported.** The kit's end-of-submit `chain_flush` runs after the guard and before the push, and reaches AGC:7323, which does not test the new flag | It is how the private kit loses the marker buffer's marks every frame (this file, Answer 1) | The fix of remark 1 covers it; a test at AGC:7323 on the thread-local flag would cover this case alone |
| 3 | **With claim 2's fix on, claim 3's branch cannot run.** A failed fence ends the game, a timeout ends it, and the only other source of `failed`, a job queued on a device that is gone, needs the reopen that the fault record made unreachable (README row C1) | Two words and a state machine for a case that cannot occur by default; and when it is forced on (`SF_FENCE=0`), "sticky until the next fence after a post" marks too much: replays posted late, behind a later job's fence, inherit the earlier job's failure and are executed in full behind the GPU, or the reverse | Keep claim 2 as the fix; let claim 3's word go after its one round, or tie `failed` to the job (the fence's sequence number carried by its posts) |
| 4 | The census's cover test (a mark entry whose range holds this buffer) is the right test and answers "non-empty and covering nothing" | - | Also count, for the same replay, a vector that is non-empty and does not cover: it sizes the stale entry of the flip's decompress job |
| 5 | A counter and a store reach the lean build (`g_sf439_early`, `t_sf439_why = 0`) | Small, but the lean build carries no census | Under the normal build's guard |
| 6 | The exemption of the cancelled code in claim 2 | That code is produced only after a reopen, which cannot happen | Harmless; a comment that it is unreachable, or remove it with README row C1 |

**What the census should show if the reading is right:** on the second title, "chain posts of GPU-run buffers" near
the 23-31 per 10 s of exp 0439's earlier census with `BC5_0439_SF_GUARD=0`, and 0 with the fix; any remainder with the
fix on is remark 1's window.

## The four arms, measured (2026-11-28; exp 0439's runs, relayed by the top session; not this session's measurement)

Private lean `1fcd9d27`, stock, the third title in Performance, order control / arm / arm / control:

| Arm | Arm, flips/s | Control, flips/s | Main thread busy | Main colour target (the arm's normal run) |
|---|---|---|---|---|
| `BC5_0439_EOP_FLIP=0` | 24.35 / 23.20 | 21.17 / 20.16 | 87 % against 55 % | 1920x1080 against the control's 2432x1368 |
| `BC5_0439_TS_KEEP=0` | 20.03 / 20.72 | 19.24 / 21.11 | not given | not given |
| `BC5_0439_VA_DEFER=0` | 20.87 / 20.86 | 19.63 / 21.06 | not given | not given |

**What this corrects above.**

- **"The kit costs a fifth on stock" is withdrawn as a cost.** The EOP-flip word is the only one of the three that moves
  the figure, and it moves the title's resolution with it: with the word the title draws 2432x1368 (about 60 % more
  pixels than 1920x1080) at about 13 to 20 % fewer flips. The private build is not slower at equal work; it is asked
  for more work.
- **Answer 2's suspect is confirmed as the mover, not as a wait.** Rows 1 and 2 named the EOP flip and the marker
  buffer's no-marks replay as the first suspect, and the arm confirms that word. But a main thread that is 55 % busy
  is equally what a GPU-bound frame at a higher resolution looks like, so the figures do not show that the thread sits
  in the flip's drains. The "thread parked at the end of the frame" reading stays unproven.
- **Row 3 is not confirmed in the form written.** Turning `TS_KEEP` off moved nothing within the spread, and the
  resolution followed the EOP-flip word, not this one. The link the code suggests: with the EOP flip the marker buffer
  is replayed with no marks every frame (Answer 1), and only such replays fall under `TS_KEEP`; without the EOP flip
  the marks survive, the rule has nothing to act on, and the title is back at the fixed 1920x1080. Which timestamps the
  title read in each arm (the GPU's, the host clock's, none) is not known from these figures; the normal runs'
  timestamp lines decide it. Unverified.
- **Row 5 is not a cost on stock** within the spread (`VA_DEFER` off: no gain).
- **What is left against the shared lean (25.99 / 25.93):** at 1920x1080 the private build gives 23.2 to 24.4. If the
  shared run also drew 1920x1080 (not read yet), the remainder is about 2 flips/s, for rows 4 and 6 to 8 (the polled
  flip-label waits and the diagnostics the private lean carries).

**A consequence for the marks fix on the shared tree.** If the reading above holds, keeping the marks changes which
timestamps a title sees, and through them its resolution, on any title that sizes its frames by GPU time. The first
title does, and it runs with the host's timestamp scale of 1.70 (README, the correction of row A14): its result under
the marks fix (about 2 flips/s lower, with single long frames) should be read beside its main colour target's size with
and without the fix before it is called a regression. The long single frames were seen at that title's save load on
both builds before (exp 0439's record of 11-27 evening); whether these are the same frames is for the run's times.

## The dry run that printed one third-title line (the unit, 2026-11-28)

- **Cause, from the runner's text:** exp 0439's runners name a run's directory by arm, index and the clock's minute.
  The census calls the runner once per third-title mode, each call with one arm, so in a dry run both calls fall in
  the same minute and get the same directory: one line, twice.
- **It is more than a shared line.** In a real series the same happens whenever an invocation ends within the minute it
  began (a run that dies at once): the next invocation with the same first arm reuses the directory, starts from the
  dead run's save copy in place of a fresh one, and mixes its frame logs. A healthy run lasts at least 180 s, so the
  unit that ran on 11-28 (md5 `90aa3250`) is affected only after an early death; such a row shows an early end in the
  table.
- **Fix in the unit** (md5 changes): no invocation starts in the clock minute the one before it started in. The
  runners are exp 0439's and are not edited; the durable fix is a unique tag there (seconds, or a counter).
