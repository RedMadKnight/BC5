#!/bin/bash
# exp 0453 (laptop): wait until the current e453-<form> chain prints one of the given patterns after its last start
# line, or ends. usage: bash watch453.sh <form> "<pattern>|<pattern>" [max minutes]
F=${1:-test}; PAT=${2:-STOP}; MAX=${3:-240}
for i in $(seq 1 $((MAX * 2))); do
    out=$(ssh bc250 "journalctl --user -u e453-$F --since '-6h' --no-pager -o cat | grep -a mcachain | awk '/ start: /{n=NR; delete l} {l[NR]=\$0} END{for(k=n;k<=NR;k++) if(k in l) print l[k]}'; systemctl --user is-active e453-$F")
    if echo "$out" | grep -qE "STOP|$PAT" || ! echo "$out" | tail -1 | grep -qx active; then break; fi
    sleep 30
done
echo "$out" | cut -c1-1200
