# kitS8: kitS7 with no hold that a job on the GPU waits on (tag wf450c, exp 0450)

Made by `../mkfrs8.py` from kitS7 (chain `1112e7d2`, pins `fb1e6e2c`). The new unit comes from `../mkr450h.py`
(`1541d432 -> 0f294bee`). There is no new word: `BC5_0450_WRITER_FIRST` is as in kitS6 (`../kitS6/README.md`), on
unless "0", lean too. Everything else is kitS7's.

## Why: kitS7's first-title failure (12-04, record 20261204-153421)

First title, lean, run 2 (za-SW1-153116), `BC5_0450_WRITER_FIRST=1`:

- at 180.5 s only compute rings 1.1.0 and 1.2.0 timed out; both resets succeeded; no GFX timeout, no page fault;
- the last MangoHud frame was at 174.3 s (clean runs reach about 190 s), with frame times up to 5402 ms before it: a
  mid-game hang, not the exit;
- devcoredump 153431: VMID 7, pipe 2 queue 0 sits in its IB at dword `0x93`, its header dump cycling `c0079300`
  (WAIT_REG_MEM64): a compute job of the title polls a label;
- MemAvailable 484 MiB, full memory pressure about 5 %: the run was at the memory wall (F941).

The same binaries with `BC5_0450_WRITER_FIRST=0` ran 4/4 clean, with GPU-idle stalls up to 18.9 s that recovered
(F941's stalls, on every kit since 12-03). Lean writes no journal, so the record names no label. kitS7's rules allow
one way a hold becomes the thing the GPU waits for:

- a compute job already on the GPU waits (a kept wait, unmet) on a label written by the held dcb itself, or by a job
  of the same submit call that F951's gate keeps back until the call returns;
- the hold keeps both off the GPU, and the call cannot return while its dcb is held;
- rule 5 (two bc5-ring passes and no taken writer) ends such a hold only when bc5-ring keeps passing; at the memory
  wall a stall of many seconds stretches the hold past the kernel's 10-s timeout of the waiting compute ring.

This is a hypothesis from the unit, not a line in a record. The change removes the possibility; it adds no time bound.

## The change (`mkr450h.py`)

The rule: a writer-first hold must never be what a job on the GPU waits for. On the PS5 the dcb would already be in
its queue; a GPU waiter on its writes would see them in order.

- Every submitted job's kept waits (WAIT_REG_MEM `0x3c` or `0x93` on memory, at the offsets xq439 keeps) are recorded
  with the job's seq and ring (`g_wf450_kept`, under `g_plw_mutex`), and dropped when the job completes
  (`forget_label_writes`).
- The jobs a game-thread submit call sends under F951's open ticket are noted per thread (`t_gated`); a closed or new
  ticket clears them.
- At a hold, the labels the dcb writes are read from its root and every chained or called piece (opcodes 0x37 to memory,
  0x49, 0x47 and 0x1e, read as submit_split's `written` reads them), together with the gated jobs' registered writes.
- If a recorded wait is unmet, its label mapped, and the label is in that set, the dcb is not held (the old order,
  before `chain_flush`). During a hold the same check runs every poll period; a match ends the hold (release 6, "a job
  on the GPU waits on it").

Both builds record and check; the line is normal only.

## The catcher (normal only)

Each refusal and each release 6 writes one journal line (the first 32, then every 4096th):

```
wf450c (exp 0450): dcb not held|released at its wait on 0x<label>: job #<seq> on the GPU waits on 0x<label>, which this dcb or its call's gated jobs write (<n> refused so far)
```

The `wf450` hold line gains the count "a GPU waiter". Read both in every normal run, even a clean one: a refusal says
how often kitS7's order could have stood in the GPU's way.

## Laptop check

A stand-in test with the generated struct and namespace cut from the unit and stub surroundings. VS clang++
`-std=c++20 -Wall -Wextra -Wshadow -Werror`, normal and `-DBC5_LEAN`: both pass. It covers:

- kitS7's seven cases unchanged (met, acb, met later, writer submitted, no writer, cycle, exit);
- `collect_kept` reads memory waits only, at the given offsets;
- a refusal when the dcb's root writes the waiter's label, and when only a called piece does;
- no refusal once the waiter is met or its job is forgotten;
- release 6 when the waiter appears during the hold;
- a refusal through a gated job's registered write, and none once the call's ticket is closed;
- the record trims at 8192 entries.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frs8-kit`)

Run kitS7's step 0 into this kit's `new/` (it ends with `mkr450g.py`), then:

```
python3 -I ../mkr450h.py new/bc5LleAgc.cpp /tmp/unit-s10.cpp && mv /tmp/unit-s10.cpp new/bc5LleAgc.cpp   # 1541d432 -> 0f294bee
```

Then B1 with `--unit=x448frs8` and `F4448_BUILD_ONLY=1`, into `d/priv448frs8`. The unit's pin is `ef4ade1e=0f294bee`.

| File | md5 |
|---|---|
| `../mkr450h.py` | `af7053d7` |
| `frs8chain.sh` | `320d66e0` (UX `0f294bee`) |
| `pins0448frs8.inc` | `6ddee4d3` (PARTS + wf450c; TREE_PINS unit `ef4ade1e=0f294bee`) |
| `swap0448frs8.sh` / `undo0448frs8.sh` | `9a5fe0dd` / `f7cb7f5e` (kitS7's, names frs8) |
| `be-changed/`, `be-new/` | kitS7's |

## Test (the top's acceptance)

Each title stops at its first failure.

1. **First title:** lean x4 and normal x2, `BC5_0450_WRITER_FIRST` on. A compute-only timeout like 153421 on lean is
   the open question; a normal run's `wf450c` lines say whether a GPU waiter on a held dcb occurs in this title.
2. **Second title:** normal x6 (tracepoints as in kitS6), then lean x2.
3. **Third title:** normal, then lean.

The memory-wall stalls (F941) are expected on the first title's lean runs and are not this kit's failure; a ring
timeout is.
