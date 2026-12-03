#!/usr/bin/env bash
# BC5 exp 0447 (box side): the third title started from its PACKAGE on the NAS (nobody had; exp 0439 runs the
# installed folder), to read what bc5-mount asks of the NAS with the cache change.
# - the package is mounted here by the private bc5-mount (~/bc5-work/exp0447/bin/bc5-mount) at a private mountpoint
#   with a private disk cache directory (cache3: EMPTY before the first run, kept between runs of one series), the
#   mount's counters every 5 s and its read trace;
# - the emulator: exp 0439's pinned private normal build 138e6779 through a copy of its launcher play439.sh with ONE
#   line changed (the log file), started through the user manager as its runner does, with exactly the words of the
#   maintainer's test launcher for this title (exp 0439's k439/t3-test.sh, read 2026-11-26; they are that private
#   build's words, none is added here) and the game directory and its fakelib pointed at the mount;
# - a private copy of exp 0439's read-only save snapshot (never the live save folder); no pad input;
# - own BOX-LOCK line, released on every exit path; refused when an emulator runs, the lock is held, this boot has a
#   GPU kernel line (gate0447.sh) or is not a stock boot; ulimit -c 0;
# - per second: I/O pressure, the mount's rchar and drive bytes and RSS, MemAvailable, swap; a shot every SHOT_S
#   seconds into the private screens folder (never git), with each shot's file size as a black / not-black mark;
# - ends at <seconds>, or when MemAvailable falls under GUARD_MB (1,200: this title sits at the wall), or at a GPU
#   kernel line, or when the emulator ends by itself.
# T3_CACHE=<name>: the private cache directory under exp0447 (default cache3; a new name starts empty);
# T3_MOUNT_WORDS="WORD=VALUE ...": more words for bc5-mount (e.g. BC5_MOUNT_COLD_FETCH=0).
# usage: [DRY=1] [T3_CACHE=...] [T3_MOUNT_WORDS=...] t3_0447.sh <tag> <seconds>
#   DRY=1: mounts, checks the mounted game (param.json, eboot.bin, fakelib), prints what would start, unmounts;
#   takes no lock, starts no emulator.
set -u
export LC_ALL=C
W=$HOME/bc5-work; E=$W/exp0447; K=$W/exp0439/k439; R=$E/raw; LOCK=$W/BOX-LOCK
TAG=$1; SECS=$2; DRY=${DRY:-0}
B=$E/bin/bc5-mount; BIN=$K/normal/kyty_emulator.138e6779; PIN=138e6779
PKG=$(ls /var/mnt/nas-bc5/*TITLE3*.pkg 2> /dev/null | head -1)
M=$E/mnt3; C=$E/${T3_CACHE:-cache3}; L=$E/play439-447.sh; SH=$HOME/bc5-data/priv/t3-screens/$TAG
stop() { echo "t3_0447 NOT STARTED: $*"; exit 1; }
case "$TAG" in *[!A-Za-z0-9]* | "") stop "the tag is letters and digits" ;; esac
[ ! -e "$R/$TAG-end.txt" ] || stop "tag used"
[ -n "$PKG" ] && [ -r "$PKG" ] || stop "the package on the NAS is not readable"
[ "$(md5sum < "$BIN" 2> /dev/null | cut -c1-8)" = "$PIN" ] || stop "the emulator is not $PIN"
[ -x "$B" ] || stop "no private bc5-mount"
pgrep '^kyty_emulator' > /dev/null && stop "an emulator runs"
pgrep -x bc5-mount > /dev/null && stop "a bc5-mount runs"
mountpoint -q "$M" 2> /dev/null && stop "$M is mounted"
if [ "$DRY" != 1 ]; then
  [ ! -s "$LOCK" ] || stop "locked: $(cat "$LOCK")"
  g=$(bash "$E/gate0447.sh") || stop "$g"
  grep -q "blacklist=amdgpu" /proc/cmdline && stop "not a stock boot"
fi
LINE="exp 0447 | third title from its NAS package $TAG, $SECS s | $(date '+%F %T')"
MP=""; HELD=0
finish() {
  local p; p=$(pgrep -o '^kyty_emulator')
  if [ -n "$p" ] && [ "$(readlink -f "/proc/$p/exe")" = "$(readlink -f "$BIN")" ]; then kill "$p" 2> /dev/null; for _ in $(seq 100); do [ -d "/proc/$p" ] || break; sleep 0.1; done; [ -d "/proc/$p" ] && kill -9 "$p" 2> /dev/null; fi
  if mountpoint -q "$M" 2> /dev/null; then sleep 2; fusermount3 -u "$M" 2> /dev/null || fusermount3 -u -z "$M" 2> /dev/null; fi
  if [ -n "$MP" ]; then for _ in $(seq 60); do kill -0 "$MP" 2> /dev/null || break; sleep 0.25; done; fi
  [ "$HELD" = 1 ] && [ "$(cat "$LOCK" 2> /dev/null)" = "$LINE" ] && : > "$LOCK"
}
trap finish EXIT
if [ "$DRY" != 1 ]; then
  T=$E/.lock.$$
  printf '%s\n' "$LINE" > "$T" || stop "cannot write $T"
  if [ -e "$LOCK" ]; then
    [ -f "$LOCK" ] && [ ! -L "$LOCK" ] && [ ! -s "$LOCK" ] || { rm -f "$T"; stop "the lock is held or not a plain file"; }
    mv -T "$LOCK" "$T.aside" 2> /dev/null || { rm -f "$T"; stop "the lock moved under us"; }
  fi
  if ! ln "$T" "$LOCK" 2> /dev/null; then rm -f "$T"; [ -s "$T.aside" ] || rm -f "$T.aside"; stop "lost the claim to: $(cat "$LOCK" 2> /dev/null)"; fi
  if [ -s "$T.aside" ]; then mv -fT "$T.aside" "$LOCK"; rm -f "$T"; stop "a foreign lock arrived during the claim"; fi
  rm -f "$T" "$T.aside"
  [ "$(cat "$LOCK" 2> /dev/null)" = "$LINE" ] || stop "the lock does not read back as ours"
  HELD=1
fi
mkdir -p "$M" "$C" "$R"
# shellcheck disable=SC2086
env MALLOC_ARENA_MAX=2 BC5_MOUNT_DISK_CACHE=$C BC5_MOUNT_STATS=5 BC5_MOUNT_TRACE=$R/$TAG-trace.txt BC5_MOUNT_TRACE_SECS=$SECS ${T3_MOUNT_WORDS:-} \
  "$B" mount "$PKG" "$M" > "$R/$TAG-mount.log" 2>&1 &
MP=$!
t0=$(date +%s.%N)
for _ in $(seq 600); do [ -s "$M/sce_sys/param.json" ] && break; kill -0 "$MP" 2> /dev/null || break; sleep 0.2; done
[ -s "$M/sce_sys/param.json" ] || { echo "$TAG: the mount did not come up: $(head -c 400 "$R/$TAG-mount.log")"; exit 1; }
echo "$TAG: mounted in $(awk -v a="$t0" -v b="$(date +%s.%N)" 'BEGIN {printf "%.1f", b - a}') s; $(grep -a 'on-disk' "$R/$TAG-mount.log" | sed 's/.*cache in [^:]*: //')"
sed -e "s#^LOG=~/bc5-work/play-last.log\$#LOG=$R/$TAG-play.log  \# exp 0447: own log#" "$K/play439.sh" > "$L" || exit 1
[ "$(diff "$K/play439.sh" "$L" | grep -c '^>')" = 1 ] && bash -n "$L" && chmod +x "$L" || { echo "$TAG: the derived launcher is not one line changed"; exit 1; }
# the words of exp 0439's k439/t3-test.sh (the maintainer's test launcher), with its game directory replaced by the mount
EXTRA="BC5_SYSMODULES_PACK_DIR=$M/fakelib BC5_DIRECT_DCC_PRESENT=2 BC5_DIRECT_IB_CHAIN=1 BC5_DIRECT_IB_CHAIN_FLAT=1
BC5_DIRECT_AGC_EOP_IDENT=1 BC5_DIRECT_FLAT_APERTURE=1 BC5_DIRECT_FLAT_APERTURE_PIECES=1 BC5_DIRECT_TIMEOUT_PROBE=1 BC5_DIRECT_UMR_ON_TIMEOUT=1
BC5_0439_PIECE_WAITS=1 BC5_0439_SERIAL=c BC5_0439_PASS_CONTEXT_CONTROL=1 BC5_0439_FLIP_LABEL_PIECES=1
BC5_RUN_ENV=$W/exp0439/run-log.env BC5_0439_FRAME_DUMP=$HOME/bc5-data/priv/frames"
SAVE=$E/save3-$TAG
wl=$(ls -1 "/run/user/$(id -u)/" 2> /dev/null | grep -m1 -E '^wayland-[0-9]+$'); wl=${wl:-wayland-0}
if [ "$DRY" = 1 ]; then
  echo "DRY: param.json $(wc -c < "$M/sce_sys/param.json") bytes, title id $(sed -n 's/.*"titleId" *: *"\([A-Za-z0-9]*\)".*/\1/p' "$M/sce_sys/param.json" | head -1); eboot.bin $(stat -c %s "$M/eboot.bin" 2> /dev/null || echo MISSING) bytes; fakelib: $(ls "$M/fakelib" 2> /dev/null | wc -l) entries; top level: $(ls "$M" | tr '\n' ' ' | cut -c1-200)"
  echo "DRY: would start: systemd-run --user --collect --unit=bc5-0447-$TAG ... env BC5_GAME_DIR=$M P439_BIN=$BIN BC5_LEAN=0 BC5_LOGS=1 PLAY_CAPTURE=1 WAYLAND_DISPLAY=$wl KYTY_BC5_SAVEDATA_DIR=$SAVE <EXTRA> $L $M"
  echo "DRY: EXTRA = $(echo $EXTRA)"
  echo "DRY: lock would be: $LINE; gate: $(bash "$E/gate0447.sh" > /dev/null && echo clean || echo refused)"
  exit 0
fi
mkdir -p "$SAVE" "$SH" && chmod 700 "$SH" && cp -a "$HOME/bc5-data/saves/fn439-mode-p"/. "$SAVE"/ && chmod -R u+w "$SAVE" || { echo "$TAG: the save copy failed"; exit 1; }
echo "$(date '+%F %T') $TAG: boot $(cut -c1-8 /proc/sys/kernel/random/boot_id), kernel $(uname -r), emulator $PIN, mount $(md5sum < "$B" | cut -c1-8) words [${T3_MOUNT_WORDS:-}] cache dir ${T3_CACHE:-cache3}, package $(stat -c %s "$PKG") bytes, cache $(du -sm "$C" | cut -f1) MiB, /var/home $(df -BG --output=avail /var/home | tail -1 | tr -d ' ') free, available $(awk '/MemAvailable/ {print int($2 / 1024)}' /proc/meminfo) MiB" | tee "$R/$TAG-run.txt"
# shellcheck disable=SC2086
systemd-run --user --collect --unit="bc5-0447-$TAG" --setenv=WAYLAND_DISPLAY="$wl" --setenv=XDG_RUNTIME_DIR="/run/user/$(id -u)" \
    /usr/bin/bash -c 'ulimit -c 0; l=$1; d=$2; shift 2; exec env "$@" "$l" "$d"' \
    _ "$L" "$M" BC5_GAME_DIR="$M" P439_BIN="$BIN" BC5_LEAN=0 BC5_LOGS=1 PLAY_CAPTURE=1 WAYLAND_DISPLAY="$wl" KYTY_BC5_SAVEDATA_DIR="$SAVE" $EXTRA > "$R/$TAG-launch.out" 2>&1
t=0; while ! pgrep '^kyty_emulator' > /dev/null && [ $t -lt 600 ]; do sleep 0.1; t=$((t + 1)); done
pgrep '^kyty_emulator' > /dev/null || { echo "$TAG: no emulator within 60 s: $(tail -c 300 "$R/$TAG-launch.out")" | tee "$R/$TAG-end.txt"; exit 1; }
st=$(date +%s); why="ran $SECS s"; minav=99999999; nshot=${SHOT_FROM:-5}; ngate=10
echo "# el io_full_avg10 mount_rchar_MiB mount_drive_MiB mount_rss_MiB avail_MiB swap_MiB" > "$R/$TAG-io.txt"
: > "$R/$TAG-shots.txt"
while :; do
  el=$(( $(date +%s) - st ))
  pid=$(pgrep -o '^kyty_emulator') || { why="the emulator ended by itself at $el s"; break; }
  [ "$el" -ge "$SECS" ] && break
  ma=$(awk '/^MemAvailable:/ {print int($2 / 1024)}' /proc/meminfo); sw=$(awk '/SwapTotal/ {t = $2} /SwapFree/ {f = $2} END {print int((t - f) / 1024)}' /proc/meminfo)
  [ "$ma" -lt "$minav" ] && minav=$ma
  io=$(awk '/^full/ {split($2, a, "="); print a[2]}' /proc/pressure/io)
  echo "$el $io $(awk '/^rchar/ {print int($2 / 1048576)}' "/proc/$MP/io" 2> /dev/null) $(awk '/^read_bytes/ {print int($2 / 1048576)}' "/proc/$MP/io" 2> /dev/null) $(awk '/VmRSS/ {print int($2 / 1024)}' "/proc/$MP/status" 2> /dev/null) $ma $sw" >> "$R/$TAG-io.txt"
  if [ "$ma" -lt "${GUARD_MB:-1200}" ]; then why="TEST GUARD at $el s: available $ma MiB"; break; fi
  if [ "$el" -ge "$ngate" ]; then ngate=$((ngate + 10)); bash "$E/gate0447.sh" > /dev/null || { why="a GPU kernel line at $el s"; break; }; fi
  if [ "$el" -ge "$nshot" ]; then
    nshot=$((nshot + ${SHOT_S:-3}))
    ( env XDG_RUNTIME_DIR="/run/user/$(id -u)" WAYLAND_DISPLAY="$wl" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u)/bus" timeout 8 spectacle -b -n -f -o "$SH/t${el}s.png" > /dev/null 2>&1; echo "$el $(stat -c %s "$SH/t${el}s.png" 2> /dev/null || echo 0)" >> "$R/$TAG-shots.txt" ) &
  fi
  sleep 1
done
sleep 9  # the last shots (8 s at most each); NOT a bare wait: it would wait for bc5-mount too, which runs until the unmount
# (2026-11-26: y447a hung there and its emulator ran 73 minutes with the lock held)
grep -a stats "$R/$TAG-mount.log" | tail -1 > "$R/$TAG-stats-last.txt"
finish; MP=""
cap=$(cat "$W/last-play-capture" 2> /dev/null)
echo "$TAG: $why; lowest available $minav MiB; GPU gate $(bash "$E/gate0447.sh" > /dev/null && echo clean || echo "NOT clean"); capture ${cap:-none}; shots $(ls "$SH" 2> /dev/null | wc -l) in $SH; lock [$(cat "$LOCK" 2> /dev/null)]" | tee "$R/$TAG-end.txt"
sed -E 's/.*: served/   mount: served/' "$R/$TAG-stats-last.txt" | cut -c1-220
grep -ac "dropped" "$R/$TAG-mount.log" | sed 's/^/   dropped lines: /'
