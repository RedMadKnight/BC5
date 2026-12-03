#!/usr/bin/env bash
# BC5 exp 0442t: the a/b alternation of the night of 11-23/24 (the top session's order): the f1l probe on the shared lean
# (1e47486a) and on the 21 Nov lean (05fd749d) in turn, one chain0442t.sh per run, until a GPU line (chain exit 2: stop,
# the top session reboots), a failed run, ALT_N runs, or a run that could not end by ALT_END. Started as a user unit:
#   systemd-run --user --unit=t442a$(date +%H%M) --working-directory=$HOME/bc5-work/exp0442/tkit env T_PKG=<pkg> K_RUN=<md5-8> \
#     [ALT_N=12] [ALT_END=03:40] [ALT_FIRST=a] bash alt0442t.sh
set -u
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd); N=$HOME/bc5-work/exp0442/t
B05=$HOME/bc5-work/exp0442/swap/kyty_emulator.lean.before-0442
END=$(date -d "${ALT_END:-03:40}" +%s); [ "$END" -lt "$(date +%s)" ] && END=$((END + 86400))
[ "$(md5sum < "$B05" | cut -c1-8)" = 05fd749d ] || { echo "$B05 is not 05fd749d"; exit 1; }
w=${ALT_FIRST:-a}; i=0
while [ "$i" -lt "${ALT_N:-12}" ]; do
  [ $(($(date +%s) + 520)) -le "$END" ] || { echo "$(date +%T) alt: no time for another run"; break; }
  i=$((i + 1))
  if [ "$w" = a ]; then echo "$(date +%T) alt run $i: a (1e47486a)"; env T_ARMS=f1l T_END="${ALT_END:-03:40}" bash "$HERE/chain0442t.sh"; rc=$?; w=b
  else echo "$(date +%T) alt run $i: b (05fd749d)"; env T_ARMS=f1l T_END="${ALT_END:-03:40}" T_LEANBIN="$B05" bash "$HERE/chain0442t.sh"; rc=$?; w=a; fi
  [ "$rc" = 2 ] && { echo "$(date +%T) alt: STOP GPU after run $i"; exit 2; }
  [ "$rc" = 0 ] || { echo "$(date +%T) alt: chain exit $rc after run $i: stopped"; exit 1; }
  sleep 10
done
echo "$(date +%T) alt done after $i runs"
