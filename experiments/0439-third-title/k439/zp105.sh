#!/usr/bin/env bash
# BC5 exp 0439 (tag c105, 11-27): priv105 through the gate (zb105); its stock proof: (a) normal arm U, 180 s, every cache
# hit checked against a fresh walk ("c105: N cache hits, M mismatches" lines, expected 0 mismatches); then (b) the lean A/B
# on stock, alternating priv104 and priv105 lean, three runs each (zlb439.sh with game-main's /proc time beside MangoHud).
# Run: systemd-run --user --unit=x439p105 --collect -p RuntimeMaxSec=10800 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp105.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
bash zb105.sh > raw/zb105.out 2>&1; echo "zp105: build: $(grep -a "private normal\|error:\|STOP" cs-build105.txt raw/slot439b105.txt 2>/dev/null | tail -2 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build105.txt 2>/dev/null && grep -q "private normal" cs-build105.txt || { echo "zp105: no priv105"; grep -a "error" cs-build105.txt | head -12 | cut -c1-300; exit 1; }
SESS_ARMS=U:24 LS_PRIV=105 LS_STOCK=1 SESS_TAG=cc105 bash zsess439.sh > raw/zsess-cc105.out 2>&1; echo "zp105: (a) normal U: $(tail -2 raw/zsess-cc105.out | tr '\n' ' ')"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT105 | head -1); grep -a "tag c105" "$R/play-last.log" | tail -4 | cut -c1-220; echo "zp105: (a) mismatch lines: $(grep -ac 'tag c105): MISMATCH' "$R/play-last.log")"
[ "$(gk)" = 0 ] || { echo "zp105: GPU line after (a): stop"; exit 1; }
grep -aq 'tag c105): MISMATCH' "$R/play-last.log" && { echo "zp105: mismatches: no A/B"; exit 1; }
for k in 1 2 3; do
    bash zlb439.sh stock 104 a$k 1 > raw/zlb-ab104-$k.out 2>&1; grep -a "^raw/mh\|game-main 40" raw/zlb-ab104-$k.out | sed "s/^/A104 $k: /" | cut -c1-260
    bash zlb439.sh stock 105 b$k 1 > raw/zlb-ab105-$k.out 2>&1; grep -a "^raw/mh\|game-main 40" raw/zlb-ab105-$k.out | sed "s/^/B105 $k: /" | cut -c1-260
    [ "$(gk)" = 0 ] || { echo "zp105: GPU line in the A/B: stop"; exit 1; }
done
echo "zp105: GPU lines $(gk)"
