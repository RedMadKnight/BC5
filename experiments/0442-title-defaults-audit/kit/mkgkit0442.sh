#!/usr/bin/env bash
# BC5 exp 0442 D28 GC_FAST slot: make the box kit on the laptop (repo root, no box access): <OUT>/gkit with be/ (the
# branch's direct.cpp, indirect_check.cpp, indirect_check.hpp), det/ (gcfast0442.cpp, indirect_check_fast_gen.hpp),
# build0438.py (exp 0438's, 3fe0aaca), slot0442g.sh, perf0442g.py; files as git has them (LF), from <commit>.
#   usage: bash experiments/0442-title-defaults-audit/kit/mkgkit0442.sh <commit> <OUT>
# then, on the top session's GO only: scp -r <OUT>/gkit bc250:bc5-work/exp0442/  (the box must not hold a gkit yet)
set -eu
C=${1:?commit}; O=${2:?out dir}/gkit; K=experiments/0442-title-defaults-audit/kit
[ -e "$O" ] && { echo "$O exists"; exit 1; }
mkdir -p "$O/be/src" "$O/be/include/bc5" "$O/det"
g() { git -c core.autocrlf=false show "$C:$1" > "$2"; }
g backend/src/direct.cpp "$O/be/src/direct.cpp"
g backend/src/indirect_check.cpp "$O/be/src/indirect_check.cpp"
g backend/include/bc5/indirect_check.hpp "$O/be/include/bc5/indirect_check.hpp"
g $K/gcfast0442.cpp "$O/det/gcfast0442.cpp"
g backend/tests/indirect_check_fast_gen.hpp "$O/det/indirect_check_fast_gen.hpp"
g experiments/0438-f865-source/build0438.py "$O/build0438.py"
g $K/slot0442g.sh "$O/slot0442g.sh"
g $K/perf0442g.py "$O/perf0442g.py"
bash -n "$O/slot0442g.sh"
(cd "$O" && find . -type f | sort | xargs md5sum | cut -c1-8,33-)
grep -o 'K_PINS="[^"]*"' "$O/slot0442g.sh"
