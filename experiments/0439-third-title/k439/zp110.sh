#!/usr/bin/env bash
# BC5 exp 0439 (tag ro110, 11-27): priv110 through the gate (zb110), then the stock proof with the word OFF (the default arm)
# and ON: normal arm U each (the census line, c105, exit), lean LU each (fps, game-main). GPU lines checked after each.
# Run: systemd-run --user --unit=x439p110 --collect -p RuntimeMaxSec=10800 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp110.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
bash zb110.sh > raw/zb110.out 2>&1; echo "zp110: build: $(grep -a "private normal\|error:\|STOP" cs-build110.txt raw/slot439b110.txt 2>/dev/null | tail -2 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build110.txt 2>/dev/null && grep -q "private normal" cs-build110.txt || { echo "zp110: no priv110"; grep -a "error" cs-build110.txt | head -12 | cut -c1-300; exit 1; }
for t in off on; do
    w=""; [ "$t" = on ] && w="BC5_0439_REPLAY_OBSERVE=1"
    LS_TL=1 LS_ADD="$w" SESS_ARMS=U:24 LS_PRIV=110 LS_STOCK=1 SESS_TAG=ro110$t bash zsess439.sh > raw/zsess-ro110$t.out 2>&1
    R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT110 | head -1)
    echo "zp110: normal U [$w]: $(tail -2 raw/zsess-ro110$t.out | tr '\n' ' ') c105 mismatches $(grep -ac 'tag c105): MISMATCH' "$R/play-last.log"); $(tail -1 "$R/play-last.log" | cut -c1-60)"
    C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}'); grep -a "^c109" "$C/gc/direct.log" | tail -1 | cut -c1-500
    grep -a "^ts110\|^sc110" "$C/gc/direct.log" | tail -6 | cut -c1-400 # tag ts110 / sc110
    python3 -I tl439.py "$HOME/bc5-data/captures/dt439/lsro110${t}1U-tl.txt" 40 170 2>&1 | grep -a "EOP events\|flip rate changes" | cut -c1-400
    [ "$(gk)" = 0 ] || { echo "zp110: GPU line after normal $t: stop"; exit 1; }
    ZLB_ADD="$w" bash zlb439.sh stock 110 r$t 1 > raw/zlb-r${t}110.out 2>&1; echo "zp110: lean [$w]:"; grep -a "^raw/mh\|game-main 40" raw/zlb-r${t}110.out | cut -c1-220
    [ "$(gk)" = 0 ] || { echo "zp110: GPU line after lean $t: stop"; exit 1; }
done
# 11-27 (the top's addition): the same census lines in Quality (fn439-mode-q), normal, the word off
LS_MODE=q LS_TL=1 SESS_ARMS=U:24 LS_PRIV=110 LS_STOCK=1 SESS_TAG=ro110q bash zsess439.sh > raw/zsess-ro110q.out 2>&1
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT110 | head -1)
echo "zp110: normal U Quality: $(tail -2 raw/zsess-ro110q.out | tr '\n' ' ') $(tail -1 "$R/play-last.log" | cut -c1-60)"
C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}'); grep -a "^c109" "$C/gc/direct.log" | tail -1 | cut -c1-500
grep -a "^ts110\|^sc110" "$C/gc/direct.log" | tail -6 | cut -c1-400
echo "zp110: GPU lines $(gk)"
