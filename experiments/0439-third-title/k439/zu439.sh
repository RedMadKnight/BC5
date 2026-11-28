#!/usr/bin/env bash
# BC5 exp 0439 (tag uc439, 11-26): the third title's start on priv81, stock, XQ words off, 200 s each:
#   ZU1 BC5_0439_LABEL_UC=1, ZU2 BC5_0439_REL_DST_MEM=1, then ZU0 the control (the control already ran twice by mistake at
#   07:27 and 07:33 as arm ZT4: those count as controls). Each waits for an empty lock; the series stops at a slot STOP.
# Run: systemd-run --user --unit=x439zu2 --collect --working-directory=$HOME/bc5-work/exp0439/k439 bash zu439.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
w() { for _ in $(seq 1 3000); do { [ -s "$HOME/bc5-work/BOX-LOCK" ] || pgrep -x kyty_emulator > /dev/null; } || return 0; sleep 1; done; return 1; }
for spec in "ZU1:ZT51:BC5_0439_LABEL_UC=1" "ZU2:ZT52:BC5_0439_REL_DST_MEM=1" "ZU0:ZT50:"; do
    name=${spec%%:*}
    rest=${spec#*:}
    arm=${rest%%:*}
    words=${rest#*:}
    w || { echo "lock never free"; exit 1; }
    CS_BOUND=200 CS_PRIV=81 CS_CLEAN=0 CS_DEADLINE=$(( $(date +%s) + 7200 )) CS_ARMS=$arm CS_ZADD="$words" bash slot439cs.sh > "raw/slot439-$name.txt" 2>&1
    grep -q STOP "raw/slot439-$name.txt" && break
    sleep 30
done
