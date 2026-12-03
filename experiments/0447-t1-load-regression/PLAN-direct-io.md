# Experiment 0447: plan for F, the served files without the kernel's second copy

Status 2026-11-26 22:45: a plan. One run exists (p447c, section 17: the second title, normal build, filled cache:
file pages flat at 735-772 MiB against 0.4-4.8 GiB, swap 494 against 753-808 MiB, the title ran its 600 s).

## 1. What F changes, from the code and the kernel's rules

Today `open` of a served file answers `FOPEN_KEEP_CACHE` (`fuse.rs`): the kernel keeps the decoded bytes of every
buffered read and answers a second read of them itself. With `BC5_MOUNT_DIRECT_IO=1` it answers
`FOPEN_DIRECT_IO`: every read comes to the mount, nothing is kept by the kernel, and the kernel does no read-ahead
on the file.

- Reads: the emulator's APR reads are direct already (they pass the kernel's copy by today); its plain reads and
  the loads of modules are buffered and are what F changes. A re-read then costs a trip to the mount: its 32 MiB
  (package) or 1 GiB (image) decode cache, then the disk cache, then the source.
- Mappings: a PRIVATE mapping of a direct_io file works (the kernel fills its pages by reads). A SHARED mapping is
  refused (`mmap` fails with ENODEV) unless the mount asked for `FUSE_DIRECT_IO_ALLOW_MMAP` at init, which the
  kernel has since 6.6 (the box runs 7.3). TODO(verify): the flag's name and number in the kernel's
  `include/uapi/linux/fuse.h`, and whether fuser 0.15.1 (our version) lets a file system set it; if not, the
  mount cannot ask for it without a newer fuser or a patch, and that is a dependency question for the top.

## 2. Which opens map a served file shared: how to find out

The mount cannot see it: FUSE sends no message for `mmap`, and `open`'s flags do not say what the opener will
map. The mount logs neither open flags nor faults today. Without a debugger:

1. **The emulator's own maps.** During a run of each title, every 5 s: the lines of `/proc/<emulator pid>/maps`
   whose path lies under the mount point, with their permission field (`r--s` shared, `r--p` private) and size.
   A file mapped shared shows there for as long as it is mapped; the sum of the private ones says how much of the
   served data sits in the title's own memory rather than in the kernel's copy. Read-only, a few lines of shell
   beside the sampler; one run per title on today's shared mount is enough.
2. **The patch's source.** BC5's own code maps only memfds shared (two places in patch 0001, both
   `memfd_create`); what KytyPlus itself does for a guest `mmap` of a file and for its loader has to be read in
   its tree on the box (`~/src/KytyPlus`), grep for `mmap(` with a file descriptor: a guest file mapping that
   becomes a host file mapping is the case that matters.
3. **The failure itself.** With F on, a refused mapping is an error line in the emulator's log (the errno 19) or a
   crash at once; a clean 600-s run with the route's loads (p447c) is weak evidence that the second title maps
   nothing shared on that route.

## 3. If a title does map a served file shared

Answer per file, not per mount, in this order of preference:

a. **Let the kernel do it**: `FUSE_DIRECT_IO_ALLOW_MMAP` at init. The kernel then serves a shared mapping of a
   direct_io file through its page cache for that file only; everything else stays uncached. No list, no rule in
   the mount. Needs the verification of section 1.
b. **Invalidate instead of direct_io** (arm F2): keep `FOPEN_KEEP_CACHE` off and direct_io off, and after a read
   is answered tell the kernel to drop that file range (`FUSE_NOTIFY_INVAL_INODE`; fuser's notifier). Mappings
   work as today, the second copy does not stay. Cost: one notification per read, and the kernel's read-ahead
   stays on (the mount's own decode-ahead already covers in-order reads). To be built only if (a) is not to be
   had.
c. Not proposed: a list of files or a per-title word (the maintainer's rule: nothing keyed on a title), and
   nothing remembered between mounts.

## 4. The measurement (tomorrow, on the top session's slots)

One private build: the bake candidate plus F behind its word (and F2 behind a second word if section 3 needs it).
Lean emulator builds only (frame rate and load marks count on lean), MangoHud's frame log, the same scripted
route per title, each run on a stock boot with no GPU line, behind the lock; a pair = F off, F on; **3 runs per
arm**, arms alternated (off, on, on, off, off, on) so a drift of the boot does not fall on one arm.

| title | source and cache | route, length | marks |
|---|---|---|---|
| first | local image (no disk cache; decode cache 1 GiB) | the scripted route to the level, 180 s | level load (s), flips/s after it, frame-time p99 and worst gap from MangoHud, a read outstanding (timing lines), file pages |
| second | NAS package, filled cache | its launcher's route, 600 s | load to play (s), flips/s in the fight part, frame-time p99, swap, file pages, pressure |
| third | NAS package, filled cache (private, as in section 12) | start to the first picture and 120 s after, 300 s | picture (s), frame-time p99, file pages |

Beside each run: the sampler every second (the meminfo split, pressure, swap) and the maps sampler of section 2.
The page cache is emptied of the source and the cache file before each run (`dd iflag=nocache count=0`), so
every run starts alike; the first run after a boot is a discarded warm-up.

What decides: F becomes a default only if on all three titles the load marks and the frame-time p99 are not worse
beyond the spread of the three runs, no mapping fails, and the file pages fall as in p447c. If the first title
loses (its modules and plain reads are re-read through the mount at 60 fps), F2 or a rule by the source's kind is
measured before anything is proposed.

Runs: 3 titles x 2 arms x 3 runs = 18, plus 3 warm-ups: about 2 h 20 min of box time with the waits.
