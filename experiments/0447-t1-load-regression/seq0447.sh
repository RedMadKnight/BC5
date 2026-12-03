#!/usr/bin/env bash
# BC5 exp 0447 (box side, run under lock0447.sh; no emulator): two images taking turns in ONE small disk cache, to
# show the least-recently-used dropping of the private bc5-mount: the second title's package on the NAS (A), then a
# synthetic package (B: bc5-fixture's noise-256m, 256 MiB of stored blocks), then A again, then B again.
# Each step: a fresh mount with the private binary, a private EMPTY-at-start cache directory with a total of
# TOTAL_MIB for all images (BC5_MOUNT_DISK_CACHE_MIB), stored blocks kept (BC5_MOUNT_DISK_CACHE_STORED=1), the same
# files in the same order read by 8 readers (A: the first A_MIB of the package's files in path order), then the
# unmount. A minute passes between steps (the cache's clock is the minute).
# Printed per step: seconds, MiB read, the mount's counters (decoded, decoded again, from the disk cache), the
# line with the total, every "dropped" line, and what each image's files hold afterwards.
# usage: seq0447.sh <tag>
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0447; B=$E/bin/bc5-mount; F=$E/target/release/bc5-fixture; TAG=$1
S=$E/seq-$TAG; C=$S/cache; M=$E/mnt; TOTAL=${TOTAL_MIB:-600}; AM=${A_MIB:-1024}
PKG=/var/mnt/nas-bc5/game.pkg
[ ! -e "$S" ] || { echo "seq0447: tag used"; exit 1; }
[ -r "$PKG" ] && [ -x "$B" ] && [ -x "$F" ] || { echo "seq0447: the package, the mount or the fixture tool is missing"; exit 1; }
mountpoint -q "$M" && { echo "seq0447: $M is mounted"; exit 1; }
mkdir -p "$S" "$M" && "$F" pkg noise-256m "$S/synth.pkg" > /dev/null || exit 1
echo "$TAG: mount $(md5sum < "$B" | cut -c1-8), total $TOTAL MiB, A = $PKG (first $AM MiB of files), B = synthetic $(stat -c %s "$S/synth.pkg") bytes; $(date '+%F %T')"
held() { # bytes each image's files hold, by allocated blocks
  local f; for f in "$C"/*.data; do [ -e "$f" ] && printf '%s %s MiB; ' "$(basename "$f" .data | cut -c1-6)" "$(du -m "$f" | cut -f1)"; done
}
step() { # $1 label, $2 image, $3 MiB of files to read
  local label=$1 img=$2 cap=$3 mp t0 t1 n
  BC5_MOUNT_DISK_CACHE=$C BC5_MOUNT_DISK_CACHE_MIB=$TOTAL BC5_MOUNT_DISK_CACHE_STORED=1 BC5_MOUNT_STATS=2 \
    "$B" mount "$img" "$M" > "$S/$label-mount.log" 2>&1 &
  mp=$!
  for _ in $(seq 150); do mountpoint -q "$M" && break; sleep 0.2; done
  mountpoint -q "$M" || { echo "$label: the mount failed: $(head -c 300 "$S/$label-mount.log")"; return 1; }
  local list=$S/list-${label%[0-9]}.txt
  [ -s "$list" ] || ( cd "$M" && find . -type f -printf '%s\t%p\n' | sort -t "$(printf '\t')" -k2 | awk -F '\t' -v lim="$cap" '{ if (s + $1 > lim * 1048576) next; s += $1; print $2 }' ) > "$list"
  t0=$(date +%s.%N)
  n=$( cd "$M" && tr '\n' '\0' < "$list" | xargs -0 -P 8 -n 16 sh -c 'for f; do cat "$f" 2> /dev/null | wc -c; done' sh | awk '{s += $1} END {printf "%d", s}' )
  t1=$(date +%s.%N)
  sleep 3
  fusermount3 -u "$M" 2> /dev/null || fusermount3 -u -z "$M"
  for _ in $(seq 60); do kill -0 "$mp" 2> /dev/null || break; sleep 0.25; done
  echo "== $label ($(date +%T)): $(wc -l < "$list") files, $((n / 1048576)) MiB in $(awk -v a="$t0" -v b="$t1" 'BEGIN {printf "%.1f", b - a}') s"
  grep -a "on-disk block cache in" "$S/$label-mount.log" | sed 's/.*cache in [^:]*: /   at open: /'
  grep -a "stats" "$S/$label-mount.log" | tail -1 | sed -E 's/.*: served/   served/'
  echo "   dropped lines: $(grep -ac "dropped" "$S/$label-mount.log")"
  grep -a "dropped" "$S/$label-mount.log" | sed 's/.*: dropped /   dropped /' | head -4
  [ "$(grep -ac "dropped" "$S/$label-mount.log")" -gt 4 ] && grep -a "dropped" "$S/$label-mount.log" | sed 's/.*: dropped /   ... /' | tail -1
  echo "   held after: $(held)"
}
step A1 "$PKG" "$AM" || exit 1
sleep 62
step B1 "$S/synth.pkg" 400 || exit 1
sleep 62
step A2 "$PKG" "$AM" || exit 1
sleep 62
step B2 "$S/synth.pkg" 400 || exit 1
sleep 62
step A3 "$PKG" "$AM" || exit 1
rm -rf "$C" "$S/synth.pkg"
echo "$TAG: done $(date +%T); the cache directory and the synthetic package removed, the logs are in $S"
