# What is title-specific between the double click and the frames (exp 0448, 2026-12-01)

The maintainer's order of 2026-12-01 11:38, relayed by the top session: no title may need a word that is specific
to it; what a title needs is decided at run time, for any title.

This is the inventory, part 1 of the order. **Sources and their limits.** The launchers were read in this
branch's copies, not on the box: `tools/scripts/launchers/play-any.sh` is the box's file (same checksum
`29c616f9`); `play-pkg.sh` here is `e6263ec2` against the box's `ec601634` and the image launcher here is `3024f820`
against the box's `e943bd8f` (the copy under `experiments/0420-games-menu/` has that checksum), so their line
numbers are this branch's and the lines the top session read on the box (52, 54, 56, 58) agree with them;
`bc5-run.env` exists only on the box (`e5030475`): its four lines are as the top session read them, the rest is
from the template `bc5-run.env.in`. The build was read in the laptop's copy of the shared tree before bake 0448b
(unit `49237a33`; the bake changed one block and two rows) and of the backend export. "Checked" below means read
at that file and line by this session. "The image launcher" is the launcher script for game images in
`tools/scripts/launchers/` (its file name carries a title name, so it is not spelled here).

## A. Words and paths in the launchers and the environment file

| # | Where | What | What it is for | Title-specific how |
|---|---|---|---|---|
| A1 | `bc5-run.env` (template line 8) | `BC5_DIRECT_LAZY_NAMES` = one heap name | The first title's CPU heap is not imported for holding data (exp 0020: the import ran out of memory at 6.8 GiB) | A heap name of the first title, given to EVERY title |
| A2 | `bc5-run.env` (template line 9) | `BC5_DIRECT_EAGER_NAMES` = two heap names | The first title's two GPU heaps imported whole at their map (a draw into one faulted) | Heap names of the first title, given to every title |
| A3 | `bc5-run.env` (template line 13) | `SHADPS4_SYSMODULES_PACK_DIR` = a folder under the first title's mount | System libraries taken from the first title's own `fakelib` | A path holding the first title's id, given to every title |
| A4 | `bc5-run.env` (template line 22) | `BC5_DIRECT_FLIP_DEFER=1` | exp 0045: the flip queued behind the frame; 54 to 57 frames a second in the first title | Not a name, but a behaviour chosen for one title and undone for another (A7) |
| A5 | `play-pkg.sh:52` | `BC5_DIRECT_EAGER_NAMES` += about twenty heap names | The second title's heaps the GPU reads or writes before the CPU does; without the list it ended at 3.9 s (2026-11-24) | Heap names of the second title |
| A6 | `play-pkg.sh:54` | `BC5_DIRECT_LAZY_NAMES` += four heap names | exp 0330: four CPU-only heaps not imported, 242 MiB less pinned | Heap names of the second title |
| A7 | `play-pkg.sh:56` | `unset BC5_DIRECT_FLIP_DEFER` | exps 0080, 0081, 0171: deferred flips lose this title's menu glyphs | One title's behaviour differs from the others' |
| A8 | `play-pkg.sh:58` | `unset SHADPS4_SYSMODULES_PACK_DIR` | Undoes A3 for this title | Exists only because A3 is title-specific |
| A9 | `play-pkg.sh:40` | `--fullscreen` added | The maintainer's wish for this title | A window mode by launcher; exp 0435 already keeps the window mode per title in the build (C1) |
| A10 | `play-pkg.sh:59` | `KYTY_BC5_SAVEDATA_DIR` = a save folder of this launcher | The second title's saves kept apart | A save root chosen by which script ran, not by the title's own id |
| A11 | `play-pkg.sh:60`, `:101` | the package mount's disk cache; `MALLOC_ARENA_MAX=2` for the mount | exp 0113, F353: properties of mounting a PACKAGE | Not title-specific in nature; tied to this script because only it mounts packages |
| A12 | `play-pkg.sh:62` | `BC5_DIRECT_TIMEOUT_PROBE=1` on the normal build | exp 0160: a diagnostic at a fence timeout | A diagnostic one title's launcher sets and the other does not |
| A13 | image launcher `:57` (box copy) | `BC5_DIRECT_CHAIN` default 2 | Submission chains; the template says they are the build's own default now | Set by one launcher only; probably dead (to check against `switch_defaults.hpp`) |
| A14 | image launcher `:62` (box copy) | `KYTY_BC5_APR_READAHEAD` default 4 | F286, F287: read-ahead with the worker fix | Set for every title except the second, by which script ran |
| A15 | image launcher `:9-10` (box copy) | the default image and mountpoint, with the first title's id and name | Starting with no argument runs the first title | A title's file name in a launcher (this branch's copy reads them from a box-only file instead) |
| A16 | `play-any.sh:51`, `:119` | the second title's id; a folder with that id goes to `play-pkg.sh`, any other to the image launcher | "the title keeps its settings" | The dispatch itself is by title id |
| A17 | `play-any.sh:145-148` | an image whose file name starts with the first title's id gets no pack word; any other image gets `<mount>/fakelib` as the pack | A7-like special case for A3 | A title id in the launcher |
| A18 | `play-any.sh:138-140` | a `.pkg` goes to `play-pkg.sh`, an image to the image launcher | Two mount procedures | By what the argument IS: this one is already a property of the argument; only the scripts behind it carry A5 to A10 |

`lean-session.sh` and `pad-volume.sh` hold nothing title-specific (**checked**: no id, no title name, no branch on
a script name). `KYTY_GUEST_MEMORY_MB`, the input file, the SDL words, `PLAY_CAPTURE` and the journal word of
`bc5-run.env` are the same for every title.

## B. Inside the build: names and ids as literals

| # | Where | What | Finding | Title-specific how |
|---|---|---|---|---|
| B1 | unit `bc5LleAgc.cpp:2272` | reader of `BC5_DIRECT_LAZY_NAMES` | exp 0020 | The mechanism that takes heap names (A1, A6) |
| B2 | unit `:2348` | reader of `BC5_DIRECT_EAGER_NAMES` | F88, F96 | The mechanism that takes heap names (A2, A5) |
| B3 | unit `:2284-2292` | the heap name "FileSystem" taken OUT of the lazy list | exp 0419, fault record of 11-14 | A heap name of the second title as a literal in the code |
| B4 | unit `:2360-2364` | the heap name "FileSystem" always eager | exp 0421, F443, F468, F472 | The same literal; applies to any title that names a heap so |
| B5 | unit `:2330` | reader of `BC5_GUARD_BYDATA_NAMES` (a diagnostic word, normal build) | exp 0412 | Takes heap names; off unless set |
| B6 | unit `:4875`, `:4960` | `BC5_GUARD_CAP_NAMES`, default "AMM" | exp 0412's cap | "AMM" is not a title's name: the HOST gives it (B7). The word still takes names |
| B7 | `libAmpr.cpp:1968, 2160, 4221, 4628, 4651`; `memory.cpp:6800` | the range name "AMM" | the host's own AMM library names what it reserves | The system's name for the system's allocator, the same for every title: not title-specific. A5 lists it only because the launcher's list is by name |
| B8 | `memory.cpp:6652, 6743, 7571, 7585` | the range name "anon" | the host's fill-in for a map without a name | Host-given, every title; bake 0448b's rule reads it |
| B9 | `runtimeLinker.cpp:2494` | reader of `SHADPS4_SYSMODULES_PACK_DIR` | bake R: BC5's own three modules are the default, a title-shipped copy or its `fakelib` wins | The word itself is a path; what is put in it is A3 |
| B10 | `runtimeLinker.cpp:2501-2520` | deny list of system modules, default one module name, plus `SHADPS4_LLE_SYSMODULE_DENY` | upstream | A SYSTEM module's name, every title: not title-specific; the word takes names (unset everywhere, to confirm on the box) |
| B11 | `runtimeLinker.cpp:2609` | three file names (the main executable, the kernel library twice) | upstream | System file names, the same for every title |
| B12 | `loader/gamePatch.cpp:85-100` | a patch plan file keyed by title id and game version | upstream's game patches | Title-keyed BY DESIGN; nothing loads a plan unless one is given (to confirm: no plan file on the box) |
| C1 | `bc5/title_settings.hpp`, `hostInput.cpp:546-590, 680-735, 1004` | per-title `input.cfg`, window mode, render scale, MangoHud switch, GPU timestamp scale, under a folder named by the title id | exp 0435, 0301, 0047 | Keyed by the id, but it holds the USER's choices for a title (what he set in the menu), as a console keeps per-game settings; no behaviour of ours is chosen by it. To be decided by the top session whether the order covers it; my reading: it does not, except the launcher's `--fullscreen` (A9), which this already replaces |
| C2 | `libSaveData.cpp:265`, `libAppContent.cpp:52-95` | the title id read from the title's own parameter file, for save paths and content calls | console behaviour | The title's identity used as the console uses it: not a switch |

**Checked, nothing found:** no title id as a literal in a condition anywhere in `src/` or the backend (the ids that
appear are in comments: `renderDraw.cpp:838`, `memory.cpp:5390`, `libNpCppWebApi.cpp:56-60`,
`libSaveData.cpp:1575`, `elf.cpp:455`); no `kTitleDefaults` table any more; no heap-name literal other than B3, B4
and the host's own B7, B8; no compare against a title's module or file name. Not read: the Qt launcher under
`src/launcher/` (not built here) and the 500-odd upstream files beyond these greps.

## C. What can replace each, at run time (first reading; part 2 of the order works these out)

- **A1, A2, A5, A6, B1 to B4 (the name lists).** The property the lists stand for is "the GPU touches this memory
  before, or without, the CPU". Two name-free ways. (i) Console behaviour: every view mapped GPU-writable is
  imported at its map (`BC5_DIRECT_EAGER_GPU_WRITE=1`); the cost is this machine's memory, and the top session's
  runs of today measure whether the three titles fit. (ii) A rule from the stream: import what a submission names
  as a write target (Q45, exp 0439's five failed starts; not solved).
  **Checked from the map counts of this experiment:** the first title maps all 12,406 MiB GPU-writable and nothing
  else, so its lazy heap IS GPU-writable by its map call: the protection does not separate A1's heap, and under
  (i) the first title pins all it maps. The second title maps 41 views (1,500 MiB) not GPU-writable; whether its
  four lazy names (A6) are among them is **unverified** (the census's map lines on the box give name and
  protection per map). If they are, (i) keeps A6's saving without a name. What A1 saves is then the open cost:
  F924 measured +5.6 GiB on the first title with the value 1, and whether that run had A1 in its environment is
  to be read from its record (the top session's question).
  B3 and B4 fall with the lists: under (i) a heap named so is imported if GPU-writable, and if a title's GPU
  reads a CPU-written chunk of a view that is NOT GPU-writable, the by-data import already covers it.
- **A4, A7 (flip deferral).** One behaviour for every title. The console's: a flip takes its place behind the
  buffers submitted before it. Last night's flip label census shows the host does not keep that order today (the
  label is cleared about 10 ms after the call whatever the state of the arming buffer), with the deferral unset;
  the deferral is a second, different timing of the same event. The universal form is the flip as an entry of the
  queue (the hold-queue design), after which the word has no meaning; until then one value for all three, chosen
  by a run, since the second title's lost glyphs with deferral are a fault of the deferral, not a taste.
- **A3, A8, A17, B9 (the library pack).** Bake R made BC5's own modules the default and lets a title's own copy
  (its root, `sce_module/`, `fakelib/`) win, found by the build from the title's folder. The third title already
  starts that way with no pack word. Remaining question, a read: whether the first title still needs a library
  from its `fakelib` that the build does not find by itself when the word is absent (the top session's run of the
  first title without the four lines answers it).
- **A16, A18, A10, A11, A13, A14, A15 (the launcher).** One script for any title, branching only on what the
  argument is: an installed folder (run it), a package (mount with the package cache and the mount's allocator
  word, then run), an image (mount, then run). Save root, read-ahead, chains, diagnostics: one value for every
  title, in the build's defaults where they are behaviour and in the one launcher where they are paths. The
  second title's own save folder (A10) becomes the per-title save path the build already derives from the
  title's id (C2); moving his existing saves is his data and needs his word.
- **A9.** Dropped: the build restores the window mode he last chose for that title (C1).
- **A12.** A diagnostic: the same for every title on the normal build, or off.

## D. Acceptance, written before any run (to be extended in part 3)

1. No launcher, environment file or code path names a title id, a title's heap name, a title's module or file
   name: a grep over the kit's files and the tree, run by the chain, with the host's own names (B7, B8, B10, B11)
   listed as the allowed ones.
2. The three titles start from both shortcuts with the SAME environment and no word between them.
3. Frames and memory per title against today's numbers, lean and normal apart, each against a plain run of the
   same binary.

## E. Does the allocation's memory type separate GPU memory from the rest? No (read 2026-12-01)

The top session's candidate: the memory type a title passes when it allocates direct memory is its own run-time
statement of which memory is the GPU's; "a view of GPU-type memory is imported at its map, CPU-type memory by
data" would replace every name list. **Checked** against the declarations census's call lines on the box (the
kernel calls with their arguments: `raw-de-v8-first`, `raw-de-v8-second`, and the third title's lines beside
them; allocations joined to the maps of them by the direct-memory offset). The second title's lines cover its
first 100 s, the others a whole run.

| Title | Allocations by type | Type edits |
|---|---|---|
| first | type 11: 3 (5,468 MiB); type 12: 5 (6,938 MiB) | 0 |
| second | type 12: 281 (9,318 MiB); type 0: 1 (3,034 MiB, mapped only without a name, flag 0x10) | 0 |
| third | type 12: 9 (13,668 MiB) | 0 |

The first title's views (name, protection, type, MiB; "eager" and "lazy" are today's name lists):

| View | Protection | Type | MiB | Today |
|---|---|---|---|---|
| TextureMemory | 0xf2 | 12 | 4,608 | by data |
| ResourceMemoryAllocator | 0xf2 | 11 | 3,232 | by data |
| GpuGarlicMemory | 0xf2 | 11 | 2,172 | eager |
| orbis_user_malloc | 0xf3 | 12 | 2,016 | lazy |
| GpuOnionMemory | 0xf2 | 12 | 184 | eager |
| VideoPlayerHeap | 0xf2 | 12 | 128 | by data |
| VideoPlayerTexture | 0xf2 | 11 | 64 | by data |

Which views break the rule:

- **First title:** the eager heap GpuOnionMemory and the lazy heap orbis_user_malloc are both type 12. Type 11
  alone would import 5,468 MiB at the map (3,232 MiB of it by data today) and leave the onion heap by data.
- **Second title:** every allocation of the title is type 12: its eager list (about twenty names), its lazy four
  and everything else. The type says nothing.
- **Third title:** all nine allocations are type 12: the two views the GPU writes first (4,030 MiB) and the
  29,877 maps that are not GPU-writable (6,188 MiB). The type says nothing. (Experiment 0439 had read the same:
  "memory_type 12 in all 9 logged allocations, 0 type edits".)

So the type separates nothing in two titles and the wrong way in the first. Which constants 11 and 12 are on the
console is not read from a public source: TODO(verify).

**The protection does not separate them either.** Checked in the same lines:

- The CPU-read bit: the first title's lazy heap is the only view with CPU read (0xf3; all others 0xf2), which
  would fit "no CPU read and GPU-writable: at the map". The third title breaks it: the two views that fault are
  0xf3, CPU read-write, exactly as the first title's lazy heap (same type 12, same flag 0x10; only the name
  differs: one has a name, the other has none).
- The second title: of its lazy four, two are GPU-writable by their map call (protection 0x3f2) and two are not
  (0xc2); of its eager list, the render and asset heaps are GPU-writable (0xf2, 0x32) and six are NOT (0xc2:
  among them the physics, dynamic, component and effect heaps). Bits 0x40 and 0x80 of that 0xc2 are not read
  from any source here: TODO(verify) what they grant; if they are a GPU access of another kind, the eager list
  is explained by them, and that is worth one read.
- "GPU-writable and no CPU read, at the map" would import 10,388 MiB for the first title and the second title's
  7,534 MiB (the set the value 1 imports, measured at the 13 GiB limit), and would not import the third title's
  two views.

**What this leaves.** No argument of the allocation or of the map call separates, for all three titles, memory
the GPU writes first from memory that is merely mapped for it: the first title's CPU heap and the third title's
GPU-written views are the same in type, protection and flags. Two honest forms remain: the console's (everything
GPU-writable at its map; the first title then pins 12.68 GiB on this box, the top session's run of 11:36) and a
rule from use, i.e. from what a submission makes the GPU write (Q45). Presence of a name (bake 0448b) is a third
form that fits these three titles and is a heuristic.

**Experiment 0439's MTYPE words were another use of the same idea.** `BC5_0439_MTYPE` set the GPU page-table
cache attribute (cache-coherent or uncached) of every guest mapping, on the reasoning that "the GPU mapping's
MTYPE follows the memory type the title asked for"; since the third title asks one type for everything, it was
applied to every mapping. Dropped in that experiment's bake plan: "~1.8x per CP pair (exp 0443 mtcost), stall 1
and half the rate with UC". That was the cache behaviour of a mapping, not whether to import; nothing of it
bears on this question except its count of the third title's types, which agrees with the read above.

## F. Where the type is recorded; who maps the view; what an at-map import would add (read 2026-12-01)

**The memory type is in the census files already** (checked in the three `.census` files of the run
`raw-de-v13-second-off`): it is the fifth argument of every `KernelAllocateDirectMemory` line (search start,
search end, length, alignment, type, the offset returned) and the third argument of every
`KernelMapDirectMemory2` line (address, length, type, protection, flags, offset, alignment). No new census word
and no build is needed for it. The second title's maps through `KernelMapDirectMemory2` (22,080 of them in
100 s) all pass type 12 again, on the one allocation made with type 0; so every view of that title is type 12 by
the map as well.

**Who maps it (candidate 2) does not separate either.** Checked in the same lines:

- First title: 8 allocations, 8 plain named maps, no batch map, no `KernelMapDirectMemory2`. Its eager heaps and
  its lazy heap come through the same call.
- Third title: plain named maps with the host's fill-in name (29,880) and 491 batch maps; the two views the GPU
  writes first are plain maps like the rest.
- Second title: the plain named maps carry all its named heaps, eager and lazy alike; the maps through
  `KernelMapDirectMemory2` and the batch call are the unnamed ones (the pool with flag 0x10), most of them
  readable by the GPU only (protection 0x13: 20,084 maps, 4,082 MiB).

So the path tells the pooled small maps of one title from its named heaps and nothing about the other two.

**What an at-map import would add for the first title** (the census's class table of a whole run: mapped, holding
data, imported, in MiB):

| View | Mapped | Holds data | Imported today | At the map adds |
|---|---|---|---|---|
| TextureMemory | 4,608 | 4,016 | 4,016 | 592 |
| ResourceMemoryAllocator | 3,232 | 1,746 | 1,746 | 1,486 |
| GpuGarlicMemory (eager today) | 2,172 | 2,172 | 2,172 | 0 |
| orbis_user_malloc (lazy today) | 2,015 | 868 | 53 | 1,962 |
| GpuOnionMemory (eager today) | 184 | 184 | 184 | 0 |
| VideoPlayerHeap | 128 | 4 | 4 | 124 |
| VideoPlayerTexture | 64 | 0 | 0 | 64 |

The sum of the last column is 4,228 MiB, which is the top session's run of 11:36 against the plain run (12.68
against 8.5 GiB): the count and the run agree. Read from it:

- The lazy name saves 815 MiB of written data that is not imported (868 holds data, 53 imported) and, against an
  at-map import, 1,962 MiB.
- Importing at the map every GPU-writable view the CPU cannot read (all but the CPU heap) would add 2,266 MiB
  for this title: about 10.7 GiB pinned. It is the protection rule of section E, which the third title breaks.
- The two eager heaps cost nothing extra at the map: the title writes all of both. What the eager list buys for
  this title is not memory but timing: the import before the GPU's first write.

The class table is in the first title's file only (it is printed at the end of a run; the other two files are
the first 100 and 120 s).

**The upstream game-patch plans are not in use.** Checked: a plan is applied only when the emulator is started
with the option that names a plan file (`main.cpp:235-245`, `runtimeLinker.cpp:2070`); none of the four
launchers on the box passes that option, and the environment file's extra-arguments word is empty.

## G. The console's form: what it must cover, what it costs, where the box's memory goes (2026-12-01)

The top session's decision of 11:50: the title-free candidate is built on the console's form (a view is backed for
the GPU from its map call), and its memory cost is a host problem to attack for every title.

### G1. Which views the GPU reaches: bits 0x40 and 0x80 of the protection

The build knows two GPU bits of the protection argument, 0x10 read and 0x20 write (`memory.cpp:73-74`; the
unit's own comment marks 0x20 as TODO(verify)). No source for 0x40 and 0x80 is in the tree or the repository:
**TODO(verify)**, nothing is claimed about their names. What the titles do with them is **checked** from the
census's lines (each address the command stream references for the GPU, joined to the view it lies in):

- Second title, first 100 s: 833 distinct addresses referenced by graphics buffers lie in a heap mapped 0xc2
  (CPU write, 0x40, 0x80; neither 0x10 nor 0x20), and one in another 0xc2 heap. The record of 10-17 (F96) is a
  GPU fault inside that same heap, and F472 a GPU pointer into the other.
- Third title, first 120 s: 3,258 distinct addresses referenced by compute buffers lie in a view mapped 0xc3.
- No view of any of the three titles has a GPU reference and none of the four bits.

So a view with 0x40 or 0x80 and without 0x10 or 0x20 IS reached by the GPU. "GPU-accessible" for the console's
form is any of the four bits, not bit 0x20 alone. Every write target and label the stream names lies in a view
with bit 0x20 (first title: 215 targets and 105 of 107 labels in its two GPU heaps; second: 58 of 88 targets in
its two write-combined render heaps, 18 in the pool; third: all 4 targets and 516 of 518 labels in its two
unnamed views), with these exceptions to look at: one label of the first title in its CPU heap, one target of
the second title in a pool map that is GPU-read-only by its protection, 11 targets outside any direct view.

### G2. What backing at the map would pin

| Title | GPU-writable (0x20) mapped | Any GPU bit mapped | Pinned today (highest) |
|---|---|---|---|
| first | 12,406 MiB | 12,406 MiB | 8.5 GiB; 12.68 GiB with every 0x20 view at its map (run of 11:36) |
| second (first 100 s) | 8,092 MiB (7,534 named; 558 pool and unnamed) | about 13,700 MiB (9,034 named, 4,082 pool read-only, the rest above) | 11.6 to 12.3 GiB; 12.48 GiB so far in the run without lists |
| third (first 120 s) | 4,110 MiB | 10,220 MiB (every direct view has 0x40 and 0x80) | 10.3 GiB |

The second title maps more memory with a GPU bit than the box can pin (13 GiB limit, 14.84 GiB of RAM), so
"every GPU-accessible view backed at its map" cannot be met on this box for it, whatever else is given back. What
can be met for every title is: **every GPU-WRITABLE view backed at its map** (a GPU-first write is never lost and
never faults), and for views the GPU may only read, backing by data as today.

The first title, per view, is in section F (the at-map import adds 4,228 MiB, of which 1,962 MiB is its CPU
heap, which it maps GPU-writable). The class table that gives "holds data" per view exists for the first title
only; for the second, F394 measured that 3.7 GiB of 11.4 GiB pinned was still all zero after nine minutes.

### G3. The box's memory under that form (checked on the box, 11:51, during the second title's run without lists)

- RAM the kernel has: 14.84 GiB (16 GiB less the 512 MiB carve-out and the firmware's share). GTT limit 13.0 GiB.
  Swap is zram (7.4 GiB of nominal size): it is RAM, and pinned memory cannot go there.
- Before a run: 13.3 to 13.4 GiB available, so the desktop and the system hold about 1.5 GiB.
- First title, every 0x20 view at its map: shmem (the pinned direct memory) 12.48 GiB, GTT 12.68 GiB, lowest
  available 0.21 GiB. That leaves 2.36 GiB for the kernel (slab 0.5 GiB, page tables 0.1 GiB at the time of
  the read), the emulator's own memory, the desktop's remainder and the page cache of the game's files.
- Second title without lists: shmem 12.22 GiB, GTT 12.48 GiB, lowest available 0.69 GiB, in its first minutes.
- `KYTY_GUEST_MEMORY_MB=13824` is the size of direct memory the guest is offered. It is one value for every
  title; F394 found the second title does not start at 12,288. It is not a give-back.

Universal ways to give memory back, each with its size and record:

| Way | Size | Record, and what it risks |
|---|---|---|
| The lean shortcut stops the desktop shell | about 0.16 GiB and its GPU buffers | In use (2026-11-15) |
| A view that is GPU-read-only by its map call is never pinned whole: by data, as today | the first title: 0; second: about 5.6 GiB not pinned at the map; third: 6.1 GiB | Today's behaviour for unlisted heaps. Its fault class: the GPU reads a chunk the CPU never wrote (F96). See G4 for the cover |
| Untouched chunks of a GPU-WRITABLE view given back under pressure | up to 4.2 GiB (first), 3.7 GiB (second, F394) | Not safe: see G4 |
| A trap on the GPU's first write to an unbacked page, served by backing it and replaying the store | all of the above | Experiment 0443 route 4d: on this chip the served fault returns to the shader as an error unless a trap handler replays the store; the handler is untried, and it needs the pinned test module |

### G4. Is "pin what is mapped" required, or only "a GPU access never faults"? The argument, once

A title that maps more than it touches loses nothing on a console. What must hold here is weaker than pinning
everything: (1) no GPU access faults; (2) what the GPU wrote is there when anything reads it; (3) memory nobody
wrote reads as it would on the console (whether fresh direct memory is zero there: TODO(verify)).

- **Reads.** For a chunk no one has written, one shared run of zero pages mapped READ-ONLY for the GPU meets
  (1) and (3) and costs one chunk for the whole title. It is right exactly for views the GPU may not write by
  their map call: a write there is the title's error on a console too. When the CPU writes the chunk, the import
  by data replaces the shared run before the next submission, as the import by data does today.
- **Writes.** For a view the GPU may write, a shared run is wrong: a GPU-first write lands in memory shared with
  every other untouched chunk, so it is lost or shows up elsewhere, breaking (2). It cannot be repaired after
  the fact: the host does not see GPU writes (no dirty bit of the GPU's page table reaches it, and a scan of the
  shared run at job end cannot say which chunk a changed page was meant for). And giving back an untouched
  chunk of a GPU-writable view under pressure has the same hole from the other side: "untouched" can only mean
  "the CPU did not write it and the stream did not name it", and a compute job's store through a pointer in its
  data is named by neither (Q45's open class; F443, F468). The only form that keeps (2) without pinning is the
  trap on the first GPU write, which is the last row of G3's table.
- **What was tried.** `BC5_GUARD_PRT_BG` (experiment 0412, sections 53 and 54) mapped one sparse span over the
  whole guest range so that a miss of the import policy could not fault: a read there gives zeros and a WRITE
  there is dropped, both without any sign. Its one run, together with the import-at-map rule and under heavy
  memory pressure, ended in a GPU hang and a reboot whose cause was not decided; the record's verdict is that the
  two "stay off and are not to be run together again until R2 has a test of its own away from the wall". It
  must stay unset because it turns the write case into silent loss; the read-only shared run above is the part
  of it that is right, restricted to views the GPU may not write and to a read-only mapping.

So the form to build: GPU-writable views backed at their map, for every title, no name; everything else by data.
The cover for GPU reads of unwritten chunks (the read-only shared run) is a separate, universal change with a
test of its own; it is not in this kit.

## H. The flip deferral on today's tree (runs of 2026-12-01, as the top session reported them)

All with the clean settings file, no name list, every GPU-writable view at its map.

| Title | Flips not deferred | Flips deferred |
|---|---|---|
| second | clean: 33.12 (lean) and 33.82 (normal) frames a second, longest frame 1,048 and 850 ms | clean: 36.16 and 37.49 frames a second, longest frame 750 and 284 ms; whether its menu text is whole needs eyes |
| third | ends at 3 s on both builds: the presenter refuses a compressed display surface (exit 65) | clean: 25.81 frames a second |

So experiment 0171's verdict ("the deferred flip still gives this title no frame") does not hold on today's tree:
the second title presents with deferred flips, and faster. What is left of the old objection is experiment 0081's
(letters missing in menu strings), which no count of ours shows. The only start that fails is the third title
with flips not deferred, and the candidate's change (the frame finished before a compressed surface is judged at
its flip, `kit/mkdf448.py`) is aimed at exactly that; its first run decides. If it fails, one behaviour for every
title can still be had as a default row with the deferral on, provided the second title's menu text is right
with it: an interim, since neither path yet orders the flip behind the buffers submitted before it without a
drain or a time bound.

## I. The third title's 3 s end with flips not deferred: what is known, and the one line that decides it (2026-12-01)

**Result of the order change (`kit/mkdf448.py`), reported by the top session:** the candidate that held it ended at
3 s exactly as before, on both builds, and the change's counted line never printed. The hypothesis (the surface
is judged before the frame's jobs are submitted) is not confirmed. The change is out of the build.

**What that result rules out, checked against the code.** There is one caller of `dc439_flip` (the flip entry of
the unit) and one place where a display surface is registered (`videoOut.cpp`, the buffer registration, which
registers every buffer of a compressed attribute). The counted line stood at the function's block test. Since it
never printed, every flip of those 3 s left the function BEFORE that test, which leaves three ways out:

1. by its first line: the mode is not 2, or nothing is registered yet (the mode line was printed as 2);
2. no registered surface has the flipped INDEX;
3. the keys said "plain" (all 0xFF, or all zero with an all-zero surface), and the surface was marked plain.

After way 3 the presenter must find the surface plain, unless the mark changed between the flip call and the
presenter's read. It can: the presenter reads a queued flip later, on its own thread, and takes the mark of
"the surface with this data address that was flipped LAST" (several indices share one buffer for this title);
every new call of `dc439_flip` first sets its index's mark to "not plain" and gives it the newest sequence
number, and only then judges. So a flip of another index of the same buffer, begun before the presenter has
read the earlier one, makes the earlier read see "not plain". With deferred flips the title waits for the
earlier flip to be copied before it goes on; with flips not deferred nothing ties the two. **This is a reading,
not a finding**: no line of a run shows it.

**The one line that decides it** (normal build, for the build after the title-free one): where the presenter is
about to read a compressed surface that is not marked plain (`videoOut.cpp`, at the test before `PrepareFrame`),
print once per case: the flipped index, the surface's data address, and for that data address what the unit
knows: whether any surface is registered with it, the index and sequence number of the one flipped last, its
mark, and how `dc439_flip` last left for it (never called; judged plain by its keys; no colour block; decompress
passed; decompress failed; judging now). That one line names which of the three ways, and whether the mark was
taken away by a later flip.

If it is the later flip: the mark must belong to the FLIP (the request the presenter reads), not to the surface's
latest state: the flip carries "plain or not" as it was judged for it. That is also the console's order: a flip
shows the buffer as it stood when the flip was asked for.

## J. The test build for section I, and what leaves if it holds (kit/mkfm448.py, kit/fmchain448.sh; not run)

One private build on the title-free tree: the presenter's line (normal build) and the switch `BC5_0448_FLIP_MARK`
(off unless "1"): the mark "plain or not" is kept under the flip request's id when the request is made, on the
thread that has just judged the surface for that flip, and the presenter uses that mark for that request. Steps:
the third title with flips not deferred and the switch off (expected to end at 3 s, with the line naming the
way), then with the switch on; then the second and first titles with flips not deferred and the switch on.

Checked on the laptop: the new pieces compiled alone with stand-in surroundings: two indices sharing one buffer,
the first flipped and judged plain, the second's flip begun before the presenter read the first: with the switch
off the first is read compressed (the failure as read in section I), with the switch on it is read plain; a
request with no kept mark falls back to the old rule. The chain end to end in a stand-in, with a step that ends
by itself at 3 s not stopping the chain.

If the three titles run with flips not deferred and the switch on, these can leave, each as its own change with
its own proof run:

- the interim default row `BC5_DIRECT_FLIP_DEFER` and the word itself;
- the deferred branch of the flip entry in the unit (the post of the flip behind the frame's jobs, its thread
  that clears the label when the flip is copied, the counter of pending deferred flips): about 45 lines at the
  flip entry;
- the two waits on a pending deferred flip in the soft CP's label waits, each with its 100 ms give-up (a time
  bound that then guards nothing);
- the switch `BC5_0448_FLIP_MARK` itself: the mark per request becomes the only rule, and the surface's "latest
  state" lookup by data address goes.

What stays open even then: neither path orders the flip behind the buffers submitted before it by construction;
the path that is not deferred does it by waiting for everything (a drain). That is the flip as an entry of the
queue, in `HOLD-QUEUE-DESIGN.md`.

## K. The maintainer's test of the title-free build (2026-12-01, about 14:00 to 14:40; his findings as the top session relayed them)

1. **The second title with deferred flips: the picture shakes all the time; with the deferral off it is steady.**
   His launcher had always unset the word for this title, so the interim default row changed what he sees. The
   interim is not acceptable as it stands; the flip-mark test (`kit/fmchain448.sh`) is first.
2. **The third title, lean, went straight into the game without its opening videos.** Cause unknown. What of this
   day's changes can reach that, from the code and the launchers (no run shows which):
   - the settings file no longer names a library pack. Before, EVERY title was started with the first title's
     library folder as a pack whenever that folder existed (it is under the first title's image mountpoint, so
     only while or after that image was mounted). A title's video playback goes through system libraries; a run
     that had that pack could have taken them from it. Now each title gets BC5's own modules and its own folder.
   - the one script sets a save root only when an older root holds a folder for the game; for the third title
     that is not expected (to check: whether that older root has a folder named by its id).
   - the deferral is NOT a change for this title (the settings file set it before, the build's row sets it now).
   - his former TEST shortcut for this title is another path altogether: a private build with its own launcher,
     which also gives the title its own parameter file for the system version. If "with videos" is his memory
     of that shortcut, the comparison is with that build, not with this morning's shared one.
   The normal build's play log of one start names the modules loaded and any failure of the video library: that
   one log decides between these.
3. **The third title, lean: holding the pad's touchpad button froze the whole box** (no kernel line; the hardware
   watchdog rebooted it). What a touchpad click reaches, read in the code: the pad state only (`window.cpp` 88,
   102: the pad's touchpad button and its Create button set the same pad bit; touch points are not forwarded,
   758-760; `controller.cpp` 223); no menu, capture, restart or host shortcut is bound to it. But the journal's
   last lines were libinput's: the desktop sees the pad's touchpad as a pointing device, so a click on it is ALSO
   a mouse button for the compositor and for the emulator's window (`window.cpp` 643-648 forwards mouse buttons
   to the emulator's menu layer). Two candidates therefore: the title's own reaction to the button (a scene
   switch on his save), and the host's handling of the same press as a pointer click. `kit/freeze/fr448.sh`
   reproduces the first (a scripted hold as pad state, on the normal build, with a copy of his save and every
   line synced and streamed); if it does not freeze, the second is the suspect and needs the real pad.

**The journal's last lines of the frozen boot** (relayed by the top session, 14:42): from the compositor, at
14:12:37 (three), :38 and :42, each "Touchpad: kernel bug: Touch jump detected and discarded" for the pad's
touchpad device, then libinput's notice that its log limit of five messages was reached, which is the journal's
last line. No line between the lean start (14:11:46) and 14:12:37 but an ssh logout. Read with care:

- It shows touch CONTACT with jumping coordinates on the pad's touchpad for at least 5 s, seen by the desktop as
  a pointing device: candidate B's path is real (the compositor was moving a pointer from that device while the
  title ran).
- It does not show a click and does not exclude one: libinput writes such lines for faults of a device, not for
  button presses, so "no pointer-button line" is not evidence either way.
- The time of the freeze is not fixed by it: after the fifth message libinput stays silent by its own limit, so
  the journal would end at :42 whether the box froze then or some seconds later (the next boot at 14:13:27 and
  the 30 s watchdog put it within seconds of :42).

The kit is unchanged by this: its run tests candidate A (the pad's button as pad state). For B the things to
look at are what the compositor does with that device (it is a touchpad to it: pointer motion, tap-to-click,
click on press) and what the emulator's window does with the resulting mouse events while a title runs
(`window.cpp` 643-735: mouse buttons, wheel, motion and finger events are forwarded to the emulator's menu
layer). A way to take B out without a build, for one play: the pad's touchpad device disabled for the desktop
(an input rule of the compositor or of libinput for that one device). That is a host setting of his, not in
this kit.
