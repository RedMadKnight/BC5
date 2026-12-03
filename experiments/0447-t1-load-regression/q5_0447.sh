#!/usr/bin/env bash
# BC5 exp 0447 (box side): the two cold runs for the disk cache's write-back bound, on the candidate with the
# timing lines ("diag": the bake candidate plus where a read's time goes under BC5_MOUNT_STATS), each behind the
# box's lock, the start gate and the stock-boot check, under a hard time limit (lesson R79), with the memory
# sampler beside it and the package's page cache dropped first. ONE test cache at a time: every step starts by
# removing every earlier test cache and ends by removing its own. The floor word is set to the 32 GiB of the
# earlier runs, so the cache's total does not end the writing early on this drive (the new default is 64 GiB).
#   n447m  second title, first start, empty cache, 600 s    (against n447j: lowest available, dirty pages)
#   y447h  third title, first start, empty cache, 420 s     (against y447f / y447g)
# usage: q5_0447.sh [step ...]
set -u
E=$HOME/bc5-work/exp0447; R=$E/raw
P3=$(ls /var/mnt/nas-bc5/*TITLE3*.pkg 2> /dev/null | head -1); P2=/var/mnt/nas-bc5/game.pkg
ok() { ! pgrep '^kyty_emulator' > /dev/null && [ ! -s "$HOME/bc5-work/BOX-LOCK" ] && ! pgrep -x bc5-mount > /dev/null && bash "$E/gate0447.sh" > /dev/null && ! grep -q "blacklist=amdgpu" /proc/cmdline && [ -r "$P2" ]; }
waitok() { local i; for i in $(seq 240); do if ok; then sleep 5; ok && return 0; fi; sleep 10; done; return 1; }
clean() { rm -rf "$E"/cache "$E"/cache[0-9a-z]* "$E"/save3-* 2> /dev/null; }
[ $# -gt 0 ] || set -- n447m y447h
for t in "$@"; do
  case "$t" in y447*) rec=$R/$t-end.txt ;; *) rec=$R/$t-nas.txt ;; esac
  [ -e "$rec" ] && { echo "$t: done before"; continue; }
  for try in 1 2 3 4 5 6; do
    waitok || { echo "NOT STARTED ($t): $(date +%T) lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)] $(bash "$E/gate0447.sh")"; exit 0; }
    clean
    case "$t" in
      n447m)
        dd if="$P2" iflag=nocache count=0 2> /dev/null
        (setsid nohup timeout 720 bash "$E/memw0447.sh" 680 "$R/memw-$t.txt" > /dev/null 2>&1 &)
        NASB_CACHE=cachem NASB_EMPTY=1 timeout 800 bash "$E/nasb0447.sh" "$t" BC5_MOUNT_DISK_CACHE_FLOOR_MIB=32768 2>&1 | grep -v 'words added\|emulator up\|bc5-mount at 30' | cut -c1-220 ;;
      y447h)
        dd if="$P3" iflag=nocache count=0 2> /dev/null
        (setsid nohup timeout 520 bash "$E/memw0447.sh" 480 "$R/memw-$t.txt" > /dev/null 2>&1 &)
        T3_CACHE=cache3h T3_MOUNT_WORDS="BC5_MOUNT_DISK_CACHE_FLOOR_MIB=32768" timeout 600 bash "$E/t3_0447.sh" "$t" 420 2>&1 | cut -c1-330 ;;
      *) echo "unknown step $t"; exit 1 ;;
    esac
    [ -e "$rec" ] && break
    pkill -f "memw0447.sh [0-9]* $R/memw-$t.txt" 2> /dev/null
    sleep 20
  done
  echo "$t: cache held $(du -sm "$E"/cache* 2> /dev/null | awk '{s += $1} END {print s + 0}') MiB at the end"
  clean
done
echo "$(date +%T) queue end; /var/home $(df -BG --output=avail /var/home | tail -1 | tr -d ' ') free; lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)]; mine left: $(pgrep -af 't3_0447|nasb0447|nas447|exp0447/bin/bc5-mount' | grep -vc pgrep)"
