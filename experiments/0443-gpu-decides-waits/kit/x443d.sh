#!/usr/bin/env bash
# BC5 exp 0443 section 33.46, the box slot x443d, as the user, inside lockrun443.sh:
#   bash kit/lockrun443.sh x443d "dpy443 build + list" bash kit/x443d.sh OUTDIR
# 1. find wayland-scanner, the protocol XMLs and wayland-client.h (the host first, then the toolchain sysroot);
# 2. generate the client headers and private code of xdg-shell, presentation-time, linux-dmabuf-v1 and viewporter; build dpy443;
# 3. its list mode (no --show: nothing on screen, no GPU work), only when no emulator runs.
set -u
export LC_ALL=C
E=${X443_E:-$HOME/bc5-work/exp0443}   # X443_E: another base (the display slot's own copy, dpyslot443.sh)
O=${1:?OUTDIR}
mkdir -p "$O" || exit 1
if [ "${X443D_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit" && cp "$E/kit/x443d.sh" "$E/kit/dpy443.c" "$O/kit/" || exit 1
    chmod -R a-w "$O/kit"
    md5sum "$O"/kit/* > "$O/kit.md5"
    X443D_FROZEN=1 exec bash "$O/kit/x443d.sh" "$O"
fi
K=$O/kit
S=$HOME/bc5-toolchain/sysroot-0097b8a0adb4
echo "== 1. tools $(date +%T)"
WS=$(command -v wayland-scanner || true)
[ -z "$WS" ] && [ -x "$S/usr/bin/wayland-scanner" ] && WS=$S/usr/bin/wayland-scanner
P=""
# the host has no wayland-protocols package; the newest installed GNOME Platform flatpak runtime carries the upstream
# tree read-only (Qt6's copy has linux-dmabuf only at v3, without the v4 feedback); every XML used is listed with md5
FP=$(ls -d /var/lib/flatpak/runtime/org.gnome.Platform/x86_64/*/*/files/share/wayland-protocols 2>/dev/null | sort -V | tail -1)
for d in /usr/share/wayland-protocols "$S/usr/share/wayland-protocols" "$FP" /usr/share/qt6/wayland/protocols; do
    [ -n "$d" ] || continue
    [ -f "$d/stable/xdg-shell/xdg-shell.xml" ] || [ -f "$d/xdg-shell/xdg-shell.xml" ] && { P=$d; break; }
done
H=""
for d in /usr/include "$S/usr/include"; do [ -f "$d/wayland-client.h" ] && { H=$d; break; }; done
L=$(ls /usr/lib64/libwayland-client.so.0 2>/dev/null || true)
echo "wayland-scanner: ${WS:-MISSING}; protocols: ${P:-MISSING}; wayland-client.h: ${H:-MISSING}; libwayland-client: ${L:-MISSING}"
[ -n "$P" ] && { cat "$P/../pkgconfig/wayland-protocols.pc" 2>/dev/null | grep -i version; ls "$P/staging" 2>/dev/null | tr '\n' ' '; echo; }
rpm -q wayland-protocols-devel libwayland-client kwin 2>/dev/null
[ -n "$WS" ] && [ -n "$P" ] && [ -n "$H" ] && [ -n "$L" ] || { echo "REFUSED: a build input is missing (above)"; exit 2; }
echo "== 2. build $(date +%T)"
G=$O/gen; mkdir -p "$G"
pick() { for c in "$@"; do [ -f "$P/$c" ] && { echo "$P/$c"; return; }; done; }
for b in xdg-shell presentation-time linux-dmabuf-unstable-v1 viewporter; do
    case $b in
        xdg-shell) f=$(pick stable/xdg-shell/xdg-shell.xml xdg-shell/xdg-shell.xml) ;;
        presentation-time) f=$(pick stable/presentation-time/presentation-time.xml presentation-time/presentation-time.xml) ;;
        viewporter) f=$(pick stable/viewporter/viewporter.xml viewporter/viewporter.xml) ;;
        linux-dmabuf-unstable-v1) f=$(pick stable/linux-dmabuf/linux-dmabuf-v1.xml unstable/linux-dmabuf/linux-dmabuf-unstable-v1.xml linux-dmabuf/linux-dmabuf-unstable-v1.xml) ;;
    esac
    [ -n "$f" ] || { echo "REFUSED: no XML for $b under $P"; exit 2; }
    "$WS" client-header "$f" "$G/$b-client-protocol.h" && "$WS" private-code "$f" "$G/$b-protocol.c" || exit 2
    echo "$(md5sum "$f") $(grep -o '<interface name="[a-z_0-9]*" version="[0-9]*"' "$f" | head -3 | tr '\n' ' ')"
done
I=$S/usr/include/libdrm
gcc -O2 -Wall -Wextra -std=gnu11 -I"$G" -isystem "$H" -isystem "$I" -o "$O/dpy443" "$K/dpy443.c" "$G"/*-protocol.c \
    "$L" /usr/lib64/libdrm_amdgpu.so.1 -lm > "$O/build.txt" 2>&1
rc=$?; cat "$O/build.txt"; echo "dpy443 gcc rc $rc"; [ "$rc" -eq 0 ] || exit 2
md5sum "$K/dpy443.c" "$O/dpy443"
echo "== 3. list $(date +%T)"
if pgrep -x kyty_emulator > /dev/null 2>&1 || ps -eo comm | grep -qx kyty_emulator; then
    echo "an emulator runs: list skipped"
else
    "$O/dpy443" > "$O/list.txt" 2>&1; echo "dpy443 list rc $?"
    grep -vE "^dpy443:   tranche" "$O/list.txt"
    echo "scanout entries: $(grep -c "^dpy443:   tranche [0-9]* SCANOUT" "$O/list.txt"), all entries: $(grep -c "^dpy443:   tranche" "$O/list.txt")"
fi
echo "== done $(date +%T)"
