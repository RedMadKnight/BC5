# Rows for the swap of bake 0448f (k)

Written by the exp 0448 session for the top session. The repository's CLAUDE.md is the top's to edit. The first section
is the bullet to put in as the current state, once the swap has run. Fill the `<...>` values from the swap's last line.
The other sections are rows for docs/HANDOFF.md and README.md. Source for every row:
`experiments/0448-relevance-audit/kit/bake0448f-b/kitK/README.md`.

## CLAUDE.md, the "Current state" bullet (put in above the (j) bullet of 2026-12-02 23:23)

- **Current state, 2026-12-03 <time>** (where it differs from the bullet after it, this one holds; F<nnn>).
  - **Shared builds** since <time>: bake 0448f (k), the (j) builds with one backend change (tag rm448).
  - **Pins:** tree `6b8f5a1c` and export `direct.cpp` `9feb714c`, both unchanged; export `policy.cpp` `06922dd8`; normal
    `<NEW_N>`, lean `<NEW_L>`, archive `<NEW_A>`.
  - **Undo:** `bash ~/bc5-work/exp0448/bake0448fk-kit/undo0448fk.sh` (back to (j)); to go back further, then
    `undo0448fc.sh`.
  - **The change:** every data-writing RELEASE_MEM whose destination is TC_L2 writes to memory instead
    (`BC5_0439_REL_DST_MEM`, on unless "0"; `=0` gives the console's TC_L2 back). The normal and lean logs print the
    rewritten total at exit.
  - **Why:** the first title's GPU hang on the ten-ring path. A compute wait on another ring never saw a label that the
    GFX ring had released into GL2, while the GFX ring later waited on that compute job's own write.
    - With the word, the first title ran clean to its end on normal (za-NW1-000527, 59 flips/s) and on lean
      (za-SW1-000939, 59.05 flips/s, 1 % low 39.9).
    - These were the first clean first-title runs on the ten-ring path.
  - **Still open:** the first title's memory. On lean MemAvailable fell to 254 MB, with the NVMe swap.

## docs/HANDOFF.md

- **Header paragraph:** the shared builds are bake 0448f (k) (values as above), and the first title runs clean on the
  ten-ring module.
- **Findings** (F<nnn>), one row:
  - **The first title's ten-ring hang** (t1bcn, 2026-12-02 23:49):
    - The GFX dcb released the cross-queue label 0x400202d80 with RELEASE_MEM DST_SEL 1 (TC_L2).
    - The compute acb heading ring 1 polled it with WAIT_REG_MEM64 (cache-policy bits 25-26 = 2) and never saw it.
    - The dcb later waited on that acb's write 0x400202dc0. Both heads stood.
    - A gfx queue reset "succeeded", and the same job timed out again with the same sequence numbers.
    - The CPG UTCL2 fault in the same second (VMID 0, PASID 0) belongs to the reset, not to the hang.
    - With RELEASE_MEM written to memory (DST_SEL 0) the title ran clean on normal and on lean. This is now the default
      (rm448).
    - TODO(verify): the meaning of cache policy 2 on gfx10 WAIT_REG_MEM64 and GL2's behaviour per MTYPE, from AMD's
      PM4 header.
  - **Pointer at the end of the 11-26 row on `BC5_0439_REL_DST_MEM`** (exp 0439, uc439): "no effect" holds for the
    third title's soft-CP timeouts only. Against GPU-kept cross-queue waits it is the fix (F<nnn>).
- **Open questions:** F579 (the guest memory type never reaches the GPU mapping) is the faithful follow-up to rm448. If
  the mapping carried the type, the console's TC_L2 releases could stay.

## README.md

- "What works / known issues": the first title runs on the ten-ring module on normal and lean (200-s runs, about 59
  flips/s). Its memory stays tight (MemAvailable down to about 0.25 GB with swap on NVMe).
