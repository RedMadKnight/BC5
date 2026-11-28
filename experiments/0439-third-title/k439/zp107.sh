#!/usr/bin/env bash
# BC5 exp 0439 (tag rp107, 11-27): priv107 through the gate (zb107), then the stock proof: (a) normal arm U 180 s with BC5_0439_REL_MEM=1 (default off on stock): the c105
# check (0 MISMATCH lines) and rm439's count lines; (b) one lean LU run: fps and game-main's time against the baselines.
# Run: systemd-run --user --unit=x439p107 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zp107.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
bash zb107.sh > raw/zb107.out 2>&1; echo "zp107: build: $(grep -a "private normal\|error:\|STOP" cs-build107.txt raw/slot439b107.txt 2>/dev/null | tail -2 | tr '\n' ' ' | cut -c1-300)"
grep -q "build rc 0" cs-build107.txt 2>/dev/null && grep -q "private normal" cs-build107.txt || { echo "zp107: no priv107"; grep -a "error" cs-build107.txt | head -12 | cut -c1-300; exit 1; }
SESS_ARMS=U:24 LS_PRIV=107 LS_STOCK=1 LS_ADD="BC5_0439_REL_MEM=1 BC5_0439_REL_POL=1 BC5_0439_MTYPE=1" SESS_TAG=rp107 bash zsess439.sh > raw/zsess-rp107.out 2>&1; echo "zp107: (a) normal U: $(tail -2 raw/zsess-rp107.out | tr '\n' ' ')"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT107 | head -1); grep -a "tag rm439\|tag rp107\|tag mt107\|tag c105" "$R/play-last.log" | tail -6 | cut -c1-220; echo "zp107: (a) c105 mismatch lines: $(grep -ac 'tag c105): MISMATCH' "$R/play-last.log")"; tail -1 "$R/play-last.log" | cut -c1-100
[ "$(gk)" = 0 ] || { echo "zp107: GPU line after (a): stop"; exit 1; }
ZLB_ADD="BC5_0439_REL_MEM=1 BC5_0439_REL_POL=1 BC5_0439_MTYPE=1" bash zlb439.sh stock 107 rq 1 > raw/zlb-rq107.out 2>&1; grep -a "^raw/mh\|game-main 40\|tag pl439\|^zlb" raw/zlb-rq107.out | cut -c1-260
echo "zp107: GPU lines $(gk)"
