#!/usr/bin/env bash
# BC5 exp 0444 (tag x444): the third title's private build with BC5_DIRECT_GPU_WAITS, as exp 0439's diagnosis build on
# bake 2 (7277b404's inputs, ~/bc5-work/exp0439/d2 from k439/prep439d.sh) plus exp 0444, and WITHOUT pw439. Pieces get
# pw439 mode 1 in both worlds through gpu_waits::for_piece, and mode 2's effect under the switch.
# CPU only: writes ~/bc5-work/exp0444/x444 and nothing else. Every input and output is pinned by md5. The laptop reproduced
# each one on 2026-11-23 from the same bases (unit ea564dbd, backend direct.cpp 9956715f).
#   unit:    d2/new/bc5LleAgc.cpp (b34a7a26: mkb2439 + mkbl439 + mkvl439 + mksr439b) -> mk444.py -> 495a878b
#   backend: bake 1c+1d's backend (direct.cpp 9956715f) + k439/b2-ib-be.diff + b2be439.py = 4d870ac7 (prep439d before
#            its pw439 step), then be444.diff (this branch's direct.cpp edits) + mkbe444.py -> fd48e78f
#   headers: gpu_waits.hpp and compute_pin.hpp into be/include/bc5 and new/ (the copied box439b2.sh copies them to
#            both include roots)
# Then build with exp 0439's box439b2.sh, copied into x444: the same call as 7277b404's, with E_DIR=$X/priv,
# EXTRA_GAINED="BC5_DIRECT_GPU_WAITS" and the NEW_PINS/BE_PINS this script prints.
#   bash ~/bc5-work/exp0444/kit/prep444x.sh     (on the box, after the top's word; CPU only)
set -u
export LC_ALL=C
W=$HOME/bc5-work; K=$W/exp0444/kit; KS=$W/exp0444/src/backend/include/bc5; D2=$W/exp0439/d2; K439=$W/exp0439/k439; BTREE=$W/d19/export/backend; X=$W/exp0444/x444
stop() { echo "prep444x STOP: $*"; exit 1; }
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
pin() { [ "$(m8 "$1")" = "$2" ] || stop "$1 is $(m8 "$1"), not $2"; }
pgrep '^kyty_emulator' > /dev/null && stop "an emulator runs"
pin "$D2/new/bc5LleAgc.cpp" b34a7a26
pin "$BTREE/src/direct.cpp" 9956715f
for f in mk444.py mkbe444.py be444.diff; do [ -f "$K/$f" ] || stop "kit/$f missing"; done
for f in gpu_waits.hpp compute_pin.hpp; do [ -f "$KS/$f" ] || stop "the shipped source has no include/bc5/$f"; done
[ -f "$D2/box439b2.sh" ] && [ -f "$D2/build0438.py" ] || stop "d2 has no box439b2.sh / build0438.py (prep439d.sh copies them)"
rm -rf "$X"; mkdir -p "$X/tmp/b1/src" "$X/tmp/bt/backend" || stop mkdir
cp -r "$D2/new" "$D2/be" "$D2/box439b2.sh" "$D2/build0438.py" "$X/" || stop "copy d2"

# the backend before pw439 (prep439d's own steps up to b2be439)
cp -r "$BTREE/src" "$BTREE/include" "$X/tmp/bt/backend/" && cp "$BTREE/src/direct.cpp" "$BTREE/src/policy.cpp" "$BTREE/src/full_state.cpp" "$X/tmp/b1/src/" || stop "copy the backend"
(cd "$X/tmp/bt" && git apply --reject -p1 "$K439/b2-ib-be.diff" > "$X/tmp/patch.out" 2>&1)
echo "b2-ib-be.diff: $(grep -c 'Rejected hunk' "$X/tmp/patch.out") hunks rejected (2 expected, placed by b2be439)"
B2BE_DIRECT=9956715f python3 -I "$K439/b2be439.py" "$X/tmp/b1" "$X/tmp/bt/backend" || stop b2be439
pin "$X/tmp/bt/backend/src/direct.cpp" 4d870ac7
for f in src/policy.cpp src/full_state.cpp include/bc5/ib_chain.hpp; do cmp -s "$X/tmp/bt/backend/$f" "$X/be/$f" || stop "be/$f differs from d2's"; done

# exp 0444's backend edits
patch -o "$X/tmp/p.cpp" "$X/tmp/bt/backend/src/direct.cpp" < "$K/be444.diff" > "$X/tmp/p.out" 2>&1
[ "$(grep -c 'FAILED at' "$X/tmp/p.out")" = 2 ] || { cat "$X/tmp/p.out"; stop "be444.diff: not exactly the 2 rejects mkbe444 places"; }
python3 -I "$K/mkbe444.py" "$X/tmp/bt/backend/src/direct.cpp" "$X/tmp/p.cpp" "$X/be/src/direct.cpp" || stop mkbe444
pin "$X/be/src/direct.cpp" fd48e78f

# the unit
python3 -I "$K/mk444.py" "$D2/new/bc5LleAgc.cpp" "$X/new/bc5LleAgc.cpp" || stop mk444
pin "$X/new/bc5LleAgc.cpp" 495a878b

# the two headers, and the copied build script taught to copy them to both include roots
cp "$KS/gpu_waits.hpp" "$KS/compute_pin.hpp" "$X/be/include/bc5/" && cp "$KS/gpu_waits.hpp" "$KS/compute_pin.hpp" "$X/new/" || stop "copy headers"
A='    && cp "$B/src/direct.cpp" "$B/src/full_state.cpp" "$B/src/policy.cpp" "$S/backend/src/"'
[ "$(grep -cF -- "$A" "$X/box439b2.sh")" = 1 ] || stop "box439b2.sh: the backend copy line is not there exactly once"
python3 -I - "$X/box439b2.sh" "$A" << 'EOF' || stop "box439b2.sh edit"
import sys
p, a = sys.argv[1], sys.argv[2]
s = open(p, newline='').read()
add = ('    && cp "$B/include/bc5/gpu_waits.hpp" "$B/include/bc5/compute_pin.hpp" "$S/backend/include/bc5/"'
       ' && cp "$B/include/bc5/gpu_waits.hpp" "$B/include/bc5/compute_pin.hpp" "$S/kyty/src/bc5/" \\\n')
assert s.count(a) == 1
s = s.replace(a, add + a)
open(p, 'w', newline='').write(s)
EOF
bash -n "$X/box439b2.sh" || stop "box439b2.sh does not parse after the edit"
echo "x444 ready in $X"
echo "NEW_PINS: $(cd "$X/new" && for f in *; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)"
echo "BE_PINS: $(cd "$X/be" && for f in src/direct.cpp src/full_state.cpp src/policy.cpp include/bc5/ib_chain.hpp include/bc5/ds0439.hpp include/bc5/gpu_waits.hpp include/bc5/compute_pin.hpp; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)"
echo "build: cd $X && E_DIR=$X/priv EXTRA_GAINED=BC5_DIRECT_GPU_WAITS <7277b404's BASE_PINS/EXTRA_KY> NEW_PINS=... BE_PINS=... bash box439b2.sh"
