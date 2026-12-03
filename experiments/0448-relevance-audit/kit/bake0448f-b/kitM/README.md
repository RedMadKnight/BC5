# Bake 0448f (m) = (l) + dm448: dropped mappings wait for an idle moment (tags fz448, mg448, dm448)

(m) has the same base as (l): the shared (k) of 2026-12-03 00:50:44. (l) was built (normal `6ef278bb`, lean `5c0cc802`,
archive `2b687945`) and run, but not swapped.

What (m) changes:
- the unit, as in (l): `0af37a7e` -> `39fb0597`, made on the box by `../mkl448.py` (see `../kitL/README.md`);
- the backend's `src/direct.cpp`: `9feb714c` -> `22ad1138`, made by `../mkm448.py` (`afa1607f`).

## Why

(l)'s runs of the first title, with no word:
- normal clean;
- normal hang at 50.2 s;
- lean hang at 146.3 s.

No early hang remained. Both later hangs have the early hang's shape in the kernel's IP dump:
- GRBM_STATUS `0xa0003028`: GUI_ACTIVE and CP_COHERENCY_BUSY, every shader block idle;
- no UTCL or VM fault;
- timeouts on gfx_0.0.0, and comp_1.1.0 in the lean run.

The last timing window before the normal hang held a mapping change.

In mode 4 (`BC5_0439_VA_DEFER=4`, the pinned default), `vd439_flush_idle` issued every kept unmap at the next submit,
busy or not, each a REPLACE with PRT pages. On the ten-ring module each covered REPLACE is followed by 0007's KIQ flush
of the VM's VMIDs (`amdgpu_vm_bc5_flush_work`) while the VM's jobs run. A dropped mapping is needed by no job, so it can
wait for an idle moment.

## What changes (dm448)

- In mode 4, the kept unmaps are issued when `vd439_any_busy()` is false (no job of the device in flight on any ring).
- They also go anyway, busy or not, when they cover 64 MiB or more, or when the oldest was kept 2 s ago. Their BOs are
  freed only after the issue, so they hold memory meanwhile, and the first title is at the wall.
- A map over a kept range still issues it at once (`vd439_flush_overlap`, the va439r REPLACE), as before.
- Mode 3 and below are unchanged.
- `BC5_0448_DROP_BUSY=1` (std::getenv, lean too) issues at every submit again: the A/B word.
- No diagnostic line.

## The kit (copy to `~/bc5-work/exp0448/bake0448fm-kit`)

| File | md5 | What |
|---|---|---|
| `new/bc5LleAgc.cpp` | `39fb0597` | not in git; made on the box as for (l): `mkdir -p new && python3 -I ../mkl448.py ~/src/KytyPlus/src/libs/bc5LleAgc.cpp new/bc5LleAgc.cpp` |
| `be-changed/src/direct.cpp` | `22ad1138` | mkm448.py from `9feb714c` |
| `be-changed/` others, `be-new/` | (k)'s | unchanged |
| `fmchain.sh` | `80a4c799` | made by `../mkfm.py` (`1d146a8f`) from (l)'s `flchain.sh` `f6432fd7`. Changes: BC `src/direct.cpp=9feb714c=22ad1138`; EXTRA_GAINED adds `BC5_0448_DROP_BUSY`; own directories fm, raw-fm, priv448fm, unit x448fm |
| `pins0448fm.inc` | `58d773d8` | OLD_* = the (k) pins, TREE_PINS the unit, BE_CHANGED direct.cpp |
| `swap0448fm.sh` | `17346a5b` | (k) -> (m), keep directory `~/bc5-work/bake0448fm` (mkfm.py from (l)'s swap `bbb5625a`; the after-copy OLD_D check removed, since direct.cpp is in BE_CHANGED) |
| `undo0448fm.sh` | `03a97b52` | (m) -> (k), then `undo0448fk.sh` to go further |

## Laptop checks

- dm448's exact lines compiled against stubs (`-Wall -Wextra -Werror`) and ran:
  - busy with 1 MiB kept 0 s ago: held;
  - idle: issued;
  - busy but kept 2.1 s ago: issued;
  - busy with 70 MiB: issued;
  - with `BC5_0448_DROP_BUSY=1`: issued at once.
- `fmchain.sh` prep on the stand-in home: unit `39fb0597`, `be/src/direct.cpp` `22ad1138`, policy.cpp `06922dd8`. It
  stopped at `box439b3.sh`'s shared-state check, as expected.
- `swap0448fm.sh` and `undo0448fm.sh` on a git stand-in:
  - check ok;
  - swap: unit `39fb0597`, direct.cpp `22ad1138`, the shortcut check passed, lock released;
  - undo: (k) restored (unit `0af37a7e`, direct.cpp `9feb714c`, tree diff OLD_T).
- `bash -n` on the three scripts.
- Not compiled here as a whole: B1 builds it.

## The module A/B beside it (no build)

`bc5_vm_nohole` (patches 0006-0008, exp 0443 §33.15 and §33.24):
- 0 is stock;
- 1 is 0006: a covered REPLACE keeps the old BO and its valid PTEs until the update fence;
- 2 is 1 plus 0007's worker flush of the VM's VMIDs through the KIQ;
- 3 is 2 plus 0008's deferral of PTE writes for a new BO that is not resident yet.

No value keeps 0008 without 0007, because 3 is built on 2. The A/B value that removes 0007's flush is **1**, which also
removes 0008's deferral. That is the only way to take the flush out at run time.
