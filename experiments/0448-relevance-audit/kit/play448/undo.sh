#!/usr/bin/bash
# BC5 exp 0448 (tag play448): undo install.sh. The shortcuts come back from their backups, the autologin is Plasma,
# the session, the switch, its sudoers line and the plasmalogin drop-in are removed. Run with sudo from the same user.
set -u
[ "$(id -u)" = 0 ] || { echo "run it with sudo: sudo bash $0"; exit 1; }
U=${SUDO_USER:?run it with sudo from the user it was installed for}
H=$(getent passwd "$U" | cut -d: -f6)
MAN="$H/bc5-work/play448-installed.txt"
C=/etc/plasmalogin.conf.d/90-bc5-autologin.conf
[ -f "$C" ] && sed -i 's/^Session=.*/Session=plasma/' "$C" && echo "autologin: Session=plasma"
if [ -f "$MAN" ]; then
  while IFS=$'\t' read -r kind a b c; do # tab-separated (the shortcut names have spaces)
    [ "$kind" = shortcut ] || continue
    [ -f "$c" ] && cp -a "$c" "$a" && echo "restored $a"
  done < "$MAN"
fi
systemctl disable bc5-play-fallback.service 2> /dev/null
rm -f /etc/systemd/system/bc5-play-fallback.service
systemctl daemon-reload
rm -f /usr/local/bin/bc5-play-session /usr/local/share/wayland-sessions/bc5play.desktop /etc/plasmalogin.conf.d/91-bc5-play.conf \
  /etc/sudoers.d/bc5-session-select /usr/local/bin/bc5-session-select "$H/bc5-work/play-switch.sh"
[ -f "$MAN" ] && mv -f "$MAN" "$MAN.undone"
echo "undone (the backups stay in $H/bc5-work/trash-play448-*/)"
