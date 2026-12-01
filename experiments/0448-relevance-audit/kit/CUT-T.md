# 0448 cut T: no title-keyed code (2026-11-29; inputs, not built)

**Why now:** the audit named it (README row 1 of section C and D32), and it was tied to exp 0439's bake, which did not
land. It goes into the same bake as the dead-code cut 1: what is swapped is cut 1 + cut T (+ cut W).

**The rule:** a fix is universal or decided at run time; never "if this title, do that".

## What goes

| Where | What | Size |
|---|---|---|
| `src/bc5/switch_defaults.hpp` | The title table (three rows of one title), its struct, the title-id detection only it used (the game path of the command line, the id from `param.json`, the small-file reader), the empty forced list and its test, `ApplyTitle`, the "title's own rows" step of `Apply()` with its skip word | 119 lines out, 6 in |
| `src/graphics/presentation/settingsOverlay.cpp` | The resolution tab's warning compared the running title's id with one title's; now one neutral text for every title | 11 lines replaced by 10 |

- `mk0448t.py` does both; the two edits are the ones of exp 0439's next-bake script, without that script's other
  items (its import row, its two new default rows and its backend change are not part of this cut).
- These were the only two places in the whole tree with a quoted title id in code (searched in the rebuilt live
  tree: 36 mentions in all, 34 of them in comments).

## The three words

`BC5_DIRECT_AMM_PRT`, `BC5_DIRECT_GPU_CHECK_PRODUCT`, `BC5_DIRECT_SHADOW_LABELS` get **no row: off for every title**.
Their readers stay (unset is off; `NAME=1` still turns one on for a run), so the words stay in the binaries. The code
behind the two guards, dead once nothing sets their words, is a later dead-code block.

**The evidence that "off" is right for every title:** exp 0439's on/off runs of 2026-11-28 (its bake record, the
on/off part): the first and third titles with each word on, the second title with each word off and with all three
off, lean and normal: every run ended with exit 0, and the flips/s stayed inside each title's spread.

**What that evidence does not show:** two of the three words are guards against hang classes. A clean run with a
guard off says the guard was not needed in that run; it does not say the guard never acts. That is what the count
run below is for.

## The checks, in order

1. **The guards' counts on the shared normal build, before anything is cut** (stock unit, count mode forced):
   `CK448_COUNT_ALL=1 CK448_COUNT_RUNS=2 bash ck0448.sh counts`: the second title, two runs of 480 s with
   `BC5_DIRECT_SHADOW_LABELS=count BC5_DIRECT_GPU_CHECK_PRODUCT=count`. The backend prints at close how many completed
   jobs the product staircase refused a dispatch of, and how the shadow labels compared. If neither guard acted once,
   removing its row changes nothing that title does.
2. **The chain with `T448=t`:** prep (it searches its own inputs for a quoted title id in code and stops on one),
   the build into `priv448at`, the search of the whole private source tree for a quoted title id in code (must print
   none), sizes and words, three smokes, the backend tests.
3. **`AB448=1`:** the second title's lean A/B against the shared build on the same boot (a warming run, then
   S P P S), because the three rows were that title's.

Expected words: both builds lose `KYTY_BC5_TITLE_DEFAULTS` and nothing else (beyond cut 1's list on the live base).

## Checked off the box

- The script applies to cut 1's header from either base (the live tree with cut 1 applied first, or the swapped
  tree): `switch_defaults.hpp` -> `716a58d0`, `settingsOverlay.cpp` `b7757f72` -> `403f2915`.
- The patched header compiles as syntax in both kinds with a stand-in for the two environment calls.
- The prep ran on a stand-in of both bases, with cut 2's tags beside it; its own id search prints "none".
- Not compiled: `settingsOverlay.cpp` (it needs the UI library's headers).

## Left on purpose

- The per-title timestamp scale of the input configuration (`RenderScale.<id>`): it is the maintainer's menu
  setting, keyed by the running title's id at run time, not a quoted id in code. It is row A14 of the audit and one
  of the decisions in `PROPOSALS.md`.
- Title ids in comments (34 mentions): history; the public tree's scrub removes them at publication.

## Known leftovers that this cut's search cannot see (2026-11-29)

Cut T's search looks for a quoted title id in code. Three things are title-keyed in substance and carry no id. The
maintainer's rule covers them ("no per-game name lists"); they are **not** in bake 0448a, which stays as built and
queued. They go when the rule that replaces them is proven (`../DECLARED-MEMORY.md`).

| Leftover | Where | What it is |
|---|---|---|
| The eager and lazy name lists | Read at `src/libs/bc5LleAgc.cpp:2263-2372` (cut 1's unit); set in `tools/scripts/launchers/play-pkg.sh:52` and `:54`, named in `tools/scripts/launchers/bc5-run.env.in:8-9` | Two environment words, each a comma list of mapping names matched whole: a view named in the eager list is imported whole, one in the lazy list only where forced, any other "by data". No default: the lists are a title's own heap names, written by hand into its launcher |
| The wired name "FileSystem" | `src/libs/bc5LleAgc.cpp:2283-2292` (never lazy), `:2359-2363` (always eager) | One engine's heap name in the code: a view of that name is always imported whole |
| The cap names' default "AMM" | `src/libs/bc5LleAgc.cpp:4874`, `:4959` | A default list of one name for a guardian switch; the name is BC5's own label for the asset library's maps (`src/libs/libAmpr.cpp:2160`), not a title's, so it is listed for completeness only |

What replaces the first two is a rule on what the title declares at the map call (its protection bits) or registers,
not on what it calls the mapping. Whether such a rule suffices is what the start-declarations census measures.

## The guards' counts (2026-11-29, boot of 01:23, shared normal `36e5233f`; two 480-s runs of the second title)

| Guard | Run 1 | Run 2 |
|---|---|---|
| Product staircase (`BC5_DIRECT_GPU_CHECK_PRODUCT=count`): completed checked jobs whose dispatch it would have refused | 0 of 96,835 | 0 of 96,541 |
| Shadow labels (`BC5_DIRECT_SHADOW_LABELS=count`): labels equal to their slot after the job | 1,036,058 | 1,026,490 |
| Labels reading 0 | 4 | 2 |
| Labels holding a third value | 0 | 1 |
| Unreadable | 0 | 0 |

**The reading.** The product guard never acted: it leaves with its row and no word stays. The shadow guard never
rewrites a label, in any case: the title's label is written as the buffer says, and what the guard changes is where
the GPU's wait looks (a host-owned copy instead of the title's label; `backend/include/bc5/shadow_labels.hpp`). So
to the 6 zeros and the 1 third value it did nothing; they are what the title's memory held when the job had
completed. What it WOULD have changed is the wait, and only if the label differed from the buffer's own value at
the moment of the wait: the wait passes on the copy where, without the guard, the GPU waits on the title's label
and the ring times out. The count cannot place the difference in time (it reads after completion): a zero fits the
title's own CPU clearing the label after its wait, which no wait ever saw; the one third value is either the same
(the title writing its next value) or a store over the label before the wait, the class the guard was made for.
Either way the guard is a cover and not console behaviour: on the console the GPU waits on the title's label, and a
store over it is a fault to find at its source, not to wait around. It acted on at most 1 label of 2,062,555, and
that one is not shown to be a stray store. **So both guards leave with the title rows and no word stays.** One
thing to keep from the run before the reader goes: the count's own line for the third value (job, label, the value
it held, its slot). If the value reads as two floats it is the old stray store still happening about once in
16 minutes of this route, and with the guard gone it will show as a ring timeout with a fault record, which is the
form the rules want it in; if it reads as the label's next value it was the title's own write and there is nothing
to find.

**The third value, read (the count's own line of the second run):** job 7689, the label at `0x11f301e498` held
`0x1017913e00`, its slot 1. Neither two floats nor the label's next value: a 64-bit value with the shape of a guest
address. Placed in the layout of the same title's fault record of the same night (another run; the two ranges are
assumed to sit where they sat there, which was not checked for this run): the label lies in the view named
`RenderGpuRwLarge` (direct memory, imported eagerly), and the value points into the view named `InitAllocator`, the
title's general allocator heap. So the reading that fits is the title's own CPU using that memory for something else
once the wait was over, a pointer to one of its own objects stored where the label was; a write of the host's would
not hold a pointer into the title's allocator unless it replayed the title's data. Not shown: when the store
happened relative to the wait, which is the only thing that decides whether the guard acted.
**Open item, kept with the guard's removal:** with the guard gone, a store of this shape BEFORE the wait shows as a
ring timeout with a fault record whose label holds a guest pointer. If that record ever appears, this is the case
to compare it with; nothing is to be done before.
