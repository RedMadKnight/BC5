#!/usr/bin/env bash
# BC5 exp 0439 (tag gf439): the candidate's inputs from the LIVE shared tree alone (KytyPlus f266548 + series 0001-0003),
# into ~/bc5-work/exp0439/d2gf/{new,be}; nothing shared is written:
#   new/ = the files box439b3.sh builds, from the tree: bc5LleAgc.cpp with mkgf439.py (the first-write rule), and
#          switch_defaults.hpp with mkbase448.py (sl439b, on bake 0448a: PASS_CONTEXT_CONTROL as a kSoft row; the title-keyed
#          table and the neutral warning are the bake's own now, settingsOverlay.cpp the tree's); plus bc5/gf439.hpp
#   be/  = the export's backend units, direct.cpp with mkbase448.py's piece-lists fix (BC5_0439_PIECE_WAITS)
# Then a copy of box439b3.sh (this kit's own, with the debug-stripped word count) in d2gf with one line that copies gf439.hpp
# into the build tree.
#   bash prepgf439.sh            prepare and print the pins; then the build line
set -u
TREE=$HOME/src/KytyPlus; BTREE=$HOME/bc5-work/d19/export/backend; X=$HOME/bc5-work/exp0439; D=${GF_D:-$X/d2gf}; F=$X/gf439; B=$X/bake # GF_D: another input folder (a second form beside a running chain)
m8() { md5sum < "$1" | cut -c1-8; }
stop() { echo "prepgf439 STOP: $*"; exit 1; }
[ -f "$TREE/src/bc5/replay_rule.hpp" ] && stop "the tree has replay_rule.hpp: not the live tree"
[ "$(m8 "$TREE/src/libs/bc5LleAgc.cpp")" = 49237a33 ] || stop "the tree unit is not 49237a33 (bake 0448a, the live shared builds source)" # sl439b: was b479b513
[ -f "$F/box439b3.sh" ] || stop "no box439b3.sh in $F"
rm -rf "$D"; mkdir -p "$D/new" "$D/be/src" "$D/be/include/bc5" || stop mkdir
for f in src/libs/bc5LleAgc.cpp src/libs/ajm.cpp src/libs/ajm/atrac9_decoder.h src/graphics/presentation/videoOut.cpp src/graphics/presentation/window/window.cpp \
         src/main.cpp src/kernel/pthread.cpp src/libs/libAmpr.cpp src/bc5/switch_defaults.hpp src/bc5/dc0439.hpp src/bc5/cw0439.hpp src/bc5/fp0439.hpp src/bc5/dm0439.hpp \
         src/graphics/presentation/settingsOverlay.cpp src/libs/audio.cpp src/libs/libNpCppWebApi.cpp; do # sl439b: the last two (and settingsOverlay) compiled from the tree: the shared build dirs hold their pre-0448a objects
    cp "$TREE/$f" "$D/new/" || stop "copy $f"
done
for f in src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp include/bc5/ib_chain.hpp include/bc5/ds0439.hpp include/bc5/direct.hpp; do
    [ -f "$BTREE/$f" ] && { mkdir -p "$D/be/$(dirname "$f")"; cp "$BTREE/$f" "$D/be/$f"; }
done
# sl439b (11-29): bake 0448a holds mknb439's title-table and warning edits; mkbase448.py applies the other two (PASS_CONTEXT_CONTROL
# row, piece waits); settingsOverlay.cpp stays the tree's
python3 -I "$F/mkbase448.py" "$D/new/switch_defaults.hpp" "$D/be/src/direct.cpp" || stop mkbase448
python3 -I "$F/mkgf439.py" "$D/new/bc5LleAgc.cpp" || stop mkgf439
cp "$F/include/bc5/gf439.hpp" "$D/new/gf439.hpp" || stop gf439.hpp
grep -q 'BC5_DIRECT_EAGER_GPU_WRITE", "1"' "$D/new/switch_defaults.hpp" && stop "an EAGER_GPU_WRITE row is in kSoft"
for f in bc5LleAgc.cpp switch_defaults.hpp settingsOverlay.cpp; do s=$(find "$TREE/src" -name "$f" | head -1)
    echo "$f $(m8 "$s") -> $(m8 "$D/new/$f"); +$(diff "$s" "$D/new/$f" | grep -c '^>') -$(diff "$s" "$D/new/$f" | grep -c '^<')"; done
echo "direct.cpp $(m8 "$BTREE/src/direct.cpp") -> $(m8 "$D/be/src/direct.cpp"); +$(diff "$BTREE/src/direct.cpp" "$D/be/src/direct.cpp" | grep -c '^>')"
NEW_PINS=$(cd "$D/new" && for f in *; do printf '%s=%s ' "$f" "$(m8 "$f")"; done); BE_PINS=$(cd "$D/be" && find . -type f | sed 's#^\./##' | sort | while read -r f; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
echo "NEW_PINS=\"$NEW_PINS\""; echo "BE_PINS=\"$BE_PINS\""
sed -e 's#^    \&\& { \[ ! -f "\$N/tc0439.hpp" \] || cp "\$N/tc0439.hpp" "\$S/kyty/src/bc5/"; } \\$#    \&\& cp "$N/gf439.hpp" "$S/kyty/src/bc5/" \&\& { [ ! -f "$N/tc0439.hpp" ] || cp "$N/tc0439.hpp" "$S/kyty/src/bc5/"; } \\#' \
    "$F/box439b3.sh" > "$D/boxgf439.sh"
[ "$(diff "$F/box439b3.sh" "$D/boxgf439.sh" | grep -c '^>')" = 1 ] || stop "boxgf439.sh is not box439b3.sh plus one line"
cp "$X/d2/build0438.py" "$D/" || stop build0438.py
echo "build: cd $D && BASE_PINS=... NEW_PINS=... BE_PINS=... B2_HOST=1 EXTRA_KY=src/graphics/presentation/settingsOverlay.cpp EXTRA_GAINED=... E_DIR=<privgf or privgf2> bash $D/boxgf439.sh"
