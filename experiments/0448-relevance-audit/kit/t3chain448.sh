#!/usr/bin/env bash
# BC5 exp 0448 (tag t3448), 2026-12-01: the bake candidate for the third title on the shared build.
# A private build of the SHARED tree with one change and nothing else: kit/mkun448.py, the third value of
# BC5_DIRECT_EAGER_GPU_WRITE ("unnamed": a GPU-writable view the title gave no name AND that covers at least one whole
# import chunk is imported at its map; smaller views stay with the by-data import; kit/THIRD-TITLE-SHARED.md, the
# top session's decision of 12-01 10:02). No census code, no other switch. Then the backend's own tests, then smokes of the three
# titles, lean and normal, each run with EXACTLY the words its step names and no other.
# Steps (T3448_STEPS, in this order by default):
#   t3-u   third title, BC5_DIRECT_EAGER_GPU_WRITE=unnamed
#   t1-p   first title, no word            t1-u   first title, the word
#   t2-p   second title, no word           t2-u   second title, the word
#   t3-uc  t1-uc  t2-uc                    the word and BC5_0439_PASS_CONTEXT_CONTROL=1
# The second title runs through the runner's copy of the LIVE launcher (zs114.sh copies play-pkg.sh with its seven path
# lines changed), so it gets the launcher's own words as the maintainer's shortcut gives them, beside the step's.
# The third title runs from its installed directory as the plain shortcut would start it (ZA_PLAIN=1: no pack word).
# Per run: the runner's line, how far the title presented (lean: the frame log's line; normal: the last fps counter
# line against the run's end), and the memory sampled every 5 s beside it (t3-mem.txt in the results: time, run,
# MemAvailable kB, Shmem kB, gtt_used bytes, vram_used bytes): lowest MemAvailable, highest gtt_used, highest Shmem,
# for the LEAN run and the NORMAL run of a step separately (a sample is the lean run's, "<step>-l", until the runner
# has printed its first run line, and the normal run's, "<step>-n", after it).
# A GPU kernel line, a new fault record or a run that stopped presenting ends the unit (R55); nothing is repeated.
# At the end the acceptance table (written before any run, in kit/THIRD-TITLE-SHARED.md) is printed with its numbers.
# Nothing shared is written: everything is under ~/bc5-work/exp0448 (t3, d/privt3448, raw-t3) and the runners' own run
# directories. Files needed in ~/bc5-work/exp0448: this script, mkun448.py, fixbox448c.py.
# Run: systemd-run --user --unit=x448t3 --collect -p RuntimeMaxSec=14400 --working-directory=$HOME/bc5-work/exp0448 \
#        --setenv=BASE_PINS="<the shared state now, as the shared function of box439b3.sh prints it>" \
#        bash $HOME/bc5-work/exp0448/t3chain448.sh
# T3448_REUSE=1: no rebuild when the private directory holds this unit. T3448_STEPS="t3-u" picks steps.
# The unit is 49237a33 -> 787ab0d3. The private directory, the work and the results carry a "k" (the chunk form), so
# nothing of the first candidate (privt3448ruc, without the chunk condition) is touched or reused.
# T3448_ROW=u | uc: the BAKE form. kit/mkrow448.py also puts the default row(s) into switch_defaults.hpp (u: the
# eager word at "unnamed"; uc: that and BC5_0439_PASS_CONTEXT_CONTROL=1), the build goes to d/privt3448r<row> (work
# t3r<row>k, results raw-t3r<row>k), and the default steps are t3-n t1-n t1-p t2-n t2-p t2-p2:
#   <t>-n   the title with NO word at all, so the row is what is tested
#   <t>-p   its plain run on the SAME candidate binary, both rows turned off by name
#           (BC5_DIRECT_EAGER_GPU_WRITE=0 BC5_0439_PASS_CONTEXT_CONTROL=0); first and second title only (the third
#           faults at its start without the row and is refused)
#   <t>-p2  a second plain run, the same words: the spread of two plain runs that the second title's bound is read in
# The acceptance lines compare each -n run with the -p run(s) of its own title and build kind (lean with lean, normal
# with normal). Every -n runs BEFORE its -p: the order is fixed, so a difference the order makes is in the numbers.
# That private directory is the one swap0448b.sh takes as its candidate.
set -u
ROW=${T3448_ROW:-}; case "$ROW" in "" | u | uc) ;; *) echo "t3chain448.sh: T3448_ROW is u or uc"; exit 1 ;; esac
CK=k; UX=787ab0d3
X=$HOME/bc5-work/exp0448; D=$X/t3${ROW:+r$ROW}$CK; E=$X/d/privt3448${ROW:+r$ROW}$CK; R=$X/raw-t3${ROW:+r$ROW}$CK; X39=$HOME/bc5-work/exp0439; K=$X39/k439
L=$HOME/bc5-work/BOX-LOCK; TREE=$HOME/src/KytyPlus; BT=$HOME/bc5-work/d19/export/backend; FAULTS=$HOME/bc5-data/captures/faults
REUSE=${T3448_REUSE:-0}; M=$R/t3-mem.txt; ST=$R/t3-steps.txt
WU="BC5_DIRECT_EAGER_GPU_WRITE=unnamed"; WC="BC5_0439_PASS_CONTEXT_CONTROL=1"; W0="BC5_DIRECT_EAGER_GPU_WRITE=0 BC5_0439_PASS_CONTEXT_CONTROL=0"
mm() { awk -v r="$1" '$2==r{if(m==""||$3<m)m=$3; if($5>g)g=$5; if($4>s)s=$4} END{printf "%.0f | %.0f | %.0f", m/1024, g/1048576, s/1024}' "$M"; } # MiB: lowest MemAvailable | highest gtt_used | highest Shmem
say() { echo "t3chain448: $(date '+%F %T') $*"; }
stop() { say "STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
oom() { journalctl -k -b --no-pager | grep -ciE "out of memory|oom-kill"; }
nf() { ls -1 "$FAULTS" 2> /dev/null | wc -l; }
memline() { echo "$(date '+%T') $1 $(awk '/^MemAvailable:/{a=$2} /^Shmem:/{s=$2} END{print a, s}' /proc/meminfo) $(cat /sys/class/drm/card*/device/mem_info_gtt_used 2> /dev/null | head -1) $(cat /sys/class/drm/card*/device/mem_info_vram_used 2> /dev/null | head -1)"; }
declare -F say stop m8 gk oom nf memline mm > /dev/null || { echo "t3chain448.sh: its own functions are not defined: refused"; exit 1; }
mkdir -p "$R" "$D" || exit 1
cd "$X" || exit 1
exec 9> "$X/unit-t3.lock" || exit 1
flock -n 9 || stop "another copy holds $X/unit-t3.lock"
SP=""
trap '[ -n "$SP" ] && kill "$SP" 2> /dev/null; grep -qE "za114|zs114" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
# ---- refusals ----
for f in mkun448.py fixbox448c.py ${ROW:+mkrow448.py}; do [ -f "$X/$f" ] || stop "$f is not in $X"; done
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 ] && stop "the pinned module is loaded: this unit is for stock"
[ "$(gk)" = 0 ] || stop "GPU kernel lines on this boot already (R55)"
[ -s "$L" ] && stop "the box lock is held: $(head -c 160 "$L")"
OTHERS=$(systemctl --user list-units --no-legend --plain --state=active "x448*" "x439*" "bc5-za-*" "bc5-zs-*" 2> /dev/null | awk '{print $1}' | grep -v "^x448t3\." | tr "\n" " ")
[ -z "${OTHERS// /}" ] || stop "other units are active: $OTHERS"
pgrep -x kyty_emulator > /dev/null && stop "an emulator runs"
FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
[ "${T3448_NOFLOOR:-0}" = 1 ] || [ "${FREE:-0}" -ge 80 ] || stop "$FREE GB free, under 80 (T3448_NOFLOOR=1 inside a NAS series)"
if [ -n "$ROW" ]; then STEPS=${T3448_STEPS:-"t3-n t1-n t1-p t2-n t2-p t2-p2"}; else STEPS=${T3448_STEPS:-"t3-u t1-p t1-u t2-p t2-u t3-uc t1-uc t2-uc"}; fi
T3DIR=$(cat "$X39/t3-game-dir.txt" 2> /dev/null)
case " $STEPS " in *" t3-"*) [ -d "$T3DIR" ] || stop "no third-title directory ($X39/t3-game-dir.txt)" ;; esac
say "start: boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8), stock, reuse $REUSE, $FREE GB free, steps: $STEPS"
# ---- 1. the inputs: the shared tree's files as they are, the unit with the one change ----
[ -f "$TREE/src/bc5/replay_rule.hpp" ] && stop "the tree has replay_rule.hpp: not the shared tree"
U0=$(m8 "$TREE/src/libs/bc5LleAgc.cpp")
[ "$U0" = 49237a33 ] || stop "the tree unit is $U0, not 49237a33 (the shared tree after bake 0448a)"
[ -f "$BT/include/bc5/post_rule.hpp" ] || stop "the export has no include/bc5/post_rule.hpp: not the export after bake 0448a"
[ -f "$X39/d2/box439b3.sh" ] && [ -f "$X39/d2/build0438.py" ] || stop "box439b3.sh or build0438.py of exp 0439 is not in $X39/d2"
rm -rf "$D/new" "$D/be"; mkdir -p "$D/new" "$D/be/src" "$D/be/include/bc5" || stop mkdir
for f in src/libs/bc5LleAgc.cpp src/libs/ajm.cpp src/libs/ajm/atrac9_decoder.h src/graphics/presentation/videoOut.cpp src/graphics/presentation/window/window.cpp \
         src/main.cpp src/kernel/pthread.cpp src/libs/libAmpr.cpp src/bc5/switch_defaults.hpp src/bc5/dc0439.hpp src/bc5/cw0439.hpp src/bc5/fp0439.hpp src/bc5/dm0439.hpp \
         src/kernel/memory.cpp src/loader/runtimeLinker.cpp src/common/hostException.cpp \
         src/libs/audio.cpp src/libs/libNpCppWebApi.cpp src/graphics/presentation/settingsOverlay.cpp; do
    cp "$TREE/$f" "$D/new/" || stop "copy $f"
done
for f in src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp src/indirect_check.cpp src/cu_tables.cpp src/shadow_labels.cpp include/bc5/indirect_check.hpp include/bc5/policy.hpp include/bc5/full_state.hpp include/bc5/ib_chain.hpp include/bc5/ds0439.hpp include/bc5/direct.hpp include/bc5/post_rule.hpp; do
    [ -f "$BT/$f" ] && { mkdir -p "$D/be/$(dirname "$f")"; cp "$BT/$f" "$D/be/$f" || stop "copy $f"; }
done
for f in src/indirect_check.cpp src/cu_tables.cpp src/shadow_labels.cpp include/bc5/indirect_check.hpp include/bc5/policy.hpp include/bc5/full_state.hpp include/bc5/post_rule.hpp; do [ -f "$D/be/$f" ] || stop "the export has no $f"; done
python3 -I "$X/mkun448.py" "$D/new" > "$R/t3-prep.out" 2>&1 || { cat "$R/t3-prep.out"; stop "mkun448.py"; }
[ "$(grep -c '^mkun448: ' "$R/t3-prep.out")" = 1 ] || { cat "$R/t3-prep.out"; stop "mkun448.py did not report"; }
U1=$(m8 "$D/new/bc5LleAgc.cpp")
[ "$U1" = "$UX" ] || stop "the changed unit is $U1, not $UX"
[ "$(diff "$TREE/src/libs/bc5LleAgc.cpp" "$D/new/bc5LleAgc.cpp" | grep -c '^[<>]')" -le 40 ] || stop "the unit differs from the tree's in more than the one block"
SD0=$(m8 "$D/new/switch_defaults.hpp"); SDX=716a58d0
if [ -n "$ROW" ]; then
    [ "$SD0" = 716a58d0 ] || stop "the tree switch_defaults.hpp is $SD0, not 716a58d0"
    if [ "$ROW" = uc ]; then python3 -I "$X/mkrow448.py" "$D/new" --cc >> "$R/t3-prep.out" 2>&1 || { cat "$R/t3-prep.out"; stop "mkrow448.py"; }; SDX=5e725a22
    else python3 -I "$X/mkrow448.py" "$D/new" >> "$R/t3-prep.out" 2>&1 || { cat "$R/t3-prep.out"; stop "mkrow448.py"; }; SDX=3d714eb1; fi
    [ "$(m8 "$D/new/switch_defaults.hpp")" = "$SDX" ] || stop "switch_defaults.hpp with the row is $(m8 "$D/new/switch_defaults.hpp"), not $SDX"
    [ "$(diff "$TREE/src/bc5/switch_defaults.hpp" "$D/new/switch_defaults.hpp" | grep -c "^>")" -le 2 ] && [ "$(diff "$TREE/src/bc5/switch_defaults.hpp" "$D/new/switch_defaults.hpp" | grep -c "^<")" = 0 ] || stop "switch_defaults.hpp differs in more than the added rows"
    say "prep: the bake form, row $ROW: switch_defaults.hpp $SD0 -> $SDX"
fi
[ "$(ls -1 "$D/new" | wc -l)" = 19 ] || stop "the kit's tree files are not 19"
cp "$X39/d2/box439b3.sh" "$D/boxt3448.sh" && cp "$X39/d2/build0438.py" "$D/" || stop "copy the build script"
python3 -I "$X/fixbox448c.py" "$D/boxt3448.sh" >> "$R/t3-prep.out" 2>&1 || { tail -3 "$R/t3-prep.out"; stop "fixbox448c.py"; }
[ "$(diff "$X39/d2/box439b3.sh" "$D/boxt3448.sh" | grep -c "^>")" = 2 ] && bash -n "$D/boxt3448.sh" || stop "the copy of the build script does not differ from the original in exactly two lines"
say "prep: unit $U0 -> $U1 (expected 49237a33 -> $UX, unnamed views that cover a whole import chunk): the one block of the eager word; every other file of the kit is the tree's or the export's own"
NEW_PINS=$(cd "$D/new" && for f in *; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
BE_PINS=$(cd "$D/be" && find . -type f | sed 's#^\./##' | sort | while read -r f; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
PN=$E/normal/kyty_emulator; PL=$E/lean/kyty_emulator
# ---- 2. the build, or an existing build of the same unit ----
if [ "$REUSE" = 1 ] && [ -x "$PN" ] && [ -x "$PL" ] && [ "$(m8 "$E/src/kyty/src/libs/bc5LleAgc.cpp")" = "$U1" ] && [ "$(m8 "$E/src/kyty/src/bc5/switch_defaults.hpp")" = "$(m8 "$D/new/switch_defaults.hpp")" ]; then
    say "build: reused (lean $(m8 "$PL"), normal $(m8 "$PN"))"
else
    : "${BASE_PINS:?the shared state now (the shared function of box439b3.sh prints it)}"
    ( cd "$D" && BASE_PINS="$BASE_PINS" NEW_PINS="$NEW_PINS" BE_PINS="$BE_PINS" B2_HOST=1 EXTRA_GAINED="" \
        EXTRA_KY="src/kernel/memory.cpp src/loader/runtimeLinker.cpp src/common/hostException.cpp src/libs/audio.cpp src/libs/libNpCppWebApi.cpp src/graphics/presentation/settingsOverlay.cpp" \
        EXTRA_HDR="post_rule.hpp indirect_check.hpp policy.hpp full_state.hpp" \
        UNITS_BE="src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp src/indirect_check.cpp src/cu_tables.cpp src/shadow_labels.cpp" E_DIR="$E" bash "$D/boxt3448.sh" ) > "$R/t3-build.out" 2>&1 \
        || { grep -a 'STOP\|error:' "$R/t3-build.out" | head -12; stop "build: $R/t3-build.out"; }
    grep -a 'words \|^private\|shared after' "$R/t3-build.out" | cut -c1-400
    grep -aq 'shared after: .*unchanged' "$R/t3-build.out" || stop "the shared state changed during the build"
    for v in normal lean; do
        GOT=$(grep -a "^$v [0-9a-f]*: words " "$R/t3-build.out" | tail -1 | sed -n 's/.*+\[\(.*\)\] -\[\(.*\)\]$/\1|\2/p')
        [ "$GOT" = "|" ] || stop "the $v build gained or lost a word: [$GOT] (this build changes no word)"
    done
    [ -x "$PN" ] && [ -x "$PL" ] || stop "no private binaries in $E"
fi
say "build${ROW:+ (the bake form, row $ROW)}: lean $(m8 "$PL"), normal $(m8 "$PN"), archive $(grep -a "^private normal" "$R/t3-build.out" 2> /dev/null | tail -1 | sed "s/.*archive //"); the value in both: lean $(strings -a "$PL" | grep -cx 'unnamed'), normal $(strings -a "$PN" | grep -cx 'unnamed') (1 each expected)"
[ "$(strings -a "$PL" | grep -cx 'unnamed')" -ge 1 ] && [ "$(strings -a "$PN" | grep -cx 'unnamed')" -ge 1 ] || stop "a binary does not hold the new value"
# ---- 3. the backend's unit tests (the export's own files: nothing of the backend is changed) ----
TC=$HOME/bc5-toolchain; T=$X/d/betest-t3; TESTS="not run"
if [ "${T3448_SKIP_TESTS:-0}" = 1 ]; then TESTS="left out (T3448_SKIP_TESTS=1)"
elif [ ! -r "$TC/env.sh" ]; then TESTS="NOT RUN: no $TC/env.sh (the host toolchain)"
elif ! rm -rf "$T" || ! cp -a "$BT" "$T"; then TESTS="NOT RUN: the copy of the backend export failed"
else
    rm -rf "$T/build"
    ( set +u; . "$TC/env.sh"
      command -v cmake > /dev/null || exit 4
      cmake -S "$T" -B "$T/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBC5_BUILD_TESTS=ON > "$T/configure.out" 2>&1 || exit 2
      nice -n 19 cmake --build "$T/build" --target bc5_backend_tests > "$T/build.out" 2>&1 || exit 3
      "$T/build/bc5_backend_tests" > "$T/tests.out" 2>&1 ) > "$R/t3-betest.out" 2>&1
    rc=$?
    case $rc in
        0) TESTS="PASSED: $(tail -1 "$T/tests.out" | cut -c1-120)" ;;
        2) TESTS="NOT RUN: configure failed ($(tail -1 "$T/configure.out" | cut -c1-120))" ;;
        3) TESTS="NOT RUN: the test build failed ($(grep -a 'error' "$T/build.out" | head -1 | cut -c1-160))" ;;
        4) TESTS="NOT RUN: no cmake after sourcing $TC/env.sh" ;;
        *) TESTS="FAILED (exit $rc): $(tail -2 "$T/tests.out" 2> /dev/null | tr '\n' ' ' | cut -c1-200)" ;;
    esac
fi
say "backend tests: $TESTS"
# ---- 4. the smokes: each run with exactly its step's words ----
LASTMIN=""
own_minute() { while [ "$(date +%H%M)" = "$LASTMIN" ]; do sleep 2; done; LASTMIN=$(date +%H%M); } # the runners name a run by the minute
STAMP=$D/run.stamp
: > "$ST"
step() { # <step> <words> <command ...>: one runner call (a lean run, then a normal one)
    local id=$1 w=$2 f0 g0 out why="" lf le plog lean
    shift 2
    out=$R/t3-run-$id.out
    own_minute; f0=$(nf); g0=$(gk); : > "$STAMP"; sleep 1
    say "step $id: words [$w]"
    memline "$id-before" >> "$M"
    ( while :; do sleep 5; if grep -aq '^== ' "$out" 2> /dev/null; then memline "$id-n" >> "$M"; else memline "$id-l" >> "$M"; fi; done ) & SP=$!
    "$@" > "$out" 2>&1
    kill "$SP" 2> /dev/null; wait "$SP" 2> /dev/null; SP=""
    grep -a '^== \|flips/s\|too few' "$out" | cut -c1-330
    [ "$(gk)" = "$g0" ] || why="$why a GPU kernel line;"
    [ "$(nf)" = "$f0" ] || why="$why a fault record $(ls -1t "$FAULTS" | head -1);"
    [ "$(grep -ac '^== ' "$out")" = 2 ] || why="$why not two run lines;"
    grep -a "^== " "$out" | grep -qv "exit 0" && why="$why a run that did not end with exit 0;"
    # the lean run: the frame log must have its line; the normal run: the fps counter against the run's end
    lean=$(grep -a 'flips/s' "$out" | grep -o 'flips/s [0-9.]*' | head -1)
    [ -n "$lean" ] || why="$why the lean run has no frame line (it stopped presenting, or too few frames);"
    grep -aq 'too few' "$out" && why="$why too few frames in a run;"
    plog=$(for c in $(ls -t "$X39"/zs114/runs/zs-NW*/play-pkg.log 2> /dev/null | head -1) $(ls -t "$X39"/runs/za-NW*/play.log 2> /dev/null | head -1); do [ -f "$c" ] && [ "$c" -nt "$STAMP" ] && grep -aq -m1 "fps counter: t " "$c" && { echo "$c"; break; }; done)
    lf=$(grep -a "fps counter: t " "$plog" 2> /dev/null | tail -1 | sed "s/.*fps counter: t \([0-9]*\).*/\1/")
    le=$(grep -a "audio trace: t " "$plog" 2> /dev/null | tail -1 | sed "s/.*audio trace: t \([0-9]*\).*/\1/")
    [ -n "$le" ] || le=$(grep -a "^== NW" "$out" | head -1 | sed -n "s/.*ended at \([0-9]*\) s.*/\1/p")
    if [ -z "$lf" ]; then # a title whose play log has no fps counter line (the third): the capture's frame lines say how far it presented
        cap=$(ls -dt "$HOME"/bc5-data/captures/play-*/ 2> /dev/null | while read -r c; do [ -f "$c/gc/direct.log" ] && [ "$c/gc/direct.log" -nt "$STAMP" ] && { echo "${c%/}"; break; }; done)
        lf=$(grep -a "^frame profile: t " "$cap/gc/direct.log" 2> /dev/null | tail -1 | sed "s/^frame profile: t \([0-9]*\).*/\1/")
        le=$(grep -a "^== NW" "$out" | head -1 | sed -n "s/.*ended at \([0-9]*\) s.*/\1/p")
        [ -n "$lf" ] && say "step $id: no fps counter line in the play log; the capture's frame lines are read instead ($cap)"
    fi
    if [ -z "$lf" ]; then why="$why the normal run has neither an fps counter line nor a capture with frame lines;"
    elif [ -n "$le" ] && [ $((le - lf)) -gt 30 ]; then why="$why the normal run FROZE at t=$lf s of $le s;"; fi
    say "step $id: lean $lean; normal presenting to t=${lf:-?} s of ${le:-?} s; faults $f0 -> $(nf); GPU lines $g0 -> $(gk); OOM lines $(oom)"
    say "step $id: memory in MiB (lowest MemAvailable | highest gtt_used | highest Shmem): the lean run $(mm "$id-l"); the normal run $(mm "$id-n")"
    echo "$id-l | ${lean#flips/s } | $(mm "$id-l") | ${why:-clean}" >> "$ST"
    echo "$id-n | ${lf:-?}/${le:-?} | $(mm "$id-n") | ${why:-clean}" >> "$ST"
    [ -z "$why" ] || stop "step $id is NOT clean:$why ($out)"
}
for id in $STEPS; do
    t=${id%%-*}; a=${id#*-}
    case $a in p | p2) if [ -n "$ROW" ]; then w="$W0"; else w=""; fi ;; n) [ -n "$ROW" ] || stop "step $id (no word, the row decides) needs T3448_ROW"; w="" ;; u) w="$WU" ;; uc) w="$WU $WC" ;; *) stop "unknown step $id" ;; esac
    case $t in
        t1) step "$id" "$w" env ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="$w" bash "$K/za114.sh" t3448 "SW NW" ;;
        t2) step "$id" "$w" env ZS_SL_SRC="$PL" ZS_SN_SRC="$PN" ZS_PL_SRC="$PL" ZS_PN_SRC="$PN" ZS_ON_WORDS="$w" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 \
                bash "$K/zs114.sh" t3448 SW NW ;;
        t3) case $a in p | p2) stop "the third title without the rule faults at its start: step $id is not run" ;; esac
            [ -n "$w" ] || [ -n "$ROW" ] || stop "the third title without the word faults at its start: step $id is not run"
            step "$id" "$w" env ZA_NOKEYS=1 ZA_SECS=180 ZA_PLAIN=1 ZA_GAME_DIR="$T3DIR" ZA_SAVE_SRC="$HOME/bc5-data/saves/fn439-mode-p/$(basename "$T3DIR")" \
                ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="$w" bash "$K/za114.sh" t3448 "SW NW" ;;
        *) stop "unknown step $id" ;;
    esac
done
# ---- 5. the acceptance table ----
say "runs: run (<step>-l the lean run, <step>-n the normal run) | lean: flips/s, normal: presenting to / of s | lowest MemAvailable MiB | highest gtt_used MiB | highest Shmem MiB | the step's verdict"
cat "$ST"
col() { awk -F' [|] ' -v s="$1" -v c="$2" '$1==s{print $c}' "$ST"; }
for t in t1 t2; do
    for a in n u uc; do
        for r in l n; do
            g1=$(col "$t-$a-$r" 4); g0=$(col "$t-p-$r" 4); g2=$(col "$t-p2-$r" 4)
            [ -n "$g1" ] && [ -n "$g0" ] || continue
            a1=$(col "$t-$a-$r" 3); a0=$(col "$t-p-$r" 3); a2=$(col "$t-p2-$r" 3)
            kind=normal; fps=""
            [ "$r" = l ] && { kind=lean; fps="; flips/s plain $(col "$t-p-l" 2)${g2:+ and $(col "$t-p2-l" 2)} -> $(col "$t-$a-l" 2)"; }
            if [ -n "$g2" ]; then
                hi=$g0; lo=$g2; [ "$g2" -gt "$g0" ] && { hi=$g2; lo=$g0; }
                al=$a0; [ "$a2" -lt "$a0" ] && al=$a2
                if [ "$g1" -le "$hi" ]; then v="not above the plain runs"; else v="ABOVE the higher plain run by $((g1 - hi)) MiB, the two plain runs are $((hi - lo)) MiB apart"; fi
                say "acceptance $t-$a against $t-p and $t-p2, $kind: highest gtt_used $g1 MiB, plain $g0 and $g2 MiB: $v; lowest MemAvailable $a1 MiB, plain $a0 and $a2 MiB ($((a1 - al)) MiB against the lower)$fps"
            else
                say "acceptance $t-$a against $t-p, $kind: highest gtt_used $g1 MiB, plain $g0 MiB ($((g1 - g0)) MiB); lowest MemAvailable $a1 MiB, plain $a0 MiB ($((a1 - a0)) MiB); one plain run, so no spread to read it in$fps"
            fi
        done
    done
done
say "end; GPU lines $(gk); faults $(nf); the runs' outputs $R/t3-run-<step>.out, the memory lines $M, the table $ST"
