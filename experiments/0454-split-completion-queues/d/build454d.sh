#!/bin/bash
# exp 0454: private build d (wt454 catcher + ga454 candidate) from the shared tree of bake 0453, configured as
# tools/scripts/bc5-build.sh configures the shared builds (host toolchain, the same flags, the shared backend archive).
# Nothing shared is written: the tree is a reflink copy under ~/bc5-work/exp0454/d/tree.
# usage (box): systemd-run --user --unit=e454-build --collect bash ~/bc5-work/exp0454/d/build454d.sh
set -euo pipefail
D=$HOME/bc5-work/exp0454/d; T=$HOME/bc5-toolchain; SRC=$HOME/src/KytyPlus
BE_SRC=$HOME/bc5-work/d19/export/backend; BE_BUILD=$HOME/bc5-work/backend-ubuntu
say() { echo "build454d: $(date '+%F %T') $*"; }
m8() { md5sum < "$1" | cut -c1-8; }
[ "$(m8 "$SRC/src/libs/bc5LleAgc.cpp")" = 81e2e825 ] || { say "the shared unit is not 81e2e825"; exit 1; }
[ "$(m8 "$BE_BUILD/libbc5_backend.a")" = b2fc1766 ] || { say "the shared backend archive is not b2fc1766"; exit 1; }
FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9); [ "$FREE" -ge 70 ] || { say "$FREE GB free"; exit 1; }
for v in normal lean; do # 2026-12-08 build d2 (rp454): keep the previous binaries beside, named by md5
    f=$D/build-$v/src/kyty_emulator; if [ -f "$f" ]; then cp -n "$f" "$D/kyty_emulator-$v.$(m8 "$f")"; fi
done
rm -rf "$D/tree"
cp -a --reflink=auto "$SRC" "$D/tree"
python3 -I "$D/mkd454.py" "$D/tree/src/libs/bc5LleAgc.cpp"
[ "$(m8 "$D/tree/src/libs/bc5LleAgc.cpp")" = 0e66d16d ] || { say "the patched unit is not 0e66d16d (d3: d2 + lw454)"; exit 1; }
python3 -I "$D/mkf454.py" "$D/tree/src/libs/bc5LleAgc.cpp" # 2026-12-08 build d4: d3 + rf454
[ "$(m8 "$D/tree/src/libs/bc5LleAgc.cpp")" = 8528c1bf ] || { say "the patched unit is not 8528c1bf (d4: d3 + rf454)"; exit 1; }
python3 -I "$D/mkr454.py" "$D/tree/src/libs/bc5LleAgc.cpp" # 2026-12-09 build d5: d4 + rs454
[ "$(m8 "$D/tree/src/libs/bc5LleAgc.cpp")" = c2f8cc0e ] || { say "the patched unit is not c2f8cc0e (d5: d4 + rs454)"; exit 1; }
HF=(-DCMAKE_CXX_FLAGS="-include cstdint" -DSDL_SNDIO=OFF -DKYTY_GLSLANG_VALIDATOR="$T/bin/glslangValidator"
    -DKYTY_LZMA_LIBRARY="$T/sysroot/usr/lib64/liblzma.so" -DKYTY_OPUS_LIBRARY="$T/sysroot/usr/lib64/libopus.so")
. "$T/env.sh"
for v in normal lean; do
    b=$D/build-$v; lean=OFF; [ $v = lean ] && lean=ON
    say "$v: configure"
    cmake -S "$D/tree" -B "$b" -U "*PIPEWIRE*" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ \
        -DKYTY_BUILD_LAUNCHER=OFF "${HF[@]}" -DKYTY_BC5_BACKEND_SRC="$BE_SRC" -DKYTY_BC5_BACKEND_BUILD="$BE_BUILD" -DKYTY_BC5_LEAN=$lean > "$D/$v-configure.log" 2>&1
    say "$v: build"
    nice -n 10 cmake --build "$b" --target kyty_emulator -j8 > "$D/$v-build.log" 2>&1 || { tail -30 "$D/$v-build.log"; exit 1; }
    say "$v: kyty_emulator $(m8 "$b/src/kyty_emulator"); wt454 strings $(strings "$b/src/kyty_emulator" | grep -c 'tag wt454'), ga454 strings $(strings "$b/src/kyty_emulator" | grep -c 'tag ga454'), rp454 strings $(strings "$b/src/kyty_emulator" | grep -c '(64-bit)'), lw454 strings $(strings "$b/src/kyty_emulator" | grep -c "unmarked-replay"), rf454 strings $(strings "$b/src/kyty_emulator" | grep -c 'tag rf454'), rs454 strings $(strings "$b/src/kyty_emulator" | grep -c 'tag rs454')"
    m8 "$b/src/kyty_emulator" > "$D/$v.md5" # run454d's kind p (normal) and m (lean) check these
done
say "done"
