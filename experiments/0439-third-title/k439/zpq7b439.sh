#!/usr/bin/env bash
# BC5 exp 0439 (tag pq439, 11-26): PQ7b on pin boot 7 (priv92: the fence timeout waits while the watchdog owns the stall) (the helper at stall PQ7b_AT, default 1, from the watchdog record before any release; sh439: the spinning shader's code and polled memory, the in-IB label's writers, self-waits released in one pass, buffer shapes; with PQ3's words) (exp 0443's module, compute_pin=1, 7 queues), priv92:
# the third title's start (QT arm: the Performance memory film), EAGER on, 180 s, the GPU watchdog v3 with the walk fix,
# every guest mapping MTYPE_UC (LABEL_UC=2), F4 gated on pinned rings (in the code), dca439 on (in the code: no drain on
# the title's thread for the flip's decompress, pinned rings only), the EOP flip, the writer-per-label table, and lp439:
# a 100-us timeline of the labels around queue 24's release at 0x20000082e0 plus every RELEASE_MEM / WAIT_REG_MEM on them
# at submit. Refuses on a stock module, on a missing build, and after any GPU kernel line on this boot (R55).
# Hard stops: the slot's bound (CS_BOUND 180 s, then the emulator is ended), its deadline, and the unit's RuntimeMaxSec.
# Run (after the top session reports the pinned boot is up):
#   systemd-run --user --unit=x439pq7b --collect -p RuntimeMaxSec=1200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zpq7b439.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
D=$HOME/bc5-data/captures/dt439
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2>/dev/null)" = 1 ] || { echo "zpq: not the pinned module (compute_pin != 1): refused"; exit 1; }
[ -f ../d2/priv92/normal/kyty_emulator ] || { echo "zpq: no priv92 build"; exit 1; }
n=$(journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)")
[ "$n" = 0 ] || { echo "zpq: $n GPU kernel lines on this boot already: refused (R55)"; exit 1; }
for _ in $(seq 1 3600); do { [ -s "$HOME/bc5-work/BOX-LOCK" ] || pgrep -x kyty_emulator > /dev/null; } || break; sleep 1; done
mkdir -p "$D/pq7b-dcb" "$D/pq7b-sh"
LP="2000008000,20000082e0,20000080c0,20000080e0,20000081c0,2000008200,2000008220,2000008240,2000008280,2010272fe0,20104fa8e0"
W="BC5_0443_PIN=1 BC5_0439_XQ_GFX=1 BC5_0439_XQ_ACB=1 BC5_0439_XQ_RING=1 BC5_0439_XQ_CENSUS=1 BC5_0439_WL_TABLE=1 BC5_0439_LABEL_UC=2 BC5_0439_EOP_FLIP=1 BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_0439_XW_CONTINUE=40 BC5_0439_SH=$D/pq7b-sh BC5_0439_SH_DUMP_AT=${PQ7_AT:-5} BC5_DIRECT_UMR_ON_TIMEOUT=1 BC5_0439_DCB_KEEP=$D/pq7b-dcb BC5_0439_ACB_KEEP_Q=16 BC5_0439_LABEL_POLL=$LP BC5_0439_LABEL_POLL_OUT=$D/pq7b-lp.txt"
echo "zpq: $(date +%T) compute_pin 1, GPU lines 0, words: $W"
CS_BOUND=180 CS_PRIV=92 CS_CLEAN=0 CS_DEADLINE=$(( $(date +%s) + 1100 )) CS_ARMS=QT92b CS_XQW="$W" bash slot439cs.sh > raw/slot439-PQ7b.txt 2>&1
echo "zpq: $(date +%T) done; GPU lines $(journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)")"
tail -3 raw/slot439-PQ7b.txt | cut -c1-200
