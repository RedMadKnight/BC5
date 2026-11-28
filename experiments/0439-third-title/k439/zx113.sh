#!/usr/bin/env bash
# BC5 exp 0439 (tag ex113, 11-27): the exit proof of priv113 lean. Runs of arm LU (slot439cs, the Performance memory, the
# kit's layout words, HOST_ONLY=1), each ended at ZX_AT s (default 60) either by the window's close button (wclose439.sh:
# KWin's closeWindow, the path of his click) or by SIGTERM (the kit's bound). Counted per run: the exit drain's line, the
# exit code, the GPU kernel lines after it (a GPU line stops the series, R55).
#   bash zx113.sh <stock|pin> <priv> <plan>   plan e.g. "c c t t" (c = close, t = SIGTERM); stock adds BC5_0439_PL_FORCE=1
#     so the drain's code (pl439, ex113) runs without pinning; ZX_NOFORCE=1 leaves it out (the shortcut's stock config).
# Run: systemd-run --user --unit=x439zx --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zx113.sh stock 113 "c c c t t t"
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
MODE=${1:?stock|pin}; PV=${2:?priv}; PLAN=${3:?plan}; AT=${ZX_AT:-60}
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
cp_=$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)
case $MODE in
    stock) [ "$cp_" = 1 ] && { echo "zx: stock mode on the pinned module: refused"; exit 1; } ;;
    pin) [ "$cp_" = 1 ] || { echo "zx: pin mode on a stock module: refused"; exit 1; } ;;
    *) echo "zx: mode stock or pin"; exit 1 ;;
esac
LB=../d2/priv$PV/lean/kyty_emulator
[ -f "$LB" ] || { echo "zx: no priv$PV lean build"; exit 1; }
[ "$(gk)" = 0 ] || { echo "zx: GPU kernel lines on this boot already: refused (R55)"; exit 1; }
LP=$(md5sum < "$LB" | cut -c1-8)
mkdir -p lean && { [ -f "lean/kyty_emulator.$LP" ] || { cp -p "$LB" "lean/kyty_emulator.$LP" && chmod a-w "lean/kyty_emulator.$LP"; }; } || { echo "zx: pin copy failed"; exit 1; }
LW="${ZX_LW-BC5_0443_PIN=1 BC5_0439_XQ_GFX=1 BC5_0439_XQ_ACB=1 BC5_0439_XQ_RING=1 BC5_0439_RR_RECORD=1 BC5_0439_LABEL_UC=0 BC5_0439_EOP_FLIP=1 BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_0439_VA_DEFER=3 BC5_0439_REL_MEM=0 BC5_0439_REPLAY_HOST_ONLY=1}" # ZX_LW: the words (ZX_LW="" for the bake candidate)
[ "$MODE" = stock ] && [ "${ZX_NOFORCE:-0}" != 1 ] && LW="$LW BC5_0439_PL_FORCE=1"
echo "zx: $(date +%T) $MODE, priv$PV lean $LP, end at $AT s, plan: $PLAN, words: $LW"
i=0; clean=0
for how in $PLAN; do
    i=$((i + 1)); a=LUx$how$i
    g0=$(gk)
    case $how in
        c) B=$((AT + 120)) ;;  # the bound is a safety net; the close ends the run
        t) B=$AT ;;            # the kit's bound: SIGTERM
        *) echo "zx: plan letter $how: c or t"; exit 1 ;;
    esac
    if [ "$how" = c ]; then
        ( t=0; until p=$(pgrep -o "^kyty_emulator"); do sleep 0.2; t=$((t + 1)); [ $t -gt 600 ] && exit 0; done
          sleep "$AT"; kill -0 "$p" 2> /dev/null && bash "$HOME/bc5-work/exp0439/k439/wclose439.sh" "$p" ) > "raw/zx-close-$a.txt" 2>&1 &
    fi
    CS_LSRC="$HOME/bc5-data/saves/fn439-mode-${ZX_MODE:-p}" CS_BOUND=$B CS_PRIV=$PV CS_CLEAN=0 CS_DEADLINE=$(( $(date +%s) + 900 )) CS_ARMS="$a" CS_LEAN_PIN=$LP CS_LWORDS="$LW" bash slot439cs.sh > "raw/slot439-zx$a.txt" 2>&1
    wait
    R=$(ls -td "$HOME"/bc5-work/exp0439/runs/mw439b-*-cs$a 2> /dev/null | head -1)
    [ -n "$R" ] && [ -f "$HOME/bc5-work/play-lean-last.log" ] && cp -p "$HOME/bc5-work/play-lean-last.log" "$R/play-lean.log"
    dr=$(grep -a "tag pl439): exit drain:" "$R/play-lean.log" 2> /dev/null | tail -1 | cut -c1-260)
    ex=$(grep -a "^== .* exit" "$R/play-lean.log" 2> /dev/null | tail -1)
    cl=$(tail -1 "raw/zx-close-$a.txt" 2> /dev/null)
    g1=$(gk)
    ok=no; [ "$g1" = "$g0" ] && [ -n "$ex" ] && ok=yes; [ "$ok" = yes ] && clean=$((clean + 1))
    echo "zx: $a ($how at ${AT}s) clean=$ok; ${ex:-no exit line}; ${dr:-no drain line}; ${cl:+close: $cl;} GPU lines $g0 -> $g1"
    grep -a "tag ex113\|tag dp113\|tag pl439e\|TextureCache" "$R/play-lean.log" 2> /dev/null | tail -3 | cut -c1-220
    [ "$g1" = "$g0" ] || { echo "zx: a GPU line: no further run (R55)"; break; }
    sleep 10
done
echo "zx: $clean of $i clean; GPU lines $(gk)"
