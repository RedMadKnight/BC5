#!/usr/bin/env bash
# BC5 exp 0439 (tag sh439 stock proof, 11-26): priv90 on the STOCK boot, the third title's start (ZT arm), EAGER on, 90 s:
# BC5_0439_SH_TEST=40 calls the watchdog's helper path once at 40 s on a healthy run; expected: "umr: waves dumped (rc 0,
# the helper took N s)", "sh439: wave file ... parsed" and sh0/sh439-waves-0.txt with PCs, code and SGPR addresses;
# "sh439 shape" lines; the run reaches its bound with GPU lines unchanged.
# Waits for the priv90 build (unit x439b90) and an idle box; refuses on a pinned module or after a GPU kernel line.
# Run: systemd-run --user --unit=x439sh --collect -p RuntimeMaxSec=21600 --working-directory=$HOME/bc5-work/exp0439/k439 bash zsh439.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
D=$HOME/bc5-data/captures/dt439
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
for _ in $(seq 1 21000); do systemctl --user is-active -q x439b90 || break; sleep 1; done
[ -f ../d2/priv90/normal/kyty_emulator ] || { echo "zsh: no priv90 build"; exit 1; }
strings ../d2/priv90/normal/kyty_emulator | grep -q "sh439: wave file" || { echo "zsh: priv90 does not carry sh439"; exit 1; }
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2>/dev/null)" = 1 ] && { echo "zsh: pinned module: this is the stock proof: refused"; exit 1; }
G0=$(gk)
[ "$G0" = 0 ] || { echo "zsh: $G0 GPU kernel lines on this boot: refused (R55)"; exit 1; }
for _ in $(seq 1 10800); do { [ -s "$HOME/bc5-work/BOX-LOCK" ] || pgrep -x kyty_emulator > /dev/null || [ "$(pgrep -c '^clang|^cc1plus|^ninja')" != 0 ]; } || break; sleep 1; done
mkdir -p "$D/sh0"
W="BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_DIRECT_UMR_ON_TIMEOUT=1 BC5_0439_SH=$D/sh0 BC5_0439_SH_TEST=40"
CS_BOUND=90 CS_PRIV=90 CS_CLEAN=0 CS_DEADLINE=$(( $(date +%s) + 3600 )) CS_ARMS=ZT90 CS_ZADD="$W" bash slot439cs.sh > raw/slot439-SH0.txt 2>&1
echo "zsh: $(date +%T) done; GPU lines $G0 -> $(gk)"
grep -a "mw439: end" raw/slot439-SH0.txt | cut -c1-200
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csZT90 | head -1); C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}')
grep -a "umr: waves\|sh439: \|sh439 shape" "$C/gc/direct.log" | head -12 | cut -c1-200
ls -la "$D/sh0" | head; head -30 "$D/sh0/sh439-waves-0.txt" 2>/dev/null | cut -c1-160
