#!/usr/bin/env bash
# BC5 exp 0439 (tag ts113, 11-27): priv113 = priv112 + mkts113 (mw113 marked-replay waits, eo113 early EOP events, sc113 colour target sizes; dp113: the present waits for the flip decompress; ex113: the exit ladder through the GPU)
# (zb110's gate unchanged.) Prep: prep439f (no va439c2).
# Waits until the box is idle (no lock, no emulator, no compile), holds BOX-LOCK for the compile so no measured run
# starts beside it, and releases the lock when done (only if the line is still ours).
# Run: systemd-run --user --unit=x439b113 --collect --working-directory=$HOME/bc5-work/exp0439/k439 bash zb113.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
L=$HOME/bc5-work/BOX-LOCK
busy() { [ -s "$L" ] || pgrep -x kyty_emulator > /dev/null || [ "$(pgrep -c '^clang|^cc1plus|^cc1$|^ninja|^cargo|^rustc|^make$')" != 0 ]; } # 11-26 evening: also a C or kernel-module build
for _ in $(seq 1 10800); do busy || break; sleep 2; done
busy && { echo "zb113: box never idle"; exit 1; }
MINE="exp 0439 | compile priv113 (qk439, CPU only, about 25 min) | $(date '+%F %T')"
echo "$MINE" > "$L"
rm -rf ../d2/priv113 cs-build113.txt
CS_PREP=f B3_BESIDE=1 CS_HOST=1 CS_BUILD_BESIDE=1 CS_ARMS=XX CS_PRIV=113 CS_CLEAN=0 CS_DEADLINE=$(( $(date +%s) + 3600 )) \
    CS_BASE_PINS="patch 5440a94c normal 36e5233f lean 17cfa2a2 archive b5ae2c16 swd 0a56895c unit b479b513 vout 11f5e977 ajm 44e01c8b a9 402d5d10" \
    CS_VZ=1 CS_MG=1 CS_GV=1 CS_VT=1 CS_FL=1 CS_FO=1 CS_XQ=1 CS_XH=1 CS_WL=1 CS_EF=1 CS_VO=1 CS_EW=1 CS_EW2=1 \
    CS_EW3=1 CS_P443=1 CS_XW=1 CS_DT=1 CS_K6=1 CS_TG=1 CS_UC=1 CS_PM=1 CS_LP=1 CS_PQ=1 CS_SH=1 CS_QK=1 CS_CL=1 CS_PL=1 CS_PL2=1 CS_PL3=1 CS_PL4=1 CS_PL5=1 CS_C105=1 CS_RM=1 CS_RP=1 CS_CW=1 CS_MT=1 CS_C105B=1 CS_TL=1 CS_P109=1 CS_A109=1 CS_RO=1 CS_EO=1 CS_TS=1 CS_TS2=1 CS_TS3=1 CS_TS4=1 CS_DP=1 CS_EX=1 bash slot439cs.sh > raw/slot439b113.txt 2>&1
echo "zb113: slot rc $?"
[ "$(cat "$L" 2>/dev/null)" = "$MINE" ] && : > "$L"
grep -a "error:\|build rc\|STOP\|private normal" cs-build113.txt raw/slot439b113.txt | head -8 | cut -c1-220
