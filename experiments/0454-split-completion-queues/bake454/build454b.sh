#!/usr/bin/env bash
# exp 0454 bake (2026-12-09): the CANDIDATE of bake 0454, built beside the shared builds; nothing shared is written.
# The shared tree of bake 0453 (tree diff 19ebcff4, unit 81e2e825) plus series patch 0008 (rs454 on by default, its
# catcher and cost lines and lw454 normal only) is copied to <bake dir>/cand/tree; the unit is made twice, by
# `git apply` of 0008 and by mkb454.py, and both must read as NEW_U. Then the two emulators are configured as the two
# shared build directories are (every cache entry that names the compiler, the flags, the backend and the lean switch
# is read from the shared CMakeCache.txt files and checked equal afterwards) into <bake dir>/cand/build-normal and
# build-lean, and built. The backend archive is the shared one (no backend change in this bake).
# Writes <bake dir>/cand/pins.inc (NEW_N, NEW_L, NEW_U, NEW_T) for swap454.sh, and the word lists of the shared and the
# candidate binaries with what was gained or lost.
#   build454b.sh            the whole build (box: systemd-run --user --unit=e454-bake-build --collect bash <this>)
#   BAKE_STOP_AT_CC=1       every check and the tree, then stop before the first cmake call (a dry run)
# Knobs for a stand-in: BC5_WORK, KYTY_SRC, BC5_TOOLCHAIN, BASE (the base commit the tree diff is taken against).
set -euo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
W=${BC5_WORK:-$HOME/bc5-work}; K=${KYTY_SRC:-$HOME/src/KytyPlus}; TC=${BC5_TOOLCHAIN:-$HOME/bc5-toolchain}
BASE=${BASE:-f266548}; B=$W/bake454; C=$B/cand; UNIT=src/libs/bc5LleAgc.cpp
OLD_T=19ebcff4; NEW_T=6cf244de; OLD_U=81e2e825; NEW_U=9038a1ee; OLD_N=32024220; OLD_L=b0c8428e; ARCH=b2fc1766
[ -z "${STANDIN_PINS:-}" ] || . "$STANDIN_PINS" # a laptop stand-in only: its own OLD_N / OLD_L / ARCH
NB=$W/kytyplus-build; LB=$W/kytyplus-build-lean; SA=$W/backend-ubuntu/libbc5_backend.a
m8() { md5sum < "$1" | cut -c1-8; }
g() { git -c core.autocrlf=false -c core.safecrlf=false "$@"; }
say() { mkdir -p "$B"; echo "$(date '+%F %T') build454b: $*" | tee -a "$B/build454b.log"; }
die() { say "STOP: $*"; exit 1; }
cache() { sed -n "s/^$2:[A-Z]*=//p" "$1/CMakeCache.txt" | head -1; }
words() { strings -a "$1" | grep -oE '\b(BC5|KYTY)_[A-Z0-9_]*[A-Z0-9]\b' | sort -u; }
for f in mkb454.py 0008-bc5-bake0454-rs454.patch; do [ -r "$HERE/$f" ] || die "no $f beside this script"; done
[ "$(g -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8)" = "$OLD_T" ] || die "the shared tree is not $OLD_T"
[ "$(m8 "$K/$UNIT")" = "$OLD_U" ] || die "the shared unit is not $OLD_U"
[ "$(m8 "$NB/src/kyty_emulator")" = "$OLD_N" ] && [ "$(m8 "$LB/src/kyty_emulator")" = "$OLD_L" ] || die "the shared binaries are not $OLD_N / $OLD_L"
[ "$(m8 "$SA")" = "$ARCH" ] || die "the shared archive is not $ARCH"
FREE=$(df -BG --output=avail "$W" | tail -1 | tr -dc 0-9); [ "${FREE:-0}" -ge 80 ] || die "$FREE GB free (builds keep 80)"
[ ! -e "$C/pins.inc" ] || die "$C/pins.inc exists: a candidate is there (move $C aside first)"
# the configuration of the two shared build directories, read from their caches
KEYS="CMAKE_BUILD_TYPE CMAKE_C_COMPILER CMAKE_CXX_COMPILER CMAKE_CXX_FLAGS SDL_SNDIO KYTY_GLSLANG_VALIDATOR KYTY_LZMA_LIBRARY KYTY_OPUS_LIBRARY KYTY_BUILD_LAUNCHER KYTY_BC5_BACKEND_SRC KYTY_BC5_BACKEND_BUILD KYTY_BC5_LEAN CMAKE_GENERATOR"
for v in normal lean; do
    d=$NB; [ $v = lean ] && d=$LB
    [ -r "$d/CMakeCache.txt" ] || die "no $d/CMakeCache.txt"
    [ "$(cache "$d" CMAKE_HOME_DIRECTORY)" = "$K" ] || die "$d is not configured on $K ($(cache "$d" CMAKE_HOME_DIRECTORY))"
done
[ "$(cache "$NB" KYTY_BC5_LEAN)" = OFF ] && [ "$(cache "$LB" KYTY_BC5_LEAN)" = ON ] || die "the shared caches' KYTY_BC5_LEAN are not OFF / ON"
# the tree: a copy of the shared one, the unit by patch 0008 and by mkb454.py
mkdir -p "$C"
rm -rf "$C/tree"; cp -a --reflink=auto "$K" "$C/tree" || die "copy the tree"
g -C "$C/tree" apply --whitespace=nowarn "$HERE/0008-bc5-bake0454-rs454.patch" || die "patch 0008 does not apply"
[ "$(m8 "$C/tree/$UNIT")" = "$NEW_U" ] || die "the unit by patch 0008 is $(m8 "$C/tree/$UNIT"), not $NEW_U"
cp "$K/$UNIT" "$C/unit-mkb454.cpp" && python3 -I "$HERE/mkb454.py" "$C/unit-mkb454.cpp" > /dev/null || die "mkb454.py failed"
cmp -s "$C/unit-mkb454.cpp" "$C/tree/$UNIT" || die "mkb454.py and patch 0008 give different units"
[ "$(g -C "$C/tree" diff --no-color "$BASE" | md5sum | cut -c1-8)" = "$NEW_T" ] || die "the candidate tree reads $(g -C "$C/tree" diff --no-color "$BASE" | md5sum | cut -c1-8), not $NEW_T"
if grep -n "^+" "$HERE/0008-bc5-bake0454-rs454.patch" | grep -iE '/home/|PPSA|CUSA|'"$(id -un)"; then die "a home path, title id or the user name in patch 0008's added lines"; fi
say "tree: $C/tree, tree diff $NEW_T, unit $NEW_U (patch 0008 = mkb454.py)"
[ "${BAKE_STOP_AT_CC:-0}" = 1 ] && { say "BAKE_STOP_AT_CC=1: stopped before the first cmake call"; exit 0; }
. "$TC/env.sh"
for v in normal lean; do
    s=$NB; [ $v = lean ] && s=$LB
    b=$C/build-$v
    args=(-S "$C/tree" -B "$b" -U "*PIPEWIRE*" -G Ninja)
    for k in $KEYS; do [ "$k" = CMAKE_GENERATOR ] || args+=("-D$k=$(cache "$s" "$k")"); done
    say "$v: configure (as $s)"
    cmake "${args[@]}" > "$B/$v-configure.log" 2>&1 || { tail -20 "$B/$v-configure.log"; die "$v: configure"; }
    for k in $KEYS; do [ "$(cache "$b" "$k")" = "$(cache "$s" "$k")" ] || die "$v: cache entry $k differs from $s's: $(cache "$b" "$k")"; done
    say "$v: build"
    nice -n 10 cmake --build "$b" --target kyty_emulator -j8 > "$B/$v-build.log" 2>&1 || { tail -30 "$B/$v-build.log"; die "$v: build"; }
    e=$b/src/kyty_emulator
    words "$s/src/kyty_emulator" > "$B/words-shared-$v.txt"; words "$e" > "$B/words-cand-$v.txt"
    say "$v: kyty_emulator $(m8 "$e"); words $(grep -c . "$B/words-shared-$v.txt") -> $(grep -c . "$B/words-cand-$v.txt") (this script's count), gained [$(comm -13 "$B/words-shared-$v.txt" "$B/words-cand-$v.txt" | tr '\n' ' ')], lost [$(comm -23 "$B/words-shared-$v.txt" "$B/words-cand-$v.txt" | tr '\n' ' ')]; strings: rs454 catcher $(strings -a "$e" | grep -c 'tag rs454): %llu of'), rs454 cost $(strings -a "$e" | grep -c 'tag rs454): cost'), lw454 $(strings -a "$e" | grep -c 'unmarked-replay')"
done
[ "$(comm -13 "$B/words-shared-normal.txt" "$B/words-cand-normal.txt")" = BC5_0454_REPLAY_SUBMITTED_WORDS ] && [ -z "$(comm -23 "$B/words-shared-normal.txt" "$B/words-cand-normal.txt")" ] || die "normal: the words gained/lost are not exactly +BC5_0454_REPLAY_SUBMITTED_WORDS"
[ "$(comm -13 "$B/words-shared-lean.txt" "$B/words-cand-lean.txt")" = BC5_0454_REPLAY_SUBMITTED_WORDS ] && [ -z "$(comm -23 "$B/words-shared-lean.txt" "$B/words-cand-lean.txt")" ] || die "lean: the words gained/lost are not exactly +BC5_0454_REPLAY_SUBMITTED_WORDS"
[ "$(strings -a "$C/build-normal/src/kyty_emulator" | grep -c 'tag rs454): cost')" -ge 1 ] && [ "$(strings -a "$C/build-normal/src/kyty_emulator" | grep -c 'unmarked-replay')" -ge 1 ] || die "normal: the cost line or lw454 is missing"
[ "$(strings -a "$C/build-lean/src/kyty_emulator" | grep -c 'tag rs454\|tag lw454\|unmarked-replay')" = 0 ] || die "lean: a catcher line of rs454 or lw454 is compiled in"
printf 'NEW_T=%s\nNEW_U=%s\nNEW_N=%s\nNEW_L=%s\nCAND=%s\n' "$NEW_T" "$NEW_U" "$(m8 "$C/build-normal/src/kyty_emulator")" "$(m8 "$C/build-lean/src/kyty_emulator")" "$C" > "$C/pins.inc"
say "candidate: normal $(m8 "$C/build-normal/src/kyty_emulator"), lean $(m8 "$C/build-lean/src/kyty_emulator") (archive $ARCH unchanged); pins in $C/pins.inc"
