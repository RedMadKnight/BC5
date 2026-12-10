#!/bin/bash
# exp 0454 mount454: one replay of the fourth title's read pattern through one bc5-mount binary, read-only on the
# package, with a private disk cache (never the shared one).
# usage: bench454.sh <label> <bin> <cache name> <seq|rand> <seed> <cold|warm> [WORD=VALUE ...]
# cold: the private cache directory is emptied first; warm: it is kept from the last run with the same name.
# Both: the mount is new (empty memory cache, no FUSE page cache), and the page cache of the private cache's data
# file and of the package on this client is dropped (POSIX_FADV_DONTNEED; the NAS's own cache is not ours).
set -u
W=$HOME/bc5-work/exp0454/mount454; PKG=/var/mnt/nas-bc5/the-title.pkg; L=$HOME/bc5-work/BOX-LOCK
label=$1 bin=$2 cname=$3 kind=$4 seed=$5 temp=$6; shift 6
C=$W/cache-$cname; M=$W/mnt-$label; LOG=$W/log-$label-$kind-$seed-$temp.txt
if pgrep "^kyty_emulator" > /dev/null || pgrep -x gamescope-wl > /dev/null; then echo "refused: an emulator or session runs"; exit 1; fi
if [ -s "$L" ] && ! grep -q "exp0454 mount454" "$L"; then echo "refused: lock $(cat "$L")"; exit 1; fi
free=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
if [ "$free" -lt 61 ]; then echo "refused: $free GB free (floor 60, this test may take 0.8)"; exit 1; fi
case "$C" in "$W"/cache-*) ;; *) echo "refused: cache path"; exit 1 ;; esac
[ "$temp" = cold ] && rm -rf "$C"
mkdir -p "$C" "$M"
fusermount3 -uz "$M" 2> /dev/null
env MALLOC_ARENA_MAX=2 BC5_MOUNT_STATS=2 BC5_MOUNT_DISK_CACHE="$C" BC5_MOUNT_DISK_CACHE_MIB=768 \
    BC5_MOUNT_DISK_CACHE_STORED=1 "$@" "$bin" mount "$PKG" "$M" > "$LOG" 2>&1 &
mp=$!
for _ in $(seq 1 120); do mountpoint -q "$M" && break; sleep 0.5; done
mountpoint -q "$M" || { echo "no mount: $(tail -2 "$LOG")"; kill "$mp" 2> /dev/null; exit 1; }
python3 -I -c "
import os, sys, glob
for p in glob.glob(sys.argv[1] + '/*.data') + [sys.argv[2]]:
    fd = os.open(p, os.O_RDONLY); os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED); os.close(fd)
" "$C" "$PKG"
sleep 2
out=$(python3 -I "$W/replay454.py" "$M" "$seed" "$kind")
sleep 5
fusermount3 -u "$M"; wait "$mp"
python3 -I - "$LOG" "$label" "$temp" "$out" << 'EOF'
import re, sys
log, label, temp, out = sys.argv[1:5]
last = None; ram = [0, 0, 0]; order = [0, 0]; coal = [0, 0]
for line in open(log, errors="replace"):
    m = re.search(r"served (\d+) MiB .* decoded (\d+) blocks (\d+) MiB .* from disk (\d+) blocks (\d+) MiB", line)
    if m:
        last = [int(x) for x in m.groups()]
    m = re.search(r"memory hit/wait/miss (\d+)/(\d+)/(\d+), in order/not (\d+)/(\d+), .* several blocks (\d+) \((\d+) blocks\)", line)
    if m:
        v = [int(x) for x in m.groups()]
        ram = [a + b for a, b in zip(ram, v[:3])]; order = [a + b for a, b in zip(order, v[3:5])]
        coal = [a + b for a, b in zip(coal, v[5:7])]
if last is None:
    print("%s %s: no stats line; %s" % (label, temp, out)); sys.exit()
served, dblocks, dmib, kblocks, kmib = last
print("%s %s | %s | served %d MiB, decoded %d MiB, from disk %d MiB = %.2f per served byte | memory hit/wait/miss %s, in order/not %s, coalesced reads %s"
      % (label, temp, out, served, dmib, kmib, kmib / max(served, 1),
         "/".join(map(str, ram)) if any(ram) else "-", "/".join(map(str, order)) if any(order) else "-",
         "%d (%d blocks)" % tuple(coal) if any(coal) else "-"))
EOF
