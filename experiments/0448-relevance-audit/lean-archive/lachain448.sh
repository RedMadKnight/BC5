#!/usr/bin/env bash
# BC5 exp 0448, the backend lean archive, step (a), as one box-side unit. CPU only: no emulator, no GPU, no shared
# file written. Everything is under ~/bc5-work/exp0448/la.
# Step (a) is plumbing with nothing under the lean guard, so the proof is that the plumbing changes nothing:
#   1. a copy of the shared backend export, with backend-kind.patch and cmake-kind.py applied (the CMake option
#      BC5_LEAN, the kind symbol's unit and header, its test)
#   2. two archives built as tools/scripts/bc5-build.sh builds the shared one (Release, BC5_WITH_AMDGPU=ON, tests
#      off), one with -DBC5_LEAN=OFF and one with ON, each timed (the build-time cost of the second archive)
#   3. the two archives object by object (backend-kinds-check.sh): exactly one object may differ, backend_kind.cpp.o
#   4. the normal archive against the shared archive, member by member: reported, not required (the shared one was
#      built in another directory); every common member equal means the option leaves the shared archive as it is
#   5. the link guard: host-kind.cpp compiled both ways and linked against both archives: the two matching pairs
#      must link, run and print their kind, the two mixed pairs must fail naming the missing symbol
#   6. the backend unit tests in both kinds (Release, tests on, as the bake chains run them)
# The kit directory (this script's) holds: backend-kind.patch (the three new files), cmake-kind.py (the build file's four
# edits by anchor: main's CMakeLists.txt and the deployed export's are not the same file), backend-kinds-check.sh, host-kind.cpp.
# Run: systemd-run --user --unit=x448la --collect -p RuntimeMaxSec=3600 --working-directory=$HOME/bc5-work/exp0448 \
#        bash $HOME/bc5-work/exp0448/lean-archive/lachain448.sh
# LA_STEP=b: step (b) on top (mklb448.py, also beside this script): the backend's diagnostic word readers and its
# register catcher under the lean guard. The proof changes with it: the NORMAL archive must still equal the shared
# one member for member (required, not only reported), the lean archive may differ in the units the guard reaches
# (they are listed), and the four words (BC5_REG_CATCH, BC5_DIRECT_DRAW_ARGS_JOURNAL, BC5_REIMPL_FW_DATA,
# BC5_REIMPL_FW_COMPARE) must be in the normal archive and absent from the lean one. Outputs go to la-b.
# Refuses while an emulator runs or the box lock is held: a build beside a measured run would spoil its figures.
# Note for editing: no apostrophe inside a ${...} word.
set -u
export LC_ALL=C LANGUAGE=C
HERE=$(cd "$(dirname "$0")" && pwd)
STEP=${LA_STEP:-a}
W=${BC5_WORK:-$HOME/bc5-work}; X=$W/exp0448; A=$X/la; [ "$STEP" = b ] && A=$X/la-b; BT=$W/d19/export/backend; TC=${BC5_TOOLCHAIN:-$HOME/bc5-toolchain}; L=$W/BOX-LOCK
SA=$W/backend-ubuntu/libbc5_backend.a; OUT=$A/la-result.txt; JOBS=${JOBS:-$(nproc)}
say() { echo "lachain448: $(date '+%F %T') $*" | tee -a "$OUT"; }
stop() { say "STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
declare -F say stop m8 > /dev/null || { echo "lachain448.sh: its own functions are not defined: refused"; exit 1; }
mkdir -p "$A" || exit 1
: > "$OUT"
case $STEP in a | b) ;; *) echo "LA_STEP must be a or b"; exit 2 ;; esac
[ "$STEP" = a ] || [ -f "$HERE/mklb448.py" ] || stop "LA_STEP=b and mklb448.py is not beside this script"
for f in backend-kind.patch cmake-kind.py backend-kinds-check.sh host-kind.cpp; do [ -f "$HERE/$f" ] || stop "$f is not beside this script"; done
[ "$(m8 "$HERE/backend-kind.patch")" = 7ba530ce ] || stop "backend-kind.patch is not 7ba530ce"
pgrep -x kyty_emulator > /dev/null && stop "an emulator runs"
[ -s "$L" ] && stop "the box lock is held: $(head -c 160 "$L")"
[ -r "$TC/env.sh" ] || stop "no $TC/env.sh (the host toolchain)"
[ -f "$BT/CMakeLists.txt" ] && [ -f "$SA" ] || stop "no backend export or no shared archive"
FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
[ "${FREE:-0}" -ge 80 ] || stop "$FREE GB free, under 80"
say "start: export direct.cpp $(m8 "$BT/src/direct.cpp"), CMakeLists $(m8 "$BT/CMakeLists.txt"), shared archive $(m8 "$SA"), $JOBS jobs"
# ---- 1. the source copy ----
rm -rf "$A/src" "$A/normal" "$A/lean" "$A/tests-normal" "$A/tests-lean" "$A/link"
mkdir -p "$A/src" "$A/link" && cp -a "$BT" "$A/src/backend" || stop "copy the export"
rm -rf "$A/src/backend/build"
( cd "$A/src" && git -c core.autocrlf=false apply --whitespace=nowarn "$HERE/backend-kind.patch" ) || stop "backend-kind.patch (three new files) does not apply to the copy of the export"
python3 -I "$HERE/cmake-kind.py" "$A/src/backend/CMakeLists.txt" >> "$OUT" 2>&1 || stop "cmake-kind.py: an anchor is missing in the CMakeLists.txt of the export ($(m8 "$BT/CMakeLists.txt"))"
[ -f "$A/src/backend/src/backend_kind.cpp" ] && grep -q 'option(BC5_LEAN' "$A/src/backend/CMakeLists.txt" || stop "the patch left no kind unit or no option"
if [ "$STEP" = b ]; then python3 -I "$HERE/mklb448.py" "$A/src/backend" >> "$OUT" 2>&1 || stop "mklb448.py: an anchor is missing in the export"; fi
grep -rn 'BC5_LEAN' "$A/src/backend/src" "$A/src/backend/include" | grep -v 'backend_kind' > "$A/guarded.txt"
say "source: patched; lines under the lean guard outside the kind unit: $(wc -l < "$A/guarded.txt") (step (a) expects 0; step (b) its own guard lines)"
set +u; . "$TC/env.sh"; set -u
for t in cmake ninja clang++ ar nm; do command -v $t > /dev/null || stop "$t is not on the path after $TC/env.sh"; done
# ---- 2. the two archives, as bc5-build.sh builds the shared one ----
build() { # <kind> <ON|OFF> <dir> <tests ON|OFF> <amdgpu ON|OFF>
    local t0; t0=$(date +%s)
    cmake -S "$A/src/backend" -B "$3" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ \
        -DBC5_WITH_AMDGPU=$5 -DBC5_BUILD_TESTS=$4 -DBC5_LEAN=$2 > "$3.configure.out" 2>&1 || { tail -5 "$3.configure.out"; stop "configure $1 ($3)"; }
    nice -n 10 cmake --build "$3" -j"$JOBS" > "$3.build.out" 2>&1 || { grep -a 'error' "$3.build.out" | head -8; stop "build $1 ($3)"; }
    say "built $1 in $(( $(date +%s) - t0 )) s ($(grep -ac 'warning:' "$3.build.out") warnings): $3"
}
AMD=${LA_AMDGPU:-ON} # LA_AMDGPU=OFF, LA_TESTS=0: for a stand-in run off the box only (no libdrm, no test framework there)
build "the normal archive" OFF "$A/normal" OFF "$AMD"
build "the lean archive" ON "$A/lean" OFF "$AMD"
say "archives: normal $(m8 "$A/normal/libbc5_backend.a"), lean $(m8 "$A/lean/libbc5_backend.a")"
# ---- 3. object by object ----
bash "$HERE/backend-kinds-check.sh" "$A/normal" "$A/lean" > "$A/kinds.out" 2>&1 || stop "backend-kinds-check.sh could not compare: $(tail -2 "$A/kinds.out" | tr '\n' ' ')"
KL=$(tail -1 "$A/kinds.out")
say "normal against lean: $KL"
case $KL in "1 of "*" objects differ: backend_kind.cpp.o") PROOF=yes ;; *) PROOF=no ;; esac
[ "$STEP" = a ] || PROOF="not asked in step (b): the guard reaches units"
# ---- 4. the normal archive against the shared one ----
T1=$(mktemp -d) && T2=$(mktemp -d) || stop mktemp
trap 'rm -rf "$T1" "$T2"' EXIT
( cd "$T1" && ar x "$SA" ) && ( cd "$T2" && ar x "$A/normal/libbc5_backend.a" ) || stop "ar x"
same=0; diffn=0; names=""; only=""
for o in "$T2"/*.o; do
    b=$(basename "$o")
    if [ ! -f "$T1/$b" ]; then only="$only $b"; elif cmp -s "$o" "$T1/$b"; then same=$((same + 1)); else diffn=$((diffn + 1)); names="$names $b"; fi
done
say "normal against the shared archive $(m8 "$SA"): $same members equal, $diffn differ:${names:- none}; only in the new one:${only:- none}"
NORMAL_SAME=no; [ "$diffn" = 0 ] && [ "$only" = " backend_kind.cpp.o" ] && NORMAL_SAME=yes
WORDS=""
if [ "$STEP" = b ]; then
    WORDS=yes
    for w in BC5_REG_CATCH BC5_DIRECT_DRAW_ARGS_JOURNAL BC5_REIMPL_FW_DATA BC5_REIMPL_FW_COMPARE; do
        nn=$(strings -a "$A/normal/libbc5_backend.a" | grep -cx "$w"); nl=$(strings -a "$A/lean/libbc5_backend.a" | grep -cx "$w")
        say "word $w: normal archive $nn, lean archive $nl"
        [ "$nn" -ge 1 ] && [ "$nl" = 0 ] || WORDS=no
    done
fi
# ---- 5. the link guard ----
GUARD=yes
for h in normal lean; do
    d=""; [ $h = lean ] && d="-DBC5_LEAN=1"
    clang++ -std=c++20 -O2 $d -I"$A/src/backend/include" -c "$HERE/host-kind.cpp" -o "$A/link/host-$h.o" || stop "compile the stand-in host ($h)"
    for a in normal lean; do
        if clang++ "$A/link/host-$h.o" "$A/$a/libbc5_backend.a" -o "$A/link/t-$h-$a" > "$A/link/t-$h-$a.out" 2>&1; then
            r=$("$A/link/t-$h-$a" 2>&1); rc=$?
            say "host $h + archive $a: links; prints \"$r\", exit $rc"
            [ "$h" = "$a" ] && [ "$r" = "$a" ] && [ "$rc" = 0 ] || GUARD=no
        else
            sym=$(grep -ao 'bc5_backend_kind_[a-z]*' "$A/link/t-$h-$a.out" | head -1)
            say "host $h + archive $a: link fails (${sym:-no symbol named})"
            [ "$h" != "$a" ] && [ "$sym" = "bc5_backend_kind_$h" ] || GUARD=no
        fi
    done
done
# ---- 6. the unit tests in both kinds ----
TESTS=""
for k in normal lean; do
    [ "${LA_TESTS:-1}" = 1 ] || { TESTS=" not run (LA_TESTS=0)"; break; }
    f=OFF; [ $k = lean ] && f=ON
    build "the $k tests" $f "$A/tests-$k" ON OFF
    if "$A/tests-$k/bc5_backend_tests" > "$A/tests-$k.out" 2>&1; then TESTS="$TESTS $k PASSED ($(tail -1 "$A/tests-$k.out" | cut -c1-80));"
    else TESTS="$TESTS $k FAILED ($(tail -2 "$A/tests-$k.out" | tr '\n' ' ' | cut -c1-160));"; fi
done
say "backend unit tests:$TESTS"
say "verdict: byte-identical objects except the kind unit: $PROOF; the link guard in all four pairs: $GUARD; the normal archive equal to the shared one except the kind unit: $NORMAL_SAME${WORDS:+; the four words in normal and not in lean: $WORDS}"
say "end; the result is $OUT"
