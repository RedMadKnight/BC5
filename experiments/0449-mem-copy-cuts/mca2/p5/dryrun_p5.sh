#!/usr/bin/env bash
# BC5 kit mca2, part p5: the stand-in dry run. No device, no GPU, no emulator: the two patchers are applied to COPIES
# of the unit, and the changed functions are run old against new on this machine.
# Usage: bash dryrun_p5.sh <dir holding bc5LleAgc.cpp> <work dir (made new; must not exist)>
#   env: CXX (default g++), PY (default python3), BACKEND (the backend directory with src/direct.cpp and
#        include/bc5/mapping_index.hpp; default: ../../../bc5/backend from this file)
# Steps, each must pass:
#   1  test_p5: the header against word-for-word copies of the old code, on the backend's real index
#   2  mkp5.py (test form) on a copy, with the backend's facts; a second run must refuse; a CRLF copy gives the
#      same text
#   3  mkp5_final.py (after acceptance) on a second copy of the ORIGINAL; a second run must refuse; it refuses the
#      test form; a CRLF copy gives the same text; the final header reads no word
#   4  the test form's functions cut out of the patched unit, compiled normal and lean: word off / on / on + CHECK,
#      one hash, DIFFERENCES 0, no list copy with the word on
#   5  the final form's functions the same way: the same hash, no list copy
# Every compile is -std=c++20 -Wall -Wextra -Werror.
set -euo pipefail
export LC_ALL=C LANGUAGE=C
[ $# -eq 2 ] || { echo "usage: dryrun_p5.sh <unit dir> <work dir>" >&2; exit 2; }
U=$1; W=$2
K=$(cd "$(dirname "$0")" && pwd)
CXX=${CXX:-g++}
PY=${PY:-python3}
B=${BACKEND:-$K/../../../bc5/backend}
[ ! -e "$W" ] || { echo "dryrun p5: $W exists; give a new directory" >&2; exit 2; }
[ -f "$U/bc5LleAgc.cpp" ] || { echo "dryrun p5: $U/bc5LleAgc.cpp not found" >&2; exit 2; }
[ -f "$B/src/direct.cpp" ] && [ -f "$B/include/bc5/mapping_index.hpp" ] || { echo "dryrun p5: backend not found at $B (set BACKEND)" >&2; exit 2; }
FLAGS=(-std=c++20 -O1 -Wall -Wextra -Werror -D_CRT_SECURE_NO_WARNINGS)
exe() { case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) echo "$1.exe";; *) echo "$1";; esac; }
np() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else echo "$1"; fi; } # a path Python can open
hash_of() { sed -n 's/.*hash \([0-9a-f]\{16\}\).*/\1/p' | tail -1; }
same() { # same <label> <hash>...
    local label=$1 first=$2; shift 2
    [ -n "$first" ] || { echo "dryrun p5: FAIL: $label: no hash printed" >&2; exit 1; }
    for h in "$@"; do [ "$h" = "$first" ] || { echo "dryrun p5: FAIL: $label: hashes differ ($first / $h)" >&2; exit 1; }; done
    echo "dryrun p5: $label: one hash, $first"
}
unit_copy() { mkdir -p "$1/src/libs" "$1/src/bc5"; cp "$U/bc5LleAgc.cpp" "$1/src/libs/bc5LleAgc.cpp"; }
crlf_copy() { # crlf_copy <dir>: the unit with CRLF line ends
    mkdir -p "$1/src/libs" "$1/src/bc5"
    "$PY" -I -c "import sys; s=open(sys.argv[1],'rb').read().replace(b'\r\n',b'\n'); open(sys.argv[2],'wb').write(s.replace(b'\n',b'\r\n'))" "$(np "$U/bc5LleAgc.cpp")" "$(np "$1/src/libs/bc5LleAgc.cpp")"
}
same_text() { # same_text <LF-patched> <CRLF-patched> <label>
    "$PY" -I -c "import sys; a=open(sys.argv[1],'rb').read().replace(b'\r\n',b'\n'); b=open(sys.argv[2],'rb').read(); assert b.count(b'\r\n')==b.count(b'\n') and b.count(b'\n')>1000, 'not CRLF throughout'; assert a==b.replace(b'\r\n',b'\n'), 'texts differ'" \
        "$(np "$1")" "$(np "$2")" && echo "dryrun p5: $3: the CRLF copy is patched to the same text, CRLF kept"
}
mkdir -p "$W/inc/bc5"

echo "== 1 the header alone, on the backend's real index"
cp "$K/p5.hpp" "$W/inc/bc5/mca2_p5.hpp"
"$CXX" "${FLAGS[@]}" -O2 -I "$W/inc" -I "$B/include" "$K/test_p5.cpp" -o "$(exe "$W/test_p5")"
"$(exe "$W/test_p5")" | tee "$W/1-test_p5.out"
grep -q '^mca2 p5 test: PASS$' "$W/1-test_p5.out"

echo "== 2 the test-form patcher"
unit_copy "$W/a"
"$PY" -I "$K/mkp5.py" "$(np "$W/a/src/libs")" "$(np "$B")" | tee "$W/2-patch.out"
if "$PY" -I "$K/mkp5.py" "$(np "$W/a/src/libs")" > "$W/2-second.out" 2>&1; then echo "dryrun p5: FAIL: the test-form patcher ran twice" >&2; exit 1; fi
grep -q 'already applied' "$W/2-second.out" && echo "dryrun p5: the second run refused (already applied)"
cmp -s "$K/p5.hpp" "$W/a/src/bc5/mca2_p5.hpp" || { echo "dryrun p5: FAIL: the installed header is not p5.hpp" >&2; exit 1; }
crlf_copy "$W/a-crlf"
"$PY" -I "$K/mkp5.py" "$(np "$W/a-crlf/src/libs")" > "$W/2-crlf.out"
same_text "$W/a/src/libs/bc5LleAgc.cpp" "$W/a-crlf/src/libs/bc5LleAgc.cpp" "test form"

echo "== 3 the after-acceptance patcher, on the original"
unit_copy "$W/b"
"$PY" -I "$K/mkp5_final.py" "$(np "$W/b/src/libs")" | tee "$W/3-patch.out"
if "$PY" -I "$K/mkp5_final.py" "$(np "$W/b/src/libs")" > "$W/3-second.out" 2>&1; then echo "dryrun p5: FAIL: the final patcher ran twice" >&2; exit 1; fi
grep -q 'already applied' "$W/3-second.out" && echo "dryrun p5: the second run refused (already applied)"
if "$PY" -I "$K/mkp5_final.py" "$(np "$W/a/src/libs")" > "$W/3-on-test.out" 2>&1; then echo "dryrun p5: FAIL: the final patcher took the test form" >&2; exit 1; fi
echo "dryrun p5: the final patcher refused the test form"
if grep -q -E 'getenv|BC5_MCA|atomic' "$W/b/src/bc5/mca2_p5.hpp" || grep -q -E 'BC5_MCA|mca2p5::(on|check)' "$W/b/src/libs/bc5LleAgc.cpp"; then
    echo "dryrun p5: FAIL: the final form still reads a word" >&2; exit 1
fi
echo "dryrun p5: the final form reads no word (header $(wc -l < "$W/b/src/bc5/mca2_p5.hpp") lines; unit $(wc -l < "$U/bc5LleAgc.cpp") -> $(wc -l < "$W/b/src/libs/bc5LleAgc.cpp") lines)"
crlf_copy "$W/b-crlf"
"$PY" -I "$K/mkp5_final.py" "$(np "$W/b-crlf/src/libs")" > "$W/3-crlf.out"
same_text "$W/b/src/libs/bc5LleAgc.cpp" "$W/b-crlf/src/libs/bc5LleAgc.cpp" "final form"

echo "== 4 the test form's functions, normal and lean"
"$PY" -I "$K/standin_p5.py" "$(np "$W/a/src/libs")" "$(np "$W/standin_test.cpp")"
"$CXX" "${FLAGS[@]}" -I "$W/a/src" -I "$B/include" "$W/standin_test.cpp" -o "$(exe "$W/st_normal")"
"$CXX" "${FLAGS[@]}" -DBC5_LEAN -I "$W/a/src" -I "$B/include" "$W/standin_test.cpp" -o "$(exe "$W/st_lean")"
HS=()
for b in normal lean; do
    S=$(exe "$W/st_$b")
    "$S" > "$W/4-$b-off.out" 2>&1
    BC5_MCA_MAPS_INDEX=1 "$S" > "$W/4-$b-on.out" 2>&1
    BC5_MCA_MAPS_INDEX=1 BC5_MCA_CHECK=1 "$S" > "$W/4-$b-check.out" 2>&1
    BC5_MCA_MAPS_INDEX=yes BC5_MCA_CHECK=1 "$S" > "$W/4-$b-notone.out" 2>&1 # not exactly "1": the word is off
    for m in off on check notone; do HS+=("$(hash_of < "$W/4-$b-$m.out")"); done
    for m in on check; do grep -q 'at close.*DIFFERENCES 0 ' "$W/4-$b-$m.out" || { echo "dryrun p5: FAIL: 4-$b-$m has differences or no close line" >&2; exit 1; }; done
    grep -q 'at close' "$W/4-$b-off.out" "$W/4-$b-notone.out" && { echo "dryrun p5: FAIL: a summary with the word off" >&2; exit 1; }
    grep -q 'list copies by the unit 0 ' "$W/4-$b-on.out" || { echo "dryrun p5: FAIL: 4-$b-on still copies the list" >&2; exit 1; }
    grep -q 'list copies by the unit 0 ' "$W/4-$b-off.out" && { echo "dryrun p5: FAIL: 4-$b-off makes no copy: the stand-in does not exercise the old path" >&2; exit 1; }
    grep 'at close' "$W/4-$b-on.out" | grep -q 'the kept index was the list used 0 ' && { echo "dryrun p5: FAIL: the word did not take" >&2; exit 1; }
    grep 'at close' "$W/4-$b-check.out" | grep -q 'hole walks compared 0;' && { echo "dryrun p5: FAIL: the compare word compared nothing" >&2; exit 1; }
    grep 'p5 standin' "$W/4-$b-off.out"
    grep 'p5 standin' "$W/4-$b-on.out"
    grep 'at close' "$W/4-$b-check.out"
done
same "test form, normal and lean: off / on / on + check / word not \"1\"" "${HS[@]}"

echo "== 5 the final form's functions, normal and lean"
"$PY" -I "$K/standin_p5.py" "$(np "$W/b/src/libs")" "$(np "$W/standin_final.cpp")"
"$CXX" "${FLAGS[@]}" -I "$W/b/src" -I "$B/include" "$W/standin_final.cpp" -o "$(exe "$W/sf_normal")"
"$CXX" "${FLAGS[@]}" -DBC5_LEAN -I "$W/b/src" -I "$B/include" "$W/standin_final.cpp" -o "$(exe "$W/sf_lean")"
for b in normal lean; do
    BC5_MCA_MAPS_INDEX=0 "$(exe "$W/sf_$b")" > "$W/5-$b.out" 2>&1
    grep -q 'list copies by the unit 0 ' "$W/5-$b.out" || { echo "dryrun p5: FAIL: the final form copies the list" >&2; exit 1; }
    grep 'p5 standin' "$W/5-$b.out"
done
same "final form against the test form" "${HS[0]}" "$(hash_of < "$W/5-normal.out")" "$(hash_of < "$W/5-lean.out")"

echo "dryrun p5: PASS"
