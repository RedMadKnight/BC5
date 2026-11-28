#!/usr/bin/env bash
# 11-26 evening: the forced-stall proof of the quick helper v4 (the 8-step ME/PFP header history), priv97 with VA_DEFER=4.
# 11-26 evening (tag va439r): the stock proof of VA_DEFER=3 (one REPLACE per replaced range): the forced stall as QP3b, plus
# the REPLACE counts on stderr; without exp 0443's 0006 a REPLACE behaves as the old unmap+map pair, so nothing should change.
# BC5 exp 0439 (tag qk439 stock proof, 11-26 evening after PQ7): priv97 on the STOCK boot, QP arm (his save, a ride): at
# the first flip after 20 s one host job on compute ring 0 waits on a label in BC5's code area that nothing writes.
# Expected, in order with times: "qk439: the spawner pid ... started" (first submit); "xq439 watchdog: a job in flight";
# the record; "sh439 quick 1: rc 0 in ~0.2-0.3 s" with its register lines (no wave dump: SH_DUMP_AT unset, default 0);
# the drain releasing the proof label; "CONTINUE 1 of 3". Then at 40 s BC5_0439_SH_TEST calls the wave helper through
# the spawner on the healthy run: "umr: waves dumped ... (rc 0, the helper took ~3 s)". The run reaches its 90-s bound
# with GPU lines unchanged. Waits for the priv97 build (unit x439b93) and an idle box; refuses on a pinned module or
# after a GPU kernel line.
# Run: systemd-run --user --unit=x439qp6 --collect -p RuntimeMaxSec=21600 --working-directory=$HOME/bc5-work/exp0439/k439 bash zqp6439.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
D=$HOME/bc5-data/captures/dt439
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
:
[ -f ../d2/priv97/normal/kyty_emulator ] || { echo "zqp6: no priv97 build"; exit 1; }
strings ../d2/priv97/normal/kyty_emulator | grep -q "a map over kept unmaps issued as one REPLACE" || { echo "zqp6: priv97 does not carry va439r"; exit 1; }
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2>/dev/null)" = 1 ] && { echo "zqp6: pinned module: this is the stock proof: refused"; exit 1; }
G0=$(gk)
[ "$G0" = 0 ] || { echo "zqp6: $G0 GPU kernel lines on this boot: refused (R55)"; exit 1; }
for _ in $(seq 1 10800); do { [ -s "$HOME/bc5-work/BOX-LOCK" ] || pgrep -x kyty_emulator > /dev/null || [ "$(pgrep -c '^clang|^cc1plus|^cc1$|^ninja|^make$')" != 0 ]; } || break; sleep 1; done
mkdir -p "$D/qp6-sh"
# 11-26 18:3x: stage 1 has no EAGER_GPU_WRITE default row (exp 0446 prep446s1.sh) and the QP arm drops the word: without it
# the third title wrote into k1r's read-only cover of the 0x5000000000 view (QP3 18:25:09, a GPU page fault, R55). Added here.
W="BC5_0439_VA_DEFER=4 BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_DIRECT_UMR_ON_TIMEOUT=1 BC5_0439_SH=$D/qp6-sh BC5_0439_SH_TEST=40 BC5_0439_XW_CONTINUE=3"
CS_BOUND=90 CS_PRIV=97 CS_CLEAN=0 CS_PROOF_S=20 CS_DEADLINE=$(( $(date +%s) + 3600 )) CS_ARMS=QP97 CS_ZADD="$W" bash slot439cs.sh > raw/slot439-QP6.txt 2>&1
echo "zqp6: $(date +%T) done; GPU lines $G0 -> $(gk)"
grep -a "mw439: end" raw/slot439-QP6.txt | cut -c1-200
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQP97 | head -1); C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}')
grep -a "qk439\|xq439 proof\|sh439: \|sh439 quick 1: rc\|CP_IB\|xq439 watchdog: a job\|xw439 record: end\|umr: waves\|CONTINUE\|drain complete\|drain NOT\|xw439 drain: pass 0\|fault record" "$C/gc/direct.log" | head -30 | cut -c1-220
grep -ac "sh439 quick 1:" "$C/gc/direct.log"
tail -1 "$R/play-last.log" | cut -c1-120
C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}'); grep -a "sh439 quick 1: rc\|sh439 quick 1: hist\|sh439 quick 1: === quick\|va439: at stall" "$C/gc/direct.log" | cut -c1-160
