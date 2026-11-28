#!/usr/bin/env bash
# BC5 exp 0439 (tag tl108, 11-27): priv108 through the gate (zb108), then the stock proof with the build's DEFAULT arm (R82):
# (a) normal arm U, no words, with the frame timeline (LS_TL=1) -> tl439.py's report; (b) normal arm U, BC5_0439_REL_MEM=1
# MTYPE=0; (c) lean LU, no words; (d) lean LU, REL_MEM=1. On stock REL_MEM is off by default, so (a) is also "REL_MEM=0".
# Run: systemd-run --user --unit=x439p108 --collect -p RuntimeMaxSec=10800 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp108.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
bash zb108.sh > raw/zb108.out 2>&1; echo "zp108: build: $(grep -a "private normal\|error:\|STOP" cs-build108.txt raw/slot439b108.txt 2>/dev/null | tail -2 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build108.txt 2>/dev/null && grep -q "private normal" cs-build108.txt || { echo "zp108: no priv108"; grep -a "error" cs-build108.txt | head -12 | cut -c1-300; exit 1; }
for a in "a::LS_TL=1" "b:BC5_0439_REL_MEM=1 BC5_0439_MTYPE=0:"; do
    t=${a%%:*}; r=${a#*:}; w=${r%%:*}; e=${r#*:}
    env $e LS_ADD="$w" SESS_ARMS=U:24 LS_PRIV=108 LS_STOCK=1 SESS_TAG=tl108$t bash zsess439.sh > raw/zsess-tl108$t.out 2>&1
    R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT108 | head -1)
    echo "zp108: ($t) normal U [$w]: $(tail -2 raw/zsess-tl108$t.out | tr '\n' ' ') c105 mismatches $(grep -ac 'tag c105): MISMATCH' "$R/play-last.log"); $(tail -1 "$R/play-last.log" | cut -c1-60)"
    [ "$(gk)" = 0 ] || { echo "zp108: GPU line after ($t): stop"; exit 1; }
done
TL=$(ls -t "$HOME"/bc5-data/captures/dt439/lstl108a1U-tl.txt 2>/dev/null | head -1); [ -n "$TL" ] && { echo "zp108: timeline $TL ($(wc -l < "$TL") events)"; python3 -I tl439.py "$TL" 40 170 | head -40; }
bash zlb439.sh stock 108 dn 1 > raw/zlb-dn108.out 2>&1; echo "zp108: (c) lean, no words:"; grep -a "^raw/mh\|game-main 40\|^==" raw/zlb-dn108.out | cut -c1-240
ZLB_ADD="BC5_0439_REL_MEM=1" bash zlb439.sh stock 108 dr 1 > raw/zlb-dr108.out 2>&1; echo "zp108: (d) lean, REL_MEM=1:"; grep -a "^raw/mh\|game-main 40\|^==" raw/zlb-dr108.out | cut -c1-240
echo "zp108: GPU lines $(gk)"
