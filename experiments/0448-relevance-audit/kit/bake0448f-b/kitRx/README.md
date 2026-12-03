# Bake 0448f kitRx: the second title's exit fault (tag ex448f), the kit after the kitRw swap

The unit becomes `789b13db` by `../mkr448x.py` (`77c3ad06`) on kitRw's `ddff9b6c`. The backend is kitRw's (direct.cpp
`5d128188`, policy.cpp `4090d4b6`). Two words, each on unless "0" (std::getenv, lean too): `BC5_0448_EXIT_QUEUED` and
`BC5_0448_EXIT_REAP`. It is a test build, on the kitRw swap.

## The fault (record 20261203-225037, kitRv with REL_L2=0; the exit code is the same in (k))

- **The order at SIGTERM.**
  - 237.762 s: the title hands over dcb #120876. It waits on the GPU at +21970 for `0x12004b6038 == 0` (64 bits), and
    the label holds the title's owner value `0x907616589`.
  - 237.764 s and later: its guest compute queues hold the acbs that zero that set.
  - The exit drain sets its gate (`g_pl_exit`) in between. From then on every `submit_now` blocks for good
    (`pl439_gate`), so bc5-ring never hands those acbs to the kernel and the dcb stands.
- **The teardown (ex448c) released the wrong wait.** It released one "ring head" with a 5-dword job, a 32-bit
  WRITE_DATA, not the dcb's 64-bit wait. Its heads come from pl439's job table, whose done marks lag:
  - the completion queues mark in submission order;
  - pl448r1 reaps only the compute rings, and only when a placement would hold.

  So a ring's oldest "live" job can be one the GPU has finished, and its first wait that reads unmet now (the title
  has armed the label again) is not where any queue stands.
- **That job never reached the hardware either.** Every compute ring reads signaled == emitted. The dcb's fence timed
  out after 2 s, which gave the fault record.
- **Why (k) looked clean.** (k)'s 2 of 2 clean exits are no proof against a race of a few ms at SIGTERM. The code is the
  same there.

## What changes

- **`BC5_0448_EXIT_QUEUED`.**
  - When bc5-ring first sees the flag in a queue, it takes that queue's doorbell value as final. What the queue held up
    to there is still taken and passes the gate (thread-local `t_ex448f_pass`).
  - Nothing written into a queue after that is taken.
  - dcbs the game thread hands over after the flag still stand at the gate, as before.
  - On the console the process's end stops its queues where they are, and what was handed over before runs on.
- **`BC5_0448_EXIT_REAP`.**
  - Each pass of the teardown first marks done every job whose kernel fence has signalled, on every ring, the GFX ring
    too.
  - So a ring head is a job the GPU really holds, and ex448c releases the wait it stands at (its first unmet wait
    from the start of its buffer), 64-bit waits with the 6-dword form.
- **Normal only:** one line at the end of the drain, after ex448's own line. It gives the submissions that passed the
  gate by EXIT_QUEUED and the jobs EXIT_REAP marked done.

Not changed:
- the ex448c release itself (a CPU write plus a WRITE_DATA job on a free compute ring);
- the ladder path (`BC5_0448_EXIT_LADDER=1`);
- the 2-s fence timeout.

Why the release job of 225037 was not emitted is still open. A run with `BC5_0448_VA_CATCH=1` shows whether a VA op
before it held the VM, as in the first title.

## Test

- Second title normal, ended by the harness's SIGTERM at 240 s: 6 runs or more. The exit is a race, so few runs prove
  little. Read both ex448 lines in the play log.
- A/B: `BC5_0448_EXIT_QUEUED=0 BC5_0448_EXIT_REAP=0`.
- First and third titles once each, to see that their exit is unchanged.

## Base: the kitRw swap (2026-12-04 00:07:24)

The chain, the pins, the swap and the undo start from the shared state after kitRw's swap:
- tree diff `5964c74b`, unit `ddff9b6c`, libAmpr.cpp `23d160b2` (sr448, the tree's own now);
- export direct.cpp `5d128188`, policy.cpp `4090d4b6`;
- normal `4cb3efbb`, lean `8ce0a7d8`, archive `0476cf78`.

The swap changes one tree file, the unit `ddff9b6c` -> `789b13db`. `BE_CHANGED` is empty, and the chain's `BC` checks the
export's kitRw files as they are. The undo goes back to the kitRw swap; kitRw's own undo comes only after it.

kitRx's swap script comes from kitRw's after the read-back fix (`0ee54660`): it reads direct.cpp back against
BE_CHANGED's new md5 when the swap replaced it, else `OLD_D` (`5d128188` here).

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frx-kit`)

```
cp ~/src/KytyPlus/src/libs/bc5LleAgc.cpp /tmp/unit-rw.cpp                          # ddff9b6c (the tree's, after the swap)
python3 -I ../mkr448x.py /tmp/unit-rw.cpp new/bc5LleAgc.cpp                         # 789b13db
cp ~/src/KytyPlus/src/libs/libAmpr.cpp new/libAmpr.cpp                              # 23d160b2 (the chain wants it in new/)
```

B1 with `--unit=x448frx` and `F4448_BUILD_ONLY=1`. Fill `NEW_N`, `NEW_L` and `NEW_A` in `pins0448frx.inc`, and `NEW_T`
from the swap's check.

## The kit (made by `../mkfrx.py`, `2cf186fc`, from kitRw's files)

| File | md5 |
|---|---|
| `frxchain.sh` | `7f73f4e2` (UX `789b13db`, U0X `ddff9b6c`; BC: the export's kitRw files as they are; EXTRA_GAINED adds the two words) |
| `pins0448frx.inc` | `95ea7cb1` (PARTS + ex448f; OLD_* the kitRw swap; TREE_PINS the unit only; BE_CHANGED empty) |
| `swap0448frx.sh` / `undo0448frx.sh` | `01a3ffb7` / `f9abf71c` |
| `be-changed/` | kitRw's (the chain checks them against the export, which already holds them) |

## Laptop check

- Every anchor of the converter matched once.
- Declaration order is right: the declarations sit in the first `namespace Direct` block, before bc5-ring's code, and
  the definitions follow `g_pl_exit`.
- The changed parts were not compiled here; B1 builds the unit.
