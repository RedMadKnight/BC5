#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0452: the first title, lean, A C A C through the pinned za runner (the shape the top session gave on
# 2026-12-07), one systemd unit per arm, on the private lean build of emu_wl452.sh. A: way 1 (KYTY_BC5_WL_PRESENT=1);
# C: plus option C (KYTY_BC5_WL_COPY=1, KYTY_BC5_WL_COPY_LOG=1); N: the control, no KYTY_BC5_WL_* word (the Vulkan
# path of the same build). Each arm's frame log goes to fl/<arm><n>/. mem452.sh samples memory, GTT, PSI, udmabufs and
# KWin's share every 2 s to mem/<start>.txt with a sync, so a box-down leaves the curve (2026-12-07 15:48 box-down).
# The image path is read from the box-only file .za-image (never in git). A GPU kernel line ends the series.
#   nohup bash ~/bc5-work/exp0452/ac452.sh [ARMS] [za|zs] > ac452.log 2>&1 &
# za: the first title (za114t-pinned.sh, the image from .za-image); zs: the second title from its NAS package
# (zs452-pinned.sh, exp 0448's zs114t-pinned.sh whose key gate also counts way 1's frame log, 2026-12-07; 420 s per
# run by default), both on the same private lean build.
set -u
W=$HOME/bc5-work; X=$W/exp0452; IMG=$(cat "$X/.za-image")
ARMS=${1:-"A C A C"}; R=${2:-za}
EMU=${EMU:-emu3} # the private build (emu3: way 1 + option C; emu4: plus the latch rule wl452l)
# 2026-12-07 (the top session: "two normal fm452 runs, one per title"): NORMAL=1 runs the private normal build through
# the runners' NW slot (the shared-normal slot, pointed at the private normal build); default the lean SW slot.
NORMAL=${NORMAL:-0}; SLOT=SW; [ "$NORMAL" = 1 ] && SLOT=NW
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
# 2026-12-07 16:10 (the top session): module 0011 (bc5_sh_mem_bases=0x80007000) gives every graphics VMID the console's
# flat apertures, so the shared build's fp439 rewrite of the programs' aperture literals (a kSoft default, on) makes
# correct programs wrong; every arm, the control too, turns it off. _PIECES acts only under the first; set for clarity.
OFF="BC5_DIRECT_FLAT_APERTURE=0 BC5_DIRECT_FLAT_APERTURE_PIECES=0"
BASE="BC5_RUN_ENV=$W/bc5-run.env $OFF KYTY_BC5_WL_PRESENT=1"
case $EMU in # A and C only (N stays the control)
    emu3) ;;
    emu4) BASE="$BASE KYTY_BC5_WL_LATCH=1" ;; # the latch rule (wl452l)
    *) BASE="$BASE KYTY_BC5_WL_LATCH=1 KYTY_BC5_WL_WAITCOPY=1" ;; # plus the copied rule (wc452)
esac
k=0
mkdir -p "$X/mem"; MEM=$X/mem/$(date +%H%M%S).txt
bash "$X/mem452.sh" "$MEM" &
SAMP=$!
# 2026-12-07 17:5x (the top session: "take BOX-LOCK"): the series holds its own lock line between arms. The runners
# wait while BOX-LOCK is non-empty and then take their own line, so the series line is cleared just before each arm
# and written again after it; the box counts as free when BOX-LOCK is empty or holds exactly this line.
LK="exp0452 $(date '+%F %T') exp0452 ac452: series [$ARMS] $R on $EMU $SLOT (between arms; each arm holds the runner's own line)"
busy() { { [ -s "$W/BOX-LOCK" ] && [ "$(cat "$W/BOX-LOCK")" != "$LK" ]; } || pgrep "^kyty_emulator" > /dev/null; }
hold() { [ -s "$W/BOX-LOCK" ] || echo "$LK" > "$W/BOX-LOCK"; }
trap 'kill $SAMP 2> /dev/null; [ "$(cat "$W/BOX-LOCK" 2> /dev/null)" = "$LK" ] && : > "$W/BOX-LOCK"' EXIT
for _ in $(seq 1 900); do busy || break; sleep 2; done
busy && { echo "STOP: the box never got free"; exit 1; }
hold
for arm in $ARMS; do
    # 2026-12-07 16:03 (C1 of the second title ran on a boot with GPU lines): the runner checks the kernel log only at its
    # own start, then waits for a free box; so wait here first, then check, then start the arm.
    for _ in $(seq 1 900); do busy || break; sleep 2; done
    busy && { echo "STOP: the box never got free before $arm"; break; }
    [ "$(gk)" = 0 ] || { echo "STOP: a GPU kernel line on this boot before $arm"; break; }
    [ "$(cat "$W/BOX-LOCK" 2> /dev/null)" = "$LK" ] && : > "$W/BOX-LOCK" # the runner takes its own line
    k=$((k + 1)); FL=$X/fl/$arm$k-$(date +%H%M%S); mkdir -p "$FL"
    WORDS="$BASE KYTY_BC5_WL_FRAME_LOG=$FL/"
    [ "$arm" = N ] && WORDS="BC5_RUN_ENV=$W/bc5-run.env $OFF"
    [ "$arm" = C ] && WORDS="$WORDS KYTY_BC5_WL_COPY=1 KYTY_BC5_WL_COPY_LOG=1"
    U=x452$(echo "$arm" | tr ACN acn)$k-$(date +%H%M%S)
    echo "== $(date +%T) arm $arm$k (unit $U): ${WORDS//$HOME/~}"
    # 2026-12-07 (the second title's C2 stalled at 120 s): way-1 arms get the stall watcher on their frame log
    [ "$arm" = N ] || { bash "$X/stallwatch.sh" "$FL" > /dev/null 2>&1 & }
    if [ "$R" = zs ]; then
        systemd-run --user --unit="$U" --collect --wait -p RuntimeMaxSec=1800 --working-directory="$X" \
            --setenv=ZS_SL_SRC="$X/$EMU/out/lean/kyty_emulator" \
            --setenv=ZS_PL_SRC="$X/$EMU/out/lean/kyty_emulator" --setenv=ZS_PN_SRC="$X/$EMU/out/normal/kyty_emulator" \
            --setenv=ZS_SN_SRC="$X/$EMU/out/normal/kyty_emulator" \
            --setenv=ZS_ON_WORDS="$WORDS" --setenv=ZS_FL_DIR="$FL" bash "$X/zs452-pinned.sh" 452 $SLOT > /dev/null 2>&1
    else
        systemd-run --user --unit="$U" --collect --wait -p RuntimeMaxSec=1200 --working-directory="$X" \
            --setenv=ZA_IMAGE="$IMG" --setenv=ZA_SL_SRC="$X/$EMU/out/lean/kyty_emulator" \
            --setenv=ZA_PL_SRC="$X/$EMU/out/lean/kyty_emulator" --setenv=ZA_PN_SRC="$X/$EMU/out/normal/kyty_emulator" \
            --setenv=ZA_SN_SRC="$X/$EMU/out/normal/kyty_emulator" \
            --setenv=ZA_ON_WORDS="$WORDS" bash "$W/exp0448/f4b/za114t-pinned.sh" 452 $SLOT > /dev/null 2>&1
    fi
    hold
    for s in "$FL"/stall-*.txt; do [ -e "$s" ] && echo "STALL: the frame log stopped; threads in ${s//$HOME/~}"; done
    journalctl --user -u "$U" --no-pager -o cat | grep -E "^== |^zs: |flips/s|fm452|GPU|FAULT|timed out|refused" | cut -c1-400
    [ "$(gk)" = 0 ] || { echo "STOP: a GPU kernel line"; break; }
done
echo "== $(date +%T) series end, GPU lines $(gk)"
