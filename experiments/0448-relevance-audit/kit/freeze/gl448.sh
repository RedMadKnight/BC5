#!/usr/bin/env bash
# BC5 exp 0448 (tag gl448), 2026-12-01: the picture of the third title, his old test shortcut against the shared build,
# one arm per call, the same save copy, screenshots at fixed times (FR448-RESULT-AND-NEXT.md section 15).
#   GL448_ARM=old     exactly what his test shortcut t3fix0439.sh (exp 0439, tag fx439) ran: the private priv113 LEAN build
#                     (pinned 1fcd9d27), exp 0439's play439.sh, the shortcut's words (LAYOUT_WORDS + FIX_WORDS, copied
#                     verbatim below), and his settings file AS IT WAS (GL448_OLD_ENV: the copy of bc5-run.env before
#                     2026-12-01 13:25, md5 e5030475, with BC5_DIRECT_FLIP_DEFER=1 and the heap-name lists; the EOP flip
#                     of priv113 works only with FLIP_DEFER on). Differences from the shortcut, all for safety: a COPY of
#                     his save (play439.sh's "cd ~/bc5-work" replaced by the run's own directory; its logs into the run's
#                     directory), a time bound, no BOX-LOCK text of exp 0439.
#   GL448_ARM=shared  the shared build (bake 0448d) through the title-free launchers (play-any.sh -> play-title.sh), his
#                     current settings file, the same save copy (as fr448.sh does it), no word.
#   GL448_EMU=<binary> (shared arm only): run THAT binary (a private build's lean or normal kyty_emulator) through the same
#                     installed launchers (play-any.sh -> play-title.sh, BC5_EMU), on either module; GL448_WORDS="A=1 B=0"
#                     words for this run only (an A/B switch), written in meta.txt.
#   Both lean by default (GL448_LEAN=1; the old shortcut was lean). No pad input: the picture of his save's scene.
#   Shots: spectacle (the session's Wayland and D-Bus, one at a time, 10 s bound) at GL448_SHOTS seconds after the
#   emulator is up (default "20 40 60 75 90 105 120 140 160 180 200 220"), named by the time they were taken; a shot that
#   times out is listed. Everything of a run (save copy, shots, logs) under ~/bc5-data/priv/gl448/<arm>-<hhmmss>/ (mode 700).
#   GL448_SECS (default 240): the run's length; then SIGTERM.
#   DRY=1: every check and the derived launcher, the exec line printed; nothing started.
# Refuses: an emulator runs, BOX-LOCK is held, a GPU kernel line on this boot (R55), the pinned binary is not there, the old
# settings file is not the pinned one (GL448_OLD_ENV_ANY=1 overrides) or holds a save-root word, the save copy differs.
set -u
ulimit -c 0
W=$HOME/bc5-work; E39=$W/exp0439; K=$E39/k439; ANY=$W/play-any.sh; TITLE=$W/play-title.sh; L=$W/BOX-LOCK; LS=$W/lean-session.sh
ARM=${GL448_ARM:-}; LEAN=${GL448_LEAN:-1}; SECS=${GL448_SECS:-240}; DRY=${DRY:-0}
SHOTS=${GL448_SHOTS:-"20 40 60 75 90 105 120 140 160 180 200 220"}
PIN=1fcd9d27; OBIN=$K/lean/kyty_emulator.$PIN; OPLAY=$K/play439.sh; OENVPIN=e5030475
say() { echo "gl448: $(date '+%T') $*"; }
stop() { say "STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
emu() { pgrep '^kyty_emulator' > /dev/null; }
sum() { (cd "$1" && find . -type f -exec md5sum {} + | sort -k2 | md5sum | cut -c1-16); }
case "$ARM" in old | shared) ;; *) stop "GL448_ARM is old or shared" ;; esac
EMUBIN=${GL448_EMU:-}; WORDS=${GL448_WORDS:-}
[ -z "$EMUBIN" ] || { [ "$ARM" = shared ] && [ -x "$EMUBIN" ]; } || stop "GL448_EMU needs GL448_ARM=shared and an executable binary ($EMUBIN)"
for w in $WORDS; do case "$w" in [A-Z]*=*) ;; *) stop "GL448_WORDS holds $w, not NAME=value" ;; esac; done
[ -z "$WORDS" ] || [ "$ARM" = shared ] || stop "GL448_WORDS is for the shared arm"
case "$LEAN" in 0 | 1) ;; *) stop "GL448_LEAN is 0 or 1" ;; esac
. "$HOME/bc5-data/priv/titles.env" 2> /dev/null || stop "no ~/bc5-data/priv/titles.env (T3: the third title's id, private)"
[ -n "${T3:-}" ] || stop "titles.env gives no T3"
GAME=$(cat "$E39/t3-game-dir.txt" 2> /dev/null); [ -d "$GAME" ] || stop "no third-title folder ($E39/t3-game-dir.txt)"
SRC=${GL448_SAVE_SRC:-$W/_SaveData/$T3}; [ -d "$SRC" ] || stop "no save folder $SRC (GL448_SAVE_SRC names another)"
if [ "$DRY" != 1 ]; then
    emu && stop "an emulator runs"
    [ -s "$L" ] && stop "the box lock is held: $(head -c 160 "$L")"
    [ "$(gk)" = 0 ] || stop "GPU kernel lines on this boot already (R55)"
fi
command -v spectacle > /dev/null || stop "no spectacle"
# ---- the old shortcut's words, verbatim from t3fix0439.sh (md5 of the kit's copy 99cf9c53, lines 33-38) ----
DIR=$GAME
FIX_WORDS="BC5_0439_REPLAY_HOST_ONLY=1"
LAYOUT_WORDS="BC5_0443_PIN=1 BC5_0439_XQ_GFX=1 BC5_0439_XQ_ACB=1 BC5_0439_XQ_RING=1 BC5_0439_RR_RECORD=1 BC5_0439_LABEL_UC=0
BC5_0439_EOP_FLIP=1 BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_0439_VA_DEFER=3 BC5_0439_REL_MEM=0 BC5_0439_PASS_CONTEXT_CONTROL=1
BC5_0439_SERIAL=c BC5_0439_PIECE_WAITS=1 BC5_DIRECT_DCC_PRESENT=2 BC5_DIRECT_AGC_EOP_IDENT=1 BC5_DIRECT_IB_CHAIN=1
BC5_DIRECT_IB_CHAIN_FLAT=1 BC5_DIRECT_FLAT_APERTURE=1 BC5_DIRECT_FLAT_APERTURE_PIECES=1 BC5_DIRECT_TIMEOUT_PROBE=1
BC5_DIRECT_UMR_ON_TIMEOUT=1 BC5_GUARD_LEDGER=1 BC5_SYSMODULES_PACK_DIR=$DIR/fakelib"
if [ "$ARM" = old ]; then
    [ -x "$OBIN" ] && [ "$(m8 "$OBIN")" = "$PIN" ] || stop "the old shortcut's build $OBIN is not there or not $PIN"
    [ -f "$OPLAY" ] || stop "no $OPLAY"
    OENV=${GL448_OLD_ENV:-}; [ -r "$OENV" ] || stop "GL448_OLD_ENV must name the copy of his settings file before 12-01 13:25 (md5 $OENVPIN)"
    [ "$(m8 "$OENV")" = "$OENVPIN" ] || [ "${GL448_OLD_ENV_ANY:-0}" = 1 ] || stop "$OENV is $(m8 "$OENV"), not $OENVPIN (GL448_OLD_ENV_ANY=1 to take it anyway)"
    grep -v '^[[:space:]]*#' "$OENV" | grep -qE 'SAVEDATA|^[[:space:]]*cd ' && stop "$OENV names a save root: refused (his saves)"
fi
tag=$ARM-$(date +%H%M%S); P=$HOME/bc5-data/priv/gl448; D=$P/$tag; [ -e "$D" ] && stop "$D exists already"
mkdir -p "$D/wd/_SaveData" "$D/shots" && chmod 700 "$P" "$D" || exit 1
S0=$(sum "$SRC"); cp -a "$SRC" "$D/wd/_SaveData/" && chmod -R u+w "$D/wd/_SaveData/$(basename "$SRC")" || stop "the save copy failed"
[ "$(sum "$D/wd/_SaveData/$(basename "$SRC")")" = "$S0" ] || stop "the copy does not read as the original"
[ -d "$W/exp0447/wda-links" ] && find "$W/exp0447/wda-links" -mindepth 1 -maxdepth 1 -type l ! -name _SaveData ! -name '_SaveData-*' -exec cp -P -t "$D/wd" {} +
wl=$(ls -1 "/run/user/$(id -u)/" 2> /dev/null | grep -m1 -E '^wayland-[0-9]+$'); wl=${wl:-wayland-0}
if [ "$ARM" = old ]; then
    LA=$D/play439-gl.sh # play439.sh with the run's directory in place of ~/bc5-work and its logs in the run's directory
    sed -e "s#^cd ~/bc5-work\$#cd $D/wd  \# exp 0448 gl448: the run's own working directory (a copy of his save)#" \
        -e "s#~/bc5-work/play-#$D/play-#g" "$OPLAY" > "$LA"
    n=$(diff "$OPLAY" "$LA" | grep -c '^>'); bash -n "$LA" && chmod +x "$LA" || stop "the derived play439.sh does not parse"
    grep -q "^cd $D/wd " "$LA" && ! grep -qE '^cd ~/bc5-work|~/bc5-work/play-(last|lean-last|mount|pkg-mount)\.log' "$LA" || stop "the derived play439.sh still points at ~/bc5-work ($n lines changed)"
    # shellcheck disable=SC2086
    CMDV="env BC5_GAME_DIR=<game> P439_BIN=$OBIN BC5_LEAN=$LEAN BC5_LOGS=1 BC5_RUN_ENV=$OENV WAYLAND_DISPLAY=$wl $(echo $LAYOUT_WORDS $FIX_WORDS) $LA <game> (as t3fix0439.sh)"
else
    LA=$D/play-title-gl.sh
    sed -e "s#^cd ~/bc5-work\$#cd $D/wd  \# exp 0448 gl448: the run's own working directory#" "$TITLE" > "$LA"
    [ "$(diff "$TITLE" "$LA" | grep -c '^>')" = 1 ] && bash -n "$LA" && chmod +x "$LA" || stop "the derived title script is not one line changed"
    CMDV="env WAYLAND_DISPLAY=$wl BC5_LEAN=$LEAN BC5_LOGS=1 BC5_TITLE_SCRIPT=$LA KYTY_BC5_SAVEDATA_DIR=$D/wd/_SaveData BC5_PLAY_LOG=$D/play.log BC5_MOUNT_LOG=$D/mount.log $ANY <game> (as fr448.sh)"
fi
{ echo "tag $tag arm $ARM lean $LEAN secs $SECS shots [$SHOTS] emu ${EMUBIN:-(installed)} $([ -n "$EMUBIN" ] && md5sum < "$EMUBIN" | cut -c1-8) words [$WORDS]"; echo "boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8) kernel $(uname -r) compute_pin $(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null || echo none)"
  echo "save $SRC checksum $S0 (copied)"; echo "exec: $CMDV"; } > "$D/meta.txt"
say "run $tag in $D; launcher $LA"
if [ "$DRY" = 1 ]; then cat "$D/meta.txt"; say "dry: nothing started"; exit 0; fi
shot() { env XDG_RUNTIME_DIR="/run/user/$(id -u)" WAYLAND_DISPLAY="$wl" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u)/bus" timeout 10 spectacle -b -n -f -o "$1" > /dev/null 2>&1; }
echo "exp0448 $(date '+%F %T') exp0448 gl448: the picture comparison, run $tag, until $(date -d "+$((SECS / 60 + 2)) min" +%H:%M)" > "$L"
LEANED=0
trap '[ "$LEANED" = 1 ] && /usr/bin/bash "$LS" restore $$ > /dev/null 2>&1; grep -q "gl448" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
if [ "$ARM" = old ] && [ "$LEAN" = 1 ] && [ -x "$LS" ]; then /usr/bin/bash "$LS" stop $$ > /dev/null 2>&1 && LEANED=1; fi # as t3fix0439.sh: the lean session
g0=$(gk); f0=$(ls -1 "$HOME/bc5-data/captures/faults" 2> /dev/null | wc -l)
if [ "$ARM" = old ]; then # as t3fix0439.sh's exec, with the derived play439.sh and the old settings file
    # shellcheck disable=SC2086
    systemd-run --user --scope --collect --unit="bc5-gl448-$tag" /usr/bin/bash -c 'ulimit -c 0; l=$1; d=$2; shift 2; exec env "$@" "$l" "$d"'         _ "$LA" "$DIR" BC5_GAME_DIR="$DIR" P439_BIN="$OBIN" BC5_LEAN="$LEAN" BC5_LOGS=1 BC5_RUN_ENV="$OENV" WAYLAND_DISPLAY="$wl" XDG_RUNTIME_DIR="/run/user/$(id -u)" $LAYOUT_WORDS $FIX_WORDS > "$D/launcher.out" 2>&1 &
else # as fr448.sh's exec, without its input file and hold
    # shellcheck disable=SC2086
    env $WORDS ${EMUBIN:+BC5_EMU=$EMUBIN} XDG_RUNTIME_DIR="/run/user/$(id -u)" WAYLAND_DISPLAY="$wl" BC5_LEAN="$LEAN" BC5_LOGS=1 BC5_TITLE_SCRIPT="$LA" KYTY_BC5_SAVEDATA_DIR="$D/wd/_SaveData" BC5_PLAY_LOG="$D/play.log" BC5_MOUNT_LOG="$D/mount.log" GL448_PATH="$GAME"         systemd-run --user --scope --collect --unit="bc5-gl448-$tag" /usr/bin/bash -c 'ulimit -c 0; exec "$HOME/bc5-work/play-any.sh" "$GL448_PATH"' > "$D/launcher.out" 2>&1 &
fi
LP=$!
for _ in $(seq 1 120); do emu && break; sleep 0.5; done
emu || stop "the emulator did not start (see $D)"
t0=$(date +%s); why=""; taken=""; lost=""
for s in $SHOTS; do
    while [ $(( $(date +%s) - t0 )) -lt "$s" ]; do emu || break 2; sleep 0.5; done
    el=$(( $(date +%s) - t0 )); f=$D/shots/$ARM-t$(printf %03d "$el").png
    if shot "$f" && [ -s "$f" ]; then taken="$taken $el"; else lost="$lost $el"; fi
    [ "$(gk)" = "$g0" ] || { why="a GPU kernel line at $el s"; break; }
done
while [ -z "$why" ] && [ $(( $(date +%s) - t0 )) -lt "$SECS" ]; do emu || { why="the emulator ended by itself at $(( $(date +%s) - t0 )) s"; break; }; sleep 1; done
emu || [ -n "$why" ] || why="the emulator ended by itself"
pkill -TERM '^kyty_emulator'; for _ in $(seq 1 40); do emu || break; sleep 0.5; done
emu && { pkill -KILL '^kyty_emulator'; why="${why:+$why; }the emulator needed SIGKILL"; }
for _ in $(seq 1 60); do kill -0 "$LP" 2> /dev/null || break; sleep 0.5; done
S1=$(sum "$SRC")
say "== $tag: ${why:-ran to $SECS s}; shots taken at [$taken ] s, timed out at [$lost ] s; GPU lines $g0 -> $(gk); faults $f0 -> $(ls -1 "$HOME/bc5-data/captures/faults" 2> /dev/null | wc -l); shots in $D/shots" | tee -a "$D/meta.txt"
say "his save: the original reads $S1, before $S0: $([ "$S1" = "$S0" ] && echo UNCHANGED || echo "CHANGED: STOP AND LOOK")" | tee -a "$D/meta.txt"
