#!/usr/bin/env bash
# BC5 kits mca1 + mca2: the stand-in dry run of mcachain.sh on the laptop. No box, no emulator, no GPU: a fake home
# directory with the real kits, the real unit and backend sources, stand-ins for the build script, the two runners and
# the box's commands (journalctl, systemctl, pgrep, flock, df, cmake). What it proves: the chain's own logic up to each
# emulator start (refusals, the copies, both kits' patchers on the tree in the chain's own layout, the pins handed to
# the build script, the step loop, the reading of the compare lines, the freeze guard on both kinds of log, the
# tables, the pins file of the final form) and that it STOPS on a difference, a changed buffer and a freeze.
# What it cannot prove: the build, any run, the real tools' output formats beyond the lines copied from their sources.
# Usage: bash dry_mcachain.sh <unit dir (bc5LleAgc.cpp with ../bc5 beside it)> <backend dir> <repo dir (for box439b3.sh's
#        fix check)> <new work dir>      env: REAL_PY (the Python to run), CXX (for the kits' own dry runs),
#        DRY_FULL=1 also lets the chain run the kits' dry runs and the fake test build (several minutes)
set -euo pipefail
[ $# -eq 4 ] || { echo "usage: dry_mcachain.sh <unit dir> <backend dir> <repo dir> <work dir>" >&2; exit 2; }
U=$1; B=$2; REPO=$3; W=$4
HERE=$(cd "$(dirname "$0")" && pwd); KIT=$(cd "$HERE/.." && pwd); NOTES=$(cd "$KIT/.." && pwd)
REAL_PY=${REAL_PY:-python3}
[ ! -e "$W" ] || { echo "dry_mcachain: $W exists" >&2; exit 2; }
mkdir -p "$W/home" "$W/bin"
H=$W/home
# ---- the fake box ----
mkdir -p "$H/bc5-work/mca" "$H/bc5-work/exp0439/d2" "$H/bc5-work/exp0439/k439" "$H/src/KytyPlus/src/libs/ajm" "$H/src/KytyPlus/src/bc5" \
         "$H/src/KytyPlus/src/graphics/presentation/window" "$H/src/KytyPlus/src/kernel" "$H/src/KytyPlus/src/loader" "$H/src/KytyPlus/src/common" \
         "$H/bc5-work/d19/export" "$H/bc5-data/captures/faults" "$H/bc5-toolchain" "$H/t3game"
: > "$H/bc5-work/BOX-LOCK"
echo "$H/t3game" > "$H/bc5-work/exp0439/t3-game-dir.txt"
cp "$U/bc5LleAgc.cpp" "$H/src/KytyPlus/src/libs/"; cp "$U"/../bc5/*.hpp "$H/src/KytyPlus/src/bc5/"
for f in src/libs/ajm.cpp src/libs/ajm/atrac9_decoder.h src/graphics/presentation/videoOut.cpp src/graphics/presentation/window/window.cpp src/main.cpp src/kernel/pthread.cpp \
         src/libs/libAmpr.cpp src/kernel/memory.cpp src/loader/runtimeLinker.cpp src/common/hostException.cpp src/libs/audio.cpp src/libs/libNpCppWebApi.cpp \
         src/graphics/presentation/settingsOverlay.cpp; do echo "// stand-in for $f" > "$H/src/KytyPlus/$f"; done
# the three units bake 0448f changed exist on both trees (the box's 0448d tree has them: 12-02 the chain stopped on it)
for f in src/libs/libVideoDec2.cpp src/libs/videoDec2Decoder.cpp src/libs/controller.cpp; do echo "// stand-in for $f" > "$H/src/KytyPlus/$f"; done
if [ -f "$U/../bc5/f4p0439.hpp" ]; then # bake 0448f's tree (the headers came with the unit)
    for f in cs0439.hpp dk0439.hpp sr0439c.hpp; do [ -f "$B/include/bc5/$f" ] || { echo "dry_mcachain: bake 0448f's tree but the backend has no $f" >&2; exit 2; }; done
fi
for h in dc0439.hpp cw0439.hpp fp0439.hpp dm0439.hpp switch_defaults.hpp; do [ -f "$H/src/KytyPlus/src/bc5/$h" ] || echo "// stand-in" > "$H/src/KytyPlus/src/bc5/$h"; done
cp -r "$B" "$H/bc5-work/d19/export/backend"; rm -rf "$H/bc5-work/d19/export/backend/build"
[ -f "$H/bc5-work/d19/export/backend/include/bc5/post_rule.hpp" ] || { echo "dry_mcachain: the backend has no post_rule.hpp" >&2; exit 2; }
cp "$KIT/mcachain.sh" "$KIT/fixbox448c.py" "$H/bc5-work/mca/"
mkdir -p "$H/bc5-work/mca/mca1"; cp -r "$NOTES"/mca1/kit/* "$H/bc5-work/mca/mca1/"
cp -r "$NOTES/mca2" "$H/bc5-work/mca/mca2"
cp "$HERE/fake-box439b3.sh" "$H/bc5-work/exp0439/d2/box439b3.sh"; echo "# stand-in" > "$H/bc5-work/exp0439/d2/build0438.py"
mkdir -p "$H/bc5-work/exp0448/tf448c" # the runners where the top session keeps them (exp0448/tf448c)
cp "$HERE/fake-runner.sh" "$H/bc5-work/exp0448/tf448c/za114t.sh"; cp "$HERE/fake-runner.sh" "$H/bc5-work/exp0448/tf448c/zs114t.sh"
printf '%s\n' "# the one settings file (stand-in)" "BC5_DIRECT=1" > "$H/bc5-work/bc5-run.env"; echo "stand-in image" > "$H/t1.ffpfsc"
# the real build script must still take fixbox448c.py's two lines (the chain checks "exactly two lines" on the box's copy)
cp "$REPO/experiments/0439-third-title/k439/box439b3.sh" "$W/real-box439b3.sh"
"$REAL_PY" -I "$KIT/fixbox448c.py" "$(if command -v cygpath > /dev/null; then cygpath -w "$W/real-box439b3.sh"; else echo "$W/real-box439b3.sh"; fi)" | tr -d '\r'
[ "$(diff "$REPO/experiments/0439-third-title/k439/box439b3.sh" "$W/real-box439b3.sh" | grep -c '^>')" = 2 ] || { echo "dry_mcachain: the real box439b3.sh does not take the two-line fix" >&2; exit 1; }
echo "dry_mcachain: the repo's box439b3.sh takes fixbox448c.py's two lines"
# ---- the box's commands ----
mk() { printf '%s\n' "#!/usr/bin/env bash" "$2" > "$W/bin/$1"; chmod +x "$W/bin/$1"; }
mk journalctl 'case " $* " in *" --list-boots "*) echo " 0 0123456789abcdef Mon 2026-12-01" ;; *) [ ! -f "'"$W"'/gpu-line" ] || cat "'"$W"'/gpu-line" ;; esac'
mk systemctl 'exit 0'
mk pgrep '[ "${FAKE_EMU:-0}" = 1 ] && [ "$1" = "^kyty_emulator" ] && { touch "$FAKE_W/pgrep-seen"; exit 0; }; exit 1'
mk pkill 'exit 0'
mk flock 'exit 0'
mk df 'echo Avail; echo " 200G"'
mk nice 'while [ $# -gt 0 ]; do case $1 in -n) shift 2 ;; -*) shift ;; *) break ;; esac; done; exec "$@"'
mk sleep 'exec /usr/bin/sleep 0.05'
mk python3 'exec "'"$REAL_PY"'" "$@"'
mk cmake 'case " $* " in *" --build "*) d=$3; printf "%s\n" "#!/usr/bin/env bash" "echo \"All tests passed (stand-in; words: \$(env | grep -c ^BC5_MCA_))\"" > "$d/bc5_backend_tests"; chmod +x "$d/bc5_backend_tests" ;; *) while [ $# -gt 0 ]; do [ "$1" = -B ] && mkdir -p "$2"; shift; done ;; esac'
# date: the chain names runs by the minute and waits for a new one; the stand-in gives each call of "+%H%M" a new minute
mk date 'if [ "${1:-}" = "+%H%M" ]; then n=$(cat "'"$W"'/minute" 2> /dev/null || echo 1000); n=$((n + 1)); echo "$n" > "'"$W"'/minute"; echo "$n"; else exec /usr/bin/date "$@"; fi'
printf '%s\n' "export CXX=\"${CXX:-g++}\"" > "$H/bc5-toolchain/env.sh"
[ "${DRY_FULL:-0}" = 1 ] || rm -f "$H/bc5-toolchain/env.sh" # without it the chain reports the tests as not run and goes on
run() { # <name> <expected: PASS | a text the STOP line must hold> <env ...>: one chain run
    local name=$1 want=$2 rc
    shift 2
    local b1="" mb=${DRY_MAX_BATCH:-}; [ "${DRY_ONLY_BATCH1:-0}" = 1 ] && mb=1
    [ -n "$mb" ] && case " $* " in *" MCA_BATCH="* | *" MCA_CUTS="*) ;; *) b1="MCA_BATCH=$mb" ;; esac
    ( cd "$H/bc5-work/mca" && env HOME="$H" PATH="$W/bin:$PATH" BASE_PINS="stand-in pins" FAKE_W="$W" ZA_IMAGE="$H/t1.ffpfsc" $b1 "$@" bash "$H/bc5-work/mca/mcachain.sh" ) > "$W/$name.out" 2>&1 && rc=0 || rc=$?
    if [ "$want" = PASS ]; then
        [ "$rc" = 0 ] && grep -q "mcachain: .* end; GPU lines" "$W/$name.out" || { tail -6 "$W/$name.out"; echo "dry_mcachain: FAIL: $name did not run to its end (rc $rc)" >&2; exit 1; }
    else
        [ "$rc" != 0 ] && grep "STOP:" "$W/$name.out" | grep -q -- "$want" || { tail -6 "$W/$name.out"; echo "dry_mcachain: FAIL: $name did not stop on \"$want\" (rc $rc)" >&2; exit 1; }
    fi
    if grep -n "mcachain.sh: line [0-9]*:" "$W/$name.out"; then echo "dry_mcachain: FAIL: $name: the chain printed a shell error (above)" >&2; exit 1; fi # a bash error is never a pass (12-02: line 130)
    echo "dry_mcachain: $name: $(if [ "$want" = PASS ]; then echo "ran to its end"; else echo "stopped as it must: $(grep 'STOP:' "$W/$name.out" | head -1 | cut -c30-200)"; fi)"
}
run test-all PASS
grep -q "memory floor 60 MiB" "$W/test-all.out" || { echo "dry_mcachain: FAIL: the start line does not name the 60 MiB floor" >&2; exit 1; }
grep "mcachain: .* \(prep:\|build (\|backend tests:\|lean t[123]:\|the kits' dry runs\)" "$W/test-all.out" | cut -c33-330
[ "$(grep -c "step t[123]-cmp: mca" "$W/test-all.out")" = 15 ] || { echo "dry_mcachain: FAIL: not 15 compare summary lines (5 parts x 3 titles)" >&2; exit 1; }
[ "$(grep -c "settings file checked in 1 run directory" "$W/test-all.out")" = 15 ] || { echo "dry_mcachain: FAIL: the settings file was not proven for each of the 15 steps" >&2; exit 1; }
grep -q "the capture's frame lines are read instead" "$W/test-all.out" || { echo "dry_mcachain: FAIL: the freeze guard never read a capture" >&2; exit 1; }
run stop-difference "mca2 p5 reports differences" MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_STEPS="t1-cmp" FAKE_BAD=diff
run stop-changed "p6: buffers changed" MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_STEPS="t2-cmp" FAKE_BAD=changed
run stop-line "a DIFFERENCE or CHANGED line" MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_STEPS="t3-cmp" FAKE_BAD=line
run stop-freeze-capture "FROZE at t=" MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_STEPS="t3-cmp" FAKE_BAD=freeze
run stop-freeze-counter "FROZE at t=" MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_STEPS="t2-cmp" FAKE_BAD=freeze
run stop-noframe "no frame line" MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_STEPS="t1-off1" FAKE_BAD=noframe
echo "amdgpu 0000:01:00.0: ring gfx timeout" > "$W/gpu-line"; run stop-gpu "GPU kernel lines on this boot" MCA_REUSE=1 MCA_SKIP_TESTS=1; rm -f "$W/gpu-line"
echo "exp0448 somebody" > "$H/bc5-work/BOX-LOCK"; run stop-lock "the box lock is held" MCA_REUSE=1 MCA_SKIP_TESTS=1; : > "$H/bc5-work/BOX-LOCK"
run stop-unit "the tree unit is" MCA_UNIT=00000000
# the memory floor: MemAvailable 50 MiB in a stand-in meminfo, an emulator "running": the watcher must end the run
printf "MemAvailable:      51200 kB\nShmem:  1 kB\n" > "$W/meminfo-low"
run stop-floor "THE MEMORY FLOOR ended a run" MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_STEPS="t1-off1" FAKE_EMU=1 MCA_MEMINFO="$W/meminfo-low"
printf "MemAvailable:      71680 kB\nShmem:  1 kB\n" > "$W/meminfo-70"
run floor-not-hit PASS MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_STEPS="t1-off1" FAKE_EMU=1 MCA_MEMINFO="$W/meminfo-70"
echo "dry_mcachain: 70 MiB available with an emulator running is above the 60 MiB floor: the step stays clean"
# the batches
run batch1 PASS MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_BATCH=1 MCA_STEPS="t1-cmp t1-on1"
grep -q "batch 1, cuts \[1 3 4 7\]" "$W/batch1.out" && ! grep "step [a-z0-9-]*: words \[" "$W/batch1.out" | grep -q "PROBE_WALK\|MAPS_INDEX\|ACB_ONCE\|PKT_INDEX" || { echo "dry_mcachain: FAIL: batch 1 sets a word of a later batch" >&2; exit 1; }
if [ "${DRY_ONLY_BATCH1:-0}" != 1 ] && [ "${DRY_MAX_BATCH:-3}" -ge 2 ]; then
run batch2 PASS MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_BATCH=2 MCA_STEPS="t2-on1"
grep "step [a-z0-9-]*: words \[" "$W/batch2.out" | grep -q "BC5_MCA_PKT_INDEX=1" && ! grep "step [a-z0-9-]*: words \[" "$W/batch2.out" | grep -q "PROBE_WALK\|MAPS_INDEX\|ACB_ONCE" || { echo "dry_mcachain: FAIL: batch 2's words" >&2; exit 1; }
echo "dry_mcachain: batch 1 sets only the words of 3, 4, 7; batch 2 adds p8 only (p6 dropped 12-02), not p2 or p5"
if ( cd "$H/bc5-work/mca" && env HOME="$H" PATH="$W/bin:$PATH" MCA_CUTS="1 3 p6" bash "$H/bc5-work/mca/mcachain.sh" ) > "$W/p6.out" 2>&1; then echo "dry_mcachain: FAIL: p6 was taken" >&2; exit 1; fi
grep -q "p6 is dropped" "$W/p6.out" && echo "dry_mcachain: p6 is refused before anything runs"
else echo "dry_mcachain: batch 1 sets only the words of 3, 4, 7 (batch 2 left out: DRY_ONLY_BATCH1=1)"; fi
if ( cd "$H/bc5-work/mca" && env HOME="$H" PATH="$W/bin:$PATH" MCA_BATCH=1 MCA_CUTS="1 3" bash "$H/bc5-work/mca/mcachain.sh" ) > "$W/both.out" 2>&1; then echo "dry_mcachain: FAIL: MCA_BATCH and MCA_CUTS together were taken" >&2; exit 1; fi
grep -q "not both" "$W/both.out" && echo "dry_mcachain: MCA_BATCH with MCA_CUTS is refused before anything runs"
run stop-noenv "does not name BC5_RUN_ENV" MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_STEPS="t1-off1" FAKE_BAD=noenv
run stop-names "read a settings file with a name list" MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_STEPS="t2-cmp" FAKE_BAD=names
run stop-image "need ZA_IMAGE" MCA_REUSE=1 MCA_SKIP_TESTS=1 ZA_IMAGE=/nonexistent
echo "BC5_DIRECT_LAZY_NAMES=A,B" >> "$H/bc5-work/bc5-run.env"; run stop-settings "still has a name list" MCA_REUSE=1 MCA_SKIP_TESTS=1; printf '%s\n' "# the one settings file (stand-in)" "BC5_DIRECT=1" > "$H/bc5-work/bc5-run.env"
# the ten-ring module: the chain must use private copies of the runners without their refusal line
echo 1 > "$W/pin-1"
run pinned PASS MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_STEPS="t1-off1 t2-off1" MCA_PINFILE="$W/pin-1"
grep -q "start: module ten-ring" "$W/pinned.out" && [ "$(grep -c "refusal line(s) taken out" "$W/pinned.out")" = 2 ] && grep -q "za114t-pinned.sh" "$W/pinned.out" || { echo "dry_mcachain: FAIL: on the ten-ring module the runners were not replaced by their copies" >&2; exit 1; }
echo "dry_mcachain: on the ten-ring module both runners are private copies without the refusal line, and the steps ran with them"
grep -q "start: module stock" "$W/test-all.out" || { echo "dry_mcachain: FAIL: the stock run does not say so" >&2; exit 1; }
run final-all PASS MCA_FORM=final MCA_SKIP_TESTS=${MCA_SKIP_TESTS:-0}
grep "mcachain: .* \(prep:\|build (\)" "$W/final-all.out" | cut -c33-330
cat "$H/bc5-work/mca/raw-final/mca-pins.inc" | sed "s#$H#<home>#g"
if [ "${DRY_ONLY_BATCH1:-0}" != 1 ] && [ -z "${DRY_MAX_BATCH:-}" ]; then
run final-without-p6-and-4 PASS MCA_FORM=final MCA_CUTS="1 3 7 p2 p5 p8" MCA_SKIP_TESTS=1
grep "mcachain: .* prep:" "$W/final-without-p6-and-4.out" | cut -c33-330
grep '^CUTS=\|^NEW_HDRS=' "$H/bc5-work/mca/raw-final/mca-pins.inc"
else
run final-without-4 PASS MCA_FORM=final MCA_CUTS="1 3 7" MCA_SKIP_TESTS=1
grep '^CUTS=' "$H/bc5-work/mca/raw-final/mca-pins.inc"
run final-batch1 PASS MCA_FORM=final MCA_BATCH=1 MCA_SKIP_TESTS=1
fi
run wrong-step "is a step of the test form" MCA_FORM=final MCA_REUSE=1 MCA_SKIP_TESTS=1 MCA_STEPS="t1-cmp"
echo "dry_mcachain: PASS"
