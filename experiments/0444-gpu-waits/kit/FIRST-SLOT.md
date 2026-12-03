# Exp 0444: what the first box slot needs (prepared 2026-11-23, laptop only)

The top session's order of 01:26: one build of the third title that carries `BC5_DIRECT_GPU_WAITS`, and the stock-boot run
of the wait-rings kit (`P444=0`) first. No box access before the top's word. The box is down until the maintainer's
power button, so the first boot after it is a clean boot.

## Part A: wait-rings on the stock boot (about 25 minutes, no emulator)

Exactly `kit/PINNED-RUNBOOK.md` with `P444=0`:

1. Ship.
2. Read the parameters. `compute_pin` must read `absent`, or `0`, on the stock module.
3. Build444, and write the binary's md5 to PIN.
4. T5 alone.
5. The rest of the cases, stopping at the first nonzero exit.

Each log ends in `-stock`. Part A runs before any title on this boot. A GPU kernel line in it closes the boot (R60), and
Part B then moves to the next boot.

## Part B: the third title with the switch (a private build, then an A/B)

The base is exp 0439's diagnosis build on bake 2, 7277b404's inputs on the box in `~/bc5-work/exp0439/d2`, which
`k439/prep439d.sh` made. The base files are named by exp 0439 (11-23):

- unit b34a7a26: ea564dbd + mkb2439 + mkbl439 + mkvl439 + mksr439b;
- backend direct.cpp 4d870ac7, policy ea26c088, full_state c49ae21f, ib_chain 11df8b8f, ds0439 c2b318af;
- pw439 is in neither.

The laptop rebuilt b34a7a26 and 4d870ac7 byte for byte from the same bases on 2026-11-23.

`kit/prep444x.sh` (box, CPU only, writes `~/bc5-work/exp0444/x444` only) does the rest. Every step is pinned:

1. Copy d2 (`new/`, `be/`, `box439b2.sh`, `build0438.py`).
2. Make the backend again up to b2be439, so it carries no pw439. Today's prep439d adds pw439 after that step. The
   result must be 4d870ac7.
3. Apply `kit/be444.diff` (this branch's direct.cpp edits) and run `mkbe444.py`. Ten hunks apply, and mkbe444 places
   the includes and the shadow-labels line, keeping exp 0442's `env_on`. The result is **fd48e78f**.
4. Run `mk444.py` over b34a7a26, giving **495a878b**. All anchors hold after mksr439b.
5. Put `gpu_waits.hpp` and `compute_pin.hpp` into `be/include/bc5/` and `new/`. The copy of box439b2.sh gets one more
   copy line, so both include roots see them. `direct.hpp` is not changed: `kComputeRingsMax` now lives in direct.cpp.
6. Print NEW_PINS and BE_PINS.

The laptop stand-in runs every step and pin with these results. The build-script copy differs from exp 0439's by that
one line.

**The build.** In `x444`, the same box439b2.sh call as 7277b404's (exp 0439 has its BASE_PINS and EXTRA_KY), plus:
- `E_DIR=$X/priv`;
- `EXTRA_GAINED=BC5_DIRECT_GPU_WAITS`;
- the printed pins.

It writes nothing shared. direct.cpp compiles only on the box (libdrm headers), so this build is its first compile.

Ship for Part B, in addition to Part A's ship:

```bash
scp experiments/0444-gpu-waits/mk444.py experiments/0444-gpu-waits/mkbe444.py bc250:bc5-work/exp0444/kit/
ssh bc250 'systemd-run --user --unit=bc5-x444 --collect --wait -p RuntimeMaxSec=600 bash ~/bc5-work/exp0444/kit/prep444x.sh'
```

**The A/B.** Exp 0439's black-frame count runs both arms on the same build:
- control: the switch off;
- `BC5_DIRECT_GPU_WAITS=1`.

### The risk on the stock kernel, stated before the run

The stock kernel gives 4 compute indexes, `BC5_DIRECT_ACB_RINGS=4`, and the third title keeps 7 or more guest queues
busy. With the switch on, mk444 E4 binds the queues round robin over those 4 rings. Some queues therefore share a ring.

If a queue whose acb waits sits on the same ring ahead of the queue that writes that label, the GPU waits until the
kernel's 10 s job timeout, and then the GPU resets. That ends the boot (R60). It is the stock-kernel limit of exp 0443,
not a bug in the switch.

The run journals the binding ("guest queue N bound to compute ring R", and the queue that has to share is named once).
With that journal, a hang names the pair of queues involved. The fix for it is the pinned kernel (7 rings), which
exp 0443 is working on. So:

- Run the switch arm **last** on the boot, after the control arm.
- Every run is a unit with a timeout (R73). A GPU kernel line ends the slot.
- If the switch arm runs clean, the black-frame count is the answer. If it hangs, the journal's binding lines plus the
  hang dump (v3) show which queues shared a ring and who waited for whom.

## What the laptop has checked

- mk444's anchors hold on b34a7a26, the base. They also hold on 37269d87 and ea564dbd.
- The merged backend tree passes the laptop unit tests: bake 2's policy.cpp, full_state.cpp, ib_chain.hpp and
  ds0439.hpp with this branch's backend. bc5_backend_tests (MSVC): All tests passed (34861 assertions in 135 test cases).
- prep444x stand-in: every pin holds; box439b2.sh's copy differs by one line.
- run444 stand-in: ALL PASS (8 cases).
