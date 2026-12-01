# Bake 0448c and the title-free launchers: the rows for HANDOFF, README and the state bullet (exp 0448, 2026-12-01)

Swapped by the top session on 2026-12-01 at 13:24:33; the launchers installed at 13:25:01, on the maintainer's
order of that morning (no title may need a word of its own). Nothing here is in `docs/HANDOFF.md`, `README.md` or
`CLAUDE.md` yet: these are the rows to take. Every figure of the chain, the swap and the install is **as reported
by the top session** (its messages of 13:12 and 13:27), not read from the box by this session. The acceptance
through the new launcher (step 6) and the bounded real starts were still running when this was written: their
result is to be added. Memory figures are converted from the chain's MiB (1 GiB = 1,024 MiB).

## The state paragraph (HANDOFF's header; the same facts for the state bullet of `CLAUDE.md`)

**State on 2026-12-01.** Shared builds since 13:24: bake 0448c, the build without a title-specific word. Two files
of the tree changed against bake 0448b: the unit lost the readers of `BC5_DIRECT_LAZY_NAMES` and
`BC5_DIRECT_EAGER_NAMES` and the two built-in uses of a heap name (unit `882f1d04`), and the soft defaults carry
`BC5_DIRECT_EAGER_GPU_WRITE=1` (every view a title maps GPU-writable is imported whole at its map) and
`BC5_DIRECT_FLIP_DEFER=1` (flips deferred for every title: an interim) beside `BC5_0439_PASS_CONTEXT_CONTROL=1`
(`switch_defaults.hpp` `18d34b7d`); tree diff `13f18d6e`, normal `87977b71`, lean `786f4a31`, archive `d0692b14`;
the backend export is unchanged (direct.cpp `c666fb63`). The previous set (bake 0448b: tree diff `56a5a2d3`,
normal `6a4ac841`, lean `1efa9e34`, archive `2a8ceebc`) is kept as `*.before-0448c`; undo
`bash ~/bc5-work/exp0448/bake0448c/undo0448c.sh`. Launchers since 13:25: `play-any.sh` `92f3763d` (no title id;
one script for a folder, a package or an image), the new `play-title.sh` `f0f70957`, and `bc5-run.env` `64263beb`
without its lines of the two heap-name lists, the library pack and the flip deferral; the old two are kept as
`*.before-titlefree`, the two per-title scripts are untouched and no longer called; undo
`bash ~/bc5-work/exp0448/tf448b/titlefree448.sh undo`. The three titles start from the two shortcuts with one
settings file and no word. **The first title is at the memory wall on this build**: 12.68 GiB pinned of the
13.0 GiB limit and 0.17 GiB of RAM available in its lean run (8.5 GiB pinned with its former name lists).

## The finding (next free number)

| F<next> | **No title needs a word of its own since bake 0448c: the heap-name lists are gone from the launchers, the settings file and the build, replaced by one rule from the map call; the price is the first title's memory.** What was title-specific on 2026-12-01 morning (inventory with file and line: experiment 0448, `kit/TITLE-FREE-INVENTORY.md`): the settings file gave every title the first title's lazy and eager heap names, its library folder as a pack and the flip deferral; the second title's launcher added about twenty heap names, unset the deferral and the pack, forced fullscreen and chose a save root; the menu launcher chose a script by the second title's id and special-cased the first title's image name; the build held one heap name twice. No argument of an allocation or a map call separates memory the GPU writes first from memory merely mapped for it in all three titles: the allocation's memory type is 12 for everything in two titles and for both an eager and the lazy heap in the first; the protection's CPU-read bit separates the first title's general heap but the third title's GPU-written views carry it too; the map path separates nothing in two titles (census of the titles' own kernel calls). The build therefore does what the console's interface says: a view mapped GPU-writable is backed for the GPU from its map call (`BC5_DIRECT_EAGER_GPU_WRITE=1`), everything else is imported by data. Flips are deferred for every title as a default row, an interim: with flips not deferred the third title ends at 3 s (the presenter refuses a compressed display surface; an order change tried for it did not help, a second reading is built as a test and not run), and with them deferred all three ran. The candidate's chain, every title with one settings file and no word, one run each (lean frames a second; highest pinned GPU memory; lowest available memory): third 23.20 (25.6 to 25.8 in the morning's runs), 10.27 GiB, 3.15 GiB; first 56.81 (58.2 to 58.6 before), 12.68 GiB, 0.17 GiB; second 35.42 (33.1 with flips not deferred), 12.56 GiB, 0.70 GiB; each normal run presenting to its end; the second title's 60 s after its load without a second lacking a frame; no fault record, no GPU kernel line, no out-of-memory line; lean and normal lost exactly the two list words (normal also the two diagnostics inside the removed reader). The first title's 4.2 GiB over its lists is four views it maps GPU-writable and does not fill (1,962 MiB its general heap, 1,486 and 592 MiB of two resource heaps, 188 MiB of two video heaps); the fast give-backs on the host sum to under 0.6 GiB (`kit/UNIFIED-MEMORY.md`, section 11). At the 13 GiB limit an import fails, is journalled and never retried, and a GPU access there ends the run with a fault record. Not shown: the second title's menu text with deferred flips (experiment 0081's old objection; experiment 0171's "no frame" does not hold on this tree), which needs eyes; any play longer than the chain's routes. | experiment 0448 (`kit/TITLE-FREE-INVENTORY.md`, `kit/UNIFIED-MEMORY.md`, `kit/mktf448.py`, `kit/tfchain448.sh`, `kit/bake0448c/`, `kit/titlefree/`) | High for "no title-specific word" (a check the chain runs over the build's files, the settings file and the launchers, with the heap names read from the old files) and for the clean runs; medium for the first title at the wall being playable; the flip deferral is an interim by its own statement |

Pointers to add at older rows: F934 ("one emulator for every title"), F924 (the cost of the value 1 on the first
title), F353 and F394 (the second title's eager list and its lazy four), ADR 0015's "Words kept until the build
has them" (the three words are gone), bake 0448b's row (its value "unnamed" is still readable and no longer the
default), D-rows that name `play-pkg.sh` as the second title's launcher, and the Q45 row (the rule from use stays
open; the name lists it was to replace are gone).

## What stays open after it

- The first title's memory: pinned 12.68 GiB with 0.17 GiB available. By the maintainer's rule the cost of a
  faithful change is explained and attacked on the host: the direct display, one export per allocation, the GPU
  write trap (`kit/UNIFIED-MEMORY.md`).
- The flip: an interim default. The test build for the reading of section I (`kit/mkfm448.py`,
  `kit/fmchain448.sh`) decides whether flips not deferred can serve every title, after which the row, the word
  and the deferred path can leave.
- Step (b) of the unified model, as a test (`kit/mkany448.py`, `kit/anchain448.sh`).
- The second title's heap that experiment 0421 imported whole is imported by data now; no load gap came back in
  the chain's route (the 60 s after the load: 33.0 frames a second, the slowest second 9 frames, none without a
  frame); a longer play may still show them, and the answer then is import granularity, not the name.
- The second title's save memory stays in the root an older launcher chose; the one script uses that root when it
  holds a folder for the game being started. For the maintainer to decide whether it moves.
- `BC5_GUARD_BYDATA_NAMES` and `BC5_GUARD_CAP_NAMES` still take a list from the person debugging (normal build);
  no default of either names a title's heap.

## README

- "What works": all three tested titles start from the two shortcuts with one settings file and nothing
  title-specific in the launchers, the settings or the build.
- "Known issues": the first title pins nearly all the memory the box can give the GPU (12.7 of 13.0 GiB) and
  leaves about 0.2 GiB of RAM; long sessions may end at that wall. Flips are deferred for every title as an
  interim.
- "Build and run": the checksums and date of the state paragraph; the one launcher script.

## The shortcuts, one-run switches and undo

- *BC5 emulator* and *BC5 emulator (lean)*: unchanged files; they call the new `play-any.sh`.
- For one run without a default (the environment wins): `BC5_DIRECT_FLIP_DEFER=0` (flips not deferred: the third
  title then ends at 3 s), `BC5_DIRECT_EAGER_GPU_WRITE=unnamed` (bake 0448b's rule: the first and second titles
  then fault, their GPU heaps are named), `BC5_0439_PASS_CONTEXT_CONTROL=0`.
- Undo, newest first: `bash ~/bc5-work/exp0448/tf448b/titlefree448.sh undo` (the launchers and the settings
  file), then `bash ~/bc5-work/exp0448/bake0448c/undo0448c.sh` (the build). The launchers' undo before the
  build's: the old settings file carries the flip deferral that the old build needs for the third title.
