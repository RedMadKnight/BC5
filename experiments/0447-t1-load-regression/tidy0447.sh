#!/usr/bin/env bash
# BC5 exp 0447 (box side, CPU and a little reading only; run under lock0447.sh):
# 1. the counter check owed by section 17: does the sampler's per-file page count (fincore through a glob, as in the
#    page-cache runs) see the pages of a disk cache's data file at all? The sampler runs for 12 s on the glob of the
#    SHARED cache's data files (read only) while 256 MiB of the newest one are read buffered; then that file's pages
#    are given back (dd iflag=nocache), so nothing stays in memory.
# 2. R75: this evening's run records compressed with zstd (traces, play logs, load stats; the small records stay).
# usage: tidy0447.sh
set -u
E=$HOME/bc5-work/exp0447; R=$E/raw; C=$HOME/bc5-data/cache/bc5-mount
f=$(ls -t "$C"/*.data | head -1)
out=$R/counter-check.txt
dd if="$f" iflag=nocache count=0 2> /dev/null
(MEMW_FILES="/var/mnt/nas-bc5/game.pkg $C/*.data" bash "$E/memw0447.sh" 12 "$out" 1 &)
sleep 3
dd if="$f" of=/dev/null bs=1M count=256 2> /dev/null
sleep 10
echo "counter check on $(basename "$f") (256 MiB read at second 3; the last column is the cache files' pages in MiB):"
awk 'NR > 1 && NF >= 21 {print "  " $1, "file_cache", $4, "pkg", $20, "cache files", $21}' "$out"
dd if="$f" iflag=nocache count=0 2> /dev/null
echo "after giving them back: $(fincore -b -n -o RES "$f" | awk '{printf "%d MiB", $1 / 1048576}')"
b=$(du -sm "$R" | cut -f1)
find "$R" -maxdepth 1 -type f \( -name '[lps]447*' -o -name 'r447u*' -o -name 'y447[ij]*' \) \
  \( -name '*-trace.txt' -o -name '*-play-pkg.log' -o -name '*-play-pkg-lean.log' -o -name '*-play.log' -o -name '*-loadstat.txt' -o -name '*-io.txt' \) \
  -size +256k -print0 | xargs -0 -r -n 8 zstd -q -T4 --rm
echo "raw: $b MiB before, $(du -sm "$R" | cut -f1) MiB after; /var/home $(df -BG --output=avail /var/home | tail -1 | tr -d ' ') free; left uncompressed over 1 MiB: $(find "$R" -maxdepth 1 -type f -size +1M ! -name '*.zst' | wc -l)"
