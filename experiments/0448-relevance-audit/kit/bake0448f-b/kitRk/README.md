# Bake 0448f kitRk: kitRi plus the who-zeroes-the-slot-set catcher (tag zw448, normal only)

The unit becomes `a744b863` by `../mkr448k.py` (`709772a4`) on kitRi's `8a7e394e`. kitRj is skipped. The new word
`BC5_0448_ZW_RANGE` only turns the catcher on; it is unset by default, and so the catcher is off. There is no change in
behaviour. Lean compiles the catcher out, so a lean build is kitRi's. It is a test build. Its swap has the shared (k) as
its base.

## Why

The first title's hangs on kitRi (20261203-145503 and the others): a cross-queue wait stands on a slot label whose
writer has run. The acb's RELEASE_MEM of 1 "ran", and every compute fence is signalled, yet the label reads 0. It was
set and then zeroed before the consumer read it.

`BC5_0439_RR_WATCH` showed the 2d00 set at 1 for two frames and at 0 for one, a three-frame cycle. Who writes the 0
decides the fix: the title's CPU, or a GPU packet of another job.

## What it does (with `BC5_0448_ZW_RANGE=<base>,<size>`, hex, size at most 0x10000)

Every submission to the kernel (`submit_now`) is:
1. scanned, its top level and the pieces it reaches, for packets that write 0 into the range (WRITE_DATA, and
   RELEASE_MEM / EVENT_WRITE_EOP with 32/64-bit data). Each is logged as a "GPU packet" with the submission's number,
   kind, ring and offset. The packet runs later, when the GPU reaches it.
2. preceded by a sample of the range, where the GPU has it mapped. Every 64-bit word that went from non-zero to 0 since
   the previous sample is logged as "went to 0 before submission N". That is a CPU write, or a GPU write that landed.

The last 512 events stay in a ring. At a fault record they are written to the journal, oldest first, so the record's
journal-tail carries them.

How to read it: find the label a head waits on, and its last "went to 0".
- No GPU packet of 0 for that label earlier in the ring: the title's CPU zeroed it.
- A GPU packet of 0 for it: the submission, kind and ring that did.

## For the first title

Use `BC5_0448_ZW_RANGE=400201000,3000`. It covers 0x400201000-0x400204000: the labels seen hung so far (1840, 2140,
2380, 2d00-2dc0, 2f80, 3900, 39c0).

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frk-kit`)

As kitRi's README, then:

```
python3 -I ../mkr448i.py /tmp/unit-rh.cpp /tmp/unit-ri.cpp                          # 8a7e394e
python3 -I ../mkr448k.py /tmp/unit-ri.cpp new/bc5LleAgc.cpp                         # a744b863
```

Then B1 with `--unit=x448frk` and `F4448_BUILD_ONLY=1`.

## The kit (made by `../mkfrk.py`, `51849f79`, from kitRi's files)

| File | md5 |
|---|---|
| `frkchain.sh` | `8f7bcbf1` (UX `a744b863`; EXTRA_GAINED adds `BC5_0448_ZW_RANGE`) |
| `pins0448frk.inc` | `4d511b3f` (PARTS + zw448) |
| `swap0448frk.sh` / `undo0448frk.sh` | `840fe076` / `0953897c` |
| `be-changed/`, `be-new/` | (k)'s, unchanged |

## Laptop check

The catcher's exact text, compiled against stubs with `-Wall -Wextra -Werror`, was given a WRITE_DATA of 0 in two
submissions and a word zeroed between them. It logged both GPU packets, the "went 0x1 -> 0 before submission 2", and
wrote them oldest first at the dump. Not compiled as a whole here: B1 builds it.
