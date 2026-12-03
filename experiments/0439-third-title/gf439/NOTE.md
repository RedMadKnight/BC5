# gf439: direct memory imported by the GPU's first write (11-28; the maintainer's first priority)

This is the next candidate on the SHARED tree: the live tree, EAGER off, no kit path. It carries the rule of
`../promotion-design.md` with the top session's decisions of 11-28.

## What a title gets imported

1. **Named targets at submit:**
   - the shared tree's colour/depth hint, unchanged (its ±32 MiB window);
   - dt412's user-data buffers;
   - dt439's image descriptors (T#) in a table a user-data pointer leads to, one table deeper behind a plain level-2
     pointer, with the strict test.
   A named range under 64 MiB is imported as it is.
2. **A named range of 64 MiB or more** (a capped descriptor span) promotes its own view at once: the view is imported
   whole. This is decision (a), word `BC5_0439_GF_WIDE`, on unless "0". It closes the gap that faulted PM1 on 11-26.
3. **Detection:** soft-dirty is cleared at the process start, by a static initializer before the title runs, and a
   thread scans the direct views every 0.5 s. A 2 MiB chunk holding data with no soft-dirty page was written first by the
   GPU.
4. **Promotion:** at the first such chunk, every view named so far is imported whole; from then on a view is imported
   whole at its first naming.
5. **No soft-dirty:** if the probe fails, the run is promoted at once, with one stderr line in both builds.
6. **K1r's read-only zero cover** leaves every forced chunk out (k6439's code).

The whole rule is the word `BC5_0439_FIRST_WRITE`, on unless "0", read in both builds.
- **PM1** went through dt412's diagnostic word `BC5_GUARD_DESC_TARGETS`, which the lean build compiles out (`BC5_DIAG_ENV`
  is a null constant there), so PM1's rule never acted in a lean build.

## Files

- **`include/bc5/gf439.hpp`:** the decisions. `gf439_test.cpp` passes 5 cases and 23 checks (laptop, VS clang++
  -std=c++20 -Werror, the bake's Catch2 shim). A run model shows:
  - the first title never promotes;
  - the first GPU-first chunk promotes the named views;
  - a wide span promotes its view before any detection.
- **`mkgf439.py`:** the edits to the live unit `b479b513` (+263 lines, 3 changed; every anchor found once). The code is
  PM1's (priv113's `pm439`, `dt439`, `pr439` named set, `k6439`), without its census parts.
  - The tag was `fw439` until the live unit's own `fw439` (the fence-wait tag) clashed.
- **`prepgf439.sh`:** the live tree, plus `mknb439.py --no-eager` (0439n's other parts: the PASS_CONTEXT_CONTROL kSoft
  row, the title-keyed table removed, the neutral warning, the piece-lists fix), plus `mkgf439.py`.
- **`gfchain439.sh`:** the build and the checks, every run with its own black box. The first check is the first title's
  GTT and free memory against the shared build.
- **`box439b3.sh`:** this kit's copy, with the debug-stripped word count.

## Not yet done

- Compiled only as the header and its test; the unit is built by the chain's first step.
- **Not ported:**
  - tg439, PM1's colour/depth/operand scan: the shared hint covers colour and depth, and a packet operand is not entered
    in the named set;
  - pr439's census and the gw439 sampler.
- **The detector's own risk:** a chunk the host fills with `pwrite()` rather than through a mapping would hold data with
  no soft-dirty page, and read as a GPU-first write. That would be a false promotion, which costs memory, never a fault.
