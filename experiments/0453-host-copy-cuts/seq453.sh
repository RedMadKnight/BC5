#!/bin/bash
# exp 0453: the chain's steps one at a time with an idle gap between runs (the top, 2026-12-08: at least 60 s; the
# t2-off1 start-up hang came 10 s after the previous run ended). Each step is its own e453-test invocation; the chain
# itself refuses to start on a boot with a GPU line, so the first unclean step ends the sequence.
# usage (box): ZA_IMAGE=<first title image> systemd-run --user --unit=e453-seq --collect bash seq453.sh <gap s> <step>...
set -u
GAP=${1:?gap seconds}; shift
H=$HOME/bc5-work/exp0453
for s in "$@"; do
    echo "seq453: $(date '+%F %T') step $s"
    bash "$H/start453.sh" test "$s" 1 || { echo "seq453: start refused at $s"; exit 1; }
    sleep 5
    while systemctl --user is-active --quiet e453-test; do sleep 10; done
    if journalctl --user -u e453-test --since "-30min" --no-pager -o cat | grep -a "mcachain" | tail -3 | grep -q "STOP"; then
        echo "seq453: $(date '+%F %T') STOP at $s"; exit 1
    fi
    echo "seq453: $(date '+%F %T') idle $GAP s"
    sleep "$GAP"
done
echo "seq453: $(date '+%F %T') done"
