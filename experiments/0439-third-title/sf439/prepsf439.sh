#!/usr/bin/env bash
# BC5 exp 0439 (tag sf439): the candidate's inputs from the LIVE shared tree alone (KytyPlus f266548 + series 0001-0003, no
# kit path), into ~/bc5-work/exp0439/d2sf/{new,be}; nothing shared is written. new/ = the files box439b3.sh builds, from
# the tree, bc5LleAgc.cpp with mksf439.py, plus include/bc5/sf439.hpp; be/ = the export's backend units unchanged. Then a
# copy of box439b3.sh in d2sf (it reads new/ and be/ from its own directory) with one line that copies sf439.hpp into
# the build tree, as 0439t's boxbake439.sh did for its header.
#   bash prepsf439.sh            prepare and print the pins; then the build line
set -u
TREE=$HOME/src/KytyPlus; BTREE=$HOME/bc5-work/d19/export/backend; X=$HOME/bc5-work/exp0439; D=$X/d2sf; F=$X/sf439
m8() { md5sum < "$1" | cut -c1-8; }
stop() { echo "prepsf439 STOP: $*"; exit 1; }
[ -f "$TREE/src/bc5/replay_rule.hpp" ] && stop "the tree has replay_rule.hpp: not the live tree"
[ "$(m8 "$TREE/src/libs/bc5LleAgc.cpp")" = b479b513 ] || stop "the tree's unit is not b479b513 (the live shared builds' source)"
rm -rf "$D"; mkdir -p "$D/new" "$D/be/src" "$D/be/include/bc5" || stop mkdir
for f in src/libs/bc5LleAgc.cpp src/libs/ajm.cpp src/libs/ajm/atrac9_decoder.h src/graphics/presentation/videoOut.cpp src/graphics/presentation/window/window.cpp \
         src/main.cpp src/kernel/pthread.cpp src/libs/libAmpr.cpp src/bc5/switch_defaults.hpp src/bc5/dc0439.hpp src/bc5/cw0439.hpp src/bc5/fp0439.hpp src/bc5/dm0439.hpp; do
    cp "$TREE/$f" "$D/new/" || stop "copy $f"
done
for f in src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp include/bc5/ib_chain.hpp include/bc5/ds0439.hpp include/bc5/direct.hpp; do
    [ -f "$BTREE/$f" ] && { mkdir -p "$D/be/$(dirname "$f")"; cp "$BTREE/$f" "$D/be/$f"; }
done
python3 -I "$F/mksf439.py" "$D/new/bc5LleAgc.cpp" || stop mksf439
cp "$F/include/bc5/sf439.hpp" "$D/new/sf439.hpp" || stop sf439.hpp
echo "unit $(m8 "$TREE/src/libs/bc5LleAgc.cpp") -> $(m8 "$D/new/bc5LleAgc.cpp"); +$(diff "$TREE/src/libs/bc5LleAgc.cpp" "$D/new/bc5LleAgc.cpp" | grep -c '^>') -$(diff "$TREE/src/libs/bc5LleAgc.cpp" "$D/new/bc5LleAgc.cpp" | grep -c '^<')"
NEW_PINS=$(cd "$D/new" && for f in *; do printf '%s=%s ' "$f" "$(m8 "$f")"; done); BE_PINS=$(cd "$D/be" && find . -type f | sed 's#^\./##' | sort | while read -r f; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
echo "NEW_PINS=\"$NEW_PINS\""; echo "BE_PINS=\"$BE_PINS\""
sed -e 's#^    \&\& { \[ ! -f "\$N/tc0439.hpp" \] || cp "\$N/tc0439.hpp" "\$S/kyty/src/bc5/"; } \\$#    \&\& cp "$N/sf439.hpp" "$S/kyty/src/bc5/" \&\& { [ ! -f "$N/tc0439.hpp" ] || cp "$N/tc0439.hpp" "$S/kyty/src/bc5/"; } \\#' \
    "$X/d2/box439b3.sh" > "$D/boxsf439.sh"
[ "$(diff "$X/d2/box439b3.sh" "$D/boxsf439.sh" | grep -c '^>')" = 1 ] || stop "boxsf439.sh is not box439b3.sh plus one line"
cp "$X/d2/build0438.py" "$D/" || stop build0438.py
echo "build: cd $D && BASE_PINS=\"<shared() now>\" NEW_PINS=... BE_PINS=... UNITS_BE=\"src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp\" B2_HOST=1 EXTRA_GAINED=\"BC5_0439_SF_GUARD BC5_0439_SF_FENCE\" E_DIR=$X/d2/privsf bash $D/boxsf439.sh"
