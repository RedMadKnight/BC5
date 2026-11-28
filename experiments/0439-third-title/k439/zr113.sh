#!/usr/bin/env bash
# BC5 exp 0439 (tag rt113, 11-27): the Ray Tracing mode on stock, priv113 normal (journal on, the fault record with the
# journal and the timed-out jobs' buffers), from the mode copy fn439-mode-r: arm U default and HOST_ONLY=1, 240 s each.
# A fault: sr439.py over the record and the capture. GPU line: stop (R55).
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
[ "$(gk)" = 0 ] || { echo "zr113: GPU lines on this boot: refused"; exit 1; }
f0=$(ls -1t "$HOME/bc5-data/captures/faults" | head -1)
for t in ${ZR_ARMS:-d h}; do
    w=""; case $t in h*) w="BC5_0439_REPLAY_HOST_ONLY=1" ;; esac
    LS_MODE=r LS_BOUND=240 LS_TL=1 LS_ADD="$w" SESS_ARMS=U:24 LS_PRIV=113 LS_STOCK=1 SESS_TAG=rt113$t bash zsess439.sh > raw/zsess-rt113$t.out 2>&1
    R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT113 | head -1)
    echo "zr113: normal U Ray Tracing [$w]: $(tail -2 raw/zsess-rt113$t.out | tr '\n' ' ') $(tail -1 "$R/play-last.log" | cut -c1-60)"
    grep -a "GPU FAULT\|TextureCache" "$R/play-last.log" | tail -2 | cut -c1-220
    echo "   soft-CP timeouts: $(grep -ac "TIMED OUT" "$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}')/gc/direct.log")"; grep -a "timed out" "$R/play-last.log" | grep -o "on 0x[0-9a-f]*" | sort | uniq -c | sort -rn | head -6 | tr "
" " "; echo
    C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}'); grep -a "^sc113" "$C/gc/direct.log" | tail -3 | cut -c1-400
    f1=$(ls -1t "$HOME/bc5-data/captures/faults" | head -1)
    if [ "$f1" != "$f0" ]; then
        echo "zr113: a fault record: $f1"; head -8 "$HOME/bc5-data/captures/faults/$f1/record.txt" | cut -c1-220
        python3 -I sr439.py --record "$HOME/bc5-data/captures/faults/$f1" "$HOME/bc5-data/captures/faults/$f1" "$C" 2>&1 | tail -30 | cut -c1-260
        f0=$f1
    fi
    [ "$(gk)" = 0 ] || { echo "zr113: a GPU line after $t: stop"; journalctl -k -b --no-pager | grep -aiE "page fault|UTCL2|GCVM|PERMISSION" | head -6 | cut -c30-220; exit 1; }
done
if [ -n "${ZR_LEAN:-}" ]; then
    ZLB_MODE=r ZLB_ADD="BC5_0439_REPLAY_HOST_ONLY=1" bash zlb439.sh stock 113 rth 1 > raw/zlb-rth113.out 2>&1
    echo "zr113: lean Ray Tracing [HOST_ONLY=1]:"; grep -a "^raw/mh\|game-main 40\|GPU FAULT" raw/zlb-rth113.out | cut -c1-240
    L=$(ls -td "$HOME"/bc5-work/exp0439/runs/*LUrth1* | head -1); grep -a "GPU FAULT\|TextureCache\|== .*exit" "$L/play-lean.log" | tail -2 | cut -c1-200
fi
echo "zr113: GPU lines $(gk)"
