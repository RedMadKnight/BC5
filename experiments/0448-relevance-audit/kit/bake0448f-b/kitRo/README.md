# Bake 0448f kitRo: kitRn plus D1 stage 1, the root's guest segment fetched in place (tag rp448)

The design is `side-session-notes/…/d1-root-in-place-design-20261203.md`. It is a test build. The swap has the shared
(k) as its base, with three backend files.

| Part | Converter | Change |
|---|---|---|
| unit | `../mkr448o.py` (`2ee7c0e9`) | kitRn's `48b05676` -> `5879c9fe` |
| backend direct.cpp | `../mkbe448o.py` (`42e6911c`) | `344d2b50` -> `73fa94dc` |
| backend direct.hpp | `../mkbe448o.py` | `296772c3` -> `dcf5184f` |

New word: `BC5_0448_ROOT_INPLACE`, on unless "0". The value "32" also requires 32-byte aligned IB starts.

## What it does

The unit (submit_now), just before `Device::submit`, tells the backend where the guest's own dwords sit in the buffer
it hands over. That is the new `bc5::direct::set_next_submit_segments`, thread-local and consumed by that submit.
- With a chain, it is each guest part, after its host prefix.
- Without a chain, it is the whole buffer.
- Nothing is passed when the unit rewrote the buffer for this job (a MEC or fast-launch copy).

The backend fetches the segment in place when all of these hold:
- the job holds exactly one guest segment;
- after every filter and backend change, and the re-pointing of its IB packets, the segment's bytes in the root copy
  equal the guest's bytes. Its called pieces must therefore run in place (ip448).
- the GPU has the segment mapped;
- it fits the kernel's IB size;
- no COND_EXEC in it skips past its end;
- the root was not grown and the job needs no exp 0349 cut.

The job then goes to the kernel as three IBs (libdrm's limit is 4):

```
[scratch: prologue + the buffer before the segment, e.g. an acb's CS prefix]
[guest: the segment at its own VA]
[scratch: the buffer after it + the epilogue]
```

So the CP reads the guest's dwords from guest memory when it gets there, as the console's CP does. The scratch copy is
still written, but nothing points at it. The executed offsets, and with them the unit's bookkeeping (marks, kept waits,
drop offsets), are the same as for the copy. The segment's pages go on a short BO list.

One stderr line at powers of two: jobs with guest segments, how many were fetched in place, and why not (bytes changed,
more than one segment, not mapped, too long, cond_exec past the end, root grown or cut, alignment). Today a multi-segment
chain is never in place: that is stage 2, through the raw CS ioctl.

## On the box, before trusting a run (from the design)

- **TODO(verify)**: amdgpu's `emit_mem_sync` invalidates GL2 at each job's start on this kernel's gfx_v10_0 and
  compute rings. The scratch is MTYPE_UC so the CP never reads a stale line; guest pages are not.
- **TODO(verify)**: the CP's IB base alignment. The default needs 4 bytes. `BC5_0448_ROOT_INPLACE=32` asks for 32, exp
  0349's cut rule. If the kernel log or a hang points at a misaligned fetch, run with 32.
- Expect the acbs (prefix + one part) to show up as "fetched in place". dcbs mostly show "changed" (CLEAR_STATE's cmd
  rewrite, GPU_CHECK) or "more than one segment".

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448fro-kit`)

As kitRn's, then:

```
python3 -I ../mkr448n.py /tmp/unit-rl.cpp /tmp/unit-rn.cpp                          # 48b05676
python3 -I ../mkr448o.py /tmp/unit-rn.cpp new/bc5LleAgc.cpp                         # 5879c9fe
```

Then B1 with `--unit=x448fro` and `F4448_BUILD_ONLY=1`. The backend tests run with the build.

## The kit (made by `../mkfro.py`, `b3616cc6`, from kitRn's files and mkbe448o.py's output)

| File | md5 |
|---|---|
| `frochain.sh` | `56b35a55` (UX `5879c9fe`; BC: direct.cpp -> 73fa94dc, policy.cpp -> 47882e86, direct.hpp -> dcf5184f; EXTRA_GAINED adds the word) |
| `pins0448fro.inc` | `7dc870cf` (PARTS + rp448; BE_CHANGED the three backend files) |
| `swap0448fro.sh` / `undo0448fro.sh` | `2d223ef8` / `810cf1a7` |
| `be-changed/` | direct.cpp `73fa94dc`, direct.hpp `dcf5184f`, policy.cpp `47882e86`, state_stack.cpp `9a6010af` |

## Laptop check

Not compiled here: direct.cpp needs libdrm. B1 builds it, and the backend tests run with it. The unit change only adds
the segment list before the submit.
