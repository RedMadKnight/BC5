#!/usr/bin/env bash
# BC5 kit mca2: the whole stand-in dry run. No device, no GPU, no emulator.
# Usage: bash dryrun_all.sh <dir holding bc5LleAgc.cpp, with ../bc5 beside it> <backend dir> <mca1 kit dir> <new work dir>
#   env: CXX (default g++), PY (default python3)
# Steps: each part's own dry run (p2, p5, p6, p8); then every patcher together on one copy of the tree, test form and
# final form, each with kit mca1's unit patcher first; a second application must be refused.
set -euo pipefail
export LC_ALL=C LANGUAGE=C
[ $# -eq 4 ] || { echo "usage: dryrun_all.sh <unit dir> <backend dir> <mca1 kit dir> <work dir>" >&2; exit 2; }
U=$1; B=$2; M1=$3; W=$4
K=$(cd "$(dirname "$0")" && pwd)
export CXX=${CXX:-g++} PY=${PY:-python3} BACKEND=$B BC5_BACKEND=$B
np() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else echo "$1"; fi; }
[ ! -e "$W" ] || { echo "dryrun_all: $W exists; give a new directory" >&2; exit 2; }
mkdir -p "$W"
bash "$K/p2/dryrun_p2.sh" "$U" "$W/p2" "$B" > "$W/p2.out" 2>&1 || { tail -5 "$W/p2.out"; echo "dryrun_all: FAIL p2" >&2; exit 1; }
tail -1 "$W/p2.out"
for p in p5 p6 p8; do
    bash "$K/$p/dryrun_$p.sh" "$U" "$W/$p" > "$W/$p.out" 2>&1 || { tail -5 "$W/$p.out"; echo "dryrun_all: FAIL $p" >&2; exit 1; }
    tail -1 "$W/$p.out"
done
for form in test final; do
    T="$W/all-$form"
    mkdir -p "$T/src/libs" "$T/src/bc5"
    cp "$U/bc5LleAgc.cpp" "$T/src/libs/"; cp "$U"/../bc5/*.hpp "$T/src/bc5/"
    "$PY" -I "$M1/mkmca_unit.py" "$(np "$T/src/libs")" > "$W/all-$form.out"
    bash "$K/apply_mca2.sh" "$form" "$T/src/libs" "$B" >> "$W/all-$form.out" 2>&1 || { tail -5 "$W/all-$form.out"; echo "dryrun_all: FAIL together ($form)" >&2; exit 1; }
    tail -1 "$W/all-$form.out"
    if bash "$K/apply_mca2.sh" "$form" "$T/src/libs" "$B" > "$W/all-$form-second.out" 2>&1; then echo "dryrun_all: FAIL: $form applied twice" >&2; exit 1; fi
    grep -q 'already applied' "$W/all-$form-second.out" && echo "dryrun_all: a second application of the $form form is refused"
    echo "dryrun_all: $form form together: unit $(wc -l < "$U/bc5LleAgc.cpp") -> $(wc -l < "$T/src/libs/bc5LleAgc.cpp") lines; headers: $(cd "$T/src/bc5" && wc -l mca2_p2.hpp mca2_p5.hpp acb_once.hpp mca2_p8.hpp | tail -1 | tr -s ' ')"
done
if grep -n 'BC5_MCA_' "$W/all-final/src/libs/bc5LleAgc.cpp"; then echo "dryrun_all: FAIL: a word is left in the final unit" >&2; exit 1; fi
echo "dryrun_all: PASS"
