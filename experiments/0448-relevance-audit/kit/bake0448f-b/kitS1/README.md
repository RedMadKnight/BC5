# Bake 0448f kitS1: kept unmaps go only when nothing of the VM is in flight (tag va448h), on kitS0

This kit is on the kitRy swap (2026-12-04 02:28:33):
- tree diff `a9a71ee4`, unit `ef4ade1e`, libAmpr.cpp `23d160b2`;
- export direct.cpp `e8fd65d8`, policy.cpp `4090d4b6`;
- normal `ef4146f7`, lean `550a061e`, archive `4e8e671f`.

It is kitS0 (ex448g, and kitRz's two catchers) plus one backend change. Everything of kitS0 stays, `SLOT_TRACE`
included, so a class M hang (F946 on the GPU) can still be caught with its trace on this build.

## Why

The slot-trace series on kitS0 (`notes/e448/nb448/st/`, records 20261204-090603, -091321, -091459) has a class of early
faults (class E) that is not F946 on the GPU:
- One half of the title's slot pair is on the GPU, standing on a slot word. The other half, the job that writes the 0,
  has a kernel sequence number but its fence is never emitted: the kernel's scheduler holds it.
- Later jobs with no waits at all, on other rings, are held too. The kernel holds everything after the running half.
- Each record has a mapping change between the two halves (091459: 1971 mappings, then 1973, "unmapped 1"; 090603: 8341,
  then 8345; 091321: "unmapped 5" shortly before).

The source is in the backend. With `BC5_0439_VA_DEFER=4` (the shared setting) every GPU unmap is kept and goes to the
kernel at the next submit, whatever is in flight, as a REPLACE with PRT pages. At the module's nohole 3, a REPLACE
over a native old BO, an UNMAP and a CLEAR take the stock clear (exp 0443 §33.53.2). Its page-table job waits for every
job of the VM in flight, and every later submission waits behind it. When one of those jobs stands on a label that the
submission being made would write, nothing moves until the 10-s timeout. That is §31's cycle of exp 0443, here through
the kept unmaps.

The console has no such wait: unmapping never holds the title's next submission.

## The change (direct.cpp `e8fd65d8` -> `4fbc910e`, by `../mkbe448s1.py`, `58c14a4c`)

With mode 3 or 4 and `BC5_0448_VA_HOLD` on:
- A kept unmap stays kept at an ordinary submit. Nothing goes to the kernel there.
- At the start of a submit, if unmaps are waiting, the submit tries for `flight_mu` (exclusive), then takes the device
  mutex, as va448s's sweep does. If it gets them and no job of the VM is in flight on the GFX ring or on any compute
  ring, the kept unmaps go out then, before that submit's own kernel call. The clear has nothing to wait for.
- The BOs whose frees waited on those unmaps are freed with them (unchanged).
- The order comes from the fences. There is no time bound.
- A map over a kept range is still mode 3's single REPLACE, unchanged.

What it does not cover: a REPLACE in a map over a kept range whose old BO is native, a PRT-window unmap (issued at
once, as before), the scratch growth path, and a BO freed with live mappings. These are the other "yes" rows of
§33.53.2. `BC5_0448_VA_CATCH=1` (vc448, in the export since `../mkbe448s.py`) reports each VA op sent while a job is in flight,
with its line in direct.cpp. That is the catcher for whatever is left.

**This is not mode 2 again.** Mode 2 (11-26, arms B-D) kept plain unmaps while any ring was busy, but issued a kept
unmap at once when a new mapping overlapped it, and that overlap was the cycle (exp 0439 README, "What does not break
it"). Here the overlap is mode 3's REPLACE, which does not issue the old unmap. Also new since then: the ten pinned
rings, the gate, nr448 and the va448s sweep. The sweep already clears only at a submit with nothing in flight, and those
moments occur in play.

**The cost to watch.** Kept unmaps wait longer, so their BOs are freed later. The stderr line (below) gives the most
waiting and the bytes kept between two releases. The first title is at the memory wall, so read its line.

## The words

| Word | Default | What |
|---|---|---|
| `BC5_0448_VA_HOLD` | on (`=0` off); only with `BC5_0439_VA_DEFER` 3 or 4; lean too | kept unmaps go only at a submit with no job of the VM in flight (`=0`: at every submit, as before) |
| `BC5_0448_VA_CATCH=1` | off | vc448: every VA op sent while a job is in flight, with its direct.cpp line |
| `BC5_0448_SLOT_TRACE`, `BC5_0448_ZW_RANGE` | off | kitRy's slot trace, unchanged |
| `BC5_0448_WALK_RAW`, `BC5_0448_TITLE_ASSERT`, `BC5_0448_WAIT_TRACE` | as kitS0 | unchanged |

Stderr says `BC5_0448_VA_HOLD on` or `off` once, at its first use. Each release up to 8, then at each power of two,
writes:
`exp 0448 (tag va448h): N kept unmaps (X MiB) go at a submit with no job of the VM in flight, after S submits that kept them; …`

## Test

| Title | Runs | Bar |
|---|---|---|
| Second, normal, from a cold start (class E lives in the first 15 s and at loads), `BC5_0448_VA_CATCH=1` | 12 | 0 class E faults. Any class M fault: rerun with `BC5_0448_SLOT_TRACE=1 BC5_0448_ZW_RANGE=0x12004b0000,0x10000` to get its trace. The va448h lines show releases through the run (not only at the start). |
| Second, normal, `BC5_0448_SLOT_TRACE=1 BC5_0448_ZW_RANGE=0x12004b0000,0x10000` | until a hang | class M with its order (the open question) |
| A/B: second, normal, `BC5_0448_VA_HOLD=0` | as needed | the old behaviour |
| First, normal and lean; third, lean | each | no hang, no fps loss; the first title's "at most … MiB kept" stays small against its memory |

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frs1-kit`)

As kitS0:

```
cp ~/src/KytyPlus/src/libs/bc5LleAgc.cpp /tmp/unit-ry.cpp                           # ef4ade1e (the tree's own)
python3 -I ../mkr448s0.py /tmp/unit-ry.cpp new/bc5LleAgc.cpp                         # 15924f6a
cp ~/src/KytyPlus/src/libs/libAmpr.cpp new/libAmpr.cpp                               # 23d160b2 (the tree's own)
python3 -I ../mktree448z.py ~/src/KytyPlus new                                       # kitRz's four files
```

B1 with `--unit=x448frs1` and `F4448_BUILD_ONLY=1`. The chain takes direct.cpp `4fbc910e` from `be-changed/` (it checks
the export's `e8fd65d8` first) and runs the backend tests. Fill in `NEW_N`, `NEW_L` and `NEW_A`, and `NEW_T` from the
swap's check. The swap changes five tree files (the unit and kitRz's four) and the export's direct.cpp. The undo goes
back to the kitRy swap.

## The kit (made by `../mkfrs1.py`, `92814e83`, from kitS0's files)

| File | md5 |
|---|---|
| `frs1chain.sh` | `0e1149eb` (BC: direct.cpp `e8fd65d8=4fbc910e`; EXTRA_GAINED adds `BC5_0448_VA_HOLD`) |
| `pins0448frs1.inc` | `5409fa0f` (PARTS + va448h; BE_CHANGED `src/direct.cpp=e8fd65d8=4fbc910e`; TREE_PINS as kitS0) |
| `swap0448frs1.sh` / `undo0448frs1.sh` | `2e42799e` / `b4ae92bf` |
| `be-changed/src/direct.cpp` | `4fbc910e`; the other be-changed and be-new files are kitS0's |

## Laptop check

The changed parts of direct.cpp were cut from the generated file: the word, `va_map`, `vd439_flush_idle`, `va_unmap`,
`vd439_free` and the submit's release block. They were compiled with VS clang++ `-std=c++20 -Wall -Wextra -Wshadow
-Werror` against stubs of the VA ioctl, the BO free and the busy test, then run:

| Case | Mode 4, default | Mode 4, `=0` | Mode 3, default |
|---|---|---|---|
| two unmaps and a deferred free, two submits with a job in flight | nothing sent, 2 kept | sent at the first submit, with the free | nothing sent, 2 kept |
| then a submit with nothing in flight | the 2 unmaps, then the free | nothing left | as mode 4 |
| an unmap, then a map wholly over it, while busy | one REPLACE, nothing kept | the same | the same |

The stubs do not convert ops as `fn439_va_op` does in mode 4, so they show UNMAPs where the kernel gets PRT REPLACEs.
The whole file was not compiled here; B1 builds it.
