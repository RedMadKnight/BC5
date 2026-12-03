#!/usr/bin/env bash
# BC5 exp 0438: unit bc5-chain438ka, the short lean A/B, its OWN unit (the top session, 2026-11-22): it runs on a later
# clean boot, or right after exp 0439's run if that run ended with zero kernel lines; only on the top session's word.
# Bound RuntimeMaxSec=2700 (7 runs of 180 s with their starts and gaps, about 30 min).
#   ab438o.sh tag qkA at 1920x1080: W0 (a discarded warm-up), then 3 pairs C/O, no N arm:
#   C = the pre-bake shared lean 3a20b974 (the swap's copy), O = the shared lean 05fd749d (patch 589ef163).
#   ab438o's boot check refuses a boot with a GPU reset (R60); display_check (R72) runs before every run; the chain stops
#   at the first run that is not "PASS ... kernel lines 0, crash lines 0".
# usage (on the box): systemd-run --user --unit=bc5-chain438ka --collect -p RuntimeMaxSec=2700 bash ~/bc5-work/exp0438/bake438bkit/chain438ka.sh
# stop: systemctl --user stop bc5-chain438ka
set -u
W=$HOME/bc5-work; K=$W/exp0438; LOG=$K/chain438ka.log
LB=$W/kytyplus-build-lean/src/kyty_emulator; NB=$W/kytyplus-build/src/kyty_emulator; OLD=$K/swapb/kyty_emulator.lean.before-0438b
echo "$(date '+%F %T') chain438ka start, boot $(cut -c1-8 /proc/sys/kernel/random/boot_id), kernel $(uname -r)" > "$LOG"
[ "$(md5sum < "$OLD" | cut -c1-8)" = 3a20b974 ] || { echo "the pre-bake lean copy is not 3a20b974: not started" >> "$LOG"; exit 1; }
AB_CB=$OLD AB_PIN_C=3a20b974 AB_OB=$LB AB_PIN_O=05fd749d AB_NB=$NB AB_PIN_N=30546370 AB_WARMUP=1 AB_NPAIRS=3 AB_NO_N=1 \
  bash "$K/r438okit/ab438o.sh" qkA >> "$LOG" 2>&1; r=$?
echo "$(date +%T) A/B rc $r; chain438ka end" >> "$LOG"
exit "$r"
