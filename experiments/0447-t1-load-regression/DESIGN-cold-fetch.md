# exp 0447: the first start from a package that is not local (design, before the code)

Marks: [M] measured in this experiment, [C] read in the code, [I] inferred.

## The problem

A title started from its package on the NAS is at a picture in about a minute once the disk cache holds its start
(third title 59 s, 26 MiB asked of the NAS; second title's marks at 55-60 / 125-130 s, 0.15-0.3 GiB asked in ten
minutes) [M]. The FIRST start is the slow one: the third title is still at its loading spinner after 300 s and
has its 5.6 GiB only at 340-600 s [M].

Why [M]: cold, every block the title wants is fetched when it asks, one request after another: 222 reads a second
in the first minute at 23 MiB/s asked of the share, then about 90 a second at 13 MiB/s (y447a's trace), median
126 KiB a read, about 4 ms each on NFS. The same share answers the same kind of reads at 190 MiB/s when eight ask at
once (section 9). The share is idle nine tenths of the time while the title waits.

What exists [C]: for a file read in order, bc5-mount queues the next 2 MiB as ONE job that decodes block after
block (`fuse.rs` `decode_ahead`, `PREFETCH`); those blocks are fetched from the source one at a time too.

## The rule (run time; no title, no list, no word needed)

While BOTH hold, the look-ahead of a file read in order is wider and runs in several streams:
1. **the package is not on a local block device**: the `statfs` type already used for keeping stored blocks
   (`source_is_remote`: NFS, SMB/CIFS, FUSE, NCP, Ceph, 9p, AFS, Coda);
2. **the title's reads are missing the disk cache now**: a block had to be fetched from the source within the
   last 2 s, and the disk cache is attached and can take blocks (it is under its total or can drop something, and
   the drive is above its floor).

Then, in `decode_ahead`: the window is `COLD_WINDOW` (16 MiB) instead of 2 MiB, queued in 1 MiB jobs on the idle
workers, one worker always left for the read the title waits for. Each job fetches and decodes its blocks and puts
them into the disk cache; a block already in the decode cache, in flight, or in the disk cache costs no source read.
Nothing else changes: which file counts as read in order, the skip of blocks in flight, the pool.

**It does nothing** on a local source (condition 1), and nothing once the cache serves (condition 2: no miss, no
wide window), so y447b and the first-title figures are the controls: they must come out as they are.

**Bounds.**
- Memory: none added. The jobs decode into the existing decode cache (32 MiB for a package) and hand each block to
  the disk cache; at most 7 jobs of 1 MiB are in flight.
- Drive: every block goes through the disk cache's `put`, so the total, the 32 GiB floor and the dropping rules of
  section 11 hold; when the cache cannot take blocks the wide window is off (fetching ahead into nothing would
  only spend the share).
- The share: at most 7 streams, and only while the title itself is reading in order from a cold cache.
- Waste: blocks fetched ahead that the title never asks for. Today's 2 MiB look-ahead already decodes 1.5 times
  what is served on this title cold (7,964 for 5,313 MiB); 16 MiB will fetch more than that. They are not lost:
  they sit in the disk cache under its total and are the first candidates when the title reads on. The measure of
  it is "decoded" against "served" on the cold run, and the bytes asked of the share.

A word for the test build only, to have the A/B in one binary: `BC5_MOUNT_COLD_FETCH=0` turns the rule off. The
verdict decides whether the word stays.

## Expected gain [I]

- Third title, first start: 4.5 GiB to bring from the share. At the share's parallel rate (190 MiB/s measured with
  8 readers; say 120-150 MiB/s with 7 streams beside the title's own) that is 30-40 s instead of 300-600 s, plus
  the decode of about 8 GiB at 3.6 ms/MiB spread over the workers (about 30 s of CPU, a few seconds of wall).
  If the files are read in order as the image-level trace suggests (74 % of reads continue an earlier one), the
  loading screen should end in the order of one to two minutes instead of five to ten. If the title jumps between
  many small files, the gain is smaller: the first read of a file starts no look-ahead.
- Second title, first start: it asked the share for 24.3 GiB in ten minutes before the cache change, 5.9 GiB of
  that up to play (135 s), and streams about 40 MiB/s while standing in a scene. The start's loads should move
  toward the warm marks (55-60 / 125-130 s against 65-70 / 135-140 s); in play the stream becomes local as it is
  fetched ahead. Its memory is the constraint (0.6-1.1 GiB available): this rule adds none, which is why it puts
  to disk and not to RAM.

## What is measured after the build

1. Controls: the third title warm (y447b: spinner ends 58-59 s, 26 MiB asked, decoded 2 MiB), the first title's local
   image (the benchmark's 656-683 MiB/s and 3.8 ms/MiB): unchanged, with the rule compiled in.
2. Third title cold (an empty private cache): the second at which the spinner ends, the bytes asked of the share,
   decoded against served, the lowest available memory, the mount's RSS; with the word `=0` as the same-binary
   control (y447a's figures).
3. Second title cold: the 600-s route's marks, bytes asked, lowest available memory.

## Second lever, noted, not in this change

Out of a FILLED cache the mount serves one stream at about 190 MiB/s and reads 1.6 times what it serves (y447b:
9,235 MiB from the cache for 5,575 MiB served); the same one-stream limit as on the first title (sections 6, 10). That is
the 20-25 s between a filled-cache package start (59 s) and the installed folder's (30-36 s).
