#!/usr/bin/env bash
# BC5 exp 0447 (box side): the second title from its NAS package for 600 s with the PRIVATE bc5-mount
# (~/bc5-work/exp0447/bin/bc5-mount: the disk-cache limit from the drive or from BC5_MOUNT_DISK_CACHE_MIB) and a
# PRIVATE disk cache directory (~/bc5-work/exp0447/cache; made once as a reflink copy of the shared
# ~/bc5-data/cache/bc5-mount, which is only read). The launcher is the live play-pkg.sh with 6 lines changed (lean
# log, mount log, save directory, working directory, the mount binary, the cache directory). Same route, save
# snapshot, counters and trace as n447b. Started only on a boot with no GPU kernel line and a free box.
# NASB_CACHE=<name>: the private cache directory under exp0447 (default cache); NASB_EMPTY=1: a new one starts EMPTY
# instead of as a copy of the shared cache (a first start).
# usage: [NASB_CACHE=... NASB_EMPTY=1] nasb0447.sh <tag> [WORD=VALUE ...]     (extra words for the launcher, e.g. BC5_MOUNT_DISK_CACHE_MIB=8192)
set -u
export LC_ALL=C
W=$HOME/bc5-work; E=$W/exp0447; T=$1; shift
stop() { echo "$T NOT STARTED: $*"; exit 1; }
[ -e "$E/raw/$T-nas.txt" ] && stop "tag used"
pgrep '^kyty_emulator' > /dev/null && stop "an emulator runs"
[ ! -s "$W/BOX-LOCK" ] || stop "locked: $(cat "$W/BOX-LOCK")"
g=$(bash "$E/gate0447.sh") || stop "$g"
[ -r /var/mnt/nas-bc5/game.pkg ] || stop "the NAS package is not readable"
grep -q "blacklist=amdgpu" /proc/cmdline && stop "not a stock boot (amdgpu blacklisted on the kernel line: a pinned-driver boot)"
[ -x "$E/bin/bc5-mount" ] || stop "no private bc5-mount"
CD=$E/${NASB_CACHE:-cache}
if [ ! -d "$CD" ]; then
  if [ "${NASB_EMPTY:-0}" = 1 ]; then mkdir "$CD" || stop "cannot make $CD"
  else mkdir "$CD" && cp --reflink=always -p "$HOME"/bc5-data/cache/bc5-mount/* "$CD/" || stop "the cache copy failed"; fi
fi
L=$E/play-pkg-447.sh
sed -e "s#^  EMU=~/bc5-work/kytyplus-build-lean/src/kyty_emulator LOG=~/bc5-work/play-pkg-lean-last.log\$#  EMU=~/bc5-work/kytyplus-build-lean/src/kyty_emulator LOG=$E/raw/$T-play-pkg-lean.log  \# exp 0447#" \
    -e "s#^MLOG=~/bc5-work/play-pkg-mount.log\$#MLOG=$E/raw/$T-play-pkg-mount.log  \# exp 0447#" \
    -e "s#^export KYTY_BC5_SAVEDATA_DIR=\$HOME/bc5-work/_SaveData-pkg-play\$#export KYTY_BC5_SAVEDATA_DIR=$E/wd/$T/_SaveData-pkg-play  \# exp 0447#" \
    -e "s#^cd ~/bc5-work\$#cd $E/wd/$T  \# exp 0447#" \
    -e "s#^BM=~/bc5-work/bc5-tools-ubuntu/release/bc5-mount\$#BM=$E/bin/bc5-mount  \# exp 0447: the private mount#" \
    -e "s#^export BC5_MOUNT_DISK_CACHE=\$HOME/bc5-data/cache/bc5-mount  \\(.*\\)\$#export BC5_MOUNT_DISK_CACHE=$CD  \# exp 0447: the private cache#" \
    "$W/play-pkg.sh" > "$L" || stop "sed"
n=$(diff "$W/play-pkg.sh" "$L" | grep -c '^>')
[ "$n" = 6 ] || stop "the derived launcher has $n changed lines, not 6"
bash -n "$L" && chmod +x "$L" || stop "the derived launcher does not parse"
rm -f "$E/kit/route2.cmd.done"; rm -rf "$E/wd/$T"
mkdir -p "$E/wd/$T/_SaveData" "$E/wd/$T/_SaveData-pkg-play" \
  && find "$E/wda-links" -mindepth 1 -maxdepth 1 -type l ! -name _SaveData ! -name _SaveData-pkg-play -exec cp -P -t "$E/wd/$T" {} + \
  && cp -a "$W/exp0412/night/saves-named/TITLE2" "$E/wd/$T/_SaveData/" || stop "working directory"
[ "$(cd "$E/wd/$T/_SaveData" && find TITLE2 -type f -exec md5sum {} + | sort -k2 | md5sum | cut -c1-16)" = 1151e79071c72b17 ] || stop "the save copy is not the named snapshot"
echo "$(date '+%F %T') $T: boot $(cut -c1-8 /proc/sys/kernel/random/boot_id), private mount $(md5sum < "$E/bin/bc5-mount" | cut -c1-8), cache ${NASB_CACHE:-cache} $(du -sm "$CD" | cut -f1) MiB, /var/home $(df -BG --output=avail /var/home | tail -1) free, words: $*" | tee "$E/raw/$T-run.txt"
cd "$E" && X446_GUARD=600 X446_ENV="KYTY_BC5_INPUT_CMD=$E/kit/route2.cmd KYTY_BC5_MANGOHUD=0 BC5_MOUNT_STATS=5 BC5_MOUNT_TRACE=$E/raw/$T-trace.txt BC5_MOUNT_TRACE_SECS=600 $*" \
  bash "$E/kit/nas447.sh" "$T" drv /var/mnt/nas-bc5/game.pkg 600 2>&1 | grep -v 't1-shots' | tail -5 | cut -c1-300
echo "$(date +%T) cache now $(du -sm "$CD" | cut -f1) MiB; lock [$(cat "$W/BOX-LOCK")]"
