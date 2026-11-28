#!/usr/bin/env bash
# BC5 exp 0439, bake 0439t checks, part 2: the first title's two window-close exits (KWin's closeWindow at 90 s, the path
# of a click on the window's close button), then ck0439t2.sh third (the third title's three modes, its normal runs, exits).
set -u
K=$HOME/bc5-work/exp0439/k439; C=$HOME/bc5-work/exp0439/d2/priv439t; cd "$K" || exit 1
for i in 1 2; do
    ( t=0; until p=$(pgrep -o "^kyty_emulator"); do sleep 0.5; t=$((t + 1)); [ $t -gt 240 ] && exit 0; done; sleep 90; bash wclose439.sh "$p" ) > "raw/ck-first-close$i.txt" 2>&1 &
    ZA_PL_SRC=$C/lean/kyty_emulator bash za114.sh 439t PL > "raw/ck-first-close$i.out" 2>&1
    wait
    echo "close $i: $(grep -a "^== " "raw/ck-first-close$i.out" | cut -c1-200); $(tail -1 "raw/ck-first-close$i.txt")"
done
bash "$HOME/bc5-work/exp0439/bake/ck0439t2.sh" third
