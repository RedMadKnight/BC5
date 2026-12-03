# Bake 0448f kitRu: the swap candidate after kitRt's acceptance

kitRt passed the full acceptance on 12-03 evening:
- first title: normal 3/3 and lean 3/3 at 57.8-59.1 fps;
- second title: lean and normal clean;
- third title: lean clean at 28.5 fps.

Those runs had kitRo's five words `=0` and `BC5_0448_PF=1`. kitRu is the same behaviour with the unused code taken out
and the catchers off by default, on the shared (k) as base.

| Part | File | md5 | Made by |
|---|---|---|---|
| unit | `src/libs/bc5LleAgc.cpp` | `1dc205f8` | `../mkr448u.py` (`f910c435`) on kitRm's `b75b6256` |
| libAmpr | `src/libs/libAmpr.cpp` | `23d160b2` | as kitRm's (sr448, `mkr448.py ampr`) |
| backend | `src/direct.cpp` | `5d128188` | `../mkbe448u.py` (`f1fe2ac6`) on kitRm's `344d2b50` |
| backend | `src/policy.cpp` | `47882e86` | as kitRm's (pm448, rl448) |
| backend | `include/bc5/direct.hpp`, `src/state_stack.cpp` | `296772c3`, `9a6010af` | the export's, unchanged |

## What is out, and why that is the same behaviour

- **kitRo's five words** (`FLIP_GPU`, `ALL_EAGER`, `NO_DROPS`, `KEEP_INT_SEL`, `ROOT_INPLACE`). Their code is not in
  these files.
  - In the unit, kitRm's `b75b6256` is kitRn's `48b05676` without lf448, ev448, od448 and ki448. Every hunk
    `mkr448n.py` made is behind its word, so `b75b6256` is kitRn's unit at `=0`. rp448's unit part only handed the
    backend a segment list.
  - In the backend, kitRm's `344d2b50` is kitRo's `73fa94dc` without rp448, and every hunk of `mkbe448o.py` is behind
    `BC5_0448_ROOT_INPLACE` (the 3-IB form runs only when `rp_seg` is set). direct.hpp goes back to the export's
    `296772c3`.
- **fo448** (`F4_ORDER`): not applied. It changed only the order of two bookkeeping calls, for an F4 path the stuck
  waits never take.
- **WRITE_PROMOTE / WRITE_SEEN** (kitRp, kitRq): never in this line.
- **vc448 and nr448** are added with exactly the edits of kitRs and kitRt. `mkbe448u.py` runs `mkbe448s.py` and
  `mkbe448t.py` from their own files with only their input pin moved. The two files' diffs against their bases are the
  same 115 lines.

## The words of this build

Every word is read with `std::getenv`, so it is the same in lean and normal unless the column says otherwise.

| Tag | Word | Default | What |
|---|---|---|---|
| nr448 | `BC5_0448_VA_SAME` | on (with `VA_DEFER=4`) | **the first title's hang fix**: no MAP or REPLACE that rewrites the kernel's own PTEs |
| fz448 | `BC5_0448_FORCE_COVERED` | `=1` restores the old | no forced pass for chunks already mapped |
| mg448 | `BC5_0448_MERGE_BUSY` | `=1` restores the old | no BO merge (remap) while a job is in flight |
| pl448r1 | `BC5_0448_PL_REAP` | on | placement done marks from the kernel's fences |
| sr448 | `BC5_0448_SHORT_READ` | on | a short APR read is an error unless at the end of the file |
| ic448 | `BC5_0448_INFLIGHT_CAP` | unset: no host cap | no global cap of jobs in flight |
| eo448 v2 | `BC5_0448_EOP_ORDER` | on | EOP interrupts in their stream's order |
| fw448 | `BC5_0448_FLIP_WAIT` | on | a flip-label wait with no bound and no forced clear |
| nb448 | `BC5_0448_NO_BOUNDS` | on | no timed bound on the wait and ordering path |
| fh448 | `BC5_0448_FLIP_HEAD` | on | the head goes to the GPU, then its flips, then the wait |
| fs448 | `BC5_0448_FLIP_STALE` | on | a marker write after its flip's clear is skipped |
| fm448 | `BC5_0448_FLIP_CLAIM` | on | a marker whose flip was never posted claims the due request |
| lw448 | `BC5_0448_LOST_WRITES` | on | a label write the GPU cannot do is done on the CPU, in order |
| ip448 | `BC5_0448_IB_INPLACE` | on | called and chained IBs run from guest memory when unchanged |
| pm448 | `BC5_0448_PM4_PASS` | on | CONTEXT_REG_RMW, PREAMBLE_CNTL, SH 0x2e80 pass |
| rl448 | `BC5_0448_REL_L2` | on | RELEASE_MEM keeps the guest's DST_SEL |
| pf448 | `BC5_0448_PF` | off (normal only) | catcher: the filtered buffer of a timed-out job |
| zw448 | `BC5_0448_ZW_RANGE` | unset: off (normal only) | catcher: who zeroes a slot set |
| fc448 | `BC5_0448_FC_CATCH` | **off** (normal only), new | catcher: the flip bookkeeping at a held flip-label wait |
| lc448 | `BC5_0448_LC_CATCH` | **off** (normal only), new | catcher: a slice's lost writes |
| vc448 | `BC5_0448_VA_CATCH` | off | catcher: VA ops sent while a job is in flight (backend, so the lean archive has it, off) |

Lean: every catcher of the unit is under `#ifndef BC5_LEAN`. A script check counted the print lines of each tag, and
none of them remains in the lean build. The backend archive is shared by both builds, so vc448's code is in lean too;
it stays off and prints nothing. th448 and rs448 write into the fault record's helper files (normal only), as before.

## Needed, and what goes in a later simplification

My reading, from what each fix answered.

**Keep (each answered a cause seen in a record, or makes the CP do what the console's does):**
- nr448: the hang's cause (va-v1.log).
- fz448 and mg448: the same class, host VA work on live mappings while jobs run (the (l) hang).
- pl448r1: stale done marks held placements (p448b).
- sr448: a short APR read faulted the title.
- ic448: a host cap the console does not have.
- eo448 v2: interrupts fired before their data.
- fw448 with fh448, as a pair: fw448 alone hung (kitRe). Together they are the console's order at a flip-label wait.
- ip448, pm448, rl448: the guest's packets as the console's CP runs them.

**Later simplification (one A/B each after the swap, with their counters read first):**
- fs448 and fm448. They came from the flip-label hunt, before the cause was found. If "stale writes skipped" and
  "flips claimed" stay 0 in normal runs, they can go.
- lw448. If its counts (lc448, and lw448 (b)'s line) stay 0, it can go.
- nb448. It is right in principle (no timed give-up), but it was the maintainer's test, and the old bound code is
  still compiled in behind `=0`.
- Every A/B word above, once accepted: the old path behind `=0` and the word itself go (the standing rule that
  switches and compare words leave after acceptance).
- The catchers pf448, zw448, fc448, lc448 and vc448 can go once the first title's class stays closed for a while.
  The fault record's own parts (th448, rs448) stay.
- `removal-list-0448.md` in the shared notes holds rule 2 and fo448.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448fru-kit`)

The unit as for kitRm (through `mkr448l.py`, `b75b6256`), then:

```
python3 -I ../mkr448u.py /tmp/unit-rm.cpp new/bc5LleAgc.cpp                         # 1dc205f8
```

The backend files are in the kit's `be-changed/`; the chain checks the export's old md5s and copies them in. Then B1
with `--unit=x448fru` and `F4448_BUILD_ONLY=1` (the backend tests run with the build). Fill `NEW_N`, `NEW_L` and `NEW_A`
in `pins0448fru.inc` from that build, and `NEW_T` from the swap's check.

## The swap and the undo

- `swap0448fru.sh check`, then `swap0448fru.sh swap`, as for the earlier (r) kits. Base: the shared (k)
  (`OLD_T=6b8f5a1c`, unit `0af37a7e`, export direct.cpp `9feb714c`, policy.cpp `06922dd8`, normal `b6edb8c1`, lean
  `0546b34d`, archive `94c6b49c`). It keeps everything it replaces in `~/bc5-work/bake0448fru`.
- `undo0448fru.sh` puts (k) back from there.
- For the re-acceptance on the swap binaries, use no word at all: the defaults are what passed. Leave out kitRo's five
  words (they do not exist any more) and PF (a catcher).

## The kit (made by `../mkfru.py`, `438122ba`, from kitRm's files)

| File | md5 |
|---|---|
| `fruchain.sh` | `6c559254` (UX `1dc205f8`; BC: direct.cpp -> 5d128188, policy.cpp -> 47882e86; EXTRA_GAINED adds VA_SAME, VA_CATCH, FC_CATCH, LC_CATCH) |
| `pins0448fru.inc` | `d6ff01f8` (PARTS + vc448 + nr448 + cg448; TREE_PINS unit -> 1dc205f8; BE_CHANGED direct.cpp -> 5d128188, policy.cpp -> 47882e86; NEW_* to fill) |
| `swap0448fru.sh` / `undo0448fru.sh` | `6f98c0af` / `4ee2094a` |
| `be-changed/` | direct.cpp `5d128188`, policy.cpp `47882e86`, direct.hpp `296772c3`, state_stack.cpp `9a6010af` |

## Laptop check

- The unit diff against `b75b6256` is the three cg448 hunks only. Their two word functions were compiled with VS
  clang++ `-std=c++20 -Wall -Wextra -Wshadow -Werror` and run: off with no word, on with `=1`.
- vc448 and nr448 were checked in kitRs and kitRt (stand-ins, and nr448's replay of `va-v1.log`). Here the same edits
  apply to `344d2b50`, and the diffs match.
- The whole unit and direct.cpp were not compiled here; B1 builds both, and the backend tests run with it.
