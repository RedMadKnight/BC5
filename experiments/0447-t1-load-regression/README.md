# 0447: the first title loads long (the maintainer, 2026-11-25: long level loads, a regression)

Marks: [M] measured here, [R] read from an older record, [I] inferred.

## Question

Since when does the first title load long, and why. Order given by the top session: records first, then how the shortcut
serves the title, then `bc5-mount` alone, then the disk and the kernel, then title runs.

## Setup

Box reads only (the top session's GO of 23:10), between test runs of exp 0446, no lock taken, nothing started.
`scan0447.sh` (here; a copy in `~/bc5-work/exp0447/`) reads the journals the normal build keeps for every start
(`~/bc5-data/captures/play-<date>/gc/direct.log`, `PLAY_CAPTURE=1` in `bc5-run.env`) up to t 150 s, at idle I/O
class. The journal's clock t starts when the direct path starts, not at the launcher's start.

## Result

### 1. Records (step 1)

Older records [R]:
- 10-23, exp 0230 (PA1-PA8, 8 read workers, decode-ahead 2048 KiB, the drive just freed): first logo 9.8-13.2 s,
  title screen 37.6-42.2 s, **a level load 26.1-28.6 s**. This is the only level-load time ever recorded.
- 10-22/23, exps 0227-0229 (F286): the slow loads of those days were the near-full drive: 52-103 MiB/s against
  118-320 MiB/s in the first 15 s, about 300 MiB/s after the drive was freed.
- 11-12, exp 0415 (private builds, 120 s, no input): 1,000 flips by 24 s and 19 s; 6,511 and 6,874 flips in 120 s.

Tonight and the days before, from the journals [M] (the first title captures: those that start with 27 views; no input in
the first 150 s as far as the flips show; the normal shared build of each date):

| captures | first flip, t s | flip 1,000, t s | flips by t 120 |
|---|---|---|---|
| 11-24 11:03, 11:08, 11:11 (container-built) | 6.0, 1.6, 4.9 | 22.7, 18.3, 22.5 | 6,518, 6,912, 6,445 |
| 11-25 00:02 (host-built, bake H) | 6.2 | 26.1 | 6,159 |
| 11-25 21:03, 21:06, 21:38, 21:41, 22:00 | 9.3, 6.6, 9.4, 4.7, 8.7 | 26.7, 23.6, 26.9, 22.5, 25.4 | 6,439-6,654 |
| 11-25 22:21 to 23:13, ten captures | 1.3-1.5 | 17.9-18.2 | 6,936-7,085 |

- From the first flip on, the start runs at the same pace on every date: flip 1,000 comes 16.5-17.5 s after the
  first flip in all of them, 11-12 included within its one-second resolution. **The intro is not slower tonight**
  [M]. What moves is the time to the first flip, 1.3 to 9.4 s, on 11-24 as well as tonight (a start right after
  another start is the fast one: warm page cache [I]).
- The time before the journal's clock starts (module loading, the mount) is not in these files. exp 0439's wall-clock
  marks of tonight (ship t42 on the shared build against t39 on its private build) compare two different builds, one
  run each.
- **No capture read so far holds a level load.** The loading screen flips at 60 a second, so a load does not show
  in the flip times: tonight's 180-s test captures keep 287-300 flips per 5 s throughout. The maintainer's own plays
  tonight ran from the lean shortcut (a lean `--menu` process was his at 23:18), and lean writes no journal.
  So "slower than before, by how much, since which date" **cannot be answered from records**: the only earlier
  level-load figure is 10-23's 26.1-28.6 s, and there is none for tonight.

### 2. How the shortcut serves the title (step 2) [M]

- Both shortcuts run `play-any.sh` (`29c616f9`, 11-24 14:38); for the image it calls `play-t1.sh` (`e943bd8f`,
  unchanged since 11-15 12:53), which mounts `~/bc5-data/games/TITLE1 - T1_4xx.ffpfsc` (47.5 GB) at
  `~/bc5-data/mnt/TITLE1` with a fresh `bc5-mount` at every start and unmounts it at the end.
- The first title was never installed: `menu/installed.txt` (last written 11-10) names only the second title, and
  `~/bc5-data/games/` holds the image alone. **Image mount before, image mount now**: the way of serving did not
  change.
- Mount settings: `play-mount.log` says "8 read workers, decode-ahead 2048 KiB", as in 10-23's runs. No cache
  option, no read-ahead word in the launcher; `KYTY_BC5_APR_READAHEAD` defaults to 4 as since 10-23.
- What did change: the `bc5-mount` binary (`1aa3866a` of 11-21, container-built, to `3ef38b1d` of 11-24 17:23,
  host-built; `be372d39`/`fa03feda` before 11-21) and that it runs on the host, not in the container, since 11-24.
- **The drive: `/var/home` is 98 % full, 14 GB free of 475 GB** (23:16; CLAUDE.md records about 50 GB free on
  11-24). The image is on it.

### 3. bc5-mount alone, and the drive (steps 3 and 4), 2026-11-26 01:08, after the archive [M]

`bench0447.sh` (here), own lock line per arm, no emulator. The first 4,096 MiB of the mounted image in path order
(8,271 files), 8 parallel readers reading whole files; a fresh mount per arm. `/var/home` 79 % full, 103 GB free
(the top session's archive unit moved about 65 GB between 23:20 and about 01:00; 98 % full and 14 GB free at 23:16).

| arm | s | MiB/s served | bc5-mount CPU | read from the drive |
|---|---|---|---|---|
| raw: `dd` of the image's first 4,096 MiB, cold | 9.3 | 441 | | 4,096 MiB |
| host-built `3ef38b1d`, cold | 6.2 | 656 | 15.7 s = 3.83 ms/MiB | 1,072 MiB |
| container-built `1aa3866a`, cold | 6.6 | 621 | 15.7 s = 3.83 ms/MiB | 1,072 MiB |
| host-built, warm | 3.7 | 1,115 | 15.1 s = 3.68 ms/MiB | 0 |
| container-built, warm | 3.8 | 1,068 | 15.2 s = 3.70 ms/MiB | 0 |

- **The host-built bc5-mount is not slower than the container-built one**: the same CPU per MiB to two digits, the
  same rate within 5 % (one arm each). Candidate 2 is out.
- **The image is not fragmented**: 535 extents for 47.5 GB (`filefrag`), and the drive gives 441 MiB/s on it cold.
- Read as whole files, the mount serves 620-656 MiB/s cold. The title gets far less: see below. So what limits the
  title is not what this benchmark exercises (the decoder, the drive's sequential rate).
- Not measured: the same arms at 98 % full. The archive had already run.

`~/bc5-data/cache/bc5-mount` (8.1 GB, two `.data`/`.map` pairs of 11-23) is the package path's disk cache
(`BC5_MOUNT_DISK_CACHE`, `src/pkg/mod.rs`); an `.ffpfsc` image is served by `src/pfsc.rs`, which has none [C].
The first title does not use it.

### 4. What the title itself reads (exp 0446's per-second samples, read here) [M]

`~/bc5-work/exp0446/raw/x446p{W1,F1,X1,Y1}-io.txt` (00:15-00:28, the normal host build, scripted presses, 78 GB free,
the archive unit still active): bc5-mount's `read_bytes` per second.

| burst | MiB from the drive | seconds | MiB/s |
|---|---|---|---|
| start, first | 755-820 | 22-24 | 33-35 |
| start, second | 424-465 | 7-8 | 53-64 |
| **the load after the presses** | 1,416-1,475 | **31-33** | 44-46 |

The same compressed megabytes that the benchmark pulls at about 170 MiB/s (1,072 MiB in 6.2 s) arrive at 45 MiB/s
in the title, with the box's I/O pressure "full" at 10-18 %. exp 0446 showed on one boot that more disk load makes
the load longer and the textures late (its runs x446lA1/B1/C1). 10-23's level load was 26.1-28.6 s on the screen
(exp 0230), measured differently.

### Where this leaves the candidates

1. bc5-mount's host build: **out** [M].
2. The image's own fragmentation and the drive's sequential rate: **out** [M].
3. The near-full drive: **not settled**. It cannot slow reads of an unfragmented image by itself [I]; what a fully
   allocated btrfs does slow is every write and commit (the normal build's journal and captures, the desktop), and
   those stall the readers behind them: that would be I/O pressure without a slow read path [I]. All of tonight's
   wrong-colour runs were at 14-21 GB free (exp 0446), and no per-read record exists from then.
4. **The title's read pattern through the mount**: small reads, each waiting for its own disk request since the
   kernel's read-ahead on the image is off (`fda1c01b`, 10-26, unconditional since 11-01; `tools/bc5-mount/src/io.rs`
   152-176). 45 MiB/s against 170 MiB/s for the same data is the gap to explain [I]. Not a change of this week.
5. The kernel of 11-25 17:33: untested.

Next (needs a title slot): one first-title start with `BC5_MOUNT_TRACE` in a private launcher to get the title's reads
(offset, length, time), then a replay of that trace against the image file without the emulator: read-ahead off as
today, read-ahead on, and with the mount's decode-ahead raised, cold each time. That measures candidate 4 and gives
the proposal a number before any build.

### 5. The title's reads traced and replayed (2026-11-26 03:02-03:14) [M]

`run0447.sh` (a copy of exp 0446's start script with our own lock line; the shared normal `5727b07f`, 180 s, windowed,
cross at 58 s and 63 s) with `BC5_MOUNT_TRACE` (every image read of bc5-mount: ms, offset, length) and
`BC5_MOUNT_STATS=5`. `/var/home` 79 % full, 100 GB free, no archive job.

| run | state | load after the presses: drive reads | io pressure full, max |
|---|---|---|---|
| r447c1 03:02, boot a3f7105b | image cache dropped (dd nocache), quiet drive | 68-97 s, 1,365 MiB, 46 MiB/s | 11 % |
| r447w1 03:11, boot 8abff853 | image cache dropped by the arms before it (not warm) | 67-102 s, 1,490 MiB, 41 MiB/s | (after the bench) |
| exp 0446's x446p*, 00:15-00:28 | archive job active | 31-33 s, 1,416-1,475 MiB, 44-46 MiB/s | 10-18 % |

**The load takes 30-35 s on a quiet drive with 100 GB free as it did under the evening's load.** 10-23's was
26.1-28.6 s on the screen (exp 0230).

The trace (r447c1): 166,945 image reads in 183 s; in the load 87,593 reads of 1,443 MiB in 43.9 s of trace time,
about 2,000 a second; size median 15 KiB (one compressed block), p90 36 KiB, max 64 KiB; 79 % start exactly where an
earlier read ended and 16 % more within 1 MiB behind one. The mount served 9.6 GiB to the title and decoded 20,345
of 166,934 blocks a second time (12 %; 23,750 of 171,416 in r447w1): its 1 GiB decode cache does not hold what the
title comes back to.

The same 87,593 reads replayed against the image file, no mount, no emulator (`replay0447.py`, `arms0447.sh`), the
image's page cache dropped before each arm (the first arm's cold state came from the reboot of 03:07; an earlier
attempt at 03:06 was cut by that reboot after its first arm, 7.5 s, and is not counted):

| arm | s | MiB/s | from the drive | per read: median, p99 |
|---|---|---|---|---|
| read-ahead off (today), 8 threads | 7.9, 6.7 | 182, 214 | 1,371, 1,362 MiB | 0.35, 5.7 ms |
| read-ahead off, 1 thread | 18.0 | 80 | 1,362 | 0.15, 1.1 |
| read-ahead off, 32 threads | 5.6 | 256 | 1,362 | 1.36, 12.0 |
| the kernel's read-ahead, 8 threads | 13.3 | 109 | 2,706 | 0.04, 21.4 |
| own WILLNEED 128 KiB behind each read, 8 threads | 7.8 | 186 | 1,577 | 0.23, 7.3 |
| own WILLNEED 512 KiB | 9.3 | 155 | 2,075 | 0.03, 12.8 |
| own WILLNEED 2,048 KiB | 13.9 | 104 | 3,409 | 0.01, 26.8 |

- **The drive is not what makes the load 30 s.** With read-ahead off as today it answers the load's reads in 7-8 s
  on 8 threads and in 18 s on one.
- **`fda1c01b` is not the cause, and turning the kernel's read-ahead back on would make it worse**: 13.3 s against
  7.9 s, and twice the bytes from the drive (2,706 against 1,371 MiB), all through the page cache. A read-ahead of
  our own behaves the same way: 128 KiB changes nothing, more costs time and memory. For this title the reads are
  already one block each and the blocks wanted next are mostly not the ones behind on the drive.
- The mount alone with ONE reader (`bench0447.sh`, whole files): 250 MiB/s served cold, 302 warm; two readers 415
  cold. During the load the title is served about 150 MiB/s (735-778 MiB per 5 s in the mount's counters).

### Where this leaves the question

No record and no measurement shows a regression: the level load is 30-35 s tonight in every state measured, against
26.1-28.6 s by another method a month ago; the intro's pace is unchanged since 11-12. Measured out: the host-built
bc5-mount, the image's fragmentation, the drive's rate, the read-ahead setting. What the maintainer saw as wrong
tonight (late textures, "long") coincided with the drive at 98 % and I/O pressure (exp 0446's pair x446lA1/B1/C1
shows that added disk load does lengthen the load); with the drive freed that state is gone and was not measured
by a trace.

Answered in section 6. Earlier wording: what bounds the 30-35 s when the drive is idle; candidates [I]: the title's own work between reads (the
emulator ran at 221 % CPU in the top session's reading), or the serial round trip of each read through the mount
(one stream: drive 0.15-0.35 ms + decode + FUSE). Runs r447a1 (cold from a reboot) and r447a2 (right after it,
nothing dropped: the image warm) with `KYTY_BC5_LOAD_STAT` are queued: if the warm load is as long as the cold one,
the load is not bound by I/O at all, and the emulator's own counters say how much of each second is inside reads.

### 6. What bounds the load: the emulator's read counters (r447b1, r447b2; 03:24 and 03:28, boot a1d443c4) [M]

Two starts back to back with `KYTY_BC5_LOAD_STAT` (exp 0415's per-second counters, in the shared normal build), 0
kernel lines. The second was meant as the warm case and is not: bc5-mount read 1,534 MiB from the drive in its load
as the first read 1,497 (the image's page cache does not survive the run before). Load after the presses: 66-102 s
and 67-102 s, **36 s** both.

r447b1, per 5 s through the load (`ls0447.py`; apr_read = the emulator's APR reads: calls, seconds inside them, MiB;
apr_busy = seconds its read worker was busy):

| t s | flips | apr_read calls | s inside | MiB | apr_busy s |
|---|---|---|---|---|---|
| 60-65 | 283 | 1,090 | 2.17 | 218 | 1.46 |
| 65-70 | 298 | 3,463 | 6.36 | 917 | 3.87 |
| 70-75 | 297 | 1,236 | 4.85 | 1,058 | 4.74 |
| 75-80 | 278 | 260 | 5.65 | 209 | 4.90 |
| 80-85 | 300 | 879 | 5.47 | 1,073 | 5.05 |
| 85-90 | 283 | 1,121 | 4.66 | 756 | 4.63 |
| 90-95 | 301 | 486 | 3.54 | 974 | 3.57 |

- **The load is bound by reading, on the emulator's side of the mount**: the read worker is busy 3.6-5.0 s of
  every 5 s. The title is waiting for its reads nearly all the time; it is not busy between them.
- The reads go through as one stream: about 150 MiB/s served, against the mount's 250-300 MiB/s with one reader
  (at about one core: its decode-ahead does not spread a single stream over its 8 workers, b2Hc1 91 % of a core)
  and 620-656 MiB/s with 8 readers. The drive is idle at that rate (section 5).
- Suspect for "regression" [I]: `KYTY_BC5_APR_POSIX=direct` (exp 0415, fixed on since 2026-11-13). exp 0415 measured
  it on the first title's start only, one run each: 1.50 against 1.26 ms a read, "no harm seen", and no level load.
  10-23's 26.1-28.6 s times 1.19 is 31-34 s. Queued: `ab0447.sh` r447q0-q3, `KYTY_BC5_APR_POSIX=0` against the
  default, alternating, cold each.

**The A/B of `KYTY_BC5_APR_POSIX`** (`ab0447.sh`, 03:52-04:05, boot c1d31650, 0 kernel lines in all four, the image's
page cache dropped before each) [M]:

| run | word | load after the presses, drive reads | APR reads in 180 s: calls, s inside, MiB | read worker busy |
|---|---|---|---|---|
| r447q0 | `=0` (the old fread path) | 67-102 s, 1,491 MiB | 20,599, 53.8 s, 11,081 | 45.1 s |
| r447q1 | default (`direct`) | 67-102 s, 1,401 MiB | (counter file not summed) | |
| r447q2 | `=0` | 67-97 s, 1,479 MiB | (not summed) | |
| r447q3 | default | 66-101 s, 1,459 MiB | 20,545, 57.9 s, 10,945 | 48.7 s |

**No difference in the load's length at this resolution** (30-35 s with the word off, 35 s with it on; two runs
each, the burst's end read to the second). The time inside reads is 7 % higher with `direct` in the one pair summed.
`KYTY_BC5_APR_POSIX=direct` is not what makes the load long. That the word took effect is not shown by a log line;
the fallback counter is 0 in both.

All twelve loads measured tonight (exp 0446's four, r447c1, w1, b1, b2, q0-q3) lie between 30 and 36 s.

### 7. The second title from its NAS package (n447b, 03:35-03:45, boot 28ca4f27, shared lean, 0 GPU lines) [M]

By the top session's word. exp 0446's runner and route (a private copy: `kit/nas447.sh`, the launcher = the live
`play-pkg.sh` ec601634 with 4 lines changed, a private copy of the named save snapshot 1151e79071c72b17), 600 s,
`BC5_MOUNT_STATS=5` and `BC5_MOUNT_TRACE` in the mount's environment. The shared disk cache
`~/bc5-data/cache/bc5-mount` was used as his launcher uses it. The boot's GPU line of 03:48:03 came after the run
ended (03:45:51), from another session's start.

bc5-mount's counters at 600 s: served 27,022 MiB; decoded 182,368 blocks = 45,577 MiB, of which **149,475 blocks
decoded again (82 %)**; from the disk cache 96,183 blocks = 24,033 MiB. Network: 17.4 GB received from the NAS
(exp 0446's column, summed). Lowest available memory 716 MiB.

- The package path's decode cache (32 MiB = 128 blocks of 256 KiB, `src/pkg/inner.rs`) is far too small for what
  the title comes back to: four decodes in five are repeats.
- The disk cache holds 8.1 GB against its limit of 8 GiB (`diskcache::DEFAULT_LIMIT_MIB`, no word): writing has
  stopped, so a block not in it is fetched from the NAS and decoded again every time.
- Proposal to measure next [I]: a larger disk cache limit (the drive has 100 GB free; RAM has none to give with this
  title at 0.7 GB available), then the same run: the NAS bytes and "decoded again" should fall to what the first
  pass needs. Not built, not measured.

### 8. The package disk cache's limit from the drive (the top session's order (3); 2026-11-26 04:19-04:42) [M]

**The change** (`tools/bc5-mount/src/pkg/diskcache.rs`, `mod.rs`, `inner.rs`; this branch, a private build, nothing
deployed): the limit of one image's cache files is `BC5_MOUNT_DISK_CACHE_MIB=<n>` or, without the word, taken from
the drive when the files are opened: what is stored already plus 50 % of the free space above a floor of 32 GiB;
while the drive has less than the floor free nothing is written (read again every 64 stored blocks). As before,
nothing is ever evicted: at the limit writing stops ("evicting as today" in the order is, in the code, no eviction).
The mount prints the limit in force. Checked in the build container: `cargo clippy --offline -p bc5-mount
--all-targets -- -D warnings` clean, `cargo test --offline -p bc5-mount` 73 unit tests (3 new) and the integration
tests pass; **`cargo fmt --check` was not run** (no rustfmt on the box or the laptop; formatted by hand). Release
binary built with the host toolchain: `7fbf6b8f`.

**Runs** (`nasb0447.sh`, `qnas0447.sh`): as n447b (the second title from the NAS package, shared lean `94a6513c`,
600 s, exp 0446's route with presses at 80, 86 and 92 s, the named save snapshot, stock boot 0d7fc50a, 0 GPU
lines before and after each), with the private mount and a PRIVATE cache directory, a reflink copy of the shared one
(8,192 MiB stored, full since 2026-11-23 23:49). c1 fills the cache, c2 runs on what c1 left.

| | n447b (shared mount, limit 8 GiB, full) | n447c1 (limit 40,720 MiB) | n447c2 (limit 43,865 MiB) |
|---|---|---|---|
| cache stored at the start | 8,192 MiB | 8,192 MiB | 15,078 MiB |
| asked of the NAS file (the mount's trace), 600 s | 24,281 MiB | 11,950 MiB | **9,058 MiB** |
| of that in the first 135 s | 5,886 MiB | 4,076 MiB | **1,580 MiB** |
| decoded | 45,577 MiB | 15,947 MiB | **9,266 MiB** |
| blocks decoded again | 149,475 | 30,493 | 29,426 |
| from the disk cache | 24,033 MiB | 58,414 MiB | 65,359 MiB |
| served to the title | 27,022 MiB | 30,198 MiB | 29,547 MiB |
| first load phase ends (served reaches 6.68 GiB) | 65-70 s | 65 s | **55-60 s** |
| load after the last press ends (served flat again) | 135-140 s | 130-135 s | **125-130 s** |
| lowest available memory | 716 MiB | 968 MiB | 729 MiB |

- **With room in the cache the title asks the NAS for 9.1 GiB instead of 24.3 GiB in ten minutes, and 1.6 instead
  of 5.9 GiB up to play; both loads end about 10 s earlier.** Nothing came from RAM: the lowest available memory
  is unchanged (the cache file's pages are reclaimable).
- Times to the title screen and to play cannot be read exactly: the route's presses are timed (80/86/92 s), and
  no screenshots were taken. The two marks above are when the mount's "served" counter goes flat.
- The network column of exp 0446's sampler (the interface's receive counter) is not used here: it counts the whole
  box (12.2 GB in c2's first minute while the trace shows 0.5 GB asked).
- **What still goes to the NAS every time** (c2: 7.5 GiB in 135-600 s, 29,426 "decoded again", read size median
  256 KiB): blocks the package stores WITHOUT compression. The cache keeps only decoded Kraken blocks
  (`inner.rs` `decode_block`), so a stored block is fetched again whenever the 32-MiB decode cache has dropped it.
  For a local image that is free; from a network share it is the rest of the traffic. Second word, off by default:
  `BC5_MOUNT_DISK_CACHE_STORED=1` keeps those blocks too (binary `59e0f478`; clippy and tests as above; no unit
  test of its own yet).

  | with `BC5_MOUNT_DISK_CACHE_STORED=1` (04:45-05:09, the same boot, 0 GPU lines) | n447d1 (fills) | n447d2 |
  |---|---|---|
  | asked of the NAS file, 600 s | 1,534 MiB | **300 MiB** |
  | of that in the first 135 s | 996 MiB | 104 MiB |
  | decoded | 1,641 MiB | 373 MiB |
  | blocks decoded again | 0 | 0 |
  | from the disk cache | 71,971 MiB | 73,764 MiB |
  | first load phase ends / load after the last press ends | 55-60 s / 125-130 s | 55 s / 125-130 s |
  | lowest available memory | 1,164 MiB | 1,131 MiB |

  **Both words together: 0.3 GiB asked of the NAS in ten minutes against 24.3 GiB today, no block decoded twice,
  and 400 MiB more memory available at the low point.** The private cache holds 17.6 GiB after the five runs.
  The load marks do not move further than with the limit alone (the last 10 s are not the network).
- **The 32-MiB decode cache** [I from the counters]: it costs nothing more once a block is in the disk cache (a
  repeat is then one NVMe read of 256 KiB with a CRC, no network, no Kraken); a larger one in RAM would save that
  read but RAM is what this title lacks. The disk limit, not the RAM cache, was the lever.
- Cost on the drive: the private cache grew from 8.2 to 15.6 GiB in two runs of the same ten minutes; a longer
  play of other places will keep growing it up to the limit (about 40 GiB with 96 GB free), and it stops when the
  drive falls to 32 GiB free.

### 9. After the top session's decisions on (3) (2026-11-26 05:12-05:47, boot 0d7fc50a, 0 GPU lines in every run) [M]

**Code** (commit ccc71560, private binary `1e88a4e3`; clippy `-D warnings` clean, all tests pass, `cargo fmt --check`
still not run):
- One total for the cache directory instead of a limit per image: all images' files together may hold 50 % of the
  space above the 32 GiB floor, counted as if the directory were empty (free space plus what the directory holds);
  an image may grow by what is left of that total. Tonight: 35,562-35,858 MiB with 17.5 GiB stored (it was about
  43 GiB per image). A second title beside one that has used the total gets nothing and reads the rest from its
  source: dropping the least recently used blocks is the follow-up, NOT built. 50 % and 32 GiB are test values, to
  be put to the maintainer.
- Uncompressed blocks are kept automatically when the package's file system is not a local block device (the
  `statfs` type: NFS, SMB/CIFS, FUSE, NCP, Ceph, 9p, AFS, Coda) and not for a local image;
  `BC5_MOUNT_DISK_CACHE_STORED=1` or `=0` overrides in both directions. The line the mount prints on the NAS
  package: no word and word 1 "uncompressed blocks kept too", word 0 without it. New test
  `stored_blocks_are_cached_only_when_asked` (the cache holds the Kraken blocks alone when off, the stored ones too
  when on, the files read the same on both opens).

**Controls:**
- NAS run in the automatic mode, no word (n447e1, 600 s): 146 MiB asked of the NAS, 200 MiB decoded, 0 decoded
  again, 75,614 MiB from the disk cache, lowest available memory 772 MiB.
- The first title's local image is unchanged by the private mount: benchmark 675 MiB/s cold with 8 readers at 3.85 ms/MiB
  and 249 MiB/s with one (shared: 656, 3.83, 250); a title run with the private mount (r447m1, `P_BM`) loads in
  35 s after the presses, the shared mount beside it (r447m2) in 31-34 s: both inside tonight's 30-36 s. The image
  path (`src/pfsc.rs`) is not touched by the change and has no disk cache.

**The second title's reads replayed against the NAS file** (`arms0447.sh`, 75 s of n447b's trace from the route's
load, 36,276 reads of 4,302 MiB, the file's page cache dropped before each arm; NFS 4.2, rsize 1 MiB):

| arm | s | per read: median, p99 |
|---|---|---|
| read-ahead off (today), 8 threads | 22.4, 22.3 | 4.3, 19 ms |
| the kernel's read-ahead, 8 threads | 22.7 | 3.6, 20 ms |
| own WILLNEED 1,024 KiB behind each read | 35.6 | 0.03, 75 ms |
| read-ahead off, 1 thread | 33.8 | 0.76, 3.1 ms |

The title took 75 s for these reads, so the share itself is not its limit either; the kernel's read-ahead changes
nothing and a read-ahead of our own costs 60 %. **Read policy for both measured titles: no read-ahead on the
image; keep what was read (the disk cache) instead.** No trace exists for the third title.

**`KYTY_BC5_APR_PARALLEL` on the first title** (order (1), what exists already). The emulator already runs a run of
consecutive reads of one APR command buffer on 8 threads (exp 0112, F166), and that word is a default for EVERY
title only since exp 0442's bake of 2026-11-22 19:49 (`kGeneric0442`; before, a row of the second title alone [C,
the table's own comment; old binaries not checked]). exp 0227's comment in the same file says parallel reads from
one archive once made level loads longer. A/B, `ab0447.sh`, cold each:

| run | word | load after the presses, drive reads | APR reads 180 s: s inside | read worker busy |
|---|---|---|---|---|
| r447s0 | `=0` | 68-98 s (+102-103) | 48.7 | 47.3 |
| r447s2 | `=0` | 68-99 s (+103) | 48.0 | 46.9 |
| r447s3 | default 8 | 67-96 s (+101-102) | 50.5 | 41.5 |
| r447m2 | default 8 | 66-97 s (+101-103) | 51.4 | 43.0 |

(r447s1 did not start: the box was locked by my own NAS run; not repeated.) With the word off the time inside
reads equals the worker's busy time (serial); with 8 it is 9 s more than the busy time (some reads overlap).
**The load's length is the same, 30-31 s against 29-31 s: the word is neither the regression nor a help for this
title**: its 20,700 reads come in 12,000 command buffers, mostly one read each, and buffers run in order.

So for order (1): several read threads for ONE command buffer are in use already and do not shorten this load. What
is serial is the sequence of buffers (the worker takes them in order, by design: guest memory is written in the
title's order). Before proposing to run buffers out of order, the console's rule has to be stated: not done here.
What the measurements point at instead is order (2): bc5-mount serves one in-order stream at about one core
(249-250 MiB/s whole-file, 150-165 MiB/s in the title) while its other workers idle.

### 10. Order (2): one in-order stream on more than one core (2026-11-26 05:51-07:21) [M]

**What the code does today** [C, `tools/bc5-mount/src/fuse.rs`]: for a file read in order the whole look-ahead
(2 MiB) is queued as ONE job that decodes its blocks one after another; a file's first read starts no look-ahead;
and the blocks of one read request are decoded in turn by the worker that answers it.

**Candidates, one private build** (commits 60a01a1a, 6e6e839d; binary `84128335`; clippy `-D warnings` clean, the
tests pass; no test of their own; all off unless the word is set):
`BC5_MOUNT_AHEAD_PIECES=1` the same 2 MiB look-ahead queued in 256-KiB jobs on the idle workers, one kept for the
read; `=2` that, and a file's first read from offset 0 starts the look-ahead; `=3` as 1, and a request's own
blocks beyond its first 128 KiB go to the idle workers too. No look-ahead window grows, so no byte more is read
from the drive than today with 1 and 3, and there is no new buffer (the look-ahead lives in the decode cache as
before).

**Benchmark** (`bench0447.sh`, `benchp0447.sh`; the first 4,096 MiB of the first title's image, 8,271 files, the image's
page cache dropped; `RD=direct` reads each file with `dd bs=1M iflag=direct`, as the emulator's APR reads do):

| one reader, cold | word 0 | word 1 | word 2 | word 3 |
|---|---|---|---|---|
| `cat` | 244-256 MiB/s | 253-258 | 255-272 | 259 |
| direct 1 MiB reads | **179-186 MiB/s**, 62-65 % of a core | 230, 82 % | | **229-238**, 81-84 % |
| direct, warm | 245 | | | 269 |

Eight readers: 666-677 off, 675-683 on. CPU 3.5-3.7 ms/MiB and 1,072 MiB from the drive in every arm.
- The direct-read arm is the model of the title: 179-186 MiB/s there against 150-165 MiB/s in the title's load.
- Pieces give one direct reader about +27 %; value 3 adds nothing over 1 in the benchmark; with `cat` (the kernel
  reads ahead itself) all values are within a few per cent.
- One stream still gets under one core: what is left is the chain of requests one after another.
- A test of ONE large file (`benchbig0447.sh`) was set up wrongly: the image's largest file is 556 MiB, not the
  2 GiB the script assumed, so its printed rates are too high; really about 460 MiB/s with no difference between
  the values. Not used.

**The first title, the level load** (`ab0447.sh` with `P_BM`, the private mount, cold each, 0 kernel lines; "main burst"
= bc5-mount's drive reads after the presses; "APR window" = first to last second with 20 MiB or more of APR reads,
from the emulator's counters):

| run | word | main burst | APR window | s inside APR reads, 180 s | decoded / decoded again |
|---|---|---|---|---|---|
| r447t2 | 0 | 29 s | 62-99 s | 52.5 | 10,887 MiB / 22,798 |
| r447t1 | 1 | 30 s | 62-99 s | 48.8 | 11,037 / 25,287 |
| r447t3 | 1 | 24 s | 62-97 s | (not summed) | 10,982 / 24,965 |
| r447t4 | 3 | 22 s | 62-98 s | 42.4 | 10,790 / 21,850 |
| r447t5 | 2 | 24 s | 62-98 s | 44.0 | **11,929 / 31,081** |
| r447t0 | 0 | 43 s in two parts | 62-105 s | 66.6 | 10,045 / 16,812 |

(r447t0 ran 43 s after a reboot on another boot, 5d9a16ea, and reads differently: an outlier, not used.)
- **The time inside reads falls by 10-20 % (52.5 -> 42.4-48.8 s) and the main burst by 5-7 s in three of four
  runs, but the load's END moves by 1-2 s at most**: the last reads come at 97-99 s whatever the word. After the
  main burst the title pauses and reads a short tail. So reading is not all that bounds the load: part is the
  title's own work between reads. One or two runs a value: a direction, not a proof (the two runs of value 1 give
  24 and 30 s).
- **Value 2 is out**: it decodes about 1 GiB the title never asks for and repeats more decodes.
- Value 3 is not clearly better than 1 in the title.

**The second title from the NAS** (the automatic stored mode, cache full of the route; n447f1 word 3, n447f0 word 0):
load marks 55 / 125-130 s with 3 and 55-60 / 125-130 s with 0, as n447e1: **no difference** (its reads come from
the disk cache). bc5-mount's RSS 78 and 80 MiB: the look-ahead costs no memory. n447f0 was ended at 343 s by the
runner's own test guard (available memory 576 MiB, under its 600 MiB line), not by a fault; n447f1 ran its 600 s
with 1,049 MiB at the low point. This boot's kernel log has 3 out-of-memory lines from other sessions' runs.

**Verdict on (2):** a real but small lever: +27 % for one direct reader in the benchmark, 10-20 % less time in
reads in the first title, at most 1-2 s of its 36-s load, nothing for the second title. Value 1 is the candidate if any
(same bytes, same memory, simplest); 2 is rejected; 3 is not shown to add. Not proposed for a bake on this
evidence: it would need more runs to show the 1-2 s at all.

### 11. Least-recently-used dropping for the package cache (2026-11-26 07:25-; the top session's word) [M]

Why: with one total for the directory, the title played second got nothing from a cache the first had filled; with
two titles on the NAS that is the normal case.

**The change** (`tools/bc5-mount/src/pkg/diskcache.rs`; commits 4c624881, 43972e20, formatting c0131fc5; private binary
`481e0a7c`, `1877ce50` before the formatting):
- A third file per image, `<key>.use`: 4 bytes per block, the minute the block was last read or written; written
  once a minute and when the files are closed. A cache from before has none: its blocks count as the oldest.
- At the total, room is made by dropping blocks (the map entry cleared, the data file's range given back to the
  drive with a hole): FIRST from the files of the other images that no mount has open, the oldest minutes first
  across them; only when those have nothing left, from this image's own blocks of EARLIER mounts, oldest first.
  The order is not plain age across everything: by plain age a title's own blocks of last week would go before
  another title's of yesterday, just as it reads them again. Stated, because the order asked for was "least-recent
  use across images".
- Never dropped: a block read or written since this mount opened, and anything of an image another mount holds.
  Each mount keeps a shared `flock` on its map file; the dropper takes an exclusive one without waiting, or leaves
  that image alone.
- The floor: with the limit from the drive and the drive under 32 GiB free, a block is added only after at least
  as much was dropped, so the directory does not grow there. When nothing may be dropped, writing stops as before.
- A batch more than needed goes at once (256 MiB or a sixteenth of the total), and every drop is one line on
  stderr: how many bytes of which image, last used at which minute or before.
- `BC5_MOUNT_DISK_CACHE_MIB=<n>` is now the directory's total too (it was per image for one night).
- Cost: while room is made, the map and use files of the closed images are read into memory (for the second
  title's 815,000 blocks about 10 MiB, for the moment of the drop).

**Tests** (79 unit tests pass, 9 of them new or rewritten; clippy `-D warnings` clean; `cargo fmt --check` clean): the order
(the two oldest minutes of a closed image go, the two newer stay, no more than the batch); two images taking
turns under one total; another image's blocks before this image's older ones; an open image and this mount's own
blocks left alone, then the earlier mount's dropped oldest first while a block read in this mount stays; under the
floor the directory does not grow and a block is not kept when nothing can be dropped; the minutes survive a
reopen and a read renews them; the total's arithmetic.

**Two images in one small cache, no emulator** (`seq0447.sh` q1, 07:37-07:41, own lock line; total 600 MiB;
A = the second title's package on the NAS, the first 1,023 MiB of its files in path order, 8 readers; B = a
synthetic package of 256 MiB of stored blocks from `bc5-fixture`; a minute between steps):

| step | at open | decoded | from the disk cache | dropped | held after: A, B |
|---|---|---|---|---|---|
| A1 | 0 MiB | 1,025 MiB | 0 | nothing | 601, - |
| B1 | 0 | 256 | 0 | 7 lines, all of A, about 38 MiB each | 335, 243 |
| A2 | 334 | 712 | 312 | 8 lines: B's blocks, then 82,948 bytes of A's earlier mount | 601, 0 |
| B2 | 0 | 256 | 0 | 7 lines, all of A | 335, 243 |
| A3 | 334 | 712 | 312 | 8 lines, as A2 | 601, 0 |

**The cache serves whichever was read last and says what it dropped**: the image coming back finds what the other
left of it (334 MiB), takes the room back from the other, and the directory stays at its 600 MiB. The read of A
took 6.1 s at first and 1.1 s on its returns.

**One title, nothing changes** (n447h1, n447h2; 08:15-08:35, boot 7d59c0ae, 0 GPU lines; the dropping build
after `cargo fmt`, binary `481e0a7c`; a fresh private reflink copy of the shared cache, 8,192 MiB; automatic stored
mode; total from the drive 33,058-33,074 MiB):

| | n447h1 (fills) | n447h2 | before the dropping: n447d1 / d2, e1 |
|---|---|---|---|
| asked of the NAS file, 600 s | 4,293 MiB | **307 MiB** | 1,534 / 300, 146 |
| decoded | 8,310 MiB | 576 MiB | 1,641 / 373, 200 |
| decoded again | 0 | 0 | 0 |
| dropped lines | 0 | 0 | - |
| load marks | 65 / 130-135 s | 55-60 / 125-130 s | 55-60 / 125-130 s |
| lowest available memory | 880 MiB | 611 MiB | 1,164 / 1,131, 772 |
| bc5-mount RSS, max | 89 MiB | 86 MiB | 78-80 MiB (n447f1/f0) |

(h1 starts from the shared cache's 8.2 GiB, where d1 started from 15.5 GiB, so it fills more.) Under its total the
cache behaves as before the change: nothing dropped, the same few hundred MiB asked of the NAS on the second run,
no repeats. The mount holds about 8 MiB more (the minutes of use for 815,000 blocks and their copy for the file).
Two earlier attempts (n447g1, g2) did not start: another session took the lock in the same second.

**rustfmt** (the maintainer's yes, relayed by the top session): `rustup component add rustfmt` in `~/bc5-toolchain`
(rustfmt 1.8.0; no host package). `cargo fmt --check -p bc5-mount` found 9 places in three files of this
experiment's changes; formatted in a commit of its own (c0131fc5); the check is clean, and clippy and the tests
pass on the formatted source.

### 12. The third title started from its package on the NAS (2026-11-26 08:41-10:15; the maintainer's yes) [M]

Nobody had started this title from its package; exp 0439 runs the installed folder. Runner `t3_0447.sh`: the package
(118.5 GB, NFS) mounted by the private bc5-mount `481e0a7c` at a private mountpoint with a private disk cache,
EMPTY before the first run; exp 0439's pinned private normal build `138e6779` through a copy of its launcher with
one line changed (the log file), started through the user manager, with exactly the words of the maintainer's test
launcher for this title (exp 0439's `k439/t3-test.sh`: they are that private build's; none added here), the game
directory and its fakelib pointed at the mount; a private copy of exp 0439's read-only save snapshot; no pad
input; a shot every 3 s into the private screens folder; boot 7d59c0ae, no GPU line before or after either run.

**The files first** (`cmp3_0447.sh`, no run): the package and the installed folder hold the SAME files (13 hashed:
the executable, the fakelib and system-module directories, their "orig" copies, the parameter file; no difference).
The "orig" copies are inside the package: in both trees the executable differs from its "orig" (same size), the
three fakelib modules (Agc, AgcDriver, Psml) differ from their "orig", "fakelib orig" holds two more (Ampr,
PlayGo), and the one system module equals its "orig". So nobody changed the installed folder: the package of 11-20
ships modified files as current with the originals beside them, and a package start runs exactly what exp 0439's
folder starts run. No record read here says who made the package that way.

**It starts and plays from the package.**

| | y447a: first start, cache empty | y447b: second start, cache holding 9.0 GiB |
|---|---|---|
| mount comes up | 1.0 s | 1.0 s |
| asked of the NAS file (trace) | **4,475 MiB in 300 s** | **26 MiB in 405 s** |
| served to the title by 60 / 125 / 300 s | 3,124 / 4,266 / 5,313 MiB | 5,421 / 5,537 / 5,565 MiB |
| decoded | 7,964 MiB by 300 s | 2 MiB |
| from the disk cache | 133 MiB | 9,235 MiB |
| decoded again / dropped lines | 0 / 0 | 0 / 0 |
| screen: logos | from the first shot at 5 s to 20 s | the same |
| screen: black with the loading spinner | from 23 s, **still there at 300 s** | 23 s to 58 s |
| screen: the opening picture | not within 300 s (the counters go flat at about 340-600 s) | **from 59 s**, in the game by 149 s |
| flips in the first 300 s | 11,317 | 6,056 |
| lowest available memory | 3,146 MiB (300 s) | 2,368 MiB (420 s) |
| bc5-mount RSS, max | 144 MiB | 144 MiB |
| I/O pressure full, max | 19 % | 18 % |

- **The first start from the NAS is slow, the second is not**: with the cache holding what the start reads, the
  title is past its loading screen in 59 s and asks the NAS for 26 MiB; cold, it is still loading at 300 s and
  asks for 4.5 GiB. (The top session's figure for the installed folder: 6.3 GB read by 125 s; no start from the
  folder was run here, so the folder's own time to the picture is not in this table.)
- The mount decodes and reads AHEAD more than the title takes: 7,964 MiB decoded for 5,313 MiB served cold, and
  9,235 MiB read from the disk cache for 5,575 MiB served warm. Cold, that surplus is fetched from the NAS; it is
  the decode-ahead of 2 MiB per in-order stream (section 10 measured that it gains little; here is what it costs
  on a network source: about half as much again). Not changed here.
- The memory guard of 1,200 MiB was never near: this start with this save stays above 2.3 GiB available for seven
  minutes.
- bc5-mount holds 144 MiB with this package (89 MiB with the second title's): its map and the minutes of use grow
  with the image.

**Where the time goes** (the mount's counters every 5 s; exp 0439's installed-folder starts reach the level at
30-36 s, the top session's figure):

| seconds | y447b (cache filled): served, read from the disk cache | y447a (cold): served, decoded |
|---|---|---|
| 0-20 | 101 MiB, 197 MiB (the logos: the title reads nothing) | 101, 104 MiB |
| 20-30 | +1,163, +1,229 MiB | +777, +801 MiB |
| 30-40 | +3,035, +3,444 MiB | +597, +637 MiB |
| 40-50 | +939, +2,828 MiB | +1,003, +1,037 MiB |
| 50-60 | +183, +1,158 MiB | +646, +657 MiB |
| by 60 | 5,421 MiB: the spinner ends at 58-59 s | 3,124 MiB |
| later | flat | 4,266 MiB by 125 s, 5,313 by 300 s, flat near 5.6 GiB from 340-600 s |

- With the cache filled the start is: 20 s of logos in which the title reads nothing, then 5.2 GiB served in about
  30 s, about 190 MiB/s, and the picture at 59 s. No decode (2 MiB) and no NAS (26 MiB): the 20-25 s more than the
  folder's start are the mount's own serving rate out of the disk cache, the same one-stream limit sections 6 and
  10 measured on the first title, with 1.6 times the bytes read from the cache as served (the look-ahead).
- Cold, the same 5.3 GiB take until 300 s and more: the title's reads go to the NAS one after another (222 a
  second in the first minute, 23 MiB/s asked, then about 90 a second and 13 MiB/s; the share gave 190 MiB/s to
  eight parallel readers in section 9). So a first start from the NAS is some five to ten minutes to the picture,
  every later one about a minute, as long as the cache keeps the start's 9 GiB.
- After the spinner: a camera shot of the opening scene at 59-62 s, the character in the game by 149 s (the save
  snapshot continues a game; there is no title screen on this route).

**A fault of this runner, 08:45-09:58.** y447a's first 300 s are as planned and are what the table uses. Then the
runner did not stop: after its loop a bare `wait`, meant for the last screenshots, also waited for bc5-mount, which
runs until the unmount. The emulator ran 73 minutes with the BOX-LOCK line held, until the session's ssh timed out
and the emulator was ended by hand (its own command line checked), the package unmounted, and the runner released
the lock; another session took the box 6 s later. No GPU line, no second emulator at the same time. Fixed: a
bounded sleep in place of the `wait`, and the queue runs the runner under a hard time limit. What the 73 minutes
show besides: served flat at 5.6 GiB from 600 s on, a steady 18.6 flips a second, 3.0 GiB available at the end,
the unit's memory peak 10.8 GiB, no fault.

### 13. The first start from a non-local package: a look-ahead rule, built twice, no gain (2026-11-26 10:30-12:35) [M]

The order: the cold read of a non-local package (the third title's first start was "five to ten minutes"). Design:
`DESIGN-cold-fetch.md`. Bake candidate first, for the record: commit b553cb7b (the cache changes of sections 8, 9
and 11, `fuse.rs` equal to main's) = binary `79ec306d`, clippy `-D warnings` clean, tests pass, `cargo fmt --check`
clean.

**Version 1** (commit 198217e1, binary `0bf2984d`): while the source is not local and a block was fetched from it in
the last 2 s, the FILE-level look-ahead is 16 MiB in 1 MiB jobs on the idle workers. **Version 2** (9914cac0,
d8808f37; binary `90f77220`): when a read has to fetch a block, the blocks stored within 2 MiB behind it IN THE
IMAGE'S OWN ORDER are queued and fetched on the idle workers (`take_ahead` / `fetch_ahead`); the file-level window
is main's again. Both: nothing on a local source, nothing when the cache serves, everything through the disk
cache's `put`, `BC5_MOUNT_COLD_FETCH=0` as the same-binary control. Each compiled first time; clippy clean, tests
pass (one test each), fmt clean.

Between the versions, a simulation on the traces (`ahead0447.py`): how many reads an image-order window would have
served. Third title cold (y447a): 1 MiB 82 % of the reads for 1.25 times the bytes asked, 2 MiB 89 % for 1.41, 16 MiB
96 % for 3.1. Second title, first 135 s (n447b): 2 MiB 93 % for 0.98. The files lie one after another in the package
and the titles walk them in that order. (My "74 % of reads continue an earlier one" in the design was misread as
file-level order; most of it is one request covering several blocks.)

**Third title, first start, empty private cache** (`t3_0447.sh`, binary 138e6779 and its words as in section 12, boot
1c0907b4, no GPU line in any run; "picture" = the first shot that is not the loading screen):

| run | build, rule | picture at | served by 60 / 125 / 200 s | asked of the NAS | decoded | lowest available |
|---|---|---|---|---|---|---|
| y447a (11-26 08:45, section 12) | before the rule | not within 300 s | 3,124 / 4,266 / 4,853 MiB | 4,475 MiB in 300 s | 7,964 | 3,146 MiB |
| y447c 11:04 | v1 on | about 195 s | 3,696 / 4,900 / 5,491 | 6,031 MiB in 420 s | 10,468 | 1,897 |
| y447e 11:22 | v1 off | 164-167 s | 3,821 / 5,077 / 5,605 | 5,361 MiB in 222 s | 9,446 | 1,011 (guard, 212 s) |
| y447f 11:44 | v2 on | about 192 s | 2,581 / 4,723 / 5,491 | 5,877 MiB in 420 s | 10,765 | 2,851 |
| y447g 12:26 | v2 off | about 199 s | 2,333 / 4,645 / 5,491 | 5,001 MiB in 418 s | 8,973 | 1,289 |

(y447e ran right after y447c without the page-cache drop: not a clean control. y447f and y447g had the package's
page cache dropped first; y447f's cache total was only 8.2 GiB because this experiment's own earlier test caches
had filled the drive, and it reached that total during the run. Warm control on y447c's cache, y447d: picture at
53 s, 130 MiB asked of the NAS, decoded 163 MiB: as y447b.)

- **Neither version shortens the first start.** v2 on against off: 192 s against 199 s to the picture, the same
  served curve, 18 % more bytes asked of the NAS. Not proposed; the rule stays out of the bake candidate.
- **The diagnosis it was built on was wrong** [M]: the NAS is not what the cold start waits for. In its fast phase
  the title is given 60-70 MiB/s of the share (20-40 s into the start), where one stream of the same kind of reads
  gets 127 MiB/s from it (section 9); the phases at 13-15 MiB/s are the title asking little (45-60 s into y447f it
  takes 50 MiB per 5 s), not the share answering slowly. What bounds the fast phase is again the mount's one-stream
  serving (about 115 MiB/s decoded here), section 6's limit.
- A first start today is about three minutes to the picture, not five to ten; y447a's long tail of the day before
  is not explained (the same emulator build and words).

**The page-cache drop** (the top session's question): `dd if=<package> iflag=nocache count=0`, that is
`posix_fadvise(POSIX_FADV_DONTNEED)` on the whole file, no sudo. Checked with `fincore` on the NFS file after
y447g: 159 MB cached before the drop, 0 bytes after. (So little was left after a run at all: the title's memory
pressure had already evicted the rest, which also bounds y447e's doubt.)

**Memory** (`memw0447.sh`, /proc/meminfo every 2 s, during y447f and y447g):
- Dirty pages reach 0.9-1.25 GiB in the first minute of a cold start, with the rule on or off: the disk cache's
  writes waiting for writeback. They fall under 0.3 GiB by two minutes. That is memory a title at the wall does
  not have (the second title keeps 0.6-1.1 GiB available): the cache's writes need a bound (write back every so
  many MiB and drop the pages), NOT built.
- Otherwise "available" in these runs is nearly all file cache (2.9 GiB available = 0.2 free + 2.9 file cache at
  the end of y447f): the title holds 10.2 GiB of shared memory. exp 0439's own run of the same title from the
  installed folder, caught by the same sampler at 11:57-12:00, sits at 1.2 GiB available with 12.0 GiB of shared
  memory: y447e's 1,011 MiB at 212 s is the title in the game, not the cold fetch. The rule itself adds nothing
  measurable (v2 on 2,851 MiB lowest, off 1,289 MiB).
- Second title cold with v1 on (n447j, empty cache, 600 s): 13,611 MiB asked, 4,890 MiB up to 135 s, the load
  after the last press ends at about 150 s, lowest available 596 MiB (the runner's guard ended it at 595 s; the
  same title's runs from a filled cache: 576-1,164 MiB), mount RSS 93 MiB. No empty-cache control without the rule.

**The drive, a fault of this experiment's housekeeping.** Each cold run got a private cache directory and the
finished ones were left: by 12:25 four of them held 45 GB and `/var/home` was at 38 GB free (92 % full) while other
sessions measured. Removed at 12:26 on the top session's order (83 GB free); from then one test cache at a time.
What it showed about the limit rule: four directories each took half of the space above the 32 GiB floor at their
own start (88 -> 60 -> 46 -> 39 GB free), so the drive never went under the floor, and one shared directory would
have stopped at about 60 GB free; but 39 GB free is 92 % of this drive, and its trouble of 11-25 began at 14-21 GB:
**the 32 GiB floor is low for this drive**. A number for the maintainer (for instance 64 GiB, or a share of the
drive).

### Follow-up, not this experiment's order

exp 0446's run n446p3 (2026-11-26 01:29, the second title from its package on the NAS, shared lean): bc5-mount's
`rchar` grew by 49.7 GB in 600 s, about 4 GB a minute in a standing scene [exp 0446's figure, not read here].
exp 0415's run long1 of 11-12 read 34.5 GiB of APR data in 873 s, so steady reading during play is not new [R].
`rchar` counts the image, the disk cache's file and every other read of the process; whether the title re-reads, or
the package path's 32 MiB decode cache does not hold what it re-reads, is not measured (`BC5_MOUNT_STATS` prints
"decoded again").

## Verdict

**The question** (since when does the first title load long, and why): no regression is shown. Its level load is 29-36 s
in every state measured on 2026-11-26 (drive loaded or quiet, 54-100 GB free, host-built or container-built mount,
direct APR reads on or off, parallel APR reads 0 or 8, private or shared mount), against 26.1-28.6 s on the screen
on 10-23 by another method; the intro's pace is unchanged since 11-12. What the maintainer saw on 11-25 came with
the drive 98 % full and I/O pressure; that state was removed before it could be traced, so its share is not
measured here (exp 0446 measured that added disk load lengthens the load and makes textures late).

**Why the load takes half a minute** [M]: mostly one read stream. The emulator's APR worker is busy 70-100 % of the
load; the mount serves that stream at 150-165 MiB/s while it gives 620-680 MiB/s to eight readers, and the drive
answers the load's reads in 7-8 s. Part is the title's own work: with the reads made 10-20 % shorter the load's
end moved by 1-2 s (section 10).

**Changes, all on this branch, private builds, nothing deployed:**
1. The package disk cache's limit from the drive, one total for the directory, and uncompressed blocks kept when
   the package is on a network file system (sections 8, 9; binary `1e88a4e3`): the second title asks its NAS for
   0.15-0.3 GiB in ten minutes instead of 24.3 GiB, with no memory cost and both loads of the route about 10 s
   earlier. **This is the result worth a bake**, after: `cargo fmt --check` (rustfmt is not installed on the box),
   the maintainer's word on the two numbers (50 %, 32 GiB floor), and the HANDOFF rows (`HANDOFF-rows.md`, a draft).
   Follow-up, not built: dropping least recently used blocks (today a title beside a full cache reads its source).
2. Decode-ahead in pieces, `BC5_MOUNT_AHEAD_PIECES` (section 10; binary `84128335`): small; not proposed for a bake.
3. Read policy: no read-ahead on the image for either measured title (replays, sections 5 and 9); none measured
   for the third.

Not done: order (1) as an emulator change (several read threads for one command buffer exist already and make no
difference on the first title; running buffers out of order needs the console's rule, for which I have no source).

**On the box** (lesson R75, 2026-11-26 07:25): `~/bc5-work/exp0447` holds 62 MiB: the scripts, `bin/` with the
three private bc5-mount binaries (`84128335`, `1e88a4e3`, `7d5125ca`), the run records under `raw/` (traces, play
logs and counter files compressed with zstd) and the benchmark result files. Removed: the private cache copy
(18.0 GiB; the only disk cache is the shared `~/bc5-data/cache/bc5-mount`, 8.2 GiB, as it was before this
experiment), the build trees, the per-run working directories with their save copies. Nothing of the raw records
is in git (they name the titles' files or are large); the figures above are what was read from them.
Void: n447s1 (stopped after 64 s on a boot with a GPU line), the replay attempt of 03:06 (cut by a reboot),
r447t0 (an outlier right after a reboot), n447f0 (ended at 343 s by the runner's own memory guard).
