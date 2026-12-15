#!/usr/bin/env bash
# BC5: start ONE game, any title, on the direct GPU path with the shared build and the settings of
# ~/bc5-work/bc5-run.env (exp 0448, 2026-12-01: the maintainer's order that no title needs a word of its own).
# What is started is decided only by what the argument IS, never by a title id or a name:
#   BC5_GAME_DIR=<folder>                          an installed or unpacked game: run from the folder, no mount
#   BC5_PKG=<file.pkg>                             a package: mounted with bc5-mount (its block cache, two malloc arenas)
#   BC5_FFPFSC=<image> BC5_FFPFSC_MOUNT=<dir>      a game image: mounted with bc5-mount at the given mountpoint
# play-any.sh (the two desktop shortcuts) calls it with one of the three. It replaces the two per-title scripts; it
# sets no behaviour word: what a title needs the build decides at run time (src/bc5/switch_defaults.hpp and the code).
# Runs on the host; started over ssh it must go through the user manager (systemd-run --user) for rtkit (F860).
# The emulator's output goes to ~/bc5-work/play-last.log (lean: play-lean-last.log), the mount's to play-mount.log.
set -u
ulimit -c 0  # exp 0409/0413: no core dump of the emulator (systemd-coredump froze the desktop for minutes)
EMU=~/bc5-work/kytyplus-build/src/kyty_emulator
ENVF=${BC5_RUN_ENV:-$HOME/bc5-work/bc5-run.env}
LOG=~/bc5-work/play-last.log
# BC5_LEAN=1 (the lean shortcut): the build without tracing, journal, counters, recorder or samplers; its own log.
if [ "${BC5_LEAN:-0}" = 1 ]; then
  EMU=~/bc5-work/kytyplus-build-lean/src/kyty_emulator LOG=~/bc5-work/play-lean-last.log
fi
MLOG=~/bc5-work/play-mount.log
# With BC5_LEAN=1 this script writes no log at all; BC5_LOGS=1 keeps its logs.
# A test runner may name the two logs of its run (BC5_PLAY_LOG, BC5_MOUNT_LOG); the shortcuts never do.
[ -n "${BC5_PLAY_LOG:-}" ] && LOG=$BC5_PLAY_LOG
[ -n "${BC5_MOUNT_LOG:-}" ] && MLOG=$BC5_MOUNT_LOG
if [ "${BC5_LEAN:-0}" = 1 ] && [ "${BC5_LOGS:-0}" != 1 ]; then LOG=/dev/null MLOG=/dev/null; fi
[ -n "${BC5_EMU:-}" ] && EMU=$BC5_EMU  # another binary (an A/B against an older build)
BM=${BC5_MOUNT_BIN:-$HOME/bc5-work/bc5-tools-ubuntu/release/bc5-mount}

say() { echo "$*"; command -v notify-send >/dev/null 2>&1 && notify-send "BC5" "$*" 2>/dev/null; }

# What the argument is: a folder, a package or an image. Exactly one.
KIND="" SRC="" M=""
if [ -n "${BC5_GAME_DIR:-}" ]; then KIND=dir; M=$BC5_GAME_DIR
elif [ -n "${BC5_PKG:-}" ]; then KIND=pkg; SRC=$BC5_PKG; M=${BC5_PKG_MOUNT:-$HOME/bc5-data/mnt/pkg-play}
elif [ -n "${BC5_FFPFSC:-}" ]; then KIND=image; SRC=$BC5_FFPFSC; M=${BC5_FFPFSC_MOUNT:-}
else say "Nothing to start: give BC5_GAME_DIR, BC5_PKG or BC5_FFPFSC (play-any.sh does)."; exit 1; fi

if pgrep '^kyty_emulator' >/dev/null; then say "The emulator is already running."; exit 1; fi
[ -x "$EMU" ] || { say "No emulator build at $EMU"; exit 1; }
[ -r "$ENVF" ] || { say "No settings file at $ENVF"; exit 1; }
case $KIND in
  dir) [ -d "$M" ] || { say "No game folder at $M."; exit 1; } ;;
  pkg) [ -r "$SRC" ] || { say "No package at $SRC"; exit 1; } ;;
  image) [ -r "$SRC" ] || { say "No game image at $SRC"; exit 1; }
         [ -n "$M" ] || { say "No mountpoint for the image (BC5_FFPFSC_MOUNT)."; exit 1; } ;;
esac

PLAY_ARGS=""
while IFS= read -r line; do
  case "$line" in ''|'#'*) continue ;; esac
  key=${line%%=*}; val=${line#*=}
  if [ "$key" = PLAY_ARGS ]; then PLAY_ARGS=$val; else export "$key=$val"; fi
done < "$ENVF"
PLAY_ARGS="$PLAY_ARGS ${BC5_PLAY_ARGS:-}"  # extra emulator arguments for this start (a test runner: --fullscreen)
unset BC5_GC_DUMP_DIR
[ "${BC5_LEAN:-0}" = 1 ] && unset KYTY_BC5_INPUT_RECORD PLAY_CAPTURE  # lean: no input recorder, no journal
# A property of mounting a PACKAGE, not of a title: decoded blocks kept between starts (exp 0113, at most 8 GiB).
[ "$KIND" = pkg ] && export BC5_MOUNT_DISK_CACHE=${BC5_MOUNT_DISK_CACHE:-$HOME/bc5-data/cache/bc5-mount} && export BC5_MOUNT_DISK_CACHE_FLOOR_MIB=${BC5_MOUNT_DISK_CACHE_FLOOR_MIB:-81920}  # 2026-12-16, the maintainer: the cache leaves 80 GiB free
# The normal build's diagnostics, the same for every title (none with BC5_LEAN=1):
#   at a fence timeout, the buffer the GPU ran is dumped and its draws journalled (exp 0160; BC5_NO_TIMEOUT_PROBE=1: off)
#   PLAY_CAPTURE=1 in the settings file: the direct path's journal with the frame profile, under
#   ~/bc5-data/captures/play-<date>/gc; the capture's folder is written to ~/bc5-work/last-play-capture
#   one line a second each: the frame-time counter, the audio push rate, the measure line (exp 0174)
if [ "${BC5_LEAN:-0}" != 1 ]; then
  [ "${BC5_NO_TIMEOUT_PROBE:-0}" = 1 ] || export BC5_DIRECT_TIMEOUT_PROBE=1
  if [ "${PLAY_CAPTURE:-}" = 1 ]; then
    CAPD=$HOME/bc5-data/captures/play-$(date +%Y%m%d-%H%M)
    mkdir -p "$CAPD/gc" && export BC5_GC_DUMP_DIR="$CAPD/gc" BC5_DIRECT_FRAME_PROFILE=1 BC5_DIRECT_TIMING=1
    echo "$CAPD" > ~/bc5-work/last-play-capture
  fi
  export KYTY_BC5_FPS_COUNTER=1 KYTY_BC5_AUDIO_TRACE=1 KYTY_BC5_MEASURE=1
  [ "${BC5_CPU_SAMPLER:-0}" = 1 ] && ( ~/bc5-work/cpu-sampler.sh 0 7200 ~/bc5-work/cpu-last.txt < /dev/null > /dev/null 2>&1 & )
fi
~/bc5-work/pad-volume.sh >> "$LOG" 2>&1 || true; ~/bc5-work/pad-volume.sh --watch $$ >> "$LOG" 2>&1 &  # F94: the pad ALSA volume resets on every replug
export XDG_RUNTIME_DIR=/run/user/$(id -u) WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-wayland-0} DISPLAY=${DISPLAY:-:0}

MP=""
# A mount counts only when the game's sce_sys/param.json reads non-empty (exp 0439: a dead FUSE endpoint still passes
# `mountpoint -q`); a dead one is unmounted, lazily if it must be, before a new mount.
mount_live() { mountpoint -q "$1" && [ -s "$1/sce_sys/param.json" ]; }
mount_clear_dead() { # $1 mountpoint, $2 log
  mountpoint -q "$1" || return 0
  mount_live "$1" && return 0
  echo "$(date '+%F %T') dead mount at $1 (param.json not readable): unmounted" >> "$2"
  fusermount3 -u "$1" 2>> "$2" || fusermount3 -u -z "$1" 2>> "$2"
  ! mountpoint -q "$1"
}
if [ "$KIND" != dir ]; then
  mkdir -p "$M"
  mount_clear_dead "$M" "$MLOG" || { say "A dead mount at $M could not be removed (fusermount3 -u -z failed)."; exit 1; }
  if ! mount_live "$M"; then
    # glibc's malloc arenas capped at 2 for the mount (exp 0288, F353): about 100 MiB less, loads not slower
    MALLOC_ARENA_MAX=2 "$BM" mount "$SRC" "$M" > "$MLOG" 2>&1 &
    MP=$!
    for _ in $(seq 1 300); do mount_live "$M" && break; sleep 0.2; done
  fi
  mount_live "$M" || { say "Mounting failed: $M/sce_sys/param.json is not readable (see $MLOG; with BC5_LEAN=1 run with BC5_LOGS=1 to keep it)."; exit 1; }
fi
# A failed unmount does not hang the launcher: retry, then a lazy unmount, and wait for bc5-mount at most 10 s.
cleanup() {
  [ -n "$MP" ] || return 0
  local i
  for i in 1 2 3 4 5; do fusermount3 -u "$M" 2>> "$MLOG" && break; sleep 1; done
  if mountpoint -q "$M"; then
    echo "$(date '+%F %T') unmount of $M failed 5 times; lazy unmount" >> "$MLOG"
    fusermount3 -u -z "$M" 2>> "$MLOG"
  fi
  for i in $(seq 1 20); do kill -0 "$MP" 2> /dev/null || break; sleep 0.5; done
  if kill -0 "$MP" 2> /dev/null; then
    echo "$(date '+%F %T') bc5-mount $MP still running 10 s after the unmount; not waited for" >> "$MLOG"
  else
    wait "$MP" 2> /dev/null
  fi
}
trap cleanup EXIT

# Where the saves are. The build keeps every title's saves under one root, in a folder named by the title's own id
# (~/bc5-work/_SaveData/<id>). A LEFTOVER, for the maintainer to decide: an older launcher kept saves under a root of
# its own, ~/bc5-work/_SaveData-pkg-play. If that root holds a folder for the game being started (the id is read from
# the game's own sce_sys/param.json, whatever game it is), the saves are there and that root is used, so that no save
# seems lost; otherwise nothing is set. The test is the folder's existence, never a title id written here.
# A save root already given in the environment (a test runner's own copy) is NEVER replaced: a test must not write
# into his saves.
OLDSAVES=$HOME/bc5-work/_SaveData-pkg-play
GID=$(sed -n 's/.*"titleId" *: *"\([A-Za-z0-9]*\)".*/\1/p' "$M/sce_sys/param.json" 2> /dev/null | head -n1)
[ -z "${KYTY_BC5_SAVEDATA_DIR:-}" ] && [ -n "$GID" ] && [ -d "$OLDSAVES/$GID" ] && export KYTY_BC5_SAVEDATA_DIR=$OLDSAVES

{
  echo "== $(date '+%F %T') emulator $(stat -c '%y' "$EMU" | cut -c1-19); a $KIND"
  grep -v '^#' "$ENVF" | grep -v '^$'
} > "$LOG"
cd ~/bc5-work
# Exit code 75 is the F2 menu's "Restart game": start the emulator again, with the mount and the settings kept.
while :; do
  # shellcheck disable=SC2086
  "$EMU" --game "$M" --printf-direction Silent --shader-log-direction Silent --command-buffer-dump false $PLAY_ARGS >> "$LOG" 2>&1
  RC=$?
  [ "$RC" = 75 ] || break
  echo "== $(date '+%F %T') restart requested from the F2 menu" >> "$LOG"
done
echo "== $(date '+%F %T') exit $RC" >> "$LOG"
exit $RC
