#!/usr/bin/bash
# BC5 exp 0448 (tag play448): read-only checks before install.sh. Run as the maintainer's user in his Plasma session
# (over ssh through systemd-run --user for the session's D-Bus), then once with sudo for the root-only lines.
# Every line reads OK, WARN or FAIL; it changes nothing. It never runs plasmalogin itself (--example-config hangs).
ok() { echo "OK    $*"; }
warn() { echo "WARN  $*"; }
fail() { echo "FAIL  $*"; }
G=$(command -v gamescope)
[ -n "$G" ] && ok "gamescope: $G ($(gamescope --version 2>&1 | head -1))" || fail "gamescope is not installed"
PL=$(command -v plasmalogin || echo /usr/bin/plasmalogin)
if [ -f "$PL" ]; then
  strings "$PL" 2> /dev/null | grep -qx 'Relogin' && ok "plasmalogin knows Relogin (strings)" || fail "plasmalogin: no Relogin string: a logout would leave the greeter"
else
  fail "plasmalogin not found at $PL"
fi
# The login manager finds sessions through Qt's GenericDataLocation + "wayland-sessions", that is its XDG_DATA_DIRS
# (unset or empty: Qt's default /usr/local/share:/usr/share); no SessionDir key on the box (read 2026-12-02).
# The daemon's environ is root's to read.
P=$(systemctl show -p MainPID --value plasmalogin.service 2> /dev/null)
if [ -z "$P" ] || [ "$P" = 0 ]; then
  fail "plasmalogin.service has no main process: its XDG_DATA_DIRS cannot be read"
elif [ -r "/proc/$P/environ" ]; then
  X=$(tr '\0' '\n' < "/proc/$P/environ" | sed -n 's/^XDG_DATA_DIRS=//p')
  [ -n "$X" ] || X=/usr/local/share:/usr/share
  case ":$X:" in
    *:/usr/local/share:* | *:/usr/local/share/:*) ok "plasmalogin (pid $P) XDG_DATA_DIRS=$X: /usr/local/share/wayland-sessions is seen" ;;
    *) fail "plasmalogin (pid $P) XDG_DATA_DIRS=$X lacks /usr/local/share: the bc5play session would not be found" ;;
  esac
else
  echo "INFO  plasmalogin's XDG_DATA_DIRS (pid $P) is root's to read: the sudo run checks it"
fi
systemctl is-enabled plasmalogin.service > /dev/null 2>&1 && ok "plasmalogin.service is the display manager" || fail "plasmalogin.service is not enabled"
C=/etc/plasmalogin.conf.d/90-bc5-autologin.conf
[ -r "$C" ] && ok "autologin: $(grep -E '^(User|Session)=' "$C" | tr '\n' ' ')" || fail "no readable $C"
# the logout call: the first of these that is installed is what play-switch.sh uses
LO=""
for t in qdbus6 qdbus gdbus dbus-send; do command -v "$t" > /dev/null && { LO=$t; break; }; done
case "$LO" in
  qdbus6 | qdbus) "$LO" org.kde.Shutdown /Shutdown 2> /dev/null | grep -q 'logout' && ok "$LO: org.kde.Shutdown /Shutdown has logout" || fail "$LO: org.kde.Shutdown.logout not found" ;;
  gdbus) gdbus introspect --session --dest org.kde.Shutdown --object-path /Shutdown 2> /dev/null | grep -q 'logout' && ok "gdbus: org.kde.Shutdown /Shutdown has logout" || fail "gdbus: org.kde.Shutdown.logout not found (run inside the Plasma session's D-Bus)" ;;
  dbus-send) dbus-send --session --print-reply --dest=org.kde.Shutdown /Shutdown org.freedesktop.DBus.Introspectable.Introspect 2> /dev/null | grep -q 'name="logout"' && ok "dbus-send: org.kde.Shutdown /Shutdown has logout" || fail "dbus-send: org.kde.Shutdown.logout not found (run inside the Plasma session's D-Bus)" ;;
  *) fail "none of qdbus6, qdbus, gdbus, dbus-send is installed" ;;
esac
D=$(xdg-user-dir DESKTOP 2> /dev/null || echo "$HOME/Desktop")
mapfile -t SC < <(grep -lE '^Exec=.*play-any\.sh' "$D"/*.desktop 2> /dev/null)
if [ "${#SC[@]}" = 2 ]; then ok "two BC5 shortcuts in $D"; else fail "expected 2 shortcuts running play-any.sh in $D, found ${#SC[@]}"; fi
for f in "${SC[@]}"; do echo "      '$(basename "$f")': $(grep -m1 '^Exec=' "$f")"; done
[ -x "$HOME/bc5-work/play-any.sh" ] && ok "launcher $HOME/bc5-work/play-any.sh" || fail "no executable launcher in bc5-work"
for u in pipewire.socket pipewire-pulse.socket wireplumber.service; do
  s=$(systemctl --user is-enabled "$u" 2> /dev/null)
  case "$s" in enabled | static | indirect) ok "user unit $u: $s (starts in any session)" ;; *) warn "user unit $u: ${s:-unknown}" ;; esac
done
if [ "$(id -u)" = 0 ]; then
  [ -w /usr/local ] && ok "/usr/local is writable" || fail "/usr/local is not writable"
  [ -d /etc/sudoers.d ] && ok "/etc/sudoers.d exists" || fail "no /etc/sudoers.d"
else
  echo "INFO  run once more with sudo for the root-only lines"
fi
