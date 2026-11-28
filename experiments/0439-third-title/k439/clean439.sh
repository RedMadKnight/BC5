#!/usr/bin/env bash
# BC5 exp 0439 (tag cl439x, 11-27 evening, the top session's cleanup order): exp 0439's own ground only. Never saves, his
# data, the shared builds or the shared cache. Prints df before and after and one line per item.
set -u
E=$HOME/bc5-work/exp0439; K=$E/k439
df0=$(df -BM --output=avail /var/home | tail -1)
echo "df before: $(df -h /var/home | tail -1)"
# 1. private build trees: all but priv113 and priv114 (priv115's base is the kit, not a tree)
n=0; for d in "$E"/d2/priv[0-9]*; do b=$(basename "$d"); case $b in priv113 | priv114) continue ;; esac; [ -L "$d" ] && continue; s=$(du -sm "$d" | cut -f1); rm -rf -- "$d" && n=$((n + s)); done
echo "1. d2: private build trees removed except priv113, priv114: $n MiB"
s=$(du -cm "$K"/cs-build*.txt "$E"/d2/*-build*.txt 2> /dev/null | tail -1 | cut -f1); zstd -q --rm -19 "$K"/cs-build*.txt "$E"/d2/*-build*.txt 2> /dev/null; echo "   build logs zstd: $s MiB before"
# 2. the reflink cache copy the second-title runs filled
s=$(du -sm "$E/zs114/cache" | cut -f1); rm -rf -- "$E/zs114/cache"; echo "2. zs114/cache removed: $s MiB (filled by today's runs; the shared ~/bc5-data/cache/bc5-mount untouched)"
# 3. runs, today's captures and timelines: logs and journals zstd; the look runs' shots removed
b=$(du -sm "$E/runs" "$E/zs114/runs" | awk '{s+=$1} END{print s}')
find "$E/runs" "$E/zs114/runs" -type f \( -name '*.log' -o -name '*.txt' -o -name '*.csv' \) -size +256k -print0 | xargs -0 -r nice zstd -q --rm -19
a=$(du -sm "$E/runs" "$E/zs114/runs" | awk '{s+=$1} END{print s}'); echo "3. runs logs zstd: $b -> $a MiB"
b=$(du -sm "$HOME"/bc5-data/captures/play-2026112* "$HOME/bc5-data/captures/dt439" 2> /dev/null | awk '{s+=$1} END{print s}')
find "$HOME"/bc5-data/captures/play-2026112* "$HOME/bc5-data/captures/dt439" -type f \( -name '*.log' -o -name '*.txt' \) -size +256k -print0 2> /dev/null | xargs -0 -r nice zstd -q --rm -19
a=$(du -sm "$HOME"/bc5-data/captures/play-2026112* "$HOME/bc5-data/captures/dt439" 2> /dev/null | awk '{s+=$1} END{print s}'); echo "   captures play-202611* and dt439 zstd: $b -> $a MiB"
s=$(du -sm "$HOME"/bc5-data/priv/shots-439/zs-look1-1847 "$HOME"/bc5-data/priv/shots-439/zs-look1-1854 2> /dev/null | awk '{s+=$1} END{print s}'); rm -rf -- "$HOME"/bc5-data/priv/shots-439/zs-look1-1847 "$HOME"/bc5-data/priv/shots-439/zs-look1-1854; echo "   the two look runs' shots removed: $s MiB"
# 4. k439/raw
b=$(du -sm "$K/raw" | cut -f1); find "$K/raw" -type f -size +64k ! -name '*.zst' -print0 | xargs -0 -r nice zstd -q --rm -19; a=$(du -sm "$K/raw" | cut -f1); echo "4. k439/raw zstd: $b -> $a MiB"
echo "listed, not removed: k439/normal $(du -sm "$K/normal" | cut -f1) MiB ($(ls "$K/normal" | wc -l) pinned normal binaries, 179-181 MB each, rebuildable from the kits); k439/lean $(du -sm "$K/lean" | cut -f1) MiB (kept: 1fcd9d27 and 6197215e among them); faults $(du -sm "$HOME/bc5-data/captures/faults" | cut -f1) MiB (the README's records)"
echo "df after: $(df -h /var/home | tail -1) (gained $(( $(df -BM --output=avail /var/home | tail -1 | tr -d M) - ${df0%M} )) MiB)"
