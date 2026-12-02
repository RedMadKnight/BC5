#!/usr/bin/env bash
# BC5 exp 0448 (tag fr448), 2026-12-01: ONE run to reproduce the whole-box freeze of 14:12:42 that day.
# What happened (the top session's report): the third title on the lean build, from the maintainer's shortcut and his
# save; he held the pad's touchpad button; the journal ends 5 s after the first touchpad line with no kernel line and no
# shutdown; the hardware watchdog rebooted the box. Lean keeps no log, so nothing was recorded.
# This run: the NORMAL build (it logs), the third title from its installed folder through the installed play-any.sh,
# a COPY of his save, and a scripted hold of the touchpad BUTTON as the pad state (KYTY_BC5_INPUT_CMD: "hold touchpad",
# later "release touchpad"; controller.cpp, the command file's own format). Everything the run writes is synced to the
# disk once a second, and is meant to be streamed off the box as well (the lines to start on the laptop are printed).
# WHAT THIS RUN CAN AND CANNOT SHOW. In the emulator a touchpad click reaches the pad state only (window.cpp maps the
# pad's touchpad button and its Create button to the same pad bit; touch points are not forwarded; no menu, capture or
# restart is bound to it: read 2026-12-01). The scripted hold therefore tests the TITLE's reaction to the button. It
# does NOT test what the host does with the real pad's touchpad: the journal's lines at the freeze were libinput's, i.e.
# the desktop saw the pad's touchpad as a pointing device, and a click on it is a mouse button for the compositor and
# for the emulator's window (window.cpp forwards mouse buttons to the emulator's own menu layer). If this run does not
# freeze, that host path is the suspect, and it needs the real pad (or an injected pointer event) to test.
# HIS SAVE IS NOT TOUCHED: FR448_SAVE_SRC (default ~/bc5-work/_SaveData/<the third title's id>, the build's default save
# root) is COPIED into the run's working directory; the save memory goes there too (KYTY_BC5_SAVEDATA_DIR); the
# original's checksum over every file is printed before and after, and a difference is said loudly.
#   bash fr448.sh            the run
#   FR448_DRY=1 bash fr448.sh   every check, the directories, the save copy and its checksums; starts nothing
# FR448_HOLD_AT (s after the emulator's start, default 50: he pressed 52 s in), FR448_HOLD_S (default 15),
# FR448_SECS (default 120), FR448_LEAN=1 (the lean build, as his run was: it keeps no fps lines, so the hold comes at
# FR448_HOLD_AT without the "is presenting" test).
# For the freeze test build (kit/freeze/mkfz448.py, one arm per run; the arms in FR448-RESULT-AND-NEXT.md section 8):
#   FR448_EMU=<binary>     the emulator binary for this run (default: the shared one the launcher picks); for the test
#                          build its NORMAL binary from d/privfz448 (or its lean one with FR448_LEAN=1)
#   FR448_WORDS="A=1 B=2"  words given to the emulator for this run only (the arm's switch); written in meta.txt
#   FR448_READER=1         arm D: as in run 2, read amdgpu_fence_info every 100 ms as root (sudo -n) on the box for the
#                          whole run, into fences.log beside the run (nothing else of run 2's diagnostics)
#   FR448_READER_FILE=name arm E (with FR448_READER=1): the same root loop at 100 ms on DRM's "name" file in the same
#                          debugfs directory, which calls nothing in amdgpu: the loop without the fence processing
#                          (FR448-RESULT-AND-NEXT.md section 9)
# ONE RUN PER BOOT: a second start on the same boot is refused (FR448_AGAIN=1 overrides, the top session's call).
# Refuses on a GPU kernel line of this boot (R55), with an emulator or one of our units running, with the box lock held.
set -u
ulimit -c 0
W=$HOME/bc5-work; X=$W/exp0448; A=$X/fr; L=$W/BOX-LOCK; ANY=$W/play-any.sh; TITLE=$W/play-title.sh
HOLD_AT=${FR448_HOLD_AT:-50}; HOLD_S=${FR448_HOLD_S:-15}; SECS=${FR448_SECS:-120}; LEAN=${FR448_LEAN:-0}; DRY=${FR448_DRY:-0}
say() { echo "fr448: $(date '+%T') $*"; }
stop() { say "STOP: $*"; exit 1; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
emu() { pgrep '^kyty_emulator' > /dev/null; }
sum() { (cd "$1" && find . -type f -exec md5sum {} + | sort -k2 | md5sum | cut -c1-16); } # one checksum over every file
. "$HOME/bc5-data/priv/titles.env" 2> /dev/null || stop "no ~/bc5-data/priv/titles.env (T3: the third title's id, private)"
[ -n "${T3:-}" ] || stop "titles.env gives no T3"
GAME=$(cat "$W/exp0439/t3-game-dir.txt" 2> /dev/null); [ -d "$GAME" ] || stop "no third-title folder ($W/exp0439/t3-game-dir.txt)"
SRC=${FR448_SAVE_SRC:-$W/_SaveData/$T3}; [ -d "$SRC" ] || stop "no save folder at the default save root for that title (FR448_SAVE_SRC names another)"
[ -x "$ANY" ] && [ -f "$TITLE" ] && grep -q 'play-title.sh' "$ANY" || stop "the title-free launchers are not installed"
BOOT=$(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8)
mkdir -p "$A" || exit 1
[ "$DRY" = 1 ] || [ "${FR448_AGAIN:-0}" = 1 ] || ! grep -qsx "$BOOT" "$A"/*/boot.txt 2> /dev/null || stop "a run of this boot exists already: one run per boot (FR448_AGAIN=1 is the top session's call)"
if [ "$DRY" != 1 ]; then
    [ "$(gk)" = 0 ] || stop "GPU kernel lines on this boot already (R55)"
    emu && stop "an emulator runs"
    systemctl --user list-units --no-legend --plain --state=active 'bc5-za-*' 'bc5-zs-*' 'bc5-any-*' 'bc5-fr-*' 'x448*' 2> /dev/null | grep -v "^x448fr\." | grep -q . && stop "another unit of ours is active"
    [ -s "$L" ] && stop "the box lock is held: $(head -c 160 "$L")"
fi
EMUBIN=${FR448_EMU:-}; WORDS=${FR448_WORDS:-}; READER=${FR448_READER:-0}
[ -z "$EMUBIN" ] || [ -x "$EMUBIN" ] || stop "FR448_EMU is not an executable: $EMUBIN"
for w in $WORDS; do case "$w" in [A-Z]*=*) ;; *) stop "FR448_WORDS holds $w, not NAME=value" ;; esac; done
[ "$READER" = 1 ] && { sudo -n true 2> /dev/null || stop "FR448_READER=1 needs sudo -n (the top session's)"; }
RFILE=${FR448_READER_FILE:-amdgpu_fence_info}
case "$RFILE" in amdgpu_fence_info | name) ;; *) stop "FR448_READER_FILE is amdgpu_fence_info or name, not $RFILE" ;; esac
[ "$RFILE" = name ] && [ "$READER" != 1 ] && stop "FR448_READER_FILE=name needs FR448_READER=1"
tag=fr-$(date +%H%M%S); D=$A/$tag; [ -e "$D" ] && stop "$D exists already"
mkdir -p "$D/wd/_SaveData" || exit 1
[ "$DRY" = 1 ] || echo "$BOOT" > "$D/boot.txt"
echo "tag $tag emu ${EMUBIN:-(shared)} lean $LEAN words [$WORDS] reader $READER $RFILE hold_at $HOLD_AT hold_s $HOLD_S" > "$D/meta.txt" # a dry check is not a run of this boot
# ---- what would keep a record of a hard freeze, as it is now ----
say "the box before the run: boot $BOOT; sysrq $(cat /proc/sys/kernel/sysrq 2> /dev/null); panic_on_oops $(cat /proc/sys/kernel/panic_on_oops 2> /dev/null); pstore entries $(ls -1 /sys/fs/pstore 2> /dev/null | wc -l); runtime watchdog $(systemctl show -p RuntimeWatchdogUSec --value 2> /dev/null); bc5-gpu-watch $(systemctl is-active bc5-gpu-watch.service 2> /dev/null); the hang dump $(ls -1 /usr/local/bin/bc5-gpu-hang-dump 2> /dev/null | wc -l) (1: installed); MemAvailable $(awk '/^MemAvailable:/{printf "%.2f GiB", $2/1048576}' /proc/meminfo)"
# ---- his save: a copy, and the original's checksum ----
S0=$(sum "$SRC"); say "the save folder: $(find "$SRC" -type f | wc -l) files, checksum $S0 (the original, before)"
cp -a "$SRC" "$D/wd/_SaveData/" && chmod -R u+w "$D/wd/_SaveData/$(basename "$SRC")" || stop "the save copy failed"
[ "$(sum "$D/wd/_SaveData/$(basename "$SRC")")" = "$S0" ] || stop "the copy does not read as the original"
[ -d "$W/exp0447/wda-links" ] && find "$W/exp0447/wda-links" -mindepth 1 -maxdepth 1 -type l ! -name _SaveData ! -name '_SaveData-*' -exec cp -P -t "$D/wd" {} +
LA=$D/play-title-fr.sh
sed -e "s#^cd ~/bc5-work\$#cd $D/wd  \# exp 0448 fr448: the run's own working directory#" "$TITLE" > "$LA"
[ "$(diff "$TITLE" "$LA" | grep -c '^>')" = 1 ] && bash -n "$LA" && chmod +x "$LA" || stop "the derived title script is not one line changed"
CMD=$D/input.cmd; : > "$CMD"; EV=$D/events.log; : > "$EV"
ln -sfn "$D" "$A/latest"
say "the run's directory $D (also $A/latest): the regular saves in wd/_SaveData/$(basename "$SRC") (the copy), the save memory there too; launcher $LA"
say "ON THE LAPTOP, before the start, in two terminals (they are the record if the box freezes):"
say "  ssh bc250 'sudo dmesg -w' | tee fr448-dmesg-$tag.log"
say "  ssh bc250 'tail -n +1 -F ~/bc5-work/exp0448/fr/latest/events.log ~/bc5-work/exp0448/fr/latest/mem.log ~/bc5-work/exp0448/fr/latest/play.log' | tee fr448-run-$tag.log"
if [ "$DRY" = 1 ]; then
    S1=$(sum "$SRC"); say "dry: nothing started; the original save reads $S1 ($([ "$S1" = "$S0" ] && echo unchanged || echo CHANGED))"
    exit 0
fi
[ "${FR448_NOWAIT:-0}" = 1 ] || { say "starting in 20 s (time to start the two streams)"; sleep 20; }
wl=$(ls -1 "/run/user/$(id -u)/" 2> /dev/null | grep -m1 -E '^wayland-[0-9]+$'); wl=${wl:-wayland-0}
KP=""; SP=""; RP=""
trap '[ -n "$KP" ] && kill "$KP" 2> /dev/null; [ -n "$SP" ] && kill "$SP" 2> /dev/null; [ -n "$RP" ] && sudo -n kill "$RP" 2> /dev/null; grep -q "fr448" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
echo "exp0448 $(date '+%F %T') exp0448 fr448: the freeze reproduction, run $tag, until $(date -d "+$((SECS / 60 + 2)) min" +%H:%M)" > "$L"
ev() { echo "$(date '+%T.%N' | cut -c1-12) $*" >> "$EV"; }
# the kernel's lines into the run's directory as they come, and everything synced to the disk once a second
( journalctl -k -f -n 0 -o short-precise >> "$D/kernel.log" 2>&1 ) & KP=$!
( while :; do
      echo "$(date '+%T') $(awk '/^MemAvailable:/{a=$2} /^Shmem:/{s=$2} END{print a, s}' /proc/meminfo) $(cat /sys/class/drm/card*/device/mem_info_gtt_used 2> /dev/null | head -1) $(awk '/^full/{sub("total=", "", $5); print $5}' /proc/pressure/memory 2> /dev/null) $(cut -d' ' -f1-3 /proc/loadavg)" >> "$D/mem.log"
      sync -f "$D" 2> /dev/null || sync
      sleep 1
  done ) & SP=$!
if [ "$READER" = 1 ]; then # arm D: run 2's fence-info reader, alone; arm E: the same loop on DRM's "name" file
    FI=$(sudo -n sh -c 'ls -d /sys/kernel/debug/dri/*/amdgpu_fence_info 2> /dev/null | head -1')
    [ -n "$FI" ] || stop "no amdgpu_fence_info in debugfs"
    PAT="^--- ring|Last signaled|Last emitted"
    if [ "$RFILE" = name ]; then # the same directory, a file of DRM's core that calls nothing in amdgpu
        FI=${FI%/amdgpu_fence_info}/name; PAT=.
        sudo -n test -r "$FI" || stop "no $FI"
    fi
    sudo -n sh -c 'while :; do printf "%s " "$(date +%T.%N | cut -c1-12)"; grep -E "$2" "$1" | tr -s " " | tr "\n" " "; echo; sleep 0.1; done' _ "$FI" "$PAT" >> "$D/fences.log" 2>&1 & RP=$!
    ev "reader: $FI every 0.1 s as root"
fi
g0=$(gk); f0=$(ls -1 "$HOME/bc5-data/captures/faults" 2> /dev/null | wc -l)
ev "start: lean $LEAN, hold at $HOLD_AT s for $HOLD_S s, $SECS s in all; emu ${EMUBIN:-(shared)}; words [$WORDS]; reader $READER"
# shellcheck disable=SC2086
env $WORDS ${EMUBIN:+BC5_EMU=$EMUBIN} XDG_RUNTIME_DIR="/run/user/$(id -u)" WAYLAND_DISPLAY="$wl" BC5_LEAN="$LEAN" BC5_LOGS=1 BC5_TITLE_SCRIPT="$LA" KYTY_BC5_SAVEDATA_DIR="$D/wd/_SaveData" KYTY_BC5_INPUT_CMD="$CMD" BC5_PLAY_LOG="$D/play.log" BC5_MOUNT_LOG="$D/mount.log" FR448_PATH="$GAME" systemd-run --user --scope --collect --unit="bc5-$tag" /usr/bin/bash -c 'ulimit -c 0; exec "$HOME/bc5-work/play-any.sh" "$FR448_PATH"' > /dev/null 2>&1 &
LP=$!
for _ in $(seq 1 120); do emu && break; sleep 0.5; done
emu || { ev "the emulator did not start"; stop "the emulator did not start (see $D/play.log)"; }
t0=$(date +%s); held=""; rel=""; why=""
ev "the emulator is up"
while :; do
    el=$(( $(date +%s) - t0 ))
    emu || { why="the emulator ended by itself at $el s"; break; }
    [ "$(gk)" = "$g0" ] || { why="a GPU kernel line at $el s"; break; }
    if [ -z "$held" ] && [ "$el" -ge "$HOLD_AT" ]; then
        pres=$(grep -ac "fps counter: t " "$D/play.log" 2> /dev/null)
        if [ "$LEAN" = 1 ] || [ "${pres:-0}" -ge 5 ]; then
            ev "HOLD touchpad (the title has printed ${pres:-0} frame-counter lines)"; sync -f "$D" 2> /dev/null
            echo "hold touchpad" >> "$CMD"; held=$el
        elif [ "$el" -ge $((HOLD_AT + 60)) ]; then why="the title was not presenting 60 s after the hold time: no hold was sent"; break
        fi
    fi
    if [ -n "$held" ] && [ -z "$rel" ] && [ "$el" -ge $((held + HOLD_S)) ]; then ev "RELEASE touchpad"; echo "release touchpad" >> "$CMD"; rel=$el; fi
    [ "$el" -ge "$SECS" ] && break
    sleep 1
done
ev "the end of the run's loop: ${why:-the time is up}; the input file's lines done: $(cat "$CMD.done" 2> /dev/null || echo none)"
pkill -TERM '^kyty_emulator'; for _ in $(seq 1 40); do emu || break; sleep 0.5; done
emu && { pkill -KILL '^kyty_emulator'; why="${why:+$why; }the emulator needed SIGKILL"; }
for _ in $(seq 1 60); do kill -0 "$LP" 2> /dev/null || break; sleep 0.5; done
sync -f "$D" 2> /dev/null
S1=$(sum "$SRC")
say "== $tag: lean $LEAN; hold at ${held:-never} s, release at ${rel:-never} s; ${why:-ran to $SECS s}; $(grep -a "^== .* exit" "$D/play.log" 2> /dev/null | tail -1); GPU lines $g0 -> $(gk); faults $f0 -> $(ls -1 "$HOME/bc5-data/captures/faults" 2> /dev/null | wc -l); kernel lines kept $(wc -l < "$D/kernel.log" 2> /dev/null)"
say "his save: the original reads $S1, before $S0: $([ "$S1" = "$S0" ] && echo UNCHANGED || echo "CHANGED: STOP AND LOOK")"
say "the box did not freeze in this run; if it had, the laptop's two logs and $D (synced each second) are the record. No second run on this boot."
