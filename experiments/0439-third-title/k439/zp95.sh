#!/usr/bin/env bash
# BC5 exp 0439 (tag va439r, 11-26 evening): priv95 through the gate, then its stock proof zqp4 (VA_DEFER=3).
# Run: systemd-run --user --unit=x439p95 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp95.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
bash zb95.sh > raw/zb95.out 2>&1; echo "zp95: build: $(tail -3 raw/zb95.out | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build95.txt 2>/dev/null && grep -q "private normal" cs-build95.txt || { echo "zp95: no priv95"; exit 1; }
bash zqp4439.sh > raw/zqp4.out 2>&1; echo "zp95: proof done"; cat raw/zqp4.out | cut -c1-220
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQP95 | head -1); grep -a "va439" "$R/play-last.log" | tail -3 | cut -c1-260
