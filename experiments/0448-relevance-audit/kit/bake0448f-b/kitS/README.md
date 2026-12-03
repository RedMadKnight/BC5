# Swap kit of build F at patch `a741afe3` (unit `b2d352b5`, tag cs448c)

The shared-build swap of the build the box made from commit 8a908eb6's kit (`d/priv448fb`), made on 2026-12-02 for
the swap before the copy cuts' batches. The later kit in `../kitF` (patch `d5ba4c9b`, tags gw448b and gw448c) is not a
swap candidate: mkf6k.py moved gw448's block out of the lean fence, so its lean build carries the fault record's
wait slots (an atomic slot per named wait, in submit_now, sync_mappings, the import, the chain's flush, soft-CP waits
and the title's kevent wait) and their lines. Correction (same day): `b2d352b5` is not free of gw448 in lean either.
mkf6h's gw448 is in both builds: one game-thread slot in drain, wait_jobs, the ring placement and 5a's waits, and its
fault lines. pp.py with `KYTY_BC5_DIRECT BC5_LEAN` counts 25 gw448 references at `b2d352b5` against 40 at `5cd18639`
(an earlier count without `KYTY_BC5_DIRECT` compared nothing). fm448b's lean line and ex448b's exit lines are in lean
in both. (fm448b's per-flip table is behaviour, not a diagnostic.) This kit is the smoked build with less diagnostic
code in lean, not a lean without it. The lean without F's diagnostic code is `../kitF` from commit 7a797f63 on (patch
`a477f9b3`, tag ln448b), not built yet.

Files: the patch and `pins0448fb.inc` as committed in 8a908eb6; `swap0448fb.sh`, `undo0448fb.sh`, `be-changed/` and
`be-new/` copied from `../kitF` (unchanged since 8a908eb6). Laptop check: the patch applied to the base files
(`9102ff4e` and the other seven `TREE_PINS` olds) gives every `TREE_PINS` new and `TREE_NEW` md5.

An earlier version of this paragraph listed part 1's p109 and vo439 10-s lines and five start echoes as in this
lean. That came from the same wrong count. With the right macros they are out of lean (part 7's slices b and c). What
part 1 does leave in this lean (the quick dump, heads.txt and the exit lines) is listed in `../kitF/README.md` under
tag ln448b.
