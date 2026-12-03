# Bake 0448f (r)+eo448 v2+fw448+nb448: every timed bound on the wait path taken away (tag nb448), on the swap form 530aaee6

The maintainer's test of 2026-12-03: take every limit away and see how the system behaves. This step comes after
kitRd (unit `9ba10f63`). The unit becomes `390eed7c` by `../mkr448e.py` (`eff8880a`). It carries everything in kitRd
plus nb448 (`BC5_0448_NO_BOUNDS`). The words:
- `BC5_0448_NO_BOUNDS=0` gives kitRd's behaviour;
- `BC5_0448_FLIP_WAIT=0` gives back the flip-label bound and forced clear;
- `BC5_0448_EOP_ORDER=0` gives back the old EOP delivery.

Each is on unless "0". It is a test build. Its swap has the shared (k) as its base.

## What a bound did, and what it does now

A bound let the work go on as if the wait had been met. On the PS5 the queue would have stood there. With nb448 each
of these waits until its condition holds:

| Where | Bound before | Now |
|---|---|---|
| CPU-served wait of a GFX buffer on the game's thread | 8 ms | until the label satisfies it, or its writer is on a ring (then kept for the GPU, as before) |
| CPU-served wait of an acb, or of a buffer on another thread | 2 s | until the label satisfies it |
| w428's poll for a writer, and its wait after a head split | 8 ms each | until satisfied or kept for the GPU |
| the cycle break ("cycle broken: ... not waited for") | 2 ms, then skipped | gone: a buffer that can be split sends its head first, then waits |
| a marked flip's hold (ew2439) | 100 ms | until the flip is done |
| a flip-label wait in a chained or called piece (fl439) | 100 ms | until the flip is done (fw448 serves the top-level one) |
| F10: a label's writers registered and in flight | 2 ms (then F16/F18's 50 ms) | until they are gone |
| pl448: an acb's compute-ring placement | 2 s | until a ring is free for its queue |
| waitIdle (R3) | 2 s | until the completion queues are empty |

Only the exit drain (`g_pl_exit`) and a wedged device end a wait early.

Kept as they are:
- the exit drain's own bounds (5 s, 3 s);
- the diagnostic arms rr439, ser439 and rb439 (off by default);
- the kernel's GPU timeout (10 s).

## What to look for

A wait that never ends is the finding this test is after: it names a real cycle or a missing writer.
- In the normal build, one line names it when it has held 1 s: "a wait with no bound has held 1 s: <where> (<label or
  queue>)". fw448 has its own line for flip labels.
- In lean it shows as a stall. The box stays up, because the CPU is waiting, not the GPU.

A GPU hang (the kernel's 10 s, fault record) means the bounds were not what hid the bug.

## Step 0 on the box (in the kit directory `~/bc5-work/exp0448/bake0448fre-kit`)

```
mkdir -p new
python3 -I ../mkl448.py ~/src/KytyPlus/src/libs/bc5LleAgc.cpp /tmp/unit-l.cpp       # 39fb0597
python3 -I ../mkr448.py unit /tmp/unit-l.cpp /tmp/unit-r.cpp                        # 3b22e643
python3 -I ../mkr448b.py /tmp/unit-r.cpp /tmp/unit-rb.cpp                           # 530aaee6
python3 -I ../mkr448c.py /tmp/unit-rb.cpp /tmp/unit-rc.cpp                          # c3aca222
python3 -I ../mkr448d.py /tmp/unit-rc.cpp /tmp/unit-rd.cpp                          # 9ba10f63
python3 -I ../mkr448e.py /tmp/unit-rd.cpp new/bc5LleAgc.cpp                         # 390eed7c
python3 -I ../mkr448.py ampr ~/src/KytyPlus/src/libs/libAmpr.cpp new/libAmpr.cpp   # 81b28ae4 -> 23d160b2
```

Then B1 with `--unit=x448fre` and `F4448_BUILD_ONLY=1`.

## The kit (made by `../mkfre.py`, `5ed00417`, from kitRd's files)

| File | md5 |
|---|---|
| `frechain.sh` | `512f386c` (UX `390eed7c`; EXTRA_GAINED adds `BC5_0448_NO_BOUNDS`; directories fre, raw-fre, priv448fre, unit x448fre) |
| `pins0448fre.inc` | `ba4ebdaf` (PARTS + nb448) |
| `swap0448fre.sh` / `undo0448fre.sh` | `9d1127ba` / `0e3f0c3f` (keep directory `~/bc5-work/bake0448fre`; undo goes to (k)) |
| `be-changed/`, `be-new/` | (k)'s, unchanged |

## Laptop check

The edits apply by exact anchors (each counted once). nb448's helper takes kitRd's lean warning fix
(`[[maybe_unused]]`). Not compiled as a whole here: B1 builds it.
