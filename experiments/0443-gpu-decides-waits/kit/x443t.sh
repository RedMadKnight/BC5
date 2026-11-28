#!/usr/bin/env bash
# BC5 exp 0443 section 33.37, the box slot x443t, as the user, CPU only, inside lockrun443.sh:
#   bash kit/lockrun443.sh x443t "pt443/cut443 k10 k11v8, zstd" bash kit/x443t.sh OUTDIR
# 1. pt443 and cut443 over k10-20261127/trace and k11v8-20261127/trace (frozen copies);
# 2. the two traces compressed in place (zstd -3, --rm) only after both readings succeeded.
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0443
O=${1:?OUTDIR}
mkdir -p "$O" || exit 1
if [ "${X443T_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit" && cp "$E/kit/x443t.sh" "$E/kit/pt443.py" "$E/kit/cut443.py" "$O/kit/" || exit 1
    chmod -R a-w "$O/kit"
    md5sum "$O"/kit/* > "$O/kit.md5"
    X443T_FROZEN=1 exec bash "$O/kit/x443t.sh" "$O"
fi
set -o noclobber
K=$O/kit
ok=1
echo "== 1. pt443, cut443 $(date +%T)"
for d in k10-20261127 k11v8-20261127; do
    f=$(ls "$E/$d/trace/"trace-000.txt* 2>/dev/null | head -1)
    [ -n "$f" ] || { echo "MISSING $d"; ok=0; continue; }
    echo "=== $f $(stat -c %s "$f")"
    nice -n 10 python3 "$K/pt443.py" "$f" > "$O/pt443-$d.txt" 2>&1 || { echo "pt443 rc $? on $d"; ok=0; }
    nice -n 10 python3 "$K/cut443.py" "$f" > "$O/cut443-$d.txt" 2>&1 || { echo "cut443 rc $? on $d"; ok=0; }
    grep -v "^     (" "$O/pt443-$d.txt" | cut -c1-220
    cut -c1-220 "$O/cut443-$d.txt"
done
echo "== 2. zstd $(date +%T)"
if [ "$ok" = 1 ]; then
    for d in k10-20261127 k11v8-20261127; do
        f=$E/$d/trace/trace-000.txt
        [ -f "$f" ] && nice -n 10 zstd -q -3 -T4 --rm "$f" && echo "ok $f.zst $(stat -c %s "$f.zst")"
    done
else
    echo "zstd skipped: a reading failed"
fi
echo "== done $(date +%T)"
