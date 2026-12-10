#!/bin/bash
# exp 0454: one run step (one title, one arm) on the box, modelled on exp 0453's chain step (mcachain453.sh step()):
# exp 0448's runners (za114t.sh / zs114t.sh, private copies without their stock-module refusal line), the one settings
# file ~/bc5-work/bc5-run.env plus this step's words, the kernel log streamed per run, then the run checks:
# a GPU kernel line, a new fault record, an exit that is not 0, and the run presenting to its end (lean: MangoHud's
# flips/s line; normal: the last fps-counter or frame-profile second against the run's end).
# usage: run454.sh <step id: t1-.. | t2-.. | t3-..> <kind: n normal | l lean> "<words>" [normal binary] [lean binary]
# The runners take BOX-LOCK themselves for each run (za114/zs114 lines), as in exp 0453; this script refuses a held lock.
set -u
export LC_ALL=C
ID=${1:?step id}; KIND=${2:?n or l}; WORDS=${3-}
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
FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
[ "$FREE" -ge 60 ] || { say "REFUSED: $FREE GB free, under 60"; exit 2; }
grep -v "^[[:space:]]*#" "$CE" | grep -qE "BC5_DIRECT_(LAZY|EAGER)_NAMES|SYSMODULES_PACK_DIR|BC5_DIRECT_FLIP_DEFER|FLAT_APERTURE" && { say "REFUSED: $CE has a title word or a flat-aperture word"; exit 2; }
# the runners as private copies without the stock-module refusal line (as mcachain453.sh makes them)
for s in za114t zs114t; do
    src=$W/exp0448/tf448c/$s.sh; dst=$H/$s-pinned.sh
    grep -v '^\[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 \] && { echo "z[as]: the pinned module: this series is for stock"; exit 1; }$' "$src" > "$dst"
    [ "$(diff "$src" "$dst" | grep -c '^<')" = 1 ] && [ "$(diff "$src" "$dst" | grep -c '^>')" = 0 ] && bash -n "$dst" || { say "REFUSED: the copy of $s differs in more than the refusal line"; exit 2; }
done
case $KIND in n) ARM=NW ;; l) ARM=SW ;; *) say "kind n or l"; exit 2 ;; esac
T=${ID%%-*}
STAMP=$R/.stamp-$ID; : > "$STAMP"; sleep 1
OUT=$R/run-$ID.out; KL=$R/kernel-$ID.log
f0=$(nf); g0=$(gk)
say "step $ID: $T $ARM, words [$WORDS], normal $(m8 "$PN"), lean $(m8 "$PL"), settings $CE $(m8 "$CE"), boot $(cat /proc/sys/kernel/random/boot_id | cut -c1-8), $FREE GB free"
journalctl -k -f -n 0 -o short-precise --no-pager > "$KL" 2>&1 & KP=$!
# proof of the arm: the emulator's completion threads (bc5-cq<n>) 90 s after its start
( p=""; for _ in $(seq 1 600); do p=$(pgrep -o '^kyty_emulator') && break; sleep 1; done
  [ -n "$p" ] && sleep 90 && echo "$ID cq threads at 90 s: $(cat /proc/"$p"/task/*/comm 2> /dev/null | grep '^bc5-cq' | sort | tr '\n' ' ')" >> "$R/cq-threads.txt" ) & CP=$!
trap 'kill $KP $CP 2> /dev/null' EXIT
OW="BC5_RUN_ENV=$CE${WORDS:+ $WORDS}"
case $T in
    t1) env ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="$OW" ZA_IMAGE="$(cat "$H/t1-image.txt")" \
            bash "$H/za114t-pinned.sh" e454 "$ARM" > "$OUT" 2>&1 ;;
    t2) env ZS_SL_SRC="$PL" ZS_SN_SRC="$PN" ZS_PL_SRC="$PL" ZS_PN_SRC="$PN" ZS_ON_WORDS="$OW" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 \
            ZS_EXTRA=BC5_PLAY_ARGS=--fullscreen bash "$H/zs114t-pinned.sh" e454 "$ARM" > "$OUT" 2>&1 ;;
    t3) T3DIR=$(cat "$X39/t3-game-dir.txt")
        env ZA_NOKEYS=1 ZA_SECS=180 ZA_PLAIN=1 ZA_GAME_DIR="$T3DIR" ZA_SAVE_SRC="$HOME/bc5-data/saves/fn439-mode-p/$(basename "$T3DIR")" \
            ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="$OW" bash "$H/za114t-pinned.sh" e454 "$ARM" > "$OUT" 2>&1 ;;
    *) say "unknown title $T"; exit 2 ;;
esac
sleep 3; kill $KP $CP 2> /dev/null
sudo -n dmesg 2> /dev/null | tail -60 > "$R/dmesg-$ID.txt"
grep -a '^== \|flips/s' "$OUT" | cut -c1-330
why=""
[ "$(gk)" = "$g0" ] || why="$why a GPU kernel line;"
grep -aiE "amdgpu|gpu-watch" "$KL" | grep -aiE "timeout|reset|fault|hang" > /dev/null && why="$why an amdgpu line in the streamed kernel log;"
[ "$(nf)" = "$f0" ] || why="$why a fault record $(ls -1t "$FAULTS" | head -1);"
[ "$(grep -ac '^== ' "$OUT")" = 1 ] || why="$why not one run line;"
grep -a "^== " "$OUT" | grep -qv "exit 0" && why="$why the run did not end with exit 0;"
grep -a "^== " "$OUT" | grep -q "ended by itself" && why="$why the run ended by itself;"
grep -aq 'too few' "$OUT" && why="$why too few frames;"
RD=$(for d in "$X39"/runs/za-*/ "$X39"/zs114/runs/zs-*/; do [ -d "$d" ] && [ "$d" -nt "$STAMP" ] && echo "${d%/}"; done | head -1)
[ -n "$RD" ] && grep -aqF "$OW" "$RD/meta.txt" || why="$why the run record does not hold the words [$OW];"
lean=""; lf=""; le=""
if [ "$KIND" = l ]; then
    lean=$(grep -a 'flips/s' "$OUT" | grep -o 'flips/s [0-9.]*' | head -1)
    [ -n "$lean" ] || why="$why the lean run has no frame line;"
    # presenting to the end: the MangoHud log's time span against its log_duration (run length - 10 s)
    F=$(ls -t "$RD"/mh/*.csv 2> /dev/null | grep -v summary | head -1)
    if [ -n "$F" ]; then
        lf=$(python3 -I -c 'import sys,csv
rows=[r for r in csv.reader(open(sys.argv[1]))]
hi=[i for i,r in enumerate(rows) if r and "frametime" in ",".join(r)][0]; ft=rows[hi].index("frametime"); t=0.0
for r in rows[hi+1:]:
    try: t+=float(r[ft])/1000.0
    except Exception: pass
print("%.0f"%t)' "$F")
        le=$(case $T in t2) echo 470 ;; t1) echo 190 ;; t3) echo 170 ;; esac)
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
say "step $ID: run ${RD:+$(basename "$RD")}; ${lean:+lean $lean; }presenting to ${lf:-?} s of ${le:-?} s; faults $f0 -> $(nf); GPU lines $g0 -> $(gk); kernel log $(wc -l < "$KL") lines"
echo "$ID | ${RD:+$(basename "$RD")} | ${lean#flips/s } | ${lf:-?}/${le:-?} | ${why:-clean}" >> "$ST"
[ -z "$why" ] || { say "step $ID NOT CLEAN:$why"; exit 1; }
say "step $ID clean"
