#!/usr/bin/env bash
# BC5 exp 0439 (tag pl439c, 11-27): priv103 through the gate (zb103), then one normal arm-U run (100-s bound) and one lean LU run on stock with BC5_0439_PL_FORCE=1:
# the exit drain writes raw/pl439c-heads-<pid>.txt (jobs in flight, heads, standing waits, writers) before it drains.
# Run: systemd-run --user --unit=x439p103 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp103.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
bash zb103.sh > raw/zb103.out 2>&1; echo "zp103: build: $(grep -a "private normal\|error:\|STOP" cs-build103.txt raw/slot439b103.txt 2>/dev/null | tail -2 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build103.txt 2>/dev/null && grep -q "private normal" cs-build103.txt || { echo "zp103: no priv103"; grep -a "error" cs-build103.txt | head -12 | cut -c1-300; exit 1; }
printf "zp103: lean pl439c strings %s\n" "$(strings ../d2/priv103/lean/kyty_emulator | grep -c 'tag pl439c')"
SESS_ARMS=U:24 LS_PRIV=103 LS_STOCK=1 LS_PLF=1 LS_BOUND=100 SESS_TAG=pf103 bash zsess439.sh > raw/zsess-pf103.out 2>&1; echo "zp103: (a) normal U + PL_FORCE, 100 s: $(tail -2 raw/zsess-pf103.out | tr '
' ' ')"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT103 | head -1); grep -a "tag pl439" "$R/play-last.log" | cut -c1-260
[ "$(gk)" = 0 ] || { echo "zp103: GPU line after (a): stop"; exit 1; }
ZLB_ADD="BC5_0439_PL_FORCE=1" bash zlb439.sh stock 103 pr 1 > raw/zlb-pr103.out 2>&1; grep -a "^==\|^   \|^raw\|tag pl439\|^zlb" raw/zlb-pr103.out | cut -c1-260
H=$(ls -t raw/pl439c-heads-*.txt 2>/dev/null | head -1); echo "zp103: heads file $H"; [ -n "$H" ] && head -40 "$H" | cut -c1-260
echo "zp103: GPU lines $(gk)"
