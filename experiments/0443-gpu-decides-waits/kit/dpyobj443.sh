#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# BC5 exp 0443 section 33.58 (tag dpy443): the presenter's objects for the emulator's link (the direct-display test build).
# They are not in the backend archive (the archive keeps exactly its members; build0438.py replaces members only), and
# they talk to the emulator's units only through C functions (bc5/display/dpy0443.hpp), so no C++ type crosses between
# objects compiled apart. Compiled with the flags of the shared backend's own direct.cpp (its compdb entry: the same
# compiler, standard, optimisation, PIE and defines), plus the display headers and the Wayland protocol code, as
# x443q.sh builds the presenter for display-min.
#   bash dpyobj443.sh <display dir> <out dir>
#   <display dir> holds include/bc5/display and src/display; prints, as its last line, EXTRA_LINK="<objects> <libwayland-client>"
set -u
export LC_ALL=C LANGUAGE=C
DD=${1:?display dir}; O=${2:?out dir}
W=$HOME/bc5-work; BBUILD=$W/backend-ubuntu; S=$HOME/bc5-toolchain/sysroot-0097b8a0adb4
stop() { echo "dpyobj443 STOP: $*"; exit 1; }
for f in include/bc5/display/pacing.hpp include/bc5/display/frame_log.hpp include/bc5/display/wl_presenter.hpp include/bc5/display/dpy0443.hpp \
         src/display/pacing.cpp src/display/frame_log.cpp src/display/wl_presenter.cpp src/display/dpy0443.cpp src/display/dpy0443_sink.cpp; do
    [ -f "$DD/$f" ] || stop "$DD/$f missing"
done
rm -rf "$O"; mkdir -p "$O/gen" "$O/obj" || stop "mkdir $O"
# the tools, as x443q.sh finds them
WS=$(command -v wayland-scanner || true)
[ -z "$WS" ] && [ -x "$S/usr/bin/wayland-scanner" ] && WS=$S/usr/bin/wayland-scanner
FP=$(ls -d /var/lib/flatpak/runtime/org.gnome.Platform/x86_64/*/*/files/share/wayland-protocols 2> /dev/null | sort -V | tail -1)
P=""
for d in ${DPY_PROTO:-} /usr/share/wayland-protocols "$S/usr/share/wayland-protocols" "$FP"; do
    [ -n "$d" ] || continue
    [ -f "$d/stable/xdg-shell/xdg-shell.xml" ] && [ -f "$d/staging/fifo/fifo-v1.xml" ] && [ -f "$d/staging/linux-drm-syncobj/linux-drm-syncobj-v1.xml" ] && { P=$d; break; }
done
H=""
for d in ${DPY_WLHDR:-} /usr/include "$S/usr/include"; do [ -f "$d/wayland-client.h" ] && { H=$d; break; }; done
L=$(ls ${DPY_WLLIB:-} /usr/lib64/libwayland-client.so.0 2> /dev/null | head -1) # DPY_PROTO, DPY_WLHDR, DPY_WLLIB: a laptop stand-in run only
[ -n "$WS" ] && [ -n "$P" ] && [ -n "$H" ] && [ -n "$L" ] || stop "a tool is missing: scanner [$WS] protocols [$P] header [$H] library [$L]"
command -v g++ > /dev/null && command -v gcc > /dev/null || stop "no g++/gcc on the path (source ~/bc5-toolchain/env.sh first)"
echo "dpyobj443: $(g++ --version | head -1); scanner $WS; protocols $P; header $H; library $L"
# the shared backend's flags for its direct.cpp, without the output, the input and the dependency options
(cd "$BBUILD" && ninja -t compdb) > "$O/compdb.json" 2> "$O/compdb.err" || stop "compdb of $BBUILD"
python3 -I - "$O/compdb.json" > "$O/flags.txt" << 'PYEOF' || stop "no flags from the compdb"
import json, shlex, sys
db = json.load(open(sys.argv[1]))
hits = [e for e in db if e["file"].endswith("src/direct.cpp")]
assert len(hits) == 1, f"{len(hits)} entries for src/direct.cpp"
argv = hits[0].get("arguments") or shlex.split(hits[0]["command"])
out, skip = [], 0
for a in argv[1:]:
    if skip:
        skip -= 1
        continue
    if a in ("-o", "-c", "-MF", "-MT", "-MQ"):
        skip = 1
        continue
    if a in ("-MD", "-MMD") or a.endswith("direct.cpp") or a.startswith("-I") or a.startswith("-isystem"):
        continue
    out.append(a)
print(" ".join(shlex.quote(a) for a in out))
PYEOF
FLAGS=$(cat "$O/flags.txt")
echo "dpyobj443: flags $FLAGS"
G=$O/gen; B=$O/obj
for pair in xdg-shell=stable/xdg-shell/xdg-shell.xml presentation-time=stable/presentation-time/presentation-time.xml \
            viewporter=stable/viewporter/viewporter.xml linux-dmabuf-unstable-v1=stable/linux-dmabuf/linux-dmabuf-v1.xml \
            linux-drm-syncobj-v1=staging/linux-drm-syncobj/linux-drm-syncobj-v1.xml fifo-v1=staging/fifo/fifo-v1.xml; do
    b=${pair%%=*}; f=$P/${pair#*=}
    [ -f "$f" ] || stop "no $f"
    "$WS" client-header "$f" "$G/$b-client-protocol.h" && "$WS" private-code "$f" "$G/$b-protocol.c" || stop "scanner on $f"
    gcc -O2 -fPIC -w -c -isystem "$H" -o "$B/$b-protocol.o" "$G/$b-protocol.c" >> "$O/build.txt" 2>&1 || { cat "$O/build.txt"; stop "gcc $b"; }
done
rc=0
for c in pacing frame_log wl_presenter dpy0443 dpy0443_sink; do
    # shellcheck disable=SC2086
    eval "g++ $FLAGS -fPIC -I\"$DD/include\" -isystem \"$G\" -isystem \"$H\" -c -o \"$B/dpy-$c.o\" \"$DD/src/display/$c.cpp\"" >> "$O/build.txt" 2>&1 || rc=1
done
cat "$O/build.txt"
echo "dpyobj443: errors $(grep -c 'error:' "$O/build.txt"), warnings $(grep -c 'warning:' "$O/build.txt")"
[ "$rc" = 0 ] || stop "a presenter object failed"
(cd "$B" && md5sum ./*.o) > "$O/objects.md5"
echo "EXTRA_LINK=\"$(ls -1 "$B"/*.o | tr '\n' ' ')$L\""
