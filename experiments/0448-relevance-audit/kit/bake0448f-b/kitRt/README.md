# Bake 0448f kitRt: kitRs plus no REPLACE that rewrites the kernel's own PTEs (tag nr448)

The unit is kitRr's `14321fd4`. The backend's direct.cpp becomes `449b8bc8` by `../mkbe448t.py` (`344856c0`) on kitRs's
`cc82c9ba`. vc448's catcher is kept, and the other backend files are kitRo's. The new word is `BC5_0448_VA_SAME`. It is
on unless "0", and works only with `BC5_0439_VA_DEFER=4`. It is a test build.

## What the VA_LOG run showed (record 20261203-190249, `va-v1.log`, 415 ops)

`../mkbe448t.py`'s header and the replay below have the details.

- **The cutting ops are all no-ops.** Replaying the log over a model of the kernel's mappings, 48 ops cut an existing
  mapping, and every one is a REPLACE from `va_map`'s "a map over kept unmaps" path (kitRo's line 426). Each has the
  same BO, the same BO offset for its VA and the same flags as the mapping it cuts. That makes 55 no-op MAP/REPLACE
  ops in all, all from that line: the heap's "tail" mapping is re-cut and re-glued at each view import.
- **The last four came while a job was in flight**, at 1400.7195-1400.7886, right after the hung dcb's submit (the
  log's busy flag turns 1 between 1400.687 and 1400.7195). Then nothing more ran.
- **Why such a cut holds the GPU.** At `bc5_vm_nohole=3`, a REPLACE that cuts an old mapping takes the kernel's stock
  path (exp 0443 §33.31; the kernel counts it in `bc5_vm_nohole_remainder`). There, `amdgpu_vm_clear_freed` syncs to
  every in-flight job of the VM, and the CS and page-table jobs after it queue behind that clear (§33.1).
- **The cycle.** The dcb waits on the GPU for the acb's label, and the acb is queued behind the clear, which waits for
  the dcb. That matches kitRr's records: the acb has a seq but is not on its hardware queue, and the other compute ring
  is held too.

## The fix

The backend keeps the kernel's mappings as it set them. For each VA op that returned 0 it records start, end, BO, BO
offset minus VA and flags. PRT pages count as BO 0. A freed BO's entries are dropped (the kernel drops its mappings).

A MAP or REPLACE whose whole range is already mapped by that BO at that offset and those flags is answered 0 without
the ioctl. The kernel's PTEs are already the ones it asks for. The check, the ioctl and the note are one step under
one mutex, taken after va448's.

This is only done with VA_DEFER=4. In that mode no exact-start UNMAP is sent (every unmap is a range REPLACE with PRT
pages), so a kernel mapping that is longer than the pieces BC5 asked for cannot make a later unmap miss.

Replay of `va-v1.log` through the code (laptop stand-in, the generated block itself):
- 55 ops not sent, 6 of them with a job in flight, including all four cuts above;
- afterwards no op that is still sent cuts a mapping (0 cuts, 0 with a job in flight).

## What it prints

- At start, the word's state.
- With `BC5_0448_VA_CATCH=1`, a line at powers of two: the op not sent, its range and line, and the counts with a job
  in flight and idle.
- vc448's lines as in kitRs. A remaining busy UNMAP, CLEAR or cutting REPLACE at a hang is the next lead.

## The run to make

- First title, normal: kitRo's five words `=0`, `BC5_0448_PF=1`, `BC5_0448_VA_CATCH=1`, with this word on.
- The A/B is `BC5_0448_VA_SAME=0`.
- Read `/sys/module/amdgpu/parameters/bc5_vm_nohole_remainder` before and after each run. It should not grow with the
  word on.
- Then the second and third titles as in the acceptance.

## Step 0 and the build

As kitRr's: the unit is `14321fd4`. The backend file comes from the kit's `be-changed/`. B1 with `--unit=x448frt` and
`F4448_BUILD_ONLY=1`.

## The kit (made by `../mkfrt.py`, `a61d6661`, from kitRs's files and mkbe448t.py's output)

| File | md5 |
|---|---|
| `frtchain.sh` | `760e4963` (BC: direct.cpp -> 449b8bc8; EXTRA_GAINED adds the word) |
| `pins0448frt.inc` | `c957ad5d` (PARTS + nr448; BE_CHANGED direct.cpp -> 449b8bc8) |
| `swap0448frt.sh` / `undo0448frt.sh` | `17bebd42` / `d14be184` |
| `be-changed/` | direct.cpp `449b8bc8`; direct.hpp `dcf5184f`, policy.cpp `47882e86`, state_stack.cpp `9a6010af` as kitRo's |

## Laptop check

The new block and the changed part of `fn439_va_op` were cut from the generated direct.cpp and compiled with VS clang++
`-std=c++20 -Wall -Wextra -Wshadow -Wformat=2 -Werror`, with stubs for the ioctl, the busy test and the mode. They were
then run over all 415 ops of `va-v1.log`, with the results above. `nr448_forget` drops a BO's entries.

direct.cpp as a whole needs libdrm and was not compiled here. B1 builds it, and the backend tests run with it.
