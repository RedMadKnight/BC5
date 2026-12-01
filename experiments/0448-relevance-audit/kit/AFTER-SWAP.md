# 0448: which kits need what after the swap of bake 0448a

After the swap the shared tree's unit is `6c191c41` (cut 1 is in it), the export's `direct.cpp` is `c666fb63`,
`switch_defaults.hpp` is `20a9663f`. Every kit below was written against the live unit `b479b513`.

| Kit | After the swap | State |
|---|---|---|
| `kit/prep0448a.sh` + `kit/chain0448a.sh` (cut 2 with `C448`, the lean cut with `L448`) | Rebased: the prep tells the base by the tree's unit. On `6c191c41` it does not apply `mk0448a.py`, requires the export and the defaults header to be cut 1's, requires `C448` or `L448`, and expects no cut-1 word to be lost again | Done. Stand-in run on both bases: `C448=esf L448=jg` gives the same unit `5b752d6e` and the same `direct.cpp` `f5079726` from either; the lost-word list is cut 1's plus `BC5_DIRECT_SKIP_PGM` on the live base and `BC5_DIRECT_SKIP_PGM` alone on the swapped one |
| `kit/mk0448c.py` (cut 2, block 1) | Works as it is: it requires cut 1's files | Nothing to do |
| `kit/mk0448d.py` (cut 2, block 2) | Works as it is: the check pass is not touched by cut 1 (pins `f07ba4bf` / `389f6add` / `0ef8a4fe`) | Nothing to do |
| `kit/mk0448l.py` (lean cut 1), `kit/mk0448b.py` (the unit's backend-kind reference) | Work on either unit (anchors checked on `6c191c41`) | Nothing to do |
| `census/cschain448.sh` + `census/mkcs448.py` | Rebased: the chain accepts either unit; the patch applies to both with all 26 anchors (`b479b513` -> `d86dbcfe`, `6c191c41` -> `3906529d`), and the lean view of the patched unit equals its base in both | Done |
| `kit/mk0448a.py`, `bake/mkbake0448.sh`, `bake/swap0448a.sh` | Records of the bake; not run again | Nothing to do |
| `kit/ck0448.sh` (the stock census unit) | Reads the shared builds through exp 0439's runners; no unit pin | Nothing to do |
| The chain's `BASE_PINS` | The shared-state line read AFTER the swap (the record names the seven values that change) | The caller's |

Not mine and also pinned to `b479b513`: exp 0439's preps (the bake record names them).

One thing the rebase does not cover: a private build made BEFORE the swap (`priv448ac`, `privcs448`) stays a build of
the pre-swap sources. Its unit text is the same as a post-swap build's of the same tags (shown above for cut 2 and the
lean cut), so its results stand; `E448_REUSE=1` reuses it, since the reuse test compares the files, not the base.

## After the real swap (2026-11-29 06:28): the base is bake 0448a as swapped, parts a t p

The table above was written for a swap of part a alone (unit `6c191c41`), which never happened. The shared tree's
unit is `49237a33`, the export's `direct.cpp` `c666fb63`, `switch_defaults.hpp` `716a58d0`, and the export holds
`include/bc5/post_rule.hpp` (`49d9ca66`). `BASE_PINS`:
`patch 424e40ba normal ff0546ca lean 761f783a archive 2d7c152a swd 716a58d0 unit 49237a33 vout 11f5e977 ajm 44e01c8b a9 3a76afd1`

| Kit | On the new base | State |
|---|---|---|
| `kit/prep0448a.sh` | A third base, told by the unit `49237a33`: `mk0448a.py` is not applied; `T448` and `P448` are refused (both cuts are in the tree); the export must be the bake's; `post_rule.hpp` is taken from the export into `be/`, so the build script's copy puts it in both include places (the unit includes it); `C448`, `L448`, `S448` or `W448` must name something | Done |
| `kit/chain0448a.sh` | On that base the private directory is `d/priv448b<letters>` and the results `rawb-<letters>`, so nothing shares a name with a build made before the swap. The A/B table's fix is in (each row reads its own run's file) | Done |
| `kit/mk0448c.py`, `mk0448d.py`, `mk0448l.py`, `mk0448s.py`, `mk0448w.py` | Unchanged files; every place is found in the new unit | Nothing to do |
| `census/dechain448v4b.sh`, `dechain448v5b.sh` | See `../census/README.md` | Done |
| `census/cschain448.sh` + `mkcs448.py` | NOT rebased, and not a matter of pins: the patcher carries its own form of the post fix (its part f) and changes the lines cut P rewrote, so four of its places are gone from the new unit. It needs part f taken out and the hooks of parts a and e re-seated on cut P's lines | Open |

What the prep gives on the new base (stand-in: a copy of the live tree with the bake patch, the export with the
backend patch and the header):

| Tags | The unit `49237a33` -> | `direct.cpp` `c666fb63` -> | Words lost on purpose |
|---|---|---|---|
| `C448=esf` (cut 2, blocks 1 and 2) | `59d83f87` (+1 -27) | `f5079726` (+3 -94); the check pass `a06f9660` / `d8d5b6d0`, its test `f7d10fdd` | `BC5_DIRECT_SKIP_PGM` |
| `C448=esfrz` (blocks 1 to 4) | `aea478b8` (+5 -268) | `f5079726` | `BC5_DIRECT_SKIP_PGM` |
| `L448=jg` (lean cut 1) | `c4d6c5d1` (+12) | unchanged | none |
| `S448=s` (the seams) | `fe3fb7fe` (+12) | unchanged | none |
| `L448=jg S448=sq` | `fb1104f2` (+26); `switch_defaults.hpp` `b4fd4c7e` (+2) | unchanged | `BC5_DIRECT_JOURNAL_QUIET` |
| `C448=esfrz L448=jg S448=sq` | `5d5718d9` (+31 -268); `switch_defaults.hpp` `b4fd4c7e` | `f5079726` | both words |
| `W448=eqg` (cut W, not for a build now) | `1c8aea6c`, the very unit of the a t w p build that was made before | unchanged | none |

- `T448=t` and a run with no tag at all are refused, each with its own line.
- The unit and `direct.cpp` of `C448=esf` differ from the values this file gave for the old bases (`5b752d6e`): the
  base under them now has cut T and cut P. `direct.cpp` `f5079726` is the same, since neither cut touches it beyond
  the bake's own four lines.
- Not compiled anywhere yet on this base: the box's build is the first.
