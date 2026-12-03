#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# BC5 exp 0443 section 33.58 (tag dpy443), the direct-display test build, as one box-side unit (the form of exp 0448's
# chain0448a.sh): prep0443d.sh -> the build into ~/bc5-work/exp0443/d/priv443d (exp 0439's box439b3.sh unchanged, its
# build0438.py with one line added; the shared state pinned by BASE_PINS and checked unchanged after) -> the switch words
# and the binaries' sizes, shared against private -> the smokes on stock, second title, through exp 0439's runner
# zs114.sh: the switch ON (lean, then normal; two shots through the compositor during the lean run, for the top session
# to look at) and OFF (lean, then normal) -> last, the unit tests with a verdict line of their own.
# Nothing shared is written; everything is under ~/bc5-work/exp0443 (the shots under ~/bc5-data/priv/shots-443/, private).
#   BASE_PINS="<the shared state now, as the shared() line of box439b3.sh prints it>" [E443D_REUSE=1] bash chain0443d.sh
# E443D_REUSE=1: no rebuild when the private directory already holds a build of exactly the files prep makes now.
# Each step's output in raw-dd/dd-<step>.out; a failing prep, build or smoke ends the chain; a GPU kernel line ends it (R55).
# A smoke passes when every run of it ends with exit 0, no fault record is added and no GPU kernel line appears; the
# ON smoke also needs the presenter's set-up line, its frame log and both shots.
# Run: systemd-run --user --unit=x443dd --collect -p RuntimeMaxSec=14400 --working-directory=$HOME/bc5-work/exp0443 \
#        --setenv=BASE_PINS="..." bash $HOME/bc5-work/exp0443/kit443d/chain0443d.sh
# Note for editing: no apostrophe inside a ${...} word (bash reads it as the start of a quoted string).
set -u
export LC_ALL=C LANGUAGE=C
X=$HOME/bc5-work/exp0443; K=$X/kit443d; D=$X/dd; E=$X/d/priv443d; R=$X/raw-dd; K39=$HOME/bc5-work/exp0439/k439
L=$HOME/bc5-work/BOX-LOCK; W=$HOME/bc5-work; BT=$W/d19/export/backend; FAULTS=$HOME/bc5-data/captures/faults; TC=$HOME/bc5-toolchain
SHOTS=$HOME/bc5-data/priv/shots-443
RUNDIR=${DD_RUNDIR:-/run/user/$(id -u)} # DD_RUNDIR, DD_SHOT_AT: a laptop stand-in run only
SHOT_AT=${DD_SHOT_AT:-280 300}
REUSE=${E443D_REUSE:-0}
[ "$REUSE" = 1 ] || : "${BASE_PINS:?the shared state now (the shared() line of box439b3.sh)}"
say() { echo "chain0443d: $(date '+%F %T') $*"; }
stop() { say "STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
nf() { ls -1 "$FAULTS" 2> /dev/null | wc -l; }
mkdir -p "$R" "$SHOTS" || exit 1
cd "$X" || exit 1
exec 9> "$X/unit-dd.lock" || exit 1
flock -n 9 || stop "another copy holds $X/unit-dd.lock"
trap 'grep -q "zs114" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
# ---- refusals ----
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 ] && stop "the pinned module is loaded: this unit is for stock"
[ -e /sys/module/amdgpu/parameters/bc5_vm_nohole ] && stop "a patched module is loaded (bc5_vm_nohole): this unit is for stock"
[ "$(gk)" = 0 ] || stop "GPU kernel lines on this boot already (R55)"
[ -s "$L" ] && stop "the box lock is held: $(head -c 160 "$L")"
busy_units=$(systemctl --user list-units --state=active --no-legend "x439*" "x448*" 2> /dev/null | awk '{print $1}' | tr '\n' ' ') # by pattern (x448ln, 11-28)
[ -z "$busy_units" ] || stop "units still running: $busy_units"
FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
[ "${FREE:-0}" -ge 80 ] || stop "$FREE GB free, under 80"
command -v spectacle > /dev/null || stop "no spectacle (the shots)"
WL=$(ls -1 "$RUNDIR/" 2> /dev/null | grep -m1 -E '^wayland-[0-9]+$'); [ -n "$WL" ] || stop "no Wayland socket"
say "start: boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8), stock, reuse $REUSE, $FREE GB free, socket $WL"
# ---- 1. the inputs ----
bash "$K/prep0443d.sh" > "$R/dd-prep.out" 2>&1 || { tail -8 "$R/dd-prep.out"; stop "prep"; }
grep -a ' -> \|dpyobj443: ' "$R/dd-prep.out" | cut -c1-300
NEW_PINS=$(sed -n 's/^NEW_PINS="\(.*\)"$/\1/p' "$R/dd-prep.out"); BE_PINS=$(sed -n 's/^BE_PINS="\(.*\)"$/\1/p' "$R/dd-prep.out")
EXTRA_LINK=$(sed -n 's/^EXTRA_LINK="\(.*\)"$/\1/p' "$R/dd-prep.out")
[ -n "$NEW_PINS" ] && [ -n "$BE_PINS" ] && [ -n "$EXTRA_LINK" ] || stop "prep printed no pins or no EXTRA_LINK"
PL=$E/lean/kyty_emulator; PN=$E/normal/kyty_emulator
# ---- 2. the build (CPU only), or an existing build of the same files ----
same_build() {
    [ -x "$PL" ] && [ -x "$PN" ] || return 1
    [ "$(m8 "$E/src/kyty/src/libs/bc5LleAgc.cpp")" = "$(m8 "$D/new/bc5LleAgc.cpp")" ] || return 1
    [ "$(m8 "$E/src/kyty/src/graphics/presentation/videoOut.cpp")" = "$(m8 "$D/new/videoOut.cpp")" ] || return 1
    [ "$(m8 "$E/src/backend/src/direct.cpp")" = "$(m8 "$D/be/src/direct.cpp")" ] || return 1
    [ -f "$E/dpyobj.md5" ] && cmp -s "$E/dpyobj.md5" "$D/dpyobj/objects.md5" || return 1
}
if [ "$REUSE" = 1 ] && same_build; then
    say "build: reused (lean $(m8 "$PL"), normal $(m8 "$PN"))"
else
    [ "$REUSE" = 1 ] && say "build: nothing to reuse in $E: building"
    : "${BASE_PINS:?the shared state now (the shared() line of box439b3.sh)}"
    ( cd "$D" && BASE_PINS="$BASE_PINS" NEW_PINS="$NEW_PINS" BE_PINS="$BE_PINS" EXTRA_GAINED="BC5_DIRECT_DISPLAY" BC5_EXTRA_LINK="$EXTRA_LINK" B2_HOST=1 \
        UNITS_BE="src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp" E_DIR="$E" bash "$D/box0443d.sh" ) > "$R/dd-build.out" 2>&1 \
        || { grep -a 'STOP\|error:\|undefined' "$R/dd-build.out" | head -12; stop "build: $R/dd-build.out"; }
    grep -a 'words \|^private\|shared after\|^reference\|build rc' "$R/dd-build.out" | cut -c1-400
    grep -aq 'shared after: .*unchanged' "$R/dd-build.out" || stop "the shared state changed during the build"
    [ -x "$PL" ] && [ -x "$PN" ] || stop "no private binaries in $E"
    cp "$D/dpyobj/objects.md5" "$E/dpyobj.md5"
fi
# ---- 3. sizes and words: shared against private ----
words() { grep -x '\(KYTY_\)\?BC5_[A-Z0-9_]*' "$1" | sort -u; }
{ echo "# exp 0443 dpy443: build | file bytes | text bytes | switch words (debug-stripped) | md5"
  for v in lean normal; do
      s=$W/kytyplus-build$([ $v = lean ] && echo -lean)/src/kyty_emulator; p=$E/$v/kyty_emulator
      for pair in "shared:$s" "private:$p"; do
          b=${pair#*:}; t=$X/d/.stripped.tmp
          objcopy --strip-debug "$b" "$t" && n=$(strings "$t" | words /dev/stdin | wc -l); rm -f "$t"
          echo "${pair%%:*} $v | $(stat -c %s "$b") | $(size "$b" 2> /dev/null | awk 'NR==2 {print $1}') | $n | $(m8 "$b")"
      done
  done; } | tee "$R/dd-sizes.txt"
# ---- 4. the smokes, second title, on stock ----
LASTMIN=""
own_minute() { while [ "$(date +%H%M)" = "$LASTMIN" ]; do sleep 2; done; LASTMIN=$(date +%H%M); }
judge() { # <label> <output> <faults before> <gpu lines before>
    local why=""
    [ "$(gk)" = "$4" ] || why="$why a GPU kernel line;"
    [ "$(nf)" = "$3" ] || why="$why a fault record $(ls -1t "$FAULTS" | head -1);"
    grep -aq "^== " "$2" || why="$why no run line;"
    grep -a "^== " "$2" | grep -qv "exit 0" && why="$why a run that did not end with exit 0 ($(grep -a "^== " "$2" | grep -v "exit 0" | head -1 | cut -c1-80));"
    if [ -z "$why" ]; then echo "smoke $1: clean"; else echo "smoke $1: NOT clean:$why"; return 1; fi
}
# the two shots: spectacle, the whole screen through the compositor, at 280 and 300 s (SHOT_AT) into the lean ON run (the route
# reaches play at about 160-260 s: the save-slot list's keys at 70 s and a 50 s list wait, exp 0448's smoke settings)
shots() { # <dir>: waits for the emulator, then two shots
    local t0 n=0
    for _ in $(seq 1 240); do pgrep "^kyty_emulator" > /dev/null && break; sleep 0.5; done
    t0=$(date +%s)
    for at in $SHOT_AT; do
        while [ $(( $(date +%s) - t0 )) -lt "$at" ]; do pgrep "^kyty_emulator" > /dev/null || return 0; sleep 1; done
        XDG_RUNTIME_DIR=$RUNDIR WAYLAND_DISPLAY=$WL spectacle -b -n -f -o "$1/t$at.png" > /dev/null 2>&1 && n=$((n + 1))
    done
    echo "$n" > "$1/count"
}
: > "$R/dd-smoke.txt"
echo "# private lean $(m8 "$PL"), normal $(m8 "$PN"); boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8); stock" >> "$R/dd-smoke.txt"
ZS="ZS_SL_SRC=$PL ZS_SN_SRC=$PN ZS_PL_SRC=$PL ZS_PN_SRC=$PN ZS_ON_WORDS= ZS_SECS=360 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260"
for arm in on off; do
    own_minute; f0=$(nf); g0=$(gk)
    SD=$SHOTS/dd-$(date +%m%d-%H%M%S); mkdir -p "$SD"
    if [ "$arm" = on ]; then
        shots "$SD" &
        SP=$!
        # shellcheck disable=SC2086
        env $ZS ZS_EXTRA="BC5_DIRECT_DISPLAY=../mh/bc5-display.csv" bash "$K39/zs114.sh" dd443 SW NW > "$R/dd-smoke-$arm.out" 2>&1
        wait "$SP" 2> /dev/null
    else
        # shellcheck disable=SC2086
        env $ZS ZS_EXTRA= bash "$K39/zs114.sh" dd443 SW NW > "$R/dd-smoke-$arm.out" 2>&1
    fi
    line=$(judge "$arm" "$R/dd-smoke-$arm.out" "$f0" "$g0"); rc=$?
    # the runs' own lines: the presenter's set-up and counts (ON), fps from the frame log the runner reads
    runs=$(grep -a "^   .*: cwd " "$R/dd-smoke-$arm.out" | sed 's/^ *\([^:]*\):.*/\1/' | tr '\n' ' ')
    extra=""
    if [ "$arm" = on ]; then
        for d in $(ls -1td "$HOME/bc5-work/exp0439/zs114/runs/"zs-*[SN]W* 2> /dev/null | head -2); do
            lg=$d/play-pkg-lean.log; [ -f "$lg" ] || lg=$d/play-pkg.log
            set_up=$(grep -ac "tag dpy443): direct display set up" "$lg" 2> /dev/null)
            shown=$(grep -a "tag dpy443): [0-9]* shown" "$lg" 2> /dev/null | tail -1 | sed 's/.*dpy443): //' | cut -c1-90)
            csv=$([ -s "$d/mh/bc5-display.csv" ] && echo "frame log $(($(wc -l < "$d/mh/bc5-display.csv") - 3)) rows" || echo "NO frame log")
            extra="$extra [$(basename "$d"): set up $set_up; ${shown:-no count line}; $csv]"
            [ "$set_up" = 1 ] && [ -s "$d/mh/bc5-display.csv" ] || { line="smoke $arm: NOT clean: the presenter did not run in $(basename "$d")"; rc=1; }
        done
        nshots=$(cat "$SD/count" 2> /dev/null || echo 0)
        extra="$extra shots $nshots in $SD"
        [ "$nshots" = 2 ] || { line="smoke $arm: NOT clean: $nshots of 2 shots"; rc=1; }
    fi
    echo "$line; runs $runs;$extra" | tee -a "$R/dd-smoke.txt"
    grep -a "flips/s\|frames per 10 s" "$R/dd-smoke-$arm.out" | cut -c1-200 >> "$R/dd-smoke.txt"
    [ "$rc" = 0 ] || stop "smoke $arm: $R/dd-smoke-$arm.out"
    [ "$(gk)" = 0 ] || stop "a GPU kernel line after smoke $arm (R55)"
done
say "smokes: $(grep -c ': clean' "$R/dd-smoke.txt") of 2 clean; GPU lines $(gk)"
# ---- 5. last: the unit tests: the export's own and the presenter's, in a private copy of the export ----
T=$X/d/betest; TESTS="not run"
if [ ! -r "$TC/env.sh" ]; then
    TESTS="NOT RUN: no $TC/env.sh (the host toolchain)"
elif ! rm -rf "$T" || ! cp -a "$BT" "$T" || ! cp "$D/be/src/direct.cpp" "$T/src/direct.cpp" || ! cp "$D/be/include/bc5/direct.hpp" "$T/include/bc5/direct.hpp" \
     || ! mkdir -p "$T/include/bc5/display" "$T/src/display" || ! cp "$K"/display/include/bc5/display/*.hpp "$T/include/bc5/display/" \
     || ! cp "$K"/display/src/display/pacing.cpp "$K"/display/src/display/frame_log.cpp "$K"/display/src/display/dpy0443.cpp "$T/src/display/" \
     || ! cp "$K"/display/tests/display_*_test.cpp "$T/tests/"; then
    TESTS="NOT RUN: the copy of the backend export failed"
else
    rm -rf "$T/build"
    cat >> "$T/CMakeLists.txt" << 'CMEOF'
# exp 0443 (tag dpy443): the direct-display test build's own tests, in this private copy only (chain0443d.sh)
if(BC5_BUILD_TESTS)
    add_library(bc5_dpy443 STATIC src/display/pacing.cpp src/display/frame_log.cpp src/display/dpy0443.cpp)
    target_include_directories(bc5_dpy443 PUBLIC include)
    target_link_libraries(bc5_dpy443 PRIVATE bc5_warnings)
    add_executable(bc5_dpy443_tests tests/display_pacing_test.cpp tests/display_frame_log_test.cpp tests/display_dpy0443_test.cpp)
    target_link_libraries(bc5_dpy443_tests PRIVATE bc5_dpy443 bc5_warnings Catch2::Catch2WithMain)
endif()
CMEOF
    ( set +u; . "$TC/env.sh"
      command -v cmake > /dev/null || exit 4
      cmake -S "$T" -B "$T/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBC5_BUILD_TESTS=ON > "$T/configure.out" 2>&1 || exit 2
      nice -n 19 cmake --build "$T/build" --target bc5_backend_tests bc5_dpy443_tests > "$T/build.out" 2>&1 || exit 3
      "$T/build/bc5_backend_tests" > "$T/tests.out" 2>&1 || exit 5
      "$T/build/bc5_dpy443_tests" > "$T/tests-dpy.out" 2>&1 || exit 6 ) > "$R/dd-betest.out" 2>&1
    rc=$?
    case $rc in
        0) TESTS="PASSED: export $(tail -1 "$T/tests.out" | cut -c1-90); dpy443 $(tail -1 "$T/tests-dpy.out" | cut -c1-90)" ;;
        2) TESTS="NOT RUN: configure failed ($(tail -1 "$T/configure.out" | cut -c1-120))" ;;
        3) TESTS="NOT RUN: the test build failed ($(grep -a 'error' "$T/build.out" | head -1 | cut -c1-160))" ;;
        4) TESTS="NOT RUN: no cmake after sourcing $TC/env.sh" ;;
        5) TESTS="FAILED: the export's tests: $(tail -2 "$T/tests.out" 2> /dev/null | tr '\n' ' ' | cut -c1-200)" ;;
        6) TESTS="FAILED: the dpy443 tests: $(tail -2 "$T/tests-dpy.out" 2> /dev/null | tr '\n' ' ' | cut -c1-200)" ;;
        *) TESTS="FAILED (exit $rc)" ;;
    esac
fi
echo "backend unit tests: $TESTS" | tee "$R/dd-betest-verdict.txt"
say "end"
cat "$R/dd-smoke.txt"; cat "$R/dd-sizes.txt"
grep -a 'words ' "$R/dd-build.out" 2> /dev/null | cut -c1-400
case $TESTS in PASSED*) exit 0 ;; *) exit 2 ;; esac
