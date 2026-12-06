#!/usr/bin/env bash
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
[ "$(m8 "$TREE/src/libs/bc5LleAgc.cpp")" = 3996bf6c ] || stop "the tree unit is not kit u1 3996bf6c"
[ "$(m8 "$SA")" = 26d34fd0 ] || stop "the shared archive is not 26d34fd0"
# the base: the exact sources of exp 0448's private build priv448frs9, whose binaries are the shared ones
F9=$X/d/priv451u1
[ "$(m8 "$F9/normal/kyty_emulator")" = aa32fc93 ] && [ "$(m8 "$F9/lean/kyty_emulator")" = 94d0f4d0 ] || stop "priv451u1 is not the shared build (kit u1)"
[ "$(m8 "$F9/src/kyty/src/libs/bc5LleAgc.cpp")" = 3996bf6c ] || stop "priv451u1 unit is not 3996bf6c"
rm -rf "$S"; mkdir -p "$E/raw" "$(dirname "$S")" && cp -a "$F9/src/kyty" "$S" || stop "copy the base"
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
  nice -n 19 ionice -c 3 python3 -I "$B38" emu "$E/$v/compdb.json" "$S" "$E/$v" "$b" "$bin" "ARCHIVE=$SA" $UNITS > "$E/raw/build-$v.out" 2>&1
  rc=$?; echo "$v: rc $rc, errors $(grep -c 'error:' "$E/raw/build-$v.out")"
  [ "$rc" = 0 ] && [ -x "$bin" ] || { grep -m10 'error:' "$E/raw/build-$v.out"; stop "build $v"; }
  echo "$v $(m8 "$bin")"
done
echo "build451 done: $E"
