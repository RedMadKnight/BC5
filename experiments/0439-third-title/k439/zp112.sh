#!/usr/bin/env bash
# BC5 exp 0439 (tag ts112, 11-27): priv112 through the gate (zb112), then the stock proof. The default arm (R82) is now
# TS_KEEP on (ts112) and REPLAY_HOST_ONLY off. Normal U: default, HOST_ONLY=1 twice; lean LU: default, HOST_ONLY=1 twice, TS_KEEP=0;
# normal Quality default and HOST_ONLY=1 (sc112). 180 s each. GPU lines checked after each.
# Run: systemd-run --user --unit=x439p112 --collect -p RuntimeMaxSec=10800 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp112.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
bash zb112.sh > raw/zb112.out 2>&1; echo "zp112: build: $(grep -a "private normal\|error:\|STOP" cs-build112.txt raw/slot439b112.txt 2>/dev/null | tail -2 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build112.txt 2>/dev/null && grep -q "private normal" cs-build112.txt || { echo "zp112: no priv112"; grep -a "error" cs-build112.txt | head -12 | cut -c1-300; exit 1; }
norm() { # <tag> <mode> <words>
    LS_MODE=$2 LS_TL=1 LS_ADD="$3" SESS_ARMS=U:24 LS_PRIV=112 LS_STOCK=1 SESS_TAG=ts112$1 bash zsess439.sh > raw/zsess-ts112$1.out 2>&1
    R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT112 | head -1)
    echo "zp112: normal U $2 [$3]: $(tail -2 raw/zsess-ts112$1.out | tr '\n' ' ') c105 mismatches $(grep -ac 'tag c105): MISMATCH' "$R/play-last.log"); $(tail -1 "$R/play-last.log" | cut -c1-60)"
    grep -a "TextureCache\|EXIT" "$R/play-last.log" | tail -2 | cut -c1-200
    C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}'); grep -a "^c109" "$C/gc/direct.log" | tail -1 | cut -c1-900
    grep -a "^ts110\|^sc111" "$C/gc/direct.log" | tail -6 | cut -c1-400
    python3 -I tl439.py "$HOME/bc5-data/captures/dt439/lsts112${1}1U-tl.txt" 40 170 2>&1 | grep -a "EOP events\|flip rate changes" | cut -c1-400
    [ "$(gk)" = 0 ] || { echo "zp112: GPU line after normal $1: stop"; exit 1; }
}
lean() { # <tag> <words>
    ZLB_ADD="$2" bash zlb439.sh stock 112 $1 1 > raw/zlb-$1-112.out 2>&1; echo "zp112: lean [$2]:"; grep -a "^raw/mh\|game-main 40" raw/zlb-$1-112.out | cut -c1-220
    L=$(ls -td "$HOME"/bc5-work/exp0439/runs/*LU${1}1* 2>/dev/null | head -1); [ -n "$L" ] && grep -a "TextureCache\|== .*exit" "$L/play-lean.log" | tail -2 | cut -c1-160
    [ "$(gk)" = 0 ] || { echo "zp112: GPU line after lean $1: stop"; exit 1; }
}
norm d p ""
norm h p "BC5_0439_REPLAY_HOST_ONLY=1"
norm i p "BC5_0439_REPLAY_HOST_ONLY=1"
lean jd ""
lean jh "BC5_0439_REPLAY_HOST_ONLY=1"
lean ji "BC5_0439_REPLAY_HOST_ONLY=1"
lean jt "BC5_0439_TS_KEEP=0"
norm q q ""
norm r q "BC5_0439_REPLAY_HOST_ONLY=1"
echo "zp112: GPU lines $(gk)"
