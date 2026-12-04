# kitS7: kitS6 with the writer-first hold keeping the submit gate closed (tag wf450b, exp 0450)

Made by `../mkfrs7.py` from kitS6 (chain `de208221`, pins `f07cabed`). The new unit comes from `../mkr450g.py`
(`e254ab8a -> 1541d432`). There is no new word: `BC5_0450_WRITER_FIRST` is as in kitS6 (`../kitS6/README.md`).
Everything else is kitS6's.

## kitS6's acceptance (12-04, normal e08bdaba, lean f4d4477c; not swapped)

- **Second title, normal, 4 runs with tracepoints:** no early hang (L09/L23's class) in 4 runs. Run 3
  (zs-NW1-143054) presented to its end with exit 0. At the stop, compute ring 1.1.0 timed out and its reset succeeded
  (14:35:06): the exit class, F950. Its trace was lost.
- **First title:**
  - normal 2/2;
  - lean run 1 clean at 59.47 fps;
  - lean run 2 (za-SW1-145921, record 20261204-150029, 62.6 s) took the box down.
    - The kernel: at 15:00:27 a gfxhub page fault in **kwin_wayland's** VM (vmid 7, pasid 11), CPG, address
      `0x800000003000`, status `0x00700C30`.
    - At 15:00:37 gfx_0.0.0 timed out on kwin's job and the ring reset failed (gpu-watch reboot).
    - The devcoredump (20261204-150038) has the GFX CP in kwin's IB (IB1 `0x800100299900`).
    - No F-row has this fingerprint (grep of `800000003000`, `0x00700C30` with CPG, `kwin_wayland`). The first
      title's lean box-down was already open on kitRw (lean 1/2); its cause is not known.
- **Third title, lean:** a hang at 34.2 s (record 20261204-150238, exit 86; the record's "0x0, status 0" means a
  timeout with no page fault).
  - At 15:02:46, gfx_0.0.0, comp_1.2.0 and comp_1.1.0 timed out together (bc5-ring's thread named). All three resets
    succeeded.
  - The devcoredump (20261204-150247): the GFX ring's RPTR equals its WPTR, with IB1 at `0x1012000059c0` in the
    emulator's VM. Compute queue 1.1.0 (VMID 5) is inside an IB (IB_RPTR `0x4b`), its header dump cycling on
    `c0053c00`: WAIT_REG_MEM, the CP polling a wait. The F946 shape, ring heads waiting on each other, with no label
    named: lean writes no journal.
  - kitRy and kitS5 ran this title clean (one run each).

## What kitS6's hold did wrong (read in the unit, not seen in a record)

kitS6's hold started with `sg448_hold_point()`. That opens the submit gate of F951 (`BC5_0448_SUBMIT_GATE`).

The gate lets a game-thread submit call's GPU work start only once the call has returned, or at the call's first
CPU-served wait. A dcb wait that xq439 keeps for the GPU was never such a point. So every kitS6 hold let the call's
earlier work start on the GPU while the call was still open, as without F951. That is the slot handshake's race
(F946): the title re-arms a slot from the CPU after the submit call, and the GPU must not end the dcb first.

Each hold opened the gate, in every title that reaches one. The third title's three-ring hang has F946's shape.
Lean cannot say whether a hold came before it. The fix removes the one step in the hold that changes what the GPU
sees before the call returns.

## The change (`mkr450g.py`)

The hold no longer calls `sg448_hold_point()`. The thread's held chain still goes to the kernel first
(`chain_flush`), so its label writes are registered: a wait on one of them is released at once by rule 2 (a
submitted writer). Its jobs stay behind the gate until the call returns, as at any other point of the call.

No deadlock: the hold ends when a writer is submitted, not when it runs. When the writer's submit itself depends on
the gated work (bc5-ring leaves an acb in its queue until a label that work writes is met), the hold ends by rule 3
(that label is written before the wait in this dcb) or by rule 5 (two bc5-ring passes and no taken writer).

Laptop check: kitS6's stand-in test, with the hold-point count expected 0 instead of 1. VS clang++ `-std=c++20 -Wall
-Wextra -Wshadow -Werror`, normal and `-DBC5_LEAN`: both pass.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frs7-kit`)

Run kitS6's step 0 into this kit's `new/` (it ends with `mkr450f.py`), then:

```
python3 -I ../mkr450g.py new/bc5LleAgc.cpp /tmp/unit-s9.cpp && mv /tmp/unit-s9.cpp new/bc5LleAgc.cpp   # e254ab8a -> 1541d432
```

Then B1 with `--unit=x448frs7` and `F4448_BUILD_ONLY=1`, into `d/priv448frs7`. The unit's pin is `ef4ade1e=1541d432`.

| File | md5 |
|---|---|
| `frs7chain.sh` | `1112e7d2` (UX `1541d432`) |
| `pins0448frs7.inc` | `fb1e6e2c` (PARTS + wf450b; TREE_PINS unit `ef4ade1e=1541d432`) |
| `swap0448frs7.sh` / `undo0448frs7.sh` | `0c496e84` / `623b2670` (kitS6's, names frs7) |
| `be-changed/`, `be-new/` | kitS6's |

## Test

As kitS6's: each title to its first failure, and `BC5_0448_TITLE_ASSERT=1` on the first title's normal runs. The
second title's normal runs keep the tracepoints (kitS6 README).

Order:
1. **Third title, normal first.** Its `wf450` lines say how often a hold happens there and how each ends. Then lean.
2. **First title, lean,** at least 3 runs: the box-down is the open question. With `BC5_0450_WRITER_FIRST=0` on the
   same binaries if it comes again; kitRw had it without any wf450.
3. **Second title, normal and lean.**

Read the `wf450` lines of every normal run, even a clean one.
