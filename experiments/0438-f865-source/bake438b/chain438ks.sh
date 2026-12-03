#!/usr/bin/env bash
# BC5 exp 0438: unit bc5-chain438ks, the FIRST thing on the clean boot after the maintainer's reboot (the top session's
# order of 2026-11-22), started only on the top session's word, bound RuntimeMaxSec=900:
#   the first-title smoke of the shared builds only: smoke0438ks.sh with the new tags k438tc (lean 05fd749d, 200 s) and k438tn
#   (normal 30546370, 200 s). The smoke refuses a boot with a GPU reset line (R60) or a wrong display (R72) and stops at
#   the first failed run, kernel line or pad key; nothing else is started after it.
# usage (on the box): systemd-run --user --unit=bc5-chain438ks --collect -p RuntimeMaxSec=900 bash ~/bc5-work/exp0438/bake438bkit/chain438ks.sh
# stop: systemctl --user stop bc5-chain438ks
set -u
W=$HOME/bc5-work; K=$W/exp0438; LOG=$K/chain438ks.log
LB=$W/kytyplus-build-lean/src/kyty_emulator; NB=$W/kytyplus-build/src/kyty_emulator
echo "$(date '+%F %T') chain438ks start, boot $(cut -c1-8 /proc/sys/kernel/random/boot_id), kernel $(uname -r)" > "$LOG"
[ "$(md5sum < "$LB" | cut -c1-8)" = 05fd749d ] && [ "$(md5sum < "$NB" | cut -c1-8)" = 30546370 ] || { echo "the shared builds are not 05fd749d / 30546370: not started" >> "$LOG"; exit 1; }
cd "$W/exp0413/n" || exit 1
K_TC=k438tc K_TN=k438tn LEAN_WANT=$(md5sum < "$LB" | cut -d' ' -f1) NORMAL_WANT=$(md5sum < "$NB" | cut -d' ' -f1) \
  bash "$K/bake438bkit/smoke0438ks.sh" >> "$LOG" 2>&1; r=$?
echo "$(date +%T) smoke rc $r; chain438ks end" >> "$LOG"
exit "$r"
