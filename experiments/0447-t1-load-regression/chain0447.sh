#!/usr/bin/env bash
# BC5 exp 0447 (box side): the queued runs, each started only when the box is free (no emulator, no bc5-mount, an
# empty BOX-LOCK) AND this boot has no GPU kernel line at that moment (gate0447.sh, lessons R55/R60):
#   r447<S>1, r447<S>2: two first title starts back to back, nothing dropped between them (the second finds the image
#     in the page cache), with the mount's trace and counters and the emulator's KYTY_BC5_LOAD_STAT;
#   n447<S>: the second title from its NAS package, 600 s, lean, exp 0446's route, BC5_MOUNT_STATS and the trace.
# A tag that already has its end file is skipped, so the chain can be started again after a reboot.
# usage: chain0447.sh <suffix letter>
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0447; S=$1
free() { ! pgrep '^kyty_emulator' > /dev/null && [ ! -s "$HOME/bc5-work/BOX-LOCK" ] && ! pgrep -x bc5-mount > /dev/null && bash "$E/gate0447.sh" > /dev/null; }
waitfree() { local i; for i in $(seq 100); do if free; then sleep 6; free && return 0; fi; sleep 10; done; return 1; }
why() { echo "NOT STARTED ($1): $(date +%T) lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)] $(bash "$E/gate0447.sh")"; exit 0; }
for t in "r447${S}1" "r447${S}2"; do
  [ -e "$E/raw/$t-end.txt" ] && { echo "$t: done before"; continue; }
  waitfree || why "$t"
  echo "$(date +%T) boot $(cut -c1-8 /proc/sys/kernel/random/boot_id) up $(cut -d' ' -f1 /proc/uptime)"
  bash "$E/run0447.sh" "$t" warm
done
T=n447$S
[ -e "$E/raw/$T-nas.txt" ] && { echo "$T: done before"; exit 0; }
waitfree || why "$T"
[ -r /var/mnt/nas-bc5/game.pkg ] || { echo "$T NOT STARTED: the NAS package is not readable (the share is mounted by hand after a reboot)"; exit 0; }
rm -f "$E/kit/route2.cmd.done"; rm -rf "$E/wd/$T"
mkdir -p "$E/wd/$T/_SaveData" "$E/wd/$T/_SaveData-pkg-play" \
  && find "$E/wda-links" -mindepth 1 -maxdepth 1 -type l ! -name _SaveData ! -name _SaveData-pkg-play -exec cp -P -t "$E/wd/$T" {} + \
  && cp -a "$HOME/bc5-work/exp0412/night/saves-named/TITLE2" "$E/wd/$T/_SaveData/" \
  && sed -i "s#n447[a-z0-9]*#$T#g" "$E/play-pkg-447.sh" \
  && [ "$(diff "$HOME/bc5-work/play-pkg.sh" "$E/play-pkg-447.sh" | grep -c '^>')" = 4 ] || { echo "$T NOT STARTED: setup failed"; exit 0; }
[ "$(cd "$E/wd/$T/_SaveData" && find TITLE2 -type f -exec md5sum {} + | sort -k2 | md5sum | cut -c1-16)" = 1151e79071c72b17 ] || { echo "$T NOT STARTED: the save copy is not the named snapshot"; exit 0; }
cd "$E" && X446_GUARD=600 X446_ENV="KYTY_BC5_INPUT_CMD=$E/kit/route2.cmd KYTY_BC5_MANGOHUD=0 BC5_MOUNT_STATS=5 BC5_MOUNT_TRACE=$E/raw/$T-trace.txt BC5_MOUNT_TRACE_SECS=600" \
  bash "$E/kit/nas447.sh" "$T" drv /var/mnt/nas-bc5/game.pkg 600 2>&1 | tail -5 | cut -c1-300
echo "$(date +%T) lock [$(cat "$HOME/bc5-work/BOX-LOCK")]"
