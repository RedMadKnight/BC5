#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0452 (tag wl452): the private normal and lean emulators with ADR 0017 way 1 built in (switch
# KYTY_BC5_WL_PRESENT, off unless "1"; option C with KYTY_BC5_WL_COPY=1), on the shared sources of kit u1. Build only: no emulator is started and
# nothing shared is written.
#   bash ~/bc5-work/exp0452/<slot>/kit/emu_wl452.sh OUT
# 1. Refuses unless the shared set is kit u1's (normal aa32fc93, lean 94d0f4d0, archive 26d34fd0), the tree's two
#    edited files are the ones the edit script was checked on (videoOut.cpp 64dbbe93, bc5LleAgc.cpp 3996bf6c),
#    no emulator runs, and at least 80 GB are free.
# 2. The source root OUT/src/kyty: a copy of kit u1's own build root (~/bc5-work/exp0451/d/priv451u1/src/kyty: the
#    27 units u1 recompiled over the shared build directory's 11-24 objects, and the backend headers it put first), with
#    apply_wl452.py run on the copy. The shared build directory's objects are older than u1 (its memory.cpp.o has no
#    Bc5FlexRelease0450), so all 27 units are recompiled, exactly as u1's chain did; the two edited ones carry wl452.
#    The 27 units are checked equal to the live tree first. Nothing shared is written.
# 3. build_wl452.sh: the presenter archive (OUT/wl/libbc5_display_wl.a) and display-min.
# 4. For normal and lean: the shared build directory's compdb, the two units recompiled with -DBC5_WL_PRESENT_BUILD=1
#    and the presenter's include directory, linked with the archive and libwayland-client (build0452.py).
# 5. The switch words: each build gains exactly KYTY_BC5_WL_COPY, KYTY_BC5_WL_COPY_LOG, KYTY_BC5_WL_FRAME_LOG,
#    KYTY_BC5_WL_LATCH (the latch rule, wl452l, 2026-12-07), KYTY_BC5_WL_PRESENT (way 1 and its option C, vc452) and
#    KYTY_BC5_WL_WAITCOPY (the copied rule, wc452, 2026-12-07), and loses none.
set -u
export LC_ALL=C
O=${1:?OUT}
K=$(cd "$(dirname "$0")" && pwd)
W=$HOME/bc5-work; TREE=$HOME/src/KytyPlus; SA=$W/backend-ubuntu/libbc5_backend.a
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator
say() { echo "emu_wl452: $(date '+%F %T') $*"; }
stop() { say "STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
words() { strings -a "$1" | grep -xE '(BC5|KYTY)_[A-Z0-9_]+' | sort -u; }
pgrep '^kyty_emulator' > /dev/null && stop "an emulator runs"
FREE=$(df -B1000000 --output=avail "$HOME" | tail -1 | tr -dc 0-9); FREE=$((${FREE:-0} / 1000)) # 80 GB decimal (2026-12-07, the top session)
[ "$FREE" -ge 80 ] || stop "$FREE GB free, under 80"
[ "$(m8 "$NB")" = aa32fc93 ] && [ "$(m8 "$LB")" = 94d0f4d0 ] && [ "$(m8 "$SA")" = 26d34fd0 ] || stop "the shared set is not kit u1's"
[ "$(m8 "$TREE/src/graphics/presentation/videoOut.cpp")" = 64dbbe93 ] || stop "videoOut.cpp is not 64dbbe93"
[ "$(m8 "$TREE/src/libs/bc5LleAgc.cpp")" = 3996bf6c ] || stop "bc5LleAgc.cpp is not 3996bf6c"
for f in "$K/src/apply_wl452.py" "$K/build0452.py" "$K/build_wl452.sh" "$K/src/bc5/wl_present.hpp" "$K/src/bc5LleAgc-wl452.inc" "$HOME/bc5-toolchain/env.sh"; do
    [ -f "$f" ] || stop "no $f"
done
[ -e "$O/done" ] && stop "$O was built already"
mkdir -p "$O/raw" || exit 1
say "start: $FREE GB free; shared u1 set checked"
# ---- 2. the source root: u1's own, copied ----
BASE=$W/exp0451/d/priv451u1/src/kyty
[ -d "$BASE/src" ] || stop "no u1 build root $BASE"
[ "$(m8 "$BASE/src/graphics/presentation/videoOut.cpp")" = 64dbbe93 ] && [ "$(m8 "$BASE/src/libs/bc5LleAgc.cpp")" = 3996bf6c ] || stop "u1's build root does not hold the checked files"
UNITS=$(cd "$BASE" && find src -name '*.cpp' | LC_ALL=C sort)
[ "$(echo "$UNITS" | wc -l)" = 27 ] || stop "u1's build root holds $(echo "$UNITS" | wc -l) units, not 27"
for u in $UNITS; do [ "$(m8 "$BASE/$u")" = "$(m8 "$TREE/$u")" ] || stop "$u differs between u1's build root and the live tree"; done
S=$O/src/kyty
rm -rf "$S"; mkdir -p "$(dirname "$S")" && cp -a "$BASE" "$S" && cp "$TREE/src/CMakeLists.txt" "$S/src/" || stop "copy u1's build root"
python3 -I "$K/src/apply_wl452.py" "$S" || stop "apply_wl452.py"
md5sum "$S/src/graphics/presentation/videoOut.cpp" "$S/src/libs/bc5LleAgc.cpp" "$S/src/bc5/wl_present.hpp" | sed "s#$S/##"
# ---- 3. the presenter archive ----
bash "$K/build_wl452.sh" "$K/src" "$O/wl" > "$O/raw/build-wl.out" 2>&1 || { tail -40 "$O/raw/build-wl.out"; stop "build_wl452.sh"; }
tail -4 "$O/raw/build-wl.out"
WLA=$O/wl/libbc5_display_wl.a; WLC=/usr/lib64/libwayland-client.so.0
# ---- 4. the two builds ----
( set +u; . "$HOME/bc5-toolchain/env.sh"
  for v in normal lean; do
      b=$W/kytyplus-build$([ $v = lean ] && echo -lean); bin=$O/$v/kyty_emulator
      mkdir -p "$O/$v"
      (cd "$b" && ninja -t compdb -x) > "$O/$v/compdb.json" 2> "$O/raw/compdb-$v.err" || { echo "compdb $v failed"; exit 1; }
      nice -n 19 ionice -c 3 python3 -I "$K/build0452.py" emu "$O/$v/compdb.json" "$S" "$O/$v" "$b" "$bin" "ARCHIVE=$SA" \
          "EXTRA_CFLAG=-DBC5_WL_PRESENT_BUILD=1" "EXTRA_CFLAG=-I$K/src/backend/include" "EXTRA_LINK=$WLA" "EXTRA_LINK=$WLC" \
          $UNITS > "$O/raw/build-$v.out" 2>&1
      rc=$?; echo "$v: rc $rc, errors $(grep -c 'error:' "$O/raw/build-$v.out"), warnings $(grep -c 'warning:' "$O/raw/build-$v.out")"
      [ "$rc" = 0 ] && [ -x "$bin" ] || { grep -m20 -B2 'error:' "$O/raw/build-$v.out"; exit 1; }
  done ) > "$O/raw/build.out" 2>&1 || { cat "$O/raw/build.out"; stop "build: $O/raw/build.out"; }
cat "$O/raw/build.out"
# ---- 5. the words ----
for v in normal lean; do
    old=$([ $v = lean ] && echo "$LB" || echo "$NB"); new=$O/$v/kyty_emulator
    words "$old" > "$O/raw/words-old-$v.txt"; words "$new" > "$O/raw/words-new-$v.txt"
    GA=$(comm -13 "$O/raw/words-old-$v.txt" "$O/raw/words-new-$v.txt" | tr '\n' ' '); LO=$(comm -23 "$O/raw/words-old-$v.txt" "$O/raw/words-new-$v.txt" | tr '\n' ' ')
    [ -z "${LO// /}" ] || stop "the $v build lost a word: [$LO]"
    [ "${GA% }" = "KYTY_BC5_WL_COPY KYTY_BC5_WL_COPY_LOG KYTY_BC5_WL_FRAME_LOG KYTY_BC5_WL_LATCH KYTY_BC5_WL_PRESENT KYTY_BC5_WL_WAITCOPY" ] || stop "the $v build gained [${GA% }], not exactly the six wl452 words"
    say "words: $v gained [${GA% }], lost none"
done
ldd "$O/normal/kyty_emulator" | grep -E "wayland|not found"
say "done: normal $(m8 "$O/normal/kyty_emulator"), lean $(m8 "$O/lean/kyty_emulator"), presenter archive $(m8 "$WLA"), display-min $(m8 "$O/wl/display-min")"
date '+%F %T' > "$O/done"
