#!/usr/bin/env bash
# BC5 exp 0439 (tag rd439, 11-27): priv100 through the gate (zb100), then arm U on stock (LS_STOCK=1, LABEL_UC 0, the VA
# log, no LS_RES: the residency default must stay OFF on a stock module although BC5_0443_PIN=1 is in the words).
# Reports: exit, GPU lines, the residency line (expected absent), the mg439 counters (residency 0 BOs), the label rate.
# Run: systemd-run --user --unit=x439p100 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp100.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
bash zb100.sh > raw/zb100.out 2>&1; echo "zp100: build: $(grep -a "private normal\|error:\|STOP" cs-build100.txt raw/slot439b100.txt 2>/dev/null | tail -3 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build100.txt 2>/dev/null && grep -q "private normal" cs-build100.txt || { echo "zp100: no priv100"; exit 1; }
grep -c "tag rd439" ../d2/tmp/bt/backend/src/direct.cpp 2>/dev/null | sed 's/^/zp100: rd439 lines in the built direct.cpp: /'
SESS_ARMS=U:24 LS_PRIV=100 LS_STOCK=1 LS_VALOG=1 SESS_TAG=st100 bash zsess439.sh > raw/zsess-st100.out 2>&1; echo "zp100: arm U: $(tail -2 raw/zsess-st100.out | tr '\n' ' ')"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT100 | head -1); tail -1 "$R/play-last.log" | cut -c1-120
echo "zp100: residency lines (expected 0): $(grep -ac 'tag va439r2): an imported BO' "$R/play-last.log")"
grep -a "va439\|uc439\|p443)" "$R/play-last.log" | tail -3 | cut -c1-300
C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}'); grep -a "^mg439" "$C/gc/direct.log" | tail -1 | cut -c1-300
F=$HOME/bc5-data/captures/dt439/lsst1001U-lp.txt; [ -f "$F" ] && awk '$2=="poll"&&$3=="0x2000008000"{if(t0=="")t0=$1;b=int(($1-t0)/30);n[b]++} END{for(i=0;i<6;i++)printf "%d-%ds:%d ",i*30,i*30+30,n[i];print ""}' "$F"
echo "zp100: GPU lines $(journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)")"
