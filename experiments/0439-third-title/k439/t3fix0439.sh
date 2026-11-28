#!/usr/bin/env bash
# BC5 exp 0439 (tag fx439, 11-27): the maintainer's test shortcut for the third title with the stall and timestamp fix
# (priv113 lean; priv112 before 11-27 17:08), at the maintainer's request through the top session. It does what "BC5 emulator (lean)" does for this title
# (play-any.sh -> the title's script with BC5_GAME_DIR, on the host, the lean session, his settings file bc5-run.env,
# his live saves: the same working directory, no KYTY_BC5_SAVEDATA_DIR), but with:
#   - the private priv112 LEAN build (pinned by md5 below; no diagnostics compiled in; the fault record stays);
#   - the layout words of exp 0439's lean measurements (the same words on stock and on the ten-ring module: the
#     emulator decides by p443_pinned at run time);
#   - the fix: TS_KEEP (the build's default: the GPU's own timestamps are never overwritten from the CPU) and
#     FIX_WORDS below (BC5_0439_REPLAY_HOST_ONLY=1 if its stock proof held).
# No time bound, no kill, no watchdog: only the emulator's own fault path ends a play (a record in
# ~/bc5-data/captures/faults/<time>/). Nothing here arms a module, reboots or calls sudo.
# Refuses (with a message) when an emulator runs, BOX-LOCK is held, the binary is not the pinned one, or this boot's
# kernel log has a GPU timeout or reset line (R55: reboot first). Holds BOX-LOCK ("maintainer plays") while he plays.
#   DRY=1 t3fix0439.sh   print the exec line and the environment it would pass; start nothing, take no lock
# 11-27 night (tag sb439): the desktop shell first. lean-session.sh's watcher starts the shell again only when this
# launcher's process is gone, and this launcher used to wait on its dialog first: the dialog came over a desktop with
# no panel, behind the game's last frame. Now the launcher itself calls lean-session.sh's restore (his script,
# unchanged: "restore <owner pid>" with its own pid, the owner's token) right after the game ends, before the black
# box's trim, before any dialog and before any wait, on every ending: exit 0, exit code, fault record, the game killed
# by a signal, this launcher killed (TERM, INT, HUP), and any refusal after the shell was stopped. Then the dialog is
# raised (a KWin script activates it and keeps it above). The watcher later finds the session taken and ends.
#   T3_STANDIN=1 with T3_E, T3_LOCK, T3_FAULTS, T3_LEAN_SESSION, T3_KDIALOG, T3_NOTIFY, T3_RUN, T3_BB, T3_RAISE: the
#   stand-in dry run (stub programs; the checks of the game folder, the binary, a running emulator and the gate skipped)
set -u
ST=${T3_STANDIN:-0}
E=${T3_E:-$HOME/bc5-work/exp0439}; K=$E/k439
PIN=1fcd9d27; BIN=$K/lean/kyty_emulator.$PIN
DIR=$(cat "$E/t3-game-dir.txt" 2> /dev/null); LOCK=${T3_LOCK:-$HOME/bc5-work/BOX-LOCK}; NAME="BC5 test: poprawka 0439"
FAULTS=${T3_FAULTS:-$HOME/bc5-data/captures/faults}
LS=${T3_LEAN_SESSION:-$HOME/bc5-work/lean-session.sh}; KD=${T3_KDIALOG:-kdialog}; NS=${T3_NOTIFY:-notify-send}
RUN=${T3_RUN:-systemd-run}; RAISE=${T3_RAISE:-raise}
FIX_WORDS="BC5_0439_REPLAY_HOST_ONLY=1"
LAYOUT_WORDS="BC5_0443_PIN=1 BC5_0439_XQ_GFX=1 BC5_0439_XQ_ACB=1 BC5_0439_XQ_RING=1 BC5_0439_RR_RECORD=1 BC5_0439_LABEL_UC=0
BC5_0439_EOP_FLIP=1 BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_0439_VA_DEFER=3 BC5_0439_REL_MEM=0 BC5_0439_PASS_CONTEXT_CONTROL=1
BC5_0439_SERIAL=c BC5_0439_PIECE_WAITS=1 BC5_DIRECT_DCC_PRESENT=2 BC5_DIRECT_AGC_EOP_IDENT=1 BC5_DIRECT_IB_CHAIN=1
BC5_DIRECT_IB_CHAIN_FLAT=1 BC5_DIRECT_FLAT_APERTURE=1 BC5_DIRECT_FLAT_APERTURE_PIECES=1 BC5_DIRECT_TIMEOUT_PROBE=1
BC5_DIRECT_UMR_ON_TIMEOUT=1 BC5_GUARD_LEDGER=1 BC5_SYSMODULES_PACK_DIR=$DIR/fakelib"
LEAN=0; BACK=0
# The shell back, once: lean-session.sh restore with this launcher's pid (the session's owner), then up to 15 s for the
# notifications service the shell brings (so the message below is shown); nothing waits before the restore.
shell_back() {
    [ "$LEAN" = 1 ] && [ "$BACK" = 0 ] || return 0
    BACK=1
    /usr/bin/bash "$LS" restore $$ > /dev/null 2>&1; echo "shell_back: restore rc $?" >> "${META:-/dev/null}"
    command -v busctl > /dev/null 2>&1 || return 0
    for _ in $(seq 1 30); do busctl --user status org.freedesktop.Notifications > /dev/null 2>&1 && return 0; sleep 0.5; done
}
# Raise the dialog with pid $1: a KWin script (as wclose439.sh: loadScript over D-Bus) activates its window and keeps it
# above; tried at 1 s and 3 s (the window may come late). No qdbus: nothing (the dialog still shows).
raise() {
    local q j n id t
    q=$(command -v qdbus-qt6 || command -v qdbus) || return 0
    for t in 1 2; do
        sleep "$t"; kill -0 "$1" 2> /dev/null || return 0
        j=$(mktemp --suffix=.js) || return 0; n=t3raise-$$-$t
        printf '%s\n' "const ws = workspace.windowList ? workspace.windowList() : workspace.clientList();" \
            "for (let i = 0; i < ws.length; i++) { if (ws[i].pid === $1) { ws[i].keepAbove = true; ws[i].minimized = false;" \
            "  if ('activeWindow' in workspace) { workspace.activeWindow = ws[i]; } else { workspace.activeClient = ws[i]; } } }" > "$j"
        id=$("$q" org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript "$j" "$n" 2> /dev/null) && {
            "$q" org.kde.KWin "/Scripting/Script$id" org.kde.kwin.Script.run > /dev/null 2>&1 || "$q" org.kde.KWin "/$id" org.kde.kwin.Script.run > /dev/null 2>&1
            sleep 0.3; "$q" org.kde.KWin /Scripting org.kde.kwin.Scripting.unloadScript "$n" > /dev/null 2>&1; }
        rm -f "$j"
    done
}
# A message: the shell first, then the notification, then the dialog, raised, and only then the wait for his click.
tell() {
    local kp rp
    shell_back
    command -v "$NS" > /dev/null 2>&1 && "$NS" -u critical "$NAME" "$*" 2> /dev/null
    command -v "$KD" > /dev/null 2>&1 || return 0
    "$KD" --title "$NAME" --sorry "$*" 2> /dev/null & kp=$!
    "$RAISE" "$kp" & rp=$!
    wait "$kp"; kill "$rp" 2> /dev/null; wait "$rp" 2> /dev/null; true
}
say() { echo "$*"; if [ "${DRY:-0}" = 1 ]; then command -v "$NS" > /dev/null 2>&1 && "$NS" -u critical "$NAME" "$*" 2> /dev/null; true; else tell "$*"; fi; }
# who holds BOX-LOCK, in plain words (its text: "<who> <date> <time> <what> ... until HH:MM")
lock_words() { local t u w; t=$(head -c 400 "$LOCK" 2> /dev/null); u=$(printf '%s' "$t" | grep -o 'until [0-9][0-9]:[0-9][0-9]' | tail -1 | cut -c7-); w=$(printf '%s' "$t" | awk '{print $1}')
    if [ -n "$u" ]; then echo "trwa test sesji $w do $u"; else echo "trwa test sesji $w"; fi; }
if [ "$ST" = 1 ]; then DIR=${DIR:-/standin/game}; g="gate: stand-in"; wl=wayland-0; pinned=standin; missing=""; else
[ -n "$DIR" ] && [ -s "$DIR/sce_sys/param.json" ] || { say "Nie mogę odczytać folderu gry ($DIR), więc gra nie wystartowała; daj znać sesji BC5."; exit 1; }
[ "$(md5sum < "$BIN" 2> /dev/null | cut -c1-8)" = "$PIN" ] || { say "Kompilacja testowa nie jest tą właściwą ($PIN), więc gra nie wystartowała; daj znać sesji BC5."; exit 1; }
if [ "${DRY:-0}" = 1 ]; then busy_now="emulator running: $(pgrep -c '^kyty_emulator'); BOX-LOCK: $(head -c 120 "$LOCK" 2> /dev/null || echo empty) (a real start refuses on either)"; else
pgrep "^kyty_emulator" > /dev/null && { say "Emulator już działa; zamknij go i uruchom skrót ponownie."; exit 1; }
[ -s "$LOCK" ] && { say "Box jest zajęty ($(lock_words)); spróbuj później."; exit 1; }
fi
g=$(bash "$K/gate439.sh" 2>&1) || { say "Po błędzie GPU w tym uruchomieniu systemu trzeba zrestartować box przed kolejną grą."; exit 1; }
wl=$(ls -1 "/run/user/$(id -u)/" 2> /dev/null | grep -m1 -E '^wayland-[0-9]+$'); wl=${wl:-wayland-0}
pinned=$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null || echo absent)
SF=$K/.binary-words-$PIN.txt; [ -s "$SF" ] || strings -n 6 "$BIN" > "$SF"
missing=$(for w in $(echo $LAYOUT_WORDS $FIX_WORDS | tr ' ' '\n' | grep -o '^\(KYTY_\)\?BC5_[A-Z0-9_]*'); do grep -qxF "$w" "$SF" || grep -q "\${$w" "$K/play439.sh" || echo -n "$w "; done)
fi
if [ "${DRY:-0}" = 1 ]; then
    echo "DRY: binary $BIN ($PIN ok); game folder $DIR; ${busy_now:-}; $g; compute_pin $pinned; WAYLAND_DISPLAY=$wl"
    echo "DRY: words the binary does not carry: ${missing:-none}"
    echo "DRY: lean session: /usr/bin/bash $LS stop <this pid> (his script, unchanged); at the end, before anything else: /usr/bin/bash $LS restore <this pid>"
    echo "DRY: lock: bash $E/e0439.sh lock \"maintainer plays the third title (fix 0439)\"; unlock at the end"
    echo "DRY: exec: systemd-run --user --wait --collect --unit=bc5-0439-fix-<time> --setenv=WAYLAND_DISPLAY=$wl --setenv=XDG_RUNTIME_DIR=/run/user/$(id -u) /usr/bin/bash -c 'ulimit -c 0; exec env <ENV> $K/play439.sh $DIR'"
    echo "DRY: ENV = BC5_GAME_DIR=$DIR P439_BIN=$BIN BC5_LEAN=1 WAYLAND_DISPLAY=$wl $(echo $LAYOUT_WORDS $FIX_WORDS)"
    echo "DRY: black box: BB_PARENT=<this pid> setsid bash $K/bb439.sh $E/runs/fix-<time> (blackbox.txt once a second, kernel-follow.txt per kernel line, both fsynced; the last 600 lines kept at the end)"
    echo "DRY: play439.sh then reads $HOME/bc5-work/bc5-run.env (his settings), cd ~/bc5-work (his live saves), and runs:"
    echo "DRY:   $BIN --game $DIR --printf-direction Silent --shader-log-direction Silent --command-buffer-dump false <PLAY_ARGS of bc5-run.env>"
    exit 0
fi
# every way out after the stop brings the shell back first (EXIT), a signal to this launcher too (then EXIT unlocks)
LOCKED=0; trap 'shell_back; [ "$LOCKED" = 1 ] && bash "$E/e0439.sh" unlock > /dev/null 2>&1' EXIT
sig() { echo "end $(date '+%F %T') launcher got SIG$1" >> "${META:-/dev/null}"; shell_back; exit 1; }
trap 'sig TERM' TERM; trap 'sig INT' INT; trap 'sig HUP' HUP
if [ -x "$LS" ]; then /usr/bin/bash "$LS" stop $$; lr=$?; [ "$lr" = 3 ] && { say "Inna sesja lean już trwa; zamknij ją i uruchom skrót ponownie."; exit 1; }; [ "$lr" = 0 ] && LEAN=1; fi
bash "$E/e0439.sh" lock "maintainer plays the third title (fix 0439)" > /dev/null 2>&1
grep -q '^exp0439 ' "$LOCK" || { say "Box jest zajęty ($(lock_words)); spróbuj później."; exit 1; }
LOCKED=1
tag=fix-$(date +%m%d-%H%M%S)
f0=$(ls -1t "$FAULTS" 2> /dev/null | head -1)
mkdir -p "$E/runs/$tag"; META=$E/runs/$tag/meta.txt
BC5_BB=${T3_BB:-$K/bb439.sh} # 11-27 night (tag bb439): the black box, outside the emulator: blackbox.txt and kernel-follow.txt, fsynced
[ -x "$BC5_BB" ] || [ -f "$BC5_BB" ] && { BB_PARENT=$$ setsid bash "$BC5_BB" "$E/runs/$tag" > /dev/null 2>&1 & BBP=$!; }
{ echo "tag $tag (the maintainer plays, t3fix0439.sh) start $(date '+%F %T')"; echo "binary $BIN"; echo "kernel $(uname -r); compute_pin $pinned; WAYLAND_DISPLAY=$wl"; echo "words: $(echo $LAYOUT_WORDS $FIX_WORDS)"; } > "$META"
# In the background with a wait, so a signal to this launcher is taken at once (a foreground child defers the trap).
# shellcheck disable=SC2086
"$RUN" --user --wait --collect --unit="bc5-0439-$tag" --setenv=WAYLAND_DISPLAY="$wl" --setenv=XDG_RUNTIME_DIR="/run/user/$(id -u)" \
    /usr/bin/bash -c 'ulimit -c 0; l=$1; d=$2; shift 2; exec env "$@" "$l" "$d"' \
    _ "$K/play439.sh" "$DIR" BC5_GAME_DIR="$DIR" P439_BIN="$BIN" BC5_LEAN=1 WAYLAND_DISPLAY="$wl" $LAYOUT_WORDS $FIX_WORDS > /dev/null 2>&1 &
wait $!; rc=$?
shell_back # the shell first: before the trim, the dialog and every wait
[ -n "${BBP:-}" ] && { kill "$BBP" 2> /dev/null; sleep 1; for f in blackbox.txt kernel-follow.txt; do x=$E/runs/$tag/$f; [ -f "$x" ] && { tail -n 600 "$x" > "$x.t" && mv "$x.t" "$x"; }; done; } # bb439: the last 600 lines kept
f1=$(ls -1t "$FAULTS" 2> /dev/null | head -1)
if [ -n "$f1" ] && [ "$f1" != "$f0" ]; then
    echo "end $(date '+%F %T') rc $rc; fault record $FAULTS/$f1" >> "$META"
    tell "Emulator zakończył grę po błędzie GPU; zapis diagnostyczny jest w $FAULTS/$f1. Zrestartuj box przed kolejną grą."
else
    echo "end $(date '+%F %T') rc $rc; no new fault record" >> "$META"
    # rc 0: he closed the game (systemd-run --wait returns the unit's exit status); anything else: the emulator ended it
    # (an exit code, or a signal: systemd-run returns non-zero then too)
    if [ "$rc" != 0 ]; then
        tell "Emulator zakończył grę sam (kod $rc). To znany błąd w trakcie naprawy; można uruchomić grę ponownie."
    fi
fi
