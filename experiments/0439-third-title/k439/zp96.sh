#!/usr/bin/env bash
# BC5 exp 0439 (tag va439s, 11-26 evening): priv96 through the gate, its stock proof zqp5 (VA_DEFER=3, the forced stall),
# then arm T on stock (the third title's start with VA_DEFER=3: REPLACE ops, scratch grows, the plain-UNMAP counter).
# Run: systemd-run --user --unit=x439p96 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp96.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
bash zb96.sh > raw/zb96.out 2>&1; echo "zp96: build: $(grep -a "private normal\|error:\|STOP" cs-build96.txt raw/slot439b96.txt 2>/dev/null | tail -3 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build96.txt 2>/dev/null && grep -q "private normal" cs-build96.txt || { echo "zp96: no priv96"; exit 1; }
bash zqp5439.sh > raw/zqp5.out 2>&1; echo "zp96: proof: $(head -2 raw/zqp5.out | tr '\n' ' ' | cut -c1-200)"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQP96 | head -1); grep -a "va439" "$R/play-last.log" | tail -2 | cut -c1-300; grep -a "va439: at stall" "$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}')/gc/direct.log" | cut -c1-200
SESS_ARMS=T:24 LS_PRIV=96 LS_STOCK=1 SESS_TAG=st96 bash zsess439.sh > raw/zsess-st96.out 2>&1; echo "zp96: arm T: $(tail -2 raw/zsess-st96.out | tr '\n' ' ')"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT96 | head -1); tail -1 "$R/play-last.log" | cut -c1-120; grep -a "va439" "$R/play-last.log" | tail -2 | cut -c1-300; grep -a "va439: at stall" "$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}')/gc/direct.log" | cut -c1-200
echo "zp96: GPU lines $(journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)")"
