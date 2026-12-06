# Kit u6 (exp 0451): the shared swap from kit u1 to build u6's sources

The kit for the top session's swap of the shared builds, in kit u1's format. It holds a build-only chain
(`u451u6chain.sh`), a pins file (`pins0451u6.inc`), a swap (`swap0451u6.sh`) and an undo back to kit u1
(`undo0451u6.sh`). On the box it lives in `~/bc5-work/exp0451/bake0451u6-kit`. `mkkit451u6.py` makes it from kit u1's
own kit and build u6's sources. Every script is kit u1's, with its header replaced and only names changed in the body.
The chain's word check also allows the catcher's word in the normal build (`EXTRA_NORMAL`).

Kit u6 = kit u4 + ow451, the fix of the APR queue race that held the fourth title in its loading (exp 0451's
`RUNS.md`), with its catcher ar451 off in normal and compiled out of lean. Kit u3 (with fl451) is not to be swapped.

**State 2026-12-05 14:15: not built and not to be swapped.** Run u6a reached the loading and ended in a GPU hang (F956);
the top keeps this kit unbuilt until a passing run.

## What changes

Four tree files. Nothing changes in the backend (`BE_CHANGED` is empty; the archive stays `26d34fd0`):

| File | kit u1 | u6 | Tags |
|---|---|---|---|
| `src/libs/bc5LleAgc.cpp` | `3996bf6c` | `958743e5` | el451 (`mkr451k.py`), fr451 v2 (`mkr451r.py`, no fs451), fg451 and nm451 (`mkr451t.py`) |
| `src/libs/libNet.cpp` | `fb749799` | `2ff652aa` | ea451 (`mkr451n.py`; the old three-label table kept under `=0`) |
| `src/graphics/presentation/videoOut.cpp` | `64dbbe93` | `2d5fdec1` | fr451, the VideoOut side (`mkvo451b.py`) |
| `src/libs/libAmpr.cpp` | `b4389ada` | `fdba8bf9` | ow451 and ar451 (`mkap451.py`) |

Each change has its own word, on unless "0", in normal and lean (`EXTRA_GAINED`, 5 words):
- `BC5_0451_EF_LABEL`: a set label completes the EOP flips up to its request.
- `BC5_0451_FLIP_ROOM`: bc5-flipdone submits the deferred flips in order and waits for room. No flip is dropped.
- `BC5_0451_FLIP_GATE`: the title's EOP flip call waits while 16 flips are in flight. 16 is KytyPlus's
  `VIDEO_OUT_FLIP_QUEUE_CAPACITY` (`videoOut.cpp:61`, f266548). TODO(verify): that this is the PS5's depth, and that
  the console holds the call.
- `BC5_0451_NPEA_REAL`: add-ons come from the real `addcont` content.
- `BC5_0451_APR_ONE_OWNER`: with the async APR worker on, a synchronous submit that waits hands its queue to that
  queue's worker and does not start bc5-apr-wait, so one thread alone pops a queue's front. Before, bc5-apr-wait could
  pop the front the worker was running; the worker then popped the next buffer unrun and its label write was lost.

Catchers, normal only, off unless "1" (`EXTRA_NORMAL`): `BC5_0451_NM_CATCH`, which logs the EOP flips that had no
marker; `BC5_0451_AR_CATCH`, which logs an APR buffer's failed command, a front held 2 s and a front popped by
another thread.

## Acceptance

The fourth title ran on u6 itself (`d/priv451u6`, normal `ebd9b978`, lean `795b32da`): runs from u6a in exp
0451's `RUNS.md`. The other three titles are the top's acceptance after the swap.

## B1 (build only)

```
systemd-run --user --unit=x451u6 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0451 \
  --setenv=U451_BUILD_ONLY=1 bash $HOME/bc5-work/exp0451/bake0451u6-kit/u451u6chain.sh
```

## Swap and undo (the top)

```
bash ~/bc5-work/exp0451/bake0451u6-kit/swap0451u6.sh check
DRY_PATHS="<one path per line>" bash ~/bc5-work/exp0451/bake0451u6-kit/swap0451u6.sh swap
bash ~/bc5-work/exp0451/bake0451u6-kit/undo0451u6.sh            # back to kit u1; kit u1's undo only after it
```
