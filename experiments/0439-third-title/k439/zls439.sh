#!/usr/bin/env bash
# BC5 exp 0439 (tag ls439, 11-26 evening): one arm of the long session on the pinned boot (exp 0443's 0001 module,
# compute_pin=1), priv93 (qk439: the spawner; the quick dump at every stall in the watchdog's record before any release).
# Usage: bash zls439.sh <A|B|C|D> <n> [q]   (n: the run number in the session, for the file names; q: the queue whose acbs are kept, default 16)
#   A  PQ7's words, the wave dump off (SH_DUMP_AT unset)
#   B  A with BC5_0439_DC_ASYNC=0: dca439 off (the flip's decompress with its drains, as on stock)
#   C  A without BC5_0439_EOP_FLIP: the EOP flip off
#   D  A with BC5_0439_SH_DUMP_AT=1: the waves (with their VMIDs) at the first stall; the run may end there
#   E  A with BC5_0439_VA_DEFER=2 (va439b: no GPU unmap while a job is in flight on any ring); F  B with it
# LS_PRIV=<n> picks the build (default 93; E and F need 94)
# Refuses on a stock module, a missing build, and after any GPU kernel line on this boot (R55). The slot's bound is 180 s.
# Run: systemd-run --user --unit=x439ls<n> --collect -p RuntimeMaxSec=1200 --working-directory=$HOME/bc5-work/exp0439/k439 bash zls439.sh A 1
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
A=${1:?arm}; N=${2:?n}
D=$HOME/bc5-data/captures/dt439; T=ls$N$A
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
if [ "${LS_STOCK:-0}" = 1 ]; then [ "$(cat /sys/module/amdgpu/parameters/compute_pin 2>/dev/null)" = 1 ] && { echo "zls: LS_STOCK=1 on the pinned module: refused"; exit 1; }; else [ "$(cat /sys/module/amdgpu/parameters/compute_pin 2>/dev/null)" = 1 ] || { echo "zls: not the pinned module (compute_pin != 1): refused"; exit 1; }; fi # LS_STOCK=1 (11-26 19:2x): the same arm on stock, for comparison
[ -f ../d2/priv${LS_PRIV:-93}/normal/kyty_emulator ] || { echo "zls: no priv${LS_PRIV:-93} build"; exit 1; }
[ "$(gk)" = 0 ] || { echo "zls: GPU kernel lines on this boot already: refused (R55)"; exit 1; }
for _ in $(seq 1 600); do { [ -s "$HOME/bc5-work/BOX-LOCK" ] || pgrep -x kyty_emulator > /dev/null; } || break; sleep 1; done
mkdir -p "$D/$T-dcb" "$D/$T-sh"
LP="2000008000,20000082e0,20000080c0,20000080e0,20000081c0,2000008200,2000008220,2000008240,2000008280,2010272fe0,20104fa8e0"
EOPW="BC5_0439_EOP_FLIP=1"; X=""; CONT=40; UC=${LS_UC:-0} # 11-27 (priv100): LABEL_UC 0 by default (T1/T2: the blanket UC was stall 1 and half the rate); LS_UC=2 the old form
case $A in
    A) ;;
    B) X="BC5_0439_DC_ASYNC=0" ;;
    C) EOPW="" ;;
    D) X="BC5_0439_SH_DUMP_AT=1" ;;
    E) X="BC5_0439_VA_DEFER=2" ;;
    F) X="BC5_0439_DC_ASYNC=0 BC5_0439_VA_DEFER=2" ;;
    G) X="BC5_0439_VA_DEFER=2 BC5_0439_NO_MERGE=1" ;;
    H) X="BC5_0439_DC_ASYNC=0 BC5_0439_VA_DEFER=2 BC5_0439_NO_MERGE=1" ;;
    R) X="BC5_0439_VA_DEFER=3" ;;
    U) X="BC5_0439_VA_DEFER=3"; UC=0 ;; # 11-26 evening: R with LABEL_UC=0, for stall 1 of k6aR (the ME at the full-GL2 ACQUIRE_MEM, no page-table dependency)
    S) X="BC5_0439_VA_DEFER=3"; CONT=0 ;; # the control: R with no CONTINUE (the first stall records and stops), so a clean run is clean by itself # 11-26 evening: arm A with va439r (one REPLACE per replaced range), for the first 0006 boot (priv95)
    T) X="BC5_0439_VA_DEFER=3" ;;
    W) X="BC5_0439_VA_DEFER=4" ;; # 11-26 evening: arm N with va439p (mode 4: no plain unmap, every MAP a REPLACE), the stock exercise of phase 2
    V) X="BC5_0439_VA_DEFER=4" ;; # 11-26 evening: arm R (waits on the GPU) with mode 4, for the second 0006 boot # 11-26 evening: arm N with va439r, the stock proof that exercises REPLACE (the start does cover-to-data swaps)
    N) X="" ;; # 11-26 19:1x (the top): no wait left on the GPU: XQ_GFX and XQ_ACB off, XQ_RING on
    *) echo "zls: unknown arm $A"; exit 1 ;;
esac
[ "${LS_VALOG:-0}" = 1 ] && X="$X BC5_0439_VA_LOG=$D/$T-valog.txt" # 11-26 night (tag va439l)
[ "${LS_COAL:-0}" = 1 ] && X="$X BC5_0439_VA_COALESCE=1" # 11-26 night (tag va439c)
[ "${LS_WD0:-0}" = 1 ] && X="$X BC5_0439_XQ_WD=0" # 11-26 night (tag cl439): the watchdog off
[ "${LS_RES:-0}" = 1 ] && X="$X BC5_0439_VA_RESIDE=1" # 11-26 night (tag va439r2): imported BOs resident before their first VA op
[ "${LS_PLF:-0}" = 1 ] && X="$X BC5_0439_PL_FORCE=1" # 11-27 (tag pl439): the stock proof of the pinned-layout code
[ -n "${LS_ADD:-}" ] && X="$X $LS_ADD" # 11-27 (tag rm439): extra words (e.g. BC5_0439_REL_MEM=1 on stock)
[ "${LS_TL:-0}" = 1 ] && X="$X BC5_0439_TL=$D/$T-tl.txt" # 11-27 (tag tl108): the frame timeline
XG=1; { [ "$A" = N ] || [ "$A" = T ] || [ "$A" = W ]; } && XG=0
W="BC5_0443_PIN=1 BC5_0439_XQ_GFX=$XG BC5_0439_XQ_ACB=$XG BC5_0439_XQ_RING=1 BC5_0439_XQ_CENSUS=1 BC5_0439_WL_TABLE=1 BC5_0439_LABEL_UC=$UC $EOPW BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_0439_XW_CONTINUE=$CONT BC5_0439_SH=$D/$T-sh BC5_DIRECT_UMR_ON_TIMEOUT=1 BC5_0439_DCB_KEEP=$D/$T-dcb BC5_0439_ACB_KEEP_Q=${3:-16} BC5_0439_LABEL_POLL=$LP BC5_0439_LABEL_POLL_OUT=$D/$T-lp.txt $X"
echo "zls: $(date +%T) arm $A run $N, compute_pin 1, GPU lines 0, words: $W"
CS_QSRC="$HOME/bc5-data/saves/fn439-mode-${LS_MODE:-p}" CS_BOUND=${LS_BOUND:-180} CS_PRIV=${LS_PRIV:-93} CS_CLEAN=0 CS_DEADLINE=$(( $(date +%s) + 1100 )) CS_ARMS=QT${LS_PRIV:-93} CS_XQW="$W" bash slot439cs.sh > "raw/slot439-$T.txt" 2>&1
echo "zls: $(date +%T) done; GPU lines $(gk)"
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT${LS_PRIV:-93} | head -1); C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}')
echo "run $R capture $C"; tail -1 "$R/play-last.log" | cut -c1-120
grep -a "qk439\|xq439 watchdog: a job\|sh439 quick [0-9]*: rc\|CP_IB[12]_BASE\|CONTINUE\|drain complete\|drain NOT\|umr: waves\|sh439: wave file\|fault record" "$C/gc/direct.log" | head -60 | cut -c1-220
