#!/usr/bin/env bash
# BC5 exp 0442 bake 2: the tests of the candidate that need the box's toolchain. CPU only, no GPU submission (the Catch2
# suite and the det tests never submit, CLAUDE.md rule 5), nice 19 + ionice idle, NO lock line, nothing shared written.
# Refuses while BOX-LOCK holds a line or an emulator runs.
#   1. the real Catch2 suite: the commit's whole backend/ (backend.tar) configured in the ubuntu distrobox as the shared
#      archive is (clang, Release, BC5_WITH_AMDGPU=ON) with BC5_BUILD_TESTS=ON and FetchContent disconnected (a system
#      Catch2 3 is needed; without one the step stops and says so); bc5_backend_tests run whole
#   2. exp 0439's det tests (k439/) against the candidate's headers (the tree's from build2.sh's cand sources, the
#      backend's from backend.tar): each must PASS (rc 0), each planted bug must FAIL (rc not 0)
# usage (on the box, in ~/bc5-work/exp0442/bake2kit, after ARM=cand bash build2.sh): bash test2.sh
# Output: ~/bc5-work/exp0442/b2/test/{raw,...}; the summary at the end and in raw/summary.txt
set -u
export LC_ALL=C LANGUAGE=C
W=$HOME/bc5-work; HERE=$(cd "$(dirname "$0")" && pwd); E=$W/exp0442/b2/test; R=$E/raw
CT=$W/exp0442/b2/cand/src/kyty/src; V=$HOME/src/KytyPlus/3rdparty/vgmstream-atrac9/src/coding/libs
. "$HERE/pins2.inc" || { echo "test2: no pins2.inc"; exit 2; }
stop() { echo "test2 STOP: $*"; exit 1; }
free_box() {
    [ -s "$W/BOX-LOCK" ] && stop "BOX-LOCK holds a line: $(cat "$W/BOX-LOCK")"
    pgrep '^kyty_emulator' > /dev/null && stop "an emulator runs"
    return 0
}
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
free_box
(cd "$HERE" && md5sum -c --quiet MANIFEST.md5) || stop "the kit does not match its MANIFEST.md5"
for e in $TREE_ADD; do IFS=: read -r p n <<< "$e"; [ "$(m8 "$W/exp0442/b2/cand/src/kyty/$p")" = "$n" ] || stop "build2.sh's cand sources lack $p (run ARM=cand bash build2.sh first)"; done
rm -rf "$E"; mkdir -p "$R" "$E/src" || stop "mkdir $E"
tar xf "$HERE/backend.tar" -C "$E/src" || stop "backend.tar"
B=$E/src/backend
for e in $BE_FILES; do IFS=: read -r p o n <<< "$e"; [ "$(m8 "$B/$p")" = "$n" ] || stop "backend.tar's $p is not $n"; done
SUM=$R/summary.txt; : > "$SUM"
say() { echo "$*" | tee -a "$SUM"; }
# 1
free_box
# The distrobox has no system Catch2: the backend's FetchContent pin (v3.7.1) is taken offline from a source already on
# the box, copied into this run's own dir and checked by its version line (CATCH2_SRC overrides the default).
CS=${CATCH2_SRC:-$W/reimpl/tests-clang/_deps/catch2-src}
grep -q 'VERSION 3.7.1 ' "$CS/CMakeLists.txt" 2> /dev/null || stop "no Catch2 v3.7.1 source at $CS"
cp -a "$CS" "$E/catch2-src" || stop "copy of $CS"
distrobox enter ubuntu -- nice -n 19 ionice -c 3 cmake -S "$B" -B "$E/build" -G Ninja -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ \
    -DCMAKE_BUILD_TYPE=Release -DBC5_WITH_AMDGPU=ON -DBC5_BUILD_TESTS=ON -DFETCHCONTENT_FULLY_DISCONNECTED=ON \
    -DFETCHCONTENT_SOURCE_DIR_CATCH2="$E/catch2-src" > "$R/catch2-configure.out" 2>&1 < /dev/null \
    || { tail -20 "$R/catch2-configure.out"; stop "configure failed: $R/catch2-configure.out"; }
grep -q 'Catch2' "$E/build/CMakeCache.txt" || stop "no Catch2 in the cache"
distrobox enter ubuntu -- sh -c "cd '$E/build' && nice -n 19 ionice -c 3 ninja bc5_backend_tests" > "$R/catch2-build.out" 2>&1 < /dev/null \
    || { grep -m12 'error:' "$R/catch2-build.out"; stop "the test build failed: $R/catch2-build.out"; }
distrobox enter ubuntu -- sh -c "cd '$E/build' && nice -n 19 ./bc5_backend_tests" > "$R/catch2-run.out" 2>&1 < /dev/null
rc=$?
say "catch2: rc $rc; $(grep -E '^(All tests passed|test cases:)' "$R/catch2-run.out" | tail -2 | tr '\n' ' ')"
distrobox enter ubuntu -- sh -c "cd '$E/build' && ./bc5_backend_tests '*slot_grow*'" > "$R/catch2-slot_grow.out" 2>&1 < /dev/null
say "catch2 slot_grow: rc $? $(grep -E '^(All tests passed|test cases:)' "$R/catch2-slot_grow.out" | tail -1)"
CATCH_RC=$rc
# 2
free_box
T=$E/k439; mkdir -p "$T/bc5" || stop "mkdir $T"
cp "$HERE/k439/"*.cpp "$T/" && cp "$HERE/k439/fa0439.hpp" "$T/bc5/" && cp "$CT/bc5/fp0439.hpp" "$T/" || stop "copy the det tests"
INC="-I$T -I$CT -I$B/include"
FAILS=0
# <name> <test source> <defines of the PASS build> | <plants: -D names, or env:<VAR>=<value>>
det() {
    local n=$1 src=$2 extra=$3; shift 3
    distrobox enter ubuntu -- sh -c "cd '$T' && g++ -std=c++20 -O1 -Wall -Wextra $INC $extra $src -o $n" > "$R/det-$n-build.out" 2>&1 < /dev/null \
        || { say "det $n: BUILD FAILED ($(grep -m1 'error:' "$R/det-$n-build.out" | cut -c1-160))"; FAILS=$((FAILS + 1)); return; }
    distrobox enter ubuntu -- sh -c "cd '$T' && ./$n" > "$R/det-$n.out" 2>&1 < /dev/null
    local rc=$?
    [ $rc = 0 ] && say "det $n: PASS ($(tail -1 "$R/det-$n.out" | cut -c1-100))" || { say "det $n: FAIL rc $rc ($(tail -1 "$R/det-$n.out" | cut -c1-100))"; FAILS=$((FAILS + 1)); }
    local p
    for p in "$@"; do
        local out=$R/det-$n-plant-${p##*[:=]}.out
        case "$p" in
            env:*) distrobox enter ubuntu -- sh -c "cd '$T' && env ${p#env:} ./$n" > "$out" 2>&1 < /dev/null ;;
            *) distrobox enter ubuntu -- sh -c "cd '$T' && g++ -std=c++20 -O1 $INC $extra -D$p $src -o $n-p && ./$n-p" > "$out" 2>&1 < /dev/null ;;
        esac
        local prc=$?
        [ $prc != 0 ] && say "  plant $p: FAILS as it must (rc $prc)" || { say "  plant $p: PASSED: the test cannot see this bug"; FAILS=$((FAILS + 1)); }
    done
}
det dsp test_dsp0439.cpp "" BC5_DS439_PLANT_NOWB BC5_DS439_PLANT_NOLABEL BC5_DS439_PLANT_NOEND
det pc test_pc0439.cpp "" BC5_PC439_PLANT_TOP
det cw test_cw0439.cpp "" BC5_CW439_PLANT_FIRST
det b2w test_b2w0439.cpp "" BC5_B2W_PLANT_FW BC5_B2W_PLANT_LW
det fp test_fp0439.cpp "" env:BC5_FP439_PLANT=NOTABLE env:BC5_FP439_PLANT=NOCARRY env:BC5_FP439_PLANT=TOPONLY
det fa test_fa0439.cpp "" BC5_FA439_PLANT_SKIP BC5_FA439_PLANT_BREV
# dm: against the shared tree's vendored vgmstream ATRAC9 sources (its own recipe, k439/test_dm0439.sh)
distrobox enter ubuntu -- sh -c "cd '$T' && gcc -std=c11 -O1 -c '$V/atrac9_dec.c' '$V/atrac9_internal.c' -I'$V'" > "$R/det-dm-c.out" 2>&1 < /dev/null \
    && det dm test_dm0439.cpp "-I$V atrac9_dec.o atrac9_internal.o -lm" BC5_DM439_PLANT \
    || { say "det dm: the vgmstream C sources did not compile"; FAILS=$((FAILS + 1)); }
say "summary: catch2 rc $CATCH_RC; det failures $FAILS"
[ "$CATCH_RC" = 0 ] && [ "$FAILS" = 0 ]
