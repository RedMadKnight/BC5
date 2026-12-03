#!/usr/bin/env bash
# BC5 kit mca2 (p6): the stand-in dry run. No device, no GPU, no emulator: the patchers run on COPIES of the unit.
# Usage: bash dryrun_p6.sh <dir holding bc5LleAgc.cpp> <work dir (made new; must not exist)>
#   env: CXX (default: g++), PY (default: python3), BACKEND (default: ../../../bc5/backend from this script: the
#        backend's policy.cpp, its headers and its policy table are compiled in; nothing of it is changed).
# Steps, each must pass:
#   1  test_p6: the header against word-for-word copies of the old code (cut on; cut on with the compare word)
#   2  mkp6.py (test form) on a copy; a second run must refuse; a CRLF copy gives the same text with CRLF kept
#   3  mkp6_final.py (after acceptance) on a second copy of the ORIGINAL; a second run and a run on the test form refuse
#   4  the four changed blocks cut out of the patched unit, between stand-ins, normal and lean (-DBC5_LEAN):
#      word off / on / on + BC5_MCA_CHECK=1, and the final form: one hash; DIFFERENCES 0, CHANGED 0
# Every compile is -std=c++20 -Wall -Wextra -Werror.
set -euo pipefail
export LC_ALL=C LANGUAGE=C
[ $# -eq 2 ] || { echo "usage: dryrun_p6.sh <unit dir> <work dir>" >&2; exit 2; }
U=$1; W=$2
K=$(cd "$(dirname "$0")" && pwd)
B=${BACKEND:-$K/../../../bc5/backend}
CXX=${CXX:-g++}
PY=${PY:-python3}
[ ! -e "$W" ] || { echo "dryrun p6: $W exists; give a new directory" >&2; exit 2; }
[ -f "$U/bc5LleAgc.cpp" ] || { echo "dryrun p6: $U/bc5LleAgc.cpp not found" >&2; exit 2; }
[ -f "$B/src/policy.cpp" ] || { echo "dryrun p6: backend not found at $B (set BACKEND)" >&2; exit 2; }
mkdir -p "$W/gen" "$W/test/src/libs" "$W/test/src/bc5" "$W/final/src/libs" "$W/final/src/bc5" "$W/crlf/src/libs" "$W/crlf/src/bc5"
FLAGS=(-std=c++20 -O1 -Wall -Wextra -Werror -D_CRT_SECURE_NO_WARNINGS)
exe() { case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) echo "$1.exe";; *) echo "$1";; esac; }
np() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else echo "$1"; fi; } # a path Python can open
hash_of() { sed -n 's/.*hash \([0-9a-f]\{16\}\).*/\1/p' | tail -1; }
diag_of() { sed -n 's/.*diag \([0-9a-f]\{16\}\).*/\1/p' | tail -1; }
same() { # same <label> <hash>...
    local label=$1 first=$2; shift 2
    [ -n "$first" ] || { echo "dryrun p6: FAIL: $label: nothing printed" >&2; exit 1; }
    for h in "$@"; do [ "$h" = "$first" ] || { echo "dryrun p6: FAIL: $label: values differ ($first / $h)" >&2; exit 1; }; done
    echo "dryrun p6: $label: one value, $first"
}
"$PY" -I -c "import sys; s=open(sys.argv[1],'rb').read().decode(); t=open(sys.argv[2],'rb').read().decode(); assert '@BC5_POLICY_TSV@' in s; open(sys.argv[3],'wb').write(s.replace('@BC5_POLICY_TSV@',t).encode())" \
    "$(np "$B/src/policy_tsv.hpp.in")" "$(np "$B/policy/pm4-policy.tsv")" "$(np "$W/gen/policy_tsv.hpp")"
POLICY=("$B/src/policy.cpp" "$B/src/reg_catch.cpp")
# Bake 0448f: the same script runs on unit 9102ff4e (bake 0448d) and on 3ac8bbf4 (bake 0448f b, exp 0439 merged: acb_ring
# asks pl439_ring_for first). Which of the two acb_ring forms the unit has is printed; the stand-in follows it.
echo "dryrun p6: unit md5 $(md5sum < "$U/bc5LleAgc.cpp" | cut -c1-32), $(wc -l < "$U/bc5LleAgc.cpp") lines; acb_ring: $(grep -q 'pl439_ring_for(t_queue_idx, w428_rings(), ib, num_dwords)' "$U/bc5LleAgc.cpp" && echo 'pl439_ring_for, then w428_queue_ring (exp 0439 merged)' || echo 'w428_queue_ring alone'); backend policy.cpp md5 $(md5sum < "$B/src/policy.cpp" | cut -c1-8)"

echo "== 1 the header against the old code"
"$CXX" "${FLAGS[@]}" -O2 -I "$K" -I "$B/include" -I "$W/gen" "$K/test_p6.cpp" "${POLICY[@]}" -o "$(exe "$W/test_p6")"
"$(exe "$W/test_p6")" on > "$W/1-on.out" 2> "$W/1-on.err"
"$(exe "$W/test_p6")" check > "$W/1-check.out" 2> "$W/1-check.err"
cat "$W/1-on.out" "$W/1-check.out"
grep -q '^mca2 p6 test: PASS$' "$W/1-on.out" && grep -q '^mca2 p6 test: PASS$' "$W/1-check.out"
grep -q 'planted: changed 1, differences 2$' "$W/1-check.out" || { echo "dryrun p6: FAIL: the compare word did not see the planted change" >&2; exit 1; }

echo "== 2 the test-form patcher"
cp "$U/bc5LleAgc.cpp" "$W/test/src/libs/bc5LleAgc.cpp"
"$PY" -I "$K/mkp6.py" "$(np "$W/test/src/libs")" | tee "$W/2-patch.out"
if "$PY" -I "$K/mkp6.py" "$(np "$W/test/src/libs")" > "$W/2-second.out" 2>&1; then echo "dryrun p6: FAIL: the patcher ran twice" >&2; exit 1; fi
grep -q 'already applied' "$W/2-second.out" && echo "dryrun p6: the second run refused (already applied)"
cmp -s "$K/p6.hpp" "$W/test/src/bc5/acb_once.hpp" || { echo "dryrun p6: FAIL: the header was not installed" >&2; exit 1; }
sed 's/\r$//; s/$/\r/' "$U/bc5LleAgc.cpp" > "$W/crlf/src/libs/bc5LleAgc.cpp"
"$PY" -I "$K/mkp6.py" "$(np "$W/crlf/src/libs")" > "$W/2-crlf.out"
[ "$(tr -cd '\r' < "$W/crlf/src/libs/bc5LleAgc.cpp" | wc -c)" = "$(wc -l < "$W/crlf/src/libs/bc5LleAgc.cpp")" ] || { echo "dryrun p6: FAIL: CRLF not kept" >&2; exit 1; }
tr -d '\r' < "$W/crlf/src/libs/bc5LleAgc.cpp" | cmp -s - "$W/test/src/libs/bc5LleAgc.cpp" || { echo "dryrun p6: FAIL: the CRLF copy got another text" >&2; exit 1; }
echo "dryrun p6: a CRLF copy keeps CRLF and gets the same text"

echo "== 3 the after-acceptance patcher, on the original"
cp "$U/bc5LleAgc.cpp" "$W/final/src/libs/bc5LleAgc.cpp"
"$PY" -I "$K/mkp6_final.py" "$(np "$W/final/src/libs")" | tee "$W/3-patch.out"
if "$PY" -I "$K/mkp6_final.py" "$(np "$W/final/src/libs")" > "$W/3-second.out" 2>&1; then echo "dryrun p6: FAIL: the final patcher ran twice" >&2; exit 1; fi
if "$PY" -I "$K/mkp6_final.py" "$(np "$W/crlf/src/libs")" > "$W/3-on-test.out" 2>&1; then echo "dryrun p6: FAIL: the final patcher ran on the test form" >&2; exit 1; fi
grep -q 'already applied' "$W/3-second.out" && grep -q 'already applied' "$W/3-on-test.out" && echo "dryrun p6: the second run and the run on the test form refused (already applied)"
cmp -s "$K/p6_final.hpp" "$W/final/src/bc5/acb_once.hpp" || { echo "dryrun p6: FAIL: the final header was not installed" >&2; exit 1; }

echo "== 4 the changed blocks between stand-ins"
for form in test final; do
    "$PY" -I "$K/standin_p6.py" "$(np "$W/$form/src/libs")" "$(np "$W/standin_$form.cpp")" | tr -d '\r' | tee -a "$W/4-standin.out"
    "$CXX" "${FLAGS[@]}" -I "$W/$form/src" -I "$K" -I "$B/include" -I "$W/gen" "$W/standin_$form.cpp" "${POLICY[@]}" -o "$(exe "$W/standin_${form}_normal")"
    "$CXX" "${FLAGS[@]}" -DBC5_LEAN -I "$W/$form/src" -I "$K" -I "$B/include" -I "$W/gen" "$W/standin_$form.cpp" "${POLICY[@]}" -o "$(exe "$W/standin_${form}_lean")"
done
echo "dryrun p6: both forms compile as normal and as lean"
if grep -q 'pl439_ring_for(t_queue_idx' "$U/bc5LleAgc.cpp"; then
    grep -q 'pl439_ring_for stood in' "$W/4-standin.out" || { echo "dryrun p6: FAIL: the unit asks pl439_ring_for but the stand-in did not stand it in" >&2; exit 1; }
fi
run() { # run <out> <exe> [VAR=value...]
    local out=$1 bin=$2; shift 2
    env -u BC5_MCA_ACB_ONCE -u BC5_MCA_CHECK -u BC5_DIRECT_ACB_MEC_INDIRECT "$@" "$(exe "$W/$bin")" > "$W/$out.out" 2> "$W/$out.err"
}
for mec in 1 0; do
    for b in normal lean; do
        run "4-$b-mec$mec-off"   "standin_test_$b"  BC5_DIRECT_ACB_MEC_INDIRECT=$mec
        run "4-$b-mec$mec-on"    "standin_test_$b"  BC5_DIRECT_ACB_MEC_INDIRECT=$mec BC5_MCA_ACB_ONCE=1
        run "4-$b-mec$mec-check" "standin_test_$b"  BC5_DIRECT_ACB_MEC_INDIRECT=$mec BC5_MCA_ACB_ONCE=1 BC5_MCA_CHECK=1
        run "4-$b-mec$mec-final" "standin_final_$b" BC5_DIRECT_ACB_MEC_INDIRECT=$mec
        same "diag, $b build, MEC_INDIRECT=$mec: off / on / on + check / final" "$(diag_of < "$W/4-$b-mec$mec-off.out")" "$(diag_of < "$W/4-$b-mec$mec-on.out")" \
            "$(diag_of < "$W/4-$b-mec$mec-check.out")" "$(diag_of < "$W/4-$b-mec$mec-final.out")"
        grep -q 'word 0 check 0' "$W/4-$b-mec$mec-off.out" && grep -q 'word 1 check 0' "$W/4-$b-mec$mec-on.out" && grep -q 'word 1 check 1' "$W/4-$b-mec$mec-check.out" \
            || { echo "dryrun p6: FAIL: the words were not read ($b, mec $mec)" >&2; exit 1; }
        for f in off on check; do
            grep -q 'CHANGED 0; DIFFERENCES 0$' "$W/4-$b-mec$mec-$f.out" || { echo "dryrun p6: FAIL: 4-$b-mec$mec-$f has differences or changed buffers" >&2; exit 1; }
        done
    done
    same "hash, MEC_INDIRECT=$mec: normal and lean, off / on / on + check / final" \
        "$(hash_of < "$W/4-normal-mec$mec-off.out")" "$(hash_of < "$W/4-normal-mec$mec-on.out")" "$(hash_of < "$W/4-normal-mec$mec-check.out")" "$(hash_of < "$W/4-normal-mec$mec-final.out")" \
        "$(hash_of < "$W/4-lean-mec$mec-off.out")" "$(hash_of < "$W/4-lean-mec$mec-on.out")" "$(hash_of < "$W/4-lean-mec$mec-check.out")" "$(hash_of < "$W/4-lean-mec$mec-final.out")"
done
grep -q 'from the kept answer 0, asked and kept 0, no entry 0; ready from the list 0, old walk 0' "$W/4-normal-mec1-off.out" || { echo "dryrun p6: FAIL: the cut ran with the word off" >&2; exit 1; }
if grep -q 'from the kept answer 0,' "$W/4-normal-mec1-on.out" || grep -q 'ready from the list 0,' "$W/4-normal-mec1-on.out"; then echo "dryrun p6: FAIL: the cut did not take with the word on" >&2; exit 1; fi
grep -q 'ready from the list 0, old walk [1-9]' "$W/4-normal-mec1-check.out" || { echo "dryrun p6: FAIL: the compare word did not run the old walk" >&2; exit 1; }
head -1 "$W/4-normal-mec1-on.out"
sed -n 2p "$W/4-normal-mec1-on.out"
sed -n 2p "$W/4-normal-mec1-check.out"
sed -n 2p "$W/4-lean-mec1-check.out"
tail -1 "$W/4-normal-mec1-check.err"

echo "dryrun p6: PASS"
