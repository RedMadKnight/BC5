#!/usr/bin/env bash
# BC5 exp 0439 (tag ts114, 11-27): priv114 through the gate (zb114), then the stock proof. The default arm (R82) is now
# TS_KEEP on and REPLAY_HOST_ONLY off. Normal U Performance: default, HOST_ONLY=1, TS_KEEP=0 (sc114 control); lean LU:
# default, HOST_ONLY=1. 180 s each. GPU lines checked after each.
# Run: systemd-run --user --unit=x439p114 --collect -p RuntimeMaxSec=10800 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp114.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
bash zb114.sh > raw/zb114.out 2>&1; echo "zp114: build: $(grep -a "private normal\|error:\|STOP" cs-build114.txt raw/slot439b114.txt 2>/dev/null | tail -2 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build114.txt 2>/dev/null && grep -q "private normal" cs-build114.txt || { echo "zp114: no priv114"; grep -a "error" cs-build114.txt | head -12 | cut -c1-300; exit 1; }
norm() { # <tag> <mode> <words>
    LS_MODE=$2 LS_TL=1 LS_ADD="$3" SESS_ARMS=U:24 LS_PRIV=114 LS_STOCK=1 SESS_TAG=ts114$1 bash zsess439.sh > raw/zsess-ts114$1.out 2>&1
    R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT114 | head -1)
    echo "zp114: normal U $2 [$3]: $(tail -2 raw/zsess-ts114$1.out | tr '\n' ' ') c105 mismatches $(grep -ac 'tag c105): MISMATCH' "$R/play-last.log"); $(tail -1 "$R/play-last.log" | cut -c1-60)"
    grep -a "TextureCache\|EXIT" "$R/play-last.log" | tail -2 | cut -c1-200
    C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}'); grep -a "^c109" "$C/gc/direct.log" | tail -1 | cut -c1-900
    grep -a "^sc113\|^mw113\|^eo113\|^cw114" "$C/gc/direct.log" | tail -12 | cut -c1-700
    python3 -I tl439.py "$HOME/bc5-data/captures/dt439/lsts114${1}1U-tl.txt" 40 170 2>&1 | grep -a "EOP events\|flip rate changes" | cut -c1-400
    [ "$(gk)" = 0 ] || { echo "zp114: GPU line after normal $1: stop"; exit 1; }
}
lean() { # <tag> <words>
    ZLB_ADD="$2" bash zlb439.sh stock 114 $1 1 > raw/zlb-$1-114.out 2>&1; echo "zp114: lean [$2]:"; grep -a "^raw/mh\|game-main 40" raw/zlb-$1-114.out | cut -c1-220
    L=$(ls -td "$HOME"/bc5-work/exp0439/runs/*LU${1}1* 2>/dev/null | head -1); [ -n "$L" ] && grep -a "TextureCache\|== .*exit" "$L/play-lean.log" | tail -2 | cut -c1-160
    [ "$(gk)" = 0 ] || { echo "zp114: GPU line after lean $1: stop"; exit 1; }
}
norm d p ""
norm h p "BC5_0439_REPLAY_HOST_ONLY=1"
echo "zp114: GPU lines $(gk)"
