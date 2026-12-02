# The third title's whole-box freeze: reproduced; the next capture; the watchdog (exp 0448, 2026-12-01)

## 1. The run (fr-171837, as the top session reported it)

One run of `fr448.sh` on the normal build of bake 0448d (`e3094084`), boot fe7d99fe, no GPU kernel line before.
**Reproduced at the first try.**

- 17:18:58.576 the emulator up; 17:19:48.277 "HOLD touchpad" given through the input command file (46 frame-counter
  lines written by then).
- The laptop's two streams end with the play log's frame counter at t 50.272 s ("29 flips in 1.011 s, longest gap
  80.5 ms") and the audio lines of t 50.278, and the memory line of 17:19:48: MemAvailable 3,856,064 kB, Shmem
  10,002,844 kB, gtt_used 10,492,575,744 bytes, load 3.06. Then ssh stops answering. The kernel stream shows nothing.
- So the box stopped within about 2 s of the hold, with 3.7 GiB of RAM available: **not the memory wall.**
- The box's own files stop earlier than the streams (its play log at t 49.275, its journal at 17:19:42; the
  run's kernel log 0 bytes; the input command file 0 bytes, so even the hold line never reached the disk): what
  is not streamed off the box is lost. No pstore entry, no devcoredump, nothing from the stall sampler.
- **The hardware watchdog did not reset the board**: no answer to ssh or ping for 44 minutes, until the maintainer
  cut the power by hand (the morning's freeze had been reset by the watchdog after about 45 s).
- His save's original is unchanged (checksum before and after: e1c949080b480afe).

What it settles: the hold here was the pad STATE only (the scripted command file; the pad's touchpad was not
touched, so the desktop saw no pointer). Candidate B of section K (the host's handling of the touchpad as a
pointing device) is not needed for the freeze: **the title's reaction to the button, its scene reload, is
enough.** It is a stop of the whole machine within 2 s, with no kernel line on disk or over ssh: a hard lock below
the kernel's own reporting (a GPU or memory-fabric hang that takes the CPU's memory access with it is the class
that looks like this; not shown).

## 2. The next capture: one run that shows what the GPU was given in the last 2 s

Everything has to leave the box AS it happens: the box's disk and its page cache are lost with it. Three streams,
each its own connection, started from the laptop before the run:

| Stream | What it carries | Source and cost |
|---|---|---|
| A. The kernel's own messages over UDP (netconsole) | Whatever the kernel prints until its last instruction, without the network stack's sockets or ssh: the most likely to show a GPU line if there is one | A kernel module loaded for one boot (`modprobe netconsole netconsole=@/,<port>@<laptop address>/`, root, the top session's); a UDP listener on the laptop. No cost in the run. Nothing is committed with the address |
| B. The direct path's journal of the run, line by line | One line per submission (`BC5_DIRECT_JOURNAL=min`: job, ring, buffer sizes, why it was flushed), with `BC5_DIRECT_TIMING=1` (the flip and wait timings) and `BC5_DIRECT_FRAME_PROFILE=1` (the per-frame parts) | Already on in the normal build's capture (`PLAY_CAPTURE=1` sets the two diagnostic words; the journal line is the default). Read with `tail -F` of the capture's `gc/direct.log` over ssh. **Its limit: "min" writes are flushed twice a second, so up to 0.5 s before the stop is missing.** To close that gap a one-line private change would flush after every line while a word is set; one write per submission (a few hundred a second) is the cost, and the full journal is NOT the way (F884: it changes the timing) |
| C. The GPU's queues and the process's mappings every 100 ms | Per ring, the fences emitted and signaled (`amdgpu_fence_info`), gtt_used, MemAvailable, the emulator's count of mappings (`/proc/<pid>/maps` lines: a map/unmap storm shows as a jump) and its RSS | A small loop over ssh as root (the debugfs file), printing one compact line every 100 ms. Cost: a few reads a second outside the emulator |

What each would tell: a submission far larger than the frame's (B: buffer sizes), a burst of submissions to the
copy ring or a compute ring that never signals (B and C: the ring whose emitted fence runs ahead of signaled in
the last lines), a page-table storm (C: the mapping count and gtt_used jumping), a kernel line the disk never got
(A). If all three stop at the same instant with nothing unusual in them, the stop is below what software sees, and
the next tool is the hardware: the GPU's power and clock state (the board's sensors read by a fourth stream), and a
shorter hold to find the threshold.

**Existing switches and what they give here:**

- `BC5_DIRECT_JOURNAL=min` (default): one line per submission, flushed twice a second (see above).
- `BC5_DIRECT_TIMING=1`, `BC5_DIRECT_FRAME_PROFILE=1`: set by the launcher for the normal build with `PLAY_CAPTURE=1`;
  their cost is the per-frame lines, small (the frame rate in the morning's normal runs).
- The stall sampler with `--ib-capture`: writes the stalled ring's buffers only at a stall event (0.5 s of no
  progress) and only if its process still runs. In this freeze it wrote nothing; a stall that takes the CPU with it
  leaves it no time. Not the tool for this.
- The fault record (exit 86): only for a GPU fault the kernel reports; nothing came.

## 3. The watchdog that did not reset the board

What is known (`tools/scripts/watchdog-setup/install.sh`): systemd feeds the chipset's watchdog (SP5100 TCO,
`/dev/watchdog0`) every 15 s with a 30 s timeout; the kernel reboots 10 s after a panic and panics on an oops and
on soft or hard lockups. The morning's freeze was reset after about 45 s; this one was not reset in 44 minutes.

Reading, unverified on this board:

- systemd feeds the timer from the CPU. If the CPU stops, the feeding stops and the timer runs out by itself:
  the watchdog does not need a living CPU to fire. So "the CPU was stuck" does not explain the missing reset.
- When the timer runs out, the chipset asserts a reset. If the hang is in the memory fabric or the GPU holds the
  bus, the reset may be asserted and not complete (the SMU or the fabric does not come out of it), and the board
  stays dark. That fits a hang below the kernel and the two different outcomes of the day.
- Or the timer was not armed on that boot (after the morning's watchdog reset, the chipset's watchdog can come up
  disabled until software arms it; systemd arms it at boot, so this would need a failure of that step).

Checks for the next boot, read-only, root: `wdctl /dev/watchdog0` (timeout, time left, the driver's options);
`systemctl show -p RuntimeWatchdogUSec -p RebootWatchdogUSec`; the boot's `sp5100_tco` kernel lines and the
`bootstatus` the driver reports (whether the last reset came from the watchdog); `cat
/sys/class/watchdog/watchdog0/{state,timeout,timeleft,nowayout}`.

The fix that does not depend on the board resetting itself: the laptop powers it off and on.
`tools/scripts/bc5-power-cycle.py` exists for the Tuya plug (refuses while the box answers ssh). A laptop-side
watcher armed for a run (one boot): if the box answers neither ping nor ssh for, say, 3 minutes, cut the power for
10 s. The plug's setup and the arming are the top session's and need the maintainer's word for each armed run, as
the standing note on the plug says. Proposed, nothing applied.

## 4. Run 2 (fr-181817, 18:18 to 18:20, a fresh boot after the power cycle): no freeze; what the reload does

Same build (`e3094084`), same copy of the save, same hold timing; the boot fresh (the power cycle at 18:04);
added: netconsole with console loglevel 8 (its UDP never reached the laptop), and a root loop on the box reading
`amdgpu_fence_info` and `/proc` every 100 ms. Hold 18:19:28.960, release 18:19:43.802, exit 0 at 18:20:39, no GPU
kernel line, no fault record; the save's original unchanged. **The reload happened and the box ran on.**

What the reload makes the emulator do, read in the run's streamed journal (`run2-direct.log`, 7,026 lines, all
written: the journal is "quiet", so the per-submission lines are counted and not written) and the 100 ms stream
(`run2-sampler.log`), from t 51.0 s to about 52.7 s of the run (18:19:29.9 to 18:19:31.6):

| What | Before (t 50 s) | Over the reload | Source |
|---|---|---|---|
| Views of direct memory (the title's maps) | 26,868 | 29,634 (+2,766) | the journal's "direct:" lines |
| Imported objects (BOs) | 1,046 | +108 new BOs, 9,648 -> 9,978 MiB imported | the same lines |
| GPU mappings | 26,992 | +5,200 made, -2,436 dropped, 29,756 | the same lines |
| The process's CPU mappings (`/proc/<pid>/maps` lines) | 9,957 | 10,443 (+486) | the stream |
| gtt_used | 10,489 MiB | 10,839 MiB (+330 MiB) | the stream |
| MemAvailable | 3.07 GiB | 2.76 GiB | the stream |
| The host's direct-memory work per 128 submissions ("timing split": sync / its mapping rebuild) | about 2 ms / 0 ms | up to 248 ms / 148 ms (five windows of 46 to 248 ms) | the journal |
| Frames over 60 ms | none | nine, the longest 103.5 ms | the frame profile |
| Soft-CP waits given up after 8 ms | 6 in second 51 | 29 in second 52 | the journal |

All rings kept signalling in the 100 ms stream; the compute rings' emitted ran at most one fence ahead.

So the reload is: about 2,800 new views mapped by the title within 1.5 s, the import of their written or
GPU-writable chunks (330 MiB in 108 objects), and a rebuild of the GPU's mappings while every ring is busy (5,200
mappings made, 2,400 dropped; this build drops mappings without waiting for the GPU, `d432`'s "unmap-nowait ON",
"mappings dropped while busy" in its summary line). A frame does none of this.

## 5. What of that could stop the board on an aged boot and not on a fresh one (reading; unverified)

- **Page-table updates while the GPU reads, unmaps not waited for.** The rebuild drops and makes thousands of GPU
  mappings while jobs run, and the build does not wait for the GPU before an unmap (d432). If a job still reads
  through a mapping being torn down, the GPU faults; a fault in the wrong moment of a page-table walk is the class
  that experiment 0443 named as a second candidate for silent freezes (Q46's status of 11-28: "a mapping replaced
  through a hole, the page-table sync"). Precedent: experiment 0412 sections 53 and 54 (a GPU hang and a reboot
  3 to 14 s after an orphan release moved 361 mappings and cut 0.9 GiB, under memory pressure).
- **Page-table memory in the 512 MiB carve-out.** The GPU's page tables live in VRAM; on 2026-12-01 13:12 the
  carve-out was 0.48 of 0.50 GiB in use. Thousands of new mappings over new address ranges need new page-table
  objects; with the carve-out nearly full and fragmented after hours of runs, the driver must evict or fail; how
  it behaves there on this kernel is not read. A fresh boot has a fresh carve-out. Not measured in either run: the
  streams did not carry vram_used.
- **Memory fragmentation in RAM.** The imports pin 4 KiB shmem pages (udmabuf); they do not need contiguous
  memory, so fragmentation of RAM itself is a weaker candidate. The driver's own allocations (page directories,
  fences) may want higher orders: not read.
- **Timing changed by the diagnostics.** Run 2 read debugfs every 100 ms as root and ran netconsole. Both take
  kernel locks the GPU's path also takes; neither is known to prevent a hang, but the one difference that is not
  the boot's age is this.

Precedents in the records: Q46 (silent freezes; the kernel-side stall candidate of experiment 0443), experiment
0412 sections 53 and 54 (a hang right after a large mapping release), the silent freeze of 2026-11-16 on a lean
smoke of the second title (experiment 0428's record; no line kept).

## 6. The next single run: separate "aged boot" from "diagnostics changed the timing"

One variable at a time; the boot's age first, because it is the one the morning's freeze and run 1 share:

**Run 3**: on a boot aged as run 1's was (about three hours of the chains: the three titles' candidate chain
twice is the nearest repeatable form), the same fr448 run WITH run 2's diagnostics (the 100 ms stream, debugfs
included; netconsole if the laptop's firewall lets it in), plus `vram_used` and the VRAM page-table figures in the
100 ms stream. If it freezes: the age matters and the diagnostics do not prevent it. If it does not: **run 4** on a
boot aged the same way, the stream reading only `/proc` and sysfs (no debugfs, no netconsole).

Laptop side for netconsole: a firewall rule for inbound UDP on the one port, for the run only; that is a security
setting of the maintainer's laptop and needs his word.

## 7. With the boot's age out (the maintainer, 18:39): the other causes, ranked, each with its test

What the two freezes and the one survival share: the same build kind is not the link (the morning's freeze was
lean, run 1 normal); the trigger is the title's scene reload, which within 1.5 s maps about 2,800 new views,
imports 330 MiB in about 100 udmabuf objects and makes and drops about 7,600 GPU mappings while every ring runs
(section 4). Memory is not short. Read in the code (the unit after bake 0448d and the backend export, laptop
copies); every judgement of what the kernel does is unverified.

| Rank | Candidate | Why it fits | Test (fixes first, then one test build) | Cost |
|---|---|---|---|---|
| 1 | **A GPU mapping torn down while a ring still reads through it.** The unit drops mappings without waiting for the GPU (`d432` item D, `BC5_DIRECT_UNMAP_NOWAIT`: on unless 0 in the normal build, FORCED on in lean; its comment relies on the kernel ordering the page-table clear behind this VM's submissions). Run 2's summary: 27,924 mappings dropped, 8,161 of them while a ring was busy | The reload is the one moment with thousands of drops in a second; the kernel's ordering covers submissions of this VM, not necessarily a mapping of an imported object whose release frees its pages (udmabuf) | `BC5_DIRECT_UNMAP_NOWAIT=0` on the normal build: no build. In lean it cannot be turned off; a lean test needs the build's `BC5_LEAN_OR(true, ...)` turned into the word | none for the word; frame time at reloads |
| 2 | **A burst of page-table updates while the GPU works.** 5,200 maps and 2,400 unmaps in 1.5 s, each a VA operation the kernel turns into page-table writes (by SDMA or the CPU, per the kernel's `vm_update_mode`) | A page-table update racing a walk is the class experiment 0443 named for silent freezes (Q46's status of 11-28) | A switch in the private build: before a mapping rebuild that changes more than N mappings, wait for every ring idle (`drain`), and count those waits (`BC5_0448_REBUILD_IDLE=N`, off by default). One change in the sync's rebuild | a frame of stall at a reload, measured |
| 3 | **The GPU's page tables in the 512 MiB carve-out.** New ranges need new page-table objects, which the driver places in VRAM when it can; the carve-out was 0.48 of 0.50 GiB in use at 13:12 | Thousands of new mappings over new ranges at once; what the driver does when it cannot place them (evict, fall back, fail) on this kernel is not read | Observation first, no switch: run 3's stream carries vram_used and vis_vram_used. If VRAM sits at its limit at the reload: a kernel parameter for the page-table update path (`amdgpu.vm_update_mode`, to be confirmed with `modinfo -p amdgpu` on the box) or a smaller page-table footprint (fewer, larger mappings: the merge) | the parameter needs a reboot and the maintainer's word |
| 4 | **About a hundred udmabuf imports in a burst.** Each import pins pages, creates a buffer object and binds it into the GART | A long run of GART binds while rings run; the same path imports at a normal frame, but never a hundred in 1.5 s | A switch in the private build: at most N imports per sync, the rest left to the next (`BC5_0448_IMPORT_BURST=N`, off by default); a view that a submission names is still imported at once | a few late imports at a reload |
| 5 | **Given-up waits during the reload.** The soft CP gave up 29 waits after 8 ms in the second of the reload (6 in the second before); a job then runs ahead of a writer that has not come | The F262 family; a job running ahead into memory being remapped | The bound is a constant since exp 0448's `dc448c` (`soft_wait_ns`, 8 ms; its word is gone). A switch in the private build: the bound from the environment again for one run (100 ms), counted | one line |
| 6 | **The timing of run 2's diagnostics.** A root process read `amdgpu_fence_info` every 100 ms and netconsole was loaded | The only difference besides the boot | Run 3 itself (started 18:38, without both) | none |

Ruled out or weak: memory (3.7 GiB available at the stop); the desktop's handling of the touchpad (run 1 held the
button as pad state only); the build kind (lean and normal both froze); RAM fragmentation (udmabuf pins 4 KiB
pages); the VA REPLACE path of experiment 0443 (`direct.cpp` uses REPLACE only for the PRT span, which is off).

**The one test build**, by the rule "fixes first, then test": the shared tree of bake 0448d plus three switches,
each off by default and counted in the normal build: `BC5_0448_REBUILD_IDLE=N` (2), `BC5_0448_IMPORT_BURST=N` (4),
the soft CP's bound from the environment (5); plus, for lean only, `BC5_DIRECT_UNMAP_NOWAIT` readable (1). Arms,
one per run, each on a fresh state of the title at the same save: (1) the word; (2); (4); (5); in that order,
stopping at the first that removes the freeze, and only after run 3 says whether the freeze comes at all without
the diagnostics. Not built: say the word and I write it.

## 8. Run 3 froze; the tally; the one test build and its arms (2026-12-01 18:45)

**Run 3** (fr-183808, the same boot as run 2, run 1's conditions: no netconsole, console log level 4, no debugfs
reader; a light 100 ms stream of /proc and sysfs only), as the top session reported it: hold 18:39:19.712 (48
frame-counter lines); the stream's last line 18:39:20.570, 0.86 s after the hold; RSS just beginning to rise
(6,138,736 -> 6,139,216 kB in the last two samples), gtt_used unchanged (10,483,924,992 B), the process's
mappings unchanged (9,954), MemAvailable 3.14 GiB; **vram_used = vis_vram_used = 506 MiB of the 512 MiB carve-out,
constant through the whole window**; nothing in the kernel stream; the box dark until a power cycle.

**Tally: three freezes in four starts at the reload** (his play of the morning, run 1, run 3); the one survivor is
run 2, the only run with a root process reading `amdgpu_fence_info` every 100 ms (and netconsole). The age of the
boot is out (the maintainer's word; run 3 froze on the same boot as run 2). In run 2 the first new views and
imports of the reload came about 1.1 s after the hold; run 3 stopped between 0.86 s and that point, i.e. at the
very start of the reload's map and import work, before any GTT growth.

**The one test build** (`kit/freeze/mkfz448.py`, built by `kit/freeze/fzchain448.sh` into `d/privfz448`; bake
0448d's tree, unit `9102ff4e` -> `87ef3766`; every switch off by default, so with no word it is bake 0448d):

| Switch | What it does | Candidate (section 7) |
|---|---|---|
| `BC5_DIRECT_UNMAP_NOWAIT=0` | waits for every job before a rebuild that changes GPU mappings (the existing `wait_jobs()` path); now readable in lean too (it was forced on there) | 1, and with it 2: the same wait covers "idle before a large rebuild", so 2 needs no switch of its own |
| `BC5_0448_IMPORT_BURST=N` | at most N new imports in one sync that is not forced; the rest in the next; counted | 4 |
| `BC5_0448_SOFT_WAIT_MS=N` | the soft CP's bound on a WAIT_REG_MEM poll in a replay (8 ms today, a constant since `dc448c`) | 5 |
| `BC5_0448_JOURNAL_FLUSH=1` | normal build: the journal's file flushed after every line, so a streamed copy loses nothing at a stop (today twice a second) | observation, in every arm |

**Arms, one per run** (`kit/freeze/fr448.sh` with `FR448_EMU` = the test build's normal binary, `FR448_WORDS` =
the arm's words plus `BC5_0448_JOURNAL_FLUSH=1`), in this order:

1. `BC5_DIRECT_UNMAP_NOWAIT=0`
2. D: no switch, `FR448_READER=1` (run 2's fence-info reader alone, on the test build with no word): the one
   condition with a survival; if it holds twice, the mechanism to read is what that read does in the kernel
   (it is a debugfs read of every ring's fences; whether it also processes them is not read here)
3. `BC5_0448_IMPORT_BURST=8`
4. `BC5_0448_SOFT_WAIT_MS=100`

Rule (the top session's): with a base rate of three freezes in four, an arm counts as removing the freeze only
after two survivals in a row; a freeze ends the arm. Each freeze costs the maintainer a power cycle, so the list
stops at the first arm that holds twice.

**Checked on the laptop:** the patcher on the post-0448d tree (47 changed lines); the switches' readers and the
burst's stop compiled alone (normal and lean, no warning), with "3" and "100" read and out-of-range values falling
back to the defaults; the chain end to end with stub runners (the build gains the four words in normal and the
lean-readable unmap word; the optional three-title smoke); fr448.sh's new words in a dry form (meta.txt names the
binary and the words; a malformed word is refused). **Not checked:** that the unit compiles in the real tree; any
run.

## 9. The arms run (2026-12-01 18:57 to 20:06) and what the fence reader does (offline reading, 20:10)

**Runs** (the top session's record; the test build's normal binary, every run with `BC5_0448_JOURNAL_FLUSH=1`):

| Run | Arm | Boot | Result |
|---|---|---|---|
| fr-185729 | 1, `BC5_DIRECT_UNMAP_NOWAIT=0` | ccbfc915 | FROZE 0.75 s after the hold (stream: MemAvailable 3.2 GB, gtt 10,497,277,952 B, VRAM 526,671,872 B, 9,961 mappings, RSS rising); arm 1 out. No journal stream was copied. |
| fr-200030 | D, the fence-info reader alone | 14430ba0 | survived (hold 15 s, ran to 120 s) |
| fr-200336 | D | 14430ba0 | VOID: the emulator ended by itself at about 17 s, before the hold (exit 65; below) |
| fr-200451 | D | 14430ba0 | survived (hold 15 s, exit 0 at 120 s) |

**Tally of the reload under the hold:** without the 100 ms `amdgpu_fence_info` reader 5 of 5 froze (his play, run 1,
run 3, arm 1); with it 3 of 3 survived (run 2, D-A, D-B2). Arm D meets the two-in-a-row rule. As a 2x2 table, 5/5
against 0/3 has a one-sided Fisher p of 1/56 (0.018). The D runs also carry a second root loop at 100 ms (sudo, sh,
grep, tr, date), so the result does not yet say which part of the reader matters.

**What a read of `amdgpu_fence_info` does** (upstream Linux v7.3, `drivers/gpu/drm/amd/amdgpu/amdgpu_fence.c` and
`amdgpu.h`, read on the web 2026-12-01; the box runs `7.3.5-ogc3.1.fc45`, a downstream build whose patches were not
read, so this holds for it only if they leave this file alone: UNVERIFIED):

- `amdgpu_debugfs_fence_info_show` loops over every initialised ring and calls `amdgpu_fence_process(ring)` on each,
  then prints the last signalled and last emitted sequence numbers.
- `amdgpu_fence_process` reads the ring's fence sequence from its CPU-visible write-back memory (`*drv->cpu_addr`; no
  register read), advances `last_seq` with a cmpxchg, re-arms the ring's fallback timer if work is still outstanding,
  and signals every fence up to that sequence (`dma_fence_signal`), with a `pm_runtime_put_autosuspend` per fence (the
  balance of the reference taken at emit).
- No mutex or spinlock of its own, no `pm_runtime_get_sync`, no `amdgpu_gfx_off_ctrl`, no MMIO: nothing that touches
  the GPU. The file is a plain `DEFINE_SHOW_ATTRIBUTE`.
- Without a reader a ring's fences are signalled by its end-of-pipe interrupt or, if that does not come, by the
  ring's fallback timer, `AMDGPU_FENCE_JIFFIES_TIMEOUT` = `HZ / 2` (500 ms), armed only once someone waits on or adds a
  callback to a fence (`enable_signaling`); when the timer finds progress the kernel prints "Fence fallback timer
  expired on ring <name>".
- No amdgpu parameter polls fences or changes that timeout (the `MODULE_PARM_DESC` lines of `amdgpu_drv.c` v7.3 read
  for lockup_timeout, gpu_recovery, ppfeaturemask, runpm, msi, noretry, vm_fault_stop, sched_hw_submission, aspm,
  bapm, dpm, cg_mask, pg_mask, reset_method, debug_mask; the last quarter of the file was not read word for word).

So the reader's only effect on the driver is to signal completed fences on every ring within 100 ms, whatever the
interrupts do. Its other effect is a root process waking a CPU ten times a second.

**What the box's own logs say about lost fence interrupts** (CHECKED in the copied kernel logs of five boots):
every boot prints "Fence fallback timer expired on ring sdma0" twice, at 7.6 s and 8.1 s, during the driver's start
(before KFD's topology): the sdma0 fence interrupt did not arrive then, and the 500 ms timer did the work. In play no
such line appears: run 1's boot was streamed to 6,190 s with no reader and shows none (one "clocksource: Watchdog
remote CPU 4 read timed out" at 3,833 s, long before the run). Run 3's stream (no reader) shows nothing in the 0.86 s
between the hold and the stop; a fallback line needs 0.5 s after a missed interrupt plus the stream's delay, so its
absence does not rule the mechanism out.

**The emulator's side** (survivals only: no frozen run has a journal stream; run 1 and run 3 ran without one and
arm 1's was not copied, so a "last lines before the stop" comparison cannot be made). In the three survivals the
first sign of the reload is about 0.1 s after the hold: one frame of 103 ms with the GPU busy 55 ms on two jobs
(16 to 23 ms before). From about 0.2 s the soft CP gives up WAIT_REG_MEM polls at 8 ms on the two gfx dcbs' labels,
always one behind (`ref 0x5fa value 0x5f9`; 30 to 31 give-ups in the first 1.5 s in D-A and D-B2, 6 in run 2), and
the game thread's `sync` share rises to 8 to 11 ms per frame (the imports). The game thread never waits on a kernel
fence in that window (`fence 0.0` in every frame profile). The frozen runs stopped at 0.75 to 0.86 s, in the middle
of that phase. The per-submission lines were not written (journal quiet on), so which rings had work in flight at
0.75 s is not in the record; with `BC5_DIRECT_JOURNAL_QUIET=0` added to an arm it would be.

**D-B's exit 65** (fr-200336, t 17 s, before the hold; one in about ten starts of this title today): an access
violation in the title's own code (eboot offset `0xc3233f`, `mov byte [r12+8], 1` with r12 = 0), right after it maps
a system error code (`cmp eax, 0x80020005`) to one of its own; `rdi` holds a path in the title's cache directory under
the save root. So a file operation there returned an error and the title's error path wrote through a null pointer.
Not a GPU event (no GPU line, no fault record); the soft-CP timeout just before it is the usual kind. Which call
returned which code is not in the log; the next step is the emulator's file-system trace of that call, a separate
item (F940's status).

**Next, in order** (every box run is the top session's):

1. **Copy the D runs' `fences.log`** (fr-200030, fr-200451, run 2's) to the laptop: offline, no run. Each line is a
   100 ms read of every ring's last signalled and last emitted fence. A ring whose emitted count stays ahead of its
   signalled count across reads in the reload window is a ring whose work or interrupt lagged; the reload window will
   name the ring (sdma0, which carries page-table updates, is the first suspect by the boot lines). The reader itself
   signals what it finds, so "signalled" there is the state after the read; a ring stuck for several reads in a row
   is a ring whose GPU work did not finish, not a lost interrupt.
2. **Arm E, one variable** (the reader without the fence processing): `FR448_READER=1 FR448_READER_FILE=name`, the
   same root loop at 100 ms reading DRM core's `name` file in the same debugfs directory (no amdgpu call) in place of
   `amdgpu_fence_info` (in `fr448.sh` since this section). If E freezes, the fence processing is what saves the run; if
   E survives twice, the root loop's activity is, and the next arm is a CPU idle-state limit at run time without a
   reader (sysfs `cpuidle/state*/disable`, top's sudo, undone after the run).
3. **If the fences are it, the fix at the source:** a late or lost end-of-pipe interrupt during the reload's burst of
   page-table updates. Candidates, in order of cost: (a) BC5 side, run time: fewer page-table jobs in flight at once
   (arm 3, `BC5_0448_IMPORT_BURST`, is in the test build); (b) kernel parameter, reboot and his word: page-table updates
   by the CPU instead of SDMA (`amdgpu.vm_update_mode`; present in kernels read before, NOT confirmed in v7.3's text: to
   be read before it is proposed); (c) a fallback timer shorter than 500 ms is a kernel change (no parameter), out of
   scope. A permanent fence-info reader on the box would be a time bound, not a fix (the standing rule), so it is not
   proposed.

**Checked on the laptop:** `fr448.sh` with `FR448_READER_FILE` passes `bash -n`; the reader loop run on stand-in files
for both values writes one stamped line per read (the fence lines, or the `name` line). **Not checked:** on the box.

## 10. The fence logs of the survivals (read 2026-12-01 20:30)

Read: `fences.log` of D-A (fr-200030, 1,154 reads) and D-B2 (fr-200451, 1,144 reads) at about 105 ms, and run 2's
own sampler with the same ring columns (8,574 reads at about 145 ms). For each read: every ring's fences emitted and
signalled since the read before, and the fences still outstanding after the read. The reader signals what it finds,
so "outstanding" means GPU work not yet written back, not a missed interrupt. Parsed with a scratch script on the
laptop (not kept: it only parses these logs).

- **Nothing lags.** On no ring, in no read of the three runs, are more than 3 fences outstanding after the read
  (gfx at most 3; each compute ring and both SDMA rings at most 2), before, during or after the reload. The GPU
  finishes its work at its usual pace and no ring stalls for a read or more. A lost interrupt that the reader repairs
  within 100 ms leaves no trace in these logs; arm E tests that.
- **The reload is a burst of SDMA jobs.** In the 20 s before the hold both SDMA rings are idle. The first read with
  SDMA work comes at +0.93 s (D-A), +0.97 s (D-B2) and +0.94 s (run 2) after the hold (the read before it at +0.78 to
  +0.86 s). The rings then run 35 to 1,487 jobs per read for about 1.7 s, about 11,000 jobs in all in each run: D-A
  on sdma1 only, D-B2 5,646 + 5,082, run 2 4,820 + 5,893 (sdma0 + sdma1). The peak is about 6,900 jobs in one second;
  smaller bursts follow at +2.8 to +4.5 s. In the same window the gfx and compute rings slow to about 60 to 70 % of
  their rate.
- **The frozen runs stopped at about the same moment:** arm 1 at +0.75 s and run 3 at +0.86 s (each the last line of
  a 100 ms stream, so the stop is at most one read later), against +0.78 to +0.97 s for the burst's start here.
- **But the burst alone is not unusual.** The same runs' loading phase (about 5 to 17 s after the start, before any
  hold) runs 8,000 to 16,700 SDMA jobs per second for about 12 s, with gfx and compute busier than at the reload
  (gfx 150 to 530 and compute 370 to 720 jobs per second, against 120 to 200 and 350 to 530). Every frozen run got
  through that loading phase. The rate of page-table work and its overlap with graphics and compute therefore do not
  explain the freeze on their own. What the loading phase does not have is the replacement: the reload unmaps views
  the old scene had in use and maps new ones (run 2: +5,200 and −2,436 GPU mappings in about 1.5 s, section 4), while
  loading mostly adds mappings. The SDMA counts do not show maps and unmaps apart.
- **What the SDMA jobs are** (inference; the kernel's code was not read for this): the emulator submits nothing to
  SDMA. The kernel uses its SDMA rings for page-table updates of graphics VMs and for buffer moves and clears. The
  backend maps and unmaps every view with its own `amdgpu_bo_va_op_raw` call and never passes `AMDGPU_VM_DELAY_UPDATE`
  (CHECKED: no use of the flag in `backend/src`), so each call updates the page tables at once.

**What this changes in the plan** (section 9, "Next"):

- Arm E (running now) still separates the fence processing from the CPU activity; nothing here replaces it.
- The freeze falls at the start of the reload's page-table work, but that work is lighter than the loading phase's,
  which never froze. The suspect narrows to the unmaps of in-use views (with their page-table clears and TLB
  invalidations) rather than the volume. Arm 1 (wait for every job before such a rebuild) froze, so it is not "the GPU
  still uses what is unmapped" in the simple form.
- Source-side candidates for the next test build, each behind a switch, off by default:
  - map and unmap with `AMDGPU_VM_DELAY_UPDATE` (the kernel then does the page-table work once, in the next command
    submission, instead of once per call). Its v7.3 semantics (which submission performs the delayed update, and
    whether an imported buffer outside that submission's list is included) must be read in `amdgpu_gem.c` and
    `amdgpu_cs.c` before it is written (hard rule 4; the fetch was refused, HTTP 429).
  - leave the old scene's unmaps for later (keep the views mapped until the burst of new maps is over), to test the
    "replacement" suspect directly.
- Kernel parameter, which needs a reboot and his word: `amdgpu.vm_update_mode=1` (graphics VMs' page tables updated by
  the CPU, no SDMA in the path). CHECKED in v7.3 `amdgpu_drv.c`: `module_param_named(vm_update_mode, ...)`, default -1,
  "0 = never (default except for large BAR), 1 = Graphics only, 2 = Compute only (default for LB), 3 = Both". Not yet
  read: how `amdgpu_vm.c` decides CPU updates for a graphics VM, and whether it needs all of VRAM CPU-visible (the
  BC-250's 512 MiB carve-out is). The loading-phase comparison above makes this a weaker candidate than before.
- Arm 3 (`BC5_0448_IMPORT_BURST`) thins the reload's map burst; it stays in the queue after E.

## 11. Arm E froze: fence processing is the variable (2026-12-01 20:17; read 20:45)

**Arm E** (fr-201415, boot 14430ba0, the boot of D-A and D-B2): the same root loop at 100 ms reading DRM core's `name`
file (no amdgpu call), with `BC5_0448_JOURNAL_FLUSH=1 BC5_DIRECT_JOURNAL_QUIET=0`. It FROZE: hold 20:15:07.129, the
sampler's last line 20:15:07.892 (+0.76 s; MemAvailable 3.43 GB, gtt 10,493,329,408 B, VRAM 533,450,752 B, 9,965
mappings), nothing in the kernel log. **Tally: without `amdgpu_fence_process` every 100 ms 6 of 6 froze; with it 3
of 3 survived; a root loop at the same rate without it does not help.** The fence processing is the variable.

**The emulator's journal up to the stop** (eA-direct.log, not quiet, flushed per line; CHECKED): nothing unusual. The
last frames take 33 to 74 ms with `sync` 0.0 to 0.1 ms (the reload's imports had not begun), no new views or BOs (the
last "direct:" line +1/−1 maps, 995 BOs), each big submission waits 16 ms on its fence as before the hold (one of
30.6 ms at the end; 49.5 ms at t 48.0, before the hold), the usual soft-CP give-up last. Lines per 100 ms: 135 to 177
until t 51.0, 96 at t 51.1, 53 at t 51.2, then none after t 51.261. The hold came right after the title's 48th
frame-counter line (t 50.867), so the journal ends about 0.4 s after the hold, before anything of the reload reached
the backend. Run 3 stopped before any GTT growth as well. So **the board stops before the emulator's map burst and
before the SDMA page-table burst** that the survivals show at about +0.9 s (section 10). D-B2's journal was quiet, so
a per-submission comparison of the same window is not possible; the next survival run should carry
`BC5_DIRECT_JOURNAL_QUIET=0` too.

Correction to section 10: there "+0.1 s after the hold" for the first stretched frame of D-B2 was measured against
the launcher's clock. Against the title's frame counter the hold came at about t 49.8 and the first stretched frame
at t 50.435, about 0.6 s after it.

**VRAM is full before every reload** (CHECKED in the samplers): D-A 535,793,664 B (511.0 of 512 MiB) in the 2 s before
the hold, rising to 536,674,304 B (511.8 MiB) in the reload; eA 533,450,752 B (508.7 MiB), unchanged to the stop. It
fills during loading (D-A: 224,960,512 B at the start, 517 MB at +26 s, 535.7 MB at +53 s) and drops to 176 MB at
exit. The emulator creates every one of its own BOs in GTT (CHECKED: `preferred_heap` GTT, GDS, OA or GWS only in
`backend/src/direct.cpp`), so what fills VRAM during loading is not a BO the backend asks for. The holder is not
measured yet (candidates: the process's page tables, the presenter's swapchain images, the desktop's buffers).

**The 7.3 source on the top session's guess** (upstream v7.3, `raw.githubusercontent.com/torvalds/linux/v7.3`;
downstream ogc patches not read):

- Page-table BOs are VRAM and contiguous: `amdgpu_vm_pt_create` sets `bp.domain = AMDGPU_GEM_DOMAIN_VRAM` unless
  `adev->gmc.is_app_apu`, and `bp.flags = AMDGPU_GEM_CREATE_VRAM_CONTIGUOUS | AMDGPU_GEM_CREATE_CPU_GTT_USWC`;
  `amdgpu_bo_get_preferred_domain` changes it only for Carrizo and Stoney. With 0.2 to 3.4 MiB free, every new page
  table forces TTM to evict something from VRAM. SUPPORTED as pressure, but in eA and run 3 the stop came before the
  emulator had made a single new mapping, so new page tables of the reload cannot have caused those two stops.
- Page-table updates are one SDMA job per `amdgpu_vm_update_range` call in the normal case (`prepare` allocates one
  job, `commit` submits it; a new job only when the IB runs short), on the VM's `immediate` or `delayed` entity over
  `vm_pte_scheds` (each SDMA instance's page queue if it has one, else its ring). `amdgpu_vm_bo_update` calls it once
  per invalid mapping, `amdgpu_vm_clear_freed` once per freed mapping: the reload's 11,000 SDMA jobs.
- `AMDGPU_VM_DELAY_UPDATE` (`amdgpu_gem_va_ioctl`): skips `amdgpu_gem_va_update_vm` entirely (clear_freed, bo_update,
  update_pdes); an UNMAP still moves the mapping to `vm->freed` at once. The next command submission's
  `amdgpu_cs_vm_handling` does `amdgpu_vm_clear_freed`, `amdgpu_vm_bo_update` for every BO in its list, then
  `amdgpu_vm_handle_moved` over the VM's whole `needs_update` lists, then `amdgpu_vm_update_pdes`. Caution, from the
  same function: for an individual BO that is not locked by the submission's ticket, `handle_moved` may CLEAR its
  mapping instead of updating it, so a delayed MAP of a BO that is not in the next submission's list could leave its
  range unmapped. Every imported BO the next job uses is in its list (the backend passes the list), so that case would
  be the BOs of later jobs; a test must check for faults.
- `amdgpu.vm_update_mode`: `amdgpu_vm_init` sets `vm->use_cpu_for_update = !!(vm_update_mode & AMDGPU_VM_USE_CPU_FOR_GFX)`
  (value 1 or 3); default -1 gives CPU updates for compute VMs only, and only when VRAM is fully CPU-visible (on x86-64).
  With CPU updates the page-table BOs also get `AMDGPU_GEM_CREATE_CPU_ACCESS_REQUIRED` (placement limited to the visible
  range: all 512 MiB here) and a `WARN_ONCE` fires if VRAM is not fully visible. No SDMA jobs for page tables then;
  the page tables stay in VRAM.
- Which kernel paths call `amdgpu_fence_process`: none of `amdgpu_cs.c`, `amdgpu_gem.c`, `amdgpu_vm*.c`,
  `amdgpu_object.c`, `amdgpu_ring.c`, `amdgpu_ih.c` (CHECKED in their v7.3 text); those ioctls wait with
  `dma_fence_wait_timeout` and `dma_resv` calls, which arm the 500 ms fallback timer but do not process fences
  themselves. So no ioctl the emulator can make processes a ring's fences; the full caller list (the fence file, the
  interrupt handlers, reset) was not grepped.
- The "IH ring buffer overflow" text is not in `amdgpu_ih.c` (only "IH soft ring buffer overflow"); the hardware IH
  files were not read.

**How a late fence can stop the whole board: not established.** What the record says: the board stops before our
reload work, with no kernel line, and without the board's watchdog resetting it (run 1: 44 minutes dark), so neither
the kernel's lockup detectors nor the hardware watchdog acted; that looks like a stop below the kernel (a fabric or
memory-controller stall: CPU and GPU share one memory on this board) rather than a deadlock in amdgpu's code, which the
lockup detectors would report. A fence processed within 100 ms changes when the schedulers push their next jobs and
when TTM may free or move buffers; which of those keeps the hardware out of the stall is not readable from these logs.
The guess "TTM eviction waits on unsignalled fences" is refuted as stated for eA and run 3 (no new page tables yet), and
the waits in those paths arm the 500 ms fallback, so they would end, not hang.

**Candidates, ranked, one change each:**

1. **Measure what holds VRAM, no change:** in the next run, before the hold, read `/proc/<emulator>/fdinfo/*`
   (`drm-memory-vram`, `drm-resident-vram`) for the emulator and KWin, and as root
   `/sys/kernel/debug/dri/<N>/amdgpu_vram_mm` once. Nobody needs a power cycle for this: it can run on a run that is
   stopped before the hold.
2. **`amdgpu.vm_update_mode=1`** (kernel argument, reboot, his word; exists in v7.3, values above): removes every SDMA
   page-table job; the cheapest change that touches the burst. Weak against eA and run 3 (they stopped before the burst).
3. **`BC5_0448_IMPORT_BURST=8`** (a word in the test build, no reboot): thins the reload's map burst. Weak for the same
   reason; cheapest to run.
4. **`AMDGPU_VM_DELAY_UPDATE` on the rebuild's maps and unmaps** (new test-build switch): one page-table update per
   submission instead of per call; the caution above applies.
5. **Less VRAM in use** (after 1 names the holder): if it is the presenter's images, the direct-display target already
   removes them; the carve-out size is a firmware setting and costs system RAM (the first title is at its wall), so it
   is the last resort and his word.
6. **Fences processed by BC5 itself:** not possible from user space (no ioctl processes fences; above). A root reader
   of `amdgpu_fence_info` on the box would be a time bound, not a fix (standing rule), so it is not proposed, though it
   is the one condition that has never frozen.

## 12. Who holds VRAM, and the top session's chain against the 7.3 source and the presenter (2026-12-01 21:33; read 22:00)

**Measured by the top session** (boot 755c95da, the shared normal build, the third title from its folder, no hold,
read at about 60 s): vram_used 517,472,256 of 536,870,912 B (493.5 of 512 MiB); the idle desktop before the start
224,960,512 B. The emulator has two DRM clients: the Vulkan presenter (RADV) with 340,416 KiB of VRAM (332 MiB) and
119,232 KiB of GTT, and the direct path with 20,016 KiB of VRAM (its page tables and kernel objects; every BO it asks
for is GTT) and 10,398,016 KiB of GTT. `amdgpu_vram_mm`: almost no free blocks of any order. D-A's sampler: vram_used
510 to 511 MiB through the whole reload window. The boot again printed the two sdma0 fallback lines at driver start.

**The chain to check:** VRAM is full mostly because of our presenter's RADV allocations; any new VRAM need at a scene
reload means TTM evictions; TTM moves run on sdma0, the ring whose interrupt this box loses at every start; so a lost
sdma0 interrupt plus a full carve-out ties "fence processing every 100 ms saves it" together, and it starts on the
presenter's side, which is why the direct path's journal shows nothing.

**The 7.3 source** (upstream v7.3, read 2026-12-01: `sdma_v5_0.c`, `amdgpu_ttm.c`, `ttm/ttm_bo.c`, `amdgpu_vm.c`):

- TTM's copies run on sdma0: `amdgpu_sdma_set_buffer_funcs_scheds` puts each ready SDMA instance's ring (its page
  queue if `has_page_queue`; `sdma_v5_0_sw_init` creates no page queue) into `buffer_funcs_scheds`, and the count is
  `n` only with `vm_manager.concurrent_flush && !hub->sdma_invalidation_workaround`, otherwise 1; `amdgpu_copy_buffer`
  submits on `buffer_funcs_scheds[0]`. CHECKED that the first is instance 0's ring when it is ready; whether this chip
  has `concurrent_flush` (then copies may also go to sdma1) was not read.
- sdma0's fences are processed by its trap interrupt (`sdma_v5_0_process_trap_irq`: `SDMA0`, `ring_id` 0 →
  `amdgpu_fence_process(&adev->sdma.instance[0].ring)`), the 500 ms fallback timer, or a reader.
- Evictions are pipelined, not waited on by the CPU: `amdgpu_ttm_prepare_job` makes the evicted BO's fences scheduler
  dependencies of the copy job (`drm_sched_job_add_resv_dependencies`), `amdgpu_move_blit` hands the copy's fence to
  `ttm_bo_move_accel_cleanup`, and `ttm_bo_alloc_resource` adds the manager's eviction fences to the new BO as
  `DMA_RESV_USAGE_KERNEL` (`ttm_bo_add_pipelined_eviction_fences`). So every GPU job that touches a moved buffer, or a
  buffer placed where one was evicted, waits in the scheduler for an sdma0 fence. Page tables are the exception: "Always
  block for VM page tables before committing the new location" (a CPU wait, which arms the fallback timer). A VM's page
  tables are evicted only when idle and unlocked (`amdgpu_vm_evictable`: `dma_resv_test_signaled`, a trylock, and
  `last_unlocked` signalled); otherwise they stay.
- What this supports: with VRAM full, a new VRAM allocation at the reload (the presenter's, or a page table) triggers
  copies on sdma0, and graphics work then depends on sdma0's fences. If sdma0's interrupt is lost, that work waits up to
  500 ms for the fallback timer instead of at most 100 ms with the reader. CONSISTENT with the chain.
- What it does not show: any path where such a wait becomes a hang. Every wait found either goes through the
  scheduler or `dma_fence_wait` (fallback armed) or `ttm_bo_wait_ctx` (15 s timeout). The last link, from "graphics
  work held up to 500 ms on sdma0" to "the whole board stops with no kernel line", is still not in the source read.
- Not seen in our logs either: in eA the vram_used column stays at 533,450,752 B from 3 s before the hold to the stop,
  and the emulator's journal shows no new BO. A presenter allocation balanced by an eviction would leave vram_used
  unchanged, so this neither confirms nor refutes the chain.

**The presenter's VRAM** (the KytyPlus tree with the series applied, read on the laptop): every image the Vulkan side
creates asks for device-local memory. `Image::Create` (`src/graphics/host_gpu/renderer/image/image.cpp`) sets
`backing.memory.property = eDeviceLocal` for texture-cache images (the title's display buffers among them). The
presenter's prepared frame image (`presentation/window/swapchain.cpp`) does the same, at the window's size. The FSR
upscaler's intermediate and result images (`presentation/fsrUpscaler.cpp`) pick a device-local type. The buffer cache
makes 16 MiB device-local and 16 MiB "stream" buffers through VMA with `VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE`, cached
buffers as device-local, a GDS buffer as "stream", and a 96 MiB upload buffer (host). Add the swapchain images that
RADV allocates. Which of these the direct path still creates, and how many of the title's display buffers become
texture-cache images, the journal does not say. One line from VMA's statistics at start and at 60 s would say.

- A RADV word that moves device-local allocations to GTT: none known that we can cite. Not proposed (hard rule 4).
- Our own code can do it: the memory property in those few places is our choice. On this board VRAM and GTT are the
  same GDDR6 (the carve-out is reserved system memory), so a GTT image costs a GART lookup, not a slower memory.

**Next, one change each, cheapest first:**

1. **Headroom without code:** the same arm as the freezes, with the Plasma shell stopped for the run
   (`systemctl --user stop plasma-plasmashell.service` before, start after; the lean session's own step). Read
   vram_used before the hold to see how much it frees. If the reload survives twice with real headroom (tens of MiB
   free), the full carve-out is part of the cause. One variable, no build, no reboot.
2. **The presenter's images in GTT** (a test-build switch in KytyPlus: the memory property in `Image::Create`, the
   prepared frame image and the FSR images, `PREFER_HOST` for the device and stream buffers): frees up to 332 MiB of
   VRAM. It is the same direction as the direct-display target. Before writing it, one VMA statistics line (normal
   build) to see which allocations make up the 332 MiB.
3. **`amdgpu.vm_update_mode=1`**, being tested by the top session: removes the page-table SDMA jobs, but not TTM's
   copies on sdma0.

## 13. `amdgpu.vm_update_mode=1` froze before the hold; the test build fz448b (2026-12-01 21:40)

**The arm** (the top session's record; the maintainer's consent to the kernel argument): boot of 21:35 with
`amdgpu.vm_update_mode=1` (read back as 1), the shared normal build, run fr-213541, no reader,
`BC5_DIRECT_JOURNAL_QUIET=0`. The picture showed glitches (his eyes) and the box FROZE at 21:36:26, at t 43 s, BEFORE
the hold. The journal ends at "timing: t 43.348 s after that wait (acb 1907 dwords)"; the sampler's last line shows
MemAvailable 2.72 GB and VRAM 517,668,864 B. **Out**: it did not prevent the freeze and brought glitches. The argument
is removed after his power cycle. (Corrected 21:55, section 14: the maintainer held the touchpad himself in this run,
so the stop at t 43 s followed HIS hold, a reload; it was not a stop in ordinary play.) With this run, the board has
stopped seven times, all after a reload, every one without a kernel line.

**The test build fz448b** (written 21:45; `kit/freeze/mkvg448.py` on top of fz448, built by `kit/freeze/fzbchain448.sh`
into `d/privfz448b`; every switch off by default, so with no word it is bake 0448d):

| Switch | What it does |
|---|---|
| `BC5_0448_VULKAN_GTT=1` (lean and normal) | every allocation of the KytyPlus Vulkan side through VMA (`GraphicContext::CreateBuffer`, `CreateImage`, the stream buffers, the tiler's scratch buffers) limited to the memory types whose heap is not device-local (`VmaAllocationCreateInfo::memoryTypeBits`, the device-local bit dropped from the required and preferred flags); the FSR upscaler's two images pick such a type. RADV's swapchain images stay where RADV puts them. With no such type, nothing changes and a line says so |
| no word, normal build | one line per Vulkan allocation of 4 MiB or more (the first 64, then every 64th): what it is (image with its size and format, buffer, stream buffer), its size, its memory type and heap; VMA's per-heap statistics 10 s and 60 s after the allocator's creation (blocks, allocations, the process's usage and budget per heap) and the count and bytes of the patched sites' allocations in VRAM and in GTT |
| fz448's words | unchanged (section 8) |

Arms (the top session's order): first the headroom arm (the Plasma shell stopped, vram_used read before the hold), then
`BC5_0448_VULKAN_GTT=1` on this build, `QUIET=0` in both. The no-word run of this build is also the measurement of
what makes up the presenter's 332 MiB (the lines above).

**Checked on the laptop:** the patcher on the post-0448d files (`vma.cpp` +94 lines, `streamBuffer.cpp` +7,
`tiler.cpp` +4, `fsrUpscaler.cpp` +7 −2). The inserted helpers of `vma.cpp`, compiled with a stand-in of VMA's types
(clang, normal and lean, no warning but the host's `getenv` deprecation), give the type mask 0xa for a device with types
on a device-local heap 0 and a host heap 1, nothing with the word off, and the note and statistics lines in the
normal build only. The chain, end to end on a stand-in home: the four files reach the private tree, both builds
gain `BC5_0448_VULKAN_GTT` and fz448's words, and the unit stays `87ef3766`. **Not checked:** the four units compiling
in the real tree against the real `vk_mem_alloc.h`, and any run. Whether RADV accepts every optimal-tiled image the
texture cache makes in a GTT type is a question for the first run, and a failure shows as a "failed to create image"
line.

## 14. Correction: two runs had the maintainer's own input (2026-12-01 21:55, his word through the top session)

- **fr-213541 (`amdgpu.vm_update_mode=1`, section 13): MIXED INPUT.** He held the touchpad himself; the stop at t 43 s,
  before the scripted hold, followed his hold, that is a reload. Reading: `vm_update_mode=1` did not prevent the freeze
  and brought glitches. It is not a stop in ordinary play (section 13 corrected in place).
- **fr-201415 (arm E, section 11): MIXED INPUT.** His hold may have come before or with the scripted one at
  20:15:07.129. The stop still followed a reload with no fence reader, so the arm's reading stands (without the fence
  processing 6 of 6 froze, with it 3 of 3 survived). The timing in section 11 is measured from the SCRIPTED hold ("the
  journal ends about 0.4 s after the hold, before anything of the reload reached the backend"); if his hold came
  earlier, the stop came later after the real hold than written there, and "before the reload reached the backend"
  holds only as "before the reload's imports appear in the journal" (sync stayed at 0.0 to 0.1 ms to the end).
- D-A, D-B2, run 2, run 3, arm 1 and the earlier runs are not affected by his word. From now on he leaves the pad alone
  during scripted runs.
