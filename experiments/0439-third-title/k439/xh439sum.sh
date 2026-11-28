#!/usr/bin/env bash
# BC5 exp 0439 (tag xh439): one ride's figures for the xh439 / control table. Args: <slot log> (raw/slot439*.txt).
# From the slot log: the arm, how it ended (bound or guard) and its length; from the capture's journal (gc/direct.log):
# flips, flips/s, frame times from 60 s (median, p99, p99.9, longest, over 100 ms), the "TIMED OUT" soft-cp waits (count,
# labels), the last xh439 line; from the frame dir: the vt439 samples written during the ride (rainbow trigger counts),
# and those of 100 or more (noise frames).
L=$1
[ -f "$L" ] || { [ -f "$L.zst" ] && { TL=$(mktemp); zstdcat "$L.zst" > "$TL"; L=$TL; }; }
arm=$(grep -a "^== .* arm " "$L" | tail -1 | awk '{print $4}')
endl=$(grep -a "mw439: end:" "$L" | tail -1)
run=$(grep -a "mw439: mw439b" "$L" | tail -1)
tag=$(echo "$run" | grep -o "mw439b-[0-9-]*-cs[A-Za-z0-9]*" | head -1) # the line names the tag three times (run, shots, sampler)
t0=$(echo "$tag" | cut -d- -f3)
md=$(echo "$tag" | cut -d- -f2) # 11-26: the run's own month-day from its tag, not today's date
C=$(ls -d ~/bc5-data/captures/play-$(date +%Y)$md-$t0 2>/dev/null)
J=$C/gc/direct.log
# 11-26: a journal compressed by the retention rule is read through zstdcat into a temporary copy
if [ ! -f "$J" ]; then for z in "$J.zst" "$J.ends.zst"; do [ -f "$z" ] && { T=$(mktemp); zstdcat "$z" > "$T"; J=$T; trap 'rm -f "$T"' EXIT; break; }; done; fi
ran=$(echo "$run" | grep -o "ran [0-9]* s")
why=$(echo "$endl" | grep -o "bound [0-9]* s\|TEST GUARD at [0-9]* s\|ended by itself at [0-9]* s")
flips=$(grep -a "fo439: t" "$J" | tail -1 | grep -o "flips [0-9]*" | head -1 | awk '{print $2}')
dur=$(grep -a "^frame profile: t " "$J" | tail -1 | awk '{print $4+0}')
ft=$(grep -a "^frame profile: t " "$J" | awk '{t=$4+0; v=$6+0; if (t>=60) print v}' | sort -n | awk '$1>100 {c++} {a[NR]=$1} END {if (NR) printf "median %.1f p99 %.1f p99.9 %.1f max %.1f over100 %d", a[int(NR*0.5)], a[int(NR*0.99)], a[int(NR*0.999)], a[NR], c}')
# the journal keeps at most 2,000 "TIMED OUT" lines: the count is the frame profile's "<n> timed out" summed (every flip), and to 450 s
to=$(grep -a "^frame profile: t " "$J" | grep -o "[0-9]* timed out" | awk '{s += $1} END {print s + 0}')
to450=$(grep -a "^frame profile: t " "$J" | awk '$4 + 0 <= 450' | grep -o "[0-9]* timed out" | awk '{s += $1} END {print s + 0}')
tol=$(grep -a "TIMED OUT" "$J" | grep -o "on 0x[0-9a-f]*" | sort | uniq -c | sort -rn | head -4 | awk '{printf "%s:%s ", $3, $1}')
xh=$(grep -a "^xh439: t " "$J" | tail -1 | cut -c1-900)
start=$(stat -c %Y "$C" 2>/dev/null); stop=$((start + ${dur%.*} + 60))
vt=$(for f in ~/bc5-data/priv/frames/vt439-*.raw; do m=$(stat -c %Y "$f"); [ "$m" -ge "$start" ] && [ "$m" -le "$stop" ] && basename "$f" | cut -d- -f3; done | sort -n | tr '\n' ' ')
noise=$(echo "$vt" | tr ' ' '\n' | awk '$1>=100' | wc -l)
echo "$arm | $why ($ran) | flips $flips ($(awk -v f="$flips" -v d="$dur" 'BEGIN {if (d > 0) printf "%.1f", f / d}')/s) | from 60 s: $ft | TIMED OUT $to (to 450 s: $to450; lines kept: [$tol]) | trigger samples: ${vt:-none} | noise frames $noise"
[ -n "$xh" ] && echo "   $xh"
