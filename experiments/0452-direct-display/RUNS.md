# Experiment 0452: box test series, one entry per series

What every series of box runs showed. Raw records that hold title data stay off git; run tags are the names of their
folders on the box under `~/bc5-work/exp0452/`. "Clean" means the run presented to its end with exit 0 and no GPU kernel
line. Titles are "first", "second" and "third" (`README.md` of the repository names them). Since 2026-12-04 a title's
first failure ends its runs in a series.

## 2026-12-07

### Slot A (15:11:40 to 15:11:54, kernel 7.3.5-ogc3.1, the ten-ring module: num_kcq 11, compute_pin 1)

`kit/slotA_wl452.sh` (set A), kit `7614fe68`; the presenter built on the box (archive `658433fc`, display-min
`d6952ec3`, clang 21.1.8, 0 warnings). display-min only, CPU-filled buffers, no command submission. Lock taken and
released by the script; GPU kernel lines since boot 0 before and after.

| case | buffers | shown | zero_copy | on time | deadline in use | commit to presented |
|---|---|---|---|---|---|---|
| m-list | - | - | - | - | - | XB30 with `0x0200000000801b02` listed (427 format pairs, dmabuf v5, fifo, syncobj) |
| m-vram | 2 VRAM BOs, 4K XB30 tile 27 | 300 | 95 % | 297 | 8.33 ms | 16.69 ms mean |
| m-udmabuf | 2 udmabufs, the same | 299 (1 held) | 0 % | 298 | 3.70 ms | 16.66 ms mean |

Raw: `raw/slotA-20261207/` (home paths replaced by `~`). The first try refused on bc5-gpu-watch's start banner, which
the GPU-line pattern matched; the banner is excluded since (kit `7614fe68`).

**Reading.** The 11-28 result of exp 0443 holds on today's kernel and module (F959): a VRAM buffer is scanned out, a
udmabuf of guest memory is composited. The cause is F960 (README R2).

### Set C (15:40:49 to 15:41:16, the same boot)

`kit/slotA_wl452.sh --set C`, kit `2cbc5af5`; the presenter rebuilt with `bc5::display::VramCopy` (archive `c0a6b3cf`,
display-min `c12515cd`, 0 warnings). m-copy and m-copy2 copy each udmabuf frame on SDMA (ring 0) into one of two VRAM
BOs (63.8 MiB of VRAM) and present the VRAM BO. GPU kernel lines since boot 0 before and after; lock released.

| case | shown | zero_copy | on time | copy wait mean / p50 / p99 / max | commit to presented |
|---|---|---|---|---|---|
| m-vram | 300 | 95 % | 297 | - | 16.708 ms |
| m-copy | 300 | 95 % | 297 | 0.619 / 0.587 / 0.607 / 5.591 ms (submit p50 0.019) | 16.257 ms |
| m-udmabuf | 298 (2 held) | 0 % | 4 (295 missed) | - | 33.141 ms |
| m-copy2 | 300 | 95 % | 297 | 0.607 / 0.593 / 0.609 / 3.942 ms (submit p50 0.019) | 16.351 ms |

Raw: `raw/slotC-20261207/` (home paths replaced by `~`).

**Reading.** One SDMA copy of a 4K XB30 frame (33.4 MB) costs about 0.6 ms of CPU wait and makes the frame a scanout
candidate (zero_copy 95 %, as a VRAM-born buffer). m-udmabuf in this set ran with the 8.33 ms deadline in use and
missed 295 of 298 frames (one frame late each), against 3.70 ms and 298 on time in slot A; a guess, not checked: KWin kept the deadline
it had used for the scanned-out case before it; not repeated, noted only.

### Titles, lean, way 1 against option C: the attempts of 15:43 to 16:03 (none counts)

`kit/ac452.sh` (one systemd unit per arm through the pinned runners of exp 0448, `za114t-pinned.sh` for the first
title, `zs114t-pinned.sh` for the second), the private lean build emu3 (u1's build root + wl452/vc452, lean `943de0fa`,
normal `22aacbd4`). Arms: N the control (no `KYTY_BC5_WL_*` word: the Vulkan path of the same build), A way 1
(`KYTY_BC5_WL_PRESENT=1`), C option C (plus `KYTY_BC5_WL_COPY=1`). `kit/mem452.sh` samples memory every 2 s from 15:52.

- 15:43, first title A1: never started. Exp 0451's run u58 took the box at 15:43:03 (a coordination miss of the top
  session), hung the GPU (comp and gfx timeouts) and the box rebooted at 15:45:11. A1 waited behind u58's lock.
- 15:47 and 15:52, first title A1 and then N1 (the control): both boxes went down with no GPU line, from memory
  pressure (N1 went from 11.37 GiB available to 511 MiB with GTT at 10.2 GiB; oomd acted). The cause was the top
  session's always-on ftrace ring for exp 0451 (128 MiB per CPU, 2 GiB unswappable), removed at 15:57; the idle box
  had 11.4 GiB available against 13.9 GiB without it. The control went down as well, so way 1 was not the cause.
- 15:58 and 15:59, second title A1 and C1 (boot 15:54, the ring removed at 15:57): gfx ring timeout at 165 s (A1,
  16:01:41) and at 77 s (C1, 16:03:04), reset done, exit 86 (lean fault records, no page fault). C1 started on a boot
  that already had A1's GPU lines: the runner checks the kernel log only at its own start and then waited behind
  A1. `ac452.sh` since waits for a free box first, then checks, then starts. Both ran with fp439 on (next entry).

### First title, lean, N A C A C (boot 16:04:44, kernel 7.3.5-ogc3.1, ten-ring module 0011)

Arms of 200 s each (the runner's stop). The top session asked at 16:10 to turn off the shared build's flat-aperture
rewrite (fp439, `BC5_DIRECT_FLAT_APERTURE`, a soft default) in every remaining arm: module 0011 gives every graphics
VMID the console's apertures (`bc5_sh_mem_bases=0x80007000`), so the rewrite changes correct programs. The words
`BC5_DIRECT_FLAT_APERTURE=0 BC5_DIRECT_FLAT_APERTURE_PIECES=0` are in every arm after A2, controls too (`ac452.sh`
md5 712a1a60). fps: MangoHud for N (it sees only Vulkan frames); way 1's own frame log for A and C (MangoHud's
columns, from `presented`).

| arm | fp439 | ended | flips/s (run; after 600 frames) | zero_copy | late | MemAvailable min | GTT max |
|---|---|---|---|---|---|---|---|
| N1 | on | 16:08:37, exit 0 | 56.58 (10741 frames / 189.8 s) | - | - | 200 MiB | 12964 MiB |
| A2 | on | 16:12:17, exit 0 | 19.84; 19.96 | 0 % | 0 | 272 MiB | - |
| C1 | off | 16:15:44, exit 0 | 29.77; 29.95 | 100 % | 0 | 324 MiB | 13030 MiB |
| A2b | off | 16:19:27, exit 0 | 19.89; 19.98 | 0 % | 0 | 163 MiB | 13028 MiB |
| C3 | off | 16:23:03, exit 0 | 25.02; 29.92 | 100 % | 0 | 148 MiB | 13028 MiB |

No GPU kernel line on the boot before, during or after (series end 16:23:15, 0 lines). Option C's SDMA copy waited
0.59 to 0.68 ms on average per 600 copies, at most 1.30 ms. A shows a frame every 3 vblanks, C every 2.

**Reading.** Way 1 does not raise the first title's memory use (its minimums are inside the control's band, GTT the
same 13.0 GiB) and runs clean, but it caps the frame rate at 20 (A) and 30 (C) flips/s against 56.6 on the Vulkan
path. Cause, read in the source (emu3 `videoOut.cpp`): FlipQueue processes only a Ready front request, and way 1 left
the committed flip as the front (Presenting) until its `presented`; so flip N+1 was committed only after N was shown,
at the next window: 2 refreshes a frame on scanout, 3 composited. The presenter itself paces only to the vblank grid.
The title was not the one waiting. The fix, the latch rule (`KYTY_BC5_WL_LATCH`, tag wl452l, the top session's go
after this series): a committed flip leaves the front at once and completes at the vblank that latches it (the
previous buffer's release, or its own `presented`), as a console's flip does.

### Second title, lean, N1 and A (the same boot, fp439 off in both)

`ac452.sh "N A" zs` (`zs114t-pinned.sh`, 420 s per arm; its key gate counts MangoHud frames), with
`BC5_DIRECT_FLAT_APERTURE=0 BC5_DIRECT_FLAT_APERTURE_PIECES=0`.

| arm | ended | keys | flips/s | MemAvailable min |
|---|---|---|---|---|
| N1 | 16:30:23, exit 0 | at 16 s | 37.41 (MangoHud, 250 s; median 16.8 ms, p99 83 ms, 349 frames over 50 ms) | 1030 MiB |
| A | 16:37:42, exit 0 | none | 18.99 (frame log, 406 s; zero_copy 0 %, no late frame) | 1505 MiB |

No GPU kernel line (series end 16:37:54, 0 lines).

**Reading.** A pressed no keys: way 1 makes no MangoHud frames, so the route's gate never opened and A stayed on the
title screen. A1 of 15:58 (fp439 on) hung the gfx ring at 165 s in that same state, and C1 at 77 s; today's A
(fp439 off) ran its 420 s there clean. One run against one: it points at module 0011 with the fp439 rewrite as the
second title's hang, not at way 1, and does not prove it. Before the next second-title A/C the gate must count way 1's
frame log (or the route needs a fixed key time).

### emu4, the latch rule (wl452l), both titles (boot 17:50:30, cold cache)

The private build emu4 (kit 565016d7: emu3 plus the latch rule; lean 80478f0a, normal 390c0bb1). A and C carry
`KYTY_BC5_WL_LATCH=1` and the fp439 off words. Before the series: bc5-pin health "healthy" (bc5_vm_nohole=4,
sh_mem_bases 0x80007000), no GPU line, 81 GB free, MemAvailable 13.9 GB, no ftrace ring. The series held its own
BOX-LOCK line between arms (`ac452.sh` 7f9ac1f1). **Cold:** the top session had emptied the shared bc5-mount cache
before this boot, so the second title's runner made its cache copy anew and every second-title arm loaded from the NAS
(load times and early stalls do not compare with the warm series; steady flips/s do). The gate of `zs452-pinned.sh`
counts way 1's frame log (the keys came at 37 s and 20 s). "Split" is how the latch rule completed the flips: by the
previous buffer's release / by the flip's own `presented`. The two way-1 gaps found during this series hold here: the
flip label is cleared at record time (wc452, below), so these fps are an upper bound.

| title, arm | ended | flips/s (run; after 600 frames) | split | MemAvailable min | display buffers |
|---|---|---|---|---|---|
| first, A1 | 17:55:12, exit 0 | 29.78; 29.96 (composited, 1 late) | 3598 / 3 | 189 MiB | 2 |
| first, C2 | 17:58:48, exit 0 | 29.50; 29.94 (zero_copy, 0 late) | 3599 / 1 | 143 MiB | 2 |
| second, A1 | 17:59:12: a setup failure, not the title's: the runner's cache copy failed on the shared cache the top session had emptied; no emulator started | - | - | - | - |
| second, C2 | 18:06:16, exit 0 at the 420-s stop, **stalled from 120 s** | 14.75 over its first 120 s, then none | 599 / 1 | 3074 MiB | 2 |
| second, A1 again | 18:13:45, exit 0 | 29.03; 29.58 over 414 s (composited, 0 late) | 10799 / 1 | 1786 MiB | 2 |

No GPU kernel line on the boot (series ends 17:59:00, 18:06:27, 18:13:57: 0 lines).

**Reading.** The latch rule takes way A from 20 to 30 flips/s, and KWin's release marks the latch for more than 99.9 %
of the flips, composited or scanned out. Both A and C now show a frame every 2 refreshes, still under the Vulkan
control (56.6 first title, 37.4 second); with 2 display buffers and a flip completing one refresh after its commit,
not checked yet. The second title's C2 is that title's first failure in this series: way 1 presented until 120 s (6 to
20 fps at its end), then memory, GTT and memory pressure stayed flat (PSI 0) with no flip and no GPU line until the stop:
a CPU-side stall, cause unknown (lean, cold, no record): a way-1 flip-queue stall or the title's own. It ends the
second title's runs in this series (the top session); a warm rerun with `kit/stallwatch.sh` (each way-1 arm's threads,
state, wait channel and system call when the frame log stops for 20 s) follows exp 0451's u60, as a diagnosis run.

**The flip label under way 1 (exp 0451's question).** bc5-flipdone clears a display buffer's flip label after
`Bc5VideoOutWaitFlipCopied`, which waits in FlipQueue::WaitCopied for a request still Reserved, or Recording with no
frame. Way 1's frame is set in Prepare, so the label is cleared at record time: before the commit, while way A's
buffer is still to be read by KWin and before option C's SDMA copy. The copied rule wc452 (`KYTY_BC5_WL_WAITCOPY`,
commit c7b0adb9, not built) holds a direct-display flip's buffer until the hardware can no longer read it: way A at its
wl_buffer.release, option C at the end of its copy.

### Second title, C2 diagnosis run (boot 18:19:35, warm, emu4)

One run, a diagnosis, not a measurement (the top session): emu4 lean, the build C2 stalled on, the cache copy warm
(10858 MiB), `stallwatch.sh` on the frame log. A first start on emu5 (18:36:42) was stopped during its load by the top
session's newer order to use emu4; no GPU line.

| arm | ended | keys | flips/s (run; after 600 frames) | stall record | MemAvailable min |
|---|---|---|---|---|---|
| C, emu4 | 18:44:39, exit 0 at the 420-s stop | at 34 s | 24.96; 27.67 over 410 s (zero_copy) | none (the frame log never stopped for 20 s) | 1507 MiB |

No GPU kernel line (series end 18:44:50, 0 lines).

**Reading.** The stall did not come back warm: the same arm on the same build presented to its end. The cold run's
stall (NAS loads, 6 to 20 fps before it) is not explained; one warm run does not clear way 1's flip queue, and the
watcher stays in every way-1 arm.

### emu6, normal, the flip mode (fm452), one run per title (boot 19:06:15, after u61a's GPU reset; no GPU line on it)

emu6 = emu5 (latch rule wl452l, copied rule wc452) plus fm452, built 19:02:03 (normal f1075558, lean 0bd2d314; fm452 in
normal only). Both arms way A (`KYTY_BC5_WL_PRESENT=1 KYTY_BC5_WL_LATCH=1 KYTY_BC5_WL_WAITCOPY=1`, fp439 off), the
normal build in the runners' NW slot (`ac452.sh` with `NORMAL=1`), stall watcher on. Normal-build rates are diagnosis
numbers, not measurements.

| title | ended | flips asked (fm452) | flip rate | display buffers | completed by release / presented | fps (frame log) | stall record | MemAvailable min |
|---|---|---|---|---|---|---|---|---|
| first | 19:13:59, exit 0 at the 200-s stop | 5400 by the last line, all mode 1 (vsync) | 0 (60 Hz) | 2 | 3597 / 3 | 28.03 over 5261 frames | none | 192 MiB |
| second | 19:21:23, exit 0 at the 420-s stop, keys at 23 s | 9600 by the last line, all mode 1 (vsync) | 0 (60 Hz) | 4 | 7199 / 1 | 23.57 over 9620 frames; 28.62 after 150 s | 19:16:39 | 1918 MiB |

No GPU kernel line (series ends 19:14:17 and 19:21:34, 0 lines).

**The flip mode.** Every flip of both titles asks for mode 1 (vsync) at flip rate 0: no immediate or hsync flip, so
there is no case for a commit without a barrier. On the console a vsync flip waits for its vblank and a guest that needs
more than one refresh a frame shows every second refresh; the latch rule stays as it is.

**Open against that reading.** The Vulkan control of the same lean build ran 56.6 (first title) and 37.4 (second)
flips/s on the same vsync requests, so the guest makes most of its frames inside one refresh there. Under way 1 the
second title has 4 display buffers and still runs about 30. So the 2-buffer explanation does not cover the second
title. Whether KWin's release of the previous buffer comes at the latch of the next one, as the console's flip
completion does, or a refresh later, is not measured. That is the next check, and the "30 is the console's answer"
reading waits on it.

**The second title's pauses are host writeback, not way 1.** The runner copied the shared cache anew at 19:14:19
(stamp changed, 9998 MiB) just before the start. The frame log paused twice: 6.3 s at 118 s and 16.5 s at 128 s. Then
it ran to the stop. The stall record at 19:16:39, both snapshots 10 s apart, shows:
- the title's render thread and, in the second snapshot, kyty-present (the thread that commits way 1's frames; which file it wrote is not read) in `write` with wait
  channel `balance_dirty_pages`;
- 16 bc5-apr threads in D state on `folio_wait_bit_common`, two on `fuse_get_req` (the package mount's reads).

Memory pressure (PSI some) rose to 4.6 during the pause, and MemAvailable stayed at 3.4 GiB. Dirty and writeback pages
are not sampled, so the copy as the source is a strong lead, not proven. It fits the cold C2 stall at 120 s of the emu4
series (cold, the copy made anew) and the clean warm rerun. Two follow-ups, neither done:
- `mem452.sh` samples Dirty/Writeback;
- the zs runner syncs its cache copy before the launch.

If kyty-present's write is the presenter's frame log (the WlPresenter writes it from the commit path), a blocked
write holds way 1's presentation too; whether to move it off that thread is a question for after the writeback check.
