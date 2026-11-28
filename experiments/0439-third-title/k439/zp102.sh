#!/usr/bin/env bash
# BC5 exp 0439 (tag pl439b, 11-27): priv102 through the gate (zb102), then its stock proof with BC5_0439_PL_FORCE=1:
# (a) normal arm U, a 100-s bound (the window's quit mid-scene); (b) one lean LU run (the bound's SIGTERM). Each must show
# "exit drain armed" and the new exit-drain line ("N submit(s) in progress at the flag, M after t s; ...") in its own log
# (normal: play-last.log of the run; lean: the run dir's play-lean.log), exit, GPU lines 0.
# Run: systemd-run --user --unit=x439p102 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp102.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
bash zb102.sh > raw/zb102.out 2>&1; echo "zp102: build: $(grep -a "private normal\|error:\|STOP" cs-build102.txt raw/slot439b102.txt 2>/dev/null | tail -2 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build102.txt 2>/dev/null && grep -q "private normal" cs-build102.txt || { echo "zp102: no priv102"; grep -a "error" cs-build102.txt | head -12 | cut -c1-300; exit 1; }
for lb in normal lean; do printf "zp102: %s pl439b strings %s\n" $lb "$(strings ../d2/priv102/$lb/kyty_emulator | grep -c 'in progress at the flag')"; done
SESS_ARMS=U:24 LS_PRIV=102 LS_STOCK=1 LS_PLF=1 LS_BOUND=100 SESS_TAG=pf102 bash zsess439.sh > raw/zsess-pf102.out 2>&1; echo "zp102: (a) normal U + PL_FORCE, 100 s: $(tail -2 raw/zsess-pf102.out | tr '\n' ' ')"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT102 | head -1); grep -a "tag pl439" "$R/play-last.log" | cut -c1-260; tail -1 "$R/play-last.log" | cut -c1-120
[ "$(gk)" = 0 ] || { echo "zp102: GPU line after (a): stop"; exit 1; }
ZLB_ADD="BC5_0439_PL_FORCE=1" bash zlb439.sh stock 102 pq 1 > raw/zlb-pq102.out 2>&1; echo "zp102: (b) lean LU + PL_FORCE:"; grep -a "^==\|^   \|^raw\|tag pl439\|^zlb" raw/zlb-pq102.out | cut -c1-260
echo "zp102: GPU lines $(gk)"
