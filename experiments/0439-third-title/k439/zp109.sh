#!/usr/bin/env bash
# BC5 exp 0439 (tag p109, 11-27): priv109 through the gate (zb109), then the stock proof with the build's DEFAULT arm (R82):
# (a) normal arm U, no words, with the frame timeline (LS_TL=1) -> tl439.py's report; (b) normal arm U, BC5_0439_REL_MEM=1
# MTYPE=0; (c) lean LU, no words; (d) lean LU, REL_MEM=1. On stock REL_MEM is off by default, so (a) is also "REL_MEM=0".
# Run: systemd-run --user --unit=x439p109 --collect -p RuntimeMaxSec=10800 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp109.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
bash zb109.sh > raw/zb109.out 2>&1; echo "zp109: build: $(grep -a "private normal\|error:\|STOP" cs-build109.txt raw/slot439b109.txt 2>/dev/null | tail -2 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build109.txt 2>/dev/null && grep -q "private normal" cs-build109.txt || { echo "zp109: no priv109"; grep -a "error" cs-build109.txt | head -12 | cut -c1-300; exit 1; }
for a in "a::LS_TL=1" "b:BC5_0439_REL_MEM=1 BC5_0439_MTYPE=0:"; do
    t=${a%%:*}; r=${a#*:}; w=${r%%:*}; e=${r#*:}
    env $e LS_ADD="$w" SESS_ARMS=U:24 LS_PRIV=109 LS_STOCK=1 SESS_TAG=tl109$t bash zsess439.sh > raw/zsess-tl109$t.out 2>&1
    R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT109 | head -1)
    echo "zp109: ($t) normal U [$w]: $(tail -2 raw/zsess-tl109$t.out | tr '\n' ' ') c105 mismatches $(grep -ac 'tag c105): MISMATCH' "$R/play-last.log"); $(tail -1 "$R/play-last.log" | cut -c1-60)"
    grep -a "tag p109" "$R/play-last.log" | tail -2 | cut -c1-400
    [ "$(gk)" = 0 ] || { echo "zp109: GPU line after ($t): stop"; exit 1; }
done
TL=$(ls -t "$HOME"/bc5-data/captures/dt439/lstl109a1U-tl.txt 2>/dev/null | head -1); [ -n "$TL" ] && { echo "zp109: timeline $TL ($(wc -l < "$TL") events)"; python3 -I tl439.py "$TL" 40 170 | head -40; }
bash zlb439.sh stock 109 en 1 > raw/zlb-en109.out 2>&1; echo "zp109: (c) lean, no words:"; grep -a "^raw/mh\|game-main 40\|^==" raw/zlb-en109.out | cut -c1-240
ZLB_ADD="BC5_0439_REL_MEM=1" bash zlb439.sh stock 109 er 1 > raw/zlb-er109.out 2>&1; echo "zp109: (d) lean, REL_MEM=1:"; grep -a "^raw/mh\|game-main 40\|^==" raw/zlb-er109.out | cut -c1-240
echo "zp109: GPU lines $(gk)"
