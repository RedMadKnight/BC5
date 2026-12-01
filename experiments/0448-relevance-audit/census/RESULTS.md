# 0448 census: results of unit x448cs (2026-11-29, boot 60e0051c, stock)

Build: private normal `a205dcd2` (unit `b259b1d6`), compiled clean. Eight normal runs: each title with exp 0439's
slot-field fix off and on. 0 GPU kernel lines, 0 failed-submission replays, 0 soft-CP timeouts, 0 early returns in
every run. The raw table is the box's `raw-cs/cs-table.txt` (a copy was read here; it is not in git).

## The answer in one table

| Question | Answer | From |
|---|---|---|
| Where do the second title's uncovered dcb replays come from? | **From a replay posted while a submit of its own chain is still in flight on another thread.** All 1,662 (35.4 per 10 s) were posted by the push or by `chain_end`, never by a chain submit; every one had its own segment in the chain. The chain submit takes the slot's segments out under the slot's lock, releases the lock for the submission, and adds the marks only after it returns. In that window the owner's push (or `chain_end`) sees "no segment held" and posts the replay at once, with the slot's marks as they are: empty (1,114) or holding other buffers' entries (548). | The cells' sites and classes; the code of `chain_submit`, `chain_soft_push`, `chain_end` |
| Is it claim 4 (marks cleared before the push)? | **No, except 3 replays in 470 s** (the cell "cleared by a chain submit of another thread"). The guard never cleared marks of a buffer still to be pushed: 0 cells in every run. Claim 4 as written is real and almost never happens; the 35 per 10 s are the race above, a different defect. | The cleared-by cells |
| Does the slot-field fix change any class? | **Only its own:** the 3 cleared-by replays become 0. The uncovered total is 35.4 per 10 s without it and 36.3 with it. The first and third titles' small counts move both ways between the arms (first 0.2 and 0.5, third Performance 2.9 and 6.5, third Ray Tracing 0.8 and 1.4): a race's run-to-run spread, not the fix. | Fix 0 against fix 1 |
| What does the CPU write into timestamps? | **Only what those raced replays write.** No replay that ran with covering marks wrote a DATA_SEL 3 timestamp from the CPU, on any title (0 of 863,742 covered replays on the second title). The raced ones write every timestamp of their buffer from the CPU clock, beside the GPU's own write of the same word: first title 4.1 and 10.2 per 10 s, second 8.4 and 8.9, third Performance 8.8 and 19.4, third Ray Tracing 2.5 and 4.2. Per raced replay that is about 26 writes on the first title, 3 on the third, well under 1 on the second. | The ts3 lines: every key is an uncovered class |
| What render size does the third title have on the shared layout? | **Not answered by this build: a defect of its scan.** It saw only 512x512 targets, in 7 % of the dcbs. The third title's dcb is one chain of about 73 pieces; the scan followed an INDIRECT_BUFFER by recursion and stopped at depth 8, so it read the first 8 pieces of each chain. On the first and second titles (short chains) it reads whole buffers: first 2432x1368 and 3840x2160, second 2560x1440 with 1664x936 below it. | The scan's code; the 1x1 depth in every dcb |
| What would see it? | The chain rule of the live soft CP: a chained buffer (bit 20 of the size dword) continues at the caller's depth and ends the caller's buffer; only calls count against the depth. Written into the census's next form (below). | |

## Per run

| Run | dcb replays per 10 s | Uncovered per 10 s | Of these, marks empty / not covering | Cleared-by | CPU timestamp writes per 10 s |
|---|---|---|---|---|---|
| First, fix off | 3,491.6 | 0.2 | 3 / 0 | 0 | 4.1 |
| First, fix on | 3,455.6 | 0.5 | 9 / 0 | 0 | 10.2 |
| Second, fix off | 18,412.9 | 35.4 | 1,114 / 548 | 3 (another thread's chain submit) | 8.4 |
| Second, fix on | 19,362.7 | 36.3 | 1,083 / 622 | 0 | 8.9 |
| Third Performance, fix off | 528.9 | 2.9 | 0 / 50 | 0 | 8.8 |
| Third Performance, fix on | 530.0 | 6.5 | 0 / 110 | 0 | 19.4 |
| Third Ray Tracing, fix off | 396.6 | 0.8 | 0 / 14 | 0 | 2.5 |
| Third Ray Tracing, fix on | 396.7 | 1.4 | 0 / 24 | 0 | 4.2 |

- On the second title 428,234 of 865,404 replays are posted by a chain submit that a flip closed, on another thread
  than the owner's: that is why the race has room there.
- 784 more replays of the second title were posted by the push or `chain_end` WITH covering marks: the same window,
  but the marks happened to be in the slot already.

## What the race means, and what is not shown

- **A raced replay runs the whole buffer on the CPU although the GPU runs it too.** Its waits, its memory writes and
  its timestamps are done twice. It is also posted behind whatever job was last submitted at that moment, which can
  be before the chain that carries its buffer: the CPU side may then run ahead of the GPU.
- **Not shown here:** that the posted replay really ran before its chain's job (the census did not record the order),
  and what becomes of the marks that arrive after the replay has gone. By the code they stay in the slot until the
  next post that has a replay to carry them; a later buffer at the same address could then find them. That is a
  reading, not a count.
- The count that would prove the race directly: a bit per posted replay, "a submit of this slot's chain was in
  flight". With it the uncovered cells should all carry the bit.

## The next form of the census (written, not built): `mkcs448.py` second form

1. The bit "a submit of this slot's chain was in flight when the replay was posted".
2. The scan follows chained buffers at the caller's depth (the fix for the third title's size).
3. A candidate fix behind a word, off by default: the push, `chain_end` and the guard do not post while a submit of
   the slot's chain is in flight; the submit's own tail posts when it returns, with the marks. One build then gives
   the arm: uncovered replays and CPU timestamp writes should go to 0 with it.

## The second census (2026-11-29, boot of 01:23; private normal `7153b213`, unit `d86dbcfe`): the post race is the cause

Raw table: `raw/cs2-table.txt`. Arm 0 is the live behaviour, arm 2 is `BC5_0448_POST_AFTER_FLIGHT=1` (cut P's rule).

| Title | | Arm 0 | Arm 2 |
|---|---|---|---|
| Second (470 s) | Uncovered replays | 1,734 (36.9 per 10 s) | 4 (0.1 per 10 s) |
| | Posted while a submit of their chain was in flight | 2,725 | 0 |
| | CPU writes of DATA_SEL 3 timestamps | 457 | 3 |
| | dcb replays | 868,005 | 840,648 |
| Third, Ray Tracing (170 s) | Uncovered / in flight / CPU timestamp writes | 4 / 4 / 12 | 0 / 0 / 0 |
| Third, Performance (170 s) | Uncovered / in flight / CPU timestamp writes | 14 / 14 / 42 | no data: the run ended by itself at 13 s |
| First (190 s) | Uncovered / in flight / CPU timestamp writes | 0 / 0 / 0 | 0 / 0 / 0 |

- **The in-flight bit confirms the first census's reading.** In arm 0, 1,731 of the second title's 1,734 uncovered
  replays and all of the third title's were posted while a submit of their own chain was in flight. With the post
  left to the submit's tail, that class is 0 on every title that ran.
- **What is left in arm 2 on the second title is claim 4, whole.** The 4 uncovered replays and the 3 CPU timestamp
  writes all have the shape "cleared by another thread's chain, marks empty" (3 without own marks, 1 with; the
  writes: 2 and 1). No other uncovered shape remains. That class is exp 0439's slot-field fix; arm 0 shows the same 3.
- **Not every in-flight post was uncovered:** 2,725 in flight against 1,731 uncovered among them; the rest (the
  "marks-cover, submit-in-flight" rows, 994) happened to find covering marks. Cut P removes the post from that
  moment for all of them.
- **The third title in Performance, arm 2, is not evidence either way.** No census line was written before the
  run's end at 13 s (the top session's reading: a save-folder creation refused in the run's read-only copy, then a
  guest access violation). It has to be repeated; the combined build's smokes are that repeat.
- **The first title differs from the first census, and this table cannot say why.** The first census counted 3 and 9
  uncovered replays (78 and 194 CPU timestamp writes) in its two 190-s runs; here arm 0 has 0. Three things differ
  at once: the build (this form reads one more flag in the push and in `chain_end`, which moves their timing), the
  boot, and the scene's load (arm 0 here ran mostly at 3328x1872, 25,036 dcbs, where the first census ran mostly at
  2432x1368; the title scales its resolution with load). With 3 and 9 events per run a zero is unlikely by chance
  alone but one run cannot exclude it. So for the first title the census shows no cost and no benefit of cut P: 0
  against 0. Its evidence for the first title is the lean A/B, not this table.

### The render size of the third title (the chain-rule scan)

The scan now follows the chained pieces. In both modes every dcb that sets a colour target sets a 3840x2160 one,
and its largest depth target is 3840x2160 too (Performance 4,269 of 4,269; Ray Tracing 3,261 of 3,261).

| Mode | Sizes that differ by mode | Sizes common to both |
|---|---|---|
| Performance | 2560x1440 in 1,822 dcbs | 3840x2160, 1024x1024, 960x540, 512x512, 480x270, 2048x2048 |
| Ray Tracing | 3072x1728 in 3,251 dcbs, 1536x864 in 3,252, 1536x87 in 2,535 | the same |

- **What it shows:** the 3840x2160 colour and depth targets do not change with the graphics mode; the sizes that
  change are 2560x1440 (Performance) and 3072x1728 with its half 1536x864 (Ray Tracing).
- **What it does not show:** which target the scene's geometry is drawn into. The table counts dcbs that SET a
  size, and the largest per dcb; it does not count draws per target. A 3840x2160 depth target in every frame fits
  both readings: the scene drawn at 3840x2160, or a depth target bound beside the output for passes after the
  upscale.
- **The reading that fits the modes, not proved:** the scene is drawn at the mode's size and 3840x2160 is the
  output chain. Against it: Performance's 2560x1440 is in only 43 % of the dcbs that set a target, while
  3840x2160 is in all of them.
- **What would decide it:** draws (and their vertex counts) per bound colour and depth size, per dcb. The scan
  already walks every packet; counting draw packets between target changes is a small addition to `mkcs448.py`.
  Not built.

## The third census (2026-11-29, boot of 01:23; private normal `dee70fd9`, unit `101d497f`): the third title's render size

Raw table: `raw/cs3-table.txt`. The live arm, 170 s per mode, no GPU line. The scan's third form counts draws by the
colour target 0 and depth target bound at each draw.

| Bound at the draw | Performance | Ray Tracing |
|---|---|---|
| The mode's own size, colour and depth | 2560x1440 33.3 %, 2432x1368 16.1 %, 2816x1584 1.9 %, 2688x1512 1.8 %, 2304x1296 0.4 % (53.5 % together) | 3072x1728 53.8 % |
| Depth only, 2048x2048 (shadow maps) | 42.6 % | 42.5 % |
| Depth only, 1024x1024 | 2.2 % | 2.2 % |
| 3840x2160 colour and depth | 0.1 % (24,860 of 17.9 million draws) | not among the 12 largest pairs |
| Small targets without depth (256x256, 1024x1024, 960x540, 1280x720 or 1536x864) | about 0.9 % | about 1.0 % |

- **The scene is drawn at the mode's size; 3840x2160 is the output only.** This is the reading the second census
  held as not proved. More than half of all draws go to a colour and depth pair of the mode's size, and nearly all
  the rest are depth-only shadow passes; the 3840x2160 pair that every dcb sets takes one draw in a thousand.
- **Performance scales its resolution; Ray Tracing does not.** Performance drew at five sizes between 2304x1296 and
  2816x1584 in one 170-s run, mostly 2560x1440 and 2432x1368: a dynamic resolution around 1440p (which also explains
  why the second census saw 2560x1440 in only 43 % of the dcbs). Ray Tracing drew at 3072x1728 only.
- **The shadow share is the same in both modes** (42.6 and 42.5 % of the draws at 2048x2048, 2.2 % at 1024x1024):
  the modes differ in the scene's size, not in the shadow work.
- **Read from the draw column only.** The vertex column is not used here: the place of the count in three draw
  packets is still TODO(verify) against Mesa's packet definitions. "c0x0" means no colour target 0 bound at the
  draw (unset, or set to zero), which is what a depth-only pass looks like to the scan.
- **For the upscaler and display work:** on this layout the title renders at about 1440p (Performance) or 1728p
  (Ray Tracing) and produces a 3840x2160 output itself; the frame the host receives is already 3840x2160.
