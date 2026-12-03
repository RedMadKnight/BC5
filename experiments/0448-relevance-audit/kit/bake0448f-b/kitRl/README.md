# Bake 0448f kitRl: kitRk plus what the GPU got for a timed-out job (tag pf448, normal only)

The unit becomes `b75b6256` by `../mkr448l.py` (`2e4b8148`) on kitRk's `a744b863`. The catcher runs only with
`BC5_0448_PF=1`; without that word the unit behaves as kitRk. Lean compiles the catcher out. It is a test build. Its
swap has the shared (k) as its base.

## Why (record 20261203-152846, with the stall sampler's event 152838)

- It is a stuck CP wait, not a shader. There were no waves, and every compute ring was idle from the first sample.
- The GFX dcb waits for `0x4002039c0`, which acb #6831 (queue 40) writes at +478.
- The kernel shows that acb's ring signalled up to its sequence (comp_1.2.0 at 0x8cd, its kseq 2253). The sampler
  logged no stall on that ring.
- Yet BC5's completion waited 2 s on that acb ("FAILED rc 0 TIMEOUT 2024.69 ms"), and its writes read 0.
- The timeout probe's "ran" says the write packets were not NOP-ed. What they were rewritten to is not kept.

## What it does (with `BC5_0448_PF=1`)

Every submission keeps, beside its job record:
- the buffer as `bc5::policy::filter` makes it from what submit_now sends, with the submission's own FilterOptions. The
  backend's later passes (state stack, CU tables, nested copies) are not in it.
- a mark for every top-level packet the filter did not pass as it is, and for every label write (RELEASE_MEM,
  EVENT_WRITE_EOP, WRITE_DATA) and memory wait. Each mark holds the offset, the opcode and the verdict (pass, REWRITE or
  NOP). A NOP also gets its reason: an unmapped memory operand, a wait served on the CPU, a graphics-only packet on a
  compute ring, a drop offset, a register write, or the register policy / another rule.

When a job's fence wait times out:
- `<dump dir>/pf-timeout-<submission>-<kind>-<dwords>.bin` gets the filtered buffer;
- the journal gets one `pf448` line per mark (600 at most);
- the journal gets one line on the wait itself: the job's sequence and slot, the ring it was sent to (`cs448_ring`), the
  ring `Device::finish()` waited on (the slot's ring at that time), the wait's length, and the result of asking the same
  fence again at once ("SIGNALLED" or "not signalled").

If the fence is "SIGNALLED" at once, or finish() waited on a ring other than the one the job went to, BC5's own wait was
wrong. If it is "not signalled" on the right ring, the job really had not finished.

Note: asking again uses `Device::finish()`. On a fence that has signalled, that frees the job's slot. This happens only
after a timeout, on the way to the fault record.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frl-kit`)

As kitRk's README, then:

```
python3 -I ../mkr448k.py /tmp/unit-ri.cpp /tmp/unit-rk.cpp                          # a744b863
python3 -I ../mkr448l.py /tmp/unit-rk.cpp new/bc5LleAgc.cpp                         # b75b6256
```

Then B1 with `--unit=x448frl` and `F4448_BUILD_ONLY=1`. Run the first title on normal with `BC5_0448_PF=1`, plus
`BC5_0448_ZW_RANGE=400201000,3000` if wanted. The dump directory must be set for the .bin, as for the timeout probe's
own files.

## The kit (made by `../mkfrl.py`, `b89deeef`, from kitRk's files)

| File | md5 |
|---|---|
| `frlchain.sh` | `5f50617e` (UX `b75b6256`; EXTRA_GAINED adds `BC5_0448_PF`) |
| `pins0448frl.inc` | `0e07fc80` (PARTS + pf448) |
| `swap0448frl.sh` / `undo0448frl.sh` | `05212ec1` / `0afbd019` |
| `be-changed/`, `be-new/` | (k)'s, unchanged |

## Laptop check

The catcher's submission side (`pf448_on`, `pf448_reason`, `pf448_take`) passed a syntax check with
`-Wall -Wextra -Werror` against the backend's `bc5/policy.hpp`. It was not linked here: `policy.cpp` needs its
generated table. The whole unit was not compiled here: B1 builds it.
