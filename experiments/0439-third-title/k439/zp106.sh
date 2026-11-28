#!/usr/bin/env bash
# BC5 exp 0439 (tag rm439, 11-27): priv106 through the gate (zb106), then the stock proof: (a) normal arm U 180 s with BC5_0439_REL_MEM=1 (default off on stock): the c105
# check (0 MISMATCH lines) and rm439's count lines; (b) one lean LU run: fps and game-main's time against the baselines.
# Run: systemd-run --user --unit=x439p106 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp106.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
bash zb106.sh > raw/zb106.out 2>&1; echo "zp106: build: $(grep -a "private normal\|error:\|STOP" cs-build106.txt raw/slot439b106.txt 2>/dev/null | tail -2 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build106.txt 2>/dev/null && grep -q "private normal" cs-build106.txt || { echo "zp106: no priv106"; grep -a "error" cs-build106.txt | head -12 | cut -c1-300; exit 1; }
SESS_ARMS=U:24 LS_PRIV=106 LS_STOCK=1 LS_ADD=BC5_0439_REL_MEM=1 SESS_TAG=rm106 bash zsess439.sh > raw/zsess-rm106.out 2>&1; echo "zp106: (a) normal U: $(tail -2 raw/zsess-rm106.out | tr '\n' ' ')"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT106 | head -1); grep -a "tag rm439\|tag c105" "$R/play-last.log" | tail -6 | cut -c1-220; echo "zp106: (a) c105 mismatch lines: $(grep -ac 'tag c105): MISMATCH' "$R/play-last.log")"; tail -1 "$R/play-last.log" | cut -c1-100
[ "$(gk)" = 0 ] || { echo "zp106: GPU line after (a): stop"; exit 1; }
ZLB_ADD=BC5_0439_REL_MEM=1 bash zlb439.sh stock 106 rs 1 > raw/zlb-rs106.out 2>&1; grep -a "^raw/mh\|game-main 40\|tag pl439\|^zlb" raw/zlb-rs106.out | cut -c1-260
echo "zp106: GPU lines $(gk)"
