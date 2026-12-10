#!/bin/bash
# exp 0451: runs in series. usage: series451.sh BUILD SECS "ENV words" run1 run2 ...
B=$1; S=$2; W=$3; shift 3
G="page fault|ring .* timeout|reset (failed|succeeded)|GPU reset"
E=$HOME/bc5-work/exp0451/d/$B
for u in "$@"; do
  g=$(journalctl -k -b --no-pager | grep -cE "$G"); [ "$g" = 0 ] || { echo "$u: GPU line on this boot, stop"; exit 1; }
  pgrep -x kyty_emulator >/dev/null && { echo "$u: an emulator runs, stop"; exit 1; }
  : > $HOME/bc5-work/BOX-LOCK; fusermount3 -uz $HOME/bc5-data/mnt/pkg-play 2>/dev/null
  set -- ; envs=""; for w in $W; do envs="$envs --setenv=$w"; done
  systemd-run --user --unit=t4-0451-$u --setenv=T4SECS=$S --setenv=T4LEAN=${LEAN:-0} ${T4SHOTS:+--setenv=T4SHOTS="$T4SHOTS"} $envs --setenv=BC5_EMU=$E/${V:-normal}/kyty_emulator bash ${T4RUN:-$HOME/bc5-work/exp0448/t4run.sh} >/dev/null 2>&1
  sleep 5; while systemctl --user is-active -q t4-0451-$u; do sleep 3; done
  fusermount3 -uz $HOME/bc5-data/mnt/pkg-play 2>/dev/null # 12-05: the unit's end kills bc5-mount with no unmount (r4 left a dead mount)
  L=$HOME/bc5-work/play-$([ "${LEAN:-0}" = 1 ] && echo lean-)last.log; r=$(grep -o "exit [0-9]*" $L | tail -1) # 12-07: a lean run writes play-lean-last.log (u57bL, u57bR read the normal one)
  zstd -q -19 -f $L -o $HOME/bc5-work/exp0451/$u.log.zst
  echo "$u $B [$W]: $r, flips $(grep -o "flip calls [0-9]*" $L | tail -1), label $(grep watch $L | tail -1 | grep -o "= 0x[0-9a-f]*")"
done
