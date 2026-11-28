#!/usr/bin/env bash
# BC5 exp 0439 (tag lp439 stock proof, 11-26, the top session's condition): lp439's first run on the STOCK boot, before
# the pin boot: priv88, the third title's start (ZT arm), EAGER on, 90 s, the pin run's words without BC5_0443_PIN and the
# XQ words (LABEL_UC=2, EOP_FLIP, WL_TABLE, LABEL_POLL). Pass: lp439 lines for 0x20000082e0 (rel and wait at submit)
# and value changes with times, GPU kernel lines unchanged, the run reaches its bound.
# Waits for the priv88 build (unit x439b88) and an idle box.
# Run: systemd-run --user --unit=x439lp --collect -p RuntimeMaxSec=21600 --working-directory=$HOME/bc5-work/exp0439/k439 bash zlp439.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
D=$HOME/bc5-data/captures/dt439
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
for _ in $(seq 1 21000); do systemctl --user is-active -q x439b88 || break; sleep 1; done
[ -f ../d2/priv88/normal/kyty_emulator ] || { echo "zlp: no priv88 build"; exit 1; }
strings ../d2/priv88/normal/kyty_emulator | grep -q "tag lp439" || { echo "zlp: priv88 does not carry lp439"; exit 1; }
G0=$(gk)
[ "$G0" = 0 ] || { echo "zlp: $G0 GPU kernel lines on this boot: refused (R55)"; exit 1; }
for _ in $(seq 1 10800); do { [ -s "$HOME/bc5-work/BOX-LOCK" ] || pgrep -x kyty_emulator > /dev/null || [ "$(pgrep -c '^clang|^cc1plus|^ninja')" != 0 ]; } || break; sleep 1; done
O=$D/lp1-lp.txt
rm -f "$O"
LP="2000008000,20000082e0,20000080c0,20000080e0,20000081c0"
W="BC5_0439_WL_TABLE=1 BC5_0439_LABEL_UC=2 BC5_0439_EOP_FLIP=1 BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_0439_LABEL_POLL=$LP BC5_0439_LABEL_POLL_OUT=$O"
CS_BOUND=90 CS_PRIV=88 CS_CLEAN=0 CS_DEADLINE=$(( $(date +%s) + 3600 )) CS_ARMS=ZT88 CS_ZADD="$W" bash slot439cs.sh > raw/slot439-LP1.txt 2>&1
echo "zlp: $(date +%T) done; GPU lines $G0 -> $(gk)"
grep -a "mw439: end" raw/slot439-LP1.txt | cut -c1-200
echo "zlp: lp439 lines $(grep -vc '^#' "$O" 2>/dev/null); 0x20000082e0: rel $(grep -c ' rel .* 0x20000082e0 ' "$O") wait $(grep -c ' wait .* 0x20000082e0 ' "$O") poll $(grep -c ' poll 0x20000082e0 ' "$O"); 0x2000008000 poll $(grep -c ' poll 0x2000008000 ' "$O")"
grep -m3 ' 0x20000082e0 ' "$O" | cut -c1-160
