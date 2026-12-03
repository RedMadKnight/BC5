# Bake 0448f (r) = (l) + r1 + r3 + a catcher (tags pl448r1, sr448, th448, rs448; fz448 and mg448 from (l))

Base: the shared (k) of 2026-12-03 00:50:44. (l) was built and run, not swapped. Two tree files change; the export does
not.

## What changes

- **(s) ic448, a host deadlock of the first title (the unit; swap form `530aaee6` = `mkr448b.py` (`33e84cb2`) on the acceptance unit `3b22e643`: the global cap and its bound are gone, the per-ring slot guard stays; `BC5_0448_INFLIGHT_CAP=24` brings exp 0045's cap back for the A/B).**
  - us-20261203-092429's user-space stacks: the title's DrawThread stood in `submit_now`'s **unbounded** wait at exp
    0045's cap of 24 fences in flight. The record said "24 fences pending", while the jobs in flight waited on the GPU for
    labels of work that thread would submit next. game-main waited on the title's own mutex, and every BC5 thread was
    idle. A host-made deadlock: the PS5 has no such cap.
  - Now: the global cap is 256 (`BC5_0448_INFLIGHT_CAP=<n>`, 1-4096), and the wait at it is bounded by 50 ms. Normal
    prints a line at powers of two of the bound being reached.
  - The only real limit stays: the backend's slot pool per ring (32 GFX, 24 per compute ring; a full pool gives
    -EBUSY). The submit waits while its own ring has that many fences queued and not retired (`g_ic_ring`, counted at
    `cq_push` by the job's ring and at retirement). The old global 24 had kept every ring under its pool.
  - `BC5_0448_INFLIGHT_BOUND=0` drops the bound and the per-ring wait. With `BC5_0448_INFLIGHT_CAP=24` this is the old
    behaviour.
- **r1 (pl448r1, the unit).** pl439 takes its done marks from the kernel's fences whenever a placement would hold. Until
  now this happened only with `BC5_0448_PL_QUEUE=1`.
  - pl439's done marks come from the completion-queue thread, which waits for its jobs in submission order. With one
    completion queue for every ring (CQ_ONE, the default since (d)), a job standing on the GPU freezes the done marks of
    every later job.
  - p448b (the first title, 08:23): the kernel's fences show every compute job finished but one, while pl439's table
    still held the 57-dword acbs of rings 1-6 in flight.
  - Queue 40's acb carries a wait, so it is placed only on a ring with no other queue's job. It stayed "reserved, not
    yet recorded".
  - pl448r's reap marks done the oldest unfinished job of each ring whose kernel fence has signalled, ring by ring, and
    only when a placement would hold.
  - History: the reap ran before only in bake (f), together with pl448f2's run-based queue hold, and the third title
    broke there (za-SW1-210807). (g) took both out. This bake has the reap alone; the hold form (r2) stays out.
  - `BC5_0448_PL_REAP=0` (std::getenv; lean too) gives the old done marks.
- **r3 (sr448, libAmpr.cpp).** An APR file read that comes back short is read again, up to 3 times.
  - A read still short and not at the end of the file returns `KERNEL_ERROR_EIO`, instead of OK with stale bytes.
    AnyPS5's Apr.cpp `_readFile` treats a short read as an error.
  - A short read that ends at the end of the file stays OK: the file holds no more.
  - The case behind it is za-SW1-082138: "SHORT read ... size 0xc0000 got 0x20000", then the title's own code faulted on
    a null pointer.
  - `BC5_0448_SHORT_READ=0` (std::getenv; lean too) gives the old OK.
  - A line is printed when an error is returned, in both builds, because it is an error path.
- **The catcher (normal only).**
  - th448b (added 12-03 09:2x, the unit `530aaee6`): FIRST every thread's user-space stack (`sudo -n timeout 3 eu-stack -p PID`) into quick.txt, while the threads still stand where they waited; then the hang helper; then the kernel stacks. The spawner's limit is 8 s (was 4).
  - th448: the fault record's hang-helper call is followed, in the same quick.txt, by every emulator thread's tid, name,
    wchan and kernel stack. It uses `sudo -n /usr/bin/sh` as the helper does, and the record's spawner as before.
  - rs448: heads.txt prints how long ago each reserved queue was placed. The time is kept in both builds; lean writes no
    heads.
- **From (l), unchanged and each with its word:** fz448 (`BC5_0448_FORCE_COVERED=1` restores the old behaviour) and
  mg448 (`BC5_0448_MERGE_BUSY=1` restores it). The (k)-vs-(l) lean result sets their defaults with no rebuild.

## Step 0 on the box (the kit's new/ is not in git)

Copy `mkl448.py` and `mkr448.py` to `~/bc5-work/exp0448/`, and kitR to `~/bc5-work/exp0448/bake0448fr-kit/`. Then, in the
kit directory:
```
mkdir -p new
python3 -I ../mkl448.py ~/src/KytyPlus/src/libs/bc5LleAgc.cpp /tmp/unit-l.cpp
python3 -I ../mkr448.py unit /tmp/unit-l.cpp /tmp/unit-r.cpp
python3 -I ../mkr448b.py /tmp/unit-r.cpp new/bc5LleAgc.cpp
python3 -I ../mkr448.py ampr ~/src/KytyPlus/src/libs/libAmpr.cpp new/libAmpr.cpp
```
- The first command must print `39fb0597`, the second `3b22e643` and the third `530aaee6`.
- The third prints `in <md5>` and the output md5. Put both into `pins0448fr.inc`'s TREE_PINS (`src/libs/libAmpr.cpp=<in>=<out>`).
- mkr448.py stops with an assertion if the tree's libAmpr.cpp does not hold the anchor, which is exp 0415's posix block as
  patch 0001 has it.

Then B1 as before: `--unit=x448fr`, `F4448_BUILD_ONLY=1`, `BASE_PINS=<shared() now>`. Fill NEW_N, NEW_L and NEW_A.

## The kit

| File | md5 |
|---|---|
| `../mkr448.py` | `3f3f6148` |
| `../mkfr.py` (makes the three scripts from kitL's) | `9e5348e9` |
| `frchain.sh` | `08ec805b` (EXTRA_GAINED adds `BC5_0448_PL_REAP BC5_0448_SHORT_READ`; directories fr, raw-fr, priv448fr) |
| `pins0448fr.inc` | `fc3cb500` (TREE_PINS: the unit and libAmpr.cpp `81b28ae4` -> `23d160b2`, read on the box) |
| `swap0448fr.sh` / `undo0448fr.sh` | `a5530d05` / `6790fd53` (keep directory `~/bc5-work/bake0448fr`; undo goes to (k)) |
| `be-changed/`, `be-new/` | (k)'s, unchanged |

## Laptop checks

- `mkr448.py unit` on the (l) unit gives `3b22e643`, and `mkr448b.py` on that gives `530aaee6`.
- The catcher's shell command, generated by the same C++ string code, ran on a fake task tree and listed each thread's
  name, wchan and stack.
- r3, stand-in and stub test:
  - the patched block was applied to a stand-in made from patch 0001's exact lines, then compiled against stubs with
    `-Wall -Wextra -Werror`;
  - short, then complete on the 3rd call: OK with all bytes;
  - always short with the file larger: `KERNEL_ERROR_EIO` and the line;
  - always short at the end of a 128-KiB file: OK.
- `frchain.sh` prep on the stand-in home: unit `530aaee6`, libAmpr.cpp from the kit, 27 files. It stopped at
  `box439b3.sh`'s shared-state check, as expected.
- `swap0448fr.sh` / `undo0448fr.sh` on a git stand-in with both tree files: check ok; swap (both files, lock released);
  undo back to (k).
- Not compiled here as a whole: B1 builds it. r1's reap is the (f) code unchanged (`pl448_reap_locked`); only when it
  runs changes.
