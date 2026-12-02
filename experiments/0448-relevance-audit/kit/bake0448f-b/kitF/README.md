# Build F of bake 0448f (b): the kit for box step B1

Made on the laptop 2026-12-02 from the unit after `mkf12.py`, `mkf34.py`, `mkf7a.py`, `mkf5a.py`, `mkf7b.py`, `mkf7c.py`
(parts 1-7; part 6 needed no code) and the backend after `mkbe8.py` (part 8). Nothing here has been compiled yet.

| File | md5 (first 8) | What |
|---|---|---|
| `0007-bc5-bake0448f-b.patch` | `e5ee0f48` | the tree's 8 changed files and 5 new headers against the shared tree after bake 0448d; unit `06b21bad` (was `2d2e28cb` in (a)); `src/bc5/pw0439.hpp` is no longer created (nothing includes it) |
| `be-changed/src/direct.cpp` | `2fb13fe4` | part 8: PIECE_WAITS=3 out; the counting busy probes and the pw439 lines only with `BC5_0448_BE_PROBES` (a backend build option, not set) |
| `be-changed/src/policy.cpp`, `state_stack.cpp`, `include/bc5/direct.hpp` | `85aa4072`, `9a6010af`, `5dcd5164` | as in (a) |
| `be-new/include/bc5/cs0439.hpp`, `dk0439.hpp`, `sr0439c.hpp` | `8c77f916`, `565f3d80`, `bae0ebee` | as in (a); `pw0439.hpp` dropped |
| `f4chainF.sh` | made by `../mkchainF.py` from (a)'s `f4chain448.sh` (`50f76b4f`) | (a)'s chain over F, in its own directories (`f4b`, `raw-f4b`, `d/priv448fb`; (a)'s `d/priv448f` stays as the reference); `F4448_BUILD_ONLY=1` = B1 |

On the box: the kit's files in `~/bc5-work/exp0448/bake0448fb-kit/` (the patch, `be-changed/`, `be-new/`), the script in
`~/bc5-work/exp0448/`. B1 (no module needed, no run):

    systemd-run --user --unit=x448f4b --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0448 \
      --setenv=BASE_PINS="<the shared state now>" --setenv=F4448_ENV=$HOME/bc5-work/bc5-run.env --setenv=F4448_BUILD_ONLY=1 \
      bash $HOME/bc5-work/exp0448/f4chainF.sh

The words the strings check accepts as gained include F's three A/B words (`BC5_0448_EXIT_LADDER`, `BC5_0448_PRESENT_POLL`,
`BC5_0448_FLIP_LABEL_BOUND`); a laptop count over the preprocessed unit finds no word lost against the shared unit, in
normal or lean. Expected: 2-3 compile rounds (PLAN B1).

**Round 1 (box, 07:43):** normal built; lean failed on two counters whose declarations slice c fenced and whose uses it
kept (`g_xq_unmapped`, `g_xq_acb_let`). Fixed in `mkf7c.py` (unit `8cc9c6db` -> `d4aef734`, patch `76ec44b1` -> `43975ec0`,
`f4chainF.sh` regenerated). New laptop check `../check/undecl.py <normal pp> <lean pp>`: a namespace-scope name declared
in the normal view and not in the lean view that the lean view still uses (globals `g_`/`t_`/`k` and tagged names). It
finds exactly round 1's two names on `8cc9c6db`, 0 on `d4aef734`, 0 on the unit before slice c and on (a).

**After B2's first run (12-02 08:05):** `../mkf6b.py` (parts 6 for real, ep448, part 3's ends; see ../README.md). Unit
`06b21bad`, patch `e5ee0f48`, `f4chainF.sh` regenerated (its strings check also accepts `BC5_0448_CQ_ONE`). F needs B1 again
(the unit changed); then B2. The A/B words: `BC5_0448_CQ_ONE=1` (part 6), `BC5_0448_FLIP_LABEL_BOUND=1` (5a),
`BC5_0448_PRESENT_POLL=1` (part 4), `BC5_0448_EXIT_LADDER=1` (part 3).
