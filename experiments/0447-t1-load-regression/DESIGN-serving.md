# Experiment 0447: design for the mount's serving limit (piece 3)

Status: a design, nothing built. Written 2026-11-26 from sections 15 and 16 of the README. The two local cases
(the first title's level load, the third title from a filled cache) were read on 2026-11-26 19:32 from the timing
runs r447u and y447j (section 1a); what is still not known is marked **[open]**.

## 1. Where the stream is serialized

Not in one place, and not as one stream (section 15 corrected that word):

| place | code | what happens there | measured share (cold, first 200 s) |
|---|---|---|---|
| the job queue | `fuse.rs` `Pool`: one channel, 8 workers, jobs taken in arrival order | a read the title waits for stands behind look-ahead jobs queued before it | reads' queue time 4.9 s (third title), 135 s (second title) |
| the source | `pkg/inner.rs:200`, `pfsc.rs:268`: one source read per block, from whichever worker holds the job | all 8 workers read the share at once | **278 s / 425 s** of worker time |
| the decode | per block, in the worker | | 31 s / 50 s |
| the disk cache | read back / write of the block | | 1.5 s / 28 s |
| waiting for a block another job fetches | `cache.rs` `Claim::Wait` | a read waits for a look-ahead job that claimed its block and is somewhere in its 2 MiB | 42 s of the 156 s in a worker (third title cold, y447i); 14.5 of 32 s (first title) |
| the reply | the copy to the kernel | | 1.8 s / 4.0 s |

A look-ahead job is ONE job for 2 MiB (`decode_ahead`), fetching its blocks one after another: about 17 source
reads in a row on one worker. `idle_enough` starts one only while fewer than 8 jobs are pending, but once started
it holds its worker for all 17, and a read that arrives meanwhile is job number 7 or 8 in a pool whose workers are
all waiting on the share.

## 1a. The timing lines of the two local cases and of a second cold run (whole runs, one run each)

| | first title, local image (r447u, 155 s of lines) | third title, filled cache (y447j, 300 s) | third title, empty cache (y447i, 420 s) |
|---|---|---|---|
| reads | 93,596 | 55,464 | 54,333 |
| arrived beside other jobs | 71,242 (76 %), 3.5 others on average | 44,410 (80 %), 3.2 others | 46,115 (85 %), 4.1 others |
| **a read outstanding** | **31.3 s** | **35.2 s** | **162.3 s** |
| reads: queue / worker / reply | 2.5 / 32.3 / 3.9 s | 0.8 / 32.7 / 1.9 s | 5.6 / 156.4 / 2.3 s |
| all jobs: source / decode / disk cache | 55.3 / 25.3 / 0 s | 3.3 / 0.1 / 65.7 s | 323.3 / 31.3 / 2.8 s |
| reads waiting for a block another job fetches | 14.5 s | 3.9 s | 41.9 s |

- **The two local cases are not waiting for the mount for long.** Over its whole run the first title has a read
  outstanding for 31 s of 155, the third title from a filled cache for 35 s of 300; the queue is 1-3 s. Whatever
  the mount could gain there is inside those 31-35 s, spread over the run, not the 30-36 s of a level load or the
  20-25 s between the filled-cache picture and the installed folder's.
- **The wait for a block another job is fetching is real**: 14.5 s of the first title's 32 s in a worker, 42 s of
  the cold start's 156 s. That is a read standing behind a look-ahead job that claimed its block (C below).
- From a filled cache the worker time is the cache file's reads (66 s over 8 workers for 9.2 GiB, 1.6 ms a block):
  small, and no source or decode at all.

## 2. What the titles' reads would allow

- Outstanding at once: cold, a read is outstanding 130 s of 200 (third title) and 102 s of 200 (second title), and
  87-99 % of reads arrive beside 6-7 other jobs. How many of those others are the title's own reads and how many
  are look-ahead jobs the lines do not say; the emulator's read worker asks with up to 8 at once since exp 0442.
- In order: 76 % of the second title's image reads continue an earlier read exactly (section 16), so most of what
  is asked next is known one read ahead.
- The share: full at **2 to 4 source reads at once** (190 MiB/s); beyond that one read's time doubles with the
  readers (0.76 ms alone, 2.1 ms at 4, 4.4 ms at 8) for the same bytes a second.
- The share gave the 75-s window's bytes in 22-34 s. The window's bound is the order and the line, not the rate.

## 3. The design, simplest first

**A. The title's reads before the look-ahead jobs.** Two queues in the pool instead of one: a worker takes a
look-ahead job only when no read is queued. No word, every source. Cost: a few lines in `Pool`; the look-ahead
keeps its present start rule.

**B. A gate on the source reads when the source is not local.** At most N source reads at once, N = 3 by default
(the middle of the measured 2-4), a word `BC5_MOUNT_SOURCE_READS=<n>` for measuring; a read the title waits for
passes the gate before a look-ahead job's read. "Not local" is the same run-time test as for the stored blocks
(`source_is_remote`, the file system's type): nothing keyed on a title. With a local source there is no gate
(the NVMe was not measured to slow per read with more readers; **[open]**: its arms are in section 5's replay).
The workers beyond N are then free for decoding and for blocks already in the disk cache.

**C. A look-ahead job in pieces.** One job per block run of about 256 KiB instead of 2 MiB, each queued behind
the reads (A), so a read never waits a whole 2 MiB for a block a look-ahead job claimed. Section 10 measured
pieces for the decode on a local image (small gain, not for a bake); here the reason is the wait, which the new
line measures: a quarter of the cold start's worker time and near half of the first title's (section 1a), so C
belongs in the first build with A and B.

**D. One source read for a run of blocks.** A look-ahead job reads the compressed bytes of its neighbouring
blocks in one source read (they lie one after another in the package for a file read in order) and decodes from
that buffer: 17 round trips become 2 (at the share's 1 MiB read size). This lowers the count of source reads,
which is what the share is slow on at 8 readers. The largest change of the four; after A and B are measured.

Not proposed: more workers (the share is full at 4), kernel read-ahead on the image or WILLNEED (section 5:
worse), a look-ahead rule by file or image order (section 13: no gain, 2.7 times the bytes).

## 4. Expected gain on the three measured cases

| case | today | what the design can change | expectation |
|---|---|---|---|
| third title, first start from the NAS package (cold) | picture at 158-199 s | A + B: source time per block from about 7 ms toward 1-2 ms; the title's reads no longer behind look-ahead reads at the share | the largest: the source is 278 s of worker time in 200 s. If the title's own reads are what is waited for, the picture moves toward the filled-cache time (53-59 s) plus the bytes' time at the share (5.0 GiB at 190 MiB/s = 27 s): **about 90-110 s**, a hint to be measured, not a promise |
| second title, first start (cold) | load ends at 120-125 s, as from a filled cache | A + B | little on the load mark (already at the filled-cache time); less queue time (135 s of reads' waiting in 200 s) should show as steadier reads, not as an earlier mark |
| third title from a filled cache | picture at 53-59 s, the installed folder 30-36 s | the source is the local disk cache; B does not apply | **none to small**: a read is outstanding 35 s of the 300-s run, queue 0.8 s, wait 3.9 s. The 20-25 s over the installed folder are not in the mount's serving |
| first title's level load (local image) | 29-36 s; the drive answers its reads in 7-8 s | B does not apply; A and C only if queue or wait time shows | **small**: a read is outstanding 31 s of the 155-s run; of that, 14.5 s is waiting for a block a look-ahead job holds (C). A few seconds over the whole run at best; sections 5-6 found the load bound by the title's own pace |

## 5. How it would be measured

One private build with A, B (word for N: 0 = no gate, 2, 3, 4), C behind a word; arms on the third title's cold
start (empty cache each, one test cache at a time) with the timing lines: source ms per block, queue time, the
picture's time; two runs an arm at least, since today's cold picture times spread 158-199 s. The second title
cold and both local cases as controls that nothing got slower. D only after that.
