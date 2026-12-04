# Bake 0448f kitS2: F3 restored, keyed on the writer's own releases (tag xp448), beside the gate

This kit is on the kitRy swap (2026-12-04 02:28:33):
- tree diff `a9a71ee4`, unit `ef4ade1e`, libAmpr.cpp `23d160b2`;
- export direct.cpp `e8fd65d8`, policy.cpp `4090d4b6`;
- normal `ef4146f7`, lean `550a061e`, archive `4e8e671f`.

It is kitS0 (kitRz's catchers + ex448g) plus one unit change. kitS1's `VA_HOLD` (a backend change) is **not** in it.

## Why

The slot words' race has two faces (RUNS.md, "Today's classes against the history"):

| Face | What happens | Old rows | Held by |
|---|---|---|---|
| Lost 0 | The GPU frees (RELEASE_MEM 0) before the title's CPU re-arm. Then the re-arm hides the 0, and both rings wait. | F262/F263, F866, F946 | the submit gate (F951, `BC5_0448_SUBMIT_GATE`, in kitRy) |
| Stale 0 | A waiter's `== 0` runs before the CPU re-arm and meets the previous frame's 0. The acb then runs indirect dispatches on junk grids and TCP reads junk addresses. | F848, F852, F853, F858, F865; records ri/143842, rx/012521, s1/102341 | F3 (exp 0430, `BC5_DIRECT_XQ_ACQUIRE`), removed in F859 |

F3 preset a label to busy at its writer's submit when the label still held the released value. Its limit (F853, h430C6)
was that it learned its labels from earlier met waits, so a slot it had never learned faulted.

## The change (unit `15924f6a` -> `b23fb4cc`, by `../mkr448s2.py`, `f819ad26`)

**At a guest buffer's submission** (`submit_split`, before any part of it goes to the GPU):
- the buffer's packets are scanned for 64-bit releases of 0: RELEASE_MEM with data_sel 2 and data 0, or WRITE_DATA of
  two zero dwords;
- for each such label that reads 0 now, the host writes 1 first, as a compare-and-swap from 0 (a CPU mark landing at
  that moment stays);
- only the buffer's own release brings the 0 back, which is what the title's CPU mark does on the console.

Nothing is learned. The key is the writer's own packet, so every slot is covered (F853), and no table outlives the
release.

**No preset** (counted, journal in normal builds) when:
- the release is inside a COND_EXEC range;
- the buffer waits on the label before the release;
- a job in flight still writes the label (`g_plw`, including r438's early entries of other slices, but not the
  buffer's own slice);
- a job in flight keeps a GPU wait on the label (ho430's `job_waits`);
- the label is not GPU-mapped.

**At each job's submission** (after the kernel call, beside `ho430::job_submitted`):
- a release of a preset label closes it;
- if the release is not among the job's executed offsets (the filter did not run it), the preset is undone (a
  compare-and-swap from 1 back to 0).

**Normal builds only:**
- a counters line every 60 s: `xp448 (exp 0448): t … presets, undone, released, open; label not 0; refused: …`;
- the first 32 presets and refusals of each kind, then every 1024th;
- with `BC5_0448_SLOT_TRACE=1` and `ZW_RANGE`, each preset (`held 0 at its writer's submission: preset to 1`) and each
  undo in st448's ring. zw448's dump at a fault prints them in order with the CPU arms, the GPU zeros and the gate's
  tickets.

**Lean:** the preset and the undo only.

## What it does not cover

- **F852's order:** the waiter submitted before its writer. Its kept GPU wait is in `job_waits`, so F3' refuses, and
  the stale 0 can still be met. If this build still shows the junk read, the trace says whether the refusal (kind "a
  kept wait in flight") came just before it. That case is the next step.
- **A legitimate early waiter.** A waiter that should pass on the old 0 now waits until the release. This is harmless
  unless the writer itself waits on that waiter. The writer's own waits are refused (above). A wait by another job
  that the writer depends on is not checked: watch for a new mutual wait with a label whose value is 1. No title value
  is 1 in the records so far (the owner values are `0x9076d6d8c` and `0x907616589`).

## The words

| Word | Default | What |
|---|---|---|
| `BC5_0448_XQ_PRESET` | on (`=0` off), lean too | F3': the preset at the writer's submission |
| `BC5_0448_SUBMIT_GATE` | on, as in kitRy | the gate (the lost-0 face) |
| `BC5_0448_SLOT_TRACE=1` + `BC5_0448_ZW_RANGE=0x12004b0000,0x10000` | off, normal only | the slot trace, now with the presets |
| `BC5_0448_WALK_RAW`, `BC5_0448_TITLE_ASSERT`, `BC5_0448_WAIT_TRACE` | as in kitS0 | unchanged |

## Test (the three titles, each stopping at its first failure)

| Title | Bar |
|---|---|
| Second, normal, to the 240-s stop, `SLOT_TRACE=1` + `ZW_RANGE` | no junk-read fault and no F946 in 12 runs. The 60-s line shows presets > 0, and every undo is explained. |
| First, normal and lean | as kitS0 (no change expected: check the presets count) |
| Third, lean | as kitS0 |

A/B, if a failure needs it: `BC5_0448_XQ_PRESET=0` is kitS0.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frs2-kit`)

```
cp ~/src/KytyPlus/src/libs/bc5LleAgc.cpp /tmp/unit-ry.cpp                           # ef4ade1e (the tree's own)
python3 -I ../mkr448s0.py /tmp/unit-ry.cpp /tmp/unit-s0.cpp                          # 15924f6a
python3 -I ../mkr448s2.py /tmp/unit-s0.cpp new/bc5LleAgc.cpp                         # b23fb4cc
cp ~/src/KytyPlus/src/libs/libAmpr.cpp new/libAmpr.cpp                               # 23d160b2 (the tree's own)
python3 -I ../mktree448z.py ~/src/KytyPlus new                                       # kitRz's four files
```

B1 with `--unit=x448frs2` and `F4448_BUILD_ONLY=1`. The chain checks the kit's unit (`b23fb4cc`) and kitRz's four files
by md5. Fill in `NEW_N`, `NEW_L` and `NEW_A`, and `NEW_T` from the swap's check. The swap changes five tree files (the
unit and kitRz's four), and `BE_CHANGED` is empty. The undo goes back to the kitRy swap.

## The kit (made by `../mkfrs2.py`, `fee82334`, from kitS0's files)

| File | md5 |
|---|---|
| `frs2chain.sh` | `036a879c` (UX `b23fb4cc`, U0X `ef4ade1e`; EXTRA_GAINED adds `BC5_0448_XQ_PRESET`) |
| `pins0448frs2.inc` | `508b959d` (PARTS + xp448; TREE_PINS: the unit `ef4ade1e=b23fb4cc` + kitRz's four) |
| `swap0448frs2.sh` / `undo0448frs2.sh` | `b036bf38` / `6fc3aabd` |
| `be-changed/`, `be-new/` | kitS0's (kitRy's) |

## Laptop check

The xp448 block was cut from the generated unit and compiled with VS clang++ `-std=c++20 -Wall -Wextra -Wshadow
-Werror`, both normal and `-DBC5_LEAN`, with stand-ins around it (`g_plw`, ho430's store, the mappings). Then it was
run with the word on and with `=0`:

| Case | Result |
|---|---|
| RELEASE_MEM 64-bit 0 on a label reading 0 | preset to 1; the job ran it: closed |
| the same, the release not in the executed offsets | undone to 0 |
| undo after a CPU mark landed | the mark stays |
| the label holds `0x907616589` | no preset |
| the buffer waits on it before the release / after it | refused / preset |
| inside COND_EXEC / after the range | refused / preset |
| a writer in flight / only the slice's own early entry | refused / preset |
| a kept GPU wait in flight | refused |
| not mapped | refused |
| 32-bit release, 64-bit release of 5 | ignored |
| WRITE_DATA two zero dwords, twice in one buffer | one preset |
| a truncated packet at the end | not read |
| the 60-s line | written (normal only) |
| `BC5_0448_XQ_PRESET=0` | nothing changes |

The whole unit was not compiled here; B1 builds it.
