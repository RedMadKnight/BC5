#!/usr/bin/env bash
# BC5 exp 0439 (tag gf439, the second form "arming"): the first-write rule as one box-side unit: prepgf439.sh (GF_D=d2gf2)
# -> the build into d2/privgf2 (beside x439gf's d2/privgf, which may still run) (boxgf439.sh,
# the shared state pinned by BASE_PINS) -> the checks on stock, every run with its own black box (bb439.sh) and its memory
# columns (free memory mean / min / seconds under 500 MiB, GTT max):
#   1. the first title (the route, 200 s): S P P S lean (S shared 17cfa2a2, P privgf2), then one privgf2 normal (its journal:
#      the armed views, the detector's cost). THE check: its GTT, free memory and flips equal the shared build's (no promotion)
#   2. the third title from the plain path (no extra words; the game's own fakelib found by the emulator), Performance first:
#      FIVE starts in a row (P lean, 180 s each: the race between a wide-span-only chunk and the detection is at the start),
#      one privgf2 normal; then Quality and Ray Tracing, P P lean each
#   3. the second title (slot 4, RT on as its save copy has it, 480 s): a warming S, then S P P S lean
# Promotions: the stderr line of every lean run ("[bc5] exp 0439 (tag gf439)") and the journal of every normal run
# (views and MiB promoted and when, wide spans, the detector's cost). A GPU kernel line ends the unit (R55).
#   BASE_PINS="<the live shared state, as the shared function of box439b3.sh prints it>" bash gfchain439.sh
# Run: systemd-run --user --unit=x439gf --collect -p RuntimeMaxSec=21600 --working-directory=$HOME/bc5-work/exp0439/k439 \
#        --setenv=BASE_PINS="..." bash -c "bash $HOME/bc5-work/exp0439/gf439/gf2chain439.sh > $HOME/bc5-work/exp0439/k439/raw/gf2chain.out 2>&1"
set -u
X=$HOME/bc5-work/exp0439; K=$X/k439; F=$X/gf439; D=$X/d2gf2; P=$X/d2/privgf2; L=$HOME/bc5-work/BOX-LOCK
: "${BASE_PINS:?the live shared state as the shared function of box439b3.sh prints it}"  # no apostrophe in this word (LESSONS R84)
cd "$K" || exit 1
trap 'grep -q "^exp0439 " "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
say() { echo "gf2chain: $(date '+%F %T') $*"; }
r55() { [ "$(gk)" = 0 ] || { say "a GPU line: stop (R55)"; exit 1; }; }
mem() { awk 'NR>1 {n++; s+=$2; if (min == "" || $2 < min) min = $2; if ($2 < 512000) lo++; if ($8 > g) g = $8} END {printf "free mean %d / min %d MiB, %d s under 500 MiB, GTT max %d MiB", (n ? s/n : 0) / 1024, min / 1024, lo, g}' "$1"; }
bbrun() { # <tag> <command...>: one run with its own black box; prints the memory columns
    local t=$1; shift
    mkdir -p "raw/gf2-bb-$t"
    BB_PARENT=$$ setsid bash "$K/bb439.sh" "raw/gf2-bb-$t" > /dev/null 2>&1 & local b=$!
    "$@" > "raw/gf2-$t.out" 2>&1
    kill "$b" 2> /dev/null; sleep 1
    echo "   $t: $(grep -a 'flips/s' "raw/gf2-$t.out" | sed 's/.*flips/flips/' | cut -c1-110); $(mem "raw/gf2-bb-$t/blackbox.txt")"
    grep -a "^== " "raw/gf2-$t.out" | cut -c1-150 | sed 's/^/      /'
    grep -ah "tag gf439" "raw/gf2-$t.out" $(ls -td "$X"/runs/za-* "$X"/zs114/runs/zs-* 2> /dev/null | head -1)/play*.log 2> /dev/null | sort -u | cut -c1-200 | sed 's/^/      /'
}
journal_gf() { # the newest capture: the rule's journal lines
    local c f; c=$(ls -td "$HOME"/bc5-data/captures/play-* | head -1); f=$(ls "$c"/gc/direct.log* 2> /dev/null | head -1)
    [ -n "$f" ] || { echo "      no journal in $c"; return; }
    echo "      journal $c:"; zstdcat -f "$f" | grep -a "^gf439" | grep -av "a wide span 0x" | tail -8 | cut -c1-220 | sed 's/^/        /'
    echo "        wide-span lines $(zstdcat -f "$f" | grep -ac 'gf439: t .* a wide span'); views imported whole $(zstdcat -f "$f" | grep -ac 'imported whole (')"
}
declare -F gk say r55 mem bbrun journal_gf > /dev/null || { echo "gf2chain439.sh: its own functions are not defined (LESSONS R84): refused"; exit 1; }
say "start; boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8); compute_pin $(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null || echo absent)"
r55
GF_D=$D bash "$F/prepgf439.sh" > raw/gf2chain-prep.out 2>&1 || { say "prep failed"; tail -4 raw/gf2chain-prep.out; exit 1; }
NEW_PINS=$(sed -n 's/^NEW_PINS="\(.*\)"$/\1/p' raw/gf2chain-prep.out); BE_PINS=$(sed -n 's/^BE_PINS="\(.*\)"$/\1/p' raw/gf2chain-prep.out)
say "prep: $(grep -a ' -> ' raw/gf2chain-prep.out | tr '\n' ';')"
( cd "$D" && BASE_PINS="$BASE_PINS" NEW_PINS="$NEW_PINS" BE_PINS="$BE_PINS" UNITS_BE="src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp" B2_HOST=1 \
    EXTRA_KY=src/graphics/presentation/settingsOverlay.cpp EXTRA_GAINED="BC5_0439_PIECE_WAITS BC5_0439_FIRST_WRITE BC5_0439_GF_WIDE BC5_0439_K1R_FORCED" E_DIR=$P \
    bash "$D/boxgf439.sh" ) > raw/gf2chain-build.out 2>&1 || { say "build failed"; grep -a "error\|STOP" raw/gf2chain-build.out | head -12; exit 1; }
grep -aq 'shared after: .*unchanged' raw/gf2chain-build.out || { say "the shared state changed during the build: stop"; exit 1; }
cp raw/gf2chain-build.out cs-buildgf2.txt
say "build: $(grep -a 'words \|switch words\|^private' raw/gf2chain-build.out | tr '\n' ';' | cut -c1-500)"
PL=$P/lean/kyty_emulator; PN=$P/normal/kyty_emulator; i=0; j=0; k=0
say "1. the first title (route, 200 s; S shared lean, P privgf2 lean)"
for a in SL PL PL SL; do bbrun "first-$a$((++i))" env ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" bash za114.sh gf2 "$a"; r55; done
bbrun first-PN env ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" bash za114.sh gf2 PN; journal_gf; r55
GD=$(cat "$X/t3-game-dir.txt")
T3() { ZA_PLAIN=1 ZA_NOKEYS=1 ZA_SECS=180 ZA_GAME_DIR="$GD" ZA_SAVE_SRC="$HOME/bc5-data/saves/fn439-mode-$1/$(basename "$GD")" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" bash za114.sh gf2 "$2"; }
say "2. the third title from the plain path: Performance, five starts in a row, then one normal"
for s5 in 1 2 3 4 5; do bbrun "third-p-PL$s5" T3 p PL; r55; done
bbrun third-p-PN T3 p PN; journal_gf; r55
say "   Quality and Ray Tracing, two starts each"
for m in q r; do for a in PL PL; do bbrun "third-$m-$a$((++k))" T3 "$m" "$a"; r55; done; done
say "3. the second title (slot 4, RT on, 480 s)"
ZS="ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260"
for a in SL SL PL PL SL; do bbrun "second-$a$((++j))" env $ZS ZS_PL_SRC="$PL" ZS_PN_SRC="$PN" bash zs114.sh gf2 "$a"; r55; done
say "end; GPU lines $(gk)"
