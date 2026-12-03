#!/usr/bin/env bash
# BC5 exp 0442 D28 (GC_FAST): build and run the det test kit/gcfast0442.cpp.
#   usage (repo root): CXX=<c++ compiler> OUT=<scratch dir> bash experiments/0442-title-defaults-audit/kit/gcfast0442.sh <old commit> [<ib files>...]
# <old commit>: the commit whose backend/src/indirect_check.cpp and include/bc5/indirect_check.hpp are the pre-change
# apply() (1dd5ad9b: indirect_check.cpp f07ba4bf, the shared builds' since bake 1c). It runs 20000 synthetic cases, then,
# when files are given, each file with the shared builds' options (GFX and compute ring) and 8 random option sets.
set -eu
OLD=${1:?the pre-change commit}; shift
CXX=${CXX:-g++}; OUT=${OUT:?a scratch directory}
K=experiments/0442-title-defaults-audit/kit
mkdir -p "$OUT/old/bc5" "$OUT/inc/old"
git -c core.autocrlf=false show "$OLD:backend/include/bc5/indirect_check.hpp" > "$OUT/old/bc5/indirect_check.hpp"
git -c core.autocrlf=false show "$OLD:backend/src/indirect_check.cpp" > "$OUT/old/indirect_check.cpp"
cp "$OUT/old/bc5/indirect_check.hpp" "$OUT/inc/old/indirect_check_old.hpp"
F="-std=c++20 -O2 -Wall -Wextra -Werror"
"$CXX" $F -Dindirect_check=indirect_check_old -I"$OUT/old" -c "$OUT/old/indirect_check.cpp" -o "$OUT/old.o"
"$CXX" $F -Ibackend/include -c backend/src/indirect_check.cpp -o "$OUT/new.o"
"$CXX" $F -Ibackend/include -Ibackend/tests -I"$OUT/inc" -c "$K/gcfast0442.cpp" -o "$OUT/main.o"
"$CXX" "$OUT/main.o" "$OUT/new.o" "$OUT/old.o" -o "$OUT/gcfast0442"
"$OUT/gcfast0442" synth 20000 0x0442
[ $# -eq 0 ] || "$OUT/gcfast0442" files 8 "$@"
