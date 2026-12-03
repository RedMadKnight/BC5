# Rows for the swap of bake 0448f (l)

Written by the exp 0448 session for the top session. The repository's CLAUDE.md is the top's to edit. The first section
is the bullet to put in as the current state, once the swap has run. Fill the `<...>` values from the swap's last line.
Source for every row: `experiments/0448-relevance-audit/kit/bake0448f-b/kitL/README.md`.

## CLAUDE.md, the "Current state" bullet (put in above the (k) bullet)

- **Current state, 2026-12-03 <time>** (where it differs from the bullet after it, this one holds; F<nnn>).
  - **Shared builds** since <time>: bake 0448f (l), the (k) builds with one unit change (tags fz448, mg448).
  - **Pins:** tree `<NEW_T>`, unit `39fb0597`; export unchanged (`direct.cpp` `9feb714c`, `policy.cpp` `06922dd8`);
    normal `<NEW_N>`, lean `<NEW_L>`, archive `<NEW_A>`.
  - **Undo:** `bash ~/bc5-work/exp0448/bake0448fl-kit/undo0448fl.sh` (back to (k)).
  - **The change:**
    - a forced import skips chunks that are mapped already, so a submit no longer starts a full direct pass for them
      (`BC5_0448_FORCE_COVERED=1` gives the old behaviour);
    - neighbouring BOs are merged only while no GPU job is in flight (`BC5_0448_MERGE_BUSY=1` merges while busy again).
  - **Why:** the first title's early hang on normal at the load (2 of 2 on (k)). The kernel's IP dump showed a GPU-wide
    coherency stall (CP_COHERENCY_BUSY, no shader busy, no fault) that began at a submit. At that submit ud434 forced
    198 MiB of an eager, already mapped view, and the full pass could move mappings the running jobs used.
  - **Verified:** <the B1 and run results>.

## docs/HANDOFF.md

- **Header paragraph:** the shared builds are bake 0448f (l).
- **Findings** (F<nnn>), one row:
  - **The first title's early normal hang** (k1NW-003319, k1n2-004826):
    - After one submit, no end-of-pipe event retired on any queue. GRBM showed GUI_ACTIVE and CP_COHERENCY_BUSY, every
      shader block idle, no UTCL or VM fault.
    - At that submit, ud434 forced 198 MiB of chunks under the eager GpuOnionMemory view, all of them mapped already.
      The log's "imported (+182 MiB)" counted forced chunks, not imports.
    - The forced set's growth started a full direct pass. Such a pass may merge BOs and move their GPU mappings without
      draining (d432).
    - With the force off (`BC5_GUARD_K1_FILTER=log`, 2 runs) the load passed. The later hangs of those runs (shaders
      busy, no fault) fit shaders reading memory the A/B left unmapped (PRT pages read zero).
    - Fixed by fz448 and mg448.
    - TODO(verify): the GPU-side mechanism (a TLB invalidate or page-table update against GL2) is not proven.
  - **A note on the 11-13 rule `BC5_GUARD_MAP_RULE`** (exp 0412 §53-54): it is still not a fix. On this layout an import
    still pins memory, and the first title is at the wall.

## README.md

- No public change until the first title's normal runs pass on (l).
