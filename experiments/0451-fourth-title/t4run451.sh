#!/bin/bash
# t4run451.sh (exp 0451, u29c): t4run.sh of exp 0448 plus an fsync of the run's logs every 3 s, so a box-down keeps them
# (u29b: the emulator's log survived, the launcher's play.out did not). t4run.sh: the fourth title straight from its package on the shared build; T4LEAN=1 lean; T4SECS run length.
G='page fault|ring .* timeout|reset (failed|succeeded)|GPU reset'
O=$HOME/bc5-data/priv/t4/$(date +%H%M%S); mkdir -p "$O"; chmod 700 "$HOME/bc5-data/priv/t4" "$O"
# exp 0451: a missing build ends the run at once (rc 2) and the screenshot helper gives up after 120 s with no emulator
[ -z "${BC5_EMU:-}" ] || [ -x "$BC5_EMU" ] || { echo "== t4: no emulator build at $BC5_EMU"; exit 2; }
S=${T4SECS:-300}; g0=$(journalctl -k -b --no-pager | grep -cE "$G")
( p=""; n=0; until p=$(pgrep -o "^kyty_emulator"); do sleep 0.5; n=$((n+1)); [ $n -lt 240 ] || exit 0; done; t0=$(date +%s)
  for s in 30 60 120 200 280; do while [ $(( $(date +%s) - t0 )) -lt $s ]; do kill -0 "$p" 2>/dev/null || exit 0; sleep 0.5; done
    wl=$(ls -1 "/run/user/$(id -u)/" | grep -m1 -E "^wayland-[0-9]+$")
    env XDG_RUNTIME_DIR="/run/user/$(id -u)" WAYLAND_DISPLAY="${wl:-wayland-0}" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u)/bus" timeout 10 spectacle -b -n -f -o "$O/t$s.png" >/dev/null 2>&1; done ) &
t=$(date +%s)
( while :; do sleep 3; sync "$O/play.out" "$HOME/bc5-work/play-last.log" "$HOME/bc5-work/play-mount.log" 2>/dev/null; d=$(ls -td "$HOME"/bc5-data/captures/play-* 2>/dev/null | head -1); [ -f "$d/gc/direct.log" ] && sync "$d/gc/direct.log"; pgrep -x kyty_emulator >/dev/null || [ $(( $(date +%s) - t )) -lt 60 ] || break; done ) &
env BC5_MOUNT_DISK_CACHE_FLOOR_MIB=61440 BC5_PKG=/var/mnt/nas-bc5/the-title.pkg BC5_LEAN=${T4LEAN:-0} BC5_LOGS=1 timeout -s TERM "$S" bash "$HOME/bc5-work/play-title.sh" > "$O/play.out" 2>&1; rc=$?
d=$(( $(date +%s) - t )); sleep 3; pkill -TERM -x kyty_emulator 2>/dev/null
g1=$(journalctl -k -b --no-pager | grep -cE "$G")
echo "== t4 lean=${T4LEAN:-0}: ended after $d s (limit $S), rc $rc; GPU lines $g0 -> $g1; out $O"
wait; ls "$O"; tail -5 "$O/play.out" | cut -c1-200
