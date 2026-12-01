# 0448 cut 2, block 5: port pack 1's old paths (the reading, 2026-11-29; no patch yet)

`BC5_P1("KYTY_BC5_P1_<NAME>")` is constant true since the pack was built in (`src/bc5/ports_pack1.hpp`): it checks
the word at compile time, counts the evaluation in the normal build (`Hit`, an empty function in lean) and returns
true. So every "old path" beside a port is unreachable in both builds, and in lean the macro is nothing at all.

`kit/p1sites448.py <tree>/src` lists every site and its class. On the live tree: 39 sites in 16 files.

| Class | Sites | What is dead | The cut |
|---|---|---|---|
| Guard, `condition && BC5_P1(...)` | 20 | Nothing: the code after serves the other case of the condition | The macro stays as the port's use counter; no line goes |
| Direct, `if (BC5_P1(...)) { new } else { old }` | 1 (`eventQueue.cpp:301`, a 3-line else) | The else block | The else block goes |
| Direct, new block that returns, old code after it | 7 (`eventQueue.cpp:438`, `memory.cpp:5350`, `ajm.cpp:874`, `libAppContent.cpp:130`, `libSysmodule.cpp:51`, `libUserService.cpp:226`, `network.cpp:4442`) | What follows the block up to the function's end, **if** the block returns on every path (the script only sees a return near the block's end; each must be read) | The following code goes, the block loses its `if` |
| Direct, `if (!BC5_P1(...)) { old }` | 1 (`hostException.cpp:481`, 3 lines) | The block | The block goes |
| Direct, falls through | 3 (`hostException.cpp:545, 551`, `libAmpr.cpp:471`) and one message operand (`libAmpr.cpp:491`) | Nothing, or one string | Stay; the operand's dead string goes |
| Helper returning the macro | 6 helpers, 27 uses: `Bc5P1ProtRanges` 8 (`sysLinuxVirtual.cpp`), `Bc5P1NoRegistry` 3 (`threads.cpp`), `Bc5P1CondOne` 4 and `Bc5P1Keys` 5 (`pthread.cpp`), `Bc5P1SemUaf` 3 (`semaphore.cpp`), `Bc5P1ResultFirst` 4 (`libAmpr.cpp`) | The branch each use takes when the helper is false: the per-page protection map, the condition registry, the broadcast wake, the process-wide key values, the old semaphore free, the old result order | Each use read; the false branch goes, the helper stays as the counter |

**What the cut buys and costs.** Lean: nothing changes in the binary (the constant already folded every old path
away; the proof is the text size and the strings of both builds byte-equal, as for block 4). Normal: the same code
minus nothing that ran. The gain is the source: about 35 dead branches in 16 files stop looking like live
alternatives. The cost is the kit: 13 of the 16 files are not units the private build script replaces by default
(`pthread.cpp`, `ajm.cpp` and `libAmpr.cpp` are), so the build needs each as an extra
unit, the bake needs 13 more pins, and a slip in any of them is a slip in a kernel-layer file.

**Recommendation:** not in bake 0448a. As its own source-only bake after the swap, in this order: the one else
block and the `!P1` block (2 files, no reading risk), then the seven "returns, old code after" sites after each is
read, then the helpers file by file (`sysLinuxVirtual.cpp` last: 8 uses in the mapping code). The counters stay: they
are the pack's only evidence of which ports a title exercises, which the audit itself reads.

**Not done here:** the patcher (`mk0448e.py` to be written from this table) and the read of each of the seven
return sites and 27 helper uses.

## Step 1: the else block and the `!P1` block (`mk0448e.py`, 2026-11-29; off-box checks only)

Accepted by the top session: block 5 is its own source-only bake after the swap of 0448a, simplest first, the hit
counters stay, the 13 extra units are the price.

`python3 mk0448e.py <dir>` with `eventQueue.cpp` and `hostException.cpp` flat in `<dir>`:

| File | Before | After | What goes |
|---|---|---|---|
| `src/kernel/eventQueue.cpp` | `3c0b776d` | `5cd3ea1a` | `Bc5P1Wake`: the else branch (the old wake-one); 3 lines fewer |
| `src/common/hostException.cpp` | `e0f1c7da` | `1303e998` | `InitializeThreadSignalStack`: the old early return; 2 lines fewer |

- Each site keeps its counter as a statement, `(void)BC5_P1("...")`, at the same place, so the normal build counts
  the same evaluations and lean compiles it to nothing as before. The patcher asserts that no `BC5_P1(` went.
- Checked off the box: the edit applies once and refuses a second time; the old and the new form of both sites,
  compiled against `ports_pack1.hpp` with clang (`-Wall -Wextra -Wshadow -Werror`), with and without `BC5_LEAN`,
  give the same results (wake-all 1, wake-one 0; the function goes on to its body).
- Not checked: the two files in the real build (they are not units of the private build script today), and the
  byte-equal text of both builds, which is the proof this bake needs on the box.
- A correction to the table above: the first form of `p1sites448.py` read the else block as 23 lines; it is 3. The
  script counted from the closing brace on the else line. Fixed; the other rows did not use that path.
