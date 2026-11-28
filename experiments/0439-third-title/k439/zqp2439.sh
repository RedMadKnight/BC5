#!/usr/bin/env bash
# BC5 exp 0439 (tag sh439 stall proof, 11-26 after PQ6): priv92 on the STOCK boot, QP arm (his save, a ride): at the first
# flip after 20 s one host job on compute ring 0 waits on a label in BC5's code area that nothing writes. Expected, in
# this order with times: "xq439 watchdog: a job in flight", the record, "sh439: stall 1: the helper ...", "umr: waves
# dumped ... (rc 0, ...)", "sh439: a fence timeout ... waiting again" (if the fence timeout comes during the helper), the
# drain releasing the proof label, "CONTINUE 1 of 3", and the run reaching its 90-s bound with GPU lines unchanged.
# Waits for the priv92 build (unit x439b92) and an idle box; refuses on a pinned module or after a GPU kernel line.
# Run: systemd-run --user --unit=x439qp2 --collect -p RuntimeMaxSec=21600 --working-directory=$HOME/bc5-work/exp0439/k439 bash zqp2439.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
D=$HOME/bc5-data/captures/dt439
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
for _ in $(seq 1 21000); do systemctl --user is-active -q x439b92 || break; sleep 1; done
[ -f ../d2/priv92/normal/kyty_emulator ] || { echo "zqp2: no priv92 build"; exit 1; }
strings ../d2/priv92/normal/kyty_emulator | grep -q "the proof label in BC5" || { echo "zqp2: priv92 does not carry the proof label"; exit 1; }
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2>/dev/null)" = 1 ] && { echo "zqp2: pinned module: this is the stock proof: refused"; exit 1; }
G0=$(gk)
[ "$G0" = 0 ] || { echo "zqp2: $G0 GPU kernel lines on this boot: refused (R55)"; exit 1; }
for _ in $(seq 1 10800); do { [ -s "$HOME/bc5-work/BOX-LOCK" ] || pgrep -x kyty_emulator > /dev/null || [ "$(pgrep -c '^clang|^cc1plus|^ninja')" != 0 ]; } || break; sleep 1; done
mkdir -p "$D/qp2-sh"
W="BC5_DIRECT_UMR_ON_TIMEOUT=1 BC5_0439_SH=$D/qp2-sh BC5_0439_SH_DUMP_AT=1 BC5_0439_XW_CONTINUE=3"
CS_BOUND=90 CS_PRIV=92 CS_CLEAN=0 CS_PROOF_S=20 CS_DEADLINE=$(( $(date +%s) + 3600 )) CS_ARMS=QP92 CS_ZADD="$W" bash slot439cs.sh > raw/slot439-QP2.txt 2>&1
echo "zqp2: $(date +%T) done; GPU lines $G0 -> $(gk)"
grep -a "mw439: end" raw/slot439-QP2.txt | cut -c1-200
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQP92 | head -1); C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}')
grep -a "xq439 proof\|sh439: \|xq439 watchdog: a job\|xw439 record: end\|umr: waves\|CONTINUE\|drain complete\|drain NOT\|xw439 drain: pass 0\|fault record" "$C/gc/direct.log" | head -20 | cut -c1-200
tail -1 "$R/play-last.log" | cut -c1-120
