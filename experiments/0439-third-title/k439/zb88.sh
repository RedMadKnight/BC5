#!/usr/bin/env bash
# BC5 exp 0439 (tag ac439, 11-26): the priv88 (sampler v7) compile, plus lp439 (the label timeline) for the pin boot; starts after the v7 reruns (x439v7b).
# Waits until the box is idle (no lock, no emulator, no compile), holds BOX-LOCK for the compile so no measured run
# starts beside it, and releases the lock when done (only if the line is still ours).
# Run: systemd-run --user --unit=x439b88 --collect --working-directory=$HOME/bc5-work/exp0439/k439 bash zb88.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
L=$HOME/bc5-work/BOX-LOCK
busy() { [ -s "$L" ] || pgrep -x kyty_emulator > /dev/null || [ "$(pgrep -c '^clang|^cc1plus|^ninja|^cargo|^rustc')" != 0 ]; }
for _ in $(seq 1 14400); do systemctl --user is-active -q x439v7b || break; sleep 2; done
# the top session's order (11-26 12:3x): after exp 0446's chain, whose last arm writes captures/dt439/v7f-gw.txt
# (12:5x: exp 0446 drops its priv87 arm and runs the second title on priv88: the build takes the next free gap)
for _ in $(seq 1 10800); do busy || break; sleep 2; done
busy && { echo "zb88: box never idle"; exit 1; }
MINE="exp 0439 | compile priv88 (v7, CPU only) | $(date '+%F %T')"
echo "$MINE" > "$L"
rm -rf ../d2/priv88 cs-build88.txt
B3_BESIDE=1 CS_HOST=1 CS_BUILD_BESIDE=1 CS_ARMS=XX CS_PRIV=88 CS_CLEAN=0 CS_DEADLINE=$(( $(date +%s) + 3600 )) \
    CS_BASE_PINS="patch 8a9ed0cf normal 5727b07f lean 94a6513c archive 09567e4a swd 7af89ba1 unit ea564dbd vout 6785425e ajm 971b3d66 a9 c2f248cb" \
    CS_VZ=1 CS_VLON=1 CS_MG=1 CS_GV=1 CS_VT=1 CS_FL=1 CS_FO=1 CS_XQ=1 CS_XH=1 CS_WL=1 CS_EF=1 CS_VO=1 CS_EW=1 CS_EW2=1 \
    CS_EW3=1 CS_P443=1 CS_XW=1 CS_DT=1 CS_K6=1 CS_TG=1 CS_UC=1 CS_PM=1 CS_LP=1 bash slot439cs.sh > raw/slot439b88.txt 2>&1
echo "zb88: slot rc $?"
[ "$(cat "$L" 2>/dev/null)" = "$MINE" ] && : > "$L"
grep -a "error:\|build rc\|STOP\|private normal" cs-build88.txt | head -5 | cut -c1-200
