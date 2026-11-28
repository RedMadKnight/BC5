#!/usr/bin/env bash
# 11-27 (tag va439c2, prep439g): as prep439f plus mkcc439be.py (the coalescer kept inside one 2-MiB block, below 2 MiB).
# BC5 exp 0439 (tag e439, 11-26 evening): the diagnosis kit rebased onto the stage-1 shared tree (exp 0446's bake of
# 11-26: unit b479b513, backend direct.cpp d2c84495). Stage 1 already carries bake 2 (mkb2439's ib/fl/ae/pc/cw/lw/fw/
# ds/fp439 and the defaults rows), vl439 with vlon439 (the flip label, on unless "0"), dm439 in ajm.cpp, pcc439 in the
# backend and bake 2's backend half (b2-ib-be.diff, b2be439). So, against prep439d.sh: no mkb2439, no mkvl439, no
# mkdm439b, no b2-ib-be.diff / b2be439; the headers and videoOut.cpp come from the tree; CS_VLON must stay unset.
# Everything else is prep439d.sh's chain unchanged. Writes ~/bc5-work/exp0439/d2/{new,be} only; nothing shared.
#   prep439e.sh        (on the box, in ~/bc5-work/exp0439/k439; slot439cs.sh runs it when CS_PREP=e)
set -u
K=$(cd "$(dirname "$0")" && pwd); D=$HOME/bc5-work/exp0439/d2; TREE=$HOME/src/KytyPlus; BTREE=$HOME/bc5-work/d19/export/backend
stop() { echo "prep439e STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
[ "$(m8 "$TREE/src/libs/bc5LleAgc.cpp")" = b479b513 ] || stop "the tree's unit is not stage 1's b479b513"
[ "$(m8 "$BTREE/src/direct.cpp")" = d2c84495 ] || stop "the backend's direct.cpp is not stage 1's d2c84495"
grep -q "tag vlon439" "$TREE/src/libs/bc5LleAgc.cpp" && grep -q "tag ae439" "$TREE/src/libs/bc5LleAgc.cpp" || stop "the tree's unit lacks bake 2 / vl439"
grep -q "tag dm439" "$TREE/src/libs/ajm.cpp" || stop "the tree's ajm.cpp lacks dm439"
rm -rf "$D/tmp" "$D/new" "$D/be"; mkdir -p "$D/tmp" "$D/new" "$D/be/src" "$D/be/include/bc5" "$D/tmp/bt/backend" || stop mkdir
python3 -I "$K/mkbl439.py" "$TREE/src/libs/bc5LleAgc.cpp" "$D/new/bc5LleAgc.cpp" || stop mkbl439
cp "$TREE/src/graphics/presentation/videoOut.cpp" "$TREE/src/bc5/switch_defaults.hpp" "$TREE/src/bc5/dc0439.hpp" "$TREE/src/bc5/cw0439.hpp" "$D/new/" || stop "copy the tree's headers"
cp "$K/fp0439.hpp" "$D/new/fp0439.hpp" || stop "fp0439.hpp (with vl439's flip_label_waits)"
cmp -s "$K/fp0439.hpp" "$TREE/src/bc5/fp0439.hpp" || echo "note: the kit's fp0439.hpp differs from the tree's ($(m8 "$TREE/src/bc5/fp0439.hpp"))"
cp "$TREE/src/libs/ajm.cpp" "$TREE/src/libs/ajm/atrac9_decoder.h" "$TREE/src/bc5/dm0439.hpp" "$D/new/" || stop "copy ajm (dm439 is in the tree)"
python3 -I "$K/mkap439.py" "$TREE/src/libs/libAmpr.cpp" "$D/new/libAmpr.cpp" || stop mkap439
cp "$TREE/src/main.cpp" "$TREE/src/kernel/pthread.cpp" "$D/new/" || stop "copy main.cpp / pthread.cpp"
python3 -I "$K/mkwt439.py" "$TREE/src/graphics/presentation/window/window.cpp" "$D/new/window.cpp" || stop mkwt439
python3 -I "$K/mktc439.py" "$TREE/src/libs/controller.cpp" "$D/new/window.cpp" "$D/new" && cp "$K/tc0439.hpp" "$D/new/" || stop mktc439
python3 -I "$K/mksr439b.py" "$D/new/bc5LleAgc.cpp" "$D/new/controller.cpp" "$D/new" && cp "$K/sr0439b.hpp" "$D/new/" || stop mksr439b
python3 -I "$K/mkpw439.py" "$D/new/bc5LleAgc.cpp" "$D/tmp/upw.cpp" && mv "$D/tmp/upw.cpp" "$D/new/bc5LleAgc.cpp" || stop mkpw439
python3 -I "$K/mkph439.py" "$D/new/bc5LleAgc.cpp" "$D/tmp/uph.cpp" && mv "$D/tmp/uph.cpp" "$D/new/bc5LleAgc.cpp" && cp "$K/pw0439.hpp" "$D/new/" || stop mkph439
python3 -I "$K/mksr439c.py" "$D/new/bc5LleAgc.cpp" "$D/tmp/usc.cpp" && mv "$D/tmp/usc.cpp" "$D/new/bc5LleAgc.cpp" && cp "$K/sr0439c.hpp" "$K/f4p0439.hpp" "$D/new/" || stop mksr439c
python3 -I "$K/mkvf439.py" "$TREE/src/libs/videoDec2Decoder.cpp" "$D/new/videoDec2Decoder.cpp" && cp "$K/vf0439.hpp" "$D/new/" || stop mkvf439
python3 -I "$K/mkvd439.py" "$TREE/src/libs/libVideoDec2.cpp" "$D/new/libVideoDec2.cpp" || stop mkvd439
cp -r "$BTREE/src" "$BTREE/include" "$D/tmp/bt/backend/" || stop "copy the backend"
python3 -I "$K/pw439patch.py" "$D/tmp/bt/backend/src/direct.cpp" && python3 -I "$K/mkdk439be.py" "$D/tmp/bt/backend/src/direct.cpp" && python3 -I "$K/mksr439cbe.py" "$D/tmp/bt/backend/src/direct.cpp" && python3 -I "$K/mkfn439be.py" "$D/tmp/bt/backend/src/direct.cpp" && python3 -I "$K/mkvd439be.py" "$D/tmp/bt/backend/src/direct.cpp" && python3 -I "$K/mkrd439be.py" "$D/tmp/bt/backend/src/direct.cpp" && python3 -I "$K/mkcc439be.py" "$D/tmp/bt/backend/src/direct.cpp" || stop "pw439patch / mkdk439be / mksr439cbe / mkfn439be / mkvd439be"
cp "$D/tmp/bt/backend/src/direct.cpp" "$D/tmp/bt/backend/src/policy.cpp" "$D/tmp/bt/backend/src/full_state.cpp" "$D/be/src/" \
    && cp "$D/tmp/bt/backend/include/bc5/ib_chain.hpp" "$K/ds0439.hpp" "$K/pw0439.hpp" "$K/dk0439.hpp" "$K/sr0439c.hpp" "$D/be/include/bc5/" || stop "copy the backend kit"
cmp -s "$K/ds0439.hpp" "$BTREE/include/bc5/ds0439.hpp" || echo "note: the kit's ds0439.hpp differs from the tree's"
cp "$K/box439b2.sh" "$K/build0438.py" "$D/" || stop "copy the build scripts"
echo "new:"; (cd "$D/new" && for f in *; do echo "$f=$(m8 "$f")"; done) | tr '\n' ' '; echo
echo "be:"; (cd "$D/be" && for f in src/direct.cpp src/full_state.cpp src/policy.cpp include/bc5/ib_chain.hpp include/bc5/ds0439.hpp include/bc5/pw0439.hpp include/bc5/dk0439.hpp include/bc5/sr0439c.hpp; do echo "$f=$(m8 "$f")"; done) | tr '\n' ' '; echo
