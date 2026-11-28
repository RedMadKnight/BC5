#!/usr/bin/env bash
# BC5 exp 0439 (tag va439l, 11-26 night): priv99 through the gate, then arm T on stock with the VA-op log on (VA_DEFER=3):
# the log's line rate and fsync time, exit, GPU lines.
# Run: systemd-run --user --unit=x439p98 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp99.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
bash zb99.sh > raw/zb99.out 2>&1; echo "zp99: build: $(grep -a "private normal\|error:\|STOP" cs-build99.txt raw/slot439b99.txt 2>/dev/null | tail -3 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build99.txt 2>/dev/null && grep -q "private normal" cs-build99.txt || { echo "zp99: no priv99"; exit 1; }
SESS_ARMS=T:24 LS_PRIV=99 LS_STOCK=1 LS_VALOG=1 LS_COAL=1 LS_RES=1 SESS_TAG=st99 bash zsess439.sh > raw/zsess-st99.out 2>&1; echo "zp99: arm T: $(tail -2 raw/zsess-st99.out | tr '\n' ' ')"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT99 | head -1); tail -1 "$R/play-last.log" | cut -c1-120; grep -a "va439" "$R/play-last.log" | tail -2 | cut -c1-300
L=$(ls -t "$HOME"/bc5-data/captures/dt439/lsst991T-valog.txt 2>/dev/null | head -1); [ -n "$L" ] && { echo "zp99: log $L: $(wc -l < "$L") lines, $(du -k "$L" | cut -f1) KiB, first $(head -1 "$L" | cut -c1-60), last $(tail -1 "$L" | cut -c1-60)"; awk '{print $3}' "$L" | sort | uniq -c; }
echo "zp99: GPU lines $(journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)")"
C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}'); grep -a "^mg439" "$C/gc/direct.log" | tail -2 | cut -c1-260
