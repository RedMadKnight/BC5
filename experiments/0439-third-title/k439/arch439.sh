#!/usr/bin/env bash
# BC5 exp 0439 (11-25 night, the maintainer's order relayed by the top session: "Pousuwaj dane z dysku"): move exp 0439's
# closed material from ~/bc5-work/exp0439 to the NAS archive, one item at a time: rsync -a, then a checksum compare
# (rsync -rc --dry-run must list nothing) and equal file counts, then the item is removed and a symlink left in its place
# (old scripts' paths keep working, reads go to the NAS). An item that does not verify stays on the box and is reported.
# Kept on the box: today's runs (*-1125-*), d2/priv62 and priv63 and the kit (d2/new, be, tmp), the pinned binaries that a
# launcher names (KEEP), tonight's binaries, k439's scripts and raw logs. Nothing of the maintainer's is touched.
#   bash arch439.sh [DRY=1]
set -u
E=$HOME/bc5-work/exp0439
A=/var/mnt/nas-bc5/archive-20261125/exp0439
DRY=${DRY:-0}
mountpoint -q /var/mnt/nas-bc5 || { echo "the NAS is not mounted: nothing moved"; exit 1; }
KEEP=" 138e6779 1fc39786 25338f8a 28ae20cf 3939f323 551618d3 5f582a73 7277b404 757bd9e9 c0ec7b38 c82fe3b0 ce23a3eb e8087036 be03a285 c72b2966 f21bfa76 1215ca81 5e2b27bb b15430ff d0e445ce 5e6c7d6e d59f501b "
items=()
for d in "$E"/runs/*; do
    [ -L "$d" ] && continue
    b=$(basename "$d")
    case "$b" in
    *-1125-*) # today's: moved only before ARCH_TODAY_BEFORE (hour, unset: none), the closed sections of the day
        hh=$(echo "$b" | sed -E 's/.*-1125-([0-9]{2}).*/\1/')
        [ -n "${ARCH_TODAY_BEFORE:-}" ] && [ "$hh" -lt "$ARCH_TODAY_BEFORE" ] 2> /dev/null && items+=("$d") ;;
    *) items+=("$d") ;;
    esac
done
for d in "$E"/d2/priv[0-9]*; do [ -L "$d" ] && continue; case "$(basename "$d")" in priv62 | priv63) ;; *) items+=("$d") ;; esac; done
for f in "$E"/k439/normal/kyty_emulator.* "$E"/k439/lean/kyty_emulator.*; do
    [ -L "$f" ] && continue
    h=${f##*.}; case "$KEEP" in *" $h "*) continue ;; esac
    items+=("$f")
done
before=$(df --output=avail -B1M "$HOME" | tail -1)
echo "$(date +%T) items ${#items[@]}; free before ${before} MiB; DRY=$DRY"
moved=0; failed=0; bytes=0
for it in "${items[@]}"; do
    rel=${it#"$E"/}
    dst=$A/$rel
    sz=$(du -sb "$it" | cut -f1)
    if [ "$DRY" = 1 ]; then echo "would move $rel ($((sz / 1048576)) MiB)"; bytes=$((bytes + sz)); continue; fi
    mkdir -p "$(dirname "$dst")" || { echo "FAIL mkdir $rel"; failed=$((failed + 1)); continue; }
    if [ -d "$it" ]; then
        rsync -a "$it"/ "$dst"/ || { echo "FAIL rsync $rel"; failed=$((failed + 1)); continue; }
        diffs=$(rsync -rcn --out-format="%n" "$it"/ "$dst"/ | grep -vc '/$')
        n1=$(find "$it" -type f | wc -l); n2=$(find "$dst" -type f | wc -l)
    else
        rsync -a "$it" "$dst" || { echo "FAIL rsync $rel"; failed=$((failed + 1)); continue; }
        diffs=$(rsync -cn --out-format="%n" "$it" "$dst" | grep -c .)
        n1=1; n2=$([ -f "$dst" ] && echo 1 || echo 0)
    fi
    if [ "$diffs" != 0 ] || [ "$n1" != "$n2" ]; then echo "FAIL verify $rel: diffs $diffs, files $n1 vs $n2 (left on the box)"; failed=$((failed + 1)); continue; fi
    rm -rf -- "$it" && ln -s "$dst" "$it" || { echo "FAIL remove/link $rel"; failed=$((failed + 1)); continue; }
    moved=$((moved + 1)); bytes=$((bytes + sz))
    echo "$(date +%T) moved $rel ($((sz / 1048576)) MiB, $n1 files, checksums equal)"
done
after=$(df --output=avail -B1M "$HOME" | tail -1)
echo "$(date +%T) done: moved $moved, failed $failed, $((bytes / 1048576)) MiB; free ${before} -> ${after} MiB"
