# One memory: the model the build should have, and what stands between it and the box (exp 0448, 2026-12-01)

A design note, plan only. The maintainer's objection of 2026-12-01, relayed by the top session: the box and the
console each have ONE memory; a title's direct memory should be one object that the CPU and the GPU both see from
its allocation, with no import step whose timing has to be guessed. He is right about the model. Statements are
marked: **checked** (read by this session, with the place), or unverified.

## 1. What the console does, as far as a title can show it

- **Checked** (the three titles' own kernel calls in the declarations census): direct memory is allocated as a
  range of physical offsets (the allocation call returns the offset; the map call names it), and the GPU is given
  the address the CPU has (ADR 0005, ADR 0006: GPU address equals guest address). Allocated direct memory is real
  memory by its interface, touched or not.
- **Checked**: what the three titles allocate: first 12,406 MiB; second 12,352 MiB in its first 100 s (9,318 MiB
  in 281 allocations and one pool of 3,034 MiB); third 13,668 MiB, the whole pool offered, at about 10 s (F929).
- The size offered, 13,824 MiB (13,668 direct and 156 flexible): the repository's only source is F929 ("AnyPS5
  uses 13,824 MiB for the pool, no source shows the console giving less"). **Unverified** against a public
  document: TODO(verify). Whether the console commits at allocation or at first touch is not visible to a title
  and is not sourced here; it does not change the budget, since a title may touch all it allocated and the
  system's share lies outside that figure.

So "what is allocated is backed" is the model, and a rule that backs less is a workaround for this machine.

## 2. What the build does instead, and why

The CPU side is already one object: a memfd of the pool's size with shared views at the guest's addresses (ADR
0006; the upstream host's design, kept). The GPU side is not: ranges of the memfd are exported as dma-bufs
(udmabuf) in 2 MiB chunks and imported into the GPU driver, and only chunks that hold data, or that a list, a
hint or the map rule forces. ADR 0006 states the reason: "udmabuf pins — and so allocates — every page of a range
it exports, so the unit must be small enough not to materialise the pool's untouched parts". Everything called
lazy, eager, by data, named or unnamed exists only because exporting a range commits its memory.

The three forms the question names:

- **userptr.** Not usable for direct memory: the driver refuses file-backed pages (experiment 0014; the call
  passes the anonymous-only flag, backend `direct.cpp:873`), and direct memory is file-backed by design. For
  anonymous memory it is not a long-term pin: the submission call "revalidates each listed userptr BO by walking
  its user pages" (ADR 0006: 27 ms a submission with 5.4 GB mapped, the reason it was left for direct memory).
  The kernel's notifier code on this kernel was not read: TODO(verify).
- **One driver object mapped into the guest.** Considered and rejected in ADR 0006: "TTM populates a BO as a
  whole, so chunks would have to be created on first touch, i.e. behind PROT_NONE and a fault handler or
  userfaultfd — and a guest read() into untouched direct memory then fails with EFAULT inside the kernel instead
  of faulting the page in. It also replaces KytyPlus's memory backing instead of using it." Whether the driver
  would swap an idle object of a live process: unverified.
- **Never-touched pages of the memfd.** Exporting allocates them. ADR 0006's measure on the first title at 150 s:
  3,634 MiB resident costs 4,062 MiB at 2 MiB chunks and 8,032 MiB at 32 MiB chunks.

The box's figures during a run (read 2026-12-01 11:51 to 11:57): shmem 12.6 GB with Unevictable and Mlocked at
0.05 GB. That is what an exported range looks like: the pages stay on the ordinary lists, so neither counter
moves, but each is held by the dma-buf for the lifetime of the imported object (ADR 0006, point 4), so reclaim
cannot take them and they never reach the compressed swap. F921's record stands: the kernel's killer fired with
11.28 GB of shmem and 7.2 GB of swap free. What holds the memory is the build's own imported objects.

## 3. The unified form, and its budget

The unified form needs no redesign of the memory backing: export each allocation whole when it is made (or the
pool at start) and map every view for the GPU at its map call. The by-data import, the sync polling, the hints,
the cover for read-only chunks and the operand pass then have nothing left to do. Its price is exactly
"allocated equals pinned":

| Title | Allocated | Against the box (14.84 GiB of RAM; a 13 GiB limit on imported memory that the box sets itself; about 1.5 GiB held by the desktop and the system before a run) |
|---|---|---|
| first | 12,406 MiB | fits at the wall: the run of 11:36 with every GPU-writable view at its map pinned 12.68 GiB, left 0.21 GiB available and had one frame of 7.9 s |
| second | 12,352 MiB (first 100 s) | at the wall likewise: 12.48 GiB pinned and 0.69 GiB available in the run without lists |
| third | 13,668 MiB | does not fit with a desktop running: above the 13 GiB limit, and 1.2 GiB would remain for the kernel, the emulator and everything else |

The console can back the third title because its system share lies outside the 13.8 GiB; on the box the host's
share comes out of the same 14.84 GiB. The shortfall for the largest title is 1.5 to 2.5 GiB, and it is host
overhead: the desktop, the compositor, the presenter, the kernel.

## 4. What the title-free build costs each title today, and the give-backs in the order to try them

The kit of this experiment takes the first step (every GPU-writable view at its map, no name):

| Title | Pinned with its name lists | Pinned in the title-free form | Record |
|---|---|---|---|
| first | 8.5 GiB | 12.68 GiB (+4.2 GiB), 0.21 GiB available, one 7.9 s frame | the top session's run of 11:36 |
| second | 11.6 to 12.3 GiB | 12.48 GiB, 0.69 GiB available, clean on lean and normal | its run of 11:44 |
| third | 10.3 GiB | as before by memory; its start without the flip deferral ends at 3 s for another reason (the flip's order, in the kit) | its runs of 12:00 to 12:08 |

The first title's 4.2 GiB is made of four views (section F of the inventory): 1,962 MiB its general heap, which
it maps GPU-writable; 1,486 and 592 MiB the unwritten parts of two resource heaps; 188 MiB two video heaps.

Give-backs on the host side, in the order to try them:

1. **The desktop out of the play.** The lean shortcut already stops the shell (about 0.16 GiB and its GPU
   buffers). The direct-display target of 2026-11-26 (no compositor, no presenter that copies) is the large one:
   the 1.5 GiB that the desktop and the system hold before a run is the first place the shortfall can come from.
2. **The emulator's own share.** Measured during a run: slab 0.5 GiB, page tables 0.1 GiB, the emulator's own
   anonymous memory 0.3 GiB, the page cache of the game's files (F935: the stream from the NAS needs room). The
   page tables and the slab follow the number of imported objects and mappings; one object per allocation instead
   of thousands of chunk imports lowers both. To be measured, not promised.
3. **A trap on the GPU's first write to an unbacked page** (experiment 0443, route 4d: untried, needs the pinned
   test module). It is the only way to back less than what is allocated without losing a GPU write; everything
   short of it (sharing or giving back untouched chunks) loses one, as section G4 of the inventory argues.

What is not a give-back: the size of memory offered to the guest (F394, F826: the second title does not start
below about 12.5 GiB), and the name lists (they are the thing being removed).

## 5. The steps, smallest first, each universal

- (a) Every GPU-writable view backed at its map; the name lists and the built-in heap name gone (this kit).
- (b) Every view with any GPU bit backed at its map. Sizes: first 12,406 MiB (no change), third 10,220 MiB,
  second about 13,700 MiB mapped, which is more than its allocations because views alias; the count that
  matters is allocated memory, 12,352 MiB. To be re-counted by allocation before it is built.
- (c) The box's own limit on imported memory and the host overhead (give-backs 1 and 2).
- (d) One export per allocation, made at the allocation call, and no import by data. What leaves the unit with
  it: the scan for chunks that hold data, the sync before a submission, the hint windows, the cover for
  read-only chunks, the operand pass. ADR 0006 chose chunks for one reason, quoted above; the change that makes
  the whole-allocation form worth building now is the order itself (no title-specific word, so the lists that
  made chunks affordable are gone) together with give-back 1.
- (e) When the box cannot back an allocation, the allocation call fails, as on a machine with less memory; never
  a fault later.

## 6. Words that still take names

`BC5_GUARD_BYDATA_NAMES` and `BC5_GUARD_CAP_NAMES` stay, in the normal build only: they take a list from the
person debugging. No default of either names a title's heap: the first has no default, and the second's default
is the range name the host's own allocator gives, the same for every title.

## 7. What leaves the code at each step

Line numbers are those of the unit after this experiment's kit (`bc5LleAgc.cpp`, 17,192 lines, unit `de213e4e`);
sizes are the spans between function starts, so they include comments. **Checked** by reading the function list.

| Block | Where | Lines | Exists because | Leaves at |
|---|---|---|---|---|
| The two name readers and the name class | 2260-2320 | 60 (already down from 150) | lists of heap names | (a): done in this kit, as stubs; the stubs and the `lazy` / `eager` fields of a view go at (c) |
| The map rule (`mw439_*`) | 2322-2349 | 28 | which views are imported at their map | stays through (b) as the rule itself; at (c) it is the whole policy |
| The view table (`direct_views_build`, `direct_views`, the covered test) | 2350-2668 | 320 | the import works per view and chunk | (c): shrinks to "one object per allocation, one mapping per view" |
| The cover for read-only chunks (`k1r412_*`) | 3510-3773 | 265 | a GPU read of a chunk no one imported must not fault | (b): no view with a GPU bit has an unimported chunk |
| The import by data (`direct_sync_one`, `direct_sync`) | 3774-4237 | 465 | chunks are imported when they hold data | (c); at (b) it still serves views without any GPU bit |
| Forcing a range (`direct_force`) | 4238-4366 | 130 | a hint or an operand names memory not yet imported | (b) for views with a GPU bit; (c) entirely |
| The mapping sync before a submission (`sync_mappings`) | 4367-4646 | 280 | the set of imported chunks changes while the title runs | (c): mappings change only at a map or unmap call |
| The scratch fill (`scratch_*`) | 4707-4840 | 135 | holes between imported chunks that a submission still names | (b) |
| The cap and ledger of experiment 0412 (`guard0412_*`) | 5371-5606 | 235 | imports had to be bounded and counted | (c); normal-build diagnostics may keep the count |
| The hints from the stream (`hint_targets`) | 5607-5862 | 255 | render targets must be imported before the GPU writes them | (a) for GPU-writable views (they are imported already); (b) entirely |
| The writers census (`ww412_*`, `wc412_*`) | 3324-3509 | 185 | to find who writes a chunk first | (b), normal build only |

About 2,300 lines of the unit serve the import and nothing else. In the backend (`direct.cpp`, 1,917 lines)
`import_memfd` and `map_shared` stay, the read-only mapping variant of the cover goes with it, and the userptr
path stays for the anonymous rest of the guest (stacks, module data, flexible memory), which is not direct memory.

## 8. The closed register, read before (b) and (c)

| Record | What it tried or decided | Its reason | Does the reason still hold? |
|---|---|---|---|
| ADR 0006, the chunk size | 2 MiB chunks that hold data, not whole ranges | "udmabuf pins — and so allocates — every page of a range it exports" | Yes, as a fact. It is the price of (c), not an obstacle to it: the model says allocated memory is real |
| ADR 0006, one driver object mapped into the guest | rejected | whole-object population; a guest read into untouched memory fails inside the kernel; replaces the host's backing | Yes. (c) does not need it: the memfd stays the backing, only the export becomes whole |
| ADR 0006, leaving objects off a submission's list | rejected for submissions that draw | page-table entries may point at pages taken back | Yes; not touched by (b) or (c) |
| Experiment 0288 (F353, F394) | measured what the eager import pins for the second title | 11.4 GB within three minutes, a plateau; 3.7 GB still all zero after nine minutes | Yes, and it is the size of the second title's cost under (c): about 1 GiB above its lists, since it allocates 12.35 GiB |
| Experiment 0379 (F540, F541) | all-zero chunks of two render heaps left unpinned behind a canary | 1.9 GB less at the same frame rate; **but** "The GPU wrote non-zero data into 18 MiB ... that was zero in all six S1 scans ... whatever the GPU wrote there before the check ... was lost"; not integrated | The saving is real and the loss is real: it is the measured case of section G4's argument. A give-back of untouched GPU-writable chunks stays closed |
| F921 | pinned shmem cannot be swapped; one run killed by the kernel, the next froze the machine | 11.28 GB pinned, 7.2 GB of swap free | Yes: the limit (c) has to respect is RAM, not the swap |
| F929 | locking the imports made it worse and was dropped; "the exact GPU-protection rule would free 0.4 GB: not written" | resident equals pinned for the third title; 96 % of its pinned bytes are GPU-readable | Yes, and it sizes (b) for the third title: importing every view with a GPU bit pins about what is pinned today |
| Experiment 0412, the at-map rule with the sparse span (sections 53, 54) | one run, a GPU hang and a reboot under PSI 43 to 65 % | cause not decided; "not to be run together again until R2 has a test of its own away from the wall" | The sparse span stays closed. The at-map rule alone was never run by itself: (b) is that run, and must be made away from the wall first (the third title, not the second) |

The change that makes (b) and (c) worth building now, where each was set aside before: the order of 2026-12-01
removes the name lists, which were what made by-data import affordable to steer; and the direct-display target
removes host overhead that the budget needs.

## 9. Host overhead that has to go first, and the budget again

- The desktop and the compositor: about 1.5 GiB before a run; the lean shortcut returns 0.16 GiB of it today.
- The presenter's own copy of each frame and the Vulkan device it runs on: not measured by this session;
  F929 counted 381 MiB of GPU driver pages and 139 MiB of the shell's GPU memory in one run. To be measured once
  with the direct display, which removes it.
- The limit on imported memory, 13 GiB, is a kernel parameter the box sets (`ttm.pages_limit`). It is below the
  third title's allocation (13,668 MiB), so (c) for that title needs it raised, and RAM to back it.
- The memory offered to the guest, 13,824 MiB: the only source is another emulator's figure (F929); a smaller
  offer is not a give-back (F394, F826).

| Title | (a) pins | (b) pins | (c) pins | Fits with today's overhead |
|---|---|---|---|---|
| first | 12.68 GiB (measured) | the same (every view has a GPU bit) | 12.4 GiB allocated: the same | at the wall (0.2 GiB available) |
| second | 12.5 GiB (measured) | to be counted by allocation; at most its 12.35 GiB allocated | 12.35 GiB | at the wall (0.65 to 0.69 GiB available) |
| third | 10.3 GiB (measured) | about 10.2 GiB (every direct view has a GPU bit; F929: resident equals pinned) | 13.67 GiB | (a), (b): yes, 3 GiB available; (c): no |

## 10. The first test that needs the box for (b): a kit plan, not built

**Question.** With every view that has any GPU bit imported whole at its map, do the three titles run, and what
is pinned against step (a)?

**Build.** One private build of the shared tree after bake 0448c: the map rule's test becomes "any of the four
GPU bits" behind a value of the existing word (`BC5_DIRECT_EAGER_GPU_WRITE=any`), default unchanged. Nothing else.
Lean and normal.

**Runs, in this order, each lean then normal, memory every 5 s, the settings file proved per run:**

1. The third title (away from the wall: 3 GiB available): `=any` against the default. Expected from F929: about
   the same pinned memory; the read-only cover's lines (`k1r412`) fall to zero.
2. The first title: `=any` must equal the default (it has no view without bit 0x20).
3. The second title LAST, and only if 1 and 2 are clean: `=any` against the default, with a floor on available
   memory that ends the run before the kernel does (the sampler stops the unit under 0.3 GiB), because its maps
   with a GPU bit sum to more than the box can pin and the count by allocation is not known yet.

**Counted in the normal build:** imported bytes at each map call by protection class; chunks the cover served
(should be none under `=any`); forced ranges and hint imports (should be none for views with a GPU bit).

**Accepted when:** no fault record, no GPU line; the third and first titles pin no more than under (a) plus
noise; the second title's figure is known, whatever it is. A result that does not fit is a result: it sizes what
the host has to give back before (b) becomes the default.

**Not in this test:** (c); the sparse span; any give-back of untouched chunks.

## 11. A title at the wall today: what can be given back at once, sized (2026-12-01 13:12)

The first title on the title-free build, reported by the top session: pinned GPU memory 12,980 MiB (12.68 GiB) of the 13.0 GiB
limit, 0.17 to 0.24 GiB available, 56.81 frames a second on lean against 58.2 to 58.6 before. Read on the box at
13:12, during the second title's run of the same chain (**checked**): RAM 14.84 GiB; shmem (the pinned direct
memory) 11.99 GiB; all anonymous memory of the whole system 0.35 GiB; slab 0.49 GiB (0.33 unreclaimable); page
tables 0.10 GiB; vmalloc 0.12 GiB; swap in use 0.69 GiB of zram; the carve-out's 0.48 of 0.50 GiB in use.
Processes by resident size beside the emulator: the desktop shell 142 MiB, the package mount 63, a python
process 53, the compositor 36, the sound server 26, the remote-access daemon 24, and nothing else over 23 MiB.

| # | Give-back | Size | Risk | Verdict |
|---|---|---|---|---|
| 1 | Raise the box's limit on imported memory (13 GiB) | none in RAM | at the limit an import FAILS: the unit journals "import ... FAILED", never retries those chunks, and a GPU access there ends the run with a fault record (read in the unit's import loop) | Raise it only so that the limit is not hit BEFORE RAM is. The first title is 0.32 GiB under the limit and 0.17 GiB from the end of RAM: RAM is the nearer wall. It moves no memory |
| 2 | The emulator's own memory | about 0.1 GiB anonymous (F929: 108 MiB), 0.38 GiB of GPU driver pages for the presenter and the compositor (F929) | none known | Nothing to take today; the presenter's share goes with the direct display |
| 3 | Stop more of the desktop for a play | under 0.1 GiB beyond the shell (142 MiB, which lean already stops) | the sound server and the compositor must stay | Not worth doing: the desktop is not where the memory is |
| 4 | The carve-out and the kernel | the 0.5 GiB carve-out is in use (0.48); the kernel holds about 0.7 GiB (slab, page tables, vmalloc), part of it following the number of imported objects | a smaller carve-out was not measured on this build | Nothing today |
| 5 | Zero pages shared until first touch, under the export | none | the export pins the file's own pages, and the GPU writes through its own page table with no fault a copy could be made at | Not possible |
| 6 | A swap file on the NVMe beside the compressed swap | up to the anonymous memory that is not the title's: about 0.3 to 0.5 GiB | swap-in latency for desktop processes after a play | The only one of these that returns RAM today, and it is small |

So the fast give-backs sum to under 0.6 GiB. The memory is the title's own 12.4 GiB of direct memory, pinned
whole because the build now does what the console does. What changes the picture is one of: the direct display
(the presenter's and compositor's GPU memory, and the limit they count against); a trap on the GPU's first write;
or, as a stated heuristic and not the model, importing at the map only what the CPU cannot read (it leaves the
first title's general heap, 1,962 MiB mapped and 868 MiB written, to the import by data: about 1.1 GiB less
pinned; the third title's two views are CPU-readable and unnamed, so that rule needs the unnamed case beside it).

**Frame rate.** The first title has always run with deferred flips (the settings file set it), so the new
default row is not what changed for it; what changed is the import at the map. Whether the 56.81 is memory
pressure is decided by two kernel counters over the run: the growth of the "full" total of
`/proc/pressure/memory` (time every task was stalled on memory) and of `pgscan_direct` in `/proc/vmstat` (pages
scanned by tasks reclaiming for themselves). The three chains now sample both with the memory lines and print
their growth per run.

**Correction (13:30).** The first form of this section, and the message that went with it, said the first title
stood at "12.98 GiB of the 13.0 GiB limit, 20 MiB from it". The chain's column is in MiB: 12,980 MiB is 12.68 GiB,
and the limit is 13,312 MiB. The title is 332 MiB under the limit; the nearer wall is RAM (174 MiB available in
the lean run). The figure agrees with the run of 11:36 (12.68 GiB). What is said about the limit's failure path
stands; "raise it so that RAM is hit first" is then already the case for this title.
