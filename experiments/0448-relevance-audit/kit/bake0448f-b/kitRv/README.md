# Bake 0448f kitRv: kitRu with nb448's bounds back as the default (tag nb448v)

The unit becomes `ddff9b6c` by `../mkr448v.py` (`c3e1374b`) on kitRu's `1dc205f8`. The backend is kitRu's (direct.cpp
`5d128188`, policy.cpp `47882e86`). It is a swap candidate, made only if the first title still holds with
`BC5_0448_NO_BOUNDS=0` on kitRu (the top's runs of 12-03 night). Otherwise it is kitRu plus this one word change.

## Why

kitRu's re-acceptance broke the second title on normal. Records 20261203-204612 and -210014 show the same shape:
- dcb #114819 waits on the GPU for a label == 0 (64 bits). acb #114818 zeroes it (+2936 for 0x12004b3c38, +5935 for
  0x12004b4438), and its own later wait (+9125) is on a label it zeroed itself (+2801).
- When the record was taken, every such label held a 64-bit stamp (0x907616589 in five labels, 0x9076d6d8c) instead of
  the 0.
- The soft CP wrote none of them (cpuwrites.txt), and no packet in the two buffers writes them.

So the set was armed again, most likely by the title's CPU for its next frame, before the GFX consumer read its 0.

The A/B on kitRu's binary (second title, normal) was every word old: 2 of 3; `BC5_0448_NO_BOUNDS=0` alone: 3 of 3.
- With the bounds, a GFX buffer whose wait is not served goes on after 8 ms (w428), or the wait is dropped.
- Without them, it stands until it is served, long enough for the next frame's arming to land.

The bound hides a race that has to be fixed at its source before "no timed give-up" can come back. That is a later,
separate step (`removal-list-0448.md`).

## What changes

`BC5_0448_NO_BOUNDS` (std::getenv, lean too) now names the bounds to take away:

| Value | Bounds taken away |
|---|---|
| unset or `0` | **none: every bound as in (k) (the new default)** |
| `1` | all, nb448 as in kitRd to kitRu |
| letters | those only |

| Letter | Bound | Where |
|---|---|---|
| `w` | w428's two-ring GFX wait: the 8-ms poll for its writer, and the 8-ms wait after its head split | exp 0428 `SPLIT_LATE=3`, the second title's way-2 path |
| `c` | the 2-ms cycle break of a game-thread GFX wait whose writer's queue waits on this buffer | run 123 |
| `s` | a CPU-served wait's own limit (8 ms on the game's thread, 2 s elsewhere), and the same after its head split | |
| `e` | a marked flip's hold (ew2439, 100 ms) | |
| `l` | a piece's flip-label wait (fl439, 100 ms) | |
| `f` | F10: a label's writer registration and its writers in flight (2 ms each) | |
| `p` | an acb's compute-ring placement (pl448, 2 s) | |
| `i` | waitIdle's wait for the completion queues (2 s) | |

It prints one stderr line at start, in both builds, naming the bounds taken away. nb448's 1-s line (normal) is
unchanged for a bound taken away that holds.

## Which bound the second title needs

The A/B gave all of them back at once, so it does not say which one. My reading of the records: the two hung GFX buffers
wait on labels a compute queue writes. That is w428's two-ring case: with `SPLIT_LATE=3` the wait is polled for its
writer, and after 8 ms the head is split and the wait served for at most 8 ms more. So `w` is the first suspect,
then `c` and `s` (the same path's fallbacks).

To pin it down, use words only on this build (second title, normal, three runs each, one failure rejects):
- `BC5_0448_NO_BOUNDS=w`. If it fails, the w428 bounds are what the second title needs.
- If `w` is clean: `cs`, then `elfpi`.

The first title's hangs never sat on one of these waits (they were kernel-side holds, nr448), so this should not move
it. The top's NO_BOUNDS=0 runs on kitRu are the check.

## Step 0 and the build

As kitRu's, then:

```
python3 -I ../mkr448u.py /tmp/unit-rm.cpp /tmp/unit-ru.cpp                          # 1dc205f8
python3 -I ../mkr448v.py /tmp/unit-ru.cpp new/bc5LleAgc.cpp                         # ddff9b6c
```

B1 with `--unit=x448frv` and `F4448_BUILD_ONLY=1`. Fill `NEW_N`, `NEW_L` and `NEW_A` in `pins0448frv.inc` from it. The
swap and the undo work as kitRu's: base (k), keep directory `~/bc5-work/bake0448frv`. The re-acceptance runs with no
word.

## The kit (made by `../mkfrv.py`, `f0013128`, from kitRu's files)

| File | md5 |
|---|---|
| `frvchain.sh` | `0182acb8` (UX `ddff9b6c`; otherwise kitRu's) |
| `pins0448frv.inc` | `88ab9396` (PARTS + nb448v; TREE_PINS unit -> ddff9b6c) |
| `swap0448frv.sh` / `undo0448frv.sh` | `b9499ff1` / `0d384c25` |
| `be-changed/` | kitRu's: direct.cpp `5d128188`, policy.cpp `47882e86`, direct.hpp `296772c3`, state_stack.cpp `9a6010af` |

## Laptop check

- Every `nb448_on()` call (12) became `nb448_at(<letter>)`. The four identical lines were matched in file order, each
  checked against its own hold text, and the converter checks that no `nb448_on()` is left.
- `nb448_at` was compiled with VS clang++ `-std=c++20 -Wall -Wextra -Wshadow -Werror` and run:
  - unset and `0`: none;
  - `1`: all eight;
  - `w`: w only.
- The whole unit was not compiled here; B1 builds it.
