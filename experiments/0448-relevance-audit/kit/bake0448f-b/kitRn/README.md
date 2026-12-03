# Bake 0448f kitRn: kitRm plus the flip labels on the GPU, every view eager, the offset drops gone, INT_SEL kept

The unit becomes `48b05676` by `../mkr448n.py` (`0311b98c`) on kitRm's `b75b6256`. The backend is kitRm's (ip448,
pm448, rl448; `be-changed/` the same). New words, each on unless "0" (the new behaviour); `=0` gives today's. It is a
test build. Its swap has the shared (k) as its base, with kitRm's two backend files.

## The changes (the unit)

**lf448, `BC5_0448_FLIP_GPU`**:
- The flip labels (`g_labels`, one host page) are mapped for the GPU at their own VA when the device opens
  (`Device::map_userptr`). One stderr line says whether that worked. The sync's revalidation keeps the page.
- The filter then passes the flip markers (RELEASE_MEM to a label), and `xq_label_ok` no longer refuses the labels, so
  a top-level flip-label wait is kept on the GPU (`xq_keeps`) before any host service is reached. That host service is
  fw448, fh448, the ew2439 hold and the forced clear. A piece's flip-label waits are no longer served on the CPU
  (fl439/vl439).
- The soft CP stops writing the labels: the GPU's release writes them.
- VideoOut's clear after the flip's copy stays, as on the console.

If the map fails, the line says so and the host service stays.

**ev448, `BC5_0448_ALL_EAGER`**: every view of guest memory, direct and private (thread stacks too), is eager: imported
whole when it appears. No packet is NOP-ed for an unmapped operand because a lazy or by-data view was not imported yet.
Risk: pinned memory at the first title's GTT wall. Read the memory lines (GTT, MemAvailable) before trusting a run.

**od448, `BC5_0448_NO_DROPS`** (unset or "1": all; "0": none; or letters): the unit's own offset drops go.
- `a`: indirect draws after a CPU wait was given up. Already inert with nb448.
- `d`: a multi-draw with a count over 65536.
- `f`: indirect arguments judged "insane" when read on the CPU.

Kept:
- arguments that are not mapped: the GPU would fault on them, and with ev448 there should be none;
- a compute-form DISPATCH_INDIRECT sent to the GFX ring while MEC indirect is off: the GFX CP would read another layout,
  and with the acb rings it does not happen.
- The inheriting-dispatch drop (exp 0403) only drops in its "skip" mode, which is off.

**ki448, `BC5_0448_KEEP_INT_SEL`**: RELEASE_MEM and EVENT_WRITE_EOP keep their INT_SEL
(`FilterOptions::clear_int_sel` false). The GPU raises the interrupts the guest asked for, as the console's CP does.
amdgpu's EOP handler processes that ring's fences (TODO(verify) on this kernel: no storm and no error in the kernel
log). The title's events still come from the host, so nothing reaches it twice. With it, a buffer whose only change was
INT_SEL is left unchanged by the filter, so ip448 can run it in place.

## Not in this kit: the submitted root in place (part D1)

The unit's chain (ADR 0010) copies every segment, prefix and guest part, into one host buffer. The soft CP's marks, the
kept-wait offsets, the MEC and flat-IB rewrites and the drop offsets all count positions in that buffer. Pointing a
segment at the guest part instead (an INDIRECT_BUFFER from the host root) changes all of that bookkeeping. The CP's
two IB levels also forbid it for a part that calls IBs of its own (it would need a third level). That is a design of
its own: see `side-session-notes/…/next-kit-design-20261203.md`, part D.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frn-kit`)

As kitRl's / kitRm's, then:

```
python3 -I ../mkr448l.py /tmp/unit-rk.cpp /tmp/unit-rl.cpp                          # b75b6256
python3 -I ../mkr448n.py /tmp/unit-rl.cpp new/bc5LleAgc.cpp                         # 48b05676
```

Then B1 with `--unit=x448frn` and `F4448_BUILD_ONLY=1`.

## The kit (made by `../mkfrn.py`, `bda92e83`, from kitRm's files)

| File | md5 |
|---|---|
| `frnchain.sh` | `e08f6807` (UX `48b05676`; BC as kitRm's; EXTRA_GAINED adds the four words) |
| `pins0448frn.inc` | `8b70555b` (PARTS + lf448 + ev448 + od448 + ki448) |
| `swap0448frn.sh` / `undo0448frn.sh` | `10427d07` / `b48c2919` |
| `be-changed/` | kitRm's: direct.cpp `344d2b50`, policy.cpp `47882e86` |

## Laptop check

The words' parsing, compiled against stubs with `-Wall -Wextra -Werror`:
- default: lf, ev, ki on; drops a, d, f gone; e never;
- `BC5_0448_NO_DROPS=0 BC5_0448_FLIP_GPU=0`: lf off, no drop gone;
- `BC5_0448_NO_DROPS=d`: only d gone.

The unit was not compiled as a whole here: B1 builds it.
