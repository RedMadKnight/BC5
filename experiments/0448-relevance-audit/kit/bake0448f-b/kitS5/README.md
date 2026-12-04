# kitS5: kitS4 plus the acb part guard (tag pg450, exp 0450)

Made by `../mkfrs5.py` from kitS4 (chain `794c1884`, pins `73861640`). The new unit comes from `../mkr450e.py`
(`a732714d -> 0980509b`). Everything else is kitS4's (`../kitS4/README.md`):
- `RING_DEPS` off;
- `FLEX_KEEP`, `EVF_SETTIME`, `SEMA_HEAD` and `MUTEX_FIFO` on;
- pthread.cpp `6327b09f`, memory.cpp `fa5f2a1a`, the backend.

## Why (ledger L22, F405)

kitS4's second-title normal run ended at 195.0 s (record 20261204-125436).
- **Kernel:** a fresh gfxhub fault at 12:54:28, repeated: VA 0, client SQC (inst), status 0x006012b1,
  PERMISSION_FAULTS 0xb, vmid 6, on compute ring 88. This is F405's state (one event on 10-26, no journal, no
  cause found).
- **The job:** the timed-out acb is a chain segment of 6629 dwords.
  - Dwords 0-15 are the segment's head.
  - Dwords 16-64 are exp 0401/0424's queue-state prefix (`acb_cs_prefix`).
  - The title's part starts at 65.
- **The prefix:** it sets COMPUTE_PGM_LO/HI = 0/0. Its USER_DATA 0x240-0x24f hold packet headers (a NOP c0001000, a
  RELEASE_MEM c0064900), so the queue's tracker had parsed the title's stream out of step.
- **The part:** it starts with three zero dwords (65-67) before its first packet, a NOP at 68. A zero dword is a
  type-0 header of register 0, so the CP walks out of step from there. It eats the NOP and the RELEASE_MEMs as
  register data, and the dispatch it reaches runs with program 0. The waves fault, the acb never ends, and the GFX
  ring waits on its label (L07's shape).
- **Not explained:** where the zero dwords come from. No head/rest cut ran in that run (`acb rest 0`), and the
  filter fills a dropped packet with `0xffff1000`, not 0. The journal lines below are there to find it.

## The change (`mkr450e.py`, `BC5_0450_PART_GUARD`, on, lean too)

| Case | What |
|---|---|
| (a) | An acb part's leading zero dwords (up to 16) are not sent: `submit_split` and the queue tracker take the part from its first non-zero dword. |
| (b) | No queue-state prefix when the queue's tracked program is 0. |
| (c) | The tracker does not take a part that does not walk as packets (a zero or type-1 header, or a packet past the part's end, after (a)). The queue's tracked state is dropped instead, and the next part that walks cleanly starts it again. |

Normal only: journal lines `pg450 (exp 0450): …` for the first 32 of each case and every 4096th after.
- A trimmed part's line gives its address, length, queue, `t_acb_from` and first 8 dwords.
- It also gives the 4 dwords before the part when they are mapped. They tell the two origins apart: if they end a
  packet body, the part's address is a few dwords early; otherwise the title wrote zeros.

`BC5_0450_PART_GUARD=0` gives kitS4's behaviour.

Laptop check:
- The generated namespace was cut from the unit and compiled with stub surroundings: clang++
  `-std=c++20 -Wall -Wextra -Wshadow -Werror`, normal and `-DBC5_LEAN`.
- Fed the record's dwords 61-85, the walk check flags the zero header at once.
- The trim moves the part to the NOP at 68, from where it walks cleanly: NOP, RELEASE_MEM, RELEASE_MEM.
- A part with no leading zero, and an all-zero part, are left alone.
- A packet past the end and a type-1 header are flagged; a 1-dword NOP and a type-2 filler walk.
- Cases (b) and (c) were read in the generated unit; they are not compiled on the laptop.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frs5-kit`)

Run kitS4's step 0 into this kit's `new/`, then:

```
python3 -I ../mkr450e.py new/bc5LleAgc.cpp /tmp/unit-s7.cpp && mv /tmp/unit-s7.cpp new/bc5LleAgc.cpp   # a732714d -> 0980509b
```

Then B1 with `--unit=x448frs5` and `F4448_BUILD_ONLY=1`, into `d/priv448frs5`. The unit's pin is `ef4ade1e=0980509b`.

| File | md5 |
|---|---|
| `frs5chain.sh` | `c3641ec4` (UX `0980509b`; EXTRA_GAINED adds `BC5_0450_PART_GUARD`) |
| `pins0448frs5.inc` | `d7534555` (PARTS + pg450; TREE_PINS unit `ef4ade1e=0980509b`) |
| `swap0448frs5.sh` / `undo0448frs5.sh` | `695c5fab` / `29eb70a8` (kitS4's, names frs5) |
| `be-changed/`, `be-new/` | kitS4's |

## Test

As kitS4's: each title to its first failure, defaults, and `BC5_0448_TITLE_ASSERT=1` on the first title's normal runs.
- Read the `pg450` lines of every normal run, even a clean one. A trimmed part names the source of the zero dwords.
- A/B: `BC5_0450_PART_GUARD=0`.
