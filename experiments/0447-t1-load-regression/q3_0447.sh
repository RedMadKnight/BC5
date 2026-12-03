#!/usr/bin/env bash
# BC5 exp 0447 (box side): the cold-fetch runs, one after another, each behind the box's lock, the start gate (no GPU
# kernel line on this boot) and the stock-boot check, each under a hard time limit (lesson R79). A step whose record
# exists is skipped, so the queue can be started again after a reboot or a lost connection.
#   y447c  third title, first start, EMPTY cache "cache3r", the rule on            420 s
#   y447d  third title again on the cache y447c filled (the control of y447b)        300 s
#   y447e  third title, first start, EMPTY cache "cache3o", BC5_MOUNT_COLD_FETCH=0   420 s  (the same-binary control)
#   n447j  second title, first start, EMPTY cache "cachej", the rule on              600 s
# usage: q3_0447.sh [step ...]      (default: all four, in this order)
set -u
E=$HOME/bc5-work/exp0447; R=$E/raw
ok() { ! pgrep '^kyty_emulator' > /dev/null && [ ! -s "$HOME/bc5-work/BOX-LOCK" ] && ! pgrep -x bc5-mount > /dev/null && bash "$E/gate0447.sh" > /dev/null && ! grep -q "blacklist=amdgpu" /proc/cmdline && [ -r /var/mnt/nas-bc5/game.pkg ]; }
waitok() { local i; for i in $(seq 180); do if ok; then sleep 5; ok && return 0; fi; sleep 10; done; return 1; }
[ $# -gt 0 ] || set -- y447c y447d y447e n447j
for t in "$@"; do
  case "$t" in y447*) rec=$R/$t-end.txt ;; *) rec=$R/$t-nas.txt ;; esac
  [ -e "$rec" ] && { echo "$t: done before"; continue; }
  for try in 1 2 3 4 5 6; do
    waitok || { echo "NOT STARTED ($t): $(date +%T) lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)] $(bash "$E/gate0447.sh")"; exit 0; }
    case "$t" in
      y447c) T3_CACHE=cache3r timeout 600 bash "$E/t3_0447.sh" "$t" 420 2>&1 | cut -c1-330 ;;
      y447d) T3_CACHE=cache3r timeout 480 bash "$E/t3_0447.sh" "$t" 300 2>&1 | cut -c1-330 ;;
      y447e) T3_CACHE=cache3o T3_MOUNT_WORDS="BC5_MOUNT_COLD_FETCH=0" timeout 600 bash "$E/t3_0447.sh" "$t" 420 2>&1 | cut -c1-330 ;;
      n447j) NASB_CACHE=cachej NASB_EMPTY=1 timeout 800 bash "$E/nasb0447.sh" "$t" 2>&1 | grep -v 'words added\|emulator up\|bc5-mount at 30' | cut -c1-220 ;;
      *) echo "unknown step $t"; exit 1 ;;
    esac
    [ -e "$rec" ] && break
    sleep 20
  done
done
echo "$(date +%T) queue end; lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)]; mine left: $(pgrep -af 't3_0447|nasb0447|nas447|exp0447/bin/bc5-mount' | grep -vc pgrep)"
