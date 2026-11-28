#!/usr/bin/env bash
# BC5 exp 0439 (tag pq439 stock proof, 11-26): priv89 on the STOCK boot, QP arm (his save, a ride; at the first flip
# after 20 s one host job on compute ring 0 waits on a value nothing writes): the watchdog's record, DCB_KEEP's dump
# of the last three dcbs, then XW_CONTINUE: the drain completes and the run goes on (expected: "CONTINUE 1 of 3" and the
# run reaches its 90-s bound, GPU lines unchanged). lp439 polls 0x20104fa8e0 and 0x8240 too (q16's timing on stock).
# Waits for the priv89 build (unit x439b89) and an idle box; refuses after a GPU kernel line on this boot.
# Run: systemd-run --user --unit=x439qp --collect -p RuntimeMaxSec=21600 --working-directory=$HOME/bc5-work/exp0439/k439 bash zqp439.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
D=$HOME/bc5-data/captures/dt439
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
for _ in $(seq 1 21000); do systemctl --user is-active -q x439b89 || break; sleep 1; done
[ -f ../d2/priv89/normal/kyty_emulator ] || { echo "zqp: no priv89 build"; exit 1; }
strings ../d2/priv89/normal/kyty_emulator | grep -q "tag pq439" || { echo "zqp: priv89 does not carry pq439"; exit 1; }
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2>/dev/null)" = 1 ] && { echo "zqp: pinned module: this is the stock proof: refused"; exit 1; }
G0=$(gk)
[ "$G0" = 0 ] || { echo "zqp: $G0 GPU kernel lines on this boot: refused (R55)"; exit 1; }
for _ in $(seq 1 10800); do { [ -s "$HOME/bc5-work/BOX-LOCK" ] || pgrep -x kyty_emulator > /dev/null || [ "$(pgrep -c '^clang|^cc1plus|^ninja')" != 0 ]; } || break; sleep 1; done
mkdir -p "$D/qp2-dcb"
LP="2000008000,20000082e0,20000080c0,20000080e0,20000081c0,2000008200,2000008220,2000008240,2000008280,2010272fe0,20104fa8e0"
W="BC5_0439_XW_CONTINUE=3 BC5_0439_DCB_KEEP=$D/qp2-dcb BC5_0439_ACB_KEEP_Q=16 BC5_0439_LABEL_POLL=$LP BC5_0439_LABEL_POLL_OUT=$D/qp2-lp.txt"
CS_BOUND=90 CS_PRIV=89 CS_CLEAN=0 CS_PROOF_S=20 CS_DEADLINE=$(( $(date +%s) + 3600 )) CS_ARMS=QP89 CS_ZADD="$W" bash slot439cs.sh > raw/slot439-QP2.txt 2>&1
echo "zqp: $(date +%T) done; GPU lines $G0 -> $(gk)"
grep -a "mw439: end" raw/slot439-QP2.txt | cut -c1-200
C=$(ls -td ~/bc5-data/captures/play-* | head -1)
grep -a "CONTINUE\|pq439: dcb\|watchdog: drain" $C/gc/direct.log | head -8 | cut -c1-200
ls "$D/qp2-dcb" | head -5; ls "$D/qp2-dcb" | wc -l
echo "zqp: lp lines $(grep -vc '^#' $D/qp2-lp.txt); fa8e0 rel/wait $(grep -c ' 0x20104fa8e0 ' $D/qp2-lp.txt)"
