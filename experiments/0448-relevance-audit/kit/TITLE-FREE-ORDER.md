# The title-free build: order of installation, one page (exp 0448, 2026-12-01)

For the top session. Every step is the top session's to run; steps 4 to 6 change the maintainer's files and wait
for his word. Nothing here was run on the box by the session that wrote it.

| # | Step | With | It is done when |
|---|---|---|---|
| 1 | The candidate: build and three titles | `tfchain448.sh` (part A: with `mktf448.py`, `mkdf448.py`, `tfgrep448.py`, `fixbox448c.py`, `fixbox448t.py`) | the grep finds nothing; lean and normal each lose the two list words and gain none; `t3-n`, `t1-n`, `t2-n` are clean, each with its settings file proved; the second title's line for the 60 s after the keys shows no second without a frame |
| 2 | The pins | the chain's build line gives NEW_N, NEW_L, NEW_A; `swap0448c.sh newt` prints NEW_T | `pins0448c.inc` has no TO-FILL left |
| 3 | The swap of the shared builds | `swap0448c.sh check`, then `swap` (kit `bake0448c`); undo `undo0448c.sh` | the swap's line reads back the tree diff, the three binaries and the unchanged export; kept: `*.before-0448c` |
| 4 | The launchers, check | `titlefree448.sh check` (part B) with DRY_PATHS: an installed folder, a package, an image | "check: ok; nothing written" and the three dry starts go to the one script |
| 5 | The launchers, install | `titlefree448.sh install` | the three files read back; kept: `play-any.sh.before-titlefree`, `bc5-run.env.before-titlefree`; undo `titlefree448.sh undo` |
| 6 | The acceptance through the new launcher | the three titles, lean and normal, each started as `BC5_LEAN=0|1 play-any.sh <path>` with the one settings file | each presents to its end; memory per run; no fault record, no GPU line |
| 7 | The maintainer is told | after step 6 only | |

Why this order: the build must hold the import rule and the flip order before the settings file loses its lines
(step 5 removes the flip deferral from the file; before step 3 the third title needs it). If step 1's `t3-n` ends
at 3 s, the normal run's lines "[bc5] exp 0448 (tag df448)" say why a flip was left compressed, and steps 2 to 7
wait.

Undo, newest first: `titlefree448.sh undo`; `undo0448c.sh`. Each reads its kept copies back by checksum.

What the maintainer has to answer before step 5 (part B's list): the second title opens in the window mode he
last chose, not forced fullscreen; his saves of the second title stay where they are (the one script uses that
folder when it holds the game's saves).

Step 6 needs a runner around the new launcher. The existing runners derive their own launcher from one of the two
per-title scripts, which the new `play-any.sh` no longer calls; their variant for `play-title.sh` is not in this
kit yet (it needs the runners' current text from the box).
