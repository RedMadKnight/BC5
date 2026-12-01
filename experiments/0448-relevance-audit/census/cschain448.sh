#!/usr/bin/env bash
# BC5 exp 0448 (tag cs448): the census-only private build of the LIVE shared tree and its runs, as one box-side unit.
# Nothing shared is written; everything is under ~/bc5-work/exp0448 (cs, d/privcs448, raw-cs) and the runners' own run
# directories. Steps:
#   1. the inputs: the files exp 0439's build script builds, from the live tree (the unit must be b479b513) and the
#      backend export, the unit with mkcs448.py; exp 0439's box439b3.sh as an unchanged copy
#   2. the build into d/privcs448 (the script builds normal and lean; lean compiles the live unit's text and is not
#      run). The only word gained: BC5_0439_SF_GUARD, in the normal build. E448_REUSE=1: no rebuild when the private
#      directory holds a build of exactly this unit.
#   3. the runs, normal build only, on stock: each title once with the slot-field fix off (the word unset: the live
#      behaviour) and once with it on (BC5_0439_SF_GUARD=1): the first title's route, the second title's route (RT on
#      as its save copy has it), the third title in Performance and in Ray Tracing with the kit's stock words
#   4. per run, the census of its journal summed by cssum448.py into raw-cs/cs-table.txt
# A GPU kernel line ends the unit (R55). This build is for counting: no fps is read from it.
#   BASE_PINS="<the shared state now, as the shared function of box439b3.sh prints it>" bash cschain448.sh
# Run: systemd-run --user --unit=x448cs --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0448 \
#        --setenv=BASE_PINS="..." bash $HOME/bc5-work/exp0448/cschain448.sh
# CS448_ARMS (default "0 2"): 0 the live behaviour, 1 the slot-field fix of exp 0439 (BC5_0439_SF_GUARD=1), 2 the
# post-after-flight candidate (BC5_0448_POST_AFTER_FLIGHT=1); CS448_TITLES (default "first second third-p third-r"; third-q is the Quality mode).
# Note for editing: no apostrophe inside a ${...} word.
set -u
export LC_ALL=C LANGUAGE=C
X=$HOME/bc5-work/exp0448; D=$X/cs; E=$X/d/privcs448; R=$X/raw-cs; X39=$HOME/bc5-work/exp0439; K=$X39/k439; B39=$X39/bake
TREE=$HOME/src/KytyPlus; BT=$HOME/bc5-work/d19/export/backend; L=$HOME/bc5-work/BOX-LOCK; CAP=$HOME/bc5-data/captures; FAULTS=$CAP/faults
REUSE=${E448_REUSE:-0}
[ "$REUSE" = 1 ] || : "${BASE_PINS:?the shared state now (the shared function of box439b3.sh prints it)}"
say() { echo "cschain448: $(date '+%F %T') $*"; }
stop() { say "STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
nf() { ls -1 "$FAULTS" 2> /dev/null | wc -l; }
declare -F say stop m8 gk nf > /dev/null || { echo "cschain448.sh: its own functions are not defined: refused"; exit 1; }
mkdir -p "$R" "$D" || exit 1
cd "$X" || exit 1
exec 9> "$X/unit-cs.lock" || exit 1
flock -n 9 || stop "another copy holds $X/unit-cs.lock"
trap 'grep -qE "za114|zs114" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
# ---- refusals ----
for f in mkcs448.py cssum448.py; do [ -f "$X/$f" ] || stop "$f is not in $X"; done
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 ] && stop "the pinned module is loaded: this unit is for stock"
[ "$(gk)" = 0 ] || stop "GPU kernel lines on this boot already (R55)"
[ -s "$L" ] && stop "the box lock is held: $(head -c 160 "$L")"
for u in x448dc x448dc2 x448ln x448ab x448e x439nb; do systemctl --user is-active --quiet "$u" 2> /dev/null && stop "unit $u is still running"; done
pgrep -x kyty_emulator > /dev/null && stop "an emulator runs"
FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
[ "${FREE:-0}" -ge 80 ] || stop "$FREE GB free, under 80"
T3DIR=$(cat "$X39/t3-game-dir.txt" 2> /dev/null); [ -d "$T3DIR" ] || stop "no third-title directory"
T3W=${E448_T3W-$(sed -n 's/^T3W="\(.*\)"$/\1/p' "$B39/cknb439.sh" 2> /dev/null)}
say "start: boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8), stock, reuse $REUSE, $FREE GB free"
# ---- 1. the inputs ----
[ -f "$TREE/src/bc5/replay_rule.hpp" ] && stop "the tree has replay_rule.hpp: not the live tree"
U0=$(m8 "$TREE/src/libs/bc5LleAgc.cpp") # b479b513: the live tree before bake 0448a; 6c191c41: after its swap (mkcs448.py applies to both)
[ "$U0" = b479b513 ] || [ "$U0" = 6c191c41 ] || stop "the tree unit is $U0: neither b479b513 nor 6c191c41"
[ -f "$X39/d2/box439b3.sh" ] && [ -f "$X39/d2/build0438.py" ] || stop "box439b3.sh or build0438.py of exp 0439 is not in $X39/d2"
rm -rf "$D/new" "$D/be"; mkdir -p "$D/new" "$D/be/src" "$D/be/include/bc5" || stop mkdir
for f in src/libs/bc5LleAgc.cpp src/libs/ajm.cpp src/libs/ajm/atrac9_decoder.h src/graphics/presentation/videoOut.cpp src/graphics/presentation/window/window.cpp \
         src/main.cpp src/kernel/pthread.cpp src/libs/libAmpr.cpp src/bc5/switch_defaults.hpp src/bc5/dc0439.hpp src/bc5/cw0439.hpp src/bc5/fp0439.hpp src/bc5/dm0439.hpp; do
    cp "$TREE/$f" "$D/new/" || stop "copy $f"
done
for f in src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp include/bc5/ib_chain.hpp include/bc5/ds0439.hpp include/bc5/direct.hpp; do
    [ -f "$BT/$f" ] && { mkdir -p "$D/be/$(dirname "$f")"; cp "$BT/$f" "$D/be/$f" || stop "copy $f"; }
done
python3 -I "$X/mkcs448.py" "$D/new/bc5LleAgc.cpp" > "$R/cs-prep.out" 2>&1 || { cat "$R/cs-prep.out"; stop "mkcs448.py"; }
cp "$X39/d2/box439b3.sh" "$D/boxcs448.sh" && cp "$X39/d2/build0438.py" "$D/" || stop "copy the build script"
say "prep: unit $U0 -> $(m8 "$D/new/bc5LleAgc.cpp") (expected 101d497f from b479b513, 0af67482 from 6c191c41), +$(diff "$TREE/src/libs/bc5LleAgc.cpp" "$D/new/bc5LleAgc.cpp" | grep -c '^>') -$(diff "$TREE/src/libs/bc5LleAgc.cpp" "$D/new/bc5LleAgc.cpp" | grep -c '^<') lines"
NEW_PINS=$(cd "$D/new" && for f in *; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
BE_PINS=$(cd "$D/be" && find . -type f | sed 's#^\./##' | sort | while read -r f; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
PN=$E/normal/kyty_emulator; PL=$E/lean/kyty_emulator
# ---- 2. the build, or an existing build of the same unit ----
if [ "$REUSE" = 1 ] && [ -x "$PN" ] && [ "$(m8 "$E/src/kyty/src/libs/bc5LleAgc.cpp")" = "$(m8 "$D/new/bc5LleAgc.cpp")" ]; then
    say "build: reused (normal $(m8 "$PN"))"
else
    : "${BASE_PINS:?the shared state now (the shared function of box439b3.sh prints it)}"
    ( cd "$D" && BASE_PINS="$BASE_PINS" NEW_PINS="$NEW_PINS" BE_PINS="$BE_PINS" B2_HOST=1 EXTRA_GAINED="BC5_0439_SF_GUARD BC5_0448_POST_AFTER_FLIGHT" \
        UNITS_BE="src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp" E_DIR="$E" bash "$D/boxcs448.sh" ) > "$R/cs-build.out" 2>&1 \
        || { grep -a 'STOP\|error:' "$R/cs-build.out" | head -12; stop "build: $R/cs-build.out"; }
    grep -a 'words \|^private\|shared after' "$R/cs-build.out" | cut -c1-400
    grep -aq 'shared after: .*unchanged' "$R/cs-build.out" || stop "the shared state changed during the build"
    [ -x "$PN" ] || stop "no private normal binary in $E"
fi
say "build: normal $(m8 "$PN"), lean $(m8 "$PL" 2> /dev/null) (not run; shared lean $(m8 "$HOME/bc5-work/kytyplus-build-lean/src/kyty_emulator"))"
# ---- 3 and 4. the runs and their census ----
LASTMIN=""
own_minute() { while [ "$(date +%H%M)" = "$LASTMIN" ]; do sleep 2; done; LASTMIN=$(date +%H%M); } # the runners name a run by the minute
TABLE=$R/cs-table.txt
echo "# exp 0448 census: private normal $(m8 "$PN") (unit $(m8 "$D/new/bc5LleAgc.cpp")); boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8); stock" > "$TABLE"
run() { # <title> <arm 0|1> <command ...>
    local t=$1 arm=$2 f0 g0 c0 c out j; shift 2
    out=$R/cs-run-$t-fix$arm.out
    own_minute; f0=$(nf); g0=$(gk); c0=$(ls -td "$CAP"/play-* 2> /dev/null | head -1)
    "$@" > "$out" 2>&1
    c=$(ls -td "$CAP"/play-* 2> /dev/null | head -1)
    say "run $t, fix $arm: $(grep -a "^== " "$out" | head -1 | cut -c1-140); faults $f0 -> $(nf); GPU lines $g0 -> $(gk)"
    if [ -z "$c" ] || [ "$c" = "$c0" ]; then echo "== $t, fix $arm: no new capture directory" | tee -a "$TABLE"
    else
        j=$(ls "$c"/gc/direct.log* 2> /dev/null | head -1)
        if [ -n "$j" ]; then zstdcat -f "$j" | python3 -I "$X/cssum448.py" "$t, fix $arm ($(basename "$c"))" | tee -a "$TABLE"
        else echo "== $t, fix $arm: no journal in $c" | tee -a "$TABLE"; fi
        echo "   failed-submission replays $(zstdcat -f "$j" 2> /dev/null | grep -ac 'replayed in full after a failed submission'); soft-cp timeouts $(zstdcat -f "$j" 2> /dev/null | grep -ac 'soft-cp.*timeout')" | tee -a "$TABLE"
    fi
    grep -a "^== " "$out" | grep -qv "exit 0" && echo "   NOTE: a run line without exit 0: $(grep -a "^== " "$out" | grep -v "exit 0" | head -1 | cut -c1-100)" | tee -a "$TABLE"
    [ "$(gk)" = 0 ] || stop "a GPU kernel line after $t, fix $arm (R55)"
}
for arm in ${CS448_ARMS:-0 2}; do
    case $arm in 0) w="" ;; 1) w="BC5_0439_SF_GUARD=1" ;; 2) w="BC5_0448_POST_AFTER_FLIGHT=1" ;; *) stop "unknown arm $arm" ;; esac
    for t in ${CS448_TITLES:-first second third-p third-r}; do
        case $t in
            first) run "$t" "$arm" env ZA_EXTRA="$w" ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="" bash "$K/za114.sh" cs448 "NW" ;;
            second) run "$t" "$arm" env ZS_EXTRA="$w" ZS_SL_SRC="$PL" ZS_SN_SRC="$PN" ZS_PL_SRC="$PL" ZS_PN_SRC="$PN" ZS_ON_WORDS="" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 \
                        bash "$K/zs114.sh" cs448 NW ;;
            third-p | third-q | third-r) m=${t#third-}
                run "$t" "$arm" env ZA_EXTRA="$w" ZA_NOKEYS=1 ZA_SECS=180 ZA_GAME_DIR="$T3DIR" ZA_SAVE_SRC="$HOME/bc5-data/saves/fn439-mode-$m/$(basename "$T3DIR")" \
                        ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="$T3W" bash "$K/za114.sh" cs448 "NW" ;;
            *) stop "unknown title $t" ;;
        esac
    done
done
say "end; GPU lines $(gk); the table is $TABLE"
