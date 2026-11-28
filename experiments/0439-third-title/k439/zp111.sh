#!/usr/bin/env bash
# BC5 exp 0439 (tag ts111, 11-27): priv111 through the gate (zb111), then the stock proof with BC5_0439_TS_KEEP OFF (the default arm)
# and ON: normal arm U each (the census line, c105, exit), lean LU each (fps, game-main). GPU lines checked after each.
# Run: systemd-run --user --unit=x439p111 --collect -p RuntimeMaxSec=10800 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp111.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
bash zb111.sh > raw/zb111.out 2>&1; echo "zp111: build: $(grep -a "private normal\|error:\|STOP" cs-build111.txt raw/slot439b111.txt 2>/dev/null | tail -2 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build111.txt 2>/dev/null && grep -q "private normal" cs-build111.txt || { echo "zp111: no priv111"; grep -a "error" cs-build111.txt | head -12 | cut -c1-300; exit 1; }
for t in off on; do
    w=""; [ "$t" = on ] && w="BC5_0439_TS_KEEP=1"
    LS_TL=1 LS_ADD="$w" SESS_ARMS=U:24 LS_PRIV=111 LS_STOCK=1 SESS_TAG=ts111$t bash zsess439.sh > raw/zsess-ts111$t.out 2>&1
    R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT111 | head -1)
    echo "zp111: normal U [$w]: $(tail -2 raw/zsess-ts111$t.out | tr '\n' ' ') c105 mismatches $(grep -ac 'tag c105): MISMATCH' "$R/play-last.log"); $(tail -1 "$R/play-last.log" | cut -c1-60)"
    C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}'); grep -a "^c109" "$C/gc/direct.log" | tail -1 | cut -c1-500
    grep -a "^ts110\|^sc111" "$C/gc/direct.log" | tail -6 | cut -c1-400 # tag ts110 / sc110
    python3 -I tl439.py "$HOME/bc5-data/captures/dt439/lsts111${t}1U-tl.txt" 40 170 2>&1 | grep -a "EOP events\|flip rate changes" | cut -c1-400
    [ "$(gk)" = 0 ] || { echo "zp111: GPU line after normal $t: stop"; exit 1; }
    ZLB_ADD="$w" bash zlb439.sh stock 111 k$t 1 > raw/zlb-k${t}111.out 2>&1; echo "zp111: lean [$w]:"; grep -a "^raw/mh\|game-main 40" raw/zlb-k${t}111.out | cut -c1-220
    [ "$(gk)" = 0 ] || { echo "zp111: GPU line after lean $t: stop"; exit 1; }
done
# 11-27 (the top's addition): the same census lines in Quality (fn439-mode-q), normal, the word off
LS_ADD="BC5_0439_TS_KEEP=1" LS_MODE=q LS_TL=1 SESS_ARMS=U:24 LS_PRIV=111 LS_STOCK=1 SESS_TAG=ts111q bash zsess439.sh > raw/zsess-ts111q.out 2>&1
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT111 | head -1)
echo "zp111: normal U Quality: $(tail -2 raw/zsess-ts111q.out | tr '\n' ' ') $(tail -1 "$R/play-last.log" | cut -c1-60)"
C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}'); grep -a "^c109" "$C/gc/direct.log" | tail -1 | cut -c1-500
grep -a "^ts110\|^sc111" "$C/gc/direct.log" | tail -6 | cut -c1-400
echo "zp111: GPU lines $(gk)"
