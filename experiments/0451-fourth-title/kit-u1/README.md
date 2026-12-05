# Kit u1 (exp 0451): the shared swap from kitS9 to t4t's sources

The kit for the top session's swap of the shared builds, in exp 0448's format: a frs-style chain (`u451chain.sh`,
build only), a pins file (`pins0451u1.inc`), a swap (`swap0451u1.sh`) and an undo to kitS9 (`undo0451u1.sh`). On the
box it lives in `~/bc5-work/exp0451/bake0451u1-kit`, made by `mkkit451.py` from kitS9's kit and t4t's sources.

## What changes

Twelve tree files, nothing in the backend (`BE_CHANGED` is empty; the archive stays `26d34fd0`):

| File | kitS9 | u1 | Tags |
|---|---|---|---|
| `src/libs/bc5LleAgc.cpp` | `fbed7a8f` | `3996bf6c` | ai451, ap451 (GPU PRT pages), ec451, ce451, survey: sdkver, workaround, toolrange |
| `src/loader/runtimeLinker.cpp` | `764ffcd8` | `51037718` | tr451 |
| `src/libs/libAmpr.cpp` | `23d160b2` | `b4389ada` | ap451 |
| `src/libs/libPad.cpp` | `b9940ebe` | `20d5e588` | mkr451p (pad) |
| `src/libs/libSysmodule.cpp` | `80f69373` | `94828f01` | mkr451p (sysmodule) |
| `src/libs/audio.cpp` | `41ca502f` | `29074957` | mkr451p (audio out) |
| `src/libs/libAudio.cpp` | `09d0d249` | `23f0798a` | mkr451p (audio out) |
| `src/libs/network.cpp` | `dd83cb73` | `5ce2a0f0` | mkr451p (net) |
| `src/libs/libNet.cpp` | `150d60ef` | `fb749799` | mkr451p (net, NpEntitlementAccess), survey: NpEntitlementAccess |
| `src/libs/libs.cpp` | `dfbf03f6` | `374f7512` | mkr451p (content) |
| `src/libs/libKernel.cpp` | `3eb71c6c` | `cea19fb0` | mkr451p (kernel), survey: `_umtx_op` |
| `src/libs/libNpCommerceDialog.cpp` | `c62b928a` | `7432df28` | survey: the PS Store icon pair |

Each change has its own word, on unless "0", in normal and lean (`EXTRA_GAINED`, 18 words):
`BC5_0451_APPINFO`, `_TLS_R8`, `_AMM_PRT`, `_EF_CLAIM`, `_CHAIN_END`, `_AP_PAD`, `_AP_SYSMOD`, `_AP_AUDIOOUT`, `_AP_NET`,
`_AP_CONTENT`, `_AP_NPEA`, `_AP_KERNEL`, `_SV_UMTX`, `_SV_NPEA`, `_SV_NPCOMMERCE`, `_SV_SDKVER`, `_SV_WORKAROUND`,
`_SV_TOOLRANGE`. The catchers of exp 0451 (lw451 and the earlier ones) are not in it.

## Acceptance

On t4t, the build of the same twelve files (normal `b6787621`, lean `4e33a8ec`): the fourth title normal 3/3 and lean
2/2 (`RUNS.md`, "t4t"), the other three titles 11/11 clean ("Top acceptance u1"). ce451 printed nothing on the
other three titles.

## B1 (build only)

```
systemd-run --user --unit=x451u1 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0451 \
  --setenv=U451_BUILD_ONLY=1 bash $HOME/bc5-work/exp0451/bake0451u1-kit/u451chain.sh
```

The chain checks every kitS9 pin, copies `new/` over priv448frs9's sources, and greps `new/` for title-specific names
(exp 0448's `tfgrep448.py`). It builds normal and lean with the shared compile commands into `d/priv451u1` and
checks the switch words: nothing lost, gained exactly `EXTRA_GAINED`. It also computes the tree diff the swap will
leave, from a scratch clone, and fills `NEW_N`, `NEW_L` and `NEW_T` into the pins file.

### B1 result (2026-12-05 06:44 to 06:51, boot a9340087)

- Every kitS9 pin read as expected; the title-specific grep is clean.
- Built into `~/bc5-work/exp0451/d/priv451u1`: normal `aa32fc93`, lean `94d0f4d0`, archive `26d34fd0` (the shared
  one, copied). Words: each build gained exactly the 18 and lost none.
- Not byte-identical to the accepted t4t (`b6787621` / `4e33a8ec`): the build directory's path is compiled in
  (1,495 path strings in normal, 1,157 in lean; `.rodata` +128 / +64 bytes). The sources are identical file for file.
  The lean code disassembled with every address and offset stripped is the same, line for line (3,712,223 lines, 0
  differ). `.text` has the same size in both builds.
- Tree diff after the swap, `NEW_T` = `9c696ac7`. The chain's first scratch clone read `0496b219` and not
  `56c441ae`: the tree's new files sit in its index, so its diff shows them, and a plain `git apply` leaves them
  untracked. With `apply --index` it reads `56c441ae`; the chain now uses that. The value was computed by hand with
  the chain's commands and filled in.
- `swap0451u1.sh check`: ok (06:52:50).

| File (box kit) | md5 |
|---|---|
| `u451chain.sh` | `d67e77bf` (with `--index`; the B1 ran `9ede35dc`) |
| `pins0451u1.inc` | `e19f514b` (filled) |
| `swap0451u1.sh` / `undo0451u1.sh` | `4ab3ec46` / `d9fb95b7` |
| `mkkit451.py` | `fb4c98f4` |

## Swap and undo (the top)

```
bash ~/bc5-work/exp0451/bake0451u1-kit/swap0451u1.sh check
DRY_PATHS="<one path per line>" bash ~/bc5-work/exp0451/bake0451u1-kit/swap0451u1.sh swap
bash ~/bc5-work/exp0451/bake0451u1-kit/undo0451u1.sh            # back to kitS9; kitS9's own undo only after it
```
