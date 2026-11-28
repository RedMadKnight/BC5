#!/usr/bin/env bash
# BC5 exp 0439 (tag va439p, 11-26 evening): after x439p96, priv97 (mode 4) through the gate, then arm W on stock (the third
# title's start with VA_DEFER=4: the MAP/PRT conversion counts, the -EINVAL count, GPU lines unchanged).
# Run: systemd-run --user --unit=x439p97 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp97.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
while systemctl --user is-active -q x439p96; do sleep 10; done
bash zb97.sh > raw/zb97.out 2>&1; echo "zp97: build: $(grep -a "private normal\|error:\|STOP" cs-build97.txt raw/slot439b97.txt 2>/dev/null | tail -3 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build97.txt 2>/dev/null && grep -q "private normal" cs-build97.txt || { echo "zp97: no priv97"; exit 1; }
SESS_ARMS=W:24 LS_PRIV=97 LS_STOCK=1 SESS_TAG=st97 bash zsess439.sh > raw/zsess-st97.out 2>&1; echo "zp97: arm W: $(tail -2 raw/zsess-st97.out | tr '\n' ' ')"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT97 | head -1); tail -1 "$R/play-last.log" | cut -c1-120; grep -a "va439" "$R/play-last.log" | tail -2 | cut -c1-300
echo "zp97: GPU lines $(journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)")"
