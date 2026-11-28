#!/usr/bin/env bash
# BC5 exp 0439 (tag ex113, 11-27): close the emulator's window the way a click on its close button does: KWin's own
# closeWindow() on the window whose process is the emulator (a KWin script loaded over D-Bus; the client gets the
# compositor's close request, SDL turns it into its quit event). No signal is sent.
#   wclose439.sh <pid>    exit 0 when KWin ran the script, 1 otherwise
set -u
P=${1:?pid}
export DBUS_SESSION_BUS_ADDRESS=${DBUS_SESSION_BUS_ADDRESS:-unix:path=/run/user/$(id -u)/bus}
Q=$(command -v qdbus-qt6 || command -v qdbus) || { echo "wclose439: no qdbus"; exit 1; }
J=$(mktemp --suffix=.js)
cat > "$J" << EOF
const ws = workspace.windowList ? workspace.windowList() : workspace.clientList();
for (let i = 0; i < ws.length; i++) {
    if (ws[i].pid === $P) { ws[i].closeWindow(); }
}
EOF
N=wclose439-$$
id=$("$Q" org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript "$J" "$N" 2> /dev/null) || { rm -f "$J"; echo "wclose439: loadScript failed"; exit 1; }
"$Q" org.kde.KWin "/Scripting/Script$id" org.kde.kwin.Script.run > /dev/null 2>&1 || "$Q" org.kde.KWin "/$id" org.kde.kwin.Script.run > /dev/null 2>&1
sleep 1
"$Q" org.kde.KWin /Scripting org.kde.kwin.Scripting.unloadScript "$N" > /dev/null 2>&1
rm -f "$J"
echo "wclose439: closeWindow asked for pid $P (script $id)"
