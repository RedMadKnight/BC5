# 0448 census build (tag cs448, 2026-11-28): inputs, not built

**The question** (the top session, after exp 0439's marks-fix chain): on the shared layout the second title has about
37 dcb replays per 10 s whose marks do not cover their buffer, with exp 0439's slot-field fix on (37.2) and off
(37.0). Where do they come from? And what render size and which CPU-written timestamps does the third title have on
the shared layout?

**What this is:** a private build of the live shared tree (unit `b479b513`) that only counts. Every edit is under
`#ifndef BC5_LEAN`; the lean unit compiles the live text (checked off the box: with the normal-only blocks removed the
patched unit equals the live one line for line). Default behaviour is the live tree's.

| File | What |
|---|---|
| `mkcs448.py` | The patch script for the unit (26 edits, 308 normal-only lines; live `b479b513` -> `d86dbcfe`) |
| `cschain448.sh` | The box-side unit: inputs, build into `d/privcs448`, eight normal runs, the table |
| `cssum448.py` | Sums one run's census lines into a block of the table |

## What it counts

1. **Per posted dcb replay**, per 10 s, by a key of five parts:
   - the site that posted it: the guard at the end of the buffer's submit, the chain's own submit (by its owner, by
     another thread, or closed by a flip), `chain_end`, the push itself, or a replay outside the chain slot;
   - whether the buffer's own submit appended a chain segment of the buffer, only a segment of another pointer (a
     rebuilt copy), or none;
   - whether marks for the buffer were made during its own submit;
   - whether marks that covered the buffer were cleared, during its own submit, by a post that carried no replay of
     it, and by which site. **This cell is claim 4's population exactly**: a buffer whose marks existed and were lost
     before its replay was pushed;
   - the marks the replay runs with: empty, covering the buffer, or non-empty and not covering it; and whether it ran
     behind a failed job.
   Also the early returns of the submit.
2. **CPU writes of DATA_SEL 3 timestamps**, every single write, by the key of the replay that made them.
3. **The render size**: per 10 s, the colour-target sizes by the number of dcbs that set them, the largest colour
   target 0 per dcb and the largest depth per dcb. The scan reads SET_CONTEXT_REG, the LOAD_CONTEXT_REG tables and
   every buffer the dcb chains or calls (the port of exp 0439's kit scan; all guest reads through a call that cannot
   fault).
4. **exp 0439's slot-field fix** (claim 4) is in the same binary behind `BC5_0439_SF_GUARD`. **In this build the word
   is off unless "1"** (in exp 0439's own build it was on unless "0"), so the default run is the live behaviour.
   Every census line names the arm.

## How the table answers the question

- Replays with `no-seg` and `no-own-marks`: buffers the GPU never took through the chain. A full CPU replay is right
  for them; they are not a loss.
- Replays with `own-seg` (or `seg-of-another-pointer`) and `marks-empty` / `marks-not-covering`: the GPU ran the
  buffer and its replay runs without its marks.
  - With `cleared-by-<site>`: claim 4, and the site that cleared.
  - Without it: the marks never reached the slot under this buffer's address (a copy's marks not carried over, or
    the chain not yet submitted when the replay was posted). That would be a different defect from claim 4.
- If the fix arm removes the `cleared-by-guard` cells and the 37 stay, the 37 are one of the other rows, and the
  table names which.

## Limits

- **Not compiled.** The laptop has no headers for the unit. Off the box: the patch applies to the live unit with
  every anchor found once; the census, its naming and the size scan were compiled alone with a stand-in main and run
  (a dcb with a register write, a table load and a called buffer gave the three sizes; two tagged replays gave their
  cells).
- The scan copies every dcb and the buffers it reaches once per submit: no fps is read from this build.
- "Marks made during its own submit" misses marks made later, when a chain that was still open is submitted by
  another call; the cleared-by cell does not depend on it.
- The cleared-by match is by the slot's submit count: marks cleared in one submit and a replay pushed after a later
  one are not matched (by the code read, such a replay was already in the slot and went with that post).
- Whether the runner writes a journal for a normal run of the first and third titles was not checked here; the chain
  says "no journal" in the table when it finds none.

## The unit line

Copy `mkcs448.py`, `cssum448.py` and `cschain448.sh` to `~/bc5-work/exp0448/`, then:

```
systemd-run --user --unit=x448cs --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0448 --setenv=BASE_PINS="<the shared state now>" bash $HOME/bc5-work/exp0448/cschain448.sh
```

- About 45 minutes: the build, then first / second / third Performance / third Ray Tracing with the fix off, then the
  same four with it on (200 s, 480 s, 180 s, 180 s).
- It refuses on the pinned module, a GPU line on the boot, a held lock, a running emulator or unit, under 80 GB free,
  and when the tree's unit is not `b479b513` (so it must run before a swap of bake 0448a, or be rebased after).
- Output: `~/bc5-work/exp0448/raw-cs/cs-table.txt` (one block per run), `cs-build.out`, `cs-run-*.out`.
- `E448_REUSE=1` skips the build when the private directory holds a build of this unit; `CS448_ARMS` and
  `CS448_TITLES` narrow the runs.

## The first build on the box (2026-11-28, 23:30 queue): one error, fixed

The normal build stopped on `cs448_ts3` used before its declaration: the timestamp writer stands above the census in
the unit. `mkcs448.py` now declares it ahead of the writer (one more edit). A check added off the box: every name
the patch adds is first seen in its declaration (29 names, read in the patched unit). The harness that compiled the
census functions alone could not see this: it took them out of the unit's order.

## The start-declarations census (tag de448; 2026-11-29)

The measured half of `../DECLARED-MEMORY.md`: what a title declares about its memory at its start, against what the
direct path is later told the GPU uses. Three files: `mkde448.py` (the patch), `desum448.py` (the sum of one run's
lines), `dechain448.sh` (the box-side unit). A normal private build; every added line is under `#ifndef BC5_LEAN`
and does nothing unless `BC5_0448_DECL=1` (no defaults row). Nothing in it is keyed to a title.

**What the build writes** (stderr, the run's play log, each line starting `[de448]`):

- Every kernel memory call of the 18 wrapped ones with its arguments and result, plus the entry of the two naming
  calls: full lines for the first 120 s. After that, the calls that say a memory type or map, release or unmap
  direct memory keep full lines up to a cap of 40,000; the rest are counted once a minute.
- At the first direct sync after 120 s, one summary: per class (kind, protection bits spelled with GPU read and GPU
  write, the range's name) the ranges, MiB mapped, MiB holding data in the pool's file, MiB imported by the direct
  path, MiB named by a hint, force or operand, MiB named by the colour/depth hint. Then the process parameter
  block's size and first words.
- One line per 64-KiB guest page the direct path knows the GPU writes: a label write of a submitted buffer
  (RELEASE_MEM, EVENT_WRITE_EOP, WRITE_DATA to memory), and the base page of each colour or depth target.
- Every imported function of every module with its name, bound or not bound (names only).
- The video-out buffer attribute and registration calls.

**What the sum prints per run:** the calls and their failures; direct memory allocated by memory type and mapped by
(type, protection) and by name, live at the end of the full lines; the summary's classes and their totals by
protection, with one line for the GPU-writable declared memory; the GPU-written pages by the map that holds them;
the import names per module; the video-out lines.

**What it does not measure** (said here so that the table is not read for more than it holds):

- Compute outputs are not marked as written: the direct path does not know which bound buffer a shader writes.
  They appear only in "named by a hint, force or operand", with the buffers that are read.
- A colour or depth target is marked by its base page and, in the summary, by the chunks its hint forced; its full
  extent is not computed.
- The memory type is in the call lines only (the range table the summary walks does not carry it), so the sum by
  type covers direct maps, joined by physical offset; flexible and pooled memory has no type there. A map made
  after the cap is not in the sum (the cap line says when).
- The AGC resource registration calls take no arguments here; whether a title calls them is in the call trace of
  the top session's own run (`BC5_REIMPL_CALLTRACE=1`), not in this census.
- Timestamp and data-select writes of the soft-CP replay go to label addresses and are in the label pages only when
  the buffer was submitted through the label registration.

**Checked off the box:** the patch applies to the live tree (unit `b479b513` -> `3434e58b`, `memory.cpp` `7c420f42`,
`runtimeLinker.cpp` `02060888`, `videoOut.cpp` `ae173b28`) and to the tree after bake 0448a's swap (unit `6c191c41`
-> `0f6929df`; cut 1 removed the second label registration, so that hook is left out there). Every added name is
defined above its first use (read by line number in the patched unit). The call logger compiles alone with clang
(`-Wall -Wextra -Wshadow -Werror`) and prints the two lines it was given. The sum was run on a made-up log. The
chain ran end to end against a stand-in home (stub build script, stub runners): prep, pins, build, four runs, four
sums. Not checked off the box: the compile of the four patched files (Linux headers), and that the emulator's
stderr of a first- and third-title run is in `~/bc5-work/play-last.log` (the chain also looks in the runners' own
run directories and says "NO LOG WITH CENSUS LINES" when it finds none).

**The unit line.** Copy `mkde448.py`, `desum448.py` and `dechain448.sh` to `~/bc5-work/exp0448/`, then:

```
systemd-run --user --unit=x448de --collect -p RuntimeMaxSec=5400 --working-directory=$HOME/bc5-work/exp0448 --setenv=BASE_PINS="<the shared state now>" bash $HOME/bc5-work/exp0448/dechain448.sh
```

- About 30 minutes: the build (two kinds, as exp 0439's script makes them), then four normal runs: the first
  title's route (200 s), the third title in Performance and in Ray Tracing (180 s each), the second title's route
  from its NAS package (260 s). The runs alone are about 15 minutes. `E448_REUSE=1` skips the build when the private
  directory holds this unit; `DE448_TITLES` narrows the runs.
- It refuses on the pinned module, a GPU line on the boot, a held lock, a running emulator, any other active
  `x448*` / `x439*` unit, and a tree unit that is neither `b479b513` nor `6c191c41`. Under 80 GB free it refuses at
  the start (the build), unless `DE448_NOFLOOR=1`; the NAS run is last and is not held to the floor.
- Output: `~/bc5-work/exp0448/raw-de/de-<title>.txt` (the sum) and `de-<title>.lines.zst` (the census lines),
  `de-build.out`, `de-run-*.out`. The lines hold names of imported functions, the titles' own range names, sizes
  and flag words; no code bytes.

## The third form of the size scan: draws per bound target (2026-11-29; off-box checks only, not run)

The second census could not say which target the third title draws its scene into: it counted the dcbs that SET a
size. `mkcs448.py` now also counts, at every draw packet, one draw (and the packet's vertex or index count when it
carries one) for the pair (colour target 0 size, depth size) bound at that point of the scan, and writes one more
journal line per 10 s, `cs448 draws`; `cssum448.py` sums it per run with each pair's share of the draws.

- The draw packets are the set the backend already names (`backend/include/bc5/full_state.hpp:118-120`): 0x24,
  0x25, 0x27, 0x2C, 0x2D, 0x35, 0x38. The place of the count in 0x2D, 0x27 and 0x35 is from memory of Mesa's
  `sid.h` and radv's emit: TODO(verify) on the box's Mesa clone before the vertex column is read; the draw column
  does not depend on it. An indirect draw's count is in memory the scan does not read: counted as a draw, no vertices.
- How to read it: the pair with most of the draws and vertices is where the scene's geometry goes. A depth-only
  pass (shadows) shows under the colour size left bound from before with its own depth size; a pair "c0x0/d0x0" is
  draws before any target is set in the dcb (state inherited from an earlier buffer).
- Not counted: mesh-shader dispatches (no title here is known to use them; TODO(verify)), and draws in buffers the
  scan's budget of 4,096 followed buffers does not reach.
- Checked off the box: applies to the live unit (`b479b513` -> `101d497f`) and the unit after bake 0448a
  (`6c191c41` -> `0af67482`); the scan compiled alone (clang, `-Wall -Wextra -Wshadow -Werror`) and run on a made-up
  dcb with a chained piece gave the expected three pairs (a draw before any target; three draws at 2560x1440, one
  indirect, 900 vertices; one at 3840x2160); the sum run on made-up lines.
- To run: the census chain as before (`cschain448.sh` now names the new expected units), `CS448_ARMS=0`
  `CS448_TITLES="third-p third-r"` is enough for the question: one build and two 180-s runs.

- **The lean line of the v3 run (2026-11-29 02:40): "931 found" was the check, not the binary.** The pattern matched
  the private directory name in the debug paths of the lean binary. The chain now counts only the two words and
  the two line prefixes. The run itself is not affected.

## The fourth form of the declarations census (2026-11-29; `dechain448v4.sh`, off-box checks only)

What the third form's run showed wrong, and what changed:

| Defect of the v3 run | Cause, as far as it is known | The fourth form |
|---|---|---|
| The second title's census lines stop 72 s into a 480-s run | Not known. The lines went to stderr, and the play log the chain read holds none after that point (the route's key press is at 70 s) | The census writes to its own file per run, named by `BC5_0448_OUT` (appended, one write per line; all four patched files and the waits census use it). The chain sets it to `raw-de/de-<title>.census` and reads that; the play logs are a fallback it announces |
| No 120-s summary on the second and third titles | Not known for certain. The summary waited for 120 s of the journal's clock, which starts at that clock's first use | The summary runs on the census's own clock, every 100 s from the first direct sync it sees, each between a "begins" and an "ends" line with the time the walk took; the sum uses the last complete one and says when one began and did not end |
| Full lines only for the first 120 s, then a cap of 40,000 | By design, and too small a design | Every call that allocates, maps, releases, unmaps, commits or protects keeps its line to the end of the run, no cap. The other calls are counted after 120 s as before. The two remaining caps (400,000 GPU-write pages, 2,000,000 named pages) print a line in capitals when reached |
| The clock of each patched file started at its own first call | By design | One clock (the monotonic clock's seconds) in every line |

**New in it: the compute-evidence count** (the open point of `../DECL-RESULTS.md` section 6). With a third word,
`BC5_0448_REFS=1`, the unit writes one line per 64-KiB page for every buffer a stage's user data names inline,
`gpu-ref compute` or `gpu-ref gfx` (the same packets and the same descriptor test as the built-in user-data pass).
The sum's new section 3c splits the GPU-writable direct maps into: a known GPU write; compute-named with no known
write (listed by name with their MiB); graphics-named only; nothing known. Buffers behind a pointer or a table and
textures are not seen: a floor again.

**Checked off the box:** both patchers apply to the live unit and to the unit after bake 0448a (`b479b513` ->
`58e4b44d` -> `08e5009e`; `6c191c41` -> `825cf426` -> `06c44a77`; `memory.cpp` `d0bec1ed`, `runtimeLinker.cpp`
`e7041a57`, `videoOut.cpp` `af34bd83`). The call logger, the file sink, the GPU-write and the stage-reference
functions compiled together with clang (`-Wall -Wextra -Wshadow -Werror`) and ran: lines go to the named file and
none to stderr; a compute buffer of 128 KiB gives two pages, a repeat gives none. The waits block the same. The sum
on a made-up log with three summaries, the last unfinished. The chain end to end against a stand-in home whose
build stub holds the real build script's copy block verbatim and whose runners write to the file the run's words
name. **Not checked:** the Linux compile of the new unit code (the summary and the reference hook sit inside the
unit and are not compiled here), and why the v3 log stopped.

**Unit line:** as before with `dechain448v4.sh` and six files (`mkde448.py`, `desum448.py`, `mkwt448.py`,
`wtsum448.py`, `fixbox448.py`, `dechain448v4.sh`). Words gained: `BC5_0448_DECL BC5_0448_WAITS BC5_0448_REFS
BC5_0448_OUT`. The line `w="..."` stays one line.

**Pending, no kit yet:** the waits census on the second title's fight scene. It needs the maintainer's scripted
fight route; the usual route does not reach the state where the one recorded give-up happened.

## The write watch of waited labels (tag wp448; `mkwp448.py`, `wpsum448.py`, `dechain448v5.sh`; off-box checks only)

Made for one question (`../kit/CUT-W.md`): which thread releases the label a compute buffer of the second title
waits on, when nothing BC5 tracks as a GPU write does. A fourth word, `BC5_0448_WATCH=1`; normal build only.

- **The rule, nothing per title:** the 4-KiB page of every label a submitted buffer waits on and does not write
  itself is made read-only for the CPU, at most 64 pages. A CPU store to it faults; the handler (first in the host's
  own, in `src/common/hostException.cpp`) lets that one instruction run under the single-step flag and then records
  the time, the address, the 8 bytes now at the address and the kernel thread id, in a ring of 8,192 entries, and
  protects the page again.
- **Written out** only at an event: when a wait of the submit path ends unserved or after 5 ms or more (with a line
  saying which wait, the waiter's thread id and when it began), and when a fault record is about to be written. Each
  dump ends with the names of the threads in it, as the system holds them. `wpsum448.py` prints, per such wait, the
  stores to the waited label and every release (a store that left 0) from 50 ms before the wait to its end, by
  thread, marking the waiter.
- **What it cannot see:** the GPU's own writes (they do not pass through these page tables; they are what the
  pending-write table has); a store by a second thread during the one instruction for which the page is writable.
- **Its risks, which is why it is its own word and a private build:** a system call that writes straight into a
  watched page fails while the page is read-only; an emulator write watch on the same page would not see a store
  this one takes; every CPU store to a watched page costs two signals. And the handler has never run: it is
  type-checked here against stand-in declarations of the Linux signal types (clang, `-Wall -Wextra -Wshadow
  -Werror`, syntax only), not compiled against the real headers and not executed. A fault in it shows as a crash
  of the private build at the first store to a waited label's page, within the first minutes.
- **Checked off the box:** applies on top of the fourth form on both bases (unit `08e5009e` -> `91f8ae6c`, after
  bake 0448a `06c44a77` -> `a768e8bc`; `hostException.cpp` `e0f1c7da` -> `afaeb71e`); every added name declared
  above its first use; the summariser on made-up lines; `dechain448v5.sh` end to end on the stand-in home with the
  real build script's copy block (the fault handler's file reaches `src/common/` of the private tree and gets its
  object). v5 runs the second title alone by default, 480 s on its usual route.

## After bake 0448a's swap: v4b and v5b (2026-11-29)

The shared tree's unit is `49237a33` since the swap of 2026-11-29 06:28; v4 and v5 refuse it. `dechain448v4b.sh`
and `dechain448v5b.sh` are v4 and v5 for that tree alone:

- The patchers are unchanged files; they find every place in the new unit: `49237a33` -> `6ac5e42f` (`mkde448.py`)
  -> `22207864` (`mkwt448.py`) -> `5775802d` (`mkwp448.py`, v5b only). Memory, linker, video out and the fault
  handler come out as before (`d0bec1ed`, `e7041a57`, `af34bd83`, `afaeb71e`).
- The unit includes `bc5/post_rule.hpp` since the bake. `fixbox448b.py` replaces `fixbox448.py`: the one changed
  line of the chain's copy of exp 0439's build script also copies the headers of `EXTRA_HDR` into both include
  places of the private tree, the line the bake's own build ran with. The chain stops when the export lacks the
  header.
- Checked off the box: the three patchers on a copy of the live tree with the bake patch applied (unit `49237a33`,
  export `direct.cpp` `c666fb63`); both chains through the stand-in home whose build stub holds the real script's copy
  block and stops when the header is missing from either place. Not compiled: the patched unit has no compiler here.

## v4c and v5c (2026-11-29): the units the bake changed are compiled too

v4b and v5b stopped at the build on the box: the normal binary gained three words cut 1 had removed, linked from
objects of the shared build directory that are older than the tree (`../bake/RECORD-0448a.md`, the last section).
`dechain448v4c.sh` and `dechain448v5c.sh` take `audio.cpp`, `libNpCppWebApi.cpp` and `settingsOverlay.cpp` from the
tree, unpatched, as extra units, and stop unless the normal build gained exactly the census words and lost none.
Patchers, sums and `fixbox448b.py` are unchanged; the expected unit values are v4b's and v5b's. Stand-in runs: both
chains pass, and a build line with one foreign gained word stops them.

## v5c's result and the writers census (tag gw448; `mkgw448.py`, `gwsum448.py`, `dechain448v6.sh`; 2026-11-30)

**v5c ran** on 2026-11-30 (second title, the normal build of the three patchers, 480 s, exit 0, no GPU line, no
fault). Six pages armed, 120 stores on four of them, 118 by the title's render thread. Every store to a `..c8` or
`..38` address (20, two bursts of 10, all by that thread) leaves the family's token, none leaves 0: the title ARMS
the gate labels from its CPU. The one wait written out, 6.7 ms on a `..c8` label, ended satisfied with no CPU store
to any watched page during it; the waits census has a writer of that label registered 0.9 ms before the wait began.
So the release is a GPU write, and here a registered one. Read in `../kit/GATE-OPENER.md`; the three queue holds of
that run got their writer 214 to 898 ms after the hold began.

**The writers census** names the packet and the buffer. `mkgw448.py` goes on top of the three patchers (unit
`5775802d` -> `dede576e`, no other file), off unless `BC5_0448_WRITERS=1`, normal build only. In
`register_label_writes`, which the host calls for every submitted buffer and for each of its chained and called
pieces, it walks the whole buffer and writes a line for every packet that writes memory, or waits on memory, in a
page that holds a waited label: the submit's number, the kernel sequence number, ring, thread, dcb or acb, piece,
dword, opcode, address, whether the filter let it run and whether the host registers it. Eight packet kinds, four
of them never registered (the list and its two `TODO(verify)` layouts are in the patcher's header). The first 30000
lines are written as they come; later ones are kept in a ring of 4096 and written at a wait of 5 ms or more and at
a fault record, with a totals table every 60 s. `gwsum448.py` gives, per waited address, the packets that write it,
and for each wait where the write before it stood.

`dechain448v6.sh` is v5c with that patcher, the fifth word and `raw-de/gw-<title>.txt`.

Checked off the box: the census block compiled alone (clang 22, `-Wall -Wextra -Wshadow -Werror`) and run on a
made-up buffer holding each packet kind, a dropped packet, a piece and more lines than the cap; the summary on its
output; the chain through the stand-in home with the real copy block (unit values as above, six gained words, lean
without a census word). Not compiled: the patched unit itself has no compiler here. Not seen by this census: a
buffer the host replays on the CPU without a submit, the early registration of exp 0438, and any page before a
wait of the submit path was held on one of its labels.

## v6's result, and v7: the gate census with the candidate rule (tag gs448; 2026-11-30)

**v6 ran** (second title, 480 s, exit 0, no hang): 52,909 packets on six pages. Every `..c8` gate is released by a
RELEASE_MEM of a dcb, every `..38` label by a RELEASE_MEM of an acb on a compute ring, all executed and registered.
The object is a two-way handshake and no write of it is unknown to the host; read in `../kit/GATE-OPENER.md`. Ring -1
in these lines is the GFX ring: `bc5::direct::kGfxRing = -1` (`backend/include/bc5/direct.hpp:23`), which the unit's
`job_ring` gives every buffer that is not an acb. The summary's "NO write since the wait before it" was a pairing
fault (one release serves every waiter of a gate); `gwsum448.py` now pairs a wait with the last release before it.

**v7** (`mkgs448.py` on top of the four patchers, unit `dede576e` -> `85f65ad8`; `dechain448v7.sh`; `gwseq448.py`):

- With the writers census's word: the acb gate's holds (begin, end, why), the end of each job that wrote a watched
  label, the write watch's stores every 5 s (the arms; in v6 the watch recorded and never wrote them out, no wait
  having reached 5 ms), 200,000 packet lines written directly instead of 30,000, and the "latch" lines below.
- `gwseq448.py` puts each waited label's events in time order (R release submitted, W wait submitted, E the
  release's job ended, A armed by a CPU store) and counts the cycles' patterns and the waits that came a cycle late.
  It reads v6's lines too (R and W only): step A.
- **The candidate rule**, its own word `BC5_0448_GATE_LATCH=1`, off unless exactly "1" (the chain gives it only with
  `DE448_LATCH=1`): a compute buffer held at the acb gate is let through when a registered write to its gate's
  label, with a value that satisfies the wait, ENDED (its job's fence signalled) after the gate first found this wait
  unready, even if the label reads otherwise now. The console's buffer waits on the GPU from its submit and passes
  when the release executes; the host's gate reads the label at its next look and can find it armed again.
  With the rule off the same case is still written as a "latch" line ("held: the rule is off"): the lines count how
  often the case occurs at all.

What the rule must not do, and how it is kept from it:

| Must not | Kept by |
|---|---|
| Pass a wait whose release has not executed | Only a job that left the pending-write table through its signalled fence counts; a job that timed out or was cancelled clears the table and is not counted; a release still in flight is the existing rule's (the wait is kept for the GPU) |
| Pass on a release from before the wait existed | The release must end after the hold began |
| Pass on a write that would not satisfy the wait | The written value is put through the wait's own compare; a 32-bit release never passes a 64-bit wait |
| Touch any other wait | The gate of `acb_ready` only; the submit path sees the one passed packet as satisfied once and nothing else changes |

**Where it can be wrong.** The host's hold begins when the buffer reaches the gate; on the console the wait begins
when the buffers before it on the same queue have finished on the GPU. A release that ends between those two
moments, followed by a new arm before the earlier buffers finish, passes here and would hold there. Not closed: it
needs the completion of the queue's earlier buffers at the gate. One passed wait per thread at a time. And the rule
does nothing for a wait that reaches the gate after its release ended and the label was armed again, which the
console would hold as well.

Checked off the box: both blocks compiled together (clang 22, `-Wall -Wextra -Wshadow -Werror`) and run through the
cases of the table with the rule off and on; `gwseq448.py` on made-up cycles with one late wait; the chain through
the stand-in home with the real copy block (seven gained words, lean without one). Not compiled: the patched unit.
Not run: anything with a title.

## v8 (2026-11-30): the census of the compute queues' registers (`mkcq448.py`, `cqsum448.py`, `dechain448v8.sh`)

The question is item 1 of `../kit/DEAD-CODE-BAKE.md` (state that can outlive a process): a compute queue's first
dispatch in a process runs on the registers the hardware queue holds, except those the host replays (the queue's
tracked ones, exp 0424) and those the part sets itself. Which registers are left to the hardware queue, and which
does one title write that the other never does?

- `mkcq448.py` (on the v7 unit `85f65ad8`, gives `b2b1c1a5`): normal build only, one word `BC5_0448_CQREGS=1`,
  default off, no change of behaviour. Lines `[cq448] first / ring / grew`, described in its header: per guest queue
  the tracked SH compute registers (0x204-0x3ff, numbers only) at its first dispatching part with the ring it went
  to, each later change of ring, and every growth of the tracked set, so the set at the run's end needs no exit hook
  and a stalled run has it too.
- `cqsum448.py`: per queue the registers LEFT to the hardware queue at its first dispatch (held at any time of the
  run, minus tracked then, minus set by the part before the dispatch), per ring the registers written there, and with
  a second run's lines the registers one title writes and the other never does, in all and per ring.
- `dechain448v8.sh`: v7 plus this patcher and sum; the word is set in every run; `CQ448_OTHER=<lines of the other
  title's run>` appends the comparison; gained words are v7's seven and `BC5_0448_CQREGS`. The candidate rule of v7
  is still in the build and can no longer be turned on from the chain.

Checked on the laptop only: the block compiled alone with a stub tracker and run (switch on: the seven expected
lines; off: none), the sum on those lines, the chain on the stand-in home with the real build script's copy block
up to its end (the unit chain's md5s as expected, eight gained words, lean none). **The patched unit itself was
not compiled here**; the box's build is its first compile.

Limits: a ring is the libdrm index, a hardware queue only on a boot with pinned rings; "set by the part" reads
SET_SH_REG (0x76) in the part's own dwords only, so with an INDIRECT_BUFFER before the dispatch the LEFT list can be
too long (the line says so); numbers are offsets in the SH space, unnamed. What the census cannot show is whether a
hardware queue keeps these registers across a process exit: that is the TODO(verify) of item 1, and a run of one
title after the other on pinned rings, read against these lists, is its test.

## v9 (2026-11-30): the labels the host writes

`mkhl448.py` (on top of `mkcq448.py`, unit `b2b1c1a5` -> `61a15739`), `hlsum448.py`, `dechain448v9.sh`. One word,
`BC5_0448_HOSTLABELS=1`, normal build only. It counts every label the host itself writes (the soft CP's WRITE_DATA
to memory, EVENT_WRITE_EOP and RELEASE_MEM for packets the GPU did not run; the flip label cleared after the
host's own wait, at a top-level wait and in a chained piece) and says for each whether the pending-write table
held a write of the same label at that moment, i.e. whether a job that carries the title's own write was still in
flight. Lines `[hl448] ahead` (the first 200, then every 256th) and `[hl448] sum` once a second; the sum per run
is `raw-de/hl-<title>.txt`. The question and the sites are in `kit/STALL-CATCHER-PLAN.md`.

Checked: the patcher applies to the v8 unit and refuses a second application; its block compiles alone on the
laptop with stand-ins for the table and prints as written; the chain's stand-in run goes to its end with the
expected unit md5s, nine gained words and no census word in lean. Not checked: the whole unit's compile (first on
the box), and any real line.

## v10 (2026-11-30): the carried-base fix in the same build

`kit/mkcb448.py` (the backend's `indirect_check.cpp` and header, `policy.hpp`, `direct.cpp`, the backend test, and
the unit: `61a15739` -> `6f8f9ec2`), `fixbox448c.py`, `dechain448v10.sh`. The fix is behind
`BC5_DIRECT_CARRIED_BASE` (off unless set and not "0", lean and normal): the unit hands the kind's carried SET_BASE
to the backend, which sets it again in front of a buffer's first base-relative indirect draw or dispatch that has
no SET_BASE of its own before it, and checks the packet. A run gets the word only with `DE448_CARRIED_BASE=1`.
Because `policy.hpp` changes, every backend unit that includes it is compiled from the kit's copy. The chain runs
the backend's unit tests after the build and prints each run's last "gpu check:" journal line, which now also
gives the bases set again and the unbased packets that follow their buffer's own SET_BASE to 0.

Checked on the laptop: `indirect_check.cpp` compiles (`-Wall -Wextra` clean) and a harness with the test's cases
passes; the patcher applies to the export's files and the v9 unit and refuses a second run; the chain's stand-in
run goes to its end with the real build script's copy block. Not checked: `direct.cpp` and the unit as a whole
(first compile on the box), the Catch2 test build, any real run.
