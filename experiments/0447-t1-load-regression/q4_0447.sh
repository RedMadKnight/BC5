#!/usr/bin/env bash
# BC5 exp 0447 (box side): the runs of the image-order look-ahead (bc5-mount "cold2"), one after another, each
# behind the box's lock, the start gate and the stock-boot check, each under a hard time limit (lesson R79). Before
# every run the package's page cache is dropped (dd iflag=nocache; the run y447e of the first queue started with the
# package partly in the page cache from the run before it and is no control). A step whose record exists is skipped.
#   y447f  third title, first start, EMPTY cache "cache3s", the rule on             420 s
#   y447g  third title, first start, EMPTY cache "cache3t", BC5_MOUNT_COLD_FETCH=0   420 s  (the same-binary control)
#   n447k  second title, first start, EMPTY cache "cachek", the rule on              600 s
#   n447l  second title, first start, EMPTY cache "cachel", BC5_MOUNT_COLD_FETCH=0   600 s  (the same-binary control)
# usage: q4_0447.sh [step ...]      (default: all four, in this order)
set -u
E=$HOME/bc5-work/exp0447; R=$E/raw
P3=$(ls /var/mnt/nas-bc5/*TITLE3*.pkg 2> /dev/null | head -1); P2=/var/mnt/nas-bc5/game.pkg
ok() { ! pgrep '^kyty_emulator' > /dev/null && [ ! -s "$HOME/bc5-work/BOX-LOCK" ] && ! pgrep -x bc5-mount > /dev/null && bash "$E/gate0447.sh" > /dev/null && ! grep -q "blacklist=amdgpu" /proc/cmdline && [ -r "$P2" ]; }
waitok() { local i; for i in $(seq 180); do if ok; then sleep 5; ok && return 0; fi; sleep 10; done; return 1; }
[ $# -gt 0 ] || set -- y447f y447g n447k n447l
for t in "$@"; do
  case "$t" in y447*) rec=$R/$t-end.txt ;; *) rec=$R/$t-nas.txt ;; esac
  [ -e "$rec" ] && { echo "$t: done before"; continue; }
  for try in 1 2 3 4 5 6; do
    waitok || { echo "NOT STARTED ($t): $(date +%T) lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)] $(bash "$E/gate0447.sh")"; exit 0; }
    case "$t" in
      y447f) dd if="$P3" iflag=nocache count=0 2> /dev/null; T3_CACHE=cache3s timeout 600 bash "$E/t3_0447.sh" "$t" 420 2>&1 | cut -c1-330 ;;
      y447g) dd if="$P3" iflag=nocache count=0 2> /dev/null; T3_CACHE=cache3t T3_MOUNT_WORDS="BC5_MOUNT_COLD_FETCH=0" timeout 600 bash "$E/t3_0447.sh" "$t" 420 2>&1 | cut -c1-330 ;;
      n447k) dd if="$P2" iflag=nocache count=0 2> /dev/null; NASB_CACHE=cachek NASB_EMPTY=1 timeout 800 bash "$E/nasb0447.sh" "$t" 2>&1 | grep -v 'words added\|emulator up\|bc5-mount at 30' | cut -c1-220 ;;
      n447l) dd if="$P2" iflag=nocache count=0 2> /dev/null; NASB_CACHE=cachel NASB_EMPTY=1 timeout 800 bash "$E/nasb0447.sh" "$t" BC5_MOUNT_COLD_FETCH=0 2>&1 | grep -v 'words added\|emulator up\|bc5-mount at 30' | cut -c1-220 ;;
      *) echo "unknown step $t"; exit 1 ;;
    esac
    [ -e "$rec" ] && break
    sleep 20
  done
done
echo "$(date +%T) queue end; lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)]; mine left: $(pgrep -af 't3_0447|nasb0447|nas447|exp0447/bin/bc5-mount' | grep -vc pgrep)"
