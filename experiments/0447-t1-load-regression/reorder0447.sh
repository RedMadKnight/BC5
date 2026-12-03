#!/usr/bin/env bash
# BC5 exp 0447 (box side): change the running queue's order without editing a running script: wait for the record of
# the run named first, end the queue (found by its own name among the bash processes, never by pkill -f) in the gap
# before its next run, and start the queue again with the steps given after it. Bounded: gives up after 15 minutes.
# usage: reorder0447.sh <tag to wait for> <step> [step ...]
set -u
E=$HOME/bc5-work/exp0447; R=$E/raw; t=$1; shift
for _ in $(seq 900); do
  if [ -e "$R/$t-end.txt" ] || [ -e "$R/$t-nas.txt" ]; then
    q=$(pgrep -a bash | awk '/[q]7_0447.sh/ {print $1}' | head -1)
    [ -n "$q" ] && kill "$q"
    for _ in $(seq 60); do pgrep '^kyty_emulator' > /dev/null || [ -s "$HOME/bc5-work/BOX-LOCK" ] || break; sleep 1; done
    echo "$(date +%T) reorder: queue ${q:-none} ended after $t; next: $*" >> "$R/q7.log"
    cd "$E" && exec bash q7_0447.sh "$@" >> "$R/q7.log" 2>&1
  fi
  sleep 1
done
echo "$(date +%T) reorder: $t never ended; nothing changed" >> "$R/q7.log"
