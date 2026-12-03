# Bake 2 candidate (exp 0442, 2026-11-24, laptop only)

Built on top of the shared tree `8a9ed0cf` (main's 0001 `d45618c6` + 0002 `b54b7928` on KytyPlus `f266548`). It was
assembled from `../bake/NEXT-BAKE-LIST.md`, exp 0439's bake-2 kit and the top session's order of 24 Nov morning. No box
was used.

- **Tree:** `0003-bc5-bake2-candidate.patch` (md5 `6316b7ff`).
  - `mkbake2.sh` makes the tree and checks both diffs: 0001+0002 must give `8a9ed0cf`, and with 0003 the tree diff is
    `748f15c2`.
  - The patch has CRLF lines (window.cpp), so this directory has `*.patch -text`.
- **Backend:** this branch's `backend/`.
  - It is main's backend (re-created modules, register catcher), merged in at 16bf0e12.
  - On top: GC_FAST, g442 and exp 0439's backend rows.

## Rows, each with its switch

| row | where | switch (off) | source |
|---|---|---|---|
| g442: a job slot grows by a second buffer beside the old one, never by unmap + remap | backend direct.cpp, `bc5/slot_grow.hpp` | `BC5_DIRECT_0442_SLOT_KEEP=0`; `=<MiB>` sets the cap on kept bytes (default 512) | F918's unmap rule; F919's hang after slot 0 grew from 1 to 8 MiB |
| GC_FAST: one header walk in GPU_CHECK; unchecked runs copied in bulk | backend indirect_check.cpp, direct.cpp | `BC5_DIRECT_0442_GC_FAST=0` | D28; identical output (det test), no saving shown |
| ib439: the soft CP's chain cut | tree bc5LleAgc.cpp; backend policy/full_state | `BC5_DIRECT_IB_CHAIN=0` | exp 0439 item 26 |
| fl439: a top-level compute chain laid out flat | backend direct.cpp | `BC5_DIRECT_IB_CHAIN_FLAT=0` | items 26-28, 33 |
| ae439: end-of-pipe interrupts with the AGC idents | tree | `BC5_DIRECT_AGC_EOP_IDENT=0` | F890 (highest risk for the first title) |
| A2: FLAT_APERTURE for every title (moved from TITLE2's row); fp439 reaches every piece | tree kSoft, bc5LleAgc.cpp, `bc5/fp0439.hpp` | `BC5_DIRECT_FLAT_APERTURE=0`; `BC5_DIRECT_FLAT_APERTURE_PIECES=0` keeps only the reach | F249, F893 |
| A1: DMA_SYNC for every title (moved from TITLE2's row) | tree kSoft | `BC5_DIRECT_DMA_SYNC=0` | F104, F107 |
| ds439 D / D2: the same DMA wait on the compute rings; also before a label write and at a buffer's end | backend direct.cpp, `bc5/ds0439.hpp` | `BC5_DIRECT_DMA_SYNC_MEC=0`, `BC5_DIRECT_DMA_SYNC_LABEL=0` | ds439 |
| pc439: the system prefix for dcbs that draw only in chained pieces | tree | `BC5_DIRECT_PREFIX_CHAINS=0` | F901 |
| cw439: the label-writer scan follows chains and calls | tree, `bc5/cw0439.hpp` | `BC5_DIRECT_CHAIN_WRITERS=0` | F899 |
| dm439: ATRAC9 DMC configs through vgmstream | tree ajm.cpp, atrac9_decoder.h, `bc5/dm0439.hpp` | `KYTY_BC5_AT9_DMC=0` | F892 |
| mw439: a GPU-writable direct view is imported whole at the map call | tree | `BC5_DIRECT_EAGER_GPU_WRITE=0` | exp 0439 item 8 |
| dc439: a DCC display surface decompressed in place at its flip | tree, `bc5/dc0439.hpp` | `BC5_DIRECT_DCC_PRESENT=0` | F891 |
| lw439 / fw439: the completion bound as a word; the watchdog's per-thread wait start | tree | `BC5_DIRECT_WAIT_MS` (default 2000) / none | exp 0439 |
| ft442 (C1-C3): the window title is set once (name, id, version, device), with no frame rate | tree window.cpp (`ft442.py`) | `KYTY_BC5_0442_TITLE_FPS=1` brings back the rate (normal build only) | bake list C |

Each tree row is a kSoft entry, or a code default that is on unless "0". `NAME=0` in the environment turns it off with no
build.

**Lean:**
- Every new start-up line is under `#ifndef BC5_LEAN` (checked line by line in the candidate's bc5LleAgc.cpp).
- In lean, ft442 has no reader and no frame-rate code.
- The FAILED lines of dc439, and ib439's refusal, stay in lean: a failure must stay visible.
- The backend archive is shared by both builds, so its new lines are only failure lines and s432's existing ones (now
  with g442's counts).

## Rows of the list that need no tree change (already true in 8a9ed0cf)

| row | why |
|---|---|
| B1f `BC5_DIRECT_CHAIN=2` | already a kSoft row (switch_defaults.hpp:131) |
| B2a-B2c `CP_COHER_START_DELAY`, `GC_TF_RING`, `GC_HS_OFFCHIP` | exp 0418's start-state table holds them for every title; the words are read by nothing (start_state.hpp:17-18) |
| B2d `KYTY_BC5_APR_READAHEAD=4` | in kIgnored: the code default 4 is every title's |

The launchers' copies of these are redundant and come off only with his word, as do B1a-B1e, B2i-B2j and B3e.

## Left out

| row | why |
|---|---|
| A3-A5 (AMM_PRT, GPU_CHECK_PRODUCT, SHADOW_LABELS) | still TITLE2 rows; they need a source fix or proof of harmlessness for every title |
| A6 (the table's machinery) | it can go only once A3-A5 are gone |
| B2e-B2h | need second-title runs against way 2 |
| B3a-B3g | need both titles, or his word |
| D1-D7 | README relabels: these go to main with the deployment |
| exp 0438's ride-alongs (r438h, kept438) | their diff is still with exp 0444 (exp 0439 BAKE2.md) |

## Tests run (laptop)

- `backend/tests/slot_grow_test.cpp`: 6 cases, through a Catch2 stand-in and VS clang++ 22, `-Wall -Wextra -Werror`.
  PASS. The cases:
  - the 23:57 job: slot 0 grows 256 KiB → 1 MiB → 8 MiB for 4,588,128 bytes (1,147,024 dwords, two IBs), placed beside at
    +2 MiB with no unmap;
  - slot 0 holds every doubling up to four full IBs (16 MiB) below the GDS shadow;
  - the switch off, the cap and a full window each take the old path;
  - a random stream of 20,000 jobs over 32 slots gives no unmap, and each slot keeps less than its live buffer.
- `direct.cpp` with `-DBC5_WITH_AMDGPU` against libdrm stand-ins: the same diagnostics before and after both changes
  (g442, then exp 0439's rows), and every one of them is a gap in the stand-in headers. The real compile is CI's
  amdgpu=ON job and the box build.
- `full_state.cpp`, `indirect_check.cpp`: `-fsyntax-only -Werror` clean. `policy.cpp` needs the generated
  `policy_tsv.hpp`, so it was not checked.
- exp 0439's `test_fp0439` on the candidate's `fp0439.hpp`: PASS.
- `0003` applies with `git -c core.autocrlf=false apply --check` on a fresh 8a9ed0cf tree, and `mkbake2.sh` ran end to
  end on the laptop.

**Not run** (they need the box):
- the Catch2 suite with the real Catch2;
- exp 0439's box det tests (test_ds0439, test_dsp0439, test_pc0439, test_cw0439, test_dm0439);
- the build itself and the lean word count.
