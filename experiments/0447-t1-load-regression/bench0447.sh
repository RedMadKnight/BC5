#!/usr/bin/env bash
# BC5 exp 0447 (box side): read benchmark of the first-title image through bc5-mount, no emulator.
# One arm = a fresh private mount with the named bc5-mount binary, the same files in the same order read by P
# parallel readers, then the unmount. Printed per arm: seconds, MiB read, MiB/s, bc5-mount CPU seconds and CPU ms per
# MiB, bytes bc5-mount read from the drive, and the growth of the box's I/O pressure totals.
#   cold: the image's page cache is dropped first (posix_fadvise through dd iflag=nocache; no sudo)
#   warm: it is left as the arm before left it (the mount itself is always fresh, so its decode cache is empty)
#   raw:  no mount: the first RAW_MIB of the image file read with dd after the same drop (the drive and btrfs alone)
# The file list is made once (path order, up to LIST_MIB in all) and kept in ~/bc5-work/exp0447/files.txt (game file
# names: it stays on the box). BOX-LOCK: one line of ours, claimed by hard link, cleared at the end; refuses when an
# emulator runs or the lock is not empty.
# RD=direct: each file is read with dd bs=1M iflag=direct (as the emulator's APR reads since exp 0415), not cat.
# usage: [RD=direct] bench0447.sh <tag> <bc5-mount binary|-> <cold|warm|raw> [P readers, default 8]
set -u
export LC_ALL=C LANGUAGE=C
W=$HOME/bc5-work; E=$W/exp0447; LOCK=$W/BOX-LOCK
IMG="$HOME/bc5-data/games/TITLE1 - T1_4xx.ffpfsc"
M=$E/mnt; LIST=$E/files.txt
TAG=$1; BM=$2; MODE=$3; P=${4:-8}
LIST_MIB=${LIST_MIB:-4096}; RAW_MIB=${RAW_MIB:-4096}
OUT=$E/$TAG.txt
stop() { echo "bench0447 STOP: $*"; exit 1; }
[ ! -e "$OUT" ] || stop "tag $TAG is used"
pgrep '^kyty_emulator' > /dev/null && stop "an emulator runs"
[ -f "$IMG" ] || stop "no image"
mountpoint -q "$M" 2> /dev/null && stop "$M is mounted"
# ---- the lock
LINE="exp 0447 ($TAG) | bc5-mount read benchmark, no emulator, a few minutes | $(date '+%F %T')"
T=$E/.lock.$$
printf '%s\n' "$LINE" > "$T" || stop "cannot write $T"
if [ -e "$LOCK" ]; then
  [ -f "$LOCK" ] && [ ! -L "$LOCK" ] || { rm -f "$T"; stop "the lock is not a plain file"; }
  [ ! -s "$LOCK" ] || { rm -f "$T"; stop "foreign lock: $(cat "$LOCK")"; }
  mv -T "$LOCK" "$T.aside" 2> /dev/null || { rm -f "$T"; stop "the lock moved under us"; }
fi
if ! ln "$T" "$LOCK" 2> /dev/null; then rm -f "$T"; [ -s "$T.aside" ] || rm -f "$T.aside"; stop "lost the claim to: $(cat "$LOCK" 2> /dev/null)"; fi
if [ -s "$T.aside" ]; then mv -fT "$T.aside" "$LOCK"; rm -f "$T"; stop "a foreign lock arrived during the claim"; fi
rm -f "$T" "$T.aside"
[ "$(cat "$LOCK" 2> /dev/null)" = "$LINE" ] || stop "the lock does not read back as ours"
MP=""
release() {
  if mountpoint -q "$M" 2> /dev/null; then fusermount3 -u "$M" 2> /dev/null || fusermount3 -u -z "$M" 2> /dev/null; fi
  if [ -n "$MP" ]; then for _ in $(seq 40); do kill -0 "$MP" 2> /dev/null || break; sleep 0.25; done; fi
  [ "$(cat "$LOCK" 2> /dev/null)" = "$LINE" ] && : > "$LOCK"
}
trap release EXIT
psi() { awk '{for (i = 1; i <= NF; i++) if ($i ~ /^total=/) { sub("total=", "", $i); printf "%s ", $i }}' /proc/pressure/io; }
now() { date +%s.%N; }
emu() { pgrep '^kyty_emulator' > /dev/null; }
{
echo "tag $TAG mode $MODE reader ${RD:-cat} readers $P binary $BM $( [ "$BM" = - ] || md5sum < "$BM" | cut -c1-8 ) at $(date '+%F %T') kernel $(uname -r)"
echo "df: $(df -BM --output=avail,pcent /var/home | tail -1)"
[ "$MODE" = warm ] || dd if="$IMG" iflag=nocache count=0 2> /dev/null
if [ "$MODE" = raw ]; then
  p0=$(psi); t0=$(now)
  dd if="$IMG" of=/dev/null bs=1M count="$RAW_MIB" 2> /dev/null
  t1=$(now); p1=$(psi)
  awk -v a="$t0" -v b="$t1" -v m="$RAW_MIB" -v p0="$p0" -v p1="$p1" 'BEGIN { split(p0, x, " "); split(p1, y, " "); printf "RESULT %s raw: %.1f s, %d MiB, %.0f MiB/s; io pressure some +%.1f s, full +%.1f s\n", "'"$TAG"'", b - a, m, m / (b - a), (y[1] - x[1]) / 1e6, (y[2] - x[2]) / 1e6 }'
  exit 0
fi
[ -x "$BM" ] || { echo "RESULT $TAG: no binary"; exit 1; }
mkdir -p "$M"
BC5_MOUNT_STATS=5 "$BM" mount "$IMG" "$M" > "$E/$TAG-mount.log" 2>&1 &
MP=$!
for _ in $(seq 100); do mountpoint -q "$M" && break; sleep 0.2; done
mountpoint -q "$M" || { echo "RESULT $TAG: the mount failed: $(head -c 300 "$E/$TAG-mount.log")"; exit 1; }
echo "mount: $(head -1 "$E/$TAG-mount.log")"
if [ ! -s "$LIST" ]; then
  ( cd "$M" && find . -type f -printf '%s\t%p\n' | sort -t "$(printf '\t')" -k2 | awk -F '\t' -v lim="$LIST_MIB" '{ if (s + $1 > lim * 1048576) next; s += $1; print $2 }' ) > "$LIST"
fi
n=$(wc -l < "$LIST")
c0=$(awk '{print $14 + $15}' "/proc/$MP/stat"); r0=$(awk '/^read_bytes/ {print $2}' "/proc/$MP/io"); p0=$(psi); t0=$(now)
bytes=$( cd "$M" && tr '\n' '\0' < "$LIST" | xargs -0 -P "$P" -n 16 sh -c 'for f; do if [ "${RD:-}" = direct ]; then dd if="$f" bs=1M iflag=direct 2> /dev/null | wc -c; else cat "$f" 2> /dev/null | wc -c; fi; done' sh | awk '{s += $1} END {printf "%d", s}' )
t1=$(now); p1=$(psi); c1=$(awk '{print $14 + $15}' "/proc/$MP/stat"); r1=$(awk '/^read_bytes/ {print $2}' "/proc/$MP/io")
emu && echo "NOTE: an emulator started during the arm: not a measurement"
awk -v a="$t0" -v b="$t1" -v by="$bytes" -v c0="$c0" -v c1="$c1" -v r0="$r0" -v r1="$r1" -v p0="$p0" -v p1="$p1" -v n="$n" -v hz="$(getconf CLK_TCK)" -v tag="$TAG" -v mode="$MODE" 'BEGIN {
  split(p0, x, " "); split(p1, y, " "); m = by / 1048576; cpu = (c1 - c0) / hz
  printf "RESULT %s %s: %d files, %.1f s, %.0f MiB, %.0f MiB/s; bc5-mount CPU %.1f s = %.2f ms/MiB, %.0f %% of a core; read from the drive %.0f MiB; io pressure some +%.1f s, full +%.1f s\n", tag, mode, n, b - a, m, m / (b - a), cpu, 1000 * cpu / m, 100 * cpu / (b - a), (r1 - r0) / 1048576, (y[1] - x[1]) / 1e6, (y[2] - x[2]) / 1e6 }'
} 2>&1 | tee "$OUT"
