# Bake 0448f kitS0: the exit teardown's walk without the "above" skip (tag ex448g), with kitRz's catchers

This kit is on the kitRy swap (2026-12-04 02:28:33):
- tree diff `a9a71ee4`, unit `ef4ade1e`, libAmpr.cpp `23d160b2`;
- export direct.cpp `e8fd65d8`, policy.cpp `4090d4b6`;
- normal `ef4146f7`, lean `550a061e`, archive `4e8e671f`.

It is kitRz (the two catchers for the first title's assertion, normal only, off by default) plus one unit change for the
second title's remaining exit fault (F950).

## Why

Record 20261204-020228 (kitRy, second title normal, after the 240-s stop):
- **The exit flag came mid-frame.** The last submission is acb #114525 (11096 dwords, queue 0) at t 238.552 s. The
  exit gate holds the game thread's next submit.
- **The acb stands on the title's slot word.** Its wait at dword 88 is WAIT_REG_MEM64 `== 0` on `0x12004b77c8`, which
  holds the title's owner value `0x9076d6d8c`. The HQD's IB_RPTR is 0x58 = 88, so the CP is on that packet.
- **The teardown (ex448c) released nothing:** "no standing wait found (walk 0)".
  - `pl439_walk` skips an unmet `==`, `>=` or `>` wait when the 32-bit difference to the reference is under 2^31 (the
    "above" rule: a counter taken to have passed). The low 32 bits of `0x9076d6d8c - 0` pass that test.
  - The CP does no such thing: it compares the raw values and stands.
  - pl439e already removed the same skip from the d-walk (LUr1, a word reading 0xdeadbeef). `pl439_walk` kept it.
  - So the drain did not see the ring as blocked, and the 2-s fence timeout fired.

The reading is in the session notes, `exit-fault-020228-reading-20261204.md`.

## The change (unit `ef4ade1e` -> `15924f6a`, by `../mkr448s0.py`, `b26fcd2f`)

`pl439_walk` counts a wait as standing exactly when the CP's compare fails. Its callers:
- the fault record's head lines (a diagnostic);
- the exit teardown (the point of the fix);
- r438's cycle proof in play: a head on an owner word or a wrapped counter now counts as standing there too. That is what
  the CP does, but it is a play-time change, so the word covers it.

## The words

| Word | Default | What |
|---|---|---|
| `BC5_0448_WALK_RAW` | on (`=0` off), lean too | no "above" skip in `pl439_walk` (`=0` brings the skip back) |
| `BC5_0448_TITLE_ASSERT=1` | off, normal only | kitRz's ta448: class names at the first title's `int $0x41` trap |
| `BC5_0448_WAIT_TRACE=<from_s>,<to_s>` | off, normal only | kitRz's wt448: timed-out waits and thread create/join in the window, dumped at a guest exception |

kitRy's and kitRx's words (`SUBMIT_GATE`, `SLOT_TRACE`, `EXIT_QUEUED`, `EXIT_REAP`) and everything below them are
unchanged.

## Test

| Title | Runs | Bar |
|---|---|---|
| Second, normal, to the 240-s stop | 6 or more | no exit fault. If the flag again lands mid-frame, the stderr line `exit teardown … ex448c` shows at least 1 head released. |
| A/B: second, normal, `BC5_0448_WALK_RAW=0` | as needed | the old behaviour, for comparison |
| First, normal and lean; third, lean | each | no change in fps, no hang in play (the cycle proof) |

The first title's assertion runs take `BC5_0448_TITLE_ASSERT=1 BC5_0448_WAIT_TRACE=170,205` on this same build.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frs0-kit`)

```
cp ~/src/KytyPlus/src/libs/bc5LleAgc.cpp /tmp/unit-ry.cpp                           # ef4ade1e (the tree's own)
python3 -I ../mkr448s0.py /tmp/unit-ry.cpp new/bc5LleAgc.cpp                         # 15924f6a
cp ~/src/KytyPlus/src/libs/libAmpr.cpp new/libAmpr.cpp                               # 23d160b2 (the tree's own)
python3 -I ../mktree448z.py ~/src/KytyPlus new                                       # kitRz's four files
```

B1 with `--unit=x448frs0` and `F4448_BUILD_ONLY=1`. The chain copies 29 tree files and checks the kit's unit
(`15924f6a`) and four catcher files by md5. Fill in `NEW_N`, `NEW_L` and `NEW_A`, and `NEW_T` from the swap's check. The
swap changes five tree files (the unit and kitRz's four); BE_CHANGED is empty. The undo goes back to the kitRy swap.

## The kit (made by `../mkfrs0.py`, `7c2b0421`, from kitRz's files)

| File | md5 |
|---|---|
| `frs0chain.sh` | `9c6ff0eb` (UX `15924f6a`, U0X `ef4ade1e`; EXTRA_GAINED adds `BC5_0448_WALK_RAW`) |
| `pins0448frs0.inc` | `5e84092e` (PARTS + ex448g; TREE_PINS: the unit `ef4ade1e=15924f6a` + kitRz's four; OLD_* the kitRy swap) |
| `swap0448frs0.sh` / `undo0448frs0.sh` | `2887c05b` / `b58188e5` |
| `be-changed/`, `be-new/` | kitRy's (the export already holds them) |

## Laptop check

The two words' functions and the changed compare were cut from the generated unit and compiled with VS clang++
`-std=c++20 -Wall -Wextra -Wshadow -Werror`, then run:

| Case | Default | `BC5_0448_WALK_RAW=0` |
|---|---|---|
| `== 0` on `0x9076d6d8c` (the record) | standing | skipped (as before) |
| `== 5` on 5 (met) | not standing | not standing |
| `== 5` on 4 | standing | standing |

The whole unit was not compiled here; B1 builds it.
