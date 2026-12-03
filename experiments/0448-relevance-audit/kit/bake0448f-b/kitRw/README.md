# Bake 0448f kitRw: kitRv with release data to memory again by default (tag rl448w)

The backend's policy.cpp becomes `4090d4b6` by `../mkbe448w.py` (`505a927e`) on kitRm's `47882e86`. The unit is kitRv's
`ddff9b6c` and direct.cpp is kitRv's `5d128188`. One default changes: `BC5_0448_REL_L2` is off unless "1". Every
data-writing RELEASE_MEM with DST_SEL TC_L2 goes to memory again, as in (k) (rm448). It is a swap candidate.

## What the "exit" records are

20261203-220810 (second title, normal, kitRu with `NO_BOUNDS=0`):
- **The GPU hang is not at the stop.** The play log has `dcb job #108675 came back from the kernel with error -62 (its
  ring was reset)` before the 240-s stop. At that moment bc5-ring had stood in `submit_now` and the Render Thread in the
  chain's flush for 10.19 s, which is the kernel's 10-s lockup timeout. So the GPU stopped at about 223.5 s, and the
  record is written when the run is ended.
- **The stuck job.** acb #108676 (ring 0, guest queue 0) is on its hardware queue (comp_1.1.0 emitted − signaled = 1).
  It stands at +8020 on `0x12004b4fc8 == 0` (64 bits) and reads `0x9076d6d8c`.
- **The same label and value as before.** The same label holds the same value in kitRu's -204612 at 235 s, and arm K's
  -212023 at 11 s waits on `0x12004b37c8` / `0x12004b4fc8` reading `0x9076d6d8c` too. A constant across runs and times
  is not a GPU stamp. It is the value the title's CPU writes to take the label (an owner value). The GPU's release
  writes 0. `0x907616589` plays the same role for the dcb's labels.
- **Where the GPU's 0 goes.** In each case the stream zeroes that label with a RELEASE_MEM, DATA_SEL 2, value 0,
  DST_SEL 1 (TC_L2): acb +2801 for `0x12004b4fc8` in -204612, +2936 and +5935 for the dcb's labels. The waiter then
  reads the CPU's older value, not the 0.
- **This is rm448's case.** (k) made data releases go to memory because of it (`kitK/README.md`: t1bcn, a TC_L2 release
  the waiting acb never saw; the guest memory type does not reach the GPU mapping, F579). rl448 (kitRm,
  `BC5_0448_REL_L2`, on unless "0") undid that.
- **Why it looked like nb448.** With the bounds on, a GFX buffer whose CPU-served wait does not see its value goes on
  after 8 ms, which hid part of it. The acb's GPU-kept wait has no bound, so it still hangs with `NO_BOUNDS=0`.

20261203-221343 (lean) ran to 241.0 s with a 2-s submission timeout, and lean keeps no journal, so it cannot be read
further. It is likely the same.

## What changes

- `BC5_0448_REL_L2` (std::getenv: lean too) is now off unless "1": data-writing releases with DST_SEL TC_L2 get DST_SEL
  memory (`BC5_0439_REL_DST_MEM`, unchanged, on unless "0"). `=1` keeps the guest's TC_L2 (the A/B).
- The faithful fix stays F579: the guest memory type on the GPU mapping. After it, TC_L2 can come back.

## Test, before building if you like

kitRv's binary (or kitRu's) with `BC5_0448_REL_L2=0` is the same behaviour as kitRw with no word:
- second title normal ×3 and lean ×2, to the stop;
- first title normal ×3 and lean ×3. The first title passed under (k) with memory releases, and nr448 does not depend
  on this.

## Step 0 and the build

As kitRv's (unit `ddff9b6c`). The backend files come from `be-changed/` (policy.cpp `4090d4b6`, direct.cpp `5d128188`).
B1 with `--unit=x448frw` and `F4448_BUILD_ONLY=1`. Fill `NEW_N`, `NEW_L` and `NEW_A` in `pins0448frw.inc`. The swap and
the undo work as kitRu's: base (k), keep directory `~/bc5-work/bake0448frw`.

## The kit (made by `../mkfrw.py`, `511174c4`, from kitRv's files)

| File | md5 |
|---|---|
| `frwchain.sh` | `503f0b6c` (BC: policy.cpp -> 4090d4b6) |
| `pins0448frw.inc` | `c8bcdeec` (PARTS + rl448w; BE_CHANGED policy.cpp -> 4090d4b6) |
| `swap0448frw.sh` / `undo0448frw.sh` | `0ee54660` (was `eb1d65ed`, see below) / `d6cc8662` |
| `be-changed/` | policy.cpp `4090d4b6`, direct.cpp `5d128188`, direct.hpp `296772c3`, state_stack.cpp `9a6010af` |

## Laptop check

The change is the getter's default only, and the converter's one anchor matched. It was not compiled here; B1 builds it,
and the backend tests run with it.

## Swapped (2026-12-04 00:07:24), and one fix to the swap script

kitRw is in the shared builds: tree diff `5964c74b`, unit `ddff9b6c`, export direct.cpp `5d128188`, policy.cpp `4090d4b6`,
normal `4cb3efbb`, lean `8ce0a7d8`, archive `0476cf78`. Undo: `bash ~/bc5-work/exp0448/bake0448frw-kit/undo0448frw.sh`.

`swap0448frw.sh` as generated (`eb1d65ed`) read the export's direct.cpp back against `OLD_D` after BE_CHANGED had
replaced it, so a correct swap undid itself. The top fixed the box's copy by hand (the original kept as
`swap0448frw.sh.orig`). This copy (`0ee54660`) checks against BE_CHANGED's new md5 when the swap replaced direct.cpp,
else `OLD_D`. The bug came in with kitRm (`mkfrm.py`, the first (r) kit whose BE_CHANGED names direct.cpp; `mkfm.py`
had dropped the line for (m)) and is in every swap script of kitRm to kitRv. Those kits are records and were never
swapped; kitRx's generator starts from this fixed copy.

