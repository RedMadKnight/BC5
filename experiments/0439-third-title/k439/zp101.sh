#!/usr/bin/env bash
# BC5 exp 0439 (tag pl439, 11-27): priv101 through the gate (zb101), then the stock proof of pl439's code with
# BC5_0439_PL_FORCE=1: (a) normal, arm U on stock, 180 s: "exit drain armed" and, at the bound's quit, "exit drain:" with the
# counts, exit 0, GPU lines 0; (b) lean, one LU run on stock with the same word: the lean record, placement, F4 gate and
# exit drain run (the stock rings), MangoHud's log, exit, GPU lines. Then (c) without the word, the normal arm U once more:
# the arming line must be absent (stock, nothing armed).
# Run: systemd-run --user --unit=x439p101 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp101.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
bash zb101.sh > raw/zb101.out 2>&1; echo "zp101: build: $(grep -a "private normal\|error:\|STOP" cs-build101.txt raw/slot439b101.txt 2>/dev/null | tail -3 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build101.txt 2>/dev/null && grep -q "private normal" cs-build101.txt || { echo "zp101: no priv101"; grep -a "error" cs-build101.txt | head -12 | cut -c1-300; exit 1; }
for lb in normal lean; do printf "zp101: %s pl439 strings %s\n" $lb "$(strings ../d2/priv101/$lb/kyty_emulator | grep -c 'tag pl439')"; done
SESS_ARMS=U:24 LS_PRIV=101 LS_STOCK=1 LS_PLF=1 SESS_TAG=pf101 bash zsess439.sh > raw/zsess-pf101.out 2>&1; echo "zp101: (a) normal U + PL_FORCE: $(tail -2 raw/zsess-pf101.out | tr '\n' ' ')"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT101 | head -1); grep -a "tag pl439\|exit 0\|== .* exit" "$R/play-last.log" | tail -5 | cut -c1-220
[ "$(gk)" = 0 ] || { echo "zp101: GPU line after (a): stop"; exit 1; }
ZLB_ADD="BC5_0439_PL_FORCE=1" bash zlb439.sh stock 101 pf 1 > raw/zlb-pf101.out 2>&1; echo "zp101: (b) lean LU + PL_FORCE:"; tail -8 raw/zlb-pf101.out | cut -c1-260
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/mw439b-*-csLUpf1 | head -1); grep -a "tag pl439" "$R/play-last.log" | tail -4 | cut -c1-220
[ "$(gk)" = 0 ] || { echo "zp101: GPU line after (b): stop"; exit 1; }
SESS_ARMS=U:24 LS_PRIV=101 LS_STOCK=1 SESS_TAG=pn101 bash zsess439.sh > raw/zsess-pn101.out 2>&1; echo "zp101: (c) normal U, no force: $(tail -2 raw/zsess-pn101.out | tr '\n' ' ')"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT101 | head -1); echo "zp101: (c) pl439 lines (expected 0): $(grep -ac 'tag pl439' "$R/play-last.log")"
echo "zp101: GPU lines $(gk)"
