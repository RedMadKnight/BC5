# Kit u4 (exp 0451): the shared swap from kit u1 to build u4's sources

The kit for the top session's swap of the shared builds, in kit u1's format. It holds a build-only chain
(`u451u4chain.sh`), a pins file (`pins0451u4.inc`), a swap (`swap0451u4.sh`) and an undo back to kit u1
(`undo0451u4.sh`). On the box it lives in `~/bc5-work/exp0451/bake0451u4-kit`. `mkkit451u4.py` makes it from kit u1's
own kit and build u4's sources. Every script is kit u1's, with its header replaced and only names changed in the body.
The chain's word check also allows the catcher's word in the normal build (`EXTRA_NORMAL`).

Kit u3 (with fl451) is not to be swapped: run s4 hit the title's watchdog sooner. Build u2 (fr451 v2 alone) builds an
unbounded flip backlog. The top's order of 2026-12-05: kit u4 = u2 + fg451, with the nm451 catcher off in normal and
compiled out of lean.

## What changes

Three tree files. Nothing changes in the backend (`BE_CHANGED` is empty; the archive stays `26d34fd0`):

| File | kit u1 | u4 | Tags |
|---|---|---|---|
| `src/libs/bc5LleAgc.cpp` | `3996bf6c` | `958743e5` | el451 (`mkr451k.py`), fr451 v2 (`mkr451r.py`, no fs451), fg451 and nm451 (`mkr451t.py`) |
| `src/libs/libNet.cpp` | `fb749799` | `2ff652aa` | ea451 (`mkr451n.py`; the old three-label table kept under `=0`) |
| `src/graphics/presentation/videoOut.cpp` | `64dbbe93` | `2d5fdec1` | fr451, the VideoOut side (`mkvo451b.py`) |

Each change has its own word, on unless "0", in normal and lean (`EXTRA_GAINED`, 4 words):
- `BC5_0451_EF_LABEL`: a set label completes the EOP flips up to its request.
- `BC5_0451_FLIP_ROOM`: bc5-flipdone submits the deferred flips in order and waits for room. No flip is dropped.
- `BC5_0451_FLIP_GATE`: the title's EOP flip call waits while 16 flips are in flight. 16 is KytyPlus's
  `VIDEO_OUT_FLIP_QUEUE_CAPACITY` (`videoOut.cpp:61`, f266548). TODO(verify): that this is the PS5's depth, and that
  the console holds the call.
- `BC5_0451_NPEA_REAL`: add-ons come from the real `addcont` content.

Catcher, normal only, off unless "1" (`EXTRA_NORMAL`): `BC5_0451_NM_CATCH`, which logs the EOP flips that had no marker.

## Acceptance

The fourth title ran on u4 itself (`d/priv451u4`, normal `a9b07f16`, lean `1bf925c8`): runs u4a, u4b and u4c in exp
0451's `RUNS.md`. The other three titles are the top's acceptance after the swap.

## B1 (build only)

```
systemd-run --user --unit=x451u4 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0451 \
  --setenv=U451_BUILD_ONLY=1 bash $HOME/bc5-work/exp0451/bake0451u4-kit/u451u4chain.sh
```

## Swap and undo (the top)

```
bash ~/bc5-work/exp0451/bake0451u4-kit/swap0451u4.sh check
DRY_PATHS="<one path per line>" bash ~/bc5-work/exp0451/bake0451u4-kit/swap0451u4.sh swap
bash ~/bc5-work/exp0451/bake0451u4-kit/undo0451u4.sh            # back to kit u1; kit u1's undo only after it
```
