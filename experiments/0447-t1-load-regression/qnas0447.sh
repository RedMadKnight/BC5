#!/usr/bin/env bash
# BC5 exp 0447 (box side): nasb0447.sh runs one after another ("<tag>[,WORD=VALUE...]"), each waiting for a free box
# on a stock boot with no GPU kernel line; a tag with a record is skipped, so it can be started again after a reboot.
set -u
E=$HOME/bc5-work/exp0447
ok() { ! pgrep '^kyty_emulator' > /dev/null && [ ! -s "$HOME/bc5-work/BOX-LOCK" ] && ! pgrep -x bc5-mount > /dev/null && bash "$E/gate0447.sh" > /dev/null && ! grep -q "blacklist=amdgpu" /proc/cmdline && [ -r /var/mnt/nas-bc5/game.pkg ]; }
for spec in "$@"; do
  IFS=, read -r -a p <<< "$spec"; t=${p[0]}
  [ -e "$E/raw/$t-nas.txt" ] && { echo "$t: done before"; continue; }
  w=0; for i in $(seq 150); do if ok; then sleep 6; ok && { w=1; break; }; fi; sleep 10; done
  [ "$w" = 1 ] || { echo "NOT STARTED ($t): $(date +%T) lock [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)] $(bash "$E/gate0447.sh") $(grep -o 'modprobe.blacklist=amdgpu' /proc/cmdline)"; exit 0; }
  bash "$E/nasb0447.sh" "$t" "${p[@]:1}"
done
echo "$(date +%T) series end"
