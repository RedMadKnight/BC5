#!/bin/bash
# exp 0454 t4s: a private build of the emulator WITH a private backend; nothing shared is written.
# <t4s>/pv/tree = the shared tree + stage/ ; <t4s>/pv/be = the linked backend's source + stage-be/ ; builds beside them.
# usage: pvbuild.sh <step name>   (binary: <t4s>/<step>/kyty_emulator, normal)
set -uo pipefail
N=${1:?step}; T=$HOME/bc5-work/exp0454/t4s; P=$T/pv; K=$HOME/src/KytyPlus; S=$HOME/bc5-work/kytyplus-build; L=$HOME/bc5-work/BOX-LOCK
BS=$HOME/bc5-work/d19/export/backend; O=$HOME/Games/arpg-engine-bc250/BOX-LOCK
die() { echo "STOP: $*"; : > "$L"; exit 1; }
cache() { sed -n "s/^$2:[A-Z]*=//p" "$1/CMakeCache.txt" | head -1; }
{ [ -s "$L" ] || [ -s "$O" ] || pgrep -x "kyty_emulator|cc1plus|Godot_v4.*" > /dev/null; } && { echo "refused: the box is in use"; exit 1; }
[ "$(df -BG --output=avail "$T" | tail -1 | tr -dc 0-9)" -ge 80 ] || { echo "refused: under 80 GB free"; exit 1; }
echo "exp0454 t4s $N: private build with a private backend | $(date '+%F %T')" > "$L"
. "$HOME/bc5-toolchain/env.sh"
mkdir -p "$P" "$T/$N"
[ -d "$P/tree" ] || cp -a --reflink=auto "$K" "$P/tree" || die "tree copy"
[ -d "$P/be" ] || cp -a --reflink=auto "$BS" "$P/be" || die "backend copy"
put() { (cd "$1" && find . -type f) | while read -r f; do mkdir -p "$(dirname "$2/$f")"; cmp -s "$1/$f" "$2/$f" || cp "$1/$f" "$2/$f"; done; }
put "$T/stage" "$P/tree"; put "$T/stage-be" "$P/be"
if [ ! -f "$P/be-build/CMakeCache.txt" ]; then
    cmake -S "$P/be" -B "$P/be-build" -G "$(cache "$HOME/bc5-work/backend-ubuntu" CMAKE_GENERATOR || echo Ninja)" -DCMAKE_BUILD_TYPE=Release -DBC5_WITH_AMDGPU=ON -DBC5_BUILD_TESTS=OFF -DBC5_REIMPL_NAME_TABLES=anyps5 > "$T/$N/be-conf.log" 2>&1 || { tail -5 "$T/$N/be-conf.log"; die "backend configure"; }
fi
nice cmake --build "$P/be-build" -j10 > "$T/$N/be-build.log" 2>&1 || { grep -E "error" "$T/$N/be-build.log" | head | cut -c1-220; die "backend build"; }
if [ ! -f "$P/build/CMakeCache.txt" ]; then
    a=(-S "$P/tree" -B "$P/build" -U "*PIPEWIRE*" -G Ninja "-DKYTY_BC5_BACKEND_SRC=$P/be" "-DKYTY_BC5_BACKEND_BUILD=$P/be-build")
    for k in CMAKE_BUILD_TYPE CMAKE_C_COMPILER CMAKE_CXX_COMPILER CMAKE_CXX_FLAGS SDL_SNDIO KYTY_GLSLANG_VALIDATOR KYTY_LZMA_LIBRARY KYTY_OPUS_LIBRARY KYTY_BUILD_LAUNCHER KYTY_BC5_LEAN; do a+=("-D$k=$(cache "$S" "$k")"); done
    cmake "${a[@]}" > "$T/$N/conf.log" 2>&1 || { tail -8 "$T/$N/conf.log"; die "configure"; }
fi
nice cmake --build "$P/build" --target kyty_emulator -j10 > "$T/$N/build.log" 2>&1 || { grep -E "error" "$T/$N/build.log" | head | cut -c1-240; die "build"; }
cp -p "$P/build/src/kyty_emulator" "$T/$N/kyty_emulator"
echo "$N private normal $(md5sum < "$T/$N/kyty_emulator" | cut -c1-8), backend $(md5sum < "$P/be-build/libbc5_backend.a" | cut -c1-8); shared normal $(md5sum < "$S/src/kyty_emulator" | cut -c1-8), shared backend $(md5sum < "$HOME/bc5-work/backend-ubuntu/libbc5_backend.a" | cut -c1-8)"
: > "$L"
