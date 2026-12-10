#!/bin/bash
# exp 0454 bake acceptance copy (run454e, 2026-12-09): run454d.sh + kinds c (the candidate normal of bake454/cand) and k (its lean); s: the SHARED lean after the swap (md5 NEW_L).
# exp 0454 t2 freeze series copy of run454.sh (run454d): kinds n (shared normal, must be 32024220) and o (the kept
# normal *.before-0453 through the symlink $H/old/kyty_emulator, must be aa32fc93); every step gets the slot trace done
# right (BC5_0448_SLOT_TRACE=1 BC5_0448_ZW_RANGE=0x12004b0000,0x10000) unless its words hold NOTRACE; the freeze
# catcher freeze454.sh runs beside every run. Original header follows.
# exp 0454: one run step (one title, one arm) on the box, modelled on exp 0453's chain step (mcachain453.sh step()):
# exp 0448's runners (za114t.sh / zs114t.sh, private copies without their stock-module refusal line), the one settings
# file ~/bc5-work/bc5-run.env plus this step's words, the kernel log streamed per run, then the run checks:
# a GPU kernel line, a new fault record, an exit that is not 0, and the run presenting to its end (lean: MangoHud's
# flips/s line; normal: the last fps-counter or frame-profile second against the run's end).
# usage: run454.sh <step id: t1-.. | t2-.. | t3-..> <kind: n normal | l lean> "<words>" [normal binary] [lean binary]
# The runners take BOX-LOCK themselves for each run (za114/zs114 lines), as in exp 0453; this script refuses a held lock.
set -u
# arm R (2026-12-08, the 12-04 reproduction): R454_1204=1 runs t2 as the kitS9 chain did: the box locale (no LC_ALL=C;
# the save copy md5 is then 91bb80e5 as on 12-04: the md5 differs by sort order only), windowed (no --fullscreen), 240 s
[ "${R454_1204:-0}" = 1 ] || export LC_ALL=C
ID=${1:?step id}; KIND=${2:?n or l}; WORDS=${3-}
case " $WORDS " in *" NOTRACE "*) WORDS=$(echo " $WORDS " | sed "s/ NOTRACE / /; s/^ *//; s/ *$//") ;;
    *) WORDS="BC5_0448_SLOT_TRACE=1 BC5_0448_ZW_RANGE=0x12004b0000,0x10000${WORDS:+ $WORDS}" ;; esac
W=$HOME/bc5-work; H=$W/exp0454; R=$H/raw; X39=$W/exp0439; L=$W/BOX-LOCK; FAULTS=$HOME/bc5-data/captures/faults
PN=${4:-$W/kytyplus-build/src/kyty_emulator}; PL=${5:-$W/kytyplus-build-lean/src/kyty_emulator}
CE=$W/bc5-run.env; ST=$R/steps.txt
mkdir -p "$R"
say() { echo "run454: $(date '+%F %T') $*"; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
nf() { ls -1 "$FAULTS" 2> /dev/null | wc -l; }
m8() { md5sum < "$1" | cut -c1-8; }
pgrep '^kyty_emulator' > /dev/null && { say "REFUSED: an emulator runs"; exit 2; }
[ -s "$L" ] && { say "REFUSED: BOX-LOCK: $(head -c 160 "$L")"; exit 2; }
[ "$(gk)" = 0 ] || { say "REFUSED: GPU kernel lines on this boot (R55)"; exit 2; }
[ "$(cat /sys/module/amdgpu/parameters/bc5_vm_nohole 2> /dev/null)" = "${NOHOLE_WANT:-4}" ] || { say "REFUSED: bc5_vm_nohole is $(cat /sys/module/amdgpu/parameters/bc5_vm_nohole 2> /dev/null), not ${NOHOLE_WANT:-4} (the top writes it)"; exit 2; } # exp 0454 c7: read before each run
FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
[ "$FREE" -ge 60 ] || { say "REFUSED: $FREE GB free, under 60"; exit 2; }
grep -v "^[[:space:]]*#" "$CE" | grep -qE "BC5_DIRECT_(LAZY|EAGER)_NAMES|SYSMODULES_PACK_DIR|BC5_DIRECT_FLIP_DEFER|FLAT_APERTURE" && { say "REFUSED: $CE has a title word or a flat-aperture word"; exit 2; }
# the runners as private copies without the stock-module refusal line (as mcachain453.sh makes them)
for s in za114t zs114t; do
    src=$W/exp0448/tf448c/$s.sh; dst=$H/$s-pinned.sh
    grep -v '^\[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 \] && { echo "z[as]: the pinned module: this series is for stock"; exit 1; }$' "$src" > "$dst"
    [ "$(diff "$src" "$dst" | grep -c '^<')" = 1 ] && [ "$(diff "$src" "$dst" | grep -c '^>')" = 0 ] && bash -n "$dst" || { say "REFUSED: the copy of $s differs in more than the refusal line"; exit 2; }
done
# exp 0454 (eo454 v3 grace): 20 s from SIGTERM to SIGKILL in both runner copies (the drain's 9-s bound, then its heads and record)
sed -i -e 's/pkill -TERM "^kyty_emulator"; for _ in $(seq 1 20);/pkill -TERM "^kyty_emulator"; for _ in $(seq 1 40);/' -e 's/pkill -TERM "^kyty_emulator"; for _ in $(seq 1 30);/pkill -TERM "^kyty_emulator"; for _ in $(seq 1 40);/' "$H/za114t-pinned.sh" "$H/zs114t-pinned.sh"
for s in za114t zs114t; do [ "$(grep -cF 'pkill -TERM "^kyty_emulator"; for _ in $(seq 1 40);' "$H/$s-pinned.sh")" = 1 ] && bash -n "$H/$s-pinned.sh" || { say "REFUSED: the 20-s grace did not take in $s"; exit 2; }; done
# exp 0454 c8: Z_NO_MH=1 keeps MangoHud out of both runner copies (the direct display; the fourth title's order of 12-08)
sed -i 's/\[ "$LEAN" = 1 \] \&\& { mkdir -p "$D\/mh"; X="$X MANGOHUD=1 /[ "$LEAN" = 1 ] \&\& [ "${Z_NO_MH:-0}" != 1 ] \&\& { mkdir -p "$D\/mh"; X="$X MANGOHUD=1 /' "$H/za114t-pinned.sh"
sed -i 's/^\(    MH="MANGOHUD=1 .*"\)$/\1; [ "${Z_NO_MH:-0}" = 1 ] \&\& MH="MANGOHUD=0"/' "$H/zs114t-pinned.sh"
[ "$(grep -c 'Z_NO_MH' "$H/za114t-pinned.sh")" = 1 ] && [ "$(grep -c 'Z_NO_MH' "$H/zs114t-pinned.sh")" = 1 ] && bash -n "$H/za114t-pinned.sh" && bash -n "$H/zs114t-pinned.sh" || { say "REFUSED: the Z_NO_MH edit did not take"; exit 2; }
case $KIND in z|w) export Z_NO_MH=1 ;; esac
. "$W/bake454/cand/pins.inc" 2> /dev/null # exp 0454 bake (run454e): the candidate pins NEW_N / NEW_L
# exp 0454 c8 (2026-12-09): kinds z (c8 normal) and w (c8 lean): exp 0451's priv451u92 binaries copied to $H/c8 with
# their md5 in c8/normal.md5 and c8/lean.md5, and c8/c8.words added to the step's words for every title; the direct
# display's frame log (KYTY_BC5_WL_FRAME_LOG, MangoHud's columns) into $R/wl-<step>/ stands in for MangoHud's.
case $KIND in z|w) C8W=$(grep -v '^#' "$H/c8/c8.words" | tr '
' ' ' | sed 's/ *$//'); [ -n "$C8W" ] || { say "REFUSED: no c8 words"; exit 2; }; mkdir -p "$R/wl-$ID"; WORDS="$WORDS $C8W MANGOHUD=0 KYTY_BC5_WL_FRAME_LOG=$R/wl-$ID/" ;; esac
case $KIND in z) ARM=NW; PN=$H/c8/kyty_emulator-normal; WANT=$(cat "$H/c8/normal.md5" 2> /dev/null) ;; w) ARM=SW; PL=$H/c8/kyty_emulator-lean; WANT=$(cat "$H/c8/lean.md5" 2> /dev/null) ;; x) ARM=NW; PN=$H/c7/build-normal/src/kyty_emulator; WANT=$(cat "$H/c7/normal.md5" 2> /dev/null) ;; y) ARM=SW; PL=$H/c7/build-lean/src/kyty_emulator; WANT=$(cat "$H/c7/lean.md5" 2> /dev/null) ;; e) ARM=NW; PN=$H/d6/build-normal/src/kyty_emulator; WANT=$(cat "$H/d6/normal.md5" 2> /dev/null) ;; f) ARM=SW; PL=$H/d6/build-lean/src/kyty_emulator; WANT=$(cat "$H/d6/lean.md5" 2> /dev/null) ;; s) ARM=SW; WANT=${NEW_L:-none} ;; c) ARM=NW; PN=$W/bake454/cand/build-normal/src/kyty_emulator; WANT=${NEW_N:-none} ;; k) ARM=SW; PL=$W/bake454/cand/build-lean/src/kyty_emulator; WANT=${NEW_L:-none} ;; n) ARM=NW; WANT=32024220 ;; o) ARM=NW; PN=$H/old/kyty_emulator; WANT=aa32fc93 ;; p) ARM=NW; PN=$H/d/build-normal/src/kyty_emulator; WANT=$(cat "$H/d/normal.md5" 2> /dev/null) ;;
    r) ARM=NW; PN=$H/r/kyty_emulator.9b7135e1; WANT=9b7135e1 ;; l) ARM=SW; WANT=b0c8428e ;; m) ARM=SW; WANT=$(cat "$H/d/lean.md5" 2> /dev/null) ;; *) say "kind n, o, p, r, l or m"; exit 2 ;; esac # r: kitS9 normal (12-04); l: the shared lean
CHK=$PN; case $KIND in l|m|k|s|f|y|w) CHK=$PL ;; esac # x/y: exp 0454 c7 (bake 0454 + eo454f + ib454) # m: the private lean (d/lean.md5)
[ "$(m8 "$CHK")" = "$WANT" ] || { say "REFUSED: the $KIND binary $CHK is $(m8 "$CHK"), not $WANT"; exit 2; }
T=${ID%%-*}
# 2026-12-08 (the top): start at least 10 min after the CU manager finished on this boot (the "early after boot" test)
CUX=$(date -d "$(systemctl show bc250-cu-live-manager.service -p ExecMainExitTimestamp --value)" +%s 2> /dev/null || echo 0)
CUW=$(( CUX + 600 - $(date +%s) )); [ "$CUW" -gt 0 ] && { say "waiting $CUW s: 10 min after the CU manager"; sleep "$CUW"; }
STAMP=$R/.stamp-$ID; : > "$STAMP"; sleep 1
OUT=$R/run-$ID.out; KL=$R/kernel-$ID.log
f0=$(nf); g0=$(gk)
nh() { local o=""; for f in /sys/module/amdgpu/parameters/bc5_vm_nohole*; do o="$o ${f##*/bc5_vm_}=$(cat "$f" 2> /dev/null)"; done; echo "$o"; } # 2026-12-08: the driver setting A/B
say "step $ID: $T $ARM, words [$WORDS], normal $(m8 "$PN"), lean $(m8 "$PL"), settings $CE $(m8 "$CE"), boot $(cat /proc/sys/kernel/random/boot_id | cut -c1-8), $FREE GB free; driver before:$(nh)"
journalctl -k -f -n 0 -o short-precise --no-pager > "$KL" 2>&1 & KP=$!
# proof of the arm: the emulator's completion threads (bc5-cq<n>) 90 s after its start
( p=""; for _ in $(seq 1 600); do p=$(pgrep -o '^kyty_emulator') && break; sleep 1; done
  [ -n "$p" ] && sleep 90 && echo "$ID cq threads at 90 s: $(cat /proc/"$p"/task/*/comm 2> /dev/null | grep '^bc5-cq' | sort | tr '\n' ' ')" >> "$R/cq-threads.txt" ) & CP=$!
bash "$H/freeze454.sh" "$R/freeze-$ID" "$STAMP" 5 & FP=$!
trap 'kill $KP $CP $FP 2> /dev/null' EXIT
OW="BC5_RUN_ENV=$CE${WORDS:+ $WORDS}"
ZSS=480; ZSX=BC5_PLAY_ARGS=--fullscreen; [ "${R454_1204:-0}" = 1 ] && { ZSS=240; ZSX=; }
case $T in
    t1) env ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="$OW" ZA_IMAGE="$(cat "$H/t1-image.txt")" \
            bash "$H/za114t-pinned.sh" e454 "$ARM" > "$OUT" 2>&1 ;;
    t2) env ZS_SL_SRC="$PL" ZS_SN_SRC="$PN" ZS_PL_SRC="$PL" ZS_PN_SRC="$PN" ZS_ON_WORDS="$OW" ZS_SECS=$ZSS ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 \
            ZS_EXTRA=$ZSX bash "$H/zs114t-pinned.sh" e454 "$ARM" > "$OUT" 2>&1 ;;
    t3) T3DIR=$(cat "$X39/t3-game-dir.txt")
        env ZA_NOKEYS=1 ZA_SECS=180 ZA_PLAIN=1 ZA_GAME_DIR="$T3DIR" ZA_SAVE_SRC="$HOME/bc5-data/saves/fn439-mode-p/$(basename "$T3DIR")" \
            ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="$OW" bash "$H/za114t-pinned.sh" e454 "$ARM" > "$OUT" 2>&1 ;;
    *) say "unknown title $T"; exit 2 ;;
esac
sleep 3; kill $KP $CP 2> /dev/null; wait $FP 2> /dev/null
sudo -n dmesg 2> /dev/null | tail -60 > "$R/dmesg-$ID.txt"
grep -a '^== \|flips/s' "$OUT" | cut -c1-330
why=""
[ "$(gk)" = "$g0" ] || why="$why a GPU kernel line;"
grep -aiE "amdgpu|gpu-watch" "$KL" | grep -aiE "timeout|reset|fault|hang" > /dev/null && why="$why an amdgpu line in the streamed kernel log;"
[ "$(nf)" = "$f0" ] || why="$why a fault record $(ls -1t "$FAULTS" | head -1);"
[ "$(grep -ac '^== ' "$OUT")" = 1 ] || why="$why not one run line;"
grep -a "^== " "$OUT" | grep -qv "exit 0" && why="$why the run did not end with exit 0;"
grep -a "^== " "$OUT" | grep -q "ended by itself" && why="$why the run ended by itself;"
# R454_1204 (windowed): MangoHud's csv of a windowed run is "too few frames" (12-04's runs too); presenting decides
[ "${R454_1204:-0}" = 1 ] || { grep -aq 'too few' "$OUT" && why="$why too few frames;"; }
RD=$(for d in "$X39"/runs/za-*/ "$X39"/zs114/runs/zs-*/; do [ -d "$d" ] && [ "$d" -nt "$STAMP" ] && echo "${d%/}"; done | head -1)
[ -n "$RD" ] && grep -aqF "$OW" "$RD/meta.txt" || why="$why the run record does not hold the words [$OW];"
lean=""; lf=""; le=""
fz=$(grep -a "^snapshot\|^resumed" "$R/freeze-$ID.when" 2> /dev/null | tail -1) # the catcher fired and the flips never came back
case $fz in snapshot*) why="$why the freeze catcher fired (${fz%%:*});" ;; esac
if [ "$KIND" = l ] || [ "$KIND" = m ] || [ "$KIND" = k ] || [ "$KIND" = s ] || [ "$KIND" = f ] || [ "$KIND" = y ] || [ "$KIND" = w ]; then
    lean=$(grep -a 'flips/s' "$OUT" | grep -o 'flips/s [0-9.]*' | head -1)
    [ -n "$lean" ] || why="$why the lean run has no frame line;"
    # presenting to the end: the MangoHud log's time span against its log_duration (run length - 10 s)
    F=$(ls -t "$RD"/mh/*.csv 2> /dev/null | grep -v summary | head -1)
    [ "$KIND" = w ] && F=$(ls -t "$R/wl-$ID"/wl452-frames-*.csv 2> /dev/null | head -1) # c8: the direct display's frame log
    if [ -n "$F" ]; then
        lf=$(python3 -I -c 'import sys,csv
rows=[r for r in csv.reader(open(sys.argv[1]))]
hi=[i for i,r in enumerate(rows) if r and "frametime" in ",".join(r)][0]; ft=rows[hi].index("frametime"); t=0.0
for r in rows[hi+1:]:
    try: t+=float(r[ft])/1000.0
    except Exception: pass
print("%.0f"%t)' "$F")
        le=$(case $T in t2) echo 470 ;; t1) echo 190 ;; t3) echo 170 ;; esac)
        [ "${R454_1204:-0}" = 1 ] && le=$((ZSS - 10))
        # R454_1204 (windowed): the runner's stats say "too few frames"; flips/s from the csv's frame times after 30 s
        [ -z "$lean" ] && { [ "${R454_1204:-0}" = 1 ] || [ "$KIND" = w ]; } && lean=$(python3 -I -c 'import sys,csv
rows=[r for r in csv.reader(open(sys.argv[1]))]
hi=[i for i,r in enumerate(rows) if r and "frametime" in r][0]; ft=rows[hi].index("frametime"); t=0.0; n=0; s=0.0
for r in rows[hi+1:]:
    try: v=float(r[ft])/1000.0
    except Exception: continue
    t+=v
    if t>=30: n+=1; s+=v
print("flips/s %.2f"%(n/s) if s>0 else "")' "$F")
        [ -n "$lean" ] && why=$(echo "$why" | sed "s/ the lean run has no frame line;//")
        sec0=$(grep -a "^== " "$OUT" | grep -o "ended at [0-9]* s by SIGTERM" | grep -o "[0-9]*")
        [ -n "$sec0" ] || why="$why the run did not reach its stop;"
        # the log starts at the first frame (a load first): a gap of more than 60 s between the log's span and its length is a stop
        [ -n "$lf" ] && [ $((le - lf)) -le 60 ] || why="$why MangoHud's log spans ${lf:-?} s of about $le s;"
    fi
else
    PLOG=""; [ -n "$RD" ] && for c in "$RD/play-pkg.log" "$RD/play.log"; do [ -f "$c" ] && PLOG=$c && break; done
    lf=$(grep -a "fps counter: t " "$PLOG" 2> /dev/null | tail -1 | sed "s/.*fps counter: t \([0-9]*\).*/\1/")
    le=$(grep -a "audio trace: t " "$PLOG" 2> /dev/null | tail -1 | sed "s/.*audio trace: t \([0-9]*\).*/\1/")
    if [ -z "$lf" ]; then
        CAP=$(ls -dt "$HOME"/bc5-data/captures/play-*/ 2> /dev/null | while read -r c; do [ -f "$c/gc/direct.log" ] && [ "$c/gc/direct.log" -nt "$STAMP" ] && { echo "${c%/}"; break; }; done)
        lf=$(grep -a "^frame profile: t " "$CAP/gc/direct.log" 2> /dev/null | tail -1 | sed "s/^frame profile: t \([0-9]*\).*/\1/")
        le=$(grep -a "^== " "$OUT" | head -1 | sed -n "s/.*ended at \([0-9]*\) s.*/\1/p")
        echo "$ID capture $CAP" >> "$R/captures.txt"
    fi
    if [ -z "$lf" ]; then why="$why the normal run has no fps counter or frame profile line;"
    elif [ -n "$le" ] && [ $((le - lf)) -gt 30 ]; then why="$why the normal run FROZE at t=$lf s of $le s;"; fi
    [ -n "$PLOG" ] && grep -a "mb451" "$PLOG" | head -1 | cut -c1-200
fi
say "step $ID: driver after:$(nh)"
say "step $ID: run ${RD:+$(basename "$RD")}; ${lean:+lean $lean; }presenting to ${lf:-?} s of ${le:-?} s; faults $f0 -> $(nf); GPU lines $g0 -> $(gk); kernel log $(wc -l < "$KL") lines"
echo "$ID | ${RD:+$(basename "$RD")} | ${lean#flips/s } | ${lf:-?}/${le:-?} | ${why:-clean}" >> "$ST"
[ -z "$why" ] || { say "step $ID NOT CLEAN:$why"; exit 1; }
say "step $ID clean"
