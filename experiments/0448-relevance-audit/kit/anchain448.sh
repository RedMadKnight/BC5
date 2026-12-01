#!/usr/bin/env bash
# BC5 exp 0448 (tag an448), 2026-12-01: the first box test of step (b) of kit/UNIFIED-MEMORY.md.
# A private build of the SHARED tree after bake 0448c (the title-free build: unit 882f1d04) with one change and nothing
# else: kit/mkany448.py, the value "any" of BC5_DIRECT_EAGER_GPU_WRITE (every view whose map call gave the GPU any
# access is imported whole at its map) and, in the normal build, one line with the views by their map call. The default
# row is unchanged ("1"). Question: do the three titles run with "any", and what is pinned against the default?
# Steps (AN448_STEPS), in this order by default, each a lean run and then a normal run on the SAME private binary:
#   t3-n  t3-a     the third title: no word (the default), then BC5_DIRECT_EAGER_GPU_WRITE=any   (3 GiB of headroom)
#   t1-n  t1-a     the first title                                      (every view has bit 0x20: must be the same)
#   t2-n  t2-a     the second title LAST: its maps with a GPU bit sum to more than the box can pin; the count by
#                  allocation is not known, and this run measures it
# THE MEMORY FLOOR: while a step runs, memory is sampled every 5 s; when MemAvailable falls under AN448_FLOOR_KB
# (default 314572, 0.3 GiB) the emulator is ended at once (SIGTERM) and the step is not clean, with that reason: the
# run is ended before the kernel's killer or a freeze ends it (F921). Nothing is repeated.
# Per run: the runner's line, how far the title presented, the memory (an-mem.txt), the settings file proved, and from
# the normal run's log the last line of the views by their map call and the count of lines of the read-only cover
# (k1r412) and of forced imports. At the end each -a run beside its -n run, lean with lean, normal with normal.
# The settings file and the runners as in anchain448.sh: AN448_ENV (default ~/bc5-work/exp0448/run-clean.env; after part
# B is installed ~/bc5-work/bc5-run.env), AN448_ZA, AN448_ZS, and for the t-runners ZA_TITLE_SCRIPT, ZS_TITLE_SCRIPT,
# ZA_IMAGE, ZS_EXTRA in the unit's environment.
# Nothing shared is written: everything is under ~/bc5-work/exp0448 (an, d/privan448, raw-an) and the runners' own run
# directories. Files needed in ~/bc5-work/exp0448: this script, mkany448.py, tfgrep448.py, fixbox448c.py.
# Run: systemd-run --user --unit=x448an --collect -p RuntimeMaxSec=14400 --working-directory=$HOME/bc5-work/exp0448 \
#        --setenv=BASE_PINS="<the shared state now, as the shared function of box439b3.sh prints it>" \
#        bash $HOME/bc5-work/exp0448/anchain448.sh
# TWO FLOORS, not to be confused (2026-12-01: a first run of the flip-mark chain was ended by the first):
#   AN448_FLOOR_KB  MEMORY: a run is ended (SIGTERM) when MemAvailable falls under it (default 314572, 0.3 GiB); a title at the
#                 memory wall needs it lower (for example 61440, 60 MiB), or the run is the chain's, not the title's
#   AN448_NOFLOOR=1 DISK: the start-up check of 80 GB free on the home volume is skipped (inside a NAS series)
# AN448_REUSE=1: no rebuild when the private directory holds this unit. AN448_NOFLOOR=1 (the disk floor inside a NAS
# series), AN448_SKIP_TESTS=1 as before.
set -u
ROW=an; UX=5497a9fa; SDY=18d34b7d; FLOOR=${AN448_FLOOR_KB:-314572}
X=$HOME/bc5-work/exp0448; D=$X/an; E=$X/d/privan448; R=$X/raw-an; X39=$HOME/bc5-work/exp0439; K=$X39/k439
L=$HOME/bc5-work/BOX-LOCK; TREE=$HOME/src/KytyPlus; BT=$HOME/bc5-work/d19/export/backend; FAULTS=$HOME/bc5-data/captures/faults
REUSE=${AN448_REUSE:-0}; M=$R/an-mem.txt; ST=$R/an-steps.txt
CE=${AN448_ENV:-$X/run-clean.env}; ZSR=${AN448_ZS:-$K/zs114n.sh}; ZAR=${AN448_ZA:-$K/za114.sh}; OENV=$HOME/bc5-work/bc5-run.env; OPKG=$HOME/bc5-work/play-pkg.sh
WU="BC5_DIRECT_EAGER_GPU_WRITE=unnamed"; WC="BC5_0439_PASS_CONTEXT_CONTROL=1"; W0="BC5_DIRECT_EAGER_GPU_WRITE=0 BC5_0439_PASS_CONTEXT_CONTROL=0"
mm() { awk -v r="$1" '$2==r{if(m==""||$3<m)m=$3; if($5>g)g=$5; if($4>s)s=$4} END{printf "%.0f | %.0f | %.0f", m/1024, g/1048576, s/1024}' "$M"; } # MiB: lowest MemAvailable | highest gtt_used | highest Shmem
say() { echo "anchain448: $(date '+%F %T') $*"; }
stop() { say "STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
oom() { journalctl -k -b --no-pager | grep -ciE "out of memory|oom-kill"; }
nf() { ls -1 "$FAULTS" 2> /dev/null | wc -l; }
memline() { echo "$(date '+%T') $1 $(awk '/^MemAvailable:/{a=$2} /^Shmem:/{s=$2} END{print a, s}' /proc/meminfo) $(cat /sys/class/drm/card*/device/mem_info_gtt_used 2> /dev/null | head -1) $(cat /sys/class/drm/card*/device/mem_info_vram_used 2> /dev/null | head -1) $(awk '/^full/{sub("total=", "", $5); print $5}' /proc/pressure/memory 2> /dev/null) $(awk '/^pgscan_direct /{print $2}' /proc/vmstat 2> /dev/null)"; } # exp 0448: fields 7 and 8, the memory pressure's "full" total in us and the pages scanned by direct reclaim
pr() { awk -v r="$1" '$2==r && $7!=""{if(a==""){a=$7; b=$8} c=$7; d=$8} END{if(a=="") printf "no pressure fields"; else printf "stalled on memory %.0f ms, pages scanned by direct reclaim %d", (c-a)/1000, d-b}' "$M"; } # over a run: the growth of the two
cl() { if [ -f "$2" ]; then grep -aci -- "$1" "$2"; else echo "no file"; fi; } # lines of a file that hold a text
declare -F say stop m8 gk oom nf memline mm pr cl > /dev/null || { echo "anchain448.sh: its own functions are not defined: refused"; exit 1; }
mkdir -p "$R" "$D" || exit 1
cd "$X" || exit 1
exec 9> "$X/unit-an.lock" || exit 1
flock -n 9 || stop "another copy holds $X/unit-an.lock"
SP=""
trap '[ -n "$SP" ] && kill "$SP" 2> /dev/null; grep -qE "za114|zs114" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
# ---- refusals ----
for f in tfgrep448.py mkany448.py fixbox448c.py; do [ -f "$X/$f" ] || stop "$f is not in $X"; done
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 ] && stop "the pinned module is loaded: this unit is for stock"
[ "$(gk)" = 0 ] || stop "GPU kernel lines on this boot already (R55)"
[ -s "$L" ] && stop "the box lock is held: $(head -c 160 "$L")"
OTHERS=$(systemctl --user list-units --no-legend --plain --state=active "x448*" "x439*" "bc5-za-*" "bc5-zs-*" 2> /dev/null | awk '{print $1}' | grep -v "^x448an\." | tr "\n" " ")
[ -z "${OTHERS// /}" ] || stop "other units are active: $OTHERS"
pgrep -x kyty_emulator > /dev/null && stop "an emulator runs"
FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
[ "${AN448_NOFLOOR:-0}" = 1 ] || [ "${FREE:-0}" -ge 80 ] || stop "$FREE GB free, under 80 (AN448_NOFLOOR=1 inside a NAS series)"
STEPS=${AN448_STEPS:-"t3-n t3-a t1-n t1-a t2-n t2-a"}
[ -f "$CE" ] || stop "no environment file $CE (AN448_ENV)"
grep -v "^[[:space:]]*#" "$CE" | grep -qE "BC5_DIRECT_(LAZY|EAGER)_NAMES|SYSMODULES_PACK_DIR|BC5_DIRECT_FLIP_DEFER" && stop "$CE still has a name list, the library pack or the flip deferral"
case " $STEPS " in *" t1-"* | *" t3-"*) [ -f "$ZAR" ] || stop "no runner $ZAR (AN448_ZA)" ;; esac
case " $STEPS " in *" t2-"*) [ -f "$ZSR" ] || stop "no runner $ZSR for the second title (AN448_ZS)"
    grep -qE "^[[:space:]]*(export[[:space:]]+)?BC5_DIRECT_(LAZY|EAGER)_NAMES=" "$ZSR" && stop "$ZSR itself sets a name list" ;; esac
[ -f "$OENV" ] && [ -f "$OPKG" ] || stop "the files the heap names are read from are not there ($OENV, $OPKG)"
T3DIR=$(cat "$X39/t3-game-dir.txt" 2> /dev/null)
case " $STEPS " in *" t3-"*) [ -d "$T3DIR" ] || stop "no third-title directory ($X39/t3-game-dir.txt)" ;; esac
say "start: boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8), stock, reuse $REUSE, $FREE GB free, steps: $STEPS"
# ---- 1. the inputs: the shared tree's files as they are, the unit with the one change ----
[ -f "$TREE/src/bc5/replay_rule.hpp" ] && stop "the tree has replay_rule.hpp: not the shared tree"
U0=$(m8 "$TREE/src/libs/bc5LleAgc.cpp")
[ "$U0" = 882f1d04 ] || stop "the tree unit is $U0, not 882f1d04 (the shared tree after bake 0448c, the title-free build)"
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
SD0=$(m8 "$D/new/switch_defaults.hpp")
[ "$SD0" = "$SDY" ] || stop "the tree switch_defaults.hpp is $SD0, not $SDY (the shared tree after bake 0448c)"
python3 -I "$X/mkany448.py" "$D/new" > "$R/an-prep.out" 2>&1 || { cat "$R/an-prep.out"; stop "mkany448.py"; }
[ "$(grep -c '^mkany448: ' "$R/an-prep.out")" = 1 ] || { cat "$R/an-prep.out"; stop "mkany448.py did not report"; }
U1=$(m8 "$D/new/bc5LleAgc.cpp")
[ "$U1" = "$UX" ] || stop "the changed unit is $U1, not $UX"
[ "$(diff "$TREE/src/libs/bc5LleAgc.cpp" "$D/new/bc5LleAgc.cpp" | grep -c '^[<>]')" -le 60 ] || stop "the unit differs from the tree's in more than the value any and the views line"
[ "$(m8 "$D/new/switch_defaults.hpp")" = "$SDY" ] || stop "switch_defaults.hpp changed: this build changes the unit only"
say "prep: switch_defaults.hpp $SDY, unchanged: the default row stays 1"
# nothing title-specific left: the heap names are read from the files that carry them today, never from this kit
python3 -I "$X/tfgrep448.py" --names-from "$OENV" "$OPKG" --code "$D"/new/*.cpp "$D"/new/*.hpp "$D"/new/*.h --plain "$CE" --allow AMM,anon > "$R/an-grep.out" 2>&1
GR=$?
tail -1 "$R/an-grep.out" | cut -c1-300
[ "$GR" = 0 ] || { grep -a "HIT" "$R/an-grep.out" | cut -c1-220 | head -20; stop "something title-specific is left: $R/an-grep.out"; }
[ "$(ls -1 "$D/new" | wc -l)" = 19 ] || stop "the kit's tree files are not 19"
cp "$X39/d2/box439b3.sh" "$D/boxan448.sh" && cp "$X39/d2/build0438.py" "$D/" || stop "copy the build script"
python3 -I "$X/fixbox448c.py" "$D/boxan448.sh" >> "$R/an-prep.out" 2>&1 || { tail -3 "$R/an-prep.out"; stop "fixbox448c.py"; }
[ "$(diff "$X39/d2/box439b3.sh" "$D/boxan448.sh" | grep -c "^>")" = 2 ] && bash -n "$D/boxan448.sh" || stop "the copy of the build script does not differ from the original in exactly two lines"
say "prep: unit $U0 -> $U1 (expected 882f1d04 -> $UX): the value any and the views line; every other file of the kit is the tree's or the export's own"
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
        UNITS_BE="src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp src/indirect_check.cpp src/cu_tables.cpp src/shadow_labels.cpp" E_DIR="$E" bash "$D/boxan448.sh" ) > "$R/an-build.out" 2>&1 \
        || { grep -a 'STOP\|error:' "$R/an-build.out" | head -12; stop "build: $R/an-build.out"; }
    grep -a 'words \|^private\|shared after' "$R/an-build.out" | cut -c1-400
    grep -aq 'shared after: .*unchanged' "$R/an-build.out" || stop "the shared state changed during the build"
    for v in normal lean; do
        GOT=$(grep -a "^$v [0-9a-f]*: words " "$R/an-build.out" | tail -1 | sed -n 's/.*+\[\(.*\)\] -\[\(.*\)\]$/\1|\2/p')
        [ "$GOT" = "|" ] || stop "the $v build gained or lost a word: [$GOT] (this build changes no word)"
    done
    [ -x "$PN" ] && [ -x "$PL" ] || stop "no private binaries in $E"
fi
say "build: lean $(m8 "$PL"), normal $(m8 "$PN"), archive $(grep -a "^private normal" "$R/an-build.out" 2> /dev/null | tail -1 | sed "s/.*archive //"); the value any in both: lean $(strings -a -n 3 "$PL" | grep -cx 'any'), normal $(strings -a -n 3 "$PN" | grep -cx 'any') (1 or more each expected)"
[ "$(strings -a -n 3 "$PL" | grep -cx 'any')" -ge 1 ] && [ "$(strings -a -n 3 "$PN" | grep -cx 'any')" -ge 1 ] || stop "a binary does not hold the value any"
[ "$(strings -a "$PL" | grep -cE '^BC5_DIRECT_(LAZY|EAGER)_NAMES$')" = 0 ] && [ "$(strings -a "$PN" | grep -cE '^BC5_DIRECT_(LAZY|EAGER)_NAMES$')" = 0 ] || stop "a binary still holds a name-list word"
# ---- 3. the backend's unit tests (the export's own files: nothing of the backend is changed) ----
TC=$HOME/bc5-toolchain; T=$X/d/betest-an; TESTS="not run"
if [ "${AN448_SKIP_TESTS:-0}" = 1 ]; then TESTS="left out (AN448_SKIP_TESTS=1)"
elif [ ! -r "$TC/env.sh" ]; then TESTS="NOT RUN: no $TC/env.sh (the host toolchain)"
elif ! rm -rf "$T" || ! cp -a "$BT" "$T"; then TESTS="NOT RUN: the copy of the backend export failed"
else
    rm -rf "$T/build"
    ( set +u; . "$TC/env.sh"
      command -v cmake > /dev/null || exit 4
      cmake -S "$T" -B "$T/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBC5_BUILD_TESTS=ON > "$T/configure.out" 2>&1 || exit 2
      nice -n 19 cmake --build "$T/build" --target bc5_backend_tests > "$T/build.out" 2>&1 || exit 3
      "$T/build/bc5_backend_tests" > "$T/tests.out" 2>&1 ) > "$R/an-betest.out" 2>&1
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
    out=$R/an-run-$id.out
    own_minute; f0=$(nf); g0=$(gk); : > "$STAMP"; sleep 1
    say "step $id: words [$w]"
    memline "$id-before" >> "$M"
    rm -f "$D/floor.hit"
    ( while :; do sleep 5; if grep -aq '^== ' "$out" 2> /dev/null; then memline "$id-n" >> "$M"; else memline "$id-l" >> "$M"; fi
          av=$(awk '/^MemAvailable:/{print $2}' "${AN448_MEMINFO:-/proc/meminfo}" 2> /dev/null) # AN448_MEMINFO: a stand-in file, for the test of this floor
          if [ -n "$av" ] && [ "$av" -lt "$FLOOR" ] && pgrep '^kyty_emulator' > /dev/null; then # the memory floor: end the run before the kernel does
              echo "$(date '+%T') MemAvailable $av kB under $FLOOR" >> "$D/floor.hit"; pkill -TERM '^kyty_emulator'
          fi
      done ) & SP=$!
    "$@" > "$out" 2>&1
    kill "$SP" 2> /dev/null; wait "$SP" 2> /dev/null; SP=""
    grep -a '^== \|flips/s\|too few' "$out" | cut -c1-330
    [ "$(gk)" = "$g0" ] || why="$why a GPU kernel line;"
    [ -s "$D/floor.hit" ] && why="$why THE MEMORY FLOOR ended a run ($(tr '\n' ';' < "$D/floor.hit" | cut -c1-200));"
    # each run of the step must have been started with the one settings file: its record names it, and the header its
    # launcher wrote (the settings it read) holds none of the four words; a run without that proof is not clean
    local rd nrd=0 lg
    for rd in "$X39"/runs/za-*/ "$X39"/zs114/runs/zs-*/; do
        [ -d "$rd" ] && [ "$rd" -nt "$STAMP" ] || continue
        nrd=$((nrd + 1))
        if [ -f "$rd/meta.txt" ]; then grep -aqF "BC5_RUN_ENV=$CE" "$rd/meta.txt" || why="$why the record of $(basename "$rd") does not name BC5_RUN_ENV=$CE;"; fi
        for lg in "$rd"play.log "$rd"play-pkg.log "$rd"play-pkg-lean.log; do
            [ -f "$lg" ] || continue
            sed -n 1,40p "$lg" | grep -aqE "^(BC5_DIRECT_(LAZY|EAGER)_NAMES|SHADPS4_SYSMODULES_PACK_DIR|BC5_DIRECT_FLIP_DEFER)=" && why="$why the launcher of $(basename "$rd") read a settings file with a name list, the library pack or the flip deferral;"
        done
    done
    [ "$nrd" -ge 1 ] || why="$why no run directory of this step was found to prove its settings file;"
    say "step $id: settings file checked in $nrd run director$([ "$nrd" = 1 ] && echo y || echo ies) (the record names $CE; no title-specific word in the launcher's header)"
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
    # the second title: the normal run's frame rate in the 60 s after the keys (the load), second by second, so that
    # load-time gaps (exp 0412 section 102, exp 0421) show: the name that hid them is gone from the build
    if [ "${id%%-*}" = t2 ] && [ -n "$plog" ]; then
        say "step $id: normal, t 70 to 130 s (the 60 s after the keys): $(sed -n 's/.*fps counter: t \([0-9.]*\) s: \([0-9]*\) flips in \([0-9.]*\) s.*/\1 \2 \3/p' "$plog" | awk '$1>=70 && $1<130{n++; f+=$2; s+=$3; if(m==""||$2<m)m=$2; if($2==0)z++; if($3>g)g=$3} END{if(n==0) print "no fps counter line in that span"; else printf "%d counter lines, %.1f flips/s over them, the slowest line %d flips, lines with 0 flips %d, the longest counter interval %.2f s", n, f/s, m, z+0, g}')"
    fi
    # from the normal run: the views by their map call (the last line), and how often the read-only cover and a forced
    # import were needed (counts of lines, in the play log and in the run's capture)
    capn=$(ls -dt "$HOME"/bc5-data/captures/play-*/ 2> /dev/null | while read -r c; do [ -f "$c/gc/direct.log" ] && [ "$c/gc/direct.log" -nt "$STAMP" ] && { echo "${c%/}"; break; }; done)
    nlog=$(for rd in "$X39"/runs/za-NW*/ "$X39"/zs114/runs/zs-NW*/; do [ -d "$rd" ] && [ "$rd" -nt "$STAMP" ] && for lg in "$rd"play.log "$rd"play-pkg.log; do [ -f "$lg" ] && echo "$lg"; done; done | head -1)
    say "step $id: normal: $(grep -a 'tag an448): direct views' "$nlog" 2> /dev/null | tail -1 | sed 's/.*direct views by the map call: //' | cut -c1-260); lines of the read-only cover (k1r412): play log $(cl k1r412 "$nlog"), capture $(cl k1r412 "$capn/gc/direct.log"); lines naming a forced import: capture $(cl forced "$capn/gc/direct.log")"
    say "step $id: lean $lean; normal presenting to t=${lf:-?} s of ${le:-?} s; faults $f0 -> $(nf); GPU lines $g0 -> $(gk); OOM lines $(oom)"
    say "step $id: memory pressure during the lean run: $(pr "$id-l"); during the normal run: $(pr "$id-n")"
    say "step $id: memory in MiB (lowest MemAvailable | highest gtt_used | highest Shmem): the lean run $(mm "$id-l"); the normal run $(mm "$id-n")"
    echo "$id-l | ${lean#flips/s } | $(mm "$id-l") | ${why:-clean}" >> "$ST"
    echo "$id-n | ${lf:-?}/${le:-?} | $(mm "$id-n") | ${why:-clean}" >> "$ST"
    [ -z "$why" ] || stop "step $id is NOT clean:$why ($out)"
}
for id in $STEPS; do
    t=${id%%-*}; a=${id#*-}
    case $a in n) w="" ;; a) w="BC5_DIRECT_EAGER_GPU_WRITE=any" ;; *) stop "unknown step $id (n: no word; a: the value any)" ;; esac
    case $t in
        t1) step "$id" "$w" env ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="BC5_RUN_ENV=$CE${w:+ $w}" bash "$ZAR" an448 "SW NW" ;;
        t2) step "$id" "$w" env ZS_SL_SRC="$PL" ZS_SN_SRC="$PN" ZS_PL_SRC="$PL" ZS_PN_SRC="$PN" ZS_ON_WORDS="BC5_RUN_ENV=$CE${w:+ $w}" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 \
                bash "$ZSR" an448 SW NW ;;
        t3) step "$id" "$w" env ZA_NOKEYS=1 ZA_SECS=180 ZA_PLAIN=1 ZA_GAME_DIR="$T3DIR" ZA_SAVE_SRC="$HOME/bc5-data/saves/fn439-mode-p/$(basename "$T3DIR")" \
                ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="BC5_RUN_ENV=$CE${w:+ $w}" bash "$ZAR" an448 "SW NW" ;;
        *) stop "unknown step $id" ;;
    esac
done
# ---- 5. the acceptance table ----
say "runs: run (<step>-l the lean run, <step>-n the normal run) | lean: flips/s, normal: presenting to / of s | lowest MemAvailable MiB | highest gtt_used MiB | highest Shmem MiB | the step's verdict"
cat "$ST"
col() { awk -F' [|] ' -v s="$1" -v c="$2" '$1==s{print $c}' "$ST"; }
for t in t3 t1 t2; do
    for r in l n; do
        g1=$(col "$t-a-$r" 4); g0=$(col "$t-n-$r" 4)
        [ -n "$g1" ] && [ -n "$g0" ] || continue
        kind=normal; fps=""
        [ "$r" = l ] && { kind=lean; fps="; flips/s $(col "$t-n-l" 2) -> $(col "$t-a-l" 2)"; }
        say "step b, $t, $kind: highest gtt_used with any $g1 MiB, with the default $g0 MiB ($((g1 - g0)) MiB); lowest MemAvailable $(col "$t-a-$r" 3) MiB against $(col "$t-n-$r" 3) MiB$fps"
    done
done
say "accepted when: no fault record, no GPU line, no memory-floor stop; the third and first titles pin no more with any than with the default, within noise; the second title's figure is known, whatever it is"
say "end; GPU lines $(gk); faults $(nf); the runs' outputs $R/an-run-<step>.out, the memory lines $M, the table $ST"
