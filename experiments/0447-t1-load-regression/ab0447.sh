#!/usr/bin/env bash
# BC5 exp 0447 (box side): the first title runs one after another, each "<tag>[,WORD=VALUE...]", each started only when the
# box is free and this boot has no GPU kernel line at that moment (gate0447.sh). A tag with an end file is skipped,
# so the series can be started again after a reboot. The image's page cache is dropped before each run (cold).
# usage: ab0447.sh <tag>[,WORD=VALUE[,WORD=VALUE]] ...
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0447
free() { ! pgrep '^kyty_emulator' > /dev/null && [ ! -s "$HOME/bc5-work/BOX-LOCK" ] && ! pgrep -x bc5-mount > /dev/null && bash "$E/gate0447.sh" > /dev/null; }
waitfree() { local i; for i in $(seq 150); do if free; then sleep 6; free && return 0; fi; sleep 10; done; return 1; }
for spec in "$@"; do
  IFS=, read -r -a p <<< "$spec"
  t=${p[0]}
  [ -e "$E/raw/$t-end.txt" ] && { echo "$t: done before"; continue; }
  [ -e "$E/wd/$t" ] && { echo "$t: its working directory exists without an end file (a run cut short): skipped, use a new tag"; continue; }
  waitfree || { echo "NOT STARTED ($t): $(date +%T) lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)] $(bash "$E/gate0447.sh")"; exit 0; }
  echo "$(date +%T) $spec: boot $(cut -c1-8 /proc/sys/kernel/random/boot_id) up $(cut -d' ' -f1 /proc/uptime)"
  bash "$E/run0447.sh" "$t" cold "${p[@]:1}" | cut -c1-220
done
echo "$(date +%T) series end; lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)]"
