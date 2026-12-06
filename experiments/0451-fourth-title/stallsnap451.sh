#!/bin/bash
# exp 0451: when the running emulator has written no new "fps counter" line for Q s (after 40 s), snapshot every thread
# once (as snap451.sh: names, states, wchans, then a gdb batch attach for backtraces) and stop. OUT prefix.
OUT=$1; Q=${2:-15}; L=$HOME/bc5-work/play-last.log
until p=$(pgrep -o "^kyty_emulator"); do sleep 0.5; done; t0=$(date +%s); last=""; tc=$t0
while kill -0 "$p" 2>/dev/null; do
  sleep 1; now=$(date +%s); c=$(grep -a "fps counter: t " "$L" 2>/dev/null | tail -1 | cut -c1-24)
  [ "$c" != "$last" ] && { last=$c; tc=$now; }
  if [ $((now - t0)) -gt 40 ] && [ $((now - tc)) -ge "$Q" ]; then
    echo "stall at $((now - t0)) s, last line [$last] $((now - tc)) s ago" > "$OUT.when"
    { for t in /proc/$p/task/*; do echo "$(basename $t) $(cat $t/comm) $(awk "{print \$3, \$14, \$15}" $t/stat) $(cat $t/wchan)"; done; } > "$OUT.threads"
    timeout 90 gdb -p "$p" -batch -nx -ex "set pagination off" -ex "handle all nostop noprint pass" -ex "info threads" -ex "thread apply all bt 14" > "$OUT.gdb" 2>&1
    exit 0
  fi
done
