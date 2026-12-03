#!/usr/bin/env bash
# BC5 exp 0447 (box side, run under lock0447.sh): ONE large file of the first-title image read in order through a fresh
# private mount, as a title's loader reads an archive: the first BIG_MIB of the largest file, with dd in 1 MiB reads,
# buffered and with O_DIRECT (the emulator's APR reads are direct since exp 0415), and in 128 KiB direct reads.
# For each: seconds, MiB/s, bc5-mount CPU and its share of a core. The image's page cache is dropped before each
# (dd iflag=nocache); the mount is fresh for each, so its decode cache is empty.
# usage: [BC5_MOUNT_AHEAD_PIECES=1] benchbig0447.sh <tag> <bc5-mount binary>
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0447; M=$E/mnt; TAG=$1; BM=$2; BIG=${BIG_MIB:-2048}
IMG="$HOME/bc5-data/games/TITLE1 - T1_4xx.ffpfsc"
hz=$(getconf CLK_TCK)
one() { # $1 label, then dd words
  local label=$1; shift
  mountpoint -q "$M" && { echo "$M is mounted"; return 1; }
  dd if="$IMG" iflag=nocache count=0 2> /dev/null
  mkdir -p "$M"
  "$BM" mount "$IMG" "$M" > "$E/$TAG-$label-mount.log" 2>&1 &
  local mp=$!
  for _ in $(seq 100); do mountpoint -q "$M" && break; sleep 0.2; done
  mountpoint -q "$M" || { echo "$TAG $label: the mount failed"; return 1; }
  [ -s "$E/bigfile.txt" ] || ( cd "$M" && find . -type f -printf '%s\t%p\n' | sort -n | tail -1 | cut -f2 ) > "$E/bigfile.txt"
  local f; f=$(cat "$E/bigfile.txt")
  local c0 t0 t1 c1
  c0=$(awk '{print $14 + $15}' "/proc/$mp/stat"); t0=$(date +%s.%N)
  ( cd "$M" && dd if="$f" of=/dev/null "$@" 2> /dev/null )
  t1=$(date +%s.%N); c1=$(awk '{print $14 + $15}' "/proc/$mp/stat")
  awk -v a="$t0" -v b="$t1" -v c0="$c0" -v c1="$c1" -v hz="$hz" -v m="$BIG" -v tag="$TAG" -v l="$label" -v sz="$(stat -c %s "$M/$f")" 'BEGIN {
    cpu = (c1 - c0) / hz; printf "RESULT %s %s: %d MiB of a %.0f MiB file in %.1f s = %.0f MiB/s; bc5-mount CPU %.1f s = %.2f ms/MiB, %.0f %% of a core\n", tag, l, m, sz / 1048576, b - a, m / (b - a), cpu, 1000 * cpu / m, 100 * cpu / (b - a) }'
  fusermount3 -u "$M" 2> /dev/null || fusermount3 -u -z "$M"
  for _ in $(seq 40); do kill -0 "$mp" 2> /dev/null || break; sleep 0.25; done
}
echo "$TAG: mount $(md5sum < "$BM" | cut -c1-8), pieces word [${BC5_MOUNT_AHEAD_PIECES:-}], $(date '+%F %T')"
one buf1m bs=1M count="$BIG"
one dir1m bs=1M count="$BIG" iflag=direct
one dir128k bs=128k count=$((BIG * 8)) iflag=direct
