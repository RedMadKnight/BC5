#!/usr/bin/env bash
# BC5 exp 0447 (box side, read only): /proc/meminfo every 2 s for <seconds>, to tell what takes the memory in a
# cold-fetch run: MemAvailable, MemFree, file cache, Dirty, Writeback, Shmem, swap used, and the RSS of bc5-mount
# and of the emulator. usage: memw0447.sh <seconds> <out file>
n=$1; out=$2; st=$(date +%s)
echo "# time avail free file_cache dirty writeback shmem swap_used mount_rss emu_rss (MiB) lock" > "$out"
while [ $(( $(date +%s) - st )) -lt "$n" ]; do
  mp=$(pgrep -x bc5-mount | head -1); ep=$(pgrep -o '^kyty_emulator')
  awk -v t="$(date +%T)" -v mr="$( [ -n "$mp" ] && awk '/VmRSS/ {print int($2/1024)}' /proc/$mp/status 2> /dev/null )" -v er="$( [ -n "$ep" ] && awk '/VmRSS/ {print int($2/1024)}' /proc/$ep/status 2> /dev/null )" -v l="$(cut -c1-28 "$HOME/bc5-work/BOX-LOCK" 2> /dev/null | tr ' ' '_')" '
    /^MemAvailable:/ {a=$2} /^MemFree:/ {f=$2} /^Cached:/ {c=$2} /^Dirty:/ {d=$2} /^Writeback:/ {w=$2} /^Shmem:/ {s=$2} /^SwapTotal:/ {st=$2} /^SwapFree:/ {sf=$2}
    END {printf "%s %d %d %d %d %d %d %d %s %s %s\n", t, a/1024, f/1024, (c-s)/1024, d/1024, w/1024, s/1024, (st-sf)/1024, mr+0, er+0, l}' /proc/meminfo >> "$out"
  sleep 2
done
