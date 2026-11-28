#!/usr/bin/env bash
# BC5 exp 0439 (tag om439): one ride's figures from its capture's direct.log (fo439 / fl439 lines, frame profile, soft-cp
# waits): flips, decompresses that changed nothing, flip-label bound endings, "TIMED OUT" waits (count and per minute),
# frame time from 60 s (median, p99, p99.9, max, over 100 ms).
#   om439sum.sh <capture dir> ...
for c in "$@"; do
    L=$c/gc/direct.log
    fo=$(grep -a "fo439: t" "$L" | tail -1 | head -c 2000)
    fl=$(grep -a "fl439: t" "$L" | tail -1)
    dur=$(grep -a "^frame profile: t " "$L" | tail -1 | awk '{print $4+0}')
    to=$(grep -ac "TIMED OUT" "$L")
    # the soft-cp journal stops after BC5_0439_SOFT_LINES (2000) lines: the rate is read over 60-600 s, before the cap
    to6=$(grep -a "TIMED OUT" "$L" | awk '{t=$4+0; if (t>=60 && t<600) n++} END {print n+0}')
    ft=$(grep -a "^frame profile: t " "$L" | awk '{t=$4+0; v=$6+0; if (t>=60) print v}' | sort -n | awk '$1>100 {c++} {a[NR]=$1} END {printf "frames %d median %.1f p99 %.1f p99.9 %.1f max %.1f over100 %d", NR, a[int(NR*0.5)], a[int(NR*0.99)], a[int(NR*0.999)], a[NR], c}')
    echo "$(basename "$c"): $(echo "$fo" | grep -o 'flips [0-9]*' | head -1), no-effect $(echo "$fo" | grep -o 'decompresses that left the keys compressed [0-9]*' | grep -o '[0-9]*$'), flip-label bound endings $(echo "$fl" | grep -o 'bound [0-9]*' | grep -o '[0-9]*$'), TIMED OUT lines $to (60-600 s: $to6, $(awk -v n="$to6" 'BEGIN {printf "%.1f", n / 9}')/min; whole run $(awk -v n="$to" -v d="$dur" 'BEGIN {printf "%.1f", (d > 0) ? n / d * 60 : 0}')/min over ${dur} s, capped at 2000 lines), $ft"
done
