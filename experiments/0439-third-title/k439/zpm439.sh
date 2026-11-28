#!/usr/bin/env bash
# BC5 exp 0439 (tag pm439, 11-26): ONE EAGER-off start of the third title with the run-time promotion live (the top
# session's conditional word after ZP2's empty list): priv84, guard armed (slot default), 150 s, XQ words off.
# Run: systemd-run --user --unit=x439pm1 --collect --working-directory=$HOME/bc5-work/exp0439/k439 bash zpm439.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
D=$HOME/bc5-data/captures/dt439
for _ in $(seq 1 10800); do { [ -s "$HOME/bc5-work/BOX-LOCK" ] || pgrep -x kyty_emulator > /dev/null; } || break; sleep 1; done
CS_BOUND=150 CS_PRIV=84 CS_CLEAN=0 CS_DEADLINE=$(( $(date +%s) + 14400 )) CS_ARMS=ZT71 \
    CS_ZADD="BC5_DIRECT_EAGER_GPU_WRITE=0 BC5_GUARD_DESC_TARGETS=1 BC5_0439_DT_IMAGES=1 BC5_0439_DT_STRICT=1 BC5_0439_K1R_FORCED=1 BC5_0439_PROMOTE=1 BC5_0439_DT_TGT=$D/pm1-tgt.txt" \
    bash slot439cs.sh > raw/slot439-PM1.txt 2>&1
