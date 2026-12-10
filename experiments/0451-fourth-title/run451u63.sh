#!/bin/bash
# exp 0451 (u63): one run of a private build under exp 0451's own BOX-LOCK claim (series451.sh empties the lock; this
# one keeps it). usage: run451u63.sh RUN BUILD SECS WORDSFILE [extra words...]; LEAN=1 for the lean binary.
# The quick dump's extra register list is u63's form (XLIST=u87: gpu-hang-quick-extra.u87) for the run and restored after it. The kernel log is streamed.
set -u
U=$1; B=$2; S=$3; WF=$4; shift 4
X=$HOME/bc5-work/exp0451; E=$X/d/$B; V=$([ "${LEAN:-0}" = 1 ] && echo lean || echo normal)
G="page fault|ring .* timeout|reset (failed|succeeded)|GPU reset"
LOCK=$HOME/bc5-work/BOX-LOCK
[ "$(cat "$LOCK")" = "$(cat "$X/lock.line" 2> /dev/null)" ] || { echo "$U: BOX-LOCK is not mine: $(cat "$LOCK")"; exit 1; }
g=$(journalctl -k -b --no-pager | grep -cE "$G"); [ "$g" = 0 ] || { echo "$U: GPU line on this boot, stop"; exit 1; }
pgrep -x kyty_emulator > /dev/null && { echo "$U: an emulator runs, stop"; exit 1; }
[ -x "$E/$V/kyty_emulator" ] || { echo "$U: no $E/$V/kyty_emulator"; exit 1; }
W="$(cat "$WF") $*"
fusermount3 -uz $HOME/bc5-data/mnt/pkg-play 2> /dev/null
XL=$HOME/bc5-work/gpu-hang-quick-extra.txt
# u88: a list left over by a run the box dropped is put back first; the trap puts it back on any exit
[ -f "$X/gpu-hang-quick-extra.restore" ] && cp "$X/gpu-hang-quick-extra.restore" "$XL" && rm -f "$X/gpu-hang-quick-extra.restore"
cp -p "$X/gpu-hang-quick-extra.before-u63" "$X/gpu-hang-quick-extra.restore" && cp "$X/gpu-hang-quick-extra.${XLIST:-u63}" "$XL" || { echo "$U: extra list"; exit 1; }
trap '[ -f "$X/gpu-hang-quick-extra.restore" ] && cp "$X/gpu-hang-quick-extra.restore" "$XL" && rm -f "$X/gpu-hang-quick-extra.restore"' EXIT
K=$X/$U.kern.txt
journalctl -k -f --no-pager -o short-precise > "$K" 2>&1 &
KP=$!
envs=""; for w in $W; do envs="$envs --setenv=$w"; done
echo "$U $B $V [$(echo $W | wc -w) words] start $(date +%T)"
systemd-run --user --unit=t4-0451-$U --setenv=T4SECS=$S --setenv=T4LEAN=${LEAN:-0} $envs --setenv=BC5_EMU=$E/$V/kyty_emulator bash $HOME/bc5-work/exp0451/t4run451.sh > /dev/null 2>&1
sleep 5; while systemctl --user is-active -q t4-0451-$U; do sleep 3; done
fusermount3 -uz $HOME/bc5-data/mnt/pkg-play 2> /dev/null
cp "$X/gpu-hang-quick-extra.restore" "$XL" && rm -f "$X/gpu-hang-quick-extra.restore"
sleep 2; kill $KP 2> /dev/null
L=$HOME/bc5-work/play-$([ "${LEAN:-0}" = 1 ] && echo lean-)last.log; r=$(grep -o "exit [0-9]*" $L | tail -1)
zstd -q -19 -f $L -o $X/$U.log.zst
echo "$U $B $V: end $(date +%T), $r, flips $(grep -o "flip calls [0-9]*" $L | tail -1); kernel lines in $K: $(grep -cE "$G" "$K")"
