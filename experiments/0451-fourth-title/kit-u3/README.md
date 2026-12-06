# Kit u3 (exp 0451): the shared swap from kit u1 to build u3's sources

The kit for the top session's swap of the shared builds, in kit u1's format. It holds a build-only chain
(`u451u3chain.sh`), a pins file (`pins0451u3.inc`), a swap (`swap0451u3.sh`) and an undo back to kit u1
(`undo0451u3.sh`). On the box it lives in `~/bc5-work/exp0451/bake0451u3-kit`. `mkkit451u3.py` makes it from kit u1's
own kit and build u3's sources. Every script is kit u1's, with its header replaced and only names changed in the body.

The top's order of 2026-12-05: u3 (u2 + fl451) is the kit, not u2. The u2 build (`d/priv451u2`, normal `e40942c3`,
lean `0045646d`) stays only as a fallback. It has no kit.

## What changes

Three tree files. Nothing changes in the backend (`BE_CHANGED` is empty; the archive stays `26d34fd0`):

| File | kit u1 | u3 | Tags |
|---|---|---|---|
| `src/libs/bc5LleAgc.cpp` | `3996bf6c` | `87849c4b` | el451 (`mkr451k.py`), fr451 v2 (`mkr451r.py`, no fs451), fl451 (`mkr451s.py`) |
| `src/libs/libNet.cpp` | `fb749799` | `2ff652aa` | ea451 (`mkr451n.py`; the old three-label table kept under `=0`) |
| `src/graphics/presentation/videoOut.cpp` | `64dbbe93` | `2d5fdec1` | fr451, the VideoOut side (`mkvo451b.py`) |

Each change has its own word, on unless "0", in normal and lean (`EXTRA_GAINED`, 4 words):
- `BC5_0451_EF_LABEL`: a set label completes the EOP flips up to its request.
- `BC5_0451_FLIP_ROOM`: bc5-flipdone submits the deferred flips in order and waits for room. No flip is dropped.
- `BC5_0451_FLIP_LAST`: a buffer's label is cleared at the copy of its last queued flip.
- `BC5_0451_NPEA_REAL`: add-ons come from the real `addcont` content.

The catchers of exp 0451 are not in it.

## Acceptance

The fourth title ran on u3 itself (`d/priv451u3`, normal `9d9e2de3`, lean `f12b1a32`): runs s4 and t4 in exp 0451's
`RUNS.md`. The other three titles are the top's acceptance after the swap.

## B1 (build only)

```
systemd-run --user --unit=x451u3 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0451 \
  --setenv=U451_BUILD_ONLY=1 bash $HOME/bc5-work/exp0451/bake0451u3-kit/u451u3chain.sh
```

## Swap and undo (the top)

```
bash ~/bc5-work/exp0451/bake0451u3-kit/swap0451u3.sh check
DRY_PATHS="<one path per line>" bash ~/bc5-work/exp0451/bake0451u3-kit/swap0451u3.sh swap
bash ~/bc5-work/exp0451/bake0451u3-kit/undo0451u3.sh            # back to kit u1; kit u1's undo only after it
```
