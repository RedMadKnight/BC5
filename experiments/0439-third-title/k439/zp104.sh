#!/usr/bin/env bash
# BC5 exp 0439 (tag pl439e, 11-27): priv104 through the gate (zb104), then one normal arm-U run (100-s bound) and one lean LU run on stock with BC5_0439_PL_FORCE=1:
# the exit drain writes raw/pl439c-heads-<pid>.txt (jobs in flight, heads, standing waits, writers) before it drains.
# Run: systemd-run --user --unit=x439p104 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp104.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
bash zb104.sh > raw/zb104.out 2>&1; echo "zp104: build: $(grep -a "private normal\|error:\|STOP" cs-build104.txt raw/slot439b104.txt 2>/dev/null | tail -2 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build104.txt 2>/dev/null && grep -q "private normal" cs-build104.txt || { echo "zp104: no priv104"; grep -a "error" cs-build104.txt | head -12 | cut -c1-300; exit 1; }
printf "zp104: lean pl439c strings %s\n" "$(strings ../d2/priv104/lean/kyty_emulator | grep -c 'tag pl439c')"
SESS_ARMS=U:24 LS_PRIV=104 LS_STOCK=1 LS_PLF=1 LS_BOUND=100 SESS_TAG=pf104 bash zsess439.sh > raw/zsess-pf104.out 2>&1; echo "zp104: (a) normal U + PL_FORCE, 100 s: $(tail -2 raw/zsess-pf104.out | tr '
' ' ')"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT104 | head -1); grep -a "tag pl439" "$R/play-last.log" | cut -c1-260
[ "$(gk)" = 0 ] || { echo "zp104: GPU line after (a): stop"; exit 1; }
ZLB_ADD="BC5_0439_PL_FORCE=1" bash zlb439.sh stock 104 ps 1 > raw/zlb-ps104.out 2>&1; grep -a "^==\|^   \|^raw\|tag pl439\|^zlb" raw/zlb-ps104.out | cut -c1-260
H=$(ls -t raw/pl439c-heads-*.txt 2>/dev/null | head -1); echo "zp104: heads file $H"; [ -n "$H" ] && head -40 "$H" | cut -c1-260
echo "zp104: GPU lines $(gk)"
