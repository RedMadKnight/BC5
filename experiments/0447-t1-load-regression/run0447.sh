#!/usr/bin/env bash
# BC5 exp 0447 (box side): one first-title start of 180 s on the shared normal build with the mount's read trace.
# The start itself is kit/start447.sh, a copy of exp 0446's start446g.sh with its paths and lock text renamed (its own
# BOX-LOCK line, released by its trap; a private working directory with an empty _SaveData; the kernel log watched;
# the launcher derived from the shared play-t1.sh with three lines changed). Scripted presses as exp 0446's x446p
# runs (kit/press446.cmd: cross at 58 s and 63 s), windowed (kit/menu-win).
# Added here: BC5_MOUNT_TRACE (every image read of bc5-mount: ms, offset, length) for 200 s, BC5_MOUNT_STATS=5,
# exp 0446's per-second sampler, and for "cold" the image's page cache dropped first (dd iflag=nocache, no sudo).
# Also KYTY_BC5_LOAD_STAT (exp 0415: per-second counters of the emulator, among them apr_read: calls and time).
# usage: run0447.sh <tag> cold|warm [WORD=VALUE ...]
set -u
export LC_ALL=C
W=$HOME/bc5-work; E=$W/exp0447; R=$E/raw
TAG=$1; MODE=$2; shift 2  # further arguments: more words for the launcher
IMG="$HOME/bc5-data/games/TITLE1 - T1_4xx.ffpfsc"
BIN=$W/kytyplus-build/src/kyty_emulator
pgrep '^kyty_emulator' > /dev/null && { echo "run0447 STOP: an emulator runs"; exit 1; }
g=$(bash "$E/gate0447.sh") || { echo "run0447 STOP: $g"; exit 1; }  # R55: no run on a boot after a GPU line
[ ! -s "$W/BOX-LOCK" ] || { echo "run0447 STOP: locked: $(cat "$W/BOX-LOCK")"; exit 1; }
pgrep -x bc5-mount > /dev/null && { echo "run0447 STOP: a bc5-mount runs"; exit 1; }
[ ! -e "$R/$TAG-end.txt" ] || { echo "run0447 STOP: tag used"; exit 1; }
MD=$(md5sum < "$BIN" | cut -d' ' -f1)
case "$MD" in 5727b07f*) ;; *) echo "run0447 STOP: the shared normal is ${MD:0:8}, not 5727b07f"; exit 1 ;; esac
rm -f "$E/kit/press446.cmd.done"
echo "$(date '+%F %T') $TAG $MODE: boot $(cut -c1-8 /proc/sys/kernel/random/boot_id), up $(cut -d' ' -f1 /proc/uptime) s, kernel $(uname -r), /var/home $(df -BG --output=avail,pcent /var/home | tail -1), io pressure $(tr '\n' ' ' < /proc/pressure/io)" > "$R/$TAG-run.txt"
[ "$MODE" = cold ] && dd if="$IMG" iflag=nocache count=0 2> /dev/null
bash "$E/kit/sample446.sh" "$R/$TAG-io.txt" 205 &
SP=$!
( cd "$E" && P_BIN=$BIN P_WANT=$MD bash "$E/kit/start447.sh" "$TAG" t1 180 \
    KYTY_BC5_MENU_DIR="$E/kit/menu-win" KYTY_BC5_INPUT_CMD="$E/kit/press446.cmd" \
    BC5_MOUNT_TRACE="$R/$TAG-trace.txt" BC5_MOUNT_TRACE_SECS=200 BC5_MOUNT_STATS=5 KYTY_BC5_LOAD_STAT="$R/$TAG-loadstat.txt" "$@" 2>&1 | tail -2 )
kill "$SP" 2> /dev/null; wait "$SP" 2> /dev/null
for _ in $(seq 30); do pgrep -x bc5-mount > /dev/null || break; sleep 0.5; done
cp -p "$W/play-mount.log" "$R/$TAG-mount.log" 2> /dev/null
echo "trace lines $(wc -l < "$R/$TAG-trace.txt" 2> /dev/null); mount log lines $(wc -l < "$R/$TAG-mount.log" 2> /dev/null); lock [$(cat "$W/BOX-LOCK" 2> /dev/null)]; mount left $(pgrep -x bc5-mount > /dev/null && echo yes || echo no)" | tee -a "$R/$TAG-run.txt"
