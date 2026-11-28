#!/usr/bin/env bash
# BC5 exp 0439, the next bake 0439n: the candidate's inputs, from the LIVE shared tree (KytyPlus f266548 + main's series
# 0001-0003; bake 0439t was withdrawn on 11-28, so no patch 0004 and no replay rule), the backend export
# ~/bc5-work/d19/export/backend, into ~/bc5-work/exp0439/d2nb/{new,be}; nothing shared is written. new/ = the files
# box439b3.sh builds, from the tree, with mknb439.py applied to switch_defaults.hpp and settingsOverlay.cpp; be/ = the
# export's backend units with mknb439.py's direct.cpp edit. The three exp 0442 words get the outcome cknb439.sh onoff wrote
# to nb-verdict.txt (its line "mknb439 args: ..."); no verdict file, no prep.
#   bash prepnb439.sh            prepare and print the pins; then the build line
set -u
TREE=$HOME/src/KytyPlus; BTREE=$HOME/bc5-work/d19/export/backend; X=$HOME/bc5-work/exp0439; D=$X/d2nb; B=$X/bake
m8() { md5sum < "$1" | cut -c1-8; }
stop() { echo "prepnb439 STOP: $*"; exit 1; }
V=$X/k439/raw/nb-verdict.txt
[ -s "$V" ] || stop "no $V: run cknb439.sh onoff first"
ARGS=$(grep -a '^mknb439 args:' "$V" | tail -1 | cut -d: -f2-)
grep -aq '^STOP' "$V" && stop "the verdict says STOP: $(grep -a '^STOP' "$V" | head -1)"
# the live tree, not a swapped one: no replay rule, the live builds' unit
[ -f "$TREE/src/bc5/replay_rule.hpp" ] && stop "the tree has replay_rule.hpp: not the live tree 0439n is based on (0439t was withdrawn)"
[ "$(m8 "$TREE/src/libs/bc5LleAgc.cpp")" = b479b513 ] || stop "the tree's unit is not b479b513 (the live shared builds' source)"
rm -rf "$D"; mkdir -p "$D/new" "$D/be/src" "$D/be/include/bc5" || stop mkdir
for f in src/libs/bc5LleAgc.cpp src/libs/ajm.cpp src/libs/ajm/atrac9_decoder.h src/graphics/presentation/videoOut.cpp src/graphics/presentation/window/window.cpp \
         src/main.cpp src/kernel/pthread.cpp src/libs/libAmpr.cpp src/bc5/switch_defaults.hpp src/bc5/dc0439.hpp src/bc5/cw0439.hpp src/bc5/fp0439.hpp src/bc5/dm0439.hpp \
         src/graphics/presentation/settingsOverlay.cpp; do
    cp "$TREE/$f" "$D/new/" || stop "copy $f"
done
for f in src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp include/bc5/ib_chain.hpp include/bc5/ds0439.hpp include/bc5/direct.hpp; do
    [ -f "$BTREE/$f" ] && { mkdir -p "$D/be/$(dirname "$f")"; cp "$BTREE/$f" "$D/be/$f"; }
done
# shellcheck disable=SC2086
python3 -I "$B/mknb439.py" "$D/new/switch_defaults.hpp" "$D/be/src/direct.cpp" "$D/new/settingsOverlay.cpp" $ARGS || stop mknb439
for f in switch_defaults.hpp settingsOverlay.cpp; do s=$(find "$TREE/src" -name "$f" | head -1)
    echo "$f $(m8 "$s") -> $(m8 "$D/new/$f"); +$(diff "$s" "$D/new/$f" | grep -c '^>') -$(diff "$s" "$D/new/$f" | grep -c '^<')"; done
echo "direct.cpp $(m8 "$BTREE/src/direct.cpp") -> $(m8 "$D/be/src/direct.cpp"); +$(diff "$BTREE/src/direct.cpp" "$D/be/src/direct.cpp" | grep -c '^>')"
NEW_PINS=$(cd "$D/new" && for f in *; do printf '%s=%s ' "$f" "$(m8 "$f")"; done); BE_PINS=$(cd "$D/be" && find . -type f | sed 's#^\./##' | sort | while read -r f; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
echo "NEW_PINS=\"$NEW_PINS\""; echo "BE_PINS=\"$BE_PINS\""
cp "$X/d2/build0438.py" "$D/" || stop build0438.py
echo "build: cd $D && BASE_PINS=\"<shared() now>\" NEW_PINS=... BE_PINS=... UNITS_BE=\"src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp\" B2_HOST=1 EXTRA_KY=src/graphics/presentation/settingsOverlay.cpp EXTRA_GAINED=BC5_0439_PIECE_WAITS E_DIR=$X/d2/priv439n bash $X/d2/box439b3.sh"
