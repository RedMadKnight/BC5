#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# BC5 exp 0443 section 33.58 (tag dpy443), the direct-display test build, step 1: the build's inputs from the LIVE shared
# tree (KytyPlus f266548 + main's series 0001-0003; the unit bc5LleAgc.cpp must be b479b513, videoOut.cpp 11f5e977) and
# the backend export (direct.cpp d2c84495, direct.hpp 77523d93), with mk0443d.py applied; then the presenter's objects
# (dpyobj443.sh). Everything is written under ~/bc5-work/exp0443/dd; nothing shared is written.
# The build script is exp 0439's box439b3.sh, taken UNCHANGED (the one word this build gains goes in through its
# EXTRA_GAINED; it loses none). Its helper build0438.py is taken as a copy with ONE line added: the link command gets
# the presenter's objects and libwayland-client from BC5_EXTRA_LINK (the archive keeps exactly its members). The copy is
# refused unless exactly one line differs and it compiles.
#   bash prep0443d.sh        (from ~/bc5-work/exp0443, where the kit lies: kit/ and display/)
# It prints NEW_PINS, BE_PINS, EXTRA_LINK and the build line; chain0443d.sh reads them from this output.
# Note for editing: no apostrophe inside a ${...} word.
set -u
export LC_ALL=C LANGUAGE=C
TREE=$HOME/src/KytyPlus; BTREE=$HOME/bc5-work/d19/export/backend; X=$HOME/bc5-work/exp0443; K=$X/kit443d; D=$X/dd; X39=$HOME/bc5-work/exp0439
m8() { md5sum < "$1" | cut -c1-8; }
stop() { echo "prep0443d STOP: $*"; exit 1; }
for f in mk0443d.py dpyobj443.sh; do [ -f "$K/$f" ] || stop "$f is not in $K"; done
[ -d "$K/display/include/bc5/display" ] && [ -d "$K/display/src/display" ] || stop "the display sources are not in $K/display"
[ -f "$TREE/src/bc5/replay_rule.hpp" ] && stop "the tree has replay_rule.hpp: not the live tree"
[ "$(m8 "$TREE/src/libs/bc5LleAgc.cpp")" = b479b513 ] || stop "the tree's unit is $(m8 "$TREE/src/libs/bc5LleAgc.cpp"), not b479b513 (the live shared builds' source)"
[ "$(m8 "$TREE/src/graphics/presentation/videoOut.cpp")" = 11f5e977 ] || stop "the tree's videoOut.cpp is $(m8 "$TREE/src/graphics/presentation/videoOut.cpp"), not 11f5e977"
[ "$(m8 "$BTREE/src/direct.cpp")" = d2c84495 ] || stop "the export's direct.cpp is $(m8 "$BTREE/src/direct.cpp"), not d2c84495"
[ "$(m8 "$BTREE/include/bc5/direct.hpp")" = 77523d93 ] || stop "the export's direct.hpp is $(m8 "$BTREE/include/bc5/direct.hpp"), not 77523d93"
[ -f "$X39/d2/box439b3.sh" ] && [ -f "$X39/d2/build0438.py" ] || stop "exp 0439's box439b3.sh or build0438.py is not in $X39/d2"
rm -rf "$D"; mkdir -p "$D/new" "$D/be/src" "$D/be/include/bc5" "$D/mk" || stop mkdir
# the files box439b3.sh builds from, as exp 0439's prep takes them (exp 0448's prep0448a.sh: the same list)
for f in src/libs/bc5LleAgc.cpp src/libs/ajm.cpp src/libs/ajm/atrac9_decoder.h src/graphics/presentation/videoOut.cpp src/graphics/presentation/window/window.cpp \
         src/main.cpp src/kernel/pthread.cpp src/libs/libAmpr.cpp src/bc5/switch_defaults.hpp src/bc5/dc0439.hpp src/bc5/cw0439.hpp src/bc5/fp0439.hpp src/bc5/dm0439.hpp; do
    cp "$TREE/$f" "$D/new/" || stop "copy $f"
done
for f in src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp include/bc5/ib_chain.hpp include/bc5/ds0439.hpp include/bc5/direct.hpp; do
    [ -f "$BTREE/$f" ] && { mkdir -p "$D/be/$(dirname "$f")"; cp "$BTREE/$f" "$D/be/$f" || stop "copy $f"; }
done
cp "$D/new/bc5LleAgc.cpp" "$D/new/videoOut.cpp" "$D/be/src/direct.cpp" "$D/be/include/bc5/direct.hpp" "$D/mk/" || stop "mk copies"
python3 -I "$K/mk0443d.py" "$D/mk" || stop "mk0443d.py"
for p in new/bc5LleAgc.cpp:src/libs/bc5LleAgc.cpp new/videoOut.cpp:src/graphics/presentation/videoOut.cpp; do
    t=${p%%:*}; s=$TREE/${p#*:}; b=$(basename "$t")
    echo "$b $(m8 "$s") -> $(m8 "$D/mk/$b"); +$(diff "$s" "$D/mk/$b" | grep -c '^>') -$(diff "$s" "$D/mk/$b" | grep -c '^<')"
    cp "$D/mk/$b" "$D/$t" || stop "copy back $b"
done
for p in be/src/direct.cpp:src/direct.cpp be/include/bc5/direct.hpp:include/bc5/direct.hpp; do
    t=${p%%:*}; s=$BTREE/${p#*:}; b=$(basename "$t")
    echo "$b $(m8 "$s") -> $(m8 "$D/mk/$b"); +$(diff "$s" "$D/mk/$b" | grep -c '^>') -$(diff "$s" "$D/mk/$b" | grep -c '^<')"
    cp "$D/mk/$b" "$D/$t" || stop "copy back $b"
done
# build0438.py with one line added: the presenter's objects and libwayland-client at the end of the link command
OLD='argv[argv.index("-o") + 1] = out_bin'
grep -qxF "$OLD" "$X39/d2/build0438.py" || stop "build0438.py's output line is not the one this prep follows"
awk -v old="$OLD" '{ print } $0 == old { print "argv += shlex.split(os.environ.get(\"BC5_EXTRA_LINK\", \"\"))  # exp 0443 (tag dpy443): the presenter objects" }' \
    "$X39/d2/build0438.py" > "$D/build0438.py" || stop "derive build0438.py"
n=$(diff "$X39/d2/build0438.py" "$D/build0438.py" | grep -c '^>')
[ "$n" = 1 ] && python3 -I -m py_compile "$D/build0438.py" || stop "the derived build0438.py has $n added lines (not 1) or does not compile"
rm -rf "$D/__pycache__"
cp "$X39/d2/box439b3.sh" "$D/box0443d.sh" && cmp -s "$X39/d2/box439b3.sh" "$D/box0443d.sh" && bash -n "$D/box0443d.sh" || stop "copy box439b3.sh"
# the presenter's objects, with the host toolchain (the shared builds' own: dpyobj443.sh takes the flags from their compdb)
[ -r "$HOME/bc5-toolchain/env.sh" ] || stop "no ~/bc5-toolchain/env.sh"
( set +u; . "$HOME/bc5-toolchain/env.sh"; nice -n 19 bash "$K/dpyobj443.sh" "$K/display" "$D/dpyobj" ) > "$D/dpyobj.out" 2>&1 || { tail -20 "$D/dpyobj.out"; stop "dpyobj443.sh"; }
EXTRA_LINK=$(sed -n 's/^EXTRA_LINK="\(.*\)"$/\1/p' "$D/dpyobj.out")
[ -n "$EXTRA_LINK" ] || stop "dpyobj443.sh printed no EXTRA_LINK"
grep -a 'dpyobj443: \(errors\|flags\)' "$D/dpyobj.out" | cut -c1-300
NEW_PINS=$(cd "$D/new" && for f in *; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
BE_PINS=$(cd "$D/be" && find . -type f | sed 's#^\./##' | sort | while read -r f; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
echo "NEW_PINS=\"$NEW_PINS\""; echo "BE_PINS=\"$BE_PINS\""; echo "EXTRA_LINK=\"$EXTRA_LINK\""
echo "build: cd $D && BASE_PINS=\"<shared() now>\" NEW_PINS=... BE_PINS=... EXTRA_GAINED=BC5_DIRECT_DISPLAY BC5_EXTRA_LINK=... UNITS_BE=\"src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp\" B2_HOST=1 E_DIR=$X/d/priv443d bash $D/box0443d.sh"
