#!/usr/bin/env bash
# BC5 exp 0448 (tag tf448): the real start of each title as the two desktop shortcuts make it,
#   BC5_LEAN=0|1 ~/bc5-work/play-any.sh <path>
# bounded: launch, wait until the title has presented N frames, end the emulator, and see the launcher leave by its own
# way out (the title script's unmount, play-any.sh's exit, the lean session's watcher putting the desktop shell back).
# For after part B is installed: it starts the INSTALLED play-any.sh, with the installed settings file.
#   bash anystart448.sh <path> [<path> ...]        each path: an installed folder, a package or an image
# ANY448_FRAMES (default 300), ANY448_WAIT (seconds to reach them, default 240), ANY448_LEAN ("1 0": both forms).
# HIS SAVES ARE NOT TOUCHED: play-any.sh is given, through its own BC5_TITLE_SCRIPT, a copy of the installed
# play-title.sh with ONE line changed, its working directory: the run's own directory with an empty save folder and
# the links of exp 0447 to the rest; the save memory goes to the run's directory too (KYTY_BC5_SAVEDATA_DIR). So the
# title starts as on a first start, without his saves, and writes nothing of his. Everything else is the installed path:
# the menu launcher's choice by what the path is, the lean session, the one script, the mount.
# Frames are counted from MangoHud's log (the lean build writes none of its own). Refuses on a GPU kernel line of this
# boot (R55), while an emulator or a runner's unit runs, and while the box lock is held; one GPU line ends the series.
# The chain itself may run in a service; each start is its own SCOPE (see below).
# Run: systemd-run --user --unit=x448any --collect -p RuntimeMaxSec=3600 --working-directory=$HOME/bc5-work/exp0448 \
#        bash $HOME/bc5-work/exp0448/tf448b/anystart448.sh <path> <path> <path>
set -u
ulimit -c 0
W=$HOME/bc5-work; A=$W/exp0448/any; L=$W/BOX-LOCK; ANY=$W/play-any.sh; TITLE=$W/play-title.sh
NF=${ANY448_FRAMES:-300}; TW=${ANY448_WAIT:-240}; FORMS=${ANY448_LEAN:-"1 0"}
say() { echo "anystart448: $(date '+%T') $*"; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
emu() { pgrep '^kyty_emulator' > /dev/null; }
[ $# -ge 1 ] || { echo "usage: anystart448.sh <path> [<path> ...]"; exit 2; }
[ -x "$ANY" ] && [ -f "$TITLE" ] || { say "STOP: no installed play-any.sh or play-title.sh (part B is not installed)"; exit 1; }
grep -q 'play-title.sh' "$ANY" || { say "STOP: the installed play-any.sh does not call play-title.sh (part B is not installed)"; exit 1; }
[ "$(gk)" = 0 ] || { say "STOP: GPU kernel lines on this boot already (R55)"; exit 1; }
emu && { say "STOP: an emulator runs"; exit 1; }
systemctl --user list-units --no-legend --plain --state=active 'bc5-za-*' 'bc5-zs-*' 'bc5-any-*' 2> /dev/null | grep -q . && { say "STOP: a runner's unit is active"; exit 1; }
[ -s "$L" ] && { say "STOP: the box lock is held: $(head -c 160 "$L")"; exit 1; }
wl=$(ls -1 "/run/user/$(id -u)/" 2> /dev/null | grep -m1 -E '^wayland-[0-9]+$'); wl=${wl:-wayland-0}
trap 'grep -q "anystart448" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
i=0; bad=0
for P in "$@"; do
    for lean in $FORMS; do
        i=$((i + 1)); tag=any-$([ "$lean" = 1 ] && echo L || echo N)$i-$(date +%H%M%S); D=$A/$tag
        [ -e "$P" ] || { say "STOP: no such path: $P"; exit 1; }
        [ -e "$D" ] && { say "STOP: $D exists already"; exit 1; }
        mkdir -p "$D/mh" "$D/save" "$D/wd/_SaveData" || exit 1
        [ -d "$W/exp0447/wda-links" ] && find "$W/exp0447/wda-links" -mindepth 1 -maxdepth 1 -type l ! -name _SaveData ! -name '_SaveData-*' -exec cp -P -t "$D/wd" {} +
        LA=$D/play-title-any.sh
        sed -e "s#^cd ~/bc5-work\$#cd $D/wd  \# exp 0448 anystart448: the run's own working directory#" "$TITLE" > "$LA"
        [ "$(diff "$TITLE" "$LA" | grep -c '^>')" = 1 ] && bash -n "$LA" && chmod +x "$LA" || { say "STOP: the derived title script is not one line changed"; exit 1; }
        echo "exp0448 $(date '+%F %T') exp0448 anystart448: run $tag, until $(date -d "+$((TW / 60 + 2)) min" +%H:%M)" > "$L"
        echo "tag $tag lean $lean path $P frames $NF" > "$D/meta.txt"
        shell0=$(systemctl --user is-active plasma-plasmashell.service 2> /dev/null)
        g0=$(gk); t0=$(date +%s)
        # A SCOPE, not a service (2026-12-01, the first runs): a service's processes are all killed when its main process
        # leaves, and that killed the lean session's watcher (setsid, but still in the unit), so the desktop shell was
        # never started again. A desktop shortcut's start has no such unit around it; a scope is the nearest form: it
        # ends when its last process has left, the watcher among them.
        env XDG_RUNTIME_DIR="/run/user/$(id -u)" WAYLAND_DISPLAY="$wl" BC5_LEAN="$lean" BC5_LOGS=1 BC5_TITLE_SCRIPT="$LA" KYTY_BC5_SAVEDATA_DIR="$D/save"             BC5_PLAY_LOG="$D/play.log" BC5_MOUNT_LOG="$D/mount.log" ANY448_PATH="$P" MANGOHUD=1             MANGOHUD_CONFIG="fps_only=1,alpha=0,background_alpha=0,autostart_log=1,log_interval=0,output_folder=$D/mh,log_duration=$TW"             systemd-run --user --scope --collect --unit="bc5-$tag" /usr/bin/bash -c 'ulimit -c 0; exec "$HOME/bc5-work/play-any.sh" "$ANY448_PATH"' > /dev/null 2>&1 &
        LP=$!
        fr=0; why=""
        while :; do
            el=$(( $(date +%s) - t0 ))
            F=$(ls -t "$D"/mh/*.csv 2> /dev/null | grep -v summary | head -1); fr=0; [ -n "$F" ] && fr=$(( $(wc -l < "$F") - 3 )); [ "$fr" -lt 0 ] && fr=0
            [ "$fr" -ge "$NF" ] && break
            [ "$(gk)" = "$g0" ] || { why="a GPU kernel line at $el s"; break; }
            [ "$el" -ge 20 ] && ! emu && { why="the emulator ended by itself at $el s"; break; }
            [ "$el" -ge "$TW" ] && { why="only $fr frames in $TW s"; break; }
            sleep 1
        done
        tf=$(( $(date +%s) - t0 ))
        # the end: the emulator is asked to stop; everything after is the launcher's own way out
        pkill -TERM '^kyty_emulator'; for _ in $(seq 1 40); do emu || break; sleep 0.5; done
        emu && { pkill -KILL '^kyty_emulator'; why="${why:+$why; }the emulator needed SIGKILL"; }
        for _ in $(seq 1 60); do kill -0 "$LP" 2> /dev/null || break; sleep 0.5; done
        left="yes"; kill -0 "$LP" 2> /dev/null && { left="NO (its process is still there after 30 s)"; why="${why:+$why; }play-any.sh did not leave"; }
        mounts=$(grep -c " $HOME/bc5-data/mnt/" /proc/mounts 2> /dev/null)
        for _ in $(seq 1 90); do shell1=$(systemctl --user is-active plasma-plasmashell.service 2> /dev/null); [ "$shell1" = "$shell0" ] && break; sleep 0.5; done # the watcher's restore: up to 45 s
        [ "$shell1" = "$shell0" ] || why="${why:+$why; }the desktop shell is $shell1, was $shell0"
        hdr=$(sed -n 1,40p "$D/play.log" 2> /dev/null | grep -acE "^(BC5_DIRECT_(LAZY|EAGER)_NAMES|SHADPS4_SYSMODULES_PACK_DIR|BC5_DIRECT_FLIP_DEFER)=")
        [ "${hdr:-0}" = 0 ] || why="${why:+$why; }the settings the launcher read hold a title-specific word"
        grep -aq "^== .* emulator .*; a " "$D/play.log" 2> /dev/null || why="${why:+$why; }the log's header is not the one script's"
        g1=$(gk); [ "$g1" = "$g0" ] || why="${why:+$why; }GPU lines $g0 -> $g1"
        : > "$L"
        echo "== $tag: lean $lean, $(sed -n 's/^== .* emulator .*; a \(.*\)$/a \1/p' "$D/play.log" 2> /dev/null | head -1): $fr frames after $tf s; play-any.sh left: $left; game mounts left: $mounts; shell $shell0 -> $shell1; $(grep -a "^== .* exit" "$D/play.log" 2> /dev/null | tail -1); GPU lines $g0 -> $g1; ${why:-clean}"
        grep -a "Error\|TextureCache\|GPU FAULT" "$D/play.log" 2> /dev/null | tail -2 | cut -c1-200
        [ -z "$why" ] || bad=$((bad + 1))
        [ "$g1" = "$g0" ] || { say "a GPU line: no further run (R55)"; exit 1; }
        sleep 8
    done
done
say "end: $i start(s), $bad not clean"
[ "$bad" = 0 ]
