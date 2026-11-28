#!/usr/bin/env bash
# BC5 exp 0448, the "no behaviour change" bake, cut 1: the build's inputs, from the LIVE shared tree (KytyPlus f266548 +
# main's series 0001-0003; the unit bc5LleAgc.cpp must be b479b513) and the backend export, with mk0448a.py applied.
# Everything is written under ~/bc5-work/exp0448/dc; nothing shared is written. The build script is exp 0439's
# box439b3.sh, taken as a copy with ONE line changed: where that script stops on any switch word lost, this bake loses
# words on purpose (the ignored words and the label-reset names), so the copy stops only on a lost word that is not in
# EXPECT_LOST. The copy is refused unless exactly one line differs and it parses.
#   G448=abc bash prep0448a.sh      G448: the groups mk0448a.py applies (abc, ab, a, ac: for a bisect)
# It prints NEW_PINS, BE_PINS, EXPECT_LOST and the build line; chain0448a.sh reads them from this output.
set -u
export LC_ALL=C LANGUAGE=C
TREE=$HOME/src/KytyPlus; BTREE=$HOME/bc5-work/d19/export/backend; X=$HOME/bc5-work/exp0448; D=$X/dc; X39=$HOME/bc5-work/exp0439
G=${G448:-abc}
m8() { md5sum < "$1" | cut -c1-8; }
stop() { echo "prep0448a STOP: $*"; exit 1; }
[ -f "$X/mk0448a.py" ] || stop "mk0448a.py is not in $X"
[ -f "$TREE/src/bc5/replay_rule.hpp" ] && stop "the tree has replay_rule.hpp: not the live tree"
[ "$(m8 "$TREE/src/libs/bc5LleAgc.cpp")" = b479b513 ] || stop "the tree's unit is $(m8 "$TREE/src/libs/bc5LleAgc.cpp"), not b479b513 (the live shared builds' source)"
[ -f "$X39/d2/box439b3.sh" ] && [ -f "$X39/d2/build0438.py" ] || stop "exp 0439's box439b3.sh or build0438.py is not in $X39/d2"
rm -rf "$D"; mkdir -p "$D/new" "$D/be/src" "$D/be/include/bc5" "$D/mk" || stop mkdir
# the files box439b3.sh builds from, as exp 0439's prep takes them, plus the two units this bake adds (EXTRA_KY)
for f in src/libs/bc5LleAgc.cpp src/libs/ajm.cpp src/libs/ajm/atrac9_decoder.h src/graphics/presentation/videoOut.cpp src/graphics/presentation/window/window.cpp \
         src/main.cpp src/kernel/pthread.cpp src/libs/libAmpr.cpp src/bc5/switch_defaults.hpp src/bc5/dc0439.hpp src/bc5/cw0439.hpp src/bc5/fp0439.hpp src/bc5/dm0439.hpp \
         src/libs/audio.cpp src/libs/libNpCppWebApi.cpp; do
    cp "$TREE/$f" "$D/new/" || stop "copy $f"
done
for f in src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp include/bc5/ib_chain.hpp include/bc5/ds0439.hpp include/bc5/direct.hpp; do
    [ -f "$BTREE/$f" ] && { mkdir -p "$D/be/$(dirname "$f")"; cp "$BTREE/$f" "$D/be/$f" || stop "copy $f"; }
done
# mk0448a.py takes its seven files from one directory, by base name
MK="bc5LleAgc.cpp libAmpr.cpp audio.cpp atrac9_decoder.h libNpCppWebApi.cpp switch_defaults.hpp"
for f in $MK; do cp "$D/new/$f" "$D/mk/" || stop "mk copy $f"; done
cp "$D/be/src/direct.cpp" "$D/mk/" || stop "mk copy direct.cpp"
python3 -I "$X/mk0448a.py" --groups "$G" "$D/mk" || stop "mk0448a.py (groups $G)"
for f in $MK; do
    s=$(find "$TREE/src" -name "$f" | head -1)
    echo "$f $(m8 "$s") -> $(m8 "$D/mk/$f"); +$(diff "$s" "$D/mk/$f" | grep -c '^>') -$(diff "$s" "$D/mk/$f" | grep -c '^<')"
    cp "$D/mk/$f" "$D/new/$f" || stop "copy back $f"
done
echo "direct.cpp $(m8 "$BTREE/src/direct.cpp") -> $(m8 "$D/mk/direct.cpp"); +$(diff "$BTREE/src/direct.cpp" "$D/mk/direct.cpp" | grep -c '^>') -$(diff "$BTREE/src/direct.cpp" "$D/mk/direct.cpp" | grep -c '^<')"
cp "$D/mk/direct.cpp" "$D/be/src/direct.cpp" || stop "copy back direct.cpp"
# the words this bake takes out of the binaries: the three label-reset names (group a, normal build only) and the
# ignored words (group c); a lost word outside this list stops the build script
LOST=""
case $G in *a*) LOST="$LOST BC5_DIRECT_RESET_REPLAY_ACB BC5_DIRECT_RESET_LABELS BC5_DIRECT_RESET_LABEL_JOURNAL" ;; esac
case $G in *c*) LOST="$LOST BC5_FAULT_RECORD BC5_DIRECT_COMPUTE_RING BC5_DIRECT_IB_MAX_DW BC5_DIRECT_PREFIX_ALL BC5_DIRECT_SOFT_WAIT_MS KYTY_BC5_AMM_SETBUFFER_GUARD KYTY_BC5_APR_READAHEAD KYTY_BC5_APR_SYNC KYTY_BC5_AT9_VIBRATION KYTY_BC5_NP_SESSION_V2 KYTY_BC5_PAD_PW_PROPS KYTY_BC5_PAD_RUMBLE_FALLBACK KYTY_BC5_SWITCH_DEFAULTS BC5_GUARD_FORGET" ;; esac
# the build script: exp 0439's, one line changed
OLD='    [ -z "$lost" ] || stop "$v lost words: $lost"'
NEW='    for w in $lost; do case " ${EXPECT_LOST:-} " in *" $w "*) ;; *) stop "$v lost $w, which this bake does not remove" ;; esac; done # exp 0448: words lost on purpose'
grep -qxF "$OLD" "$X39/d2/box439b3.sh" || stop "box439b3.sh's lost-words line is not the one this prep changes"
awk -v old="$OLD" -v new="$NEW" '$0 == old { print new; next } { print }' "$X39/d2/box439b3.sh" > "$D/box0448.sh" || stop "derive box0448.sh"
n=$(diff "$X39/d2/box439b3.sh" "$D/box0448.sh" | grep -c '^>')
[ "$n" = 1 ] && bash -n "$D/box0448.sh" || stop "the derived build script has $n changed lines (not 1) or does not parse"
cp "$X39/d2/build0438.py" "$D/" || stop build0438.py
NEW_PINS=$(cd "$D/new" && for f in *; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
BE_PINS=$(cd "$D/be" && find . -type f | sed 's#^\./##' | sort | while read -r f; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
echo "GROUPS=\"$G\""; echo "NEW_PINS=\"$NEW_PINS\""; echo "BE_PINS=\"$BE_PINS\""; echo "EXPECT_LOST=\"${LOST# }\""
echo "build: cd $D && BASE_PINS=\"<shared() now>\" NEW_PINS=... BE_PINS=... EXPECT_LOST=... UNITS_BE=\"src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp\" B2_HOST=1 EXTRA_KY=\"src/libs/audio.cpp src/libs/libNpCppWebApi.cpp\" E_DIR=$X/d/priv448a bash $D/box0448.sh"
