#!/usr/bin/bash
# BC5 exp 0448 (tag play448): install the play session without the Plasma desktop (DESIGN.md). Run with sudo from
# the maintainer's account (SUDO_USER is the user it is for). Undo: sudo bash undo.sh
set -eu
[ "$(id -u)" = 0 ] || { echo "run it with sudo: sudo bash $0"; exit 1; }
U=${SUDO_USER:?run it with sudo from the user the play session is for}
H=$(getent passwd "$U" | cut -d: -f6)
K="$(cd "$(dirname "$0")" && pwd)"
command -v gamescope > /dev/null || { echo "gamescope is not installed"; exit 1; }
# the login manager finds sessions in $dir/wayland-sessions for each dir of its XDG_DATA_DIRS (Qt's GenericDataLocation;
# unset or empty: /usr/local/share:/usr/share)
P=$(systemctl show -p MainPID --value plasmalogin.service 2> /dev/null)
{ [ -n "$P" ] && [ "$P" != 0 ] && [ -r "/proc/$P/environ" ]; } || { echo "plasmalogin.service has no readable main process: not installing"; exit 1; }
X=$(tr '\0' '\n' < "/proc/$P/environ" | sed -n 's/^XDG_DATA_DIRS=//p')
[ -n "$X" ] || X=/usr/local/share:/usr/share
case ":$X:" in
  *:/usr/local/share:* | *:/usr/local/share/:*) ;;
  *) echo "plasmalogin's XDG_DATA_DIRS=$X lacks /usr/local/share: the session would not be found; not installing"; exit 1 ;;
esac
C=/etc/plasmalogin.conf.d/90-bc5-autologin.conf
grep -q '^Session=plasma$' "$C" || { echo "$C does not say Session=plasma: not installing over an unknown state"; exit 1; }
D=$(sudo -u "$U" xdg-user-dir DESKTOP 2> /dev/null || echo "$H/Desktop")
mapfile -t SC < <(grep -lE '^Exec=.*play-any\.sh' "$D"/*.desktop 2> /dev/null)
[ "${#SC[@]}" = 2 ] || { echo "expected 2 shortcuts running play-any.sh in $D, found ${#SC[@]}"; exit 1; }
B="$H/bc5-work/trash-play448-$(date +%Y%m%d-%H%M%S)/pulpit"
sudo -u "$U" mkdir -p "$B"
MAN="$H/bc5-work/play448-installed.txt"
: > "$MAN"
chown "$U": "$MAN"
# the root files
install -m 755 -o root -g root "$K/bc5-session-select" /usr/local/bin/bc5-session-select
install -m 755 -o root -g root "$K/bc5-play-session" /usr/local/bin/bc5-play-session
install -d -m 755 /usr/local/share/wayland-sessions
install -m 644 -o root -g root "$K/bc5play.desktop" /usr/local/share/wayland-sessions/bc5play.desktop
S=/etc/sudoers.d/bc5-session-select
printf '%s\n' "# BC5 exp 0448 (tag play448): the play session's switch, two exact commands" \
  "$U ALL=(root) NOPASSWD: /usr/local/bin/bc5-session-select plasma, /usr/local/bin/bc5-session-select bc5play" > "$S.tmp"
chmod 440 "$S.tmp"
visudo -cf "$S.tmp" > /dev/null || { rm -f "$S.tmp"; echo "the sudoers line does not check: nothing installed beyond /usr/local"; exit 1; }
mv -f "$S.tmp" "$S"
printf '%s\n' "# BC5 exp 0448 (tag play448): log in again after a logout (no greeter). The session file lives in" \
  "# /usr/local/share/wayland-sessions, which the login manager reads by default (its strings; preflight.sh)." \
  "[Autologin]" "Relogin=true" > /etc/plasmalogin.conf.d/91-bc5-play.conf
chmod 644 /etc/plasmalogin.conf.d/91-bc5-play.conf
# the Plasma fallback at boot: whatever a play left behind, the first login after a boot is Plasma
F=/etc/systemd/system/bc5-play-fallback.service
printf '%s\n' "# BC5 exp 0448 (tag play448): every boot logs in to Plasma, whatever autologin session a play left" \
  "[Unit]" "Description=BC5 play448: autologin session back to plasma before the login manager" \
  "Before=plasmalogin.service" "" "[Service]" "Type=oneshot" "ExecStart=/usr/local/bin/bc5-session-select plasma" "" \
  "[Install]" "WantedBy=multi-user.target" > "$F"
chmod 644 "$F"
systemctl daemon-reload
systemctl enable bc5-play-fallback.service
# the session file must be where the login manager looks
seen=0
IFS=: read -ra XD <<< "$X"
for d in "${XD[@]}"; do [ -f "${d%/}/wayland-sessions/bc5play.desktop" ] && seen=1; done
[ "$seen" = 1 ] || { echo "bc5play.desktop is not in any XDG_DATA_DIRS dir ($X): run undo.sh"; exit 1; }
# the user's files
install -m 755 -o "$U" -g "$(id -gn "$U")" "$K/play-switch.sh" "$H/bc5-work/play-switch.sh"
for f in "${SC[@]}"; do
  cp -a "$f" "$B/"
  if grep -qE '^Exec=.*BC5_LEAN=1' "$f"; then M=lean; else M=normal; fi
  sed -i "s#^Exec=.*#Exec=/usr/bin/bash $H/bc5-work/play-switch.sh $M#" "$f"
  printf 'shortcut\t%s\t%s\t%s\n' "$f" "$M" "$B/$(basename "$f")" >> "$MAN" # tab-separated: the names have spaces
done
printf 'root\t%s\n' /usr/local/bin/bc5-session-select /usr/local/bin/bc5-play-session /usr/local/share/wayland-sessions/bc5play.desktop "$S" /etc/plasmalogin.conf.d/91-bc5-play.conf "$F" >> "$MAN"
printf 'user\t%s\n' "$H/bc5-work/play-switch.sh" >> "$MAN"
echo "installed; the shortcuts now run play-switch.sh (backups in $B); manifest $MAN"
echo "first test: from the Plasma session, bash $H/bc5-work/play-switch.sh lean"
