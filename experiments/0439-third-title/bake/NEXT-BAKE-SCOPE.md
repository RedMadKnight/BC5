# The next bake's scope: the words the third title needs on stock, made the emulator's own

Finding of 11-27 (bake 0439t's checks): the shared builds give the third title none of the words its test launcher passes
on stock. A run of the shared lean build without them faulted 3.1 s after the start (a GPU write into a by-data chunk the
CPU never wrote: fault record 20261127-221105, kind K1). So the title is not playable from the two plain shortcuts
today, whatever bake 0439t does. Its fixes reach the maintainer through the test shortcut until these words are the
emulator's own: universal defaults, or decisions taken at run time. No per-title rows (the rule of 11-22 / 11-26).

The table: each word `t3fix0439.sh` passes on stock (LAYOUT_WORDS + FIX_WORDS). Columns:
- **shared builds** = whether the live shared lean / normal binaries carry the word (strings of 17cfa2a2 / 36e5233f,
  11-27);
- **default** = its row in `switch_defaults.hpp` (kSoft), if any.

| Word | What it does | Shared builds | Default | Proposal |
|---|---|---|---|---|
| BC5_DIRECT_EAGER_GPU_WRITE=1 | a chunk of guest direct memory that the GPU writes is imported eagerly, not left to the CPU's first touch | carried (lean, normal) | none | **needed**: without it the title faults at 3 s. Universal default if the first and second titles run clean and within noise with it (to measure: memory, since it imports more). Better long-term: the import decided at run time from the GPU's write targets (the submit's memory operands), which is not "learned" (run-time detection) |
| BC5_DIRECT_FLAT_APERTURE_PIECES=1 | the flat-aperture scan also walks chained pieces | carried | none (FLAT_APERTURE=1 is) | universal default beside FLAT_APERTURE; the second and first titles to be run with it |
| BC5_0439_PASS_CONTEXT_CONTROL=1 | the title's CONTEXT_CONTROL passed through, not replaced (cs439, the border-blocks fix of 11-24) | carried | none | universal default after a first- and second-title check; console behaviour (the packet is the title's) |
| BC5_DIRECT_DCC_PRESENT=2 | the DCC display surface decompressed at its flip | carried | **2** | already a default: nothing to do |
| BC5_DIRECT_AGC_EOP_IDENT=1 | end-of-pipe interrupts with the AGC idents | carried | **1** | already a default |
| BC5_DIRECT_IB_CHAIN=1, BC5_DIRECT_IB_CHAIN_FLAT=1 | chained IBs; a compute job's chain laid out flat | carried | **1**, **1** | already defaults |
| BC5_DIRECT_FLAT_APERTURE=1 | the flat-aperture scan | carried | **1** | already a default |
| BC5_0439_SERIAL=c, BC5_0439_PIECE_WAITS=1 | exp 0439's dir439 serial mode; the chained-piece flip-label waits served on the CPU (the film-noise fix, vz439e) | NOT carried | none | they live in exp 0439's private kit only. PIECE_WAITS is the film-noise fix: it must come in as clean code (and, per the replay rule, as a GPU-side wait where possible: the open question of the acb-ring replays). SERIAL: to re-check whether stage 1 still needs it; likely retired |
| BC5_0439_REPLAY_HOST_ONLY=1 | bake 0439t's rule 2 | the candidate | on unless 0 | comes with bake 0439t |
| BC5_0443_PIN, BC5_0439_XQ_GFX / XQ_ACB / XQ_RING, BC5_0439_RR_RECORD, BC5_0439_EOP_FLIP, BC5_0439_VA_DEFER=3, BC5_0439_LABEL_UC=0, BC5_0439_REL_MEM=0 | the pinned (ten-ring) layout and its record; LABEL_UC / REL_MEM are refuted words set to off | NOT carried | none | inert on the shared builds (unknown words). The pinned layout comes with the ten-ring port's bake; LABEL_UC and REL_MEM are deleted, not ported |
| BC5_DIRECT_TIMEOUT_PROBE=1, BC5_DIRECT_UMR_ON_TIMEOUT=1, BC5_GUARD_LEDGER=1 | diagnostics (the timeout probe, the umr dump at a timeout, the guard ledger) | normal only | none | diagnostics: normal build only, never defaults for play |
| BC5_SYSMODULES_PACK_DIR=<game>/fakelib | the game's own fakelib/ as its system-library pack | a launcher word | (play-any.sh sets it for images) | run-time decision already the rule (fakelib is the game's own, 11-25): make play-any.sh / the emulator take `<game dir>/fakelib` for an installed folder too, for every title, when it exists |

What the next bake needs, per item: the first and second titles run with the word on and off, lean and normal, on stock.
That gives the evidence for a universal default; no title may lose. Then the third title runs from the plain shortcut.

## Added 11-27 night: no switch keyed on a title (the maintainer, through the top session)

- **The emulator's last title table goes:** `kTitleDefaults`, its struct, `ApplyTitle`, the title-id detection that only
  it used, and the empty `kTitleForced` (`mknb439.py` item 4). Its three rows for the second title (`BC5_DIRECT_AMM_PRT`,
  `BC5_DIRECT_GPU_CHECK_PRODUCT`, `BC5_DIRECT_SHADOW_LABELS`; exp 0442 rows 11, 16, 17) each get one outcome for every
  title, from `cknb439.sh onoff` part b:
  - off for every title (no row), if the second title runs clean with the word =0 and with all three =0;
  - else on for every title (a kSoft row), if the first and third titles run clean with it =1;
  - else STOP, and a run-time condition read from what the game does is proposed instead.
  The verdict file `raw/nb-verdict.txt` feeds `prepnb439.sh` (`--soft` arguments).
- **The resolution tab's warning** no longer compares the running title's id with the first title's: it shows the same
  neutral text for every title (`mknb439.py` item 5).
- **`cknb439.sh idgrep`:** no quoted title id in the code of the tree's BC5 additions or the backend sources (comments
  stripped). It runs first in `accept`.
- **The launchers' own title tests** are a proposal for him only: `LAUNCHER-TITLE-TESTS-PROPOSAL.md`.
- **Order:** `cknb439.sh onoff` (shared binaries, no build), then `prepnb439.sh` and the build into `d2/priv439n`, then
  `cknb439.sh accept`.
