# Rows for the swap of bake 0448f (j), 2026-12-02 23:23:08

Written by the exp 0448 session for the top session. The repository's CLAUDE.md is the top's to edit: the first
section is the bullet to put in as the current state. The other sections are rows for docs/HANDOFF.md and README.md.

## CLAUDE.md, the "Current state" bullet (replaces the 2026-12-01 16:28 one as the current state)

- **Current state, 2026-12-02 23:23** (where it differs from the bullet after it, this one holds; F<nnn>).
  - **Shared builds** since 23:23:08: bake 0448f (j), build F on the ten-ring layout. The module (compute_pin) chooses
    the layout at start.
  - **Pins:** tree `6b8f5a1c`, export `direct.cpp` `9feb714c`, normal `c1cb982d`, lean `576e37d9`, archive
    `df0b64c5`.
  - **Undo:** `bash ~/bc5-work/exp0448/bake0448fb-kit/undo0448fc.sh` (to the 15:24 swap of build F at a741afe3).
  - **Defaults** (each change keeps its A/B word):
    - GPU unmaps are REPLACEs with PRT pages (`BC5_0439_VA_DEFER=4` in the pinned set), and the PRT ranges are cleared
      at a submit with nothing of the VM in flight (`BC5_0448_PRT_SWEEP=0` keeps them).
    - One completion queue (`BC5_0448_CQ_ONE=0` splits).
    - pl439's placement with the 2-s placement (`BC5_0448_PL_NOSHARE=1` holds without the bound); the queue hold only
      with `BC5_0448_PL_QUEUE=1`.
    - The backend's pinned test is the host's (rd448).
    - The normal build's fault record no longer freezes on a hung GPU (qk448).
    - The exit teardown reaches the big dcbs (ex448d).
    - A proven stand-off of ring heads is released (cy448, a run-time situation handler; `BC5_0448_CYCLE_RELEASE=0`).
  - **Verified on the ten-ring module:**
    - the second title clean through 240 s with keys, on normal and lean (zs-NW1-230709, zs-SW1-231127);
    - the third title on lean clean at 29.07 flips/s, colours correct.
  - **Open:** the first title exceeds the box's memory on this path. Its 12,406 MiB of direct memory is pinned whole
    (13 exports), and the box has 14.84 GiB of RAM. The lean run ended with a failed submission at 61.5 s
    (MemAvailable 186 MiB). The normal run was killed by the kernel's OOM killer at 108 s.

## docs/HANDOFF.md

- **Header paragraph:** the shared builds are bake 0448f (j) (values as above).
- **Findings** (F<nnn>), one row each, with the source `experiments/0448-relevance-audit/kit/bake0448f-b/kitF/README.md`:
  - **A plain GPU unmap/CLEAR while a GPU-waiting job is in flight** holds every later submit of the process behind
    the page-table clear. This is F918 (3); the source left in BC5 was mode 3's kept-unmap issue at each submit
    (zs-NW1-195011). Fixed by mode 4 plus the PRT sweep.
  - **The split completion queues** brought back an early hang (zs-SW1-201250). One queue is the default until the
    faithful form is written (cq448d).
  - **pl448's placement hold on bc5-ring** stopped every guest compute queue (zs-SW1-201639). Its faithful
    queue-hold form, built in (d) to (f), cost the third title 30 % or hung, so the default is pl439 with the 2-s
    placement (pl448g).
  - **The normal build's fault path** spawned the hang helper with closefrom. The child's close of the DRM fd runs
    `amdgpu_flush`, which waits for the hung context, so no record was written and the box crashed on the failed reset.
    Fixed by the spawner started at the device's open (qk448). TODO(verify): the kernel path is not cited at this
    version.
  - **The second title's slot handshake:**
    - the frame's slot-freeing acb first waits on a slot the frame's last dcb frees at its end;
    - the title re-arms that slot from the CPU after submitting the dcb;
    - if the GPU ends the dcb first, the ring heads wait on each other (t2c6, t2c7: labels 0x12004b3c38 and
      0x12004b77c8).
    - The release handler cy448 is in place. Not yet observed firing.
  - **The exit teardown** could not walk jobs over 16,384 dwords. Fixed by ex448d.
- **Section 7 (decisions):** D<nn>: run-time situation handlers are allowed, for fixes and for fps fast paths, when the
  trigger is an observed situation and never a title or program (the maintainer, 2026-12-02).

## README.md

- "What works / known issues", the shared builds of 2026-12-02:
  - the second and third titles run on the ten-ring module;
  - the first title does not: its direct memory, pinned whole, exceeds the box's RAM.
