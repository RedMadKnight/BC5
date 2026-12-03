# Bake 0448f (r)+eo448 v2+fw448: the flip-label wait served to its end (tag fw448), on the swap form 530aaee6

This step comes after kitRc (eo448 v2, unit `c3aca222`). The unit becomes `9ba10f63` by `../mkr448d.py` (`79afee6b`).
It carries everything in (r), eo448 v2 (`BC5_0448_EOP_ORDER`) and fw448 (`BC5_0448_FLIP_WAIT`). Each has its own word,
and each is on unless "0". It is a test build. Its swap (`swap0448frd.sh`) has the shared (k) as its base, as kitR's
and kitRc's do.

## Why

The frame-end wait on the host flag `0x7f…008` is a flip label (sceVideoOutGetBufferLabelAddress: BC5's host array
`g_labels`, one per buffer).
- The frame's last RELEASE_MEM sets it.
- The console's VideoOut clears it when that buffer's flip has been presented.
- The next frame that renders into the buffer waits for it (WAIT_REG_MEM64 == 0).

The filter drops that wait from the GPU's copy ("unmapped": the label is not GPU memory). The soft CP serves it on the
CPU before the whole buffer is submitted (served flip-label waits: about 2,150 in 45 s in ic-20261203-094255). So the
GPU does not run past it unheld.

Where it was not faithful: the service gave up. At a 100-ms bound, or once the flip's marker was done, a label still
set was cleared by force ("flip label ... still set at the wait: cleared"). That happened 35 times in that record's
tail, and in every first-title record read. A frame could then go on before its buffer's flip had cleared the label.

## What changes (fw448)

- At both places the wait is served (the buffer's top level, and its chained or called pieces), it now goes on until
  the label satisfies it. VideoOut's clear (bc5-fliplabel, after the flip is done) does that.
- No bound and no forced clear. Only the exit drain (`g_pl_exit`) ends a wait.
- It holds the thread that submits that buffer, as the code already did up to its bound. Other queues, the completion
  queues and the presenter do not wait.
- `BC5_0448_FLIP_WAIT=0` (std::getenv; lean too) restores the bound and the forced clear: the A/B word.
- Normal only:
  - a count, at powers of two, of the waits that found the label still set, with the buffer's pending flips and
    queued posts;
  - one line when a wait has lasted 1 s: label, value, pending flips, queued posts. If a label is ever set with no
    flip to clear it, this line names it (no flip pending was 0 so far: "busy with nothing pending 0").

eo448 v2 is unchanged from kitRc (`../mkr448c.py`): per-stream EOP order, held only when ro112 skipped the guest write.
It never holds this flag: a host address is written by the replay, case (a).

## Step 0 on the box (in the kit directory `~/bc5-work/exp0448/bake0448frd-kit`)

```
mkdir -p new
python3 -I ../mkl448.py ~/src/KytyPlus/src/libs/bc5LleAgc.cpp /tmp/unit-l.cpp       # 39fb0597
python3 -I ../mkr448.py unit /tmp/unit-l.cpp /tmp/unit-r.cpp                        # 3b22e643
python3 -I ../mkr448b.py /tmp/unit-r.cpp /tmp/unit-rb.cpp                           # 530aaee6
python3 -I ../mkr448c.py /tmp/unit-rb.cpp /tmp/unit-rc.cpp                          # c3aca222
python3 -I ../mkr448d.py /tmp/unit-rc.cpp new/bc5LleAgc.cpp                         # 9ba10f63
python3 -I ../mkr448.py ampr ~/src/KytyPlus/src/libs/libAmpr.cpp new/libAmpr.cpp   # 81b28ae4 -> 23d160b2
```

Then B1 with `--unit=x448frd` and `F4448_BUILD_ONLY=1`.

## The kit (made by `../mkfrd.py`, `a7601066`, from kitRc's files)

| File | md5 |
|---|---|
| `frdchain.sh` | `daea79c6` (UX `9ba10f63`; EXTRA_GAINED adds `BC5_0448_FLIP_WAIT`; directories frd, raw-frd, priv448frd, unit x448frd) |
| `pins0448frd.inc` | `7c31a7df` (PARTS + fw448) |
| `swap0448frd.sh` / `undo0448frd.sh` | `47cacf5c` / `3ce3e4cd` (keep directory `~/bc5-work/bake0448frd`; undo goes to (k)) |
| `be-changed/`, `be-new/` | (k)'s, unchanged |

## Laptop check

fw448's exact text, cut from the generated unit and compiled against stubs with `-Wall -Wextra -Werror`, normal and
`-DBC5_LEAN`:
- a free label returns at once;
- a label set and cleared 1.2 s later was waited for to the clear (1216 ms, no bound), with the 1-s line in normal;
- the wait's time went to the frame profile.

eo448 v2's test is in kitRc's README. Not compiled as a whole here: B1 builds it.
