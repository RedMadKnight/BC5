#!/usr/bin/env bash
# BC5 exp 0447 (box side): the page-cache arms on the build with the three switches (source pages dropped after a
# read, the disk cache's read pages dropped, direct_io as an arm), each run behind the box's lock, the start gate
# and the stock-boot check, under a hard time limit (lesson R79), with the memory sampler beside it every second.
# One test cache at a time, removed at the end.
#   l447a  the first title, its local image, source drop forced ON    180 s   (does the default need the source's kind?)
#   l447b  the same, source drop forced OFF                            180 s
#   p447a  the second title from the NAS, a filled cache, the build's defaults (source and cache drops on)   600 s
#   p447a2 p447a again as the first run of a later boot (the fill and the same-boot control of p447b, p447c)
#   p447b  the same with both drops off (bake4's behaviour)                                                    600 s
#   p447c  the defaults plus direct_io for the served files                                                    600 s
#   p447d  a FIRST start (empty cache), the build's defaults: here the source is read most                     600 s
#   p447e  a first start with both drops off (bake4's behaviour)                                               600 s
#   s447a  the cache at its OLD rules (uncompressed blocks not kept, 8 GiB, full: the NAS is read hard, as at the
#          kill of 17:04), source drop ON                                                                      600 s
#   s447b  the same, source drop OFF
# The second title runs on the shared NORMAL build (X446_LEAN=0); the package's page cache is dropped before each
# of its runs, so every arm starts without source pages. p447a-c share one cache directory (a reflink copy of the
# shared cache, then what the runs add); p447d and p447e each start by removing every test cache.
# usage: q7_0447.sh [step ...]
set -u
E=$HOME/bc5-work/exp0447; R=$E/raw; B=$E/bin/bc5-mount.pc
ok() { ! pgrep '^kyty_emulator' > /dev/null && [ ! -s "$HOME/bc5-work/BOX-LOCK" ] && ! pgrep -x bc5-mount > /dev/null && bash "$E/gate0447.sh" > /dev/null && ! grep -q "blacklist=amdgpu" /proc/cmdline && [ -r /var/mnt/nas-bc5/game.pkg ]; }
waitok() { local i; for i in $(seq 240); do if ok; then sleep 5; ok && return 0; fi; sleep 10; done; return 1; }
clean() { rm -rf "$E"/cache "$E"/cache[0-9a-z]* "$E"/save3-* 2> /dev/null; }
[ -x "$B" ] || { echo "no page-cache build at $B"; exit 1; }
strings -a "$B" | grep -q "BC5_MOUNT_SOURCE_DROP" || { echo "$B has no source-drop word: not the page-cache build"; exit 1; }
cp -p "$B" "$E/bin/bc5-mount"
[ $# -gt 0 ] || set -- l447a l447b p447a p447b p447c p447d p447e
for t in "$@"; do
  case "$t" in l447*) rec=$R/$t-end.txt; secs=230 ;; *) rec=$R/$t-nas.txt; secs=680 ;; esac
  [ -e "$rec" ] && { echo "$t: done before"; continue; }
  for try in 1 2 3 4 5 6; do
    waitok || { echo "NOT STARTED ($t): $(date +%T) lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)] $(bash "$E/gate0447.sh")"; exit 0; }
    (MEMW_FILES="/var/mnt/nas-bc5/game.pkg $E/cache[a-z]*/*.data" setsid nohup timeout $((secs + 40)) bash "$E/memw0447.sh" "$secs" "$R/memw-$t.txt" 1 > /dev/null 2>&1 &)
    case "$t" in p447* | s447*) dd if=/var/mnt/nas-bc5/game.pkg iflag=nocache count=0 2> /dev/null ;; esac
    case "$t" in p447d | p447e) clean ;; p447a) rm -rf "$E/caches" ;; esac  # the stream pair's cache goes before the filled-cache runs
    case "$t" in
      l447a) P_BM=$B timeout 330 bash "$E/run0447.sh" "$t" cold BC5_MOUNT_SOURCE_DROP=1 2>&1 | cut -c1-220 ;;
      l447b) P_BM=$B timeout 330 bash "$E/run0447.sh" "$t" cold BC5_MOUNT_SOURCE_DROP=0 2>&1 | cut -c1-220 ;;
      p447a | p447a2) X446_LEAN=0 NASB_CACHE=cachep timeout 800 bash "$E/nasb0447.sh" "$t" 2>&1 | grep -v 'words added\|emulator up\|bc5-mount at 30' | cut -c1-220 ;;
      p447b) X446_LEAN=0 NASB_CACHE=cachep timeout 800 bash "$E/nasb0447.sh" "$t" BC5_MOUNT_SOURCE_DROP=0 BC5_MOUNT_DISK_CACHE_DROP=0 2>&1 | grep -v 'words added\|emulator up\|bc5-mount at 30' | cut -c1-220 ;;
      p447c) X446_LEAN=0 NASB_CACHE=cachep timeout 800 bash "$E/nasb0447.sh" "$t" BC5_MOUNT_DIRECT_IO=1 2>&1 | grep -v 'words added\|emulator up\|bc5-mount at 30' | cut -c1-220 ;;
      p447d) X446_LEAN=0 NASB_CACHE=cacheq NASB_EMPTY=1 timeout 800 bash "$E/nasb0447.sh" "$t" 2>&1 | grep -v 'words added\|emulator up\|bc5-mount at 30' | cut -c1-220 ;;
      p447e) X446_LEAN=0 NASB_CACHE=cacheq NASB_EMPTY=1 timeout 800 bash "$E/nasb0447.sh" "$t" BC5_MOUNT_SOURCE_DROP=0 BC5_MOUNT_DISK_CACHE_DROP=0 2>&1 | grep -v 'words added\|emulator up\|bc5-mount at 30' | cut -c1-220 ;;
      s447a) X446_LEAN=0 NASB_CACHE=caches timeout 800 bash "$E/nasb0447.sh" "$t" BC5_MOUNT_DISK_CACHE_STORED=0 BC5_MOUNT_DISK_CACHE_MIB=8192 BC5_MOUNT_SOURCE_DROP=1 2>&1 | grep -v 'words added\|emulator up\|bc5-mount at 30' | cut -c1-220 ;;
      s447b) X446_LEAN=0 NASB_CACHE=caches timeout 800 bash "$E/nasb0447.sh" "$t" BC5_MOUNT_DISK_CACHE_STORED=0 BC5_MOUNT_DISK_CACHE_MIB=8192 BC5_MOUNT_SOURCE_DROP=0 2>&1 | grep -v 'words added\|emulator up\|bc5-mount at 30' | cut -c1-220 ;;
      *) echo "unknown step $t"; exit 1 ;;
    esac
    [ -e "$rec" ] && break
    pkill -f "memw0447.sh [0-9]* $R/memw-$t.txt" 2> /dev/null
    sleep 20
  done
done
clean
echo "$(date +%T) queue end; /var/home $(df -BG --output=avail /var/home | tail -1 | tr -d ' ') free; lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)]; mine left: $(pgrep -a bash | grep -cE 'nasb[0]447|run[0]447|memw[0]447')"
