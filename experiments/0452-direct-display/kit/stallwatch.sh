#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0452: the stall watcher (after the second title's C2 of 2026-12-07 stopped presenting at 120 s with no GPU
# line). Watches way 1's frame log in DIR (the arm's KYTY_BC5_WL_FRAME_LOG directory); when it has more than 10 rows and
# stops growing for 20 s while an emulator runs, it writes, once, DIR/stall-<time>.txt: every emulator thread's id,
# name, state, wait channel and current system call (all from /proc, read-only, no ptrace), then the same again 10 s
# later (a thread that moved is not the stall). Ends when the emulator is gone, or after MAX s (default 1900).
#   bash stallwatch.sh DIR [MAX]
set -u
D=$1; MAX=${2:-1900}; last=0; same=0; fired=0; t0=$(date +%s)
snap() {
    local P=$1 t
    echo "== $(date +%T) pid $P"
    for t in /proc/"$P"/task/*; do
        echo "$(basename "$t") $(cat "$t/comm" 2> /dev/null) $(awk '{print $3}' "$t/stat" 2> /dev/null)" \
            "wchan=$(cat "$t/wchan" 2> /dev/null)" "syscall=$(cut -d' ' -f1 "$t/syscall" 2> /dev/null)"
    done
}
while [ $(($(date +%s) - t0)) -lt "$MAX" ]; do
    P=$(pgrep "^kyty_emulator" | head -1)
    [ -z "$P" ] && [ "$last" -gt 0 ] && break # the run ended
    F=$(ls -t "$D"/*.csv 2> /dev/null | head -1)
    n=0; [ -n "$F" ] && n=$(wc -l < "$F")
    if [ "$n" = "$last" ] && [ "$n" -gt 10 ]; then same=$((same + 2)); else same=0; last=$n; fi
    if [ "$same" -ge 20 ] && [ "$fired" = 0 ] && [ -n "$P" ]; then
        O=$D/stall-$(date +%H%M%S).txt
        { echo "frame log rows $n, unchanged for $same s"; snap "$P"; sleep 10; snap "$P"; } > "$O" 2>&1
        fired=1
    fi
    sleep 2
done
