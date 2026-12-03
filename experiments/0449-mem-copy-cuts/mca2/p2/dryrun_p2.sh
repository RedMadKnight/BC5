#!/usr/bin/env bash
# BC5 kit mca2, part p2: the dry run. No device, no GPU, no emulator: everything runs on copies.
# Usage: bash dryrun_p2.sh <dir holding bc5LleAgc.cpp> <work dir (made new; must not exist)> [<backend dir> [<other backend dir>]]
#   The backend (its src/policy.cpp, src/reg_catch.cpp, include/, policy/pm4-policy.tsv are read, nothing is
#   written there) is the third argument or $BC5_BACKEND. It must be the backend that goes with the unit: a unit of
#   bake 0448f or later (submit_now calls pl439_gate) needs bake 0448f's policy.cpp (it holds exp 0439's tag uc439),
#   so that step 1 links the filter that unit runs with. The optional fourth argument is another backend whose
#   policy.cpp step 1 also holds the walk against (e.g. the filter of the bake before).
#   env: CXX (default g++), PY (default python3).
# Units this was run on (the anchors decide, no md5 is pinned): 49237a33 (written against), 9102ff4e (bake 0448d),
# 3ac8bbf4 (bake 0448f (b)).
# Steps, each must pass:
#   1  test_p2: the walk against the REAL policy::filter and against a word-for-word copy of the old probe and
#      second walk, 240,000 streams; again with BC5_REG_CATCH=log (60,000 streams); the test's copy of the old code
#      is checked to be the unit's text
#   2  mkp2.py on a copy of the unit; a second run must refuse
#   3  the changed block cut out of the patched unit, compiled as normal and as lean: no word / BC5_MCA_PROBE_WALK=1 /
#      the word + BC5_MCA_CHECK=1: one hash, DIFFERENCES 0, the walk taken; with the register catcher on the old
#      probe runs alone; a word that is not exactly "1" is off
#   4  mkp2_final.py on a second copy of the ORIGINAL unit; a second run must refuse; it must refuse the test form;
#      test_p2 against the after-acceptance header; the block as normal and as lean: the hash of step 3
# Every compile is -std=c++20 -Wall -Wextra -Werror.
set -euo pipefail
export LC_ALL=C LANGUAGE=C
[ $# -ge 2 ] && [ $# -le 4 ] || { echo "usage: dryrun_p2.sh <unit dir> <work dir> [<backend dir> [<other backend dir>]]" >&2; exit 2; }
U=$1; W=$2; B=${3:-${BC5_BACKEND:-}}; B2=${4:-}
K=$(cd "$(dirname "$0")" && pwd)
CXX=${CXX:-g++}
PY=${PY:-python3}
[ -n "$B" ] || { echo "dryrun p2: give the backend directory (third argument or BC5_BACKEND)" >&2; exit 2; }
[ ! -e "$W" ] || { echo "dryrun p2: $W exists; give a new directory" >&2; exit 2; }
[ -f "$U/bc5LleAgc.cpp" ] && [ -f "$B/src/policy.cpp" ] && [ -f "$B/policy/pm4-policy.tsv" ] || { echo "dryrun p2: sources not found" >&2; exit 2; }
[ -z "$B2" ] || [ -f "$B2/src/policy.cpp" ] || { echo "dryrun p2: $B2/src/policy.cpp not found" >&2; exit 2; }
unset BC5_MCA_PROBE_WALK BC5_MCA_CHECK BC5_REG_CATCH P2_NO_INDEX_LOADS BC5_0439_REL_DST_MEM
mkdir -p "$W/inc/bc5" "$W/gen" "$W/gen2" "$W/t/src/libs" "$W/t/src/bc5" "$W/f/src/libs" "$W/f/src/bc5" "$W/x/src/libs" "$W/x/src/bc5"
FLAGS=(-std=c++20 -O2 -Wall -Wextra -Werror -D_CRT_SECURE_NO_WARNINGS)
exe() { case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) echo "$1.exe";; *) echo "$1";; esac; }
np() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else echo "$1"; fi; } # a path Python can open
md5() { md5sum "$1" | cut -c1-32; }
hash_of() { sed -n 's/.*hash \([0-9a-f]\{16\}\).*/\1/p' | tail -1; }
fail() { echo "dryrun p2: FAIL: $*" >&2; exit 1; }
same() { # same <label> <hash>...
    local label=$1 first=$2; shift 2
    [ -n "$first" ] || fail "$label: no hash printed"
    for h in "$@"; do [ "$h" = "$first" ] || fail "$label: hashes differ ($first / $h)"; done
    echo "dryrun p2: $label: one hash, $first"
}
BSRC=("$B/src/policy.cpp" "$B/src/reg_catch.cpp")
INC=(-I "$B/include" -I "$W/gen" -I "$K")
PASS_LINE='^mca2 p2 test: PASS[[:space:]]*$'
NO_DIFF='DIFFERENCES 0[[:space:]]*$'
IDLE='probes 0, walk took 0, compared 0, fell back 0,'

echo "== 0 inputs"
echo "dryrun p2: unit md5 $(md5 "$U/bc5LleAgc.cpp") (written against 49237a33ba243ba855af4040a077eba8; also run on 9102ff4e93b483aa6701e1551e1468b1 of bake 0448d and 3ac8bbf4cfb7693327c1a05313254ca4 of bake 0448f (b))"
echo "dryrun p2: policy.cpp md5 $(md5 "$B/src/policy.cpp") (read: e8541e0a7f5b090b3a867a0549ae5040, and 85aa4072dc6a40e1eedd15d91ef5f6fa of bake 0448f), policy.hpp $(md5 "$B/include/bc5/policy.hpp") (ebea3dec7c7b01ada54109b27fbc9324), pm4-policy.tsv $(md5 "$B/policy/pm4-policy.tsv") (08716ba605e9949a1efce796f8e53829)"
if grep -q $'^\tpl439_gate(); ' "$U/bc5LleAgc.cpp"; then
    grep -q 'tag uc439' "$B/src/policy.cpp" || fail "the unit is of bake 0448f or later but $B/src/policy.cpp is not that bake's filter (no tag uc439): give the backend that goes with the unit"
    echo "dryrun p2: the unit is of bake 0448f or later; the backend's filter is that bake's (tag uc439)"
fi
gen_tsv() { # gen_tsv <backend dir> <out dir>
    "$PY" -I -c "import sys; s=open(sys.argv[1],'rb').read().decode(); t=open(sys.argv[2],'rb').read().decode(); assert '@BC5_POLICY_TSV@' in s; open(sys.argv[3],'wb').write(s.replace('@BC5_POLICY_TSV@',t).encode())" \
        "$(np "$1/src/policy_tsv.hpp.in")" "$(np "$1/policy/pm4-policy.tsv")" "$(np "$2/policy_tsv.hpp")"
}
gen_tsv "$B" "$W/gen"
[ -z "$B2" ] || gen_tsv "$B2" "$W/gen2"

echo "== 1 the walk against the real filter"
cp "$K/p2.hpp" "$W/inc/bc5/mca2_p2.hpp"
"$PY" -I "$K/oldtext_p2.py" "$(np "$K/test_p2.cpp")" "$(np "$U/bc5LleAgc.cpp")" | tr -d '\r'
"$CXX" "${FLAGS[@]}" -I "$W/inc" "${INC[@]}" "$K/test_p2.cpp" "${BSRC[@]}" -o "$(exe "$W/test_p2")"
"$(exe "$W/test_p2")" > "$W/1-test.out" 2> "$W/1-test.err" || { cat "$W/1-test.out"; fail "test_p2"; }
tr -d '\r' < "$W/1-test.out"
grep -q "$PASS_LINE" "$W/1-test.out" || fail "test_p2 did not print PASS"
BC5_REG_CATCH=log P2_NO_INDEX_LOADS=1 "$(exe "$W/test_p2")" 60000 > "$W/1-test-catch.out" 2> "$W/1-test-catch.err" || { cat "$W/1-test-catch.out"; fail "test_p2 with the register catcher"; }
grep -q "$PASS_LINE" "$W/1-test-catch.out" || fail "test_p2 with the register catcher did not print PASS"
grep -q 'bc5-reg-catch' "$W/1-test-catch.err" || fail "the register catcher did not run in the second pass"
echo "dryrun p2: with BC5_REG_CATCH=log (60,000 streams, $(grep -c 'bc5-reg-catch' "$W/1-test-catch.err") catcher lines): $(tail -1 "$W/1-test-catch.out" | tr -d '\r')"
if grep -q 'BC5_0439_REL_DST_MEM' "$B/src/policy.cpp"; then
    # bake 0448f's filter rewrites RELEASE_MEM's DST_SEL in its output with this word on (policy.cpp, tag uc439): the
    # answer must not move with it
    "$(exe "$W/test_p2")" 60000 > "$W/1-test-60k.out" 2> /dev/null || { cat "$W/1-test-60k.out"; fail "test_p2, 60,000 streams"; }
    BC5_0439_REL_DST_MEM=1 "$(exe "$W/test_p2")" 60000 > "$W/1-test-uc.out" 2> "$W/1-test-uc.err" || { cat "$W/1-test-uc.out"; fail "test_p2 with BC5_0439_REL_DST_MEM=1"; }
    grep -q "$PASS_LINE" "$W/1-test-uc.out" || fail "test_p2 with BC5_0439_REL_DST_MEM=1 did not print PASS"
    grep -q 'RELEASE_MEM data writes given DST_SEL MEM' "$W/1-test-uc.err" || fail "the uc439 rewrite did not run with BC5_0439_REL_DST_MEM=1"
    cmp -s "$W/1-test-60k.out" "$W/1-test-uc.out" || fail "test_p2 counts move with BC5_0439_REL_DST_MEM=1"
    echo "dryrun p2: with BC5_0439_REL_DST_MEM=1 (60,000 streams; the filter's uc439 rewrite ran, last count line: $(grep 'RELEASE_MEM data writes given' "$W/1-test-uc.err" | tail -1 | tr -d '\r' | sed 's/^\[bc5\] //')): PASS, the same counts as without it"
fi
if [ -n "$B2" ]; then
    echo "dryrun p2: the other filter: policy.cpp md5 $(md5 "$B2/src/policy.cpp"), policy.hpp $(md5 "$B2/include/bc5/policy.hpp"), pm4-policy.tsv $(md5 "$B2/policy/pm4-policy.tsv")"
    "$CXX" "${FLAGS[@]}" -I "$W/inc" -I "$B2/include" -I "$W/gen2" -I "$K" "$K/test_p2.cpp" "$B2/src/policy.cpp" "$B2/src/reg_catch.cpp" -o "$(exe "$W/test_p2_other")"
    "$(exe "$W/test_p2_other")" > "$W/1-test-other.out" 2> /dev/null || { cat "$W/1-test-other.out"; fail "test_p2 against the other filter"; }
    grep -q "$PASS_LINE" "$W/1-test-other.out" || fail "test_p2 against the other filter did not print PASS"
    tr -d '\r' < "$W/1-test-other.out" | sed 's/^/  other filter: /'
    if cmp -s "$W/1-test.out" "$W/1-test-other.out"; then echo "dryrun p2: the other filter: PASS, the same counts as this filter"; else echo "dryrun p2: the other filter: PASS, other counts than this filter"; fi
fi

echo "== 2 the test-form patcher"
cp "$U/bc5LleAgc.cpp" "$W/t/src/libs/bc5LleAgc.cpp"
"$PY" -I "$K/mkp2.py" "$(np "$W/t/src/libs")" | tr -d '\r' | tee "$W/2-patch.out"
if "$PY" -I "$K/mkp2.py" "$(np "$W/t/src/libs")" > "$W/2-second.out" 2>&1; then fail "the test-form patcher ran twice"; fi
grep -q 'already applied' "$W/2-second.out" || fail "the second run did not say 'already applied'"
echo "dryrun p2: the second run refused (already applied)"
cmp -s "$K/p2.hpp" "$W/t/src/bc5/mca2_p2.hpp" || fail "the installed header is not p2.hpp"
[ "$(grep -c 'kit mca2 (p2)' "$W/t/src/libs/bc5LleAgc.cpp")" = 14 ] || fail "not 14 kit lines in the patched unit"
if diff <(tr -d '\r' < "$U/bc5LleAgc.cpp") <(tr -d '\r' < "$W/t/src/libs/bc5LleAgc.cpp") | grep -q '^<'; then fail "the test form removed or changed a line"; fi
echo "dryrun p2: 14 lines added, none removed or changed"

echo "== 3 the changed block, test form"
"$PY" -I "$K/standin_p2.py" "$(np "$W/t/src/libs")" "$(np "$W/standin_t.cpp")" | tr -d '\r'
"$CXX" "${FLAGS[@]}" -I "$W/t/src" "${INC[@]}" "$W/standin_t.cpp" "${BSRC[@]}" -o "$(exe "$W/st_normal")"
"$CXX" "${FLAGS[@]}" -DBC5_LEAN -I "$W/t/src" "${INC[@]}" "$W/standin_t.cpp" "${BSRC[@]}" -o "$(exe "$W/st_lean")"
HS=()
for b in normal lean; do
    S=$(exe "$W/st_$b")
    "$S" > "$W/3-$b-off.out" 2> "$W/3-$b-off.err" || fail "stand-in $b, no word"
    BC5_MCA_PROBE_WALK=1 "$S" > "$W/3-$b-on.out" 2> "$W/3-$b-on.err" || fail "stand-in $b, the word on"
    BC5_MCA_PROBE_WALK=1 BC5_MCA_CHECK=1 "$S" > "$W/3-$b-check.out" 2> "$W/3-$b-check.err" || fail "stand-in $b, the word and the compare word"
    for f in off on check; do
        grep -q "$NO_DIFF" "$W/3-$b-$f.out" || fail "stand-in $b $f: differences"
        HS+=("$(hash_of < "$W/3-$b-$f.out")")
    done
    grep -q "$IDLE" "$W/3-$b-off.out" || fail "stand-in $b: the walk ran with the word off"
    grep -q 'compared 0, fell back 0,' "$W/3-$b-on.out" && ! grep -q 'walk took 0,' "$W/3-$b-on.out" || fail "stand-in $b: the word did not take"
    grep -q 'walk took 0,' "$W/3-$b-check.out" && ! grep -q 'compared 0,' "$W/3-$b-check.out" && ! grep -q 'page lists compared 0,' "$W/3-$b-check.out" || fail "stand-in $b: the compare word did not compare"
    # the register catcher: streams without LOAD_*_REG_INDEX (the catcher reads their lists from memory)
    P2_NO_INDEX_LOADS=1 "$S" > "$W/3-$b-catch-off.out" 2> /dev/null || fail "stand-in $b, the catcher's streams, no word"
    P2_NO_INDEX_LOADS=1 BC5_MCA_PROBE_WALK=1 BC5_REG_CATCH=log "$S" > "$W/3-$b-catch.out" 2> /dev/null || fail "stand-in $b, the word with the register catcher"
    grep -q 'walk took 0, compared 0,' "$W/3-$b-catch.out" && ! grep -q 'fell back 0,' "$W/3-$b-catch.out" || fail "stand-in $b: with the register catcher on the old probe must run alone"
    same "block, $b, streams without index loads: no word / word + BC5_REG_CATCH=log (the old probe alone)" "$(hash_of < "$W/3-$b-catch-off.out")" "$(hash_of < "$W/3-$b-catch.out")"
    BC5_MCA_PROBE_WALK=yes BC5_MCA_CHECK=1 "$S" > "$W/3-$b-notone.out" 2> /dev/null || fail "stand-in $b, the word set to something else than 1"
    grep -q "$IDLE" "$W/3-$b-notone.out" || fail "stand-in $b: a word that is not exactly 1 was taken as on"
done
same "block, test form: normal and lean x (no word / word / word + check)" "${HS[@]}"
tail -1 "$W/3-normal-on.out" | tr -d '\r'
tail -1 "$W/3-normal-check.out" | tr -d '\r'
tail -1 "$W/3-lean-check.out" | tr -d '\r'
grep 'mca2 p2 at close' "$W/3-normal-check.err" | tr -d '\r' || fail "the normal build printed no summary line"
grep -q 'mca2 p2 periodic' "$W/3-normal-check.err" || fail "the normal build printed no periodic summary line"
if grep -q 'mca2 p2' "$W/3-lean-check.err"; then fail "the lean build printed a summary line"; fi
echo "dryrun p2: the summary line is printed by the normal build only ($(grep -c 'mca2 p2 periodic' "$W/3-normal-check.err") periodic lines, one every 4,096 probes)"

echo "== 4 the after-acceptance patcher"
cp "$U/bc5LleAgc.cpp" "$W/f/src/libs/bc5LleAgc.cpp"
"$PY" -I "$K/mkp2_final.py" "$(np "$W/f/src/libs")" | tr -d '\r' | tee "$W/4-patch.out"
if "$PY" -I "$K/mkp2_final.py" "$(np "$W/f/src/libs")" > "$W/4-second.out" 2>&1; then fail "the after-acceptance patcher ran twice"; fi
grep -q 'already applied' "$W/4-second.out" || fail "the second run did not say 'already applied'"
cp "$W/t/src/libs/bc5LleAgc.cpp" "$W/x/src/libs/bc5LleAgc.cpp"
if "$PY" -I "$K/mkp2_final.py" "$(np "$W/x/src/libs")" > "$W/4-ontest.out" 2>&1; then fail "the after-acceptance patcher went on top of the test form"; fi
echo "dryrun p2: the second run refused, and so did a run on top of the test form"
if grep -q -e 'getenv' -e 'BC5_MCA_' -e 'reg_catch' -e 'fprintf' "$W/f/src/bc5/mca2_p2.hpp"; then fail "the after-acceptance header still names a word"; fi
if grep -q -e 'scratch(num_dwords)' -e 'st.unmapped_drops != 0' -e 'BC5_MCA_PROBE_WALK' -e 'mca2p2::mode' -e 'mca2p2::compare' "$W/f/src/libs/bc5LleAgc.cpp"; then fail "the after-acceptance unit still holds the filter probe or a word"; fi
echo "dryrun p2: unit lines $(tr -d '\r' < "$U/bc5LleAgc.cpp" | wc -l) -> $(tr -d '\r' < "$W/f/src/libs/bc5LleAgc.cpp" | wc -l); header $(wc -l < "$W/f/src/bc5/mca2_p2.hpp") lines ($(grep -vc -e '^ *//' -e '^ *$' "$W/f/src/bc5/mca2_p2.hpp") without comment lines and blanks)"
"$CXX" "${FLAGS[@]}" -I "$W/f/src" "${INC[@]}" "$K/test_p2.cpp" "${BSRC[@]}" -o "$(exe "$W/test_p2_final")"
"$(exe "$W/test_p2_final")" > "$W/4-test.out" 2> /dev/null || { cat "$W/4-test.out"; fail "test_p2 against the after-acceptance header"; }
grep -q "$PASS_LINE" "$W/4-test.out" || fail "test_p2 against the after-acceptance header did not print PASS"
cmp -s "$W/1-test.out" "$W/4-test.out" || fail "test_p2 prints other counts with the after-acceptance header"
echo "dryrun p2: test_p2 against the after-acceptance header: PASS, the same counts"
"$PY" -I "$K/standin_p2.py" "$(np "$W/f/src/libs")" "$(np "$W/standin_f.cpp")" --final | tr -d '\r'
"$CXX" "${FLAGS[@]}" -I "$W/f/src" "${INC[@]}" "$W/standin_f.cpp" "${BSRC[@]}" -o "$(exe "$W/sf_normal")"
"$CXX" "${FLAGS[@]}" -DBC5_LEAN -I "$W/f/src" "${INC[@]}" "$W/standin_f.cpp" "${BSRC[@]}" -o "$(exe "$W/sf_lean")"
"$(exe "$W/sf_normal")" > "$W/4-normal.out" 2> /dev/null || fail "stand-in, after acceptance, normal"
BC5_MCA_PROBE_WALK=1 BC5_MCA_CHECK=1 "$(exe "$W/sf_lean")" > "$W/4-lean.out" 2> /dev/null || fail "stand-in, after acceptance, lean"
same "block: test form (step 3) and after acceptance (normal, lean)" "${HS[0]}" "$(hash_of < "$W/4-normal.out")" "$(hash_of < "$W/4-lean.out")"
tail -1 "$W/4-normal.out" | tr -d '\r'

echo "dryrun p2: PASS"
