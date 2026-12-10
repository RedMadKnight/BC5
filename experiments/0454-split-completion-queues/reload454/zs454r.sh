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
# exp 0454 (tag zs454r, 2026-12-09): a copy of zs114t-pinned.sh with one addition, the in-game load of the same slot
# (t2-Pa1: the maintainer loaded a save with the pad at ~450 s and the title ran at 1 fps to the end). ZS_RELOAD_AT=<s>:
# from then, once the newest 3 s of MangoHud frames run at >= 20 flips/s (exp 0382's gate after a load), the lines of
# ZS_RELOAD_KEYS (default reload454.keys beside this script) are appended to the run's input file once; a private shot
# every 2 s for 60 s from then (~/bc5-data/priv/shots-439/<tag>/reload/). The summary line gets "reload keys at <s>".
# Unset ZS_RELOAD_AT = the old runner byte for byte in behaviour.
set -u
. "$HOME/bc5-data/priv/titles.env" || { echo "zs: no ~/bc5-data/priv/titles.env (T1, T2, T3: the titles' ids, private)"; exit 1; }
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
PV=${1:?priv}; shift
W=$HOME/bc5-work; E=$W/exp0439; Z=$E/zs114; L=$W/BOX-LOCK; SECS=${ZS_SECS:-420}; N=${ZS_N:-1}; G=${ZS_GATE:-300}
PKG=/var/mnt/nas-bc5/game.pkg; SNAP=$HOME/bc5-data/saves/$T2-20261117-0946-play/$T2
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
[ "$(gk)" = 0 ] || { echo "zs: GPU kernel lines on this boot already: refused (R55)"; exit 1; }
[ -r "$PKG" ] || { echo "zs: the NAS package is not readable"; exit 1; }
[ -d "$SNAP" ] || { echo "zs: no save snapshot"; exit 1; }
mkdir -p "$Z"
pin() { local b=$1 d=$2 m; m=$(md5sum < "$b" | cut -c1-8); mkdir -p "$d"; [ -f "$d/kyty_emulator.$m" ] || { cp -p "$b" "$d/kyty_emulator.$m" && chmod a-w "$d/kyty_emulator.$m"; }; echo "$PWD/$d/kyty_emulator.$m"; }
SL=$(pin "${ZS_SL_SRC:-$W/kytyplus-build-lean/src/kyty_emulator}" shared-lean); SN=$(pin "${ZS_SN_SRC:-$W/kytyplus-build/src/kyty_emulator}" shared-normal) # ZS_SL_SRC / ZS_SN_SRC: the S slots on another build (0439n on/off checks)
PL=$(pin "${ZS_PL_SRC:-../d2/priv$PV/lean/kyty_emulator}" lean); PN=$(pin "${ZS_PN_SRC:-../d2/priv$PV/normal/kyty_emulator}" normal) # ZS_PL_SRC / ZS_PN_SRC: other private binaries (the bake candidate)
# 11-29 (the maintainer's rule, through the top): the copy is KEPT across runs, chains and nights while second-title work is
# queued (the warm runs need it); it is removed only by one explicit step when the day's NAS work is over (zsfree439.sh).
# Two exceptions, both at a series' start, both printed: a copy unused for more than two days (cache.used, touched at each
# run's start; the directory's own time for a copy made before 11-29), and a copy made from another state of the shared
# cache. The state is told by a stamp of the shared cache's top level (each file's name, size and modification time,
# md5): written at the copy (cache.base) and compared here; a copy without a stamp (made before 11-29) is kept and stamped.
CB=$HOME/bc5-data/cache/bc5-mount
base_stamp() { find "$CB" -maxdepth 1 -type f -printf '%f %s %T@\n' | sort | md5sum | cut -c1-16; }
if [ -d "$Z/cache" ]; then
    u=$Z/cache.used; [ -e "$u" ] || u=$Z/cache
    if [ -n "$(find "$u" -maxdepth 0 -mmin +2880)" ]; then
        echo "zs: $(date +%T) the cache copy was last used $(date -r "$u" '+%F %T'), more than two days ago: removed"; rm -rf -- "$Z/cache" "$Z/cache.used" "$Z/cache.base"
    elif [ ! -f "$Z/cache.base" ]; then
        base_stamp > "$Z/cache.base"; echo "zs: the cache copy has no stamp (made before 11-29): kept, stamped with the shared cache's state now"
    elif [ "$(base_stamp)" != "$(cat "$Z/cache.base")" ]; then
        echo "zs: $(date +%T) the shared cache changed since the copy was made (stamp $(cat "$Z/cache.base") -> $(base_stamp)): the copy is made anew"; rm -rf -- "$Z/cache" "$Z/cache.used" "$Z/cache.base"
    fi
fi
[ -d "$Z/cache" ] || { echo "zs: $(date +%T) the cache copy made from the shared cache"; mkdir "$Z/cache" && cp --reflink=always -p "$CB"/* "$Z/cache/" && base_stamp > "$Z/cache.base"; } || { echo "zs: the cache copy failed"; exit 1; }
echo "zs: the cache copy $(du -sm "$Z/cache" | cut -f1) MiB, base stamp $(cat "$Z/cache.base")"
# 11-28 (the maintainer's rule of 11-27: 80-100 GB free): the copy's limit is FIXED, not taken from the drive's free space.
# The slot-4 route's set: 17.5 GiB in the shared copy at the start, 25.5 GiB stored after one warming pass, then +0.3 to
# +0.7 GiB per run (11-27/28 mount logs; 0 dropped at a 31.2 GiB limit). 28 GiB holds the warm set; what the route never
# reads is dropped first (least recently used). ZS_CACHE_MIB overrides. A run refuses to start below ZS_FREE_GB free.
# 11-29 (the maintainer): a NAS series may go under the 80 GB bar; its floor is 50 GB. Every zs114 run is a NAS run.
CMIB=${ZS_CACHE_MIB:-28672}
FG=${ZS_FREE_GB:-50}
free_ok() { local a; a=$(df -B1G --output=avail "$HOME" | tail -1 | tr -d ' '); [ "$a" -ge "$FG" ] || { echo "zs: $(date +%T) $a GB free, under $FG: refused (the NAS floor)"; return 1; }; }
free_ok || exit 1
wl=$(ls -1 "/run/user/$(id -u)/" 2> /dev/null | grep -m1 -E '^wayland-[0-9]+$'); wl=${wl:-wayland-0}
echo "zs: $(date +%T) the second title from $PKG; the launcher script $(md5sum < "${ZS_TITLE_SCRIPT:-$HOME/bc5-work/play-title.sh}" | cut -c1-8); shared lean $(basename "$SL"), normal $(basename "$SN"); priv$PV lean $(basename "$PL"), normal $(basename "$PN"); slot $N, gate $G frames, $SECS s"
# 11-27 night (the laptop-offline rule): the lock line is ours to clear on EVERY way out (an error, a signal, the end)
trap 'grep -q "zs114" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
i=0
for a in "$@"; do
    i=$((i + 1)); tag=zs-$a$i-$(date +%H%M%S); D=$Z/runs/$tag # 11-28 (exp 0448): seconds, and an existing directory is refused
    [ -e "$D" ] && { echo "zs: $D exists already: refused"; break; }; mkdir -p "$D/mh"
    busy() { [ -s "$L" ] || pgrep "^kyty_emulator" > /dev/null || pgrep -x bc5-mount > /dev/null || [ "$(pgrep -c '^clang|^cc1plus|^ninja|^cargo|^rustc|^make$')" != 0 ]; }
    for _ in $(seq 1 900); do busy || break; sleep 2; done
    busy && { echo "zs: box never idle before $a"; break; }
    free_ok || break # 11-28: before each run too (the copy grows during a series)
    touch "$Z/cache.used"
    echo "exp0439 $(date '+%F %T') exp0439 zs114: the second title from the NAS, run $tag, until $(date -d "+$((SECS / 60 + 3)) min" +%H:%M)" > "$L"
    case $a in look) B=$SL; LEAN=1; X="" ;; SL) B=$SL; LEAN=1; X="" ;; PL) B=$PL; LEAN=1; X="BC5_0439_REPLAY_HOST_ONLY=1" ;;
        SW) B=$SL; LEAN=1; X="${ZS_ON_WORDS:-}" ;; NW) B=$SN; LEAN=0; X="${ZS_ON_WORDS:-}" ;; # the shared builds with ZS_ON_WORDS
        PN0) B=$PN; LEAN=0; X="BC5_0439_TS_KEEP=0 BC5_0439_TL=$D/tl.txt" ;; PN1) B=$PN; LEAN=0; X="BC5_0439_REPLAY_HOST_ONLY=1 BC5_0439_TL=$D/tl.txt" ;;
        *) echo "zs: arm $a?"; : > "$L"; continue ;; esac
    # the working directory: exp 0447's links to ~/bc5-work, the save copy
    WD=$D/wd; mkdir -p "$WD/_SaveData" "$WD/_SaveData-pkg-play"
    find "$W/exp0447/wda-links" -mindepth 1 -maxdepth 1 -type l ! -name _SaveData ! -name _SaveData-pkg-play -exec cp -P -t "$WD" {} +
    cp -a "$SNAP" "$WD/_SaveData/" && chmod -R u+w "$WD/_SaveData/$(basename "$SNAP")" || { echo "zs: save copy failed"; : > "$L"; break; } # 11-29: the copy writable (the snapshot stays read-only)
    sm=$(cd "$WD/_SaveData" && find "$T2" -type f -exec md5sum {} + | sort -k2 | md5sum | cut -c1-16)
    TB=${ZS_TITLE_SCRIPT:-$HOME/bc5-work/play-title.sh}; LA=$D/play-title-zs.sh # exp 0448 (tf448): derived from the ONE launcher script
    sed -e "s#^cd ~/bc5-work\$#cd $WD  \# exp 0439 zs114#" "$TB" > "$LA"
    LG=$D/play-pkg-lean.log; [ "$LEAN" = 0 ] && LG=$D/play-pkg.log
    X="$X BC5_EMU=$B KYTY_BC5_SAVEDATA_DIR=$WD/_SaveData-pkg-play BC5_MOUNT_DISK_CACHE=$Z/cache BC5_PLAY_LOG=$LG BC5_MOUNT_LOG=$D/play-pkg-mount.log" # what the seven changed lines carried, as words
    nch=$(diff "$TB" "$LA" | grep -c '^>')
    [ "$nch" = 1 ] && bash -n "$LA" && chmod +x "$LA" || { echo "zs: the derived launcher has $nch changed lines (not 1) or does not parse"; : > "$L"; break; }
    CMDF=$D/input.cmd; : > "$CMDF"
    echo "   $a$i: cwd $WD; save memory $WD/_SaveData-pkg-play/<title>/sce_sdmemory (KYTY_BC5_SAVEDATA_DIR); regular saves $WD/_SaveData/<title> (cwd-relative); launcher $LA ($nch lines changed)"
    if [ "${ZS_DRY:-0}" = 1 ]; then : > "$L"; continue; fi # ZS_DRY=1: build every run's directory and print, start nothing
    MH="MANGOHUD=1 MANGOHUD_CONFIG=fps_only=1,alpha=0,background_alpha=0,autostart_log=1,log_interval=0,output_folder=$D/mh,log_duration=$((SECS - 10))"
    echo "tag $tag arm $a binary $B lean $LEAN words [$X] save copy md5 $sm launcher changed lines $nch" > "$D/meta.txt"
    g0=$(gk)
    # shellcheck disable=SC2086
    systemd-run --user --collect --unit="bc5-zs-$tag" --setenv=XDG_RUNTIME_DIR="/run/user/$(id -u)" /usr/bin/bash -c 'ulimit -c 0; exec env "$@" '"$LA" _ \
        BC5_LEAN=$LEAN BC5_LOGS=1 BC5_PKG=$PKG KYTY_BC5_INPUT_CMD=$CMDF WAYLAND_DISPLAY=$wl BC5_MOUNT_DISK_CACHE_MIB=$CMIB $MH $X ${ZS_EXTRA:-} > /dev/null 2>&1 # ZS_EXTRA: words for every arm
    for _ in $(seq 1 240); do pgrep "^kyty_emulator" > /dev/null && break; sleep 0.5; done
    t0=$(date +%s); ended=""; keyed=""; next_shot=${ZS_SHOT_FROM:-60}; reloaded=""; rshot=0 # zs454r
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
        if [ -n "${ZS_RELOAD_AT:-}" ] && [ -n "$keyed" ] && [ -z "$reloaded" ] && [ "$el" -ge "$ZS_RELOAD_AT" ] && [ -n "$F" ]; then # zs454r
            r3=$(tail -n +4 "$F" | awk -F, '{n++; a[n]=$2} END {s=0; c=0; for (i=n; i>0 && s<3000; i--) {s+=a[i]; c++} print (s>=3000 ? int(c*1000/s) : 0)}')
            if [ "${r3:-0}" -ge 20 ]; then
                RK=${ZS_RELOAD_KEYS:-$(dirname "$(readlink -f "$0")")/reload454.keys}
                grep -av "^#" "$RK" >> "$CMDF"; reloaded="reload keys at $el s ($r3 flips/s before)"; rshot=$el
            fi
        fi
        if [ -n "$reloaded" ] && [ "$el" -le $((rshot + 60)) ] && [ $(( (el - rshot) % 2 )) = 0 ]; then # zs454r: private shots, never git
            SD=$HOME/bc5-data/priv/shots-439/$tag/reload; mkdir -p "$SD"
            XDG_RUNTIME_DIR=/run/user/$(id -u) WAYLAND_DISPLAY=$wl spectacle -b -n -a -o "$SD/t$el.png" > /dev/null 2>&1 &
        fi
        if [ "$a" = look ] && [ "$el" -ge "$next_shot" ] && [ "$el" -le "${ZS_SHOT_TO:-100000}" ]; then
            SD=$HOME/bc5-data/priv/shots-439/$tag; mkdir -p "$SD"
            XDG_RUNTIME_DIR=/run/user/$(id -u) WAYLAND_DISPLAY=$wl spectacle -b -n -a -o "$SD/t$el.png" > /dev/null 2>&1 &
            next_shot=$((next_shot + 5))
        fi
        sleep 1
    done
    pkill -TERM "^kyty_emulator"; for _ in $(seq 1 40); do pgrep "^kyty_emulator" > /dev/null || break; sleep 0.5; done
    pgrep "^kyty_emulator" > /dev/null && { pkill -KILL "^kyty_emulator"; ended="$ended; needed SIGKILL"; }
    for _ in $(seq 1 40); do pgrep -x bc5-mount > /dev/null || break; sleep 0.5; done
    g1=$(gk); grep -q "zs114" "$L" && : > "$L"
    LG=$D/play-pkg-lean.log; [ "$LEAN" = 0 ] && LG=$D/play-pkg.log
    echo "== $a$i ($tag): ${ended:-ended at $SECS s by SIGTERM}; ${keyed:-no keys}; ${reloaded:-${ZS_RELOAD_AT:+no reload keys}}; $(grep -a "^== .* exit" "$LG" 2> /dev/null | tail -1); save md5 $sm; GPU lines $g0 -> $g1"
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
