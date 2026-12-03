# Bake 0448f (l): no remap of live GPU mappings while GPU work runs (tags fz448, mg448)

This bake is an increment on the shared builds of the (k) swap (2026-12-03 00:50:44). Its base:
- tree `6b8f5a1c`, unit `0af37a7e`;
- export `direct.cpp` `9feb714c` and `policy.cpp` `06922dd8`;
- normal `b6edb8c1`, lean `0546b34d`, archive `94c6b49c`.

Only the KytyPlus unit changes: `0af37a7e` -> `39fb0597`, made by `../mkl448.py`. (k)'s kit (`../kitK/`), its keep
directory `~/bc5-work/bake0448fk` and `undo0448fk.sh` stay as they are.

## The first title's early hang on normal (k1NW-003319, k1n2-004826)

Both runs hung at the load, 5 to 7 s after the start.

The kernel's IP dump (devcoredump of 2026-12-03 00:48:45):
- `GRBM_STATUS` `0xa0003028`: GUI_ACTIVE and CP_COHERENCY_BUSY set; CP_BUSY, SPI, SC, PA, GE and TA idle. TODO(verify):
  the bit names, from `gfx_10_1_0_sh_mask.h`.
- Every UTCL status and the GCVM_L2 fault status are 0.
- Every compute HQD had fetched and executed its small acb (RPTR = WPTR, IB_RPTR past its end), but the end-of-pipe
  fences never retired.
- The GFX dcb's last end-of-pipe write that landed is at +163. The one at +183 never retired, and only thread-trace
  markers lie between them.
- So: from one moment on, no end-of-pipe event with its cache action retires, on any queue. No shader runs.

The moment:
- ud434 forced 198 MiB of chunks for a V# in a compute buffer's `COMPUTE_USER_DATA`, at that buffer's submit, while a GFX
  dcb was running (t 4.660 s in k1NW, 6.374 s in k1n2).
- The view is `GpuOnionMemory`, flagged eager (layout-views `E`): every one of those chunks was mapped already.
- The log said "imported (+182.0 MiB)", but `direct_force` counts chunks newly put in the forced set, not imports.
- The forced set grew, so `direct_sync_one` took a full pass at that submit. A full pass may merge neighbouring BOs,
  which moves their GPU mappings, and exp 0432's unmap-nowait (d432) does not drain the jobs that use them.
- Every job submitted before that moment retired; none after it.

The A/B (`BC5_GUARD_K1_FILTER=log`: the force and k1f412's imports off), 2 normal runs on clean boots:
- Neither hung at the load.
- Both hung later, at 87.3 s and 103.1 s, in a different shape: GRBM `0xe5f10028`, with SPI and the shader pipeline
  busy. The dcb's draws between +222 and +1592 never finished, with no page fault.
- This fits shaders reading memory the A/B left unmapped. Under VA_DEFER 4 an unmapped range is PRT pages, which read
  zero with no fault, so a shader can spin. It is a consequence of the A/B, not a third bug.
- The force is needed for chunks that are not mapped, not for mapped ones.

## What changes

- **fz448.** `direct_force` forces only chunks that no BO covers yet (`direct_covered_end == 0`). A mapped chunk adds
  nothing and starts no full pass.
  - ud434 and k1f412 still force what is really missing, so the A/B's later hang (memory left unmapped) does not apply.
  - Their log lines now count real imports.
  - A forced chunk was also kept from the lazy release (30 s under no view). A mapped chunk under an eager view is under
    a view, so it is not cut either way.
- **mg448.** The merge of neighbouring BOs (exp 0066/0167, an optimisation: fewer BOs per submit) runs only when no job
  is in flight (`Device::wait_idle(0)`, a non-blocking check). A busy pass leaves it for a later one; `S.merge_ns` is
  not advanced, so the next pass tries again.
- Both are VA operations the host made up and the PS5 never does.
- A/B words (std::getenv, lean too; off unless "1"):
  - `BC5_0448_FORCE_COVERED=1` forces mapped chunks again (the old count and pass);
  - `BC5_0448_MERGE_BUSY=1` merges while busy again.
- No diagnostic line.
- Not changed: a view the title maps or unmaps is still applied at once (d432, no drain). That is the title's own act,
  on ranges no submitted job should still use.
- Not done, and why: the full form, every chunk of every view mapped when the view appears (`BC5_GUARD_MAP_RULE`), is
  not taken.
  - An import pins memory: a hole of the direct file is populated when its chunk is imported.
  - The first title already pins 12,406 of 13,496 MiB of direct memory at the wall.
  - The same rule ran out of memory on 11-13 (exp 0412 §53-54: PSI full 76 %, a hang under pressure).
  - It is not rerun: the premise (no extra memory) does not hold.

## The kit (copy to `~/bc5-work/exp0448/bake0448fl-kit`)

| File | md5 | What |
|---|---|---|
| `new/bc5LleAgc.cpp` | `39fb0597` | NOT in git (the unit carries text that stays out of the repository): made on the box by `../mkl448.py` (`0df8a4b6`) from the tree's unit `0af37a7e`, step 0 below |
| `be-changed/` | `9feb714c`, `06922dd8`, `9a6010af`, `296772c3` | (k)'s export files, unchanged (the chain checks them) |
| `be-new/include/bc5/` | `8c77f916`, `565f3d80`, `bae0ebee` | unchanged |
| `flchain.sh` | `f6432fd7` | made by `../mkfl.py` (`ccac8750`) from (k)'s `fkchain.sh` `202d4556`; EXTRA_GAINED adds `BC5_0448_FORCE_COVERED` and `BC5_0448_MERGE_BUSY` (the box's B1 stopped without them) |
| `pins0448fl.inc` | `8c5f00c8` | OLD_* = the (k) pins; NEW_N, NEW_L, NEW_A from B1; NEW_T optional |
| `swap0448fl.sh` | `bbb5625a` | (k) -> (l): the unit and the three binaries; keep directory `~/bc5-work/bake0448fl` |
| `undo0448fl.sh` | `e403903f` | (l) -> (k); run it before `undo0448fk.sh` to go back further |

`swap0448fl.sh` and `undo0448fl.sh` are made by `../mkswfl.py` (`a7687236`) from (k)'s pair. They add the tree's unit
(TREE_PINS, kept and replaced like the export's files). The swap prints the new tree diff (NEW_T) for the records. The
series patch and `TREE-DIFF` on main are not regenerated here.

### Box steps (the top's)

0. In the kit directory: `mkdir -p new && python3 -I ../mkl448.py ~/src/KytyPlus/src/libs/bc5LleAgc.cpp
   new/bc5LleAgc.cpp` (copy `mkl448.py` beside the kit's parent, or give its path); it must print `39fb0597`. The script
   refuses any unit but `0af37a7e`.
1. B1: as for (k), with `--unit=x448fl`, `BASE_PINS=<shared() now>`, `F4448_BUILD_ONLY=1`, the kit in
   `~/bc5-work/exp0448/bake0448fl-kit`. Fill NEW_N, NEW_L and NEW_A.
2. The first title on normal, 2 runs on clean boots (the early hang was 2 of 2 on (k)). Then lean, and the second and
   third titles as for (k).
3. `bash swap0448fl.sh check`, then `DRY_PATHS=... bash swap0448fl.sh swap`.

## Checks on the laptop

- The changed lines compiled against stubs with `-Wall -Wextra -Werror` and ran:
  - default: a range over one mapped and one unmapped chunk forces only the unmapped one; no merge while busy; merge
    when idle;
  - with both words: both chunks forced and a merge while busy.
- `flchain.sh` on the stand-in home ((j)'s tree files with the real unit and headers, the export at the (k) state), with
  `F4448_BUILD_ONLY=1`:
  - it passed the refusals and the prep: unit `0af37a7e` -> `39fb0597`, 27 tree files, policy.cpp `06922dd8`;
  - it stopped where expected, at `box439b3.sh`'s shared-state check.
- `swap0448fl.sh` and `undo0448fl.sh` on a stand-in (a git tree with the real unit, dummy binaries):
  - check, swap (unit `39fb0597`, the shortcut check, lock released);
  - check after the swap refuses (the tree is no longer OLD_T);
  - undo restores the unit, the tree diff OLD_T and the binaries.
- `bash -n` on the three scripts; no CR characters.
- Not compiled here as a whole: B1 builds it.
