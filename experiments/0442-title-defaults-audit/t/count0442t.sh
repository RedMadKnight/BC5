#!/usr/bin/env bash
# BC5 exp 0442t: the counts of one run0442t.sh run, read-only, into $R/<tag>-counts.txt (and stdout).
#   count0442t.sh <tag>
# Item 1: the start-up print (exp 0419's row line, exp 0442's gone-word lines), BC5's re-created modules ([bc5-reimpl]
# choice, key check, imports, started lines), the pack word in the emulator's environment, any module line naming a
# .sprx/.prx file (a read of a module file), the save copy's sum. Item 5 (exp 0439's list, normal builds' journal):
# mapping removals mid-play (maps +a -b lines with b > 0, per minute), d432's line, k1r's lines; w428's acb rings and
# queue->ring placement and moves; ho430's F4/F2/F10/F16/F18; the host's waits (ring order kept, cpu-wait GIVEN
# UP/TIMEOUT/CYCLE, [bc5-q] deferred).
set -u
export LC_ALL=C
R=$HOME/bc5-work/exp0442/t/raw; TAG=${1:?tag}; PL=$R/$TAG-play.log; O=$R/$TAG-counts.txt
J=$(sed -n 's/^journal \([^ ]*\) .*/\1/p' "$R/$TAG-journal.txt" 2> /dev/null)
[ -f "${J:-/nonexistent}" ] || J=""
both() { cat "$PL" ${J:+"$J"} 2> /dev/null; }
c() { both | grep -ac -- "$1"; }
{
  echo "== $TAG: $(cut -c1-200 "$R/$TAG-summary.txt" 2> /dev/null)"
  echo "-- start-up print"
  grep -a 'exp 0419: title' "$PL" | head -3 | cut -c1-200
  grep -a 'exp 0442: .*the word is gone' "$PL" | head -5 | cut -c1-200
  echo "-- modules"
  grep -a '\[bc5-reimpl\]' "$PL" | grep -a -E 'libSceAgc|libSceAgcDriver|libScePsml|AgcDriver|Psml|Agc' | grep -a -E "re-creation|own copy|opted out|FORCED|key check|imports resolved|exports registered|started|not available" | cut -c1-220 | sort | uniq -c | head -24
  echo "module-file lines naming libSceAgc/AgcDriver/Psml .sprx/.prx: $(grep -a -iE '(libSceAgc|libSceAgcDriver|libScePsml)\.(s?prx)' "$PL" | grep -av '\[bc5-reimpl\] .*re-creation' | wc -l)"
  grep -a -iE '(libSceAgc|libSceAgcDriver|libScePsml)\.(s?prx)' "$PL" | head -4 | cut -c1-220
  echo "pack word at the emulator: $(grep -a '^pack word' "$R/$TAG-start.txt" 2> /dev/null | tail -1)"
  echo "-- item 5 (exp 0439): mapping removals"
  if [ -n "$J" ]; then
    echo "journal $J"
    grep -a ' views; +[0-9]* BOs (.*); maps +[0-9]* -[0-9]* (' "$J" | sed -n 's/.*maps +\([0-9]*\) -\([0-9]*\) (\([0-9]*\)).*/\1 \2 \3/p' |
      awk -v d="$(sed -n 's/.*(after \([0-9]*\) s;.*/\1/p' "$R/$TAG-end.txt")" '{n++; if ($2 > 0) {r++; rb += $2}; a += $1} END {printf "view syncs %d, with removals %d (%d removed, %d added), per minute of the run %.1f (run %s s)\n", n, r, rb, a, (d > 0 ? r * 60 / d : 0), d}'
    grep -a 'tag d432): ' "$J" "$PL" 2> /dev/null | tail -1 | cut -c1-400
    echo "k1r lines $(grep -ac 'k1r written chunks' "$J")"; grep -a 'k1r written chunks' "$J" | tail -1 | cut -c1-300
  else echo "no journal (lean build): item 5 counts need the normal build"; fi
  echo "-- queue-to-ring placement (w428)"
  grep -a 'tag w428): acb rings' "$PL" | head -1 | cut -c1-200
  grep -a 'tag w428c' "$PL" | head -1 | cut -c1-600
  grep -a 'tag w428c' "$PL" | tail -1 | cut -c1-600
  echo "-- ho430"
  [ -n "$J" ] && grep -a '^ho430 (exp 0430): t ' "$J" | sed -n '1p;$p' | cut -c1-700
  [ -n "$J" ] && grep -a '^ho430 (exp 0430): t ' "$J" | sed -n 's/^ho430 (exp 0430): t \([0-9.]*\) s: F4 fences \([0-9]*\),.*/\1 \2/p' |
    awk 'NR == 1 {t0 = $1; f0 = $2} {t = $1; f = $2} END {if (t > t0) printf "F4 per minute %.1f (%d fences between t %.0f and %.0f s)\n", (f - f0) * 60 / (t - t0), f - f0, t0, t}'
  echo "-- the host's waits"
  echo "ring order kept for the GPU: lines $(c 'keeps its wait at'), last: $(both | grep -a 'keeps its wait at' | tail -1 | sed 's/.*(\([0-9]*\) so far).*/\1 so far/')"
  echo "cpu-wait GIVEN UP $(c 'cpu-wait .*GIVEN UP'), TIMEOUT $(both | grep -ac 'cpu-wait .*TIMEOUT'), CYCLE $(both | grep -ac 'cpu-wait .*CYCLE'); hold tail GIVEN UP $(c 'hold tail: .*GIVEN UP')"
  echo "[bc5-q] deferred $(c '\[bc5-q\] queue .*: deferred')"
  echo "-- job slots regrown (exp 0432 s432; each regrow is a GPU unmap)"
  GB=$(sed -n 's/^log bytes at G \([0-9]*\)$/\1/p' "$R/$TAG-start.txt" 2> /dev/null | tail -1)
  ALL=$(grep -a 'tag s432): slot grow' "$PL" | tail -1 | sed -n 's/.*; \([0-9]*\) resizes,.*/\1/p')
  AFTER=0; [ -n "$GB" ] && AFTER=$(tail -c +"$((GB + 1))" "$PL" | grep -a 'tag s432): slot grow' | tail -1 | sed -n 's/.*; \([0-9]*\) resizes,.*/\1/p')
  ATG=0; [ -n "$GB" ] && ATG=$(head -c "$GB" "$PL" | grep -a 'tag s432): slot grow' | tail -1 | sed -n 's/.*; \([0-9]*\) resizes,.*/\1/p')
  SLOW=0; [ -n "$GB" ] && SLOW=$(tail -c +"$((GB + 1))" "$PL" | grep -ac 'tag s432): slot [0-9]* resize')
  PLAYS=$(sed -n 's/^arm .* play \([0-9]*\) s,.*/\1/p' "$R/$TAG-start.txt" | head -1)
  MID=$(( ${AFTER:-0} > ${ATG:-0} ? ${AFTER:-0} - ${ATG:-0} : 0 ))
  echo "resizes in all ${ALL:-0} (the cumulative line, printed at 1, 2 and every 64th), by G ${ATG:-0}, after G at least $MID (the last cumulative line after G minus the last before; granularity 64), resizes over 20 ms after G $SLOW; per minute of play $(awk -v m="$MID" -v p="${PLAYS:-0}" 'BEGIN {printf "%.2f", (p > 0 ? m * 60 / p : 0)}')"
  grep -a 'tag s432): slot prealloc' "$PL" | head -1 | cut -c1-220
  [ "$MID" -gt 0 ] || [ "$SLOW" -gt 0 ] && echo "$TAG $MID $SLOW" >> "$R/resize-seen.txt"
  echo "-- frame-time tail from G"
  MHF=$(ls -t "$R/$TAG-mh"/*.csv 2> /dev/null | grep -v summary | head -1)
  G=$(sed -n 's/.*G = \([0-9]*\) s.*/\1/p' "$R/$TAG-start.txt" | head -1)
  if [ -n "$MHF" ]; then
    awk -F, -v g="${G:-0}" 'f == 0 && /^fps,/ {for (i = 1; i <= NF; i++) {if ($i == "frametime") ft = i; if ($i == "elapsed") el = i}; f = 1; next}
      f == 1 && ft > 0 && el > 0 && $el / 1e9 >= g {print $ft}' "$MHF" | sort -n |
      awk '{v[++n] = $1; s += $1; if ($1 > 50) b++} END {if (n) printf "MangoHud: %d frames, mean %.2f ms (%.2f flips/s), p50 %.2f, p95 %.2f, p99 %.2f ms, over 50 ms %d\n", n, s / n, 1000 * n / s, v[int(n * 0.5) + 1], v[int(n * 0.95) + 1], v[int(n * 0.99) + 1], b}'
  elif [ -s "$R/$TAG-frames.txt" ]; then
    awk '{print $2}' "$R/$TAG-frames.txt" | sort -n |
      awk '{v[++n] = $1; s += $1; if ($1 > 50) b++} END {if (n) printf "journal (whole run, menus included): %d flips, p50 %.2f, p95 %.2f, p99 %.2f ms, over 50 ms %d\n", n, v[int(n * 0.5) + 1], v[int(n * 0.95) + 1], v[int(n * 0.99) + 1], b}'
  else echo "no frame times"; fi
  echo "-- screenshots: $(ls "$HOME/bc5-data/priv/second-title-screens/$TAG" 2> /dev/null | grep -c png) (private, ~/bc5-data/priv/second-title-screens/$TAG)"
  echo "-- saves: $(grep -a " $TAG " "$R/saves.txt" | tail -2 | cut -c1-160 | tr '\n' ' ')"
} > "$O" 2>&1
cat "$O"
