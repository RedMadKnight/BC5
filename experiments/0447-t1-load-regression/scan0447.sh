#!/usr/bin/env bash
# BC5 exp 0447 (box side, read only): one line per kept play capture (~/bc5-data/captures/play-<date>/gc/direct.log,
# written by the normal build when PLAY_CAPTURE=1) with the times of the start that the journal's "frame profile"
# lines give: t of flip 1, 1000, 2000, 4000, flips by t 60 and t 120, and every gap between flips over 1.5 s
# (t:length) up to t 150. Each file is read only up to t 150 s. Idle I/O class, nice 19.
# ONLY=<n>: only captures whose first view count is n (the first title starts with 27 views, read 2026-11-25).
# usage: [ONLY=27] scan0447.sh <per-day limit> <day> [<day> ...]      (day = 20261112)
set -u
export LC_ALL=C
LIM=$1; shift
cd "$HOME/bc5-data/captures" || exit 1
for day in "$@"; do
  n=0
  for d in play-"$day"-*; do
    f=$d/gc/direct.log
    [ -f "$f" ] || continue
    sz=$(stat -c %s "$f")
    [ "$sz" -ge 2500000 ] || continue
    if [ -n "${ONLY:-}" ]; then head -c 20000 "$f" | grep -q "^direct: ${ONLY} views" || continue; fi
    n=$((n + 1)); [ "$n" -le "$LIM" ] || break
    ionice -c3 nice -n 19 awk -v d="$d" -v sz="$sz" -v only="${ONLY:-}" '
      /^direct: [0-9]+ views/ && v == "" { v = $2 "v"; if (only != "" && $2 != only) { skip = 1; exit } }
      /^frame profile: t / {
        t = $4 + 0; g = $6 + 0; c++
        if (c == 1) t1 = t
        if (c == 1000) t1000 = t
        if (c == 2000) t2000 = t
        if (c == 4000) t4000 = t
        if (t <= 60) c60 = c
        if (t <= 120) c120 = c
        if (g > 1500 && c > 1) gaps = gaps sprintf(" %.0f:%.1f", t, g / 1000)
        if (t > 150) exit
      }
      END { if (skip) exit; printf "%s %dMB %s | first %.1f f1000 %.1f f2000 %.1f f4000 %.1f | by60 %d by120 %d | end t %.0f | gaps%s\n", d, sz / 1e6, v, t1, t1000, t2000, t4000, c60, c120, t, gaps }
    ' "$f"
  done
done
