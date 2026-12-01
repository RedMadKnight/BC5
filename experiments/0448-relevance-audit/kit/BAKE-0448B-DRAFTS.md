# Bake 0448b: the rows for HANDOFF and README, with the swap's values (exp 0448, 2026-12-01)

The bake was swapped by the top session on 2026-12-01 at 11:06:36 box time, on the maintainer's word. Nothing here
is in `docs/HANDOFF.md` or `README.md` yet: these are the rows to take. Every figure of the chain and the swap
below is **as reported by the top session** (its message of 11:08), not read from the box by this session. The
finding's number is left open: F935 is the last one this session knows of.

## HANDOFF, the state paragraph (to replace the current one's first sentences)

**State on 2026-12-01.** Shared builds since 2026-12-01 11:06: bake 0448b, the third title on the shared build.
Two files of the tree changed: the reader of `BC5_DIRECT_EAGER_GPU_WRITE` knows a third value, `unnamed` (a
GPU-writable view of direct memory that the title gave no name and that holds at least one whole import chunk is
imported whole at its map; unit `787ab0d3`), and the soft defaults carry that value and
`BC5_0439_PASS_CONTEXT_CONTROL=1` for every title (`switch_defaults.hpp` `5e725a22`); tree diff `56a5a2d3`, normal
`6a4ac841`, lean `1efa9e34`, archive `2a8ceebc`; the backend export is unchanged (direct.cpp `c666fb63`). The
previous set (bake 0448a: tree diff `424e40ba`, normal `ff0546ca`, lean `761f783a`, archive `2d7c152a`) is kept
beside it as `*.before-0448b` and under `~/bc5-work/bake0448b/orig`; undo
`bash ~/bc5-work/exp0448/bake0448b2/uc/undo0448b.sh`. All three titles start from the two plain shortcuts with no
launcher word of ours; the second title's launcher still passes its two lists of heap names (open, below). The
maintainer tests the bake himself; his verdict on the third title's picture is not in yet.

## HANDOFF, the finding (next free number)

| F<next> | **The third title runs on the shared builds since bake 0448b: of the eighteen words its test launcher passed, only two had a reader in the shared tree and were off, and one rule from the map call replaces the one that mattered.** Ten of the words have no code in the shared tree, five were defaults already and one is on by its own rule (read of the live tree, 2026-12-01). The start fault of every plain start (a GPU write into the unnamed 3.4 GB view the title maps GPU-writable, never imported because the CPU never wrote it) is removed by importing at its map a GPU-writable view the title gave no name and that holds at least one whole import chunk (2 MiB, the import's own unit, read from the constant): `BC5_DIRECT_EAGER_GPU_WRITE=unnamed`, a soft default for every title. A smaller view, or one that holds no whole chunk, stays with the by-data import. It imports a subset of what the word's value 1 imports: nothing for the first title (it names every GPU-writable view; value 1 cost it about 5 GiB, F924), none of the second title's thousands of unnamed 16 KiB pieces (value 1 puts that title at the 13 GiB limit), and the 4.0 GiB the third title needs. It is exact for these three titles and a guess for a fourth: a title that names a view only the GPU writes faults at its start as the third did, and a title that names nothing pins every large view it maps GPU-writable. The rule derived from what the GPU does stays open (Q45): experiment 0439's five live starts of 2026-11-26 each ended in a GPU write fault, and experiment 0443's served fault returns to the shader as an error on this chip unless a trap handler replays the store (untried). `BC5_0439_PASS_CONTEXT_CONTROL=1` (F926) became a default in the same bake. The candidate's chain before the swap, every title with no word at all, one run each (lean frames a second; highest pinned GPU memory and lowest available memory of the lean run): the third title 25.77, 10.30 GiB, 3.02 GiB, the normal run presenting to its end; the first title 58.27, 8.46 GiB, against 57.97 and 8.53 GiB for its plain run on the same binary with both rows off (normal runs 8.52 GiB each); the second title 30.20, 12.28 GiB, 0.77 GiB. No fault record, no GPU kernel line, no out-of-memory line; the backend's tests passed. The second title's plain runs on this binary were not made (the chain was stopped for the swap): its figure stands beside 11.62, 12.19 and 12.26 GiB of single lean runs of that day on the earlier builds, among them 12.26 GiB plain against 12.19 GiB with both rows on one binary of the first candidate, so no cost of the rule is shown and none is excluded below that spread of about 0.6 GiB. Nobody has yet looked at the picture of the first and second titles with the title's own CONTEXT_CONTROL passed. | experiment 0448 (`kit/THIRD-TITLE-SHARED.md`, `kit/bake0448b/uc`, `kit/t3chain448.sh`), experiment 0439 (`bake/NEXT-BAKE-SCOPE.md`) | High for the start and the clean runs; medium for "no memory cost on the second title" (no plain run on the baked binary); the rule itself is a heuristic by its own statement |

Pointers to add at older rows: F920 and F924 (the third title off the shared builds; value 1's cost) get "see
F<next>"; F934's "not in it" sentence gets the same; Q45 keeps its question and loses "the third title starts on a
shared build" from its done-condition, with the two directions named (what a program declares it writes; a trap
handler that replays a faulting store). `CLAUDE.md`'s current-state bullet names the third title as running only
on a private build: that sentence is the maintainer's or the top session's to change, not this branch's.

## HANDOFF, what stays open after it

- The maintainer's own test of the bake: the third title's picture at object borders, and the picture of the
  first and second titles now that the title's own CONTEXT_CONTROL passes for every title.
- The second title's plain runs on the baked binary (`t2-p`, `t2-p2` of the chain), for a like-with-like memory
  line; a box run, so after his word.
- The second title's launcher still passes two lists of heap names and unsets the flip deferral. The unnamed-view
  rule does not end the lists: they end with the derived rule or with a measured way to import those ten named
  GPU-writable views without the value 1's cost. The flip deferral waits for the flip label's event order
  (experiment 0448's census, built, not yet read).
- The fault record does not yet say that a faulting view was mapped GPU-writable and not imported at its map; a
  small build of its own.
- The swap kit's check for a running emulator missed a runner's pinned copy (named with its checksum) and a
  runner's active unit; the top session stopped the unit by hand before the swap. The generator
  (`kit/mkbake0448b.py`) is corrected for the next kit; the kit under `kit/bake0448b/` is kept as it was used.

## README

- "What works": the third title starts and runs from the plain shortcuts on the shared builds (Performance mode,
  about 26 frames a second on the lean build in the measured scene).
- "Known issues": the rule that imports GPU-written memory at its map is exact for the three tested titles; a
  title that names GPU-only memory may fault at its start (the fault record names the view), and
  `BC5_DIRECT_EAGER_GPU_WRITE=1` for that run imports every GPU-writable view at the cost of memory.
- Build and run: the shared builds' checksums and the date, as in the state paragraph above.

## After the swap: what each shortcut does, and the undo

- *BC5 emulator* and *BC5 emulator (lean)*: unchanged files. They start the shared binaries, which now carry the
  two defaults. The third title, chosen from the games menu or started from its installed directory, goes through
  the launcher's path for any title that is not the second, with no word.
- The first and second titles: as before. The rule takes none of the first title's memory and leaves the second
  title's small unnamed pieces alone.
- The third title's test shortcut: not touched and not needed to start the title any more. It still runs
  experiment 0439's private build with that kit's own words (the ten-ring layout among them), which the shared
  build does not have.
- For one run without a default: `BC5_DIRECT_EAGER_GPU_WRITE=0` or `BC5_0439_PASS_CONTEXT_CONTROL=0` in the
  environment (a soft row: the environment wins). Without the first the third title faults at its start.
- Undo of the whole bake: `bash ~/bc5-work/exp0448/bake0448b2/uc/undo0448b.sh` (`--dry` first shows what it would
  copy). It puts the two tree files and the three binaries back and reads the old values back.

## How a fourth title that the rule does not fit shows itself

It ends within seconds of its start with a fault record whose lines read: a GPU fault that was a WRITE; "under a
BY-DATA view, chunk never written by the CPU"; the view's name and size; "its 2 MiB chunk is NOT imported". If the
view there has a NAME, the title named memory that only the GPU writes: the rule's first limit. If it has no name
and is small, the title writes from the GPU into an unnamed view that holds no whole chunk: the rule's chunk
limit. A run with `BC5_DIRECT_EAGER_GPU_WRITE=1` then tells at once whether the import is the whole story (it
imports every GPU-writable view; watch memory). The other limit shows without a fault: pinned GPU memory far above
what the title uses, on a title that names none of its memory.
