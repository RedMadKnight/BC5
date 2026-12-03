#!/usr/bin/env bash
# BC5 kit mca2, part p8: the stand-in dry run. No device, no GPU, no emulator: it works on COPIES of the unit.
# Usage: bash dryrun_p8.sh <dir holding bc5LleAgc.cpp> <work dir (made new; must not exist)>
#   env: CXX (default: g++), PY (default: python3)
# Steps, each must pass:
#   1  test_p8: the header alone against word-for-word copies of the old walks
#   2  mkp8.py (test form) on a copy of the unit; a second run must refuse
#   3  mkp8_final.py (after acceptance) on a second copy; a second run must refuse; so must a run on the test form
#   4  the changed blocks cut out of the test form, compiled as normal and as lean: word off / on / on + CHECK,
#      one hash in all six runs, DIFFERENCES 0, the readers took with the word on and took nothing with it off
#   5  the same blocks cut out of the after-acceptance form, normal and lean: the same hash again
# Every compile is -std=c++20 -Wall -Wextra -Werror.
# Runs on the unit 49237a33, on bake 0448d's 9102ff4e and on bake 0448f's 3ac8bbf4 (with tsp439; the unit's dir must
# then have ../bc5/f4p0439.hpp beside it, as in the tree: src/libs and src/bc5).
set -euo pipefail
export LC_ALL=C LANGUAGE=C
[ $# -eq 2 ] || { echo "usage: dryrun_p8.sh <unit dir> <work dir>" >&2; exit 2; }
U=$1; W=$2
K=$(cd "$(dirname "$0")" && pwd)
CXX=${CXX:-g++}
PY=${PY:-python3}
[ ! -e "$W" ] || { echo "dryrun p8: $W exists; give a new directory" >&2; exit 2; }
[ -f "$U/bc5LleAgc.cpp" ] || { echo "dryrun p8: bc5LleAgc.cpp not found in $U" >&2; exit 2; }
mkdir -p "$W/inc/bc5" "$W/test" "$W/final"
FLAGS=(-std=c++20 -O1 -Wall -Wextra -Werror -D_CRT_SECURE_NO_WARNINGS)
exe() { case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) echo "$1.exe";; *) echo "$1";; esac; }
np() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else echo "$1"; fi; } # a path Python can open
hash_of() { sed -n 's/.*hash \([0-9a-f]\{16\}\).*/\1/p' "$1" | tail -1; }
die() { echo "dryrun p8: FAIL: $*" >&2; exit 1; }

echo "== 1 the header alone"
echo "dryrun p8: unit md5 $(md5sum < "$U/bc5LleAgc.cpp" | cut -c1-32)"
cp "$K/p8.hpp" "$W/inc/bc5/mca2_p8.hpp"
# bake 0448f on: the stand-in includes the unit's own bc5/f4p0439.hpp (tsp439's tail_chain_at), beside the unit's dir
if grep -q 'tsp_at' "$U/bc5LleAgc.cpp"; then
    [ -f "$U/../bc5/f4p0439.hpp" ] || die "the unit has tsp439 but $U/../bc5/f4p0439.hpp is missing"
    cp "$U/../bc5/f4p0439.hpp" "$W/inc/bc5/f4p0439.hpp"
    echo "dryrun p8: the unit has exp 0439's tsp439 cut; its f4p0439.hpp md5 $(md5sum < "$W/inc/bc5/f4p0439.hpp" | cut -c1-32)"
fi
"$CXX" "${FLAGS[@]}" -O2 -I "$W/inc" "$K/test_p8.cpp" -o "$(exe "$W/test_p8")"
"$(exe "$W/test_p8")" | tr -d '\r' | tee "$W/1-test.out"
grep -q '^mca2 p8 test: PASS$' "$W/1-test.out" || die "test_p8"

echo "== 2 the test-form patcher"
cp "$U/bc5LleAgc.cpp" "$W/test/bc5LleAgc.cpp"
"$PY" -I "$K/mkp8.py" "$(np "$W/test")" | tr -d '\r' | tee "$W/2-patch.out"
grep -q '^mkp8: wrote ' "$W/2-patch.out" || die "mkp8.py did not write"
if "$PY" -I "$K/mkp8.py" "$(np "$W/test")" > "$W/2-second.out" 2>&1; then die "mkp8.py ran twice"; fi
grep -q 'already applied' "$W/2-second.out" || die "mkp8.py's second run failed for another reason"
echo "dryrun p8: the second run refused (already applied)"

echo "== 3 the after-acceptance patcher"
cp "$U/bc5LleAgc.cpp" "$W/final/bc5LleAgc.cpp"
"$PY" -I "$K/mkp8_final.py" "$(np "$W/final")" | tr -d '\r' | tee "$W/3-patch.out"
grep -q '^mkp8_final: wrote ' "$W/3-patch.out" || die "mkp8_final.py did not write"
if "$PY" -I "$K/mkp8_final.py" "$(np "$W/final")" > "$W/3-second.out" 2>&1; then die "mkp8_final.py ran twice"; fi
grep -q 'already applied' "$W/3-second.out" || die "mkp8_final.py's second run failed for another reason"
mkdir -p "$W/final-on-test"; cp "$W/test/bc5LleAgc.cpp" "$W/final-on-test/bc5LleAgc.cpp"
if "$PY" -I "$K/mkp8_final.py" "$(np "$W/final-on-test")" > "$W/3-on-test.out" 2>&1; then die "mkp8_final.py ran on the test form"; fi
grep -q 'already applied' "$W/3-on-test.out" || die "mkp8_final.py on the test form failed for another reason"
echo "dryrun p8: the second run refused, and so did a run on the test form"
if grep -q 'BC5_MCA_PKT_INDEX\|BC5_MCA_CHECK' "$W/final/bc5LleAgc.cpp"; then die "a word is left in the after-acceptance unit"; fi

echo "== 4 the test form's blocks, normal and lean"
"$PY" -I "$K/standin_p8.py" "$(np "$W/test")" "$(np "$W/standin_test.cpp")" | tr -d '\r'
"$CXX" "${FLAGS[@]}" -I "$W/inc" "$W/standin_test.cpp" -o "$(exe "$W/st_normal")"
"$CXX" "${FLAGS[@]}" -DBC5_LEAN -I "$W/inc" "$W/standin_test.cpp" -o "$(exe "$W/st_lean")"
H=
for b in normal lean; do
    S=$(exe "$W/st_$b")
    env -u BC5_MCA_PKT_INDEX -u BC5_MCA_CHECK "$S" 2>&1 | tr -d '\r' > "$W/4-$b-off.out"
    env -u BC5_MCA_CHECK BC5_MCA_PKT_INDEX=1 "$S" 2>&1 | tr -d '\r' > "$W/4-$b-on.out"
    BC5_MCA_PKT_INDEX=1 BC5_MCA_CHECK=1 "$S" 2>&1 | tr -d '\r' > "$W/4-$b-check.out"
    env -u BC5_MCA_PKT_INDEX BC5_MCA_CHECK=1 "$S" 2>&1 | tr -d '\r' > "$W/4-$b-checkonly.out"
    for m in off on check checkonly; do
        h=$(hash_of "$W/4-$b-$m.out")
        [ -n "$h" ] || die "4-$b-$m: no hash printed"
        [ -n "$H" ] || H=$h
        [ "$h" = "$H" ] || die "4-$b-$m: hash $h, not $H"
        grep -q 'DIFFERENCES 0$' "$W/4-$b-$m.out" || die "4-$b-$m: differences"
    done
    grep -q 'word 0 check 0; took 0, fell back 0, compared 0,' "$W/4-$b-off.out" || die "4-$b-off: the word was not off"
    grep -q 'word 0 check 1; took 0, fell back 0, compared 0,' "$W/4-$b-checkonly.out" || die "4-$b-checkonly: the compare word alone did something"
    grep -q 'word 1 check 0; took [1-9][0-9]*, fell back [1-9][0-9]*, compared 0,' "$W/4-$b-on.out" || die "4-$b-on: the readers did not take"
    grep -q 'word 1 check 1; took 0, fell back [1-9][0-9]*, compared [1-9][0-9]*,' "$W/4-$b-check.out" || die "4-$b-check: nothing was compared"
    grep 'p8 standin' "$W/4-$b-on.out"
    grep 'p8 standin counters' "$W/4-$b-check.out"
done
grep -q 'mca2 p8 at close' "$W/4-normal-on.out" || die "the normal build printed no summary"
if grep -q 'mca2 p8 at close' "$W/4-lean-on.out"; then die "the lean build printed a summary"; fi
grep 'mca2 p8 at close' "$W/4-normal-check.out"
echo "dryrun p8: test form: one hash in eight runs, $H"

echo "== 5 the after-acceptance form's blocks, normal and lean"
"$PY" -I "$K/standin_p8.py" --final "$(np "$W/final")" "$(np "$W/standin_final.cpp")" | tr -d '\r'
"$CXX" "${FLAGS[@]}" -I "$W/inc" "$W/standin_final.cpp" -o "$(exe "$W/sf_normal")"
"$CXX" "${FLAGS[@]}" -DBC5_LEAN -I "$W/inc" "$W/standin_final.cpp" -o "$(exe "$W/sf_lean")"
for b in normal lean; do
    "$(exe "$W/sf_$b")" 2>&1 | tr -d '\r' > "$W/5-$b.out"
    h=$(hash_of "$W/5-$b.out")
    [ "$h" = "$H" ] || die "5-$b: hash $h, not $H"
    grep 'p8 standin' "$W/5-$b.out"
done
echo "dryrun p8: after-acceptance form: the same hash, $H"

echo "dryrun p8: PASS"
