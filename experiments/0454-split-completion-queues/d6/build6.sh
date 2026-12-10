#!/usr/bin/env bash
# exp 0454 d6 (2026-12-09): a PRIVATE build of d6 (mkd6.py: rs454's cheap form) beside the shared builds; no swap,
# nothing shared is written. The shared tree of bake 0454 (tree diff 6cf244de, unit 9038a1ee) is copied to
# ~/bc5-work/exp0454/d6/tree, mkd6.py makes the unit (4c991cb5), and the two emulators are configured as the two shared
# build directories are (their cache entries read and checked equal afterwards, as build454b.sh does) into
# d6/build-normal and d6/build-lean. The archive is the shared one (b2fc1766). Writes d6/normal.md5 and d6/lean.md5,
# which run454e.sh's kinds e (d6 normal) and f (d6 lean) check.
#   build6.sh                (box: systemd-run --user --unit=e454-d6-build --collect bash <this>)
#   BAKE_STOP_AT_CC=1        every check and the tree, then stop before the first cmake call
#   EO=1                     also ../eo454/mkeo454.py (F950's exit order, word BC5_0454_EXIT_ORDER, off unless "1"):
#                            one private build with both words (unit 19e20e52, eo454 version 4, closed); the one new word is allowed
#   EO=f                     instead ../eo454/mkeo454f.py (the exit flag at a flip, word BC5_0454_EXIT_AT_FLIP, off unless "1";
#                            unit 17157180); the one new word is allowed
# Knobs for a stand-in: BC5_WORK, KYTY_SRC, BC5_TOOLCHAIN, BASE.
set -euo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
W=${BC5_WORK:-$HOME/bc5-work}; K=${KYTY_SRC:-$HOME/src/KytyPlus}; TC=${BC5_TOOLCHAIN:-$HOME/bc5-toolchain}
BASE=${BASE:-f266548}; D=$W/exp0454/d6; UNIT=src/libs/bc5LleAgc.cpp
OLD_T=6cf244de; OLD_U=9038a1ee; NEW_U=4c991cb5; EO=${EO:-0}; [ "$EO" = 1 ] && NEW_U=19e20e52; [ "$EO" = f ] && NEW_U=17157180; EOW=BC5_0454_EXIT_ORDER; EOS="tag eo454): exit in order"; [ "$EO" = f ] && { EOW=BC5_0454_EXIT_AT_FLIP; EOS="tag eo454f): exit flag"; }; SHN=c819ca08; SHL=0aacc4f4; ARCH=b2fc1766
[ -z "${STANDIN_PINS:-}" ] || . "$STANDIN_PINS" # a laptop stand-in only: its own SHN / SHL / ARCH / OLD_T / OLD_U
NB=$W/kytyplus-build; LB=$W/kytyplus-build-lean; SA=$W/backend-ubuntu/libbc5_backend.a
m8() { md5sum < "$1" | cut -c1-8; }
g() { git -c core.autocrlf=false -c core.safecrlf=false "$@"; }
say() { mkdir -p "$D"; echo "$(date '+%F %T') build6: $*" | tee -a "$D/build6.log"; }
die() { say "STOP: $*"; exit 1; }
cache() { sed -n "s/^$2:[A-Z]*=//p" "$1/CMakeCache.txt" | head -1; }
words() { strings -a "$1" | grep -oE '\b(BC5|KYTY)_[A-Z0-9_]*[A-Z0-9]\b' | sort -u; }
[ -r "$HERE/mkd6.py" ] || die "no mkd6.py beside this script"
[ "$(g -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8)" = "$OLD_T" ] || die "the shared tree is not $OLD_T (bake 0454)"
[ "$(m8 "$K/$UNIT")" = "$OLD_U" ] || die "the shared unit is not $OLD_U"
[ "$(m8 "$NB/src/kyty_emulator")" = "$SHN" ] && [ "$(m8 "$LB/src/kyty_emulator")" = "$SHL" ] || die "the shared binaries are not $SHN / $SHL"
[ "$(m8 "$SA")" = "$ARCH" ] || die "the shared archive is not $ARCH"
FREE=$(df -BG --output=avail "$W" | tail -1 | tr -dc 0-9); [ "${FREE:-0}" -ge 80 ] || die "$FREE GB free (builds keep 80)"
KEYS="CMAKE_BUILD_TYPE CMAKE_C_COMPILER CMAKE_CXX_COMPILER CMAKE_CXX_FLAGS SDL_SNDIO KYTY_GLSLANG_VALIDATOR KYTY_LZMA_LIBRARY KYTY_OPUS_LIBRARY KYTY_BUILD_LAUNCHER KYTY_BC5_BACKEND_SRC KYTY_BC5_BACKEND_BUILD KYTY_BC5_LEAN CMAKE_GENERATOR"
[ "$(cache "$NB" KYTY_BC5_LEAN)" = OFF ] && [ "$(cache "$LB" KYTY_BC5_LEAN)" = ON ] || die "the shared caches' KYTY_BC5_LEAN are not OFF / ON"
mkdir -p "$D"
for v in normal lean; do f=$D/build-$v/src/kyty_emulator; [ ! -f "$f" ] || cp -n "$f" "$D/kyty_emulator-$v.$(m8 "$f")"; done # an earlier d6 build kept by md5
rm -rf "$D/tree"; cp -a --reflink=auto "$K" "$D/tree" || die "copy the tree"
python3 -I "$HERE/mkd6.py" "$D/tree/$UNIT" > /dev/null || die "mkd6.py failed"
[ "$EO" != 1 ] || python3 -I "$HERE/../eo454/mkeo454.py" "$D/tree/$UNIT" > /dev/null || die "mkeo454.py failed"
[ "$EO" != f ] || python3 -I "$HERE/../eo454/mkeo454f.py" "$D/tree/$UNIT" > /dev/null || die "mkeo454f.py failed"
[ "$(m8 "$D/tree/$UNIT")" = "$NEW_U" ] || die "the d6 unit is $(m8 "$D/tree/$UNIT"), not $NEW_U"
say "tree: $D/tree, unit $NEW_U (d6 on bake 0454; EO=$EO)"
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
    words "$s/src/kyty_emulator" > "$D/words-shared-$v.txt"; words "$e" > "$D/words-d6-$v.txt"
    [ "$EO" = 0 ] || { grep -qx "$EOW" "$D/words-d6-$v.txt" || die "$v: no $EOW"; echo "$EOW" >> "$D/words-shared-$v.txt"; sort -u -o "$D/words-shared-$v.txt" "$D/words-shared-$v.txt"; }
    [ -z "$(comm -3 "$D/words-shared-$v.txt" "$D/words-d6-$v.txt")" ] || die "$v: the words differ from the shared build's: $(comm -3 "$D/words-shared-$v.txt" "$D/words-d6-$v.txt" | tr '\n' ' ')"
    m8 "$e" > "$D/$v.md5"
    say "$v: kyty_emulator $(m8 "$e"); words as the shared $v build; strings: rs454 catcher $(strings -a "$e" | grep -c 'tag rs454): %llu of'), cost $(strings -a "$e" | grep -c 'tag rs454): cost'), lw454 $(strings -a "$e" | grep -c 'unmarked-replay')"
done
[ "$(strings -a "$D/build-normal/src/kyty_emulator" | grep -c 'tag rs454): cost')" -ge 1 ] || die "normal: no cost line"
[ "$(strings -a "$D/build-lean/src/kyty_emulator" | grep -c 'tag rs454\|tag lw454\|unmarked-replay\|tag eo454')" = 0 ] || die "lean: a catcher string is compiled in"
[ "$EO" = 0 ] || [ "$(strings -a "$D/build-normal/src/kyty_emulator" | grep -cF "$EOS")" -ge 1 ] || die "normal: no $EOW line"
say "d6: normal $(cat "$D/normal.md5"), lean $(cat "$D/lean.md5") (private; the shared builds untouched)"
