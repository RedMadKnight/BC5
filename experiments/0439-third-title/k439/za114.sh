#!/usr/bin/env bash
# BC5 exp 0439 (tag za114, 11-27): the first title on the private build (TS_KEEP default, HOST_ONLY=1, dp113, ex113)
# against the shared build, because those change every title's replays. Each run: its image mounted by play439.sh (our copy
# of the first title's launcher with P439_BIN), its save folder COPIED into a fresh directory first (KYTY_BC5_SAVEDATA_DIR: his saves are
# read, never written), the scripted route of the first title's route script (tools/scripts) (title screen, cross, the save loads, a minute
# of walking and jumping; KYTY_BC5_INPUT_CMD), 200 s, ended by SIGTERM; lean runs log MangoHud's frames (40-170 s).
# Arms: SL shared lean, PL private lean (+HOST_ONLY=1), SN shared normal, PN private normal (+HOST_ONLY=1). The mode: the
# title's flip rate and render size from the normal runs' timeline and sc113 lines (it has no graphics-mode menu in our
# records, TODO(verify)). Refuses on a GPU line (R55); a new GPU line stops the series.
#   bash za114.sh <priv> ["SL PL SN PN SL PL SN PN"]
# Run: systemd-run --user --unit=x439za --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 bash za114.sh 114
set -u
. "$HOME/bc5-data/priv/titles.env" || { echo "za: no ~/bc5-data/priv/titles.env (T1, T2, T3: the titles' ids, private)"; exit 1; }
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
PV=${1:?priv}; ARMS=${2:-"SL PL SN PN SL PL SN PN"}; SECS=${ZA_SECS:-200}
E=$HOME/bc5-work/exp0439; K=$E/k439; L=$HOME/bc5-work/BOX-LOCK
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
[ "$(gk)" = 0 ] || { echo "za: GPU kernel lines on this boot already: refused (R55)"; exit 1; }
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 ] && { echo "za: the pinned module: this series is for stock"; exit 1; }
SRC=${ZA_SAVE_SRC:-$(cat "$HOME/bc5-work/exp0439/t1-save-dir.txt" 2> /dev/null)} # ZA_SAVE_SRC (default: the box-only file t1-save-dir.txt, so no title id is in git): the title save folder copied per run (the bake check: another title)
[ -d "$SRC" ] || { echo "za: no save folder"; exit 1; }
pin() { local b=$1 d=$2 m; m=$(md5sum < "$b" | cut -c1-8); mkdir -p "$d"; [ -f "$d/kyty_emulator.$m" ] || { cp -p "$b" "$d/kyty_emulator.$m" && chmod a-w "$d/kyty_emulator.$m"; }; echo "$PWD/$d/kyty_emulator.$m"; }
SL=$(pin "${ZA_SL_SRC:-$HOME/bc5-work/kytyplus-build-lean/src/kyty_emulator}" shared-lean); SN=$(pin "${ZA_SN_SRC:-$HOME/bc5-work/kytyplus-build/src/kyty_emulator}" shared-normal) # ZA_SL_SRC / ZA_SN_SRC: the S slots on another build (0439n on/off checks: the S arms with ZA_ON_WORDS)
PL=$(pin "${ZA_PL_SRC:-../d2/priv$PV/lean/kyty_emulator}" lean); PN=$(pin "${ZA_PN_SRC:-../d2/priv$PV/normal/kyty_emulator}" normal) # ZA_PL_SRC / ZA_PN_SRC: other private binaries (the bake candidate)
CMD=$E/za114.cmd
{ echo "wait 40000"; echo "press cross"; echo "wait 25000"; echo "press cross"; echo "wait 15000"
  for i in $(seq 1 20); do echo "stick l 128 0"; echo "wait 1500"; echo "press cross"; echo "wait 600"; echo "stick l 255 128"; echo "wait 1000"; echo "press cross"; echo "wait 400"; done
  echo "stick l 128 128"; } > "$CMD"
wl=$(ls -1 "/run/user/$(id -u)/" 2> /dev/null | grep -m1 -E '^wayland-[0-9]+$'); wl=${wl:-wayland-0}
echo "za: $(date +%T) the first title, ${SECS} s per run; shared lean $(basename "$SL"), shared normal $(basename "$SN"), priv$PV lean $(basename "$PL"), normal $(basename "$PN")"
# 11-27 night (the laptop-offline rule): the lock line is ours to clear on EVERY way out (an error, a signal, the end)
trap 'grep -q "za114" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
i=0
for a in $ARMS; do
    i=$((i + 1)); tag=za-$a$i-$(date +%H%M)
    busy() { [ -s "$L" ] || pgrep "^kyty_emulator" > /dev/null || [ "$(pgrep -c '^clang|^cc1plus|^ninja|^cargo|^rustc|^make$')" != 0 ]; }
    for _ in $(seq 1 900); do busy || break; sleep 2; done
    busy && { echo "za: box never idle before $a$i"; break; }
    echo "exp0439 $(date '+%F %T') exp0439 za114: the first title, run $tag, until $(date -d "+$((SECS / 60 + 3)) min" +%H:%M)" > "$L"
    D=$E/runs/$tag; mkdir -p "$D/save"; cp -a "$SRC" "$D/save/" # the save memory's copy (KYTY_BC5_SAVEDATA_DIR)
    # 11-27 evening (the live-save error): the regular saves go to _SaveData/<title> under the WORKING DIRECTORY, so the
    # run gets its own: exp 0447's links to ~/bc5-work, a fresh _SaveData copy, and a derived play439.sh that cds there
    WD=$D/wd; mkdir -p "$WD/_SaveData"
    find "$HOME/bc5-work/exp0447/wda-links" -mindepth 1 -maxdepth 1 -type l ! -name _SaveData ! -name '_SaveData-*' -exec cp -P -t "$WD" {} +
    cp -a "$SRC" "$WD/_SaveData/" || { echo "za: save copy failed"; : > "$L"; break; }
    LA=$D/play439-za.sh; sed -e "s#^cd ~/bc5-work\$#cd $WD  \# exp 0439 za114: the run's own working directory#" "$K/play439.sh" > "$LA"
    [ "$(diff "$K/play439.sh" "$LA" | grep -c '^>')" = 1 ] && bash -n "$LA" && chmod +x "$LA" || { echo "za: the derived launcher is not one line changed"; : > "$L"; break; }
    [ -e "$WD/_SaveData/$(basename "$SRC")" ] && [ ! -L "$WD/_SaveData" ] || { echo "za: the save copy is not where the emulator writes"; : > "$L"; break; }
    case $a in SL) B=$SL; LEAN=1; W="" ;; PL) B=$PL; LEAN=1; W="BC5_0439_REPLAY_HOST_ONLY=1" ;; SN) B=$SN; LEAN=0; W="" ;; PN) B=$PN; LEAN=0; W="BC5_0439_REPLAY_HOST_ONLY=1" ;; SW) B=$SL; LEAN=1; W="${ZA_ON_WORDS:-}" ;; NW) B=$SN; LEAN=0; W="${ZA_ON_WORDS:-}" ;; *) echo "za: arm $a?"; continue ;; esac # SW / NW: the shared builds with ZA_ON_WORDS
    X="BC5_LEAN=$LEAN BC5_LOGS=1 P439_BIN=$B KYTY_BC5_SAVEDATA_DIR=$D/save WAYLAND_DISPLAY=$wl $W"
    [ "${ZA_NOKEYS:-0}" = 1 ] || X="$X KYTY_BC5_INPUT_CMD=$CMD" # ZA_NOKEYS=1: no scripted input (a title start from a mode copy)
    [ -n "${ZA_GAME_DIR:-}" ] && { X="$X BC5_GAME_DIR=$ZA_GAME_DIR"; [ "${ZA_PLAIN:-0}" = 1 ] || X="$X BC5_SYSMODULES_PACK_DIR=$ZA_GAME_DIR/fakelib"; } # ZA_PLAIN=1: as the plain shortcut (the emulator finds <game>/fakelib itself)
    X="$X ${ZA_EXTRA:-}" # ZA_EXTRA: words for every arm (the next bake's on/off checks) # ZA_GAME_DIR: an installed title instead of the first title's image
    [ "$LEAN" = 1 ] && { mkdir -p "$D/mh"; X="$X MANGOHUD=1 MANGOHUD_CONFIG=fps_only=1,alpha=0,background_alpha=0,autostart_log=1,log_interval=0,output_folder=$D/mh,log_duration=$((SECS - 10))"; }
    [ "$LEAN" = 0 ] && X="$X BC5_0439_TL=$D/tl.txt"
    echo "tag $tag arm $a binary $B words $X" > "$D/meta.txt"
    t=$(basename "$SRC") # the save isolation, both paths (LESSONS: proven by a dry run printing both, not by one variable)
    echo "   $a$i: cwd $WD; save memory $D/save/$t/sce_sdmemory (KYTY_BC5_SAVEDATA_DIR); regular saves $WD/_SaveData/$t (cwd-relative); launcher $LA ($(grep -c 'exp 0439 za114' "$LA") line changed)"
    if [ "${ZA_DRY:-0}" = 1 ]; then : > "$L"; continue; fi # ZA_DRY=1: build every run's directory and print, start nothing
    g0=$(gk)
    # shellcheck disable=SC2086
    systemd-run --user --collect --unit="bc5-za-$tag" --setenv=XDG_RUNTIME_DIR="/run/user/$(id -u)" /usr/bin/bash -c 'ulimit -c 0; exec env "$@" '"$LA" _ $X > /dev/null 2>&1
    for _ in $(seq 1 120); do pgrep "^kyty_emulator" > /dev/null && break; sleep 0.5; done
    t0=$(date +%s); ended=""
    while [ $(( $(date +%s) - t0 )) -lt "$SECS" ]; do
        pgrep "^kyty_emulator" > /dev/null || { ended="ended by itself at $(( $(date +%s) - t0 )) s"; break; }
        [ "$(gk)" = "$g0" ] || { ended="a GPU line at $(( $(date +%s) - t0 )) s"; break; }
        sleep 1
    done
    pkill -TERM "^kyty_emulator"; for _ in $(seq 1 20); do pgrep "^kyty_emulator" > /dev/null || break; sleep 0.5; done
    pgrep "^kyty_emulator" > /dev/null && { pkill -KILL "^kyty_emulator"; ended="$ended; needed SIGKILL"; }
    for _ in $(seq 1 20); do mountpoint -q "$HOME/bc5-data/mnt/$T1" || break; sleep 0.5; done
    if [ "$LEAN" = 1 ]; then cp -p "$HOME/bc5-work/play-lean-last.log" "$D/play.log" 2> /dev/null; else cp -p "$HOME/bc5-work/play-last.log" "$D/play.log" 2> /dev/null; fi
    g1=$(gk)
    head -c 0 "$L"; grep -q "za114" "$L" && : > "$L"
    echo "== $a$i ($tag): ${ended:-ended at $SECS s by SIGTERM}; $(grep -a "^== .* exit" "$D/play.log" | tail -1); GPU lines $g0 -> $g1"
    F=$(ls -t "$D"/mh/*.csv 2> /dev/null | grep -v summary | head -1)
    [ -n "$F" ] && python3 -I mhstat439.py --from 40 --to 170 "$F"
    grep -a "TextureCache\|GPU FAULT\|timed out" "$D/play.log" | tail -3 | cut -c1-200
    [ "$LEAN" = 0 ] && { C=$(cat "$HOME/bc5-work/last-play-capture" 2> /dev/null); [ -n "$C" ] && grep -a "^sc113" "$C/gc/direct.log" 2> /dev/null | tail -2 | cut -c1-300; }
    [ "$LEAN" = 0 ] && [ -s "$D/tl.txt" ] && python3 -I tl439.py "$D/tl.txt" 40 170 2>&1 | grep -a "flip rate changes" | cut -c1-200
    [ "$g1" = "$g0" ] || { echo "za: a GPU line: no further run (R55)"; break; }
    sleep 10
done
echo "za: GPU lines $(gk)"
