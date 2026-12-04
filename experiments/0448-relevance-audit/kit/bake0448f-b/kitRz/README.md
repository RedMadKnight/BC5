# Bake 0448f kitRz: two catchers for the first title's "Access to Invalid Handle" (tags ta448, wt448)

This kit is on the kitRy swap (2026-12-04 02:28:33):
- tree diff `a9a71ee4`, unit `ef4ade1e`, libAmpr.cpp `23d160b2`;
- export direct.cpp `e8fd65d8`, policy.cpp `4090d4b6`;
- normal `ef4146f7`, lean `550a061e`, archive `4e8e671f`.

It is a test build with no behaviour change. Both catchers are normal only and off by default; lean compiles them out.

## Why

The first title's assertion (eboot+0x4be40c8, `int $0x41` after its own assert report) has fired in two runs:
- za-NW1-001907 at 186 s on kitRw;
- za-NW1-023232 at 198 s on kitRy.

Both are normal runs, late in the scripted route; about 2 of the last 10 first-title normal runs. The title found one of
its own handle lists empty (`notes/e448/nb448/smoke/assert-4be40c8.md`). Which subsystem owns the object, and which
emulator result came before it, are unknown.

## The four tree files

Four tree files change, made by `../mktree448z.py` (`9c47f83a`). The tree was rebuilt here from KytyPlus f266548 + series
0001-0006 + bake 0448f (b)'s 0007 and checked against the (k) pins: unit `0af37a7e`, switch_defaults `34d9977f`,
videoOut `64dbbe93`, libAmpr `81b28ae4`. Since then only the unit and libAmpr have changed, so these four files are as
they were.

| File | Before | After |
|---|---|---|
| `src/loader/runtimeLinker.cpp` | `d3541aed` | `764ffcd8` (ta448, and the ring's dump) |
| `src/kernel/pthread.cpp` | `f1ff5b6e` | `0dd0a5c2` (wt448's ring; mutex, rwlock and cond timeouts; thread create and join) |
| `src/kernel/semaphore.cpp` | `be766529` | `2c116089` (wt448: a kernel semaphore wait that timed out) |
| `src/kernel/eventQueue.cpp` | `3c0b776d` | `47645937` (wt448: an event-queue wait that timed out, timeout not 0) |

Some of these files keep CRLF line ends from upstream; the converter writes each change in the file's own form.

## The words

| Word | Default | What |
|---|---|---|
| `BC5_0448_TITLE_ASSERT=1` | off | at a guest exception whose instruction is `cd 41` (the title's assertion trap): every register and the first 32 stack words that point at an object with a vtable in a loaded program get a line in the crash log. The line gives the vtable's program and offset, and the class name from the object's RTTI (vtable[-1] -> type_info -> name, read in the live process, demangled). It does the same for the object at +8, since the asserting function works on `this->[8]`. |
| `BC5_0448_WAIT_TRACE=<from_s>,<to_s>` | unset (off) | in that window (seconds since the emulator's start), every wait that ends with a timeout goes into a ring of 2048 events: pthread mutex, rwlock and cond, a kernel semaphore, an event queue with a timeout other than 0. Every thread create (with its name) and join goes in too. Each event has its time, what, a value, the guest return address (the title's call site) and the host thread's name. The ring is written to the crash log at a guest exception. Outside the window it costs one atomic load and a clock read per such call. |

## Test

First title, normal, with `BC5_0448_TITLE_ASSERT=1 BC5_0448_WAIT_TRACE=170,205`. Run until the assertion fires (about 2
in 10 runs today). The crash log then has:
- `ta448` lines with the class names, which say whether the object belongs to sound, animation, effects or streaming;
- `wt448` lines with every timed-out wait and thread event in the 35 s before.

The `from guest 0x…` addresses are eboot+offset (the title's base 0x900000000), so each wait can be matched to its call
site.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frz-kit`)

```
cp ~/src/KytyPlus/src/libs/bc5LleAgc.cpp new/bc5LleAgc.cpp                          # ef4ade1e (the tree's own)
cp ~/src/KytyPlus/src/libs/libAmpr.cpp new/libAmpr.cpp                              # 23d160b2 (the tree's own)
python3 -I ../mktree448z.py ~/src/KytyPlus new                                      # the four files, md5s as above
```

B1 with `--unit=x448frz` and `F4448_BUILD_ONLY=1`. The chain now copies 29 tree files, semaphore.cpp and eventQueue.cpp
added to its list and to EXTRA_KY. It checks the kit's four files by md5. Fill `NEW_N`, `NEW_L` and `NEW_A`, and
`NEW_T` from the swap's check. The swap changes the four tree files only (BE_CHANGED empty). The undo goes back to the
kitRy swap.

## The kit (made by `../mkfrz.py`, `55702b55`, from kitRy's files)

| File | md5 |
|---|---|
| `frzchain.sh` | `6dbaf6e2` (U0X/UX `ef4ade1e`; 29 tree files; the kit's four files checked; BC the export as it is; EXTRA_GAINED adds the two words) |
| `pins0448frz.inc` | `5a1c1061` (PARTS + ta448 + wt448; OLD_* the kitRy swap; TREE_PINS the four files; BE_CHANGED empty) |
| `swap0448frz.sh` / `undo0448frz.sh` | `b0f3f4da` / `2fbed749` |
| `be-changed/` | kitRy's (the export already holds them) |

## Laptop check

The ring and the ta448 block were cut from the generated files and compiled with VS clang++ `-std=c++20 -Wall -Wextra
-Wshadow -Werror`, against stubs of the crash log, `IsReadableRange`, the runtime linker and `abi::__cxa_demangle`. They
were run on an object with a fake vtable and type_info, an outer object holding it at +8, an `int $0x41` at the
exception address, and one wait event:
- ta448 named the class for `rbx` and for `rdi->[8]`;
- wt448 wrote its one event with the guest return address.

The full files need the KytyPlus build; B1 compiles them.
