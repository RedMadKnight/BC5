# F941 P0: who swaps in during the first title's memory-wall stalls (measurement plan, 2026-12-04)

## Question

On every kit since 12-03, the first title's lean runs stall with the GPU idle for 2 to 20 s, at about 90 to 120 s
(F941; kitS9's run 1: 20.1 s). At that point 14.6 GB of RAM is in use and 1.5 to 1.9 GB is in swap.

Swapped-out pages are more than anonymous memory alone explains. Before any fix (`F941-memory-wall-proposal`: P1
host RAM, P2 backing on first GPU touch), one run has to say:

- which process takes the major faults during a stall: the emulator, the compositor (`kwin_wayland`), the audio server,
  or the shell;
- which of the emulator's threads take them;
- what kind of pages they are:
  - anonymous (`RssAnon`, `VmSwap`, `workingset_refault_anon`);
  - shmem or memfd that is not exported (`RssShmem`, `Shmem`, smaps `Swap`);
  - file pages (`RssFile`, `workingset_refault_file`).

## Setup

- **Build:** the shared builds since the kitS9 swap (2026-12-04 19:19:25), lean, with no word. Lean is allowed: the
  sampler runs outside the emulator, so the run has no diagnostic.
- **Run:** one first-title za run (200 s), started as usual. The sampler is started just before it:

```
bash ~/bc5-work/exp0448/f941p0/f941p0-sampler.sh za-SW1-<time> &
```

The sampler waits up to 600 s for `kyty_emulator`, samples once a second until the emulator exits, and stops by itself.

- **What it reads:** only `/proc` and `/sys`. It writes only `~/bc5-work/exp0448/f941p0/<tag>-*.tsv` (a few hundred kB).
  There is no root, no `/proc` or `/sys` write, and no ptrace.
- **Cost:**
  - one pass over `/proc` per second, about ten forks;
  - every 5 s, `smaps_rollup` of the emulator. That walks the VMAs under the emulator's mmap read lock, so it is not
    taken every second.
- **Times:** `t` in every file is seconds since the emulator process started. That is the same zero as the MangoHud
  log's elapsed time, give or take the launcher's start-up.

| File | Content |
|---|---|
| `<tag>-sys.tsv` | `pswpin`, `pswpout`, `pgmajfault`, `pgscan_direct`, `pgsteal_direct`, `pgscan_kswapd`, `workingset_refault_anon` / `_file`, PSI memory `some` / `full` totals (us), `MemAvailable`, `Shmem`, `ShmemHugePages`, `SwapCached`, `SwapFree`, `AnonPages`, `Cached`, GTT used |
| `<tag>-proc.tsv` | per process (`kyty_emulator`, `kwin_wayland`, `pipewire`, `wireplumber`, `pipewire-pulse`, `plasmashell`, `Xwayland`): `VmRSS`, `RssAnon`, `RssFile`, `RssShmem`, `VmSwap`, cumulative `majflt` |
| `<tag>-thr.tsv` | each emulator thread with major faults that second: tid, comm, delta |
| `<tag>-rollup.tsv` | every 5 s, the emulator's `smaps_rollup`: `Swap`, `SwapPss`, `Shared_Dirty`, `Private_Dirty`, `Rss` |

**Laptop check.** `bash -n`, then a stand-in run on a fake `/proc` and `/sys` tree (`F941_PROC`, `F941_SYS`):

- the emulator was found, and a comm with a space was parsed;
- all four files were written;
- a thread's major-fault delta was caught;
- the sampler stopped when the process vanished;
- a second run with the same tag was refused.

## How to read it

1. Take the stall windows from the run's MangoHud log: frame times over 1 s, with start and end in elapsed seconds.
2. For each window, take the per-second deltas of `pswpin`, `pgmajfault` and PSI `full`, and of each process's
   `majflt` and `VmSwap`. Also take the thread lines inside it.
3. Decide:

| What the window shows | Reading | Next step |
|---|---|---|
| `kwin_wayland` (or pipewire / plasmashell) takes most major faults, its `VmSwap` falls | the present path waits on the compositor's swap-in | P1: host RAM. `MemoryLow=` on the session units is the maintainer's word; the direct display is the removal |
| the emulator's threads (DrawThread, the game thread, bc5-ring) take them, emulator `VmSwap` / rollup `Swap` falls, `RssAnon` rises | the emulator's own anonymous memory swaps back | read which allocation (heap or stacks); P2 / backing on first touch is not needed for that |
| the emulator takes them with `RssShmem` rising and `Shmem` steady | memfd pages that are not exported swap back (shmem is swappable until exported) | the census of unexported views: which maps they are, and whether the title writes them |
| `workingset_refault_file` and `RssFile` lead | page cache of the game's files (or the emulator's binary) refaulting | file pages; P1 again, or the title's read pattern |
| `pgscan_direct` rises with no swap-in | direct reclaim alone stalls the submitter | the GTT / TTM side; F952's catcher `BC5_0448_CS_WCHAN` on a normal run names the kernel wait |

## Verdict

Not run yet. The top schedules the run; this plan changes nothing on the box until then.
