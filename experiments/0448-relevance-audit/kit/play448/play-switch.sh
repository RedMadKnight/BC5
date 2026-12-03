#!/usr/bin/bash
# BC5 exp 0448 (tag play448): what the two desktop shortcuts run. Switches the next login to the bc5play session
# (gamescope, no desktop) and logs out of Plasma; the session returns to Plasma when the game exits.
# On any refusal it starts the game in the desktop, as before.
#   play-switch.sh lean|normal
MODE=${1:-normal}
case "$MODE" in lean) LEAN=1 ;; normal) LEAN=0 ;; *) echo "usage: $0 lean|normal" >&2; exit 2 ;; esac
say() { echo "$*"; command -v notify-send > /dev/null 2>&1 && notify-send "BC5" "$*" 2> /dev/null; }
in_desktop() { exec /usr/bin/env BC5_LEAN="$LEAN" /usr/bin/bash "$HOME/bc5-work/play-any.sh"; }
mkdir -p "$HOME/.config/bc5"
echo "$MODE" > "$HOME/.config/bc5/play-mode"
if ! sudo -n /usr/local/bin/bc5-session-select bc5play > /dev/null 2>&1; then
  rm -f "$HOME/.config/bc5/play-mode"
  say "the play session could not be selected: the game starts in the desktop"
  in_desktop
fi
do_logout() { # Plasma 6's logout without the dialog, through whichever D-Bus client is installed
  if command -v qdbus6 > /dev/null; then qdbus6 org.kde.Shutdown /Shutdown org.kde.Shutdown.logout
  elif command -v qdbus > /dev/null; then qdbus org.kde.Shutdown /Shutdown org.kde.Shutdown.logout
  elif command -v gdbus > /dev/null; then gdbus call --session --dest org.kde.Shutdown --object-path /Shutdown --method org.kde.Shutdown.logout
  elif command -v dbus-send > /dev/null; then dbus-send --session --print-reply --dest=org.kde.Shutdown /Shutdown org.kde.Shutdown.logout
  else return 1; fi
}
if do_logout > /dev/null 2>&1; then exit 0; fi
sudo -n /usr/local/bin/bc5-session-select plasma > /dev/null 2>&1
rm -f "$HOME/.config/bc5/play-mode"
say "the logout failed: the game starts in the desktop"
in_desktop
