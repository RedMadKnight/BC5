# 0448, group E: the stock unit's first run (2026-11-28, run by the top session)

`kit/ck0448.sh all` (md5 `90aa3250`), boot `470a1351`, stock kernel, shared lean `17cfa2a2`, shared normal `36e5233f`,
90 GB free. The raw table and the run log are kept beside the checkouts (private: the table holds box paths).
Row numbers (A9, B17, ...) are those of `README.md`.

## Census (normal build, counts from each run's journal and log)

| Counter | First title (60-fps cap, timestamp scale 1.70), 200 s | Second title (60-fps mode, RT on), 480 s | Third title, Performance, 180 s | Third title, Ray Tracing, 180 s |
|---|---|---|---|---|
| Soft-CP waits timed out | 0 | 1 (marks set, kind "?") | 310 (all marks set, all dcb) | 237 (all marks set, all dcb) |
| Replays in full after a failed submission | 0 | 0 | 0 | 0 |
| Submits FAILED / timed out / REFUSED | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| CPU-served dcb waits that ended unmet ("cpu-wait" lines: given up, cycle, timeout) | 0 | 0 | 0 | 0 |
| Head piece sent ahead of a wait | 0 | 0 | 0 | 0 |
| Cycle broken | 0 | 0 | 0 | 0 |
| Two-ring lines (first 40 splits, then 1 in 1,024 waits) | 41 | 25 | 0 | 0 |
| F16 / F18 lines (the first 64 waits, then only bound endings) | 0 / 0 | 0 / 2 | 0 / 0 | 0 / 0 |
| Flip-label lines, top level | 7 | 7,896 | 0 | 0 |
| Flip-label lines, chained pieces (1 in 1,024 waits) | 0 | 0 | 5 | 4 |
| `-EFAULT` resync | 0 | 0 | 0 | 0 |
| Slow posts (100 ms or more) | 0 | 1 | 0 | 0 |
| The ring gate's 10-s release | 0 | 0 | 0 | 0 |

All four runs ended with exit 0 at their bound; no GPU kernel line during the census.

**How to read the line counts** (from the code; `AGC:n` in the live tree's numbering):

- "cpu-wait", "cycle broken", the resync, the failed-submission replay and the 10-s release print on every event
  (AGC:9951, 9916, 15835, 7222, 1524): 0 means the branch did not run.
- "went ahead" prints its first 100 (AGC:9940-9942): 0 means the split-and-wait-again path did not run.
- The top-level flip-label count mixes two lines: "still set at the wait: cleared", printed on every event
  (AGC:9712-9714), and "waited for a queued flip", printed 1 time in 1,024 (AGC:9704-9706). The table does not split
  them; the journal does.
- F18's two lines are among the first 64 waits, which are always printed; whether either ended at the 50-ms bound is
  in the line's text, not in this table.

## Which counters name a bound that could go, and what each needs

| Counter | Reading | The bound or stand-in behind it | What removal needs | Row |
|---|---|---|---|---|
| Third title: 310 and 237 timed-out soft-CP waits, all in dcb replays WITH marks | A wait the filter took off the GPU is unmarked, so the replay runs it again after the job's fence, when nothing it waits for can come from that job; it runs to its 8-ms bound and "continues". About 1.7 per second in Performance: about 2.5 s of the first completion queue's time in 180 s, and every flip's drain waits behind it | The soft CP's wait bound (8 ms on the first completion queue, 2 s elsewhere) | A build in which a replay never waits: a wait is either the GPU's (marked) or was decided by the host before the submit. Proof: this counter at 0, pictures and flips unchanged on three titles, lean A/B. No kernel dependency: it is right on stock | A9 |
| Second title: 7,896 top-level flip-label lines in 480 s (about 16 a second) | By the code these are almost all "still set at the wait: cleared": this title's launcher turns the deferred flip off, so no flip is pending at the wait, the bounded poll is skipped, and the host clears the label from the CPU at once, about every other frame. To confirm: count the two line texts in the capture (no run) | Not a time bound here: a CPU write of a label standing in for the flip's own completion | The flip completes at its marker and resets its label itself (the end-of-pipe flip, with the label reset behind the copy); then the forced clear must count 0 on this title. Until then the clear is what keeps the title moving: not removable alone | A11, A13 |
| First title: 7 top-level flip-label lines | With the deferred flip on, mostly the 1-in-1,024 "waited" line: of the order of 7,000 waits served by the 50-us poll in 200 s; the split by text decides | The 100-ms poll for a queued flip | The same port as above | A11 |
| Third title: 5 and 4 piece lines (1 in 1,024) | About 5,000 chained-piece flip-label waits served on the CPU per 180 s, as the record of 11-25 found | The 100-ms poll and forced clear in pieces | The same port, extended to pieces | A11 |
| CPU-served dcb waits unmet: 0; head piece ahead: 0; cycle broken: 0 (all four runs) | The game thread's 8-ms give-up, the 40-poll cycle break and the split-and-wait-again path did not run once in 1,040 s over three titles | Three "go on without it" branches (AGC:9902-9968 in the live numbering) | These are the first bounds that can go by the rule "count is zero": in a build they become a fault record ("a wait nobody serves") in place of going on. Before that, the same count on the second title's fight route and on a long play of each title | A10 |
| The ring gate's 10-s release: 0 | Never ran | A recovery branch | The same: a fault record in its place, in the same build | A15 |
| `-EFAULT` resync: 0 | Never ran | A retry from the user-pointer era | The same: a refused submission already ends with a record; the retry in front of it can go | A short list |
| F16 0, F18 2 (second title) | The cross-queue fix's long waits are rare; whether a 50-ms bound was reached is in the two lines' text | Two 50-ms bounds | Read the two lines; if neither ended at the bound, count again on the fight route before proposing anything | A12 |
| Two-ring lines 41 and 25 | The two-ring wait path is in use on the first and second titles | None: it is the path that keeps waits for the GPU | Needed | - |
| Failed-submission replays, FAILED, REFUSED: 0 | The second and third titles' empty-mark replays are not failed submissions | - | Confirms README row A0's point 4 as the source (exp 0439's marks fix) | A0 |

## Pack: `BC5_DIRECT_CS_PREFIX=0` + `BC5_DIRECT_DMA_SYNC_LABEL=0` as one arm

| Title | Runs | Result |
|---|---|---|
| First (60-fps cap) | control, arm, arm, control (lean), arm (normal) | All five ended with exit 0. Control 58.12 flips/s in the first run; the other runs' figures were cut off by the table's line length (fixed in the unit) and are in the runs' own logs on the box |
| Second (60-fps mode, RT on) | warm-up and control 29.79, arm 31.26, arm: **hung at 379.6 s** | A compute ring timeout (its reset succeeded), then a GFX ring timeout whose reset failed; the watcher rebooted the box. Fault record of 11:50:44: a submission timed out after 2 s, no fault address. The series ended there |
| Third | not run | - |

**(Withdrawn on 2026-11-29, see the correction at the end of this file.)** **Verdict for rows B17 and B18:** the pair is **not removable as a pair** on the second title: one hang in two arm
runs, none in the two control runs of the series. Two runs each is a small count, and this title has rare hangs of its
own (README section D, row 29), so the hang is a strong reason to keep at least one of the two words, not a proof of
which. The bisect (`ck0448.sh one <WORD>=0`, the second title) can reboot the box: it is the top session's to schedule
and is not a cheap run. Rows B17 and B18 change from "redundant" to "needed, at least one of them; which one is open".

## What changes in the audit's counts

- Section B: redundant 12 becomes 10; needed 0 becomes 2 (B17, B18).
- Section A: row A10's three branches and row A15's release move from "suspect" to "count zero on three titles: first
  candidates for a fault record in place of going on".
- Row A9 gets its size: 310 and 237 per 180 s on the third title, 0 to 1 on the other two.

## Limits

- One run per title and mode. A zero is a zero for that route and length.
- The second title's count of flip-label lines is not split by text here.
- The unit that ran had the directory-naming weakness described in `KIT-AUDIT.md`; no run of this series ended early
  before another began in the same minute (every run reached its bound or the hang ended the series).

## Correction (2026-11-29): the pack's verdict is withdrawn; rows B17 and B18 are "unknown"

**What happened:** the second title hung a second time, without the arm. Record `20261129-000042`: the private
normal build of the seams chain (`a604404c`; its text is the dead-code cut 1's, the seams cut is lean only), stock
words (`BC5_DIRECT_CS_PREFIX=1`, `BC5_DIRECT_DMA_SYNC_LABEL=1`), 432.4 s after the start; then the kernel's GFX ring
timeout, a failed reset and the watcher's reboot. The record of the arm's hang is `20261128-115044` (the shared lean
`17cfa2a2` with both words 0, 379.6 s).

**Rows B17 and B18: unknown.** A hang of the same shape occurs without the arm; base rate 2 hangs in about 35
second-title runs of 480 s on 2026-11-28. One hang in two arm runs is inside that rate, so the pack run shows neither
that the two words are needed nor that they are removable. Section B's counts go back: needed 2 becomes 0, and the
two rows are counted as unknown, not as redundant.

### The two records side by side

| | `20261128-115044` | `20261129-000042` |
|---|---|---|
| Build | shared lean `17cfa2a2` | private normal `a604404c` (cut 1's text) |
| The two words | both 0 (the arm) | both 1 (stock) |
| Diagnostics | none (lean) | the normal run's: frame profile, timing, timeout probe, journal |
| The host's line | a submission timed out after 2 s, rc 0, no fault address | the same words |
| When | 379.6 s | 432.4 s |
| Pinned memory, mappings | 11,800 MiB in 82 buffers; 29,798 | 11,808 MiB in 93 buffers; 29,884 |
| Memory left; pressure (full, 10 s) | 1.03 GB available; 7.0 % | 0.87 GB available; 4.7 % |
| Journal | none: which job, ring and label is not known | below |

**What the second record's journal says:**

- The submission that timed out is a dcb on the GFX ring: #425487, 7,552 dwords, 2,008 ms in its fence. Its own four
  waits were all met.
- The probe dumped one more job with it: acb #425495 (991 dwords). Its first packet is a wait for label
  `0x12004b53c8` to be 0; the label held a non-zero value and the wait was **not met** at the timeout. None of that
  acb's label writes had happened.
- The host's last decisions for that label, every frame before and at the end: the acb's first piece "met at the
  gate", its second piece "kept for the GPU; writer in flight 0; in an open chain 0". So the wait was handed to the
  GPU while the host knew of no job that would write the label.
- What this does not tell: why the dcb's fence did not complete (its waits were met; the kernel named the GFX ring),
  and which job was to write that label. The capture on the box holds the two dumped buffers.

**The same hang or two?** Not established. The shared part is the host's symptom line, which any hang without a page
fault gives, and the circumstances: the same title and route, late in the run, memory nearly exhausted. The first
record has no journal, so the job, the ring and the label cannot be compared. What could compare them: the kernel's
device dump of each hang, if both were saved (the ring and the buffer position the command processor stopped at).

**Does anything tie the second to the dead-code cut 1 or the seams cut?**

- The seams cut: no. It is under the lean guard; the normal view of the patched unit equals the unit before it line
  for line, and the normal binary's text is equal in size to the cut-1 build's (19,264,479).
- Cut 1: nothing in the record points at it, and its edits do not touch the code the record shows. Read again in
  the diff: in live submit and wait code cut 1 changed only (a) three readers of ignored words to the constant they
  already returned with the word unset (the compute ring index, the prefix mode, the 8 ms soft wait), none of which
  is in this run's environment; (b) the removal of a label-reset check call whose gate was a constant false, and of
  its count in a structure; (c) the block of dead label-reset functions that stood between two wait functions. The
  wait-decision code that logged "kept for the GPU" is unchanged.
- The cut-1 text ran this title's 480 s route clean seven times on 2026-11-28 (two smokes in lean and normal each,
  two A/B runs, the seams chain's lean run) before this hang; the shared build hung once in its runs. That is the
  same rate within what one hang can show.
- One caution of the run itself: the normal run carries the timeout probe, the timing lines and the frame profile.
  A diagnostic can create a symptom; the hang of 2026-11-28 had none of them, so they are not needed for it.

**So:** the hang is not shown to be the cut's, and it is not shown to be one known hang either. It is an open defect
of the second title on stock, at about one in fifteen to twenty 480 s runs, with one journal now.
