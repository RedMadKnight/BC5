# Bake 0448f (r)+eo448 v2: EOP interrupts in their stream's order, held only for data not yet written (tag eo448), on the swap form 530aaee6

This step comes after (r)'s swap form (`kitR`, unit `530aaee6`): the unit becomes `c3aca222` by `../mkr448c.py`
(`79834e09`, v2). It carries everything in (r) plus eo448. It is a test build for the first title. Its swap
(`swap0448frc.sh`) has the shared (k) as its base, as kitR's does. If 530aaee6 is swapped first, the base pins have to
be re-read before this kit can be swapped.

## Why

eo110's eo113 lines (ic-20261203-094255, r-20261203-084450): "EOP event ... fired 119.9 ms before its release data
landed: 0x7f..008 DATA_SEL 2, replay kind dcb". The soft CP's replay calls `release_mem` / `event_write_eop` with
`write = !done` and fires the interrupt at replay time in every case. The PS5's CP raises it at the RELEASE_MEM itself,
after its stream's preceding packets and with the write. The 120 ms may be measured against a later write of the same
address; the v2 lines below show whether any event is really early.

v1 (one global FIFO, held until the value read back equal) starved the first title: "an EOP interrupt held 1 s for its
data: 0x300930308 wants 0x16b (64 bits), reads 0x17f; 19643 queued behind it". That counter had already moved past the
wanted value: its data came and was overwritten by later writes, and the one held event blocked every stream.

## What changes (eo448 v2)

- One FIFO per stream (the replayed queue's slot, `t_ae439_slot`; 0 = graphics), as each CP queue keeps only its own
  order. A held event never blocks another stream.
- (a) The replay wrote the data itself (`write`, and not an ro112 skip): fire in the stream's order.
- (b) The packet ran on the GPU (`write = false`): its job's fence signalled before this replay; fire, no hold.
- (c) Held only when `write = true` but ro112 skipped the guest write (a no-marks dcb replay; the GPU writes it, maybe
  later). Landed when the value reads the wanted one, differs from the value read at the raise, or has moved past the
  wanted one as a counter (32 or 64 bits, serial order within half the range). The held line above lands at once.
- No timeout. The replay, the completion queues and the submit path never wait.
- Timestamps (DATA_SEL 3, 4), releases without data and events of an empty stream go at once, as before.
- The AGC ident (ae439) of a queued event goes with it: the slot is captured at the raise.
- `BC5_0448_EOP_ORDER=0` (std::getenv; lean too) delivers at once, as before: the A/B word.
- Normal only:
  - one line per queued event (its case and stream) for the first 32, and at powers of two after;
  - one line when a held event has waited 1 s: address, wanted, read, the value at the raise, stream, queue behind it;
  - one line per landed (c) event for the first 32 and at powers of two after: how it landed (equal, changed, past)
    and after how many ms.
- eo110's own eo113 lines still measure from the raise, not from the delivery.

## Step 0 on the box (in the kit directory `~/bc5-work/exp0448/bake0448frc-kit`)

```
mkdir -p new
python3 -I ../mkl448.py ~/src/KytyPlus/src/libs/bc5LleAgc.cpp /tmp/unit-l.cpp       # 39fb0597
python3 -I ../mkr448.py unit /tmp/unit-l.cpp /tmp/unit-r.cpp                        # 3b22e643
python3 -I ../mkr448b.py /tmp/unit-r.cpp /tmp/unit-rb.cpp                           # 530aaee6
python3 -I ../mkr448c.py /tmp/unit-rb.cpp new/bc5LleAgc.cpp                         # c3aca222
python3 -I ../mkr448.py ampr ~/src/KytyPlus/src/libs/libAmpr.cpp new/libAmpr.cpp   # 81b28ae4 -> 23d160b2
```

Then B1 with `--unit=x448frc` and `F4448_BUILD_ONLY=1`.

## The kit (made by `../mkfrc.py`, `2906de01`, from kitR's files)

| File | md5 |
|---|---|
| `frcchain.sh` | `e394f23e` (UX `c3aca222`; EXTRA_GAINED adds `BC5_0448_EOP_ORDER`; directories frc, raw-frc, priv448frc, unit x448frc) |
| `pins0448frc.inc` | `c8774414` |
| `swap0448frc.sh` / `undo0448frc.sh` | `91546aa0` / `57105d7a` (keep directory `~/bc5-work/bake0448frc`; undo goes to (k)) |
| `be-changed/`, `be-new/` | (k)'s, unchanged |

## Laptop check

The deliverer's exact text (`../mkr448c.py --print-deliverer`), compiled against stubs with `-Wall -Wextra -Werror`,
normal and `-DBC5_LEAN`, gave these orders:
- default: `X Y (f1=1) B C P (2->3) Q`. B, case (c) on stream 1, was held for its flag; C (no data, stream 1) queued
  behind it. X (case b) and Y (case a) on stream 2 fired at once, not blocked. B and C fired, in order, when the flag
  was set. P, a counter already past its wanted value (0x17f against 0x16b), fired at once. Q (32 bits, wants 5) was
  held and fired when the value changed from 2 to 3.
- `BC5_0448_EOP_ORDER=0`: `B C X Y (f1=1) P Q (2->3)`, the old behaviour.

Not compiled as a whole here: B1 builds it.
