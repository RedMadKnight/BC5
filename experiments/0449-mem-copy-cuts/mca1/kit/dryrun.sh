#!/usr/bin/env bash
# BC5 kit mca1: the stand-in dry run. No device, no GPU, no emulator: it applies the two patchers to COPIES of the
# sources and proves, on this machine, that every change gives the same bytes with its word on as with it off.
# Usage: bash dryrun.sh <backend dir> <dir holding bc5LleAgc.cpp> <work dir (made new; must not exist)>
#   env: CXX (default: g++), PY (default: python3), MCA_ANCHORS_ONLY=1 passes --anchors-only to the backend patcher.
# Steps, each must pass:
#   1  test_mca: the kit's header alone against word-for-word copies of the old walks and the old copy
#   2  mkmca_backend.py on a copy of the backend; a second run must refuse
#   3  the patched full_state.cpp, real: prefixes with PREFIX_FAST off / on / on + CHECK, one hash
#   4  Device::submit's changed blocks cut out of the patched direct.cpp, with the real filter:
#      no word / ONE_COPY / SURVEY / both / both + CHECK, one hash, DIFFERENCES 0
#   5  mkmca_unit.py on a copy of the unit; a second run must refuse; the two blocks compiled alone as normal and
#      as lean, one hash, no memory-line thread in lean
# Every compile is -std=c++20 -Wall -Wextra -Werror.
set -euo pipefail
export LC_ALL=C LANGUAGE=C
[ $# -eq 3 ] || { echo "usage: dryrun.sh <backend dir> <unit dir> <work dir>" >&2; exit 2; }
B=$1; U=$2; W=$3
K=$(cd "$(dirname "$0")" && pwd)
CXX=${CXX:-g++}
PY=${PY:-python3}
[ ! -e "$W" ] || { echo "dryrun: $W exists; give a new directory" >&2; exit 2; }
[ -f "$B/src/direct.cpp" ] && [ -f "$U/bc5LleAgc.cpp" ] || { echo "dryrun: sources not found" >&2; exit 2; }
mkdir -p "$W/inc/bc5" "$W/gen" "$W/unit"
FLAGS=(-std=c++20 -O1 -Wall -Wextra -Werror -D_CRT_SECURE_NO_WARNINGS)
STUB=(); case "$(uname -s)" in MINGW* | MSYS* | CYGWIN*) STUB=(-I "$(cd "$(dirname "$0")" && pwd)/posix-stub") ;; esac # laptop only
exe() { case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) echo "$1.exe";; *) echo "$1";; esac; }
np() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else echo "$1"; fi; } # a path Python can open
hash_of() { sed -n 's/.*hash \([0-9a-f]\{16\}\).*/\1/p' | tail -1; }
same() { # same <label> <hash>...
    local label=$1 first=$2; shift 2
    [ -n "$first" ] || { echo "dryrun: FAIL: $label: no hash printed" >&2; exit 1; }
    for h in "$@"; do [ "$h" = "$first" ] || { echo "dryrun: FAIL: $label: hashes differ ($first / $h)" >&2; exit 1; }; done
    echo "dryrun: $label: one hash, $first"
}

echo "== 1 the header alone"
cp "$K/mca.hpp" "$W/inc/bc5/mca.hpp"
"$CXX" "${FLAGS[@]}" -O2 -I "$W/inc" "$K/test_mca.cpp" -o "$(exe "$W/test_mca")"
"$(exe "$W/test_mca")" | tee "$W/1-test_mca.out"
grep -q '^mca1 test: PASS$' "$W/1-test_mca.out"

echo "== 2 the backend patcher"
mkdir -p "$W/backend"; cp -r "$B/src" "$B/include" "$W/backend/"
"$PY" -I "$K/mkmca_backend.py" "$(np "$W/backend")" ${MCA_ANCHORS_ONLY:+--anchors-only} | tee "$W/2-patch.out"
if "$PY" -I "$K/mkmca_backend.py" "$(np "$W/backend")" --anchors-only > "$W/2-second.out" 2>&1; then
    echo "dryrun: FAIL: the backend patcher ran twice" >&2; exit 1
fi
grep -q 'already applied' "$W/2-second.out" && echo "dryrun: the second run refused (already applied)"
"$PY" -I -c "import sys; s=open(sys.argv[1],'rb').read().decode(); t=open(sys.argv[2],'rb').read().decode(); assert '@BC5_POLICY_TSV@' in s; open(sys.argv[3],'wb').write(s.replace('@BC5_POLICY_TSV@',t).encode())" \
    "$(np "$B/src/policy_tsv.hpp.in")" "$(np "$B/policy/pm4-policy.tsv")" "$(np "$W/gen/policy_tsv.hpp")"
for f in indirect_check full_state; do # the two patched units that need no device: compiled whole
    "$CXX" "${FLAGS[@]}" -fsyntax-only -I "$W/backend/include" -I "$W/gen" "$W/backend/src/$f.cpp"
done
echo "dryrun: indirect_check.cpp and full_state.cpp compile whole"

echo "== 3 the prefix, on the real full_state.cpp"
"$CXX" "${FLAGS[@]}" -O2 -I "$W/backend/include" "$K/test_prefix_real.cpp" "$W/backend/src/full_state.cpp" -o "$(exe "$W/test_prefix")"
P=$(exe "$W/test_prefix")
"$P" > "$W/3-off.out" 2>&1
BC5_MCA_PREFIX_FAST=1 "$P" > "$W/3-on.out" 2>&1
BC5_MCA_PREFIX_FAST=1 BC5_MCA_CHECK=1 "$P" > "$W/3-check.out" 2>&1
same "prefix off / fast / fast + check" "$(hash_of < "$W/3-off.out")" "$(hash_of < "$W/3-on.out")" "$(hash_of < "$W/3-check.out")"
grep -q 'fast 3000, differences 0' "$W/3-on.out" && grep -q 'fast 3000, differences 0' "$W/3-check.out" && grep -q 'fast 0, differences 0' "$W/3-off.out"
tail -1 "$W/3-check.out"

echo "== 4 Device::submit's blocks, with the real filter"
"$PY" -I "$K/standin_direct.py" "$(np "$W/backend")" "$(np "$W/standin.cpp")"
"$CXX" "${FLAGS[@]}" -I "$W/backend/include" -I "$W/gen" "$W/standin.cpp" "$W/backend/src/policy.cpp" "$W/backend/src/indirect_check.cpp" \
    "$W/backend/src/reg_catch.cpp" "$W/backend/src/state_stack.cpp" "${STUB[@]}" -o "$(exe "$W/standin")"
S=$(exe "$W/standin")
"$S" > "$W/4-off.out" 2>&1
BC5_MCA_ONE_COPY=1 "$S" > "$W/4-copy.out" 2>&1
BC5_MCA_SURVEY=1 "$S" > "$W/4-survey.out" 2>&1
BC5_MCA_ONE_COPY=1 BC5_MCA_SURVEY=1 "$S" > "$W/4-both.out" 2>&1
BC5_MCA_ONE_COPY=1 BC5_MCA_SURVEY=1 BC5_MCA_CHECK=1 "$S" > "$W/4-check.out" 2>&1
same "submit blocks off / one copy / survey / both / both + check" "$(hash_of < "$W/4-off.out")" "$(hash_of < "$W/4-copy.out")" \
    "$(hash_of < "$W/4-survey.out")" "$(hash_of < "$W/4-both.out")" "$(hash_of < "$W/4-check.out")"
for f in 4-copy 4-survey 4-both 4-check; do grep -q 'at close.*DIFFERENCES 0 ' "$W/$f.out" || { echo "dryrun: FAIL: $f has differences" >&2; exit 1; }; done
grep 'at close' "$W/4-both.out"
grep -q 'one copy 20000 ' "$W/4-both.out" && grep -q 'survey 20000 ' "$W/4-both.out" || { echo "dryrun: FAIL: the words did not take" >&2; exit 1; }

echo "== 5 the unit patcher"
cp "$U/bc5LleAgc.cpp" "$W/unit/bc5LleAgc.cpp"
"$PY" -I "$K/mkmca_unit.py" "$(np "$W/unit")" | tee "$W/5-patch.out"
if "$PY" -I "$K/mkmca_unit.py" "$(np "$W/unit")" > "$W/5-second.out" 2>&1; then echo "dryrun: FAIL: the unit patcher ran twice" >&2; exit 1; fi
grep -q 'already applied' "$W/5-second.out" && echo "dryrun: the second run refused (already applied)"
"$PY" -I "$K/standin_unit.py" "$(np "$W/unit")" "$(np "$W/standin_unit.cpp")"
"$CXX" "${FLAGS[@]}" "$W/standin_unit.cpp" -o "$(exe "$W/unit_normal")"
"$CXX" "${FLAGS[@]}" -DBC5_LEAN "$W/standin_unit.cpp" -o "$(exe "$W/unit_lean")"
"$(exe "$W/unit_normal")" | tee "$W/5-normal.out"
"$(exe "$W/unit_lean")" | tee "$W/5-lean.out"
same "unit blocks normal / lean" "$(hash_of < "$W/5-normal.out")" "$(hash_of < "$W/5-lean.out")"
grep -q 'threads started: 1$' "$W/5-normal.out" && grep -q 'threads started: 0$' "$W/5-lean.out" || { echo "dryrun: FAIL: the memory-line thread count" >&2; exit 1; }

echo "== 6 the after-acceptance form (no word, no compare word) on a fresh copy of the backend"
mkdir -p "$W/final"; cp -r "$B/src" "$B/include" "$W/final/"
"$PY" -I "$K/mkmca_final_backend.py" "$(np "$W/final")" ${MCA_ANCHORS_ONLY:+--anchors-only} | tee "$W/6-patch.out"
if "$PY" -I "$K/mkmca_final_backend.py" "$(np "$W/final")" --anchors-only > "$W/6-second.out" 2>&1; then
    echo "dryrun: FAIL: the final patcher ran twice" >&2; exit 1
fi
grep -q 'already applied' "$W/6-second.out" && echo "dryrun: the second run refused (already applied)"
if "$PY" -I "$K/mkmca_final_backend.py" "$(np "$W/backend")" --anchors-only > "$W/6-over-test.out" 2>&1; then
    echo "dryrun: FAIL: the final patcher ran over the test form" >&2; exit 1
fi
grep -q 'the test form is applied here' "$W/6-over-test.out" && echo "dryrun: the final patcher refused the test form"
if grep -n 'mca::\|BC5_MCA_\|bc5/mca.hpp\|executed_offsets_of' "$W/final/src/direct.cpp" "$W/final/src/full_state.cpp"; then
    echo "dryrun: FAIL: the final form still names a word, the header or the removed walk" >&2; exit 1
fi
for f in indirect_check full_state; do
    "$CXX" "${FLAGS[@]}" -fsyntax-only -I "$W/final/include" -I "$W/gen" "$W/final/src/$f.cpp"
done
"$CXX" "${FLAGS[@]}" -O2 -I "$W/final/include" -I "$W/inc" "$K/test_prefix_real.cpp" "$W/final/src/full_state.cpp" -o "$(exe "$W/final_prefix")"
"$(exe "$W/final_prefix")" > "$W/6-prefix.out" 2>&1
"$PY" -I "$K/standin_direct.py" "$(np "$W/final")" "$(np "$W/final_standin.cpp")"
"$CXX" "${FLAGS[@]}" -I "$W/final/include" -I "$W/inc" -I "$W/gen" "$W/final_standin.cpp" "$W/final/src/policy.cpp" "$W/final/src/indirect_check.cpp" \
    "$W/final/src/reg_catch.cpp" "$W/final/src/state_stack.cpp" "${STUB[@]}" -o "$(exe "$W/final_standin")"
"$(exe "$W/final_standin")" > "$W/6-standin.out" 2>&1
same "prefix: today's code / final form" "$(hash_of < "$W/3-off.out")" "$(hash_of < "$W/6-prefix.out")"
same "submit blocks: today's code / final form" "$(hash_of < "$W/4-off.out")" "$(hash_of < "$W/6-standin.out")"

echo "== 7 the after-acceptance form with a cut left out: every choice of 3, 4, 7, each against today's code"
mkdir -p "$W/orig"; cp -r "$B/src" "$B/include" "$W/orig/"
"$PY" -I "$K/standin_direct.py" "$(np "$W/orig")" "$(np "$W/orig_standin.cpp")" > /dev/null
"$CXX" "${FLAGS[@]}" -I "$W/orig/include" -I "$W/inc" -I "$W/gen" "$W/orig_standin.cpp" "$W/orig/src/policy.cpp" "$W/orig/src/indirect_check.cpp" "$W/orig/src/reg_catch.cpp" "$W/orig/src/state_stack.cpp" "${STUB[@]}" -o "$(exe "$W/orig_standin")"
H0=$("$(exe "$W/orig_standin")" 2> /dev/null | hash_of)
same "today's code by the same stand-in / the switch form with no word" "$H0" "$(hash_of < "$W/4-off.out")"
for c in 3 4 7 3,4 3,7 4,7; do
    d=$W/cut-$(echo "$c" | tr -d ,); mkdir -p "$d"; cp -r "$B/src" "$B/include" "$d/"
    "$PY" -I "$K/mkmca_final_backend.py" "$(np "$d")" ${MCA_ANCHORS_ONLY:+--anchors-only} "--cuts=$c" > "$d/patch.out" 2>&1 || { tail -3 "$d/patch.out"; echo "dryrun: FAIL: the final patcher with cuts $c" >&2; exit 1; }
    "$PY" -I "$K/standin_direct.py" "$(np "$d")" "$(np "$d/standin.cpp")" > /dev/null
    "$CXX" "${FLAGS[@]}" -I "$d/include" -I "$W/inc" -I "$W/gen" "$d/standin.cpp" "$d/src/policy.cpp" "$d/src/indirect_check.cpp" "$d/src/reg_catch.cpp" "$d/src/state_stack.cpp" "${STUB[@]}" -o "$(exe "$d/standin")"
    "$CXX" "${FLAGS[@]}" -O2 -I "$d/include" -I "$W/inc" "$K/test_prefix_real.cpp" "$d/src/full_state.cpp" -o "$(exe "$d/prefix")"
    [ "$("$(exe "$d/standin")" 2> /dev/null | hash_of)" = "$H0" ] && [ "$("$(exe "$d/prefix")" 2> /dev/null | hash_of)" = "$(hash_of < "$W/3-off.out")" ] || { echo "dryrun: FAIL: cuts $c: a hash differs from today's code" >&2; exit 1; }
    echo "dryrun: cuts $c: $(grep -c 'wrote' "$d/patch.out") file(s) changed, the submit blocks and the prefix as today's code"
done

echo "dryrun: PASS (seven steps)"
