# Bake 0448f kitRr: kitRo plus the F4 order fix (tag fo448)

The unit becomes `14321fd4` by `../mkr448r.py` (`db405480`) on kitRo's `5879c9fe`. Rule 2 (kitRp's pr448, kitRq's pw448)
is parked and is not in this kit: mw439 imports as in kitRo. The backend is kitRo's. The new word is `BC5_0448_F4_ORDER`,
on unless "0". It is a test build.

## The hang, as pf448 caught it

Record 20261203-181116 (kitRq build, kitRo's five words `=0`, rule 2 off, `BC5_0448_PF=1`), the post-filter dumps
`pf-timeout-00004775-dcb-20358.bin` and `pf-timeout-00004776-acb-523.bin`:

| Job | Ring | Writes | Waits |
|---|---|---|---|
| dcb #4775 (seq 1583) | GFX | 0x400201a40 at +3881 | 0x400201840 at +12964 (first unmet) |
| acb #4776 (seq 1596, queue 40) | compute 1 | 0x400201840 at +478, 0x400200a40 +486, 0x400202340 +494, 0x3009309c8 +502 | 0x400201a40 at +147 (reads met) |

- **The acb's four RELEASE_MEMs at +478..+502 reached the kernel unchanged.** pf448 marks them "pass", and the dump
  holds the title's packets: `c0064900 0630e528 40010000 <addr> ...`, data_sel 2, TC_L2. Before them the filter made
  only these changes: four RELEASE_MEMs that carry no address (+159, +250, +353, +454: REWRITE), and SET_UCONFIG_REG
  (0x79) and WRITE_DATA register writes turned into NOPs.
- **The acb never ran.** Its fence was "not signalled" when asked again at once. None of its label writes landed; even
  the first dispatch's end-of-pipe 0xdeadbeef at 0x400466520 reads 0. Yet its only GPU wait (+147) reads met, written
  by the dcb at +3881. So it was not stuck at its wait: the kernel never let it start. Its fence timed out because the
  job did not run, not because a write went missing.
- **Why it did not start.** rr439 shows the acb with no open wait at submit: its wait read met then (last frame's
  value) while the dcb's write to that label was pending. That is ho430's F4: the acb's kernel submit was made to
  depend on the whole dcb job. The dcb in turn waits at +12964 for the acb's +478. That is a deadlock: the 2-s timeout,
  then the box down. On the console the two queues run side by side, and both go through.
- **Why F4's cycle guard (F2) let it through.** F2 looks up the writer's kept waits in ho430's `job_waits`, and the
  dcb's wait on 0x400201840 is one of them. After its kernel call, the submit path publishes the job's label writes
  with their real seq first (`register_label_writes`, then cw439's pieces, which is long for a 20,000-dword dcb).
  Only after that does it record the job's kept waits (`ho430::job_submitted`). An acb submitted from another thread
  inside that window finds the writer but not its waits.

## The fix

With the word on, `ho430::job_submitted` runs before `register_label_writes` (and the pieces). Both take their
locks in that order, so a waiter that sees the dcb's write also finds its waits, and F2 refuses the F4 dependency. `=0`
gives back today's order.

Not changed: F4 itself, the cycle guard's rule (top-level kept waits of the writer; the pieces' waits stay behind
`BC5_0439_F4_PIECES`), and everything else in kitRo.

## What it prints

- Both: the word's value once.
- Normal: one journal line per F4 dependency added (the first 64, then at powers of two): the waiter, the label, the
  writer job, and whether the writer's kept waits were recorded when the guard looked. It also gives the count so far of
  dependencies on a writer with no waits recorded. With the fix on, a line with "NOT recorded" points at a writer
  that has no kept waits, or at a window this fix does not close. With `=0` the same line shows the race.

## On the box

Step 0 as kitRo's, then:

```
python3 -I ../mkr448o.py /tmp/unit-rn.cpp /tmp/unit-ro.cpp                          # 5879c9fe
python3 -I ../mkr448r.py /tmp/unit-ro.cpp new/bc5LleAgc.cpp                         # 14321fd4
```

B1 with `--unit=x448frr` and `F4448_BUILD_ONLY=1`. For the A/B on the first title (normal), use kitRo's five words
`=0` as in the pf run, with `BC5_0448_PF=1` kept so that a remaining hang is caught the same way. Compare with
`BC5_0448_F4_ORDER=0`.

## The kit (made by `../mkfrr.py`, `baf26b8b`, from kitRo's files)

| File | md5 |
|---|---|
| `frrchain.sh` | `dff3b514` (UX `14321fd4`; BC as kitRo's; EXTRA_GAINED adds the word) |
| `pins0448frr.inc` | `83af145a` (PARTS + fo448) |
| `swap0448frr.sh` / `undo0448frr.sh` | `e4edb2e4` / `36b0c876` |
| `be-changed/` | kitRo's: direct.cpp `73fa94dc`, direct.hpp `dcf5184f`, policy.cpp `47882e86`, state_stack.cpp `9a6010af` |

## Laptop check

The word's function and the new journal block were compiled with VS clang++ `-std=c++20 -Wall -Wextra -Wshadow
-Wformat=2 -Werror` against a stub of ho430's store. Run on two writers, one recorded and one not, it printed both
lines as meant. The moved call has the same arguments as before. The whole unit was not compiled here: B1 builds it.
