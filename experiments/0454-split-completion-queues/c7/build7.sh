#!/usr/bin/env bash
# exp 0454 c7 (2026-12-09): the PRIVATE candidate for the shared builds: bake 0454's unit (9038a1ee) + ../eo454/mkeo454f.py
# (the exit flag at a flip, word BC5_0454_EXIT_AT_FLIP, off unless "1"; 2e2983c4) + ../ib454/mkib454.py (an IB target below
# 0x10000 is not followed; no word) = unit e521a03d. Copied from d6/build6.sh (c6101cd1) with only the unit and the
# checks changed: the two emulators are configured as the shared build directories are, into c7/build-normal and
# c7/build-lean; the archive is the shared one (b2fc1766); nothing shared is written. Writes c7/normal.md5, c7/lean.md5.
#   build7.sh                (box: systemd-run --user --unit=e454-c7-build --collect bash <this>)
#   BAKE_STOP_AT_CC=1        every check and the tree, then stop before the first cmake call
# Knobs for a stand-in: BC5_WORK, KYTY_SRC, BC5_TOOLCHAIN, BASE.
set -euo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
W=${BC5_WORK:-$HOME/bc5-work}; K=${KYTY_SRC:-$HOME/src/KytyPlus}; TC=${BC5_TOOLCHAIN:-$HOME/bc5-toolchain}
BASE=${BASE:-f266548}; D=$W/exp0454/c7; UNIT=src/libs/bc5LleAgc.cpp
OLD_T=6cf244de; OLD_U=9038a1ee; NEW_U=e521a03d; EO=f; EOW=BC5_0454_EXIT_AT_FLIP; EOS="tag eo454f): exit flag"; IBS="tag ib454): %llu IB targets below 0x10000 not followed, "; SHN=c819ca08; SHL=0aacc4f4; ARCH=b2fc1766
[ -z "${STANDIN_PINS:-}" ] || . "$STANDIN_PINS" # a laptop stand-in only: its own SHN / SHL / ARCH / OLD_T / OLD_U
NB=$W/kytyplus-build; LB=$W/kytyplus-build-lean; SA=$W/backend-ubuntu/libbc5_backend.a
m8() { md5sum < "$1" | cut -c1-8; }
g() { git -c core.autocrlf=false -c core.safecrlf=false "$@"; }
say() { mkdir -p "$D"; echo "$(date '+%F %T') build7: $*" | tee -a "$D/build7.log"; }
die() { say "STOP: $*"; exit 1; }
cache() { sed -n "s/^$2:[A-Z]*=//p" "$1/CMakeCache.txt" | head -1; }
words() { strings -a "$1" | grep -oE '\b(BC5|KYTY)_[A-Z0-9_]*[A-Z0-9]\b' | sort -u; }
[ -r "$HERE/../eo454/mkeo454f.py" ] && [ -r "$HERE/../ib454/mkib454.py" ] || die "no ../eo454/mkeo454f.py or ../ib454/mkib454.py"
[ "$(g -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8)" = "$OLD_T" ] || die "the shared tree is not $OLD_T (bake 0454)"
[ "$(m8 "$K/$UNIT")" = "$OLD_U" ] || die "the shared unit is not $OLD_U"
[ "$(m8 "$NB/src/kyty_emulator")" = "$SHN" ] && [ "$(m8 "$LB/src/kyty_emulator")" = "$SHL" ] || die "the shared binaries are not $SHN / $SHL"
[ "$(m8 "$SA")" = "$ARCH" ] || die "the shared archive is not $ARCH"
FREE=$(df -BG --output=avail "$W" | tail -1 | tr -dc 0-9); [ "${FREE:-0}" -ge 80 ] || die "$FREE GB free (builds keep 80)"
KEYS="CMAKE_BUILD_TYPE CMAKE_C_COMPILER CMAKE_CXX_COMPILER CMAKE_CXX_FLAGS SDL_SNDIO KYTY_GLSLANG_VALIDATOR KYTY_LZMA_LIBRARY KYTY_OPUS_LIBRARY KYTY_BUILD_LAUNCHER KYTY_BC5_BACKEND_SRC KYTY_BC5_BACKEND_BUILD KYTY_BC5_LEAN CMAKE_GENERATOR"
[ "$(cache "$NB" KYTY_BC5_LEAN)" = OFF ] && [ "$(cache "$LB" KYTY_BC5_LEAN)" = ON ] || die "the shared caches' KYTY_BC5_LEAN are not OFF / ON"
mkdir -p "$D"
for v in normal lean; do f=$D/build-$v/src/kyty_emulator; [ ! -f "$f" ] || cp -n "$f" "$D/kyty_emulator-$v.$(m8 "$f")"; done # an earlier c7 build kept by md5
rm -rf "$D/tree"; cp -a --reflink=auto "$K" "$D/tree" || die "copy the tree"
python3 -I "$HERE/../eo454/mkeo454f.py" "$D/tree/$UNIT" > /dev/null || die "mkeo454f.py failed"
python3 -I "$HERE/../ib454/mkib454.py" "$D/tree/$UNIT" > /dev/null || die "mkib454.py failed"
[ "$(m8 "$D/tree/$UNIT")" = "$NEW_U" ] || die "the c7 unit is $(m8 "$D/tree/$UNIT"), not $NEW_U"
say "tree: $D/tree, unit $NEW_U (bake 0454 + eo454f + ib454)"
[ "${BAKE_STOP_AT_CC:-0}" = 1 ] && { say "BAKE_STOP_AT_CC=1: stopped before the first cmake call"; exit 0; }
. "$TC/env.sh"
for v in normal lean; do
    s=$NB; [ $v = lean ] && s=$LB
    b=$D/build-$v
    args=(-S "$D/tree" -B "$b" -U "*PIPEWIRE*" -G Ninja)
    for k in $KEYS; do [ "$k" = CMAKE_GENERATOR ] || args+=("-D$k=$(cache "$s" "$k")"); done
    say "$v: configure (as $s)"
    cmake "${args[@]}" > "$D/$v-configure.log" 2>&1 || { tail -20 "$D/$v-configure.log"; die "$v: configure"; }
    for k in $KEYS; do [ "$(cache "$b" "$k")" = "$(cache "$s" "$k")" ] || die "$v: cache entry $k differs from $s's"; done
    say "$v: build"
    nice -n 10 cmake --build "$b" --target kyty_emulator -j8 > "$D/$v-build.log" 2>&1 || { tail -30 "$D/$v-build.log"; die "$v: build"; }
    e=$b/src/kyty_emulator
    words "$s/src/kyty_emulator" > "$D/words-shared-$v.txt"; words "$e" > "$D/words-c7-$v.txt"
    [ "$EO" = 0 ] || { grep -qx "$EOW" "$D/words-c7-$v.txt" || die "$v: no $EOW"; echo "$EOW" >> "$D/words-shared-$v.txt"; sort -u -o "$D/words-shared-$v.txt" "$D/words-shared-$v.txt"; }
    [ -z "$(comm -3 "$D/words-shared-$v.txt" "$D/words-c7-$v.txt")" ] || die "$v: the words differ from the shared build's: $(comm -3 "$D/words-shared-$v.txt" "$D/words-c7-$v.txt" | tr '\n' ' ')"
    m8 "$e" > "$D/$v.md5"
    say "$v: kyty_emulator $(m8 "$e"); words as the shared $v build; strings: rs454 catcher $(strings -a "$e" | grep -c 'tag rs454): %llu of'), cost $(strings -a "$e" | grep -c 'tag rs454): cost'), lw454 $(strings -a "$e" | grep -c 'unmarked-replay')"
done
[ "$(strings -a "$D/build-normal/src/kyty_emulator" | grep -c 'tag rs454): cost')" -ge 1 ] || die "normal: no cost line"
[ "$(strings -a "$D/build-lean/src/kyty_emulator" | grep -c 'tag rs454\|tag lw454\|unmarked-replay\|tag eo454\|tag ib454')" = 0 ] || die "lean: a catcher string is compiled in"
[ "$(strings -a "$D/build-normal/src/kyty_emulator" | grep -cF "$IBS")" -ge 1 ] || die "normal: no ib454 count line"
[ "$EO" = 0 ] || [ "$(strings -a "$D/build-normal/src/kyty_emulator" | grep -cF "$EOS")" -ge 1 ] || die "normal: no $EOW line"
say "c7: unit $NEW_U, normal $(cat "$D/normal.md5"), lean $(cat "$D/lean.md5") (private; the shared builds untouched)"
