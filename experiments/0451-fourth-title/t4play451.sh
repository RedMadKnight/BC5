#!/usr/bin/env bash
# BC5 exp 0451 (tag tp451): the maintainer's test shortcut for the fourth title (his order of 2026-12-05: "add title 4
# so I can start it from the normal or the lean build"). One shortcut; it asks normal or lean, then starts the title
# straight from its package on the NAS through play-title.sh (the same script the two BC5 shortcuts reach, his settings
# file bc5-run.env, his live saves), with the private build of exp 0451 pinned by md5 below: kit u1 (the shared build)
# + el451 (the EOP-flip stall past CONTINUE, BC5_0451_EF_LABEL) + ea451 (add-ons from the real content,
# BC5_0451_NPEA_REAL) + fr451 v2 (a deferred flip waits for room, never dropped, BC5_0451_FLIP_ROOM) + fg451 (the title's
# EOP flip call waits while 16 flips are in flight, BC5_0451_FLIP_GATE); build u4 since 2026-12-05 12:00 (t4z from
# 09:55, t4x before). No word is set here: all four are on in the build (no fs451; the nm451 catcher is off).
# Refuses (with a message) when an emulator runs, BOX-LOCK is held, a binary is not the pinned one, or this boot's
# kernel log has a GPU timeout or reset line (reboot first). Holds BOX-LOCK ("maintainer plays") while he plays.
# No time bound, no kill. Lean: the Plasma shell is stopped for the play by his lean-session.sh, as the lean shortcut does.
#   DRY=1 t4play451.sh [normal|lean]   print what it would start; start nothing, take no lock
set -u
D=$HOME/bc5-work/exp0451/play
PIN_N=a9b07f16; PIN_L=1bf925c8
PKG=/var/mnt/nas-bc5/the-title.pkg; LOCK=$HOME/bc5-work/BOX-LOCK; NAME="BC5 test: czwarty tytuł"
G='page fault|ring .* timeout|reset (failed|succeeded)|GPU reset'
LS=$HOME/bc5-work/lean-session.sh; LEAN_STOPPED=0
# 12-05 10:45 (the top's report of his failed lean start): in lean the desktop shell is started again BEFORE any
# message, or the message has no shell to show on and he sees only a cursor.
say() { [ "$LEAN_STOPPED" = 1 ] && { /usr/bin/bash "$LS" restore $$ > /dev/null 2>&1; LEAN_STOPPED=0; }; echo "$*"; command -v notify-send > /dev/null 2>&1 && notify-send -u critical "$NAME" "$*" 2> /dev/null; command -v kdialog > /dev/null 2>&1 && [ "${DRY:-0}" != 1 ] && kdialog --title "$NAME" --sorry "$*" 2> /dev/null; true; }
MODE=${1:-}
if [ -z "$MODE" ]; then
  MODE=$(kdialog --title "$NAME" --menu "Którą kompilacją uruchomić czwarty tytuł?" normal "zwykła (z pomiarami i logiem)" lean "lean (bez pomiarów)" 2> /dev/null) || exit 0
fi
case "$MODE" in normal) LEAN=0; PIN=$PIN_N ;; lean) LEAN=1; PIN=$PIN_L ;; *) say "Nieznany wybór: $MODE"; exit 2 ;; esac
BIN=$D/$MODE/kyty_emulator.$PIN
[ "$(md5sum < "$BIN" 2> /dev/null | cut -c1-8)" = "$PIN" ] || { say "Kompilacja testowa nie jest tą właściwą ($PIN), więc gra nie wystartowała; daj znać sesji BC5."; exit 1; }
[ -s "$PKG" ] || { say "Nie widzę pakietu gry na NAS ($PKG); czy udział NAS jest podłączony?"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then
  echo "DRY: $MODE binary $BIN ($PIN ok); package $PKG; emulator running: $(pgrep -c '^kyty_emulator'); BOX-LOCK: $(head -c 120 "$LOCK" 2> /dev/null || echo empty); GPU lines this boot: $(journalctl -k -b --no-pager | grep -cE "$G")"
  echo "DRY: exec: systemd-run --user --wait --collect --unit=bc5-0451-play-<time> env BC5_MOUNT_DISK_CACHE_FLOOR_MIB=61440 BC5_PKG=$PKG BC5_LEAN=$LEAN BC5_EMU=$BIN bash $HOME/bc5-work/play-title.sh"
  exit 0
fi
pgrep "^kyty_emulator" > /dev/null && { say "Emulator już działa; zamknij go i uruchom skrót ponownie."; exit 1; }
[ -s "$LOCK" ] && { say "Box jest zajęty (test sesji: $(head -c 80 "$LOCK")); spróbuj później."; exit 1; }
[ "$(journalctl -k -b --no-pager | grep -cE "$G")" = 0 ] || { say "Po błędzie GPU w tym uruchomieniu systemu trzeba zrestartować box przed kolejną grą."; exit 1; }
# 12-05 10:45: a package mount left dead by an earlier run (its bc5-mount killed without an unmount: "transport
# endpoint is not connected") made the emulator end at once. play-title.sh's own check (mountpoint -q) cannot stat
# such an endpoint and misses it. Here the kernel's mount table is read instead: a mount at the package mountpoint
# with no bc5-mount process, or whose param.json does not read within 5 s, is unmounted lazily before the start.
M=$HOME/bc5-data/mnt/pkg-play; Mr=$(realpath -m "$(dirname "$M")")/$(basename "$M")
if grep -qs " $Mr fuse" /proc/mounts || grep -qs " $M fuse" /proc/mounts; then
  if ! pgrep -x bc5-mount > /dev/null || ! timeout 5 test -s "$M/sce_sys/param.json"; then
    fusermount3 -u -z "$M" 2> /dev/null || fusermount3 -u -z "$Mr" 2> /dev/null
    grep -qs " $Mr fuse" /proc/mounts && { say "Stare, martwe podłączenie pakietu ($M) nie dało się odłączyć, więc gra nie wystartowała; daj znać sesji BC5."; exit 1; }
  fi
fi
if [ "$LEAN" = 1 ] && [ -x "$LS" ]; then
  /usr/bin/bash "$LS" stop $$; [ $? = 3 ] && { say "Inna sesja lean już trwa; zamknij ją i uruchom skrót ponownie."; exit 1; }
  LEAN_STOPPED=1
fi
echo "exp0451 $(date '+%F %T') maintainer plays the fourth title ($MODE, t4play451.sh)" > "$LOCK"
trap ': > "$LOCK"' EXIT
wl=$(ls -1 "/run/user/$(id -u)/" 2> /dev/null | grep -m1 -E '^wayland-[0-9]+$'); wl=${wl:-wayland-0}
systemd-run --user --wait --collect --unit="bc5-0451-play-$(date +%H%M%S)" --setenv=WAYLAND_DISPLAY="$wl" --setenv=XDG_RUNTIME_DIR="/run/user/$(id -u)" \
  /usr/bin/env BC5_MOUNT_DISK_CACHE_FLOOR_MIB=61440 BC5_PKG="$PKG" BC5_LEAN="$LEAN" BC5_LOGS=1 BC5_EMU="$BIN" /usr/bin/bash "$HOME/bc5-work/play-title.sh" > /dev/null 2>&1
rc=$?
[ "$rc" = 0 ] || say "Emulator zakończył grę sam (kod $rc). Log: ~/bc5-work/play-$([ "$LEAN" = 1 ] && echo lean-)last.log; daj znać sesji BC5."
