#!/usr/bin/env bash
# BC5 exp 0439 (tag zs114, 11-27, the top session's approved plan): the second title on the private build against the
# shared one, from its NAS package (no install). The launcher is the live play-pkg.sh copied by sed with 7 lines changed
# (the normal and lean EMU and LOG lines, the mount log, the save directory, the disk cache, the working directory; checked
# for exactly 7 and bash -n); the shared bc5-mount; the package read from /var/mnt/nas-bc5; the disk cache a reflink copy of
# the shared one (only read); a fresh copy of the read-only save snapshot per run (md5 logged), never his live saves.
# Keys: the save-slot list route (cross, down x (N-1), cross, cross) appended to the run's input file once MangoHud's
# frame log has ZS_GATE frames (the title's flips, not a fixed time). Run 0 ("look"): one cross only, a shot every 5 s
# from 60 s into ~/bc5-data/priv/shots-439/<tag>/ (private), to read the slot list and the time to play.
#   bash zs114.sh <priv> <arm> [<arm> ...]    arms: look SL PL PN0 PN1   (S = shared, P = priv<priv>; L lean; PN0 normal with
#     TS_KEEP=0 and HOST_ONLY off, PN1 normal with the defaults and HOST_ONLY=1); ZS_N slot number, ZS_SECS run length.
set -u
. "$HOME/bc5-data/priv/titles.env" || { echo "zs: no ~/bc5-data/priv/titles.env (T1, T2, T3: the titles' ids, private)"; exit 1; }
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
PV=${1:?priv}; shift
W=$HOME/bc5-work; E=$W/exp0439; Z=$E/zs114; L=$W/BOX-LOCK; SECS=${ZS_SECS:-420}; N=${ZS_N:-1}; G=${ZS_GATE:-300}
PKG=/var/mnt/nas-bc5/game.pkg; SNAP=$HOME/bc5-data/saves/$T2-20261117-0946-play/$T2
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
[ "$(gk)" = 0 ] || { echo "zs: GPU kernel lines on this boot already: refused (R55)"; exit 1; }
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 ] && { echo "zs: the pinned module: this series is for stock"; exit 1; }
[ -r "$PKG" ] || { echo "zs: the NAS package is not readable"; exit 1; }
[ -d "$SNAP" ] || { echo "zs: no save snapshot"; exit 1; }
mkdir -p "$Z"
pin() { local b=$1 d=$2 m; m=$(md5sum < "$b" | cut -c1-8); mkdir -p "$d"; [ -f "$d/kyty_emulator.$m" ] || { cp -p "$b" "$d/kyty_emulator.$m" && chmod a-w "$d/kyty_emulator.$m"; }; echo "$PWD/$d/kyty_emulator.$m"; }
SL=$(pin "${ZS_SL_SRC:-$W/kytyplus-build-lean/src/kyty_emulator}" shared-lean); SN=$(pin "${ZS_SN_SRC:-$W/kytyplus-build/src/kyty_emulator}" shared-normal) # ZS_SL_SRC / ZS_SN_SRC: the S slots on another build (0439n on/off checks)
PL=$(pin "${ZS_PL_SRC:-../d2/priv$PV/lean/kyty_emulator}" lean); PN=$(pin "${ZS_PN_SRC:-../d2/priv$PV/normal/kyty_emulator}" normal) # ZS_PL_SRC / ZS_PN_SRC: other private binaries (the bake candidate)
[ -d "$Z/cache" ] || { mkdir "$Z/cache" && cp --reflink=always -p "$HOME"/bc5-data/cache/bc5-mount/* "$Z/cache/"; } || { echo "zs: the cache copy failed"; exit 1; }
wl=$(ls -1 "/run/user/$(id -u)/" 2> /dev/null | grep -m1 -E '^wayland-[0-9]+$'); wl=${wl:-wayland-0}
echo "zs: $(date +%T) the second title from $PKG; play-pkg.sh $(md5sum < "$W/play-pkg.sh" | cut -c1-8); shared lean $(basename "$SL"), normal $(basename "$SN"); priv$PV lean $(basename "$PL"), normal $(basename "$PN"); slot $N, gate $G frames, $SECS s"
# 11-27 night (the laptop-offline rule): the lock line is ours to clear on EVERY way out (an error, a signal, the end)
trap 'grep -q "zs114" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
i=0
for a in "$@"; do
    i=$((i + 1)); tag=zs-$a$i-$(date +%H%M); D=$Z/runs/$tag; mkdir -p "$D/mh"
    busy() { [ -s "$L" ] || pgrep "^kyty_emulator" > /dev/null || pgrep -x bc5-mount > /dev/null || [ "$(pgrep -c '^clang|^cc1plus|^ninja|^cargo|^rustc|^make$')" != 0 ]; }
    for _ in $(seq 1 900); do busy || break; sleep 2; done
    busy && { echo "zs: box never idle before $a"; break; }
    echo "exp0439 $(date '+%F %T') exp0439 zs114: the second title from the NAS, run $tag, until $(date -d "+$((SECS / 60 + 3)) min" +%H:%M)" > "$L"
    case $a in look) B=$SL; LEAN=1; X="" ;; SL) B=$SL; LEAN=1; X="" ;; PL) B=$PL; LEAN=1; X="BC5_0439_REPLAY_HOST_ONLY=1" ;;
        SW) B=$SL; LEAN=1; X="${ZS_ON_WORDS:-}" ;; NW) B=$SN; LEAN=0; X="${ZS_ON_WORDS:-}" ;; # the shared builds with ZS_ON_WORDS
        PN0) B=$PN; LEAN=0; X="BC5_0439_TS_KEEP=0 BC5_0439_TL=$D/tl.txt" ;; PN1) B=$PN; LEAN=0; X="BC5_0439_REPLAY_HOST_ONLY=1 BC5_0439_TL=$D/tl.txt" ;;
        *) echo "zs: arm $a?"; : > "$L"; continue ;; esac
    # the working directory: exp 0447's links to ~/bc5-work, the save copy
    WD=$D/wd; mkdir -p "$WD/_SaveData" "$WD/_SaveData-pkg-play"
    find "$W/exp0447/wda-links" -mindepth 1 -maxdepth 1 -type l ! -name _SaveData ! -name _SaveData-pkg-play -exec cp -P -t "$WD" {} +
    cp -a "$SNAP" "$WD/_SaveData/" || { echo "zs: save copy failed"; : > "$L"; break; }
    sm=$(cd "$WD/_SaveData" && find "$T2" -type f -exec md5sum {} + | sort -k2 | md5sum | cut -c1-16)
    LA=$D/play-pkg-439.sh
    sed -e "s#^EMU=~/bc5-work/kytyplus-build/src/kyty_emulator\$#EMU=$B  \# exp 0439 zs114#" \
        -e "s#^LOG=~/bc5-work/play-pkg-last.log\$#LOG=$D/play-pkg.log  \# exp 0439 zs114#" \
        -e "s#^  EMU=~/bc5-work/kytyplus-build-lean/src/kyty_emulator LOG=~/bc5-work/play-pkg-lean-last.log\$#  EMU=$B LOG=$D/play-pkg-lean.log  \# exp 0439 zs114#" \
        -e "s#^MLOG=~/bc5-work/play-pkg-mount.log\$#MLOG=$D/play-pkg-mount.log  \# exp 0439 zs114#" \
        -e "s#^export KYTY_BC5_SAVEDATA_DIR=\$HOME/bc5-work/_SaveData-pkg-play\$#export KYTY_BC5_SAVEDATA_DIR=$WD/_SaveData-pkg-play  \# exp 0439 zs114#" \
        -e "s#^export BC5_MOUNT_DISK_CACHE=\$HOME/bc5-data/cache/bc5-mount  \\(.*\\)\$#export BC5_MOUNT_DISK_CACHE=$Z/cache  \# exp 0439 zs114#" \
        -e "s#^cd ~/bc5-work\$#cd $WD  \# exp 0439 zs114#" "$W/play-pkg.sh" > "$LA"
    nch=$(diff "$W/play-pkg.sh" "$LA" | grep -c '^>')
    [ "$nch" = 7 ] && bash -n "$LA" && chmod +x "$LA" || { echo "zs: the derived launcher has $nch changed lines (not 7) or does not parse"; : > "$L"; break; }
    CMDF=$D/input.cmd; : > "$CMDF"
    echo "   $a$i: cwd $WD; save memory $WD/_SaveData-pkg-play/<title>/sce_sdmemory (KYTY_BC5_SAVEDATA_DIR); regular saves $WD/_SaveData/<title> (cwd-relative); launcher $LA ($nch lines changed)"
    if [ "${ZS_DRY:-0}" = 1 ]; then : > "$L"; continue; fi # ZS_DRY=1: build every run's directory and print, start nothing
    MH="MANGOHUD=1 MANGOHUD_CONFIG=fps_only=1,alpha=0,background_alpha=0,autostart_log=1,log_interval=0,output_folder=$D/mh,log_duration=$((SECS - 10))"
    echo "tag $tag arm $a binary $B lean $LEAN words [$X] save copy md5 $sm launcher changed lines $nch" > "$D/meta.txt"
    g0=$(gk)
    # shellcheck disable=SC2086
    systemd-run --user --collect --unit="bc5-zs-$tag" --setenv=XDG_RUNTIME_DIR="/run/user/$(id -u)" /usr/bin/bash -c 'ulimit -c 0; exec env "$@" '"$LA" _ \
        BC5_LEAN=$LEAN BC5_LOGS=1 BC5_PKG=$PKG KYTY_BC5_INPUT_CMD=$CMDF WAYLAND_DISPLAY=$wl $MH $X ${ZS_EXTRA:-} > /dev/null 2>&1 # ZS_EXTRA: words for every arm
    for _ in $(seq 1 240); do pgrep "^kyty_emulator" > /dev/null && break; sleep 0.5; done
    t0=$(date +%s); ended=""; keyed=""; next_shot=${ZS_SHOT_FROM:-60}
    while [ $(( $(date +%s) - t0 )) -lt "$SECS" ]; do
        el=$(( $(date +%s) - t0 ))
        pgrep "^kyty_emulator" > /dev/null || { ended="ended by itself at $el s"; break; }
        [ "$(gk)" = "$g0" ] || { ended="a GPU line at $el s"; break; }
        F=$(ls -t "$D"/mh/*.csv 2> /dev/null | grep -v summary | head -1); fr=0; [ -n "$F" ] && fr=$(($(wc -l < "$F") - 3))
        if [ -z "$keyed" ] && { { [ -n "${ZS_KEY_AT:-}" ] && [ "$el" -ge "$ZS_KEY_AT" ]; } || { [ -z "${ZS_KEY_AT:-}" ] && [ "$fr" -ge "$G" ]; }; }; then # ZS_KEY_AT: a fixed time instead of the frame gate
            keyed="keys at $el s ($fr frames)"
            if [ "$a" = look ]; then echo "press cross" >> "$CMDF"
            else { echo "press cross"; echo "wait ${ZS_LIST_WAIT:-4000}"; for _ in $(seq 2 "$N"); do echo "press down"; echo "wait 800"; done; echo "press cross"; echo "wait 4000"; echo "press cross"; } >> "$CMDF"; fi
        fi
        if [ "$a" = look ] && [ "$el" -ge "$next_shot" ] && [ "$el" -le "${ZS_SHOT_TO:-100000}" ]; then
            SD=$HOME/bc5-data/priv/shots-439/$tag; mkdir -p "$SD"
            XDG_RUNTIME_DIR=/run/user/$(id -u) WAYLAND_DISPLAY=$wl spectacle -b -n -a -o "$SD/t$el.png" > /dev/null 2>&1 &
            next_shot=$((next_shot + 5))
        fi
        sleep 1
    done
    pkill -TERM "^kyty_emulator"; for _ in $(seq 1 30); do pgrep "^kyty_emulator" > /dev/null || break; sleep 0.5; done
    pgrep "^kyty_emulator" > /dev/null && { pkill -KILL "^kyty_emulator"; ended="$ended; needed SIGKILL"; }
    for _ in $(seq 1 40); do pgrep -x bc5-mount > /dev/null || break; sleep 0.5; done
    g1=$(gk); grep -q "zs114" "$L" && : > "$L"
    LG=$D/play-pkg-lean.log; [ "$LEAN" = 0 ] && LG=$D/play-pkg.log
    echo "== $a$i ($tag): ${ended:-ended at $SECS s by SIGTERM}; ${keyed:-no keys}; $(grep -a "^== .* exit" "$LG" 2> /dev/null | tail -1); save md5 $sm; GPU lines $g0 -> $g1"
    grep -a "RayTracing\|ray.tracing" "$LG" 2> /dev/null | head -1 | cut -c1-160
    F=$(ls -t "$D"/mh/*.csv 2> /dev/null | grep -v summary | head -1)
    [ -n "$F" ] && python3 -I mhstat439.py --from ${ZS_FROM:-150} --to $((SECS - 20)) "$F"
    [ -n "$F" ] && python3 -I - "$F" << 'PYEOF'
import sys, csv
rows = [r for r in csv.reader(open(sys.argv[1]))]
hi = [i for i, r in enumerate(rows) if r and "frametime" in ",".join(r)][0]
ft = rows[hi].index("frametime"); t = 0.0; win = []; out = []
for r in rows[hi + 1:]:
    try: v = float(r[ft])
    except Exception: continue
    t += v / 1000.0; win.append((t, v))
# frames per 10-s bin: the load shows as a gap, play as the steady rate after it
b = {}
for tt, v in win: b[int(tt // 10)] = b.get(int(tt // 10), 0) + 1
print("   frames per 10 s from the log's start: " + " ".join("%d:%d" % (k * 10, b[k]) for k in sorted(b)))
print("   frames over 500 ms: " + " ".join("%.0fms@%.0fs" % (v, tt) for tt, v in win if v > 500))
PYEOF
    grep -a "TextureCache\|GPU FAULT" "$LG" 2> /dev/null | tail -2 | cut -c1-200
    if [ "$LEAN" = 0 ]; then
        C=$(ls -td "$HOME"/bc5-data/captures/play-* 2> /dev/null | head -1); echo "   capture $C; soft-CP timeouts: $(grep -ac "TIMED OUT" "$C/gc/direct.log" 2> /dev/null)"
        grep -a "^c109\|^ts110\|^sc113" "$C/gc/direct.log" 2> /dev/null | tail -4 | cut -c1-500
        [ -s "$D/tl.txt" ] && python3 -I tl439.py "$D/tl.txt" 60 $((SECS - 20)) 2>&1 | grep -a "flip rate changes" | cut -c1-200
    fi
    [ "$a" = look ] && echo "   shots: $(ls "$HOME/bc5-data/priv/shots-439/$tag" 2> /dev/null | wc -l) in ~/bc5-data/priv/shots-439/$tag"
    [ "$g1" = "$g0" ] || { echo "zs: a GPU line: no further run (R55)"; break; }
    { [ "$a" = PL ] && grep -aq "TextureCache" "$LG" 2> /dev/null; } && { echo "zs: the private lean run hit the video-out exit: series stopped (the top session's condition)"; break; }
    sleep 10
done
echo "zs: GPU lines $(gk)"
