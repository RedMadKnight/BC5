#!/usr/bin/env bash
# BC5 exp 0439 (tag lb439, 11-27, the top session's lean measurement): N runs of arm LU (slot439cs: QT's title start from
# the Performance memory, the film, no keys) on a pinned LEAN copy, 180 s each, MangoHud's frame log; the layout's words
# are the same on stock and on the pinned module (on stock p443 scrubs the GPU-side waits and pinning is off).
# Usage: bash zlb439.sh <stock|pin> <priv> <tag> [n]   e.g. bash zlb439.sh stock 100 sb 3
# Refuses: the wrong module for the mode, a missing lean build, a GPU kernel line on this boot (R55). Waits for an idle
# box; each run takes BOX-LOCK itself (mw439.sh, which refuses a lock held by anyone, this series included). A GPU line in a run stops the series.
# Report per run: MangoHud frames, average fps and 1 % low over 40-170 s (MangoHud's clock), the csv path, exit, GPU lines.
# Run: systemd-run --user --unit=x439lb-<tag> --collect -p RuntimeMaxSec=3600 --working-directory=$HOME/bc5-work/exp0439/k439 bash zlb439.sh stock 100 sb 3
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
MODE=${1:?stock|pin}; PV=${2:?priv}; TAG=${3:?tag}; N=${4:-3}
L=$HOME/bc5-work/BOX-LOCK
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
cp_=$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)
case $MODE in
    stock) [ "$cp_" = 1 ] && { echo "zlb: stock mode on the pinned module: refused"; exit 1; } ;;
    pin) [ "$cp_" = 1 ] || { echo "zlb: pin mode on a stock module: refused"; exit 1; } ;;
    *) echo "zlb: mode stock or pin"; exit 1 ;;
esac
LB=${ZLB_LB:-../d2/priv$PV/lean/kyty_emulator} # ZLB_LB: another lean binary (the bake check: the shared lean)
[ -f "$LB" ] || { echo "zlb: no priv$PV lean build"; exit 1; }
[ "$(gk)" = 0 ] || { echo "zlb: GPU kernel lines on this boot already: refused (R55)"; exit 1; }
LP=$(md5sum < "$LB" | cut -c1-8)
mkdir -p lean && { [ -f "lean/kyty_emulator.$LP" ] || { cp -p "$LB" "lean/kyty_emulator.$LP" && chmod a-w "lean/kyty_emulator.$LP"; }; } || { echo "zlb: pin copy failed"; exit 1; }
busy() { [ -s "$L" ] || pgrep -x kyty_emulator > /dev/null || [ "$(pgrep -c '^clang|^cc1plus|^cc1$|^ninja|^cargo|^rustc|^make$')" != 0 ]; }
for _ in $(seq 1 1800); do busy || break; sleep 2; done
busy && { echo "zlb: box never idle"; exit 1; }
LW="${ZLB_LW-BC5_0443_PIN=1 BC5_0439_XQ_GFX=1 BC5_0439_XQ_ACB=1 BC5_0439_XQ_RING=1 BC5_0439_RR_RECORD=1 BC5_0439_LABEL_UC=0 BC5_0439_EOP_FLIP=1 BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_0439_VA_DEFER=3} ${ZLB_ADD:-}" # ZLB_LW: the layout words (ZLB_LW="" for the bake candidate) # ZLB_ADD: extra words (the stock proof: BC5_0439_PL_FORCE=1)
echo "zlb: $(date +%T) graphics save fn439-mode-${ZLB_MODE:-p}, mode $MODE, compute_pin ${cp_:-absent}, priv$PV lean $LP, GPU lines 0, words: $LW"
ARMS=""
for i in $(seq 1 "$N"); do # one slot per run, so each run's lean log (play-lean-last.log, overwritten by the next) is kept in its run dir
    a=LU$TAG$i; ARMS="$ARMS $a"
    ( # 11-27 (tag lb439g): game-main's user and system time once a second, from /proc (raw/gm-<arm>.txt: t_since_start user% sys%)
        t=0; until p=$(pgrep -o "^kyty_emulator"); do sleep 0.2; t=$((t + 1)); [ $t -gt 600 ] && exit 0; done
        hz=$(getconf CLK_TCK); s0=$(date +%s.%N); pu=; ps=
        while kill -0 "$p" 2> /dev/null; do
            g=$(grep -l "^game-main$" /proc/$p/task/*/comm 2> /dev/null | head -1); g=${g%/comm}
            if [ -n "$g" ] && read -r -a f < "$g/stat"; then
                u=${f[13]}; y=${f[14]}
                [ -n "$pu" ] && echo "$(awk -v a="$(date +%s.%N)" -v b="$s0" "BEGIN{printf \"%.1f\", a - b}") $(( (u - pu) * 100 / hz )) $(( (y - ps) * 100 / hz ))"
                pu=$u; ps=$y
            fi
            sleep 1
        done > "raw/gm-$a.txt"
    ) &
    CS_LSRC="$HOME/bc5-data/saves/fn439-mode-${ZLB_MODE:-p}" CS_BOUND=180 CS_PRIV=$PV CS_CLEAN=0 CS_DEADLINE=$(( $(date +%s) + 600 )) CS_ARMS="$a" CS_LEAN_PIN=$LP CS_LWORDS="$LW" bash slot439cs.sh > "raw/slot439-lb$a.txt" 2>&1
    wait
    echo "zlb: $a slot rc $?; $(grep -a "done; GPU" "raw/slot439-lb$a.txt" | tail -1 | sed 's/; binary.*//')"
    R=$(ls -td "$HOME"/bc5-work/exp0439/runs/mw439b-*-cs$a 2> /dev/null | head -1)
    [ -n "$R" ] && [ -f "$HOME/bc5-work/play-lean-last.log" ] && cp -p "$HOME/bc5-work/play-lean-last.log" "$R/play-lean.log"
    grep -aq "GPU kernel line in arm" "raw/slot439-lb$a.txt" && { echo "zlb: a GPU line in $a: no further run"; break; }
done
for a in $ARMS; do
    R=$(ls -td "$HOME"/bc5-work/exp0439/runs/mw439b-*-cs$a 2> /dev/null | head -1)
    F=$(ls -t raw/mh-$a/*.csv 2> /dev/null | grep -v summary | head -1)
    echo "== $a: run $R; unit: $(grep -aE "Consumed|Failed|status=" "$R/unit.txt" 2> /dev/null | tail -1 | sed "s/.*service: //" | cut -c1-120)"
    if [ -n "$F" ]; then echo "   csv $HOME/bc5-work/exp0439/k439/$F"; python3 -I mhstat439.py --from 40 --to 170 "$F"; else echo "   no MangoHud csv"; fi
    [ -s "raw/gm-$a.txt" ] && awk '$1>=40 && $1<=170 {u+=$2; y+=$3; n++} END {if (n) print "   game-main 40-170 s (/proc, by wall clock from the emulator): user " sprintf("%.1f", u/n) " %, system " sprintf("%.1f", y/n) " %, " n " samples"}' "raw/gm-$a.txt"
    grep -a "tag pl439\|p443)\|va439r2)" "$R/play-lean.log" 2> /dev/null | tail -4 | cut -c1-220
done
echo "zlb: GPU lines $(gk)"
