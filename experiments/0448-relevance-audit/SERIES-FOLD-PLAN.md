# Plan: fold the shared build's fixes into the patch series on main (exp 0450's restore plan, item 5)

Written 2026-12-04 for the next swap. Nothing here changes what runs: the shared builds stay as their kits made them.

## Why

Since bake 0448d (2026-12-01 16:28) the shared builds change through exp 0448's kit chains (`mk*.py` on the box, patch
`0007-bc5-bake0448f-b.patch` in the kit directory). `backend/kytyplus-patches/series` stops at 0006 (`TREE-DIFF`
`c1472b2d`), and main's `backend/` is not the shared export either. Main reads `backend/src/direct.cpp` `c666fb63`,
`policy.cpp` `e8541e0a` and `include/bc5/direct.hpp` `77523d93`. The export reads `e8fd65d8`, `4090d4b6` and `296772c3`.

So `tools/scripts/fixes-ledger-check.py` checks a source that is not the one the shared build is made from. The rows
of kitRy's fixes stay PENDING:
- L07: `BC5_0448_SUBMIT_GATE`, F951;
- L09: `BC5_0448_VA_SAME` / `VA_HOLD`, F948;
- L10: `BC5_0448_REL_L2`, F949;
- L18: `BC5_0448_EXIT_QUEUED` / `EXIT_REAP`, F950.

The rows of kitS2/kitS3's items are PENDING too: L03, L06, L08, L19, L20.

## When

At the next swap of the shared builds: kitS3's if its runs pass, otherwise kitRy's state as it stands. The fold is made
from the tree as that swap leaves it, so the series reproduces exactly the swapped build's tree diff (the swap's `NEW_T`;
`a9a71ee4` for kitRy).

## Steps

Box steps are reads and a scratch tree, under the top's GO. No build and no swap.

1. **The base.** In a scratch directory on the box, apply `series` (0001 to 0006) to KytyPlus `f266548` with
   `tools/scripts/kytyplus-tree.sh`. Its diff must be `c1472b2d`, as `TREE-DIFF` says.
2. **Patch 0007.** Take `git diff --no-color` of the shared tree (`~/src/KytyPlus`, at the swap's `NEW_T`) against the
   base from step 1. This gives the unit, `libAmpr.cpp`, the kernel files of kitRz/kitS3 (pthread, semaphore,
   eventFlag, eventQueue, runtimeLinker), and the headers the 0448f swap added (`src/bc5/f4p0439.hpp`, `sr0439b.hpp`,
   `sr0439c.hpp`, `tc0439.hpp`, `vf0439.hpp`). Name it `0007-bc5-bake0448f.patch`, and give it the header the earlier
   patches carry (what it holds, by tag, with the F-rows).
3. **Check 0007.** Apply 0001 to 0007 to a fresh `f266548`. The diff md5 must equal the swap's `NEW_T`, and
   `kytyplus-tree.sh check` must pass on the shared tree with the new `TREE-DIFF` line. Any difference stops the fold.
4. **The backend.** Copy the shared export (`~/bc5-work/d19/export/backend`) to a worktree off main, and diff it
   against main's `backend/` both ways.
   - Files that only the export changed: these are the kits' (direct.cpp, policy.cpp, state_stack.cpp, direct.hpp, the
     new headers `cs0439.hpp`, `dk0439.hpp`, `sr0439c.hpp`, kitS3's kMaxNextDeps). They go in.
   - Anything main has that the export lacks (work merged to main after the export was taken): stop and list it. The top
     decides; it is not dropped silently.
   - The backend must still build standalone with its stub host, and its tests must pass (`ctest`, not `--submit`).
5. **The series and the ledger in one commit.** Add 0007 to `series` and its line to `TREE-DIFF`.
   - Move L07, L09, L10 and L18 to ACTIVE.
   - With kitS3 swapped, also move L03, L06, L19 and L20 to ACTIVE. L08 follows its decision rule (RETIRED, or
     `BC5_0450_HOLD_TAIL` next).
   - `fixes-ledger-check.py` must pass with no PENDING row left for them. Run it also with `--tree` on the box's shared
     tree.
6. **Scrub before the commit.**
   - The repository's added-lines check (no home paths, no user name).
   - No game names or title ids in the patch's comments: the unit carries some from older experiments. Each one is
     listed and replaced by "the first/second/third title" in 0007 only. Step 3 is then redone with the scrubbed
     patch, and the scrubbed patch must still reproduce the tree byte for byte. If the shared tree has a game name in
     a comment, the tree itself keeps it until the next bake. The fold then stops and asks.
7. **Publish.** A branch, merged to main; the CI result read after the push. The public repository gets it through
   the scrub export (`scrub.py`), as every change does.

## Done when

- The series on main applies to `f266548` and gives the shared build's tree diff.
- Main's `backend/` is the shared export.
- `fixes-ledger-check.py` passes with every fix of the shared build ACTIVE.
- `tools/scripts/bc5-build.sh` would build the shared build from main alone. It is not run as part of the fold: the
  shared binaries stay the swapped ones.
