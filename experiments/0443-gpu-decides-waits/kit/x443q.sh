#!/usr/bin/env bash
# BC5 exp 0443 section 33.52, the box slot x443q, as the user, inside lockrun443.sh:
#   bash kit/lockrun443.sh x443q "display presenter build + list" bash kit/x443q.sh OUTDIR
# Builds ADR 0017's presenter (backend/src/display/) and its harness display-min on the host, as
# x443d.sh built dpy443:
# 1. find wayland-scanner, the protocol XMLs (the GNOME flatpak runtime's tree; the host has no
#    wayland-protocols package) and wayland-client.h (the host first, then the toolchain sysroot);
# 2. generate the client headers and private code of xdg-shell, presentation-time, linux-dmabuf-v1,
#    viewporter, linux-drm-syncobj-v1 and fifo-v1; compile the generated C with gcc, the class and
#    the harness with g++ -std=c++20 and the backend's warning set (-Werror off for this first
#    build: the warnings are printed and counted, the code was only syntax-checked on the laptop);
# 3. display-min's list mode (nothing on screen, no GPU work), only when no emulator runs.
# Sources: $E/kit/display/ holds a copy of backend/include/bc5/display, backend/src/display and
# backend/experiments/display-min (main.cpp), at the paths below.
set -u
export LC_ALL=C
E=${X443_E:-$HOME/bc5-work/exp0443}   # X443_E: another base (the display slot's own copy, dpyslot443.sh)
O=${1:?OUTDIR}
mkdir -p "$O" || exit 1
if [ "${X443Q_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit" && cp -r "$E/kit/x443q.sh" "$E/kit/display" "$O/kit/" || exit 1
    chmod -R a-w "$O/kit"
    (cd "$O/kit" && find . -type f | sort | xargs md5sum) > "$O/kit.md5"
    X443Q_FROZEN=1 exec bash "$O/kit/x443q.sh" "$O"
fi
K=$O/kit
D=$K/display
S=$HOME/bc5-toolchain/sysroot-0097b8a0adb4
for f in include/bc5/display/pacing.hpp include/bc5/display/frame_log.hpp include/bc5/display/wl_presenter.hpp \
         src/display/pacing.cpp src/display/frame_log.cpp src/display/wl_presenter.cpp experiments/display-min/main.cpp; do
    [ -f "$D/$f" ] || { echo "REFUSED: $D/$f missing"; exit 2; }
done
echo "== 1. tools $(date +%T)"
WS=$(command -v wayland-scanner || true)
[ -z "$WS" ] && [ -x "$S/usr/bin/wayland-scanner" ] && WS=$S/usr/bin/wayland-scanner
FP=$(ls -d /var/lib/flatpak/runtime/org.gnome.Platform/x86_64/*/*/files/share/wayland-protocols 2>/dev/null | sort -V | tail -1)
P=""
for d in /usr/share/wayland-protocols "$S/usr/share/wayland-protocols" "$FP"; do
    [ -n "$d" ] || continue
    [ -f "$d/stable/xdg-shell/xdg-shell.xml" ] && [ -f "$d/staging/fifo/fifo-v1.xml" ] && \
        [ -f "$d/staging/linux-drm-syncobj/linux-drm-syncobj-v1.xml" ] && { P=$d; break; }
done
H=""
for d in /usr/include "$S/usr/include"; do [ -f "$d/wayland-client.h" ] && { H=$d; break; }; done
L=$(ls /usr/lib64/libwayland-client.so.0 2>/dev/null || true)
CXX=$(command -v g++ || true)
echo "wayland-scanner: ${WS:-MISSING}; protocols: ${P:-MISSING}; wayland-client.h: ${H:-MISSING}; libwayland-client: ${L:-MISSING}; g++: ${CXX:-MISSING}"
[ -n "$CXX" ] && "$CXX" --version | head -1
[ -n "$WS" ] && [ -n "$P" ] && [ -n "$H" ] && [ -n "$L" ] && [ -n "$CXX" ] || { echo "REFUSED: a build input is missing (above)"; exit 2; }
echo "== 2. build $(date +%T)"
G=$O/gen; B=$O/obj; mkdir -p "$G" "$B"
for pair in xdg-shell=stable/xdg-shell/xdg-shell.xml presentation-time=stable/presentation-time/presentation-time.xml \
            viewporter=stable/viewporter/viewporter.xml linux-dmabuf-unstable-v1=stable/linux-dmabuf/linux-dmabuf-v1.xml \
            linux-drm-syncobj-v1=staging/linux-drm-syncobj/linux-drm-syncobj-v1.xml fifo-v1=staging/fifo/fifo-v1.xml; do
    b=${pair%%=*}; f=$P/${pair#*=}
    [ -f "$f" ] || { echo "REFUSED: no $f"; exit 2; }
    "$WS" client-header "$f" "$G/$b-client-protocol.h" && "$WS" private-code "$f" "$G/$b-protocol.c" || exit 2
    echo "$(md5sum "$f") $(grep -o '<interface name="[a-z_0-9]*" version="[0-9]*"' "$f" | head -3 | tr '\n' ' ')"
    gcc -O2 -w -c -isystem "$H" -o "$B/$b-protocol.o" "$G/$b-protocol.c" >> "$O/build.txt" 2>&1 || { cat "$O/build.txt"; exit 2; }
done
I=$S/usr/include/libdrm
W="-Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wsign-conversion"
rc=0
for c in src/display/pacing.cpp src/display/frame_log.cpp src/display/wl_presenter.cpp experiments/display-min/main.cpp; do
    o=$B/$(basename "$c" .cpp).o
    "$CXX" -std=c++20 -O2 $W -I"$D/include" -isystem "$G" -isystem "$H" -isystem "$S/usr/include" -isystem "$I" \
        -c -o "$o" "$D/$c" >> "$O/build.txt" 2>&1 || rc=1
done
[ "$rc" -eq 0 ] && "$CXX" -o "$O/display-min" "$B"/*.o "$L" /usr/lib64/libdrm_amdgpu.so.1 /usr/lib64/libdrm.so.2 -lpthread \
    >> "$O/build.txt" 2>&1 || rc=1
cat "$O/build.txt"
echo "display-min build rc $rc, warnings $(grep -c 'warning:' "$O/build.txt")"
[ "$rc" -eq 0 ] || exit 2
md5sum "$O/display-min"
echo "== 3. list $(date +%T)"
if ps -eo comm | grep -qx kyty_emulator; then
    echo "an emulator runs: list skipped"
else
    "$O/display-min" --format xb30 --modifier 0x0200000000801b02 > "$O/list.txt" 2>&1; echo "display-min list rc $?"
    cat "$O/list.txt"
fi
echo "== done $(date +%T)"
