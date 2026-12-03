#!/usr/bin/env bash
# BC5 exp 0447 (box side): the timing lines for the two LOCAL cases of the serving-rate question, on the timing
# build (~/bc5-work/exp0447/bin/bc5-mount.diag), each run behind the box's lock, the start gate and the stock-boot
# check, under a hard time limit (lesson R79). One test cache at a time, removed at the end.
#   r447u  the first title (its local image), 180 s with the presses: the level load          (run0447.sh, P_BM)
#   y447i  the third title, first start, empty cache: only to FILL the cache for y447j   420 s
#   y447j  the third title again from that cache: the filled-cache start                 300 s
# usage: q6_0447.sh [step ...]
set -u
E=$HOME/bc5-work/exp0447; R=$E/raw; B=$E/bin/bc5-mount.diag
P3=$(ls /var/mnt/nas-bc5/*TITLE3*.pkg 2> /dev/null | head -1)
ok() { ! pgrep '^kyty_emulator' > /dev/null && [ ! -s "$HOME/bc5-work/BOX-LOCK" ] && ! pgrep -x bc5-mount > /dev/null && bash "$E/gate0447.sh" > /dev/null && ! grep -q "blacklist=amdgpu" /proc/cmdline && [ -r "$P3" ]; }
waitok() { local i; for i in $(seq 240); do if ok; then sleep 5; ok && return 0; fi; sleep 10; done; return 1; }
[ -x "$B" ] || { echo "no timing build at $B"; exit 1; }
strings -a "$B" | grep -q "bc5-mount timing" || { echo "$B has no timing lines: not the timing build"; exit 1; }
cp -p "$B" "$E/bin/bc5-mount"
[ $# -gt 0 ] || set -- r447u y447i y447j
for t in "$@"; do
  rec=$R/$t-end.txt
  [ -e "$rec" ] && { echo "$t: done before"; continue; }
  for try in 1 2 3 4 5 6; do
    waitok || { echo "NOT STARTED ($t): $(date +%T) lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)] $(bash "$E/gate0447.sh")"; exit 0; }
    case "$t" in
      r447u) P_BM=$B timeout 330 bash "$E/run0447.sh" "$t" cold 2>&1 | cut -c1-220 ;;
      y447i) rm -rf "$E"/cache "$E"/cache[0-9a-z]* "$E"/save3-* 2> /dev/null
             dd if="$P3" iflag=nocache count=0 2> /dev/null
             T3_CACHE=cache3i timeout 600 bash "$E/t3_0447.sh" "$t" 420 2>&1 | cut -c1-330 ;;
      y447j) T3_CACHE=cache3i timeout 480 bash "$E/t3_0447.sh" "$t" 300 2>&1 | cut -c1-330 ;;
      *) echo "unknown step $t"; exit 1 ;;
    esac
    [ -e "$rec" ] && break
    sleep 20
  done
done
rm -rf "$E"/cache "$E"/cache[0-9a-z]* "$E"/save3-* 2> /dev/null
echo "$(date +%T) queue end; /var/home $(df -BG --output=avail /var/home | tail -1 | tr -d ' ') free; lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)]; mine left: $(pgrep -a bash | grep -cE 't3_[0]447|run[0]447')"
