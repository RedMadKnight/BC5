# Bake 0448f kitRy: kitRx plus F946's submit gate (tag sg448) and the slot trace (tag st448)

The unit becomes `ef4ade1e` by `../mkr448y.py` (`867fc730`) on kitRx's `789b13db`. The backend's direct.cpp becomes
`e8fd65d8` by `../mkbe448y.py` (`77ff64ca`) on kitRw's `5d128188`. It is a test build on the kitRw swap, like kitRx.

The design is `side-session-notes/…/f946-slot-handshake-design-20261204.md`.

## The words

| Word | Default | What |
|---|---|---|
| `BC5_0448_SUBMIT_GATE` | on (`=0` off), lean too | the work a game-thread submit call hands to the kernel starts on the GPU once that call has returned |
| `BC5_0448_SLOT_TRACE` | off (`=1` on), normal only, with `BC5_0448_ZW_RANGE` | zw448's ring gets every change of a word in the range and the gate's events |

kitRx's words (`EXIT_QUEUED`, `EXIT_REAP`) and everything below them are unchanged.

## The submit gate (sg448)

- **The gate page.** It is one host page, `g_sg448_gate`, with 512 words of 64 bits. It is mapped for the GPU at its own
  VA at device open (`map_userptr`, as lf448 did for the flip labels), and kept through the anonymous sync's
  revalidation. One stderr line says whether the map worked. If it did not, there is no gate and nothing else changes.
- **A ticket per call.** Each game-thread submit ioctl (the four `/dev/gc` submit cases, not bc5-ring's slices) opens
  `Direct::Sg448Call` after `chain_begin`. It takes the next ticket in its thread's chain slot and, at its return,
  writes the ticket into the slot's gate word (release order).
- **The prologue.** Every kernel submission of that chain slot while the ticket is open gets one prologue packet
  through `FilterOptions::prologue`, in front of the IB and with no offset change. That holds when the owner submits,
  and when another thread (the watchdog) flushes the chain during the call. The packet is WAIT_REG_MEM64: memory,
  function `>=`, reference = the ticket, mask all ones, cache policy 2 as the title's own waits (TODO(verify) the field
  on gfx10), poll 4, on the slot's word. The backend adds the page of a prologue's memory wait to a short BO list.
- **No bound, no deadlock with the call's own waits.** At the first point where the calling thread would wait on the
  CPU, the gate opens for the rest of the call. Those points are:
  - before a CPU-served wait (`ho430::at_wait`'s call);
  - at fw448's flip-label wait;
  - at a piece's flip-label wait;
  - before the submit path's back-pressure (the in-flight cap, a ring's slot pool).

  From there on the call is as today. A call that never waits is gated until it returns.
- **The cost.** A chain carried over in mode 2 from one call into the next goes with the next call's ticket, so it waits
  at most for that call's return. That is latency, not a stall. Every gated job waits for the call's remaining host
  time on the CP.

## The slot trace (st448)

With `BC5_0448_SLOT_TRACE=1` and `BC5_0448_ZW_RANGE=0x12004b0000,0x10000` (the second title's slot heap), zw448's
512-event ring also gets these events, dumped into the journal with the fault record (`st448:` lines):
- every 64-bit word of the range that changed value, from what to what, before submission N;
- each submit call's start with its ticket and gate word;
- the gate opened at the call's return, or early at a CPU wait.

At a hang it shows, for the word the acb waits on, whether the CPU's owner value came after the GPU's 0, and whether
the call that freed it had returned or had opened early. If the re-arm comes long after the return, the gate cannot
help, and the difference is elsewhere.

## Test

Second title normal, to the 240-s stop. Today the hang comes in about 1 run in 6.

| Arm | Words | Runs | Bar |
|---|---|---|---|
| gate | none | 12 | 0 hangs; P(0 in 12) at 1 in 6 by chance ≈ 11 % |
| gate + trace | `BC5_0448_SLOT_TRACE=1 BC5_0448_ZW_RANGE=0x12004b0000,0x10000` | 6 of those 12 | a hang, if any, has its order |
| A/B | `BC5_0448_SUBMIT_GATE=0` + the trace | 6 or more | the hang's order with the gate off |

Then the first title (3 normal, 3 lean) and the third (lean), for fps and for a stall the gate might cause. A stall
would be a GFX head standing at the prologue's wait: the GPU timeout's probe shows a WAIT_REG_MEM64 on
`g_sg448_gate`'s page, and the trace shows a call that never returned.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448fry-kit`)

```
cp ~/src/KytyPlus/src/libs/bc5LleAgc.cpp /tmp/unit-rw.cpp                          # ddff9b6c
python3 -I ../mkr448x.py /tmp/unit-rw.cpp /tmp/unit-rx.cpp                          # 789b13db
python3 -I ../mkr448y.py /tmp/unit-rx.cpp new/bc5LleAgc.cpp                         # ef4ade1e
cp ~/src/KytyPlus/src/libs/libAmpr.cpp new/libAmpr.cpp                              # 23d160b2
```

B1 with `--unit=x448fry` and `F4448_BUILD_ONLY=1`. The backend file comes from `be-changed/`, and the backend tests run
with the build. If kitRx is swapped before this kit is built, the base moves to kitRx's swap and the pins need the same
rebase step as kitRx got.

## The kit (made by `../mkfry.py`, `9e93c778`, from kitRx's files)

| File | md5 |
|---|---|
| `frychain.sh` | `866d6ab2` (UX `ef4ade1e`; BC direct.cpp 5d128188 -> e8fd65d8; EXTRA_GAINED adds the two words) |
| `pins0448fry.inc` | `d2352a29` (PARTS + sg448 + st448; TREE_PINS unit -> ef4ade1e; BE_CHANGED direct.cpp -> e8fd65d8) |
| `swap0448fry.sh` / `undo0448fry.sh` | `7cf53dce` / `95ad4857` (the swap reads direct.cpp back against BE_CHANGED's new md5) |
| `be-changed/` | direct.cpp `e8fd65d8`; policy.cpp `4090d4b6`, direct.hpp `296772c3`, state_stack.cpp `9a6010af` |

## Laptop check

The gate's block (from `sg448_on` to `sg448_prologue`) was cut from the generated unit and compiled with VS clang++
`-std=c++20 -Wall -Wextra -Wshadow -Werror` against stubs, then run:

| Case | Result |
|---|---|
| outside a call | no prologue |
| in a call | a 9-dword prologue with the ticket, the gate still 0 |
| a chain flushed from another thread in the call | the same prologue |
| after a hold point | no prologue, the gate opened |
| the call's return | the gate holds its ticket |
| `=0` | never a prologue |

The whole unit and direct.cpp were not compiled here; B1 builds both.
