# Bake 0448f kitRi: kitRh plus the lost-write catcher (lc448, normal only) and the H2 candidate (lw448)

The unit becomes `8a7e394e` by `../mkr448i.py` (`c53aff69`) on kitRh's `5b6d0514`. New word: `BC5_0448_LOST_WRITES`
(lw448, on unless "0"). With it off the unit behaves as kitRh, plus the catcher in normal. It is a test build. Its swap
has the shared (k) as its base.

## Why (the third title on kitRg normal, record 20261203-132505)

- The GFX ring's head, dcb #8789 (1639 dwords), waits at a piece+22 for `0x20000081c0` == 0x51d. The label reads 0x51c.
- acb #8788 (queue 24) waits for `0x2013172fc0` == 1.
- Neither has a writer in flight.

Both labels are among the 7 writes of compute ring slice 6125 (t 24.8 s) that r438 registered early and that "never
reached the ring" (b438's BUG line). The slice's jobs did not carry them, and acbs are never replayed on the host
(acbs.txt: 0 replays of 112). So no one writes them, and every wait on them stands until the kernel's timeout.

The same BUG line is in 15 earlier records, (k) and (r) included. It is an old bug, not one of kitRf's parts.

## What changes

**lc448** (a catcher, normal only, the first 16 slices). At a slice's end with lost writes, the journal gets:
- the slice, its lost writes, and how many writes its jobs registered for real;
- for each lost write, whether its address is GPU-mapped now;
- each ring part's IB targets: address, size, the part already done, and whether the GPU has it mapped;
- where in those IBs each lost write sits: opcode, size, offset.

This tells a dropped packet (the filter: an unmapped operand) from a target IB NOP-ed or never sent.

**lw448** (`BC5_0448_LOST_WRITES`, the H2 candidate). A label write the GPU cannot do, because its address is not in
the GPU's mappings, is done on the CPU in stream order:
- (a) a lost write of a compute slice whose address is not GPU-mapped is written on the CPU behind the slice's last
  job (`post_on` its completion class), as the acb's RELEASE_MEM would have written it at the job's end;
- (b) a no-marks dcb replay (ro112) no longer skips a guest write whose address is not GPU-mapped. The GPU never got
  that packet, because the filter dropped it, so the replay writes it.

A lost write whose address IS GPU-mapped is left as it is. lc448 says why its packet did not go.

Caution: the hung dcb waits on `0x20000081c0` on the GPU, so that address was GPU-mapped at its submit. (a) may then
not fire for this hang. In that case lc448's lines show the real cause (an IB NOP-ed or never sent).

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448fri-kit`)

As kitRh's README, then:

```
python3 -I ../mkr448h.py /tmp/unit-rg.cpp /tmp/unit-rh.cpp                          # 5b6d0514
python3 -I ../mkr448i.py /tmp/unit-rh.cpp new/bc5LleAgc.cpp                         # 8a7e394e
```

Then B1 with `--unit=x448fri` and `F4448_BUILD_ONLY=1`. One third-title normal run gives the lc448 lines, which are in
the journal (the record's journal-tail).

## The kit (made by `../mkfri.py`, `82713df7`, from kitRh's files)

| File | md5 |
|---|---|
| `frichain.sh` | `74c40a80` (UX `8a7e394e`; EXTRA_GAINED adds `BC5_0448_LOST_WRITES`) |
| `pins0448fri.inc` | `72312c64` (PARTS + lc448 + lw448) |
| `swap0448fri.sh` / `undo0448fri.sh` | `6b0ee25b` / `b919b2f8` |
| `be-changed/`, `be-new/` | (k)'s, unchanged |

Not compiled as a whole here: B1 builds it.
