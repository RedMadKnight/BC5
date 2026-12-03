# Bake 0448f kitRh: kitRg plus the flip label's set/clear counts and two candidate fixes (tags fs448, fm448)

The unit becomes `5b6d0514` by `../mkr448h.py` (`fcc92f04`) on kitRg's `b16c8a5a`. New words, each on unless "0":
`BC5_0448_FLIP_STALE` (fs448) and `BC5_0448_FLIP_CLAIM` (fm448). With both off it behaves as kitRg; the counters stay.
It is a test build. Its swap has the shared (k) as its base.

## What kitRg's catcher showed (za-NW1-132015, at the held wait)

- The buffer (9023 dwords) waits on buffer 0's label at 8472. Its own flip marker for buffer 0 is at 8969, in the tail.
- This thread's due list holds one request for buffer 0, called 1042 ms before. It was matched at the submit's start to
  that tail marker, so it is due at the submit's end. There is no open request and no early marker.
- Buffer 0's label reads 1. It was written 1048.6 ms before, 6 ms BEFORE that call. No flip of buffer 0 is posted or
  pending other than the due one. Buffer 1's label is 0 with nothing pending. vo439: all 130 flips were presented.

So the 1 belongs to a marker whose flip is one of two things:
- (stale) already presented and cleared: the write came after its clear;
- (late match) never posted: the request that owns it was matched to the next marker, the tail one, so the due request
  is that write's own flip, one marker late.

## What changes

Counted per buffer b, in lean too (it is the fixes' state):
- S[b]: the soft CP's writes of a non-zero value into b's label, one per marker executed;
- C[b]: VideoOut's clears of it (bc5-flipdone, after the flip's copy; counted before the label goes to 0).

The two candidate fixes:
- **fs448** (`BC5_0448_FLIP_STALE`): a marker write whose ordinal is not above the clears so far (S <= C) belongs to a
  flip already presented and cleared. The write is skipped, so the label is not set again after its own clear. On the
  PS5 the set always comes before its flip's clear; this restores that order.
- **fm448** (`BC5_0448_FLIP_CLAIM`): this applies at a top-level flip-label wait that holds. When b's executed markers
  outnumber its cleared and posted flips (S > C + queued posts), a marker ran whose flip was never posted. If the front
  of this thread's due list is a request for b, that request is finished now, behind what the GPU has been given so far.
  The wait follows.

Normal only:
- fc448's dump gains S, C, the stale writes skipped and the flips claimed;
- one line for each of the first 16 skips and claims, then at powers of two.

## How to read a run

- An fs448 line (stale writes skipped) means the write-after-clear reading.
- An fm448 line (flips claimed) means the late-match reading.
- If neither appears and the wait still holds, fc448's dump at the hold shows S and C as they were.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frh-kit`)

As kitRg's README, then:

```
python3 -I ../mkr448g.py /tmp/unit-rf.cpp /tmp/unit-rg.cpp                          # b16c8a5a
python3 -I ../mkr448h.py /tmp/unit-rg.cpp new/bc5LleAgc.cpp                         # 5b6d0514
```

Then B1 with `--unit=x448frh` and `F4448_BUILD_ONLY=1`.

## The kit (made by `../mkfrh.py`, `55315fbb`, from kitRg's files)

| File | md5 |
|---|---|
| `frhchain.sh` | `4ed25a31` (UX `5b6d0514`; EXTRA_GAINED adds `BC5_0448_FLIP_STALE BC5_0448_FLIP_CLAIM`) |
| `pins0448frh.inc` | `739d777d` (PARTS + fs448 + fm448) |
| `swap0448frh.sh` / `undo0448frh.sh` | `cbffef6b` / `9de77d4a` |
| `be-changed/`, `be-new/` | (k)'s, unchanged |

Not compiled as a whole here: B1 builds it.
