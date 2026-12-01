# The third title on the shared build: what its launcher words are worth there (exp 0448, 2026-12-01)

Order of the day: the third title is to run from the shared build. Its test launcher passes eighteen words. This
note says what each does in the shared tree. **Checked** means read in the live shared tree on the box (unit
`bc5LleAgc.cpp` `49237a33`, `switch_defaults.hpp` `716a58d0`) and the backend export, a search for every word with
each hit read; lines are of that unit. Nothing was built or run for it.

## The eighteen words are two

| Group | Words | In the shared tree | To do |
|---|---|---|---|
| A | `BC5_0443_PIN`, `BC5_0439_XQ_GFX`, `BC5_0439_XQ_ACB`, `BC5_0439_XQ_RING`, `BC5_0439_RR_RECORD`, `BC5_0439_EOP_FLIP`, `BC5_0439_VA_DEFER`, `BC5_0439_LABEL_UC`, `BC5_0439_REL_MEM`, `BC5_0439_PIECE_WAITS` | no reader anywhere (**checked**: 0 hits each in the tree and the export) | nothing: set or unset they do nothing there |
| B | `BC5_DIRECT_IB_CHAIN`, `BC5_DIRECT_IB_CHAIN_FLAT`, `BC5_DIRECT_AGC_EOP_IDENT`, `BC5_DIRECT_FLAT_APERTURE`, `BC5_DIRECT_DCC_PRESENT` | soft default rows for every title (`switch_defaults.hpp` 147-150, 157) | nothing |
| C | `BC5_DIRECT_FLAT_APERTURE_PIECES` | on whenever the flat aperture is on, unless set to 0 (14823-14829) | nothing |
| D | `BC5_DIRECT_EAGER_GPU_WRITE` | read (2384-2402), on only when exactly 1, no default row (the comment there that names one is stale): OFF | **the start fault** |
| E | `BC5_0439_PASS_CONTEXT_CONTROL` | read in the backend (`direct.cpp` 1302-1307), off unless set, no default row | the picture (blocks at object borders, F926) |

Every word that has a reader is read with the plain environment call, so the lean build reads it too. The words of
group A belong to exp 0439's private kit: the layout with ten pinned compute rings and its record, the
cross-queue arms, and two refuted words that the launcher sets to off. Setting those two to off turns nothing off
in the shared build, so no other title loses anything by it. The film-noise fix of that kit has its own form in
the shared tree since stage 1 (F934); **unverified** that the two are the same code.

The same table, with the same verdicts, was written on 2026-11-27 by experiment 0439
(`experiments/0439-third-title/bake/NEXT-BAKE-SCOPE.md`), with a kit for the bake that removes the last per-title
table; HANDOFF's state of 2026-11-28 lists that bake as in preparation. **Unverified** whether its on/off check
was ever run.

## The start fault and the closed measurement

Without group D the title faults seconds after its start: the GPU writes into direct memory that was never
imported. The fault address of 2026-11-30 21:03 lies in the 3.4 GB view at 0x5000000000 that the code's own
comment names (the same fault on 2026-11-27, and F920).

As a default for every title the word is a closed measurement: on the first title it cost 5.6 GiB more pinned
memory and long frames (F924), stage 1 left it out for that reason (F934), and the open question (Q45) asks for a
rule that imports a view only the GPU writes without pinning what nothing uses. By the rule of 2026-11-30 it may
be made a default only with a named change that removes that cost.

## What the titles map (counts from the declarations census's map lines already on the box)

Successful named map calls of direct memory, by the protection the title passed and whether it gave a name. The
first title's is a whole run, the second title's the first 100 s, the third title's about the first 120 s.

| Title | GPU-writable, named | GPU-writable, unnamed | Not GPU-writable |
|---|---|---|---|
| first | 8 maps, 12,406 MiB | none | none |
| second | 10 maps, 7,312 MiB | 8,261 maps, 129 MiB | 41 maps, 1,500 MiB |
| third | none | 2 maps, 4,030 MiB (CPU read-write as well) | 29,877 maps, 6,188 MiB |

- **Checked:** the first title's cost has a plain source: it maps 12.4 GiB GPU-writable and about 9 GiB of it
  holds data; the eager import pins the rest too. On a console all of it is backed from the allocation on, so
  the eager import is the console's behaviour and the cost is this machine's memory.
- **Checked, a rule refuted by the read:** "import at the map what the GPU may write and the CPU may not" does
  not separate the titles: the third title's faulting view is CPU read-write like the first title's heaps.
- **Unverified, a rule that fits the counts:** import at its map a GPU-writable view the title gave no name. It
  would cost the first title nothing, the second at most 129 MiB (in 8,261 small maps: the number of buffer
  objects needs a look), and give the third title the 4,030 MiB the word imports for it today. It is one
  condition in the function that already takes the name (2400-2402), with no title id and no name list. It is a
  heuristic: it works because of how these three titles name their memory, and says nothing about a fourth.
- The rule derived from what the GPU does, importing a chunk when the stream names it as a write target, is the
  register's stage 2 and the larger work.

## Group E

Passing the title's own CONTEXT_CONTROL is the console's behaviour. On record: the second title, a whole
gameplay run, clean with it (67,917 packets sent on with the title's value, none rewritten); the third title's
smokes run with it; the one played run that froze the machine had memory reclaim as its suspect and was not tied
to the word. The register asks for one check run per title before it enters a shared build (Q47).

## The rule from what the GPU does has a closed history (read 2026-12-01)

**Checked** (`experiments/0439-third-title/README.md` 4901-5060, `promotion-design.md`, `k439/mkdt439.py`):

- In the shared tree today: every packet's own memory operands are imported before the submit (k1f412, on); a
  buffer descriptor written inline into a stage's user data is imported (ud434, on, no switch); the full walk of
  user data and one level of tables behind it exists as a diagnostic word of the normal build (dt412) and was
  rejected in that form on the second title (about 5 flips a second in log mode; F841, Q28).
- Experiment 0439's kit put one more table level, image descriptors, a detector of chunks the GPU wrote first and
  a promotion of a whole view on top of it. Its patcher applies to the shared unit as it is (tried on a copy;
  every word off by default).
- Five starts of the third title with the eager word off were made with it on 2026-11-26. Each ended in a GPU
  write fault: the start-up compute buffer's targets are images, not named one table deep; with images named, the
  next write hit a chunk under the read-only cover; with promotion live, a write came 2.7 s in, before the
  detector had seen anything, and the ring reset failed. The analysis after refuted the fact the promotion was to
  key on, and left 66 chunks named too late and one named by nothing. Each such start costs a boot.

So the derived rule is not a port of some days. Its parts exist; what is missing is a rule that names every write
target before its first write, and five tries did not find one. The untried direction on record is reading what a
program declares it writes. It stays an open line of its own (Q45).

## The test value of the word (`kit/mkun448.py`, `census/dechain448v17.sh`; 2026-12-01)

`BC5_DIRECT_EAGER_GPU_WRITE=unnamed`: only a GPU-writable view the title gave no name is imported at its map (no
name, an empty name, or the host's fill-in for a map without one). Unset, 0 and 1 are as before; the word is read
in lean and normal as it already was. It imports a subset of what 1 imports. It is a rule from the map call that is
exact for the three titles on record and a guess for a fourth; it is brought as that, not as the rule from what
the GPU does. A title that itself named a view with the host's fill-in word would count as unnamed.
Checked on the laptop: the changed reader compiled alone and gave the expected answer for each value of the word
against named, unnamed and by-data views with and without GPU write; the patcher applies to the shared unit
(`49237a33` -> `3d16a598`) and to the chain's (`9527bb1c` -> `66e0323a`) and refuses a second run; the chain's
stand-in run goes to its end. Not checked: a compile of the unit, any run.

Other things the day's order touches, **checked**: the last per-title table is gone from the shared tree already;
the second title's launcher still passes two lists of heap names and unsets the flip deferral (the maintainer's
file, read only): the unnamed-view value does not end those lists; the third title started from the games
directory goes through the launcher's path for "any other title" with no word, so nothing in the launchers has to
change for it once the binary imports the view.

## The bake candidate and its acceptance list (`kit/t3chain448.sh`; written before any run, 2026-12-01)

The candidate is a private build of the shared tree with the one block of `kit/mkun448.py` and nothing else: no
census code, no other switch, the backend untouched; neither build gains or loses a word. The chain builds it,
runs the backend's own tests, and runs the three titles, lean and normal, each run with exactly the words its
step names. The second title goes through the runner's copy of the live launcher, so it gets that launcher's
own words (its two lists of heap names, the flip deferral unset) as the maintainer's shortcut gives them; the
third title is started from its installed directory as the plain shortcut starts it, with no pack word.

Accepted for the bake when all of these hold:

1. The third title starts and presents for 180 s on lean and on normal with the one word and no other: no fault
   record, no GPU kernel line, the normal run's last frame-rate line within 30 s of its end.
2. The first title's highest pinned GPU memory with the word is within run-to-run noise of its plain run (the
   rule touches none of its views; the word's plain value cost it about 5 GiB).
3. The second title's highest pinned GPU memory with the word is at most about 129 MiB above its plain run, and
   no out-of-memory line.
4. The lean frame rates of the first and second titles with the word are within the noise of the plain runs of
   the same boot (the alternating A/B of the top session gives the noise).
5. With the title's own CONTEXT_CONTROL passed as well: the same four, and the third title's picture right by
   the maintainer's eyes. Only then does that word become a default row.

A step that is not clean ends the chain; nothing is repeated on a boot with a GPU line.

## What a fault record will say for a fourth title (plan, not built)

Two ways the rule can be wrong for a title not on record: it names a view that only the GPU writes (it faults at
its start as the third title did), or it names nothing and maps much (everything it maps GPU-writable is
pinned). The fault record already names the view under the faulting address, its size and its name, and says the
chunk was never imported. What it does not say is that the title mapped that view GPU-writable. Adding it needs
the map's protection kept with the view (one field, set where the views are built) and one sentence in the
record: about ten lines, in the fault path only. It is left out of the candidate, which is to change one block;
it can go into the bake as a second small change or follow it.

## Serving the fault instead of importing ahead: what experiment 0443 measured (read 2026-12-01)

**Checked** (`experiments/0443-gpu-decides-waits/README.md` 2386-2420, its "route 4d"): one boot of the pinned
test module, one title-free program whose shader stores into memory that is not yet backed. The GPU raised the
retry fault, the driver's fault path mapped the page writable and flushed the translation cache (read back from
the page tables), and the shader's wave was found halted for good with a memory violation and the "error" flag
of the fault, at the instruction after the store, with no trap handler installed. So on this chip, as measured
there, a faulting store on a kernel compute queue is not suspended and retried: it comes back to the shader as
an error. That is shown for that path, on one boot, by one wave's registers.
**Not shown:** that a store cannot be replayed at all. The record itself names what is untried: a GPU trap
handler that catches the violation, waits for the page and runs the instruction again; the driver installs such
handlers only for its own user queues, and whether this generation's handler can replay a store is marked to
verify there. A served fault would be the one rule that follows what the GPU does and needs no naming, so it is
the other direction for the open import question beside reading what a program declares; it needs the test
module and boots, and is not work for the stock kernel.

## The bake kit (bake 0448b; `kit/bake0448b/`, `kit/mkbake0448b.py`, `kit/mkrow448.py`; 2026-12-01)

Two forms, one per decision on the second word: `u` (the row `BC5_DIRECT_EAGER_GPU_WRITE=unnamed`) and `uc` (that
row and `BC5_0439_PASS_CONTEXT_CONTROL=1`). Each holds a patch of the two tree files (the unit's one block, the
row or rows in the soft table of `switch_defaults.hpp`), its pins, and a swap and an undo script derived from bake
0448a's by named text changes. The backend export is not changed by this bake; its direct.cpp is only checked
and kept.

Order on the box:

1. `T3448_ROW=<u|uc>` with `kit/t3chain448.sh`: the bake form of the chain. It builds the shared tree with the
   block and the row or rows into its own private directory and runs the three titles with no word at all, so the
   row is what is tested. Its build line gives the two binaries and the archive.
2. `swap0448b.sh newt` prints the tree diff the swapped tree will read; that value and the three binary values go
   into the pins file's four open fields.
3. `swap0448b.sh check` (writes nothing shared), then `swap0448b.sh swap` with the paths for the shortcut check,
   on the maintainer's word only. `undo0448b.sh` puts everything back.

Checked on the laptop: the patches are made from the shared tree's two files and give the expected files; the
chain's bake form in the stand-in (three steps with no word, clean; the build reused on a second call; a no-word
step refused without the row); the swap kit against a stand-in with a real git tree, an export and stand-in
binaries: `newt` gives the value the tree reads after the swap, the check refuses while a pin is open, the swap
copies in and reads every pin back and passes its shortcut check, a second swap refuses, the undo restores the
tree and the three binaries to their old values. Not checked: anything on the box.

Not in the bake: the fault record's sentence about a GPU-writable view that was not imported (about ten lines
that touch the view's structure; it would be the first code of this bake no compiler here has seen beyond one
block), the stale comment at the word's reader, HANDOFF and README rows (they are written with the swap's values).

## The candidate on the box, and the chunk form of the rule (2026-12-01)

Reported by the top session from the box, the candidate with both rows and no word: the third title starts from
its installed directory and presents for 180 s on lean and normal (lean 25.60 frames a second, pinned GPU memory
at most 10.29 GiB, no fault record, no GPU line); the first title's memory is as plain (8.44 against 8.52 GiB)
with one lean run 0.7 % slower than the day's plain run; the second title ran clean, but its one lean run pinned
0.57 GiB more than the one plain run, against the "at most 129 MiB" of the acceptance list. Not swapped.

**Checked** (the map lines again): the second title's unnamed GPU-writable maps are 8,261 pieces of exactly 16 KiB
each, in 65 chunks of direct memory, 130 MiB, in the first 100 s; that is where the census stopped, so the bound
was a bound for the menu and the start of the load only. If the title keeps mapping such pieces in gameplay the
import grows with them. The third title's two unnamed GPU-writable views are 618 MiB and 3.4 GiB.

**The chunk form, first shape** (an option of the patcher, never delivered to the box): "unnamed" applied only to
a view of at least 2 MiB by its size alone (unit `bfc6a6af`). Superseded the same morning by the decision below.

The title's own CONTEXT_CONTROL, **checked** in the code: the row changes only what the filter leaves in the
stream; it allocates, maps and imports nothing of ours. A frame cost on the GPU side is possible and not
measured.

## The candidate replaced: a whole import chunk (the top session's decision, 2026-12-01 10:02)

The rule is now: **a GPU-writable view the title gave no name AND that covers at least one whole import chunk is
imported at its map; anything else stays with the by-data import.** It replaces the first candidate whatever the
arms on that one say, because a view under a chunk cannot be imported whole. The value keeps its name "unnamed";
`kit/mkun448.py` has this one form (unit `49237a33` -> `787ab0d3`), the reader's comment and the normal build's
start line say what the value means and print the chunk's size from the constant.

What "covers" means exactly (**checked** in the unit: the import works on chunks of `kDChunk` bytes at fixed places
of the direct file, the offset rounded down to a multiple of `kDChunk`; an eager view takes every chunk it
touches): the view `[offset, offset + size)` must hold one such chunk entirely. So

- a view smaller than a chunk is never taken, whether it lies inside one chunk or straddles the boundary of two;
- a view of a chunk or more that is not aligned and holds no whole chunk (under two chunks long, across a
  boundary) is not taken either: both chunks it touches are partly other maps' memory;
- every view of two chunks less one page or more holds a whole chunk, wherever it starts.

The bound is read from `kDChunk` in the code; no number of this rule exists. Checked on the laptop with the
reader compiled alone, fifteen cases, value "unnamed", "1" and "0": a 16 KiB piece inside a chunk and one across
a boundary, one byte under a chunk, 1.5 MiB across a boundary, exactly a chunk aligned (taken) and 1 MiB off (not
taken), 3 MiB at 1 MiB off (taken), two chunks less a page at a page off (taken) and less two pages (not), the
third title's two sizes (taken; both are whole multiples of a chunk and far over two chunks), a named view, a
view without GPU write, a by-data name, an offset at the top of the range. Value "1" and "0" as before.

**The chain's bake form** (`kit/t3chain448.sh`, `T3448_ROW=uc`; directories with a "k": `d/privt3448ruck`,
`raw-t3ruck`, so the first candidate's directory is neither touched nor reused). Default steps
`t3-n t1-n t1-p t2-n t2-p t2-p2`: every `-n` (no word, the rows decide) is followed by the plain run of the same
title on the SAME candidate binary, both rows turned off by name (`BC5_DIRECT_EAGER_GPU_WRITE=0
BC5_0439_PASS_CONTEXT_CONTROL=0`; **checked**: the unit's reader gives mode 0 for "0", the backend's reader of the
second word gives off for "0"). The third title has no plain step: it faults at its start without the rule, and
the chain refuses one. `t2-p2` is a second plain run of the second title, because its bound is read in the spread
of two plain runs; it can be left out through `T3448_STEPS`, and then the acceptance line says there is no spread.
Memory is sampled every 5 s and kept for the lean and the normal run of a step separately (a sample belongs to
the lean run until the runner has printed its first run line); the table has one line per run and the acceptance
lines compare lean with lean and normal with normal. The order is fixed, every `-n` before its `-p`.

**Acceptance list, as changed** (the first list's points 1, 4 and 5 stand; 2 and 3 are replaced):

2. The first title's highest pinned GPU memory in its `-n` run is no more than in its plain run on the same
   binary, lean against lean and normal against normal, within run-to-run noise.
3. The second title's highest pinned GPU memory in its `-n` run is no more than its plain runs on the same
   binary, within the spread of the two plain runs, lean and normal separately; no out-of-memory line. (The
   first list's "at most about 129 MiB" was a count of the first 100 s of a run and is withdrawn.)

**Unverified**: the offsets of the third title's two views on the box (their sizes alone guarantee a whole chunk);
whether the second title maps an unnamed view that holds a whole chunk later in gameplay (its `-n` against its
plain runs will show a cost if it does); that the 0.57 GiB of the first candidate came from the 16 KiB pieces.
Checked on stand-ins only: the patcher, the chain's bake form end to end with stub runners, the acceptance block
against made-up memory lines, the swap kit (newt, check, swap, a refused second swap, undo). Nothing of this form
was built or run on the box by this session.

## The first candidate's arms: the 0.57 GiB was the title's own spread (reported by the top session, 2026-12-01 10:22)

On the first candidate's lean binary, the second title, lean, one run each (the top session's numbers, not read
by this session): both rows off by name, highest pinned GPU memory 12.26 GiB, lowest MemAvailable 0.80 GiB; no
word (both rows on), 12.19 GiB and 0.83 GiB. Plain and both-rows are 0.07 GiB apart on one binary, so the
0.57 GiB against that morning's run of the shared lean (11.62 GiB) was the spread between single runs of this
title, not the rule. Single lean runs of it read 11.62, 12.19 and 12.26 GiB that day: a spread of about 0.6 GiB,
which is what the second title's bound is read against. Its lowest MemAvailable sits at 0.8 to 1.4 GiB on every
build, with or without this bake. The whole-chunk form is baked anyway: it takes a subset of what the first rule
took. Its chain was started on the box at 10:21 with the six default steps.

## Swapped (2026-12-01 11:06:36, by the top session on the maintainer's word)

Kit `bake0448b2/uc`. As reported by the top session: the chain's build line "lean 1efa9e34, normal 6a4ac841,
archive 2a8ceebc", backend tests passed, steps t3-n, t1-n, t1-p and t2-n clean (the chain was stopped after t2-n;
t2-p and t2-p2 were not run), then newt `56a5a2d3`, check ok, swap: tree diff `56a5a2d3`, export direct.cpp
`c666fb63`, the shortcut check passed for 6 calls. The rows for HANDOFF and README with the chain's figures are in
`kit/BAKE-0448B-DRAFTS.md`. Acceptance as it stands: points 1 and 2 shown; point 3 not shown like with like (no
plain run of the second title on the baked binary); point 4 for the first title one pair of runs, for the second
none; point 5's picture is the maintainer's to see.

A gap the swap showed: a runner's emulator was still alive after the chain's unit was stopped, and the kit's check
passed with it there, because the runners start pinned copies named with their checksum and the check asked for
the exact name. The top session stopped it by hand before the swap. `kit/mkbake0448b.py` now makes the check
match any process whose name starts with the emulator's and any active runner unit, in the swap and in the undo
(stand-in: both refuse with a pinned-name process and with an active unit; the whole swap and undo pass without).
The kit under `kit/bake0448b/` stays as it was used on the box.
