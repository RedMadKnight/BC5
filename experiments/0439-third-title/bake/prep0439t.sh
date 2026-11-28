#!/usr/bin/env bash
# BC5 exp 0439, bake 0439t: the candidate's inputs, from the LIVE shared tree (~/src/KytyPlus, the backend export
# ~/bc5-work/d19/export/backend), into ~/bc5-work/exp0439/d2bake/{new,be}; nothing shared is written. new/ = the tree's
# files box439b3.sh builds, unchanged, except bc5LleAgc.cpp (mkbake439.py) and replay_rule.hpp (added); be/ = the export's
# backend units unchanged. Then boxbake439.sh (= box439b3.sh + the replay_rule.hpp copy) builds normal and lean into
# d2/priv439t with the strings check (words gained: only BC5_0439_REPLAY_HOST_ONLY; none lost; the lean count).
#   bash prep0439t.sh            prepare and print the pins; then the build line
set -u
TREE=$HOME/src/KytyPlus; BTREE=$HOME/bc5-work/d19/export/backend; X=$HOME/bc5-work/exp0439; D=$X/d2bake; B=$X/bake
m8() { md5sum < "$1" | cut -c1-8; }
stop() { echo "prep0439t STOP: $*"; exit 1; }
[ "$(m8 "$TREE/src/libs/bc5LleAgc.cpp")" = b479b513 ] || stop "the tree's unit is not b479b513 (the live shared builds' source)"
rm -rf "$D"; mkdir -p "$D/new" "$D/be/src" "$D/be/include/bc5" || stop mkdir
for f in src/libs/bc5LleAgc.cpp src/libs/ajm.cpp src/libs/ajm/atrac9_decoder.h src/graphics/presentation/videoOut.cpp src/graphics/presentation/window/window.cpp \
         src/main.cpp src/kernel/pthread.cpp src/libs/libAmpr.cpp src/bc5/switch_defaults.hpp src/bc5/dc0439.hpp src/bc5/cw0439.hpp src/bc5/fp0439.hpp src/bc5/dm0439.hpp; do
    cp "$TREE/$f" "$D/new/" || stop "copy $f"
done
for f in src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp include/bc5/ib_chain.hpp include/bc5/ds0439.hpp include/bc5/direct.hpp; do
    [ -f "$BTREE/$f" ] && { mkdir -p "$D/be/$(dirname "$f")"; cp "$BTREE/$f" "$D/be/$f"; }
done
python3 -I "$B/mkbake439.py" "$D/new/bc5LleAgc.cpp" || stop mkbake439
cp "$B/replay_rule.hpp" "$D/new/replay_rule.hpp" || stop "replay_rule.hpp"
echo "unit $(m8 "$TREE/src/libs/bc5LleAgc.cpp") -> $(m8 "$D/new/bc5LleAgc.cpp"); diff +$(diff "$TREE/src/libs/bc5LleAgc.cpp" "$D/new/bc5LleAgc.cpp" | grep -c '^>') -$(diff "$TREE/src/libs/bc5LleAgc.cpp" "$D/new/bc5LleAgc.cpp" | grep -c '^<')"
NEW_PINS=$(cd "$D/new" && for f in *; do printf '%s=%s ' "$f" "$(m8 "$f")"; done); BE_PINS=$(cd "$D/be" && find . -type f | sed 's#^\./##' | sort | while read -r f; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
echo "NEW_PINS=\"$NEW_PINS\""; echo "BE_PINS=\"$BE_PINS\""
sed -e 's#^    \&\& { \[ ! -f "\$N/tc0439.hpp" \] || cp "\$N/tc0439.hpp" "\$S/kyty/src/bc5/"; } \\$#    \&\& cp "$N/replay_rule.hpp" "$S/kyty/src/bc5/" \&\& { [ ! -f "$N/tc0439.hpp" ] || cp "$N/tc0439.hpp" "$S/kyty/src/bc5/"; } \\#' \
    "$X/d2/box439b3.sh" > "$D/boxbake439.sh"
[ "$(diff "$X/d2/box439b3.sh" "$D/boxbake439.sh" | grep -c '^>')" = 1 ] || stop "boxbake439.sh is not box439b3.sh plus one line"
cp "$X/d2/build0438.py" "$D/" || stop build0438.py
echo "build: cd $D && BASE_PINS=\"<shared() now>\" NEW_PINS=... BE_PINS=... UNITS_BE=\"src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp\" B2_HOST=1 EXTRA_GAINED=BC5_0439_REPLAY_HOST_ONLY E_DIR=$X/d2/priv439t bash boxbake439.sh"
