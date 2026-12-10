#!/usr/bin/env bash
# BC5 exp 0451 (u63, build451x.sh): as build451w.sh, on bake 0453 (kit u1 + host copy cuts 1 3 4 7 p2 p5 a6 + mb451):
# the base is exp 0453's private build priv453-final (the shared binaries' own sources: unit 81e2e825, normal 32024220,
# lean b0c8428e), the shared archive b2fc1766 and the export direct.cpp 6b43109a. Nothing shared is written.
# BC5 exp 0451 (u24, build451w.sh): as build451v.sh, with the backend's direct.cpp patched by the scripts named in BE
# (space-separated, applied in order; default "mkpi451b.py mkpe451b.py") instead of mkpi451b.py alone.
# (u23, build451v.sh): as build451u.sh, with the backend's direct.cpp patched by mkpi451b.py into a private
# archive first (reference compile checked against the shared member), and both binaries linked with that archive.
# BC5 exp 0451: a private build on kit u1 (base d/priv451u1, the shared binaries own sources) with the unit from mkr451*.py, normal and lean, linked with
# the shared backend archive. Compiles with the shared builds' own compile commands (exp 0448's build0438.py emu).
# Nothing shared is written. usage: bash build451.sh <name> <file>=<mkr script> ...
set -u
export LC_ALL=C
W=$HOME/bc5-work; X=$W/exp0451; N=${1:?name}; shift
E=$X/d/$N; S=$E/src/kyty; TREE=$HOME/src/KytyPlus; SA=$W/backend-ubuntu/libbc5_backend.a
B38=$W/exp0448/frs9/build0438.py
m8() { md5sum < "$1" | cut -c1-8; }
stop() { echo "build451 STOP: $*"; exit 1; }
[ "$(m8 "$TREE/src/libs/bc5LleAgc.cpp")" = 81e2e825 ] || stop "the tree unit is not bake 0453 81e2e825"
[ "$(m8 "$SA")" = b2fc1766 ] || stop "the shared archive is not b2fc1766"
# the base: the exact sources of exp 0448's private build priv448frs9, whose binaries are the shared ones
F9=$W/exp0453/d/priv453-final
[ "$(m8 "$F9/normal/kyty_emulator")" = 32024220 ] && [ "$(m8 "$F9/lean/kyty_emulator")" = b0c8428e ] || stop "priv453-final is not the shared build (bake 0453)"
[ "$(m8 "$F9/src/kyty/src/libs/bc5LleAgc.cpp")" = 81e2e825 ] || stop "priv453-final unit is not 81e2e825"
rm -rf "$S"; mkdir -p "$E/raw" "$(dirname "$S")" && cp -a "$F9/src/kyty" "$S" || stop "copy the base"
# the backend: direct.cpp of the shared archive's export, reference first, then mkpi451b.py's
BT=$W/d19/export/backend; BB=$W/backend-ubuntu; DBX="env PATH=$HOME/bc5-toolchain/bin:$PATH"
[ "$(m8 "$BT/src/direct.cpp")" = 6b43109a ] || stop "the export direct.cpp is not 6b43109a"
rm -rf "$E/be"; mkdir -p "$E/be/ref/src" "$E/be/pi/src" "$E/be/out-ref" "$E/be/out" || stop "be dirs"
cp "$BT/src/direct.cpp" "$E/be/ref/src/" && cp "$BT/src/direct.cpp" "$E/be/pi/src/direct.cpp" || stop "copy direct.cpp"
for bm in ${BE:-mkpi451b.py mkpe451b.py}; do
  python3 -I "$X/$bm" "$E/be/pi/src/direct.cpp" "$E/be/pi/src/direct.cpp.new" && mv "$E/be/pi/src/direct.cpp.new" "$E/be/pi/src/direct.cpp" || stop "$bm"
  echo "backend $bm: direct.cpp $(m8 "$E/be/pi/src/direct.cpp")"
done
$DBX sh -c "cd '$BB' && ninja -t compdb" > "$E/be/compdb.json" 2> "$E/raw/compdb-be.err" < /dev/null || stop "backend compdb"
$DBX nice -n 19 env LC_ALL=C python3 -I "$B38" archive "$E/be/compdb.json" "$E/be/ref" "$E/be/out-ref" "$BB" "$SA" "$E/be/out-ref/libbc5_backend.a" src/direct.cpp > "$E/raw/build-be-ref.out" 2>&1 < /dev/null || { tail -20 "$E/raw/build-be-ref.out"; stop "backend reference"; }
(cd "$E/be/out-ref" && ar p "$SA" direct.cpp.o > shared.o && ar p libbc5_backend.a direct.cpp.o > ref.o) || stop "ar p"
cmp -s "$E/be/out-ref/shared.o" "$E/be/out-ref/ref.o" || stop "the reference direct.cpp.o is not the shared member"
echo "backend reference: direct.cpp.o == the shared member ($(m8 "$E/be/out-ref/ref.o"))"
$DBX nice -n 19 env LC_ALL=C python3 -I "$B38" archive "$E/be/compdb.json" "$E/be/pi" "$E/be/out" "$BB" "$SA" "$E/be/out/libbc5_backend.a" src/direct.cpp > "$E/raw/build-be.out" 2>&1 < /dev/null || { grep -m20 'error' "$E/raw/build-be.out"; stop "backend patched"; }
echo "backend: direct.cpp $(m8 "$E/be/pi/src/direct.cpp"), archive $(m8 "$E/be/out/libbc5_backend.a"), warnings $(grep -c 'warning:' "$E/raw/build-be.out")"
UNITS=$(cd "$S" && find src -name '*.cpp' | sort | tr '\n' ' ')
# each argument: <path under src/kyty>=<mkr script>, applied in order to the base's file
i=0
for a in "$@"; do i=$((i+1)); f=${a%%=*}; mk=${a#*=}
  # a file the base does not carry is taken from the tree (kitS9's sources) and compiled as a unit of its own
  if [ ! -f "$S/$f" ]; then [ -f "$TREE/$f" ] || stop "no $f in the base or the tree"
    mkdir -p "$(dirname "$S/$f")"; cp "$TREE/$f" "$S/$f"; case " $UNITS " in *" $f "*) ;; *) UNITS="$UNITS$f ";; esac; fi
  python3 -I "$mk" "$S/$f" "$E/raw/$i.$(basename "$f")" || stop "$mk"
  echo "$f $(m8 "$S/$f") -> $(m8 "$E/raw/$i.$(basename "$f")") ($(basename "$mk"))"
  cp "$E/raw/$i.$(basename "$f")" "$S/$f"
done
. "$HOME/bc5-toolchain/env.sh"
for v in normal lean; do
  b=$W/kytyplus-build$([ $v = lean ] && echo -lean); bin=$E/$v/kyty_emulator
  mkdir -p "$E/$v"; rm -rf "$E/$v/obj" "$E/$v/lib"
  (cd "$b" && ninja -t compdb -x) > "$E/$v/compdb.json" 2> "$E/raw/compdb-$v.err" || stop "compdb $v"
  nice -n 19 ionice -c 3 python3 -I "$B38" emu "$E/$v/compdb.json" "$S" "$E/$v" "$b" "$bin" "ARCHIVE=$E/be/out/libbc5_backend.a" $UNITS > "$E/raw/build-$v.out" 2>&1
  rc=$?; echo "$v: rc $rc, errors $(grep -c 'error:' "$E/raw/build-$v.out")"
  [ "$rc" = 0 ] && [ -x "$bin" ] || { grep -m10 'error:' "$E/raw/build-$v.out"; stop "build $v"; }
  echo "$v $(m8 "$bin")"
done
echo "build451 done: $E"
