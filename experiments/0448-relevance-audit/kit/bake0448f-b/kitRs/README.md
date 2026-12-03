# Bake 0448f kitRs: kitRr plus a catcher of VA ops sent while a job is in flight (tag vc448)

The unit is kitRr's `14321fd4`. The backend's direct.cpp becomes `cc82c9ba` by `../mkbe448s.py` (`2f24d4d7`) on kitRo's
`73fa94dc`; direct.hpp, policy.cpp and state_stack.cpp are kitRo's. The new word is `BC5_0448_VA_CATCH`, off unless
"1". The backend archive is shared by the normal and the lean build, so the catcher is a word and not a default. It is
a test build.

## Why

kitRr's first-title records (20261203-182835, -183100, -183334) show the same cycle as 181116. The dcb writes the
acb's wait label (+3503 or +3881), then waits at +12586 or +12964 for the label the acb writes at +478.
- The acb got a kernel seq but never reached its hardware queue. `amdgpu_fence_info` in quick.txt has signaled ==
  emitted on both compute rings in use, and their HQDs are empty (PQ_RPTR == WPTR modulo 0x800).
- The later compute jobs on the other ring (#6500, #6503 on queue 32) were held too.

That is a hold for the whole VM, not one job's dependency. F4 is not involved: the acb's wait is kept for the GPU
(`xq_keeps`), so `ho430::at_wait` never sees it ("F4 fences 0", "F10 acb waits 0" in every record).

The kernel mechanism is exp 0443 §33.1 and §33.11 (F918 (3)):
- An UNMAP, a CLEAR, a REPLACE the kernel cannot treat as covered, or a BO freed with its mappings, puts the old
  mapping on `vm->freed`.
- `amdgpu_vm_clear_freed` then syncs to every in-flight job of the VM, and the CS and page-table jobs after it queue
  behind that clear.

`BC5_0439_VA_DEFER=4` and `bc5_vm_nohole=3` (read on this boot) cover most unmaps, but not all.

## What it prints (stderr, with the word)

- One line for each VA op sent while a job of the device is in flight. That is the busy test of va439's log, and the
  same data as `BC5_0439_VA_LOG` without the file. Each line gives:
  - the op as the kernel got it (after VA_DEFER's conversion);
  - monotonic seconds and the range;
  - the BO, flags and rc;
  - the calling line in this direct.cpp (`cc82c9ba`; from the insert before `fn439_va_op` on, its lines are 42 more
    than kitRo's (the include adds 1 at the top too), so compare with this file);
  - the thread's name.
- UNMAP and CLEAR: the first 16 per calling line, then at powers of two. REPLACE: the first 4 per line, then at powers
  of two (mode 4 makes thousands, mostly covered).
- Every 10 s: the counts by op, busy and idle.

What to look for at a hang is an UNMAP or CLEAR (or a REPLACE from an unusual line) after the dcb's submit and before
the acb's. Line 570/573 is the mapping rebuild's CLEAR of a gap, 920/997/1139/1186/1248/1271 are the slot, scratch and
staging unmaps, and 441 is a plain unmap outside a PRT window. These are kitRo's line numbers; in `cc82c9ba` add 42 (for example, 570 becomes 612).

Not caught: a BO freed with mappings still on it. The backend unmaps before it frees, and those unmaps are caught.

## Step 0 and the build

As kitRr's: the unit is `14321fd4` (`../mkr448r.py` on `5879c9fe`). The backend file comes from the kit's
`be-changed/`. B1 with `--unit=x448frs` and `F4448_BUILD_ONLY=1`.

## The kit (made by `../mkfrs.py`, `dce6d483`, from kitRr's files and mkbe448s.py's output)

| File | md5 |
|---|---|
| `frschain.sh` | `33aa2614` (BC: direct.cpp -> cc82c9ba; EXTRA_GAINED adds the word) |
| `pins0448frs.inc` | `4702506e` (PARTS + vc448; BE_CHANGED direct.cpp -> cc82c9ba) |
| `swap0448frs.sh` / `undo0448frs.sh` | `57ce89a2` / `ded0329f` |
| `be-changed/` | direct.cpp `cc82c9ba`; direct.hpp `dcf5184f`, policy.cpp `47882e86`, state_stack.cpp `9a6010af` as kitRo's |

## Laptop check

The new block (`vc448_on`, `vc448_note`) was compiled with VS clang++ `-std=c++20 -Wall -Wextra -Wshadow -Wformat=2
-Werror` against stubs of the busy test and the thread name, and run:
- without the word: no output;
- with it: 40 busy CLEARs from one line printed lines 1-16 and 32, nine busy REPLACEs printed 1-4 and 8, and an idle
  UNMAP printed nothing.

direct.cpp as a whole needs libdrm and was not compiled here; B1 builds it, and the backend tests run with it.
