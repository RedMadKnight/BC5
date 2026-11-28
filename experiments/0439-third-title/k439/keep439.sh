#!/usr/bin/env bash
# BC5 exp 0439 (11-26 night): the retention rule by use (the maintainer, relayed by the top session: think about what is
# used, what can be deleted and what can be moved), applied to exp 0439's own data on the box and its NAS archive.
#   1. never read again and rebuildable: deleted
#      - private build trees except the build under test and the two before it (priv63, priv62, priv61), and d2/priv;
#      - pinned binaries except those three and the one his test shortcut runs (the third title's test launcher: 138e6779);
#      - cargo target trees (bc5-tools/debug, bc5-tools/release/{deps,build,incremental}), .map files;
#      - per-run save copies (save-*: their runs' records are written; the read-only snapshots stay in ~/bc5-data/saves);
#      - prev/tmp kit copies (k439/new.prev, k439/prev-new-2250, d2/tmp);
#      (on the box and in the NAS archive alike; a symlink left by arch439.sh goes with its target)
#   2. read rarely, text: *.log and *.txt over 1 MiB compressed in place with zstd -T2 (the .zst replaces the file), on
#      the box and in the NAS archive; never a file younger than 10 min (a run may be writing it).
# Nothing of the maintainer's: his saves, games, launchers, the shared builds. DRY=1 lists by kind and sizes only.
set -u
E=$HOME/bc5-work/exp0439
A=/var/mnt/nas-bc5/archive-20261125/exp0439
DRY=${DRY:-0}
pgrep -af kyty_emulator | grep -q "exp0439" && { echo "an emulator of exp 0439 runs: nothing done"; exit 1; } # another session's emulator writes none of these files; compression skips files younger than 10 min
KEEPBIN=" 5e2b27bb 1215ca81 f21bfa76 138e6779 "
declare -A kind_n kind_b
del() { # $1 kind, $2 path (a file, a directory or a symlink; its NAS target too)
    local p=$2 t="" b=0
    [ -L "$p" ] && t=$(readlink "$p")
    if [ -n "$t" ]; then b=$(du -sb "$t" 2> /dev/null | cut -f1); else b=$(du -sb "$p" 2> /dev/null | cut -f1); fi
    kind_n[$1]=$(( ${kind_n[$1]:-0} + 1 )); kind_b[$1]=$(( ${kind_b[$1]:-0} + ${b:-0} ))
    [ "$DRY" = 1 ] && return
    [ -n "$t" ] && rm -rf -- "$t"
    rm -rf -- "$p"
}
before=$(df --output=avail -B1M "$HOME" | tail -1); nb=$(df --output=used -B1M /var/mnt/nas-bc5 | tail -1)
# 1. rebuildable
for d in "$E"/d2/priv[0-9]* "$E"/d2/priv; do [ -e "$d" ] || [ -L "$d" ] || continue; case "$(basename "$d")" in priv61 | priv62 | priv63) ;; *) del builds "$d" ;; esac; done
for f in "$E"/k439/normal/kyty_emulator.* "$E"/k439/lean/kyty_emulator.*; do
    h=$(basename "$f" | cut -d. -f2); case "$KEEPBIN" in *" $h "*) [ -L "$f" ] || continue ;; esac
    case "$KEEPBIN" in *" $h "*) continue ;; esac
    del binaries "$f"
done
for d in "$E"/bc5-tools/debug "$E"/bc5-tools/release/deps "$E"/bc5-tools/release/build "$E"/bc5-tools/release/incremental; do [ -e "$d" ] && del cargo "$d"; done
for d in "$E"/save-*; do [ -e "$d" ] && del savecopies "$d"; done
for d in "$E"/k439/new.prev "$E"/k439/prev-new-2250 "$E"/d2/tmp; do [ -e "$d" ] && del kitcopies "$d"; done
while IFS= read -r -d '' f; do del mapfiles "$f"; done < <(find "$E" "$A" -xdev \( -name "*.map" -o -name "*.map.gz" \) -type f -print0 2> /dev/null)
for k in "${!kind_n[@]}"; do echo "delete $k: ${kind_n[$k]} items, $(( ${kind_b[$k]} / 1048576 )) MiB"; done
# 2. compress text
zn=0; zb=0
while IFS= read -r -d '' f; do
    s=$(stat -c %s "$f"); zn=$((zn + 1)); zb=$((zb + s))
    [ "$DRY" = 1 ] && continue
    zstd -q -T2 -10 --rm "$f" || echo "zstd failed: $f"
done < <(find "$E" "$A" -xdev -type f \( -name "*.log" -o -name "*.txt" \) -size +1M -mmin +10 -print0 2> /dev/null)
echo "compress: $zn files, $((zb / 1048576)) MiB before"
after=$(df --output=avail -B1M "$HOME" | tail -1); na=$(df --output=used -B1M /var/mnt/nas-bc5 | tail -1)
echo "box free ${before} -> ${after} MiB; NAS used ${nb} -> ${na} MiB"
