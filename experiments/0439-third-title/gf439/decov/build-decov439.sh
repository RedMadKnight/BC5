#!/usr/bin/env bash
# BC5 exp 0439 (tag decov439): build the decoder-coverage tool on the box, CPU only, from the KytyPlus tree's own SOURCES with
# the SHARED normal build's compile flags (nothing of the shared builds is written; the objects go to this directory).
#   bash build-decov439.sh            -> ~/bc5-work/exp0439/gf439/decov/decov439, then its self-test on hand-assembled programs
# The units (11-29, the second form): the shared build has no usable object of the decoder (the 00:05 run: DecodeProgram,
# DecodeVectorGpr, OpcodeToString, SetRawWords and fmt's vformat "defined in no object of the build"), so the tool compiles them:
#   decov439.cpp and src/graphics/shader/recompiler/decompiler/{ShaderDecoder,ExportOps,ImageOps,MemoryOps,ScalarAluOps,
#   VectorAluOps}.cpp (GcnBridge.cpp is not used by DecodeProgram: it is the gcn_decoder bridge), fmt header-only
#   (FMT_HEADER_ONLY, from the tree's 3rdparty/fmt/include, so no fmt library is linked). The decoder's units call nothing of
#   src/common (no EXIT/ASSERT/log): the seven units link alone, checked on the laptop on 11-29 with the f266548 tree's sources
#   (patch 0001 does not touch the decompiler directory).
set -u
B=$HOME/bc5-work/kytyplus-build; H=$(cd "$(dirname "$0")" && pwd); O=$H/decov439; T=$H/.objs
say() { echo "build-decov439: $*"; }
flags_of() { # <build.ninja>: DEFINES INCLUDES FLAGS of the kyty_emulator edge of ShaderDecoder.cpp.o
    awk '/^build src\/CMakeFiles\/kyty_emulator\.dir\/graphics\/shader\/recompiler\/decompiler\/ShaderDecoder\.cpp\.o:/ {on=1; next}
         on && /^  (DEFINES|INCLUDES|FLAGS) = / {sub(/^  [A-Z_]+ = /, ""); printf "%s ", $0; next}
         on && /^  / {next} on {exit}' "$1"
}
stop() { say "STOP: $*"; exit 1; }
declare -F say stop flags_of > /dev/null || { echo "build-decov439.sh: its own functions are not defined (LESSONS R84): refused"; exit 1; }
[ -f "$B/build.ninja" ] || stop "no $B/build.ninja"
export PATH=$HOME/bc5-toolchain/bin:$PATH
CXX=$(sed -n 's/^CMAKE_CXX_COMPILER:[A-Z]*=//p' "$B/CMakeCache.txt" | head -1); [ -x "$CXX" ] || CXX=$(command -v clang++ || command -v g++)
SRC=$(sed -n 's/^CMAKE_HOME_DIRECTORY:INTERNAL=//p' "$B/CMakeCache.txt" | head -1)
[ -n "$SRC" ] || SRC=$HOME/src/KytyPlus
DEC=$SRC/src/graphics/shader/recompiler/decompiler
UNITS="$H/decov439.cpp"
for u in ShaderDecoder ExportOps ImageOps MemoryOps ScalarAluOps VectorAluOps; do
    [ -f "$DEC/$u.cpp" ] || stop "no $DEC/$u.cpp"
    UNITS="$UNITS $DEC/$u.cpp"
done
[ -f "$SRC/3rdparty/fmt/include/fmt/format.h" ] || stop "no fmt headers under $SRC/3rdparty/fmt/include"
# the flags of the kyty_emulator target's ShaderDecoder.cpp.o (DEFINES, INCLUDES, FLAGS only), without LTO (an LTO object is
# bitcode, which a plain link of this tool cannot take) and without -Werror (the tree's headers warn under this compiler)
F=$(flags_of "$B/build.ninja")
[ -n "$F" ] || stop "no flags for ShaderDecoder.cpp.o in build.ninja"
F=$(echo " $F " | sed -E 's/ -flto(=[^ ]*)? / /g; s/ -fwhole-program-vtables / /g; s/ -Werror(=[^ ]*)? / /g')
F="$F -DFMT_HEADER_ONLY=1 -I$SRC/3rdparty/fmt/include"
case " $F " in *" -flto"*) stop "an -flto flag is left in the flags" ;; esac
mkdir -p "$T" && rm -f "$T"/*.o
say "compiler $CXX; tree $SRC"
objs=""
for u in $UNITS; do
    o=$T/$(basename "$u" .cpp).o
    ( cd "$B" && eval "$CXX $F -c '$u' -o '$o'" ) 2> "$T/$(basename "$u" .cpp).err" || { grep -m5 'error' "$T/$(basename "$u" .cpp).err"; stop "compile of $u failed"; }
    objs="$objs $o"
done
( cd "$B" && eval "$CXX $objs -o '$O'" ) 2> "$T/link.err" || {
    grep -o "undefined reference to \`[^']*'" "$T/link.err" | sort -u | head -20; head -5 "$T/link.err"; stop "link failed"; }
say "linked: $O ($(md5sum < "$O" | cut -c1-8))"
# the self-test: six hand-assembled gfx10 programs, one per class; the tool must name each one's single store as expected
python3 "$H/hand439.py" "$T" || stop "hand439.py failed"
"$O" hand "$T"/hand-*.bin > "$T/hand.txt" 2>&1
bad=0
for c in user table1 table2 other flat mov-user; do
    want=${c#mov-}
    line=$(grep -a "hand-$c.bin:" "$T/hand.txt")
    echo "$line" | grep -q "writes:.* $want 1" || { say "self-test $c: $line"; bad=1; }
done
[ "$bad" = 0 ] || stop "self-test failed"
say "self-test: 6 of 6 programs named as expected"
