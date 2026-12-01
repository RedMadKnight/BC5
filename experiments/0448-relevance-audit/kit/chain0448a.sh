#!/usr/bin/env bash
# BC5 exp 0448, the "no behaviour change" bake, cut 1, as one box-side unit: prep0448a.sh -> the build into
# ~/bc5-work/exp0448/d/priv448a (exp 0439's build script as a one-line copy; the shared state pinned by BASE_PINS and
# checked unchanged after) -> the switch-word counts and the binaries' sizes before and after -> one smoke per title in
# lean and in normal on stock, through exp 0439's runners -> last, the backend's unit tests with the changed direct.cpp,
# with a verdict line of their own (the smokes do not depend on the tests' tooling).
# Nothing shared is written; everything is under ~/bc5-work/exp0448 (and the runners' own run directories).
#   BASE_PINS="<the shared state now, as the shared() line of box439b3.sh prints it>" [G448=abc] [T448=t] [W448=eqg] [P448=p] [C448=es] [L448=jg] [S448=sq] [E448_REUSE=1] [AB448=1] bash chain0448a.sh
# W448=eqg adds cut W (the never-firing bounds end the run with the fault record) and a "w" to the directory's name; no
# word changes. A smoke in which one of them fires is "NOT clean" by its fault record, which names the bound.
# P448=p adds cut P (the post race's fix, on unless BC5_0448_POST_AFTER_FLIGHT=0) and a "p" to the directory's name: both
# builds gain that word; the test step also runs the rule's unit test. AB448=3 (instead of 1) runs the lean A/B on all
# three titles, the third in its three modes: for each, S P P S with the shared lean and the private lean.
# SOAK448=1 adds, after the A/B, a soak of the private LEAN binary, for a cut that ends runs which used to go on (cut
# W): the second title's route four more times (480 s each) and the third title 600 s in Performance and in Ray
# Tracing. Every run must end by the runner's SIGTERM with exit 0, add no fault record and no GPU kernel line; the
# first one that does not ends the unit. Table: dc-soak.txt. E448_SKIP_SMOKES=1 (with E448_REUSE=1) leaves the three
# smokes out, for a soak queued behind a build that has already had them.
# T448=t adds cut T (no title-keyed code) and a "t" to the private directory's name: both builds lose
# KYTY_BC5_TITLE_DEFAULTS and nothing else; after the build the whole private source tree is searched for a quoted
# title id in code (must be none). AB448=1 adds, after the smokes, the second title's lean A/B against the shared
# build on this boot (a warming run, then S P P S), which cut T needs because the three rows it drops were that title's.
# S448 (empty by default) adds the lean bake's cut 2 (the CPU tests' seams and the journal's word out of lean) and puts
# an "s" on the private directory's name: the normal build's text must again equal the build's without it, the lean
# one must be smaller and lose BC5_DIRECT_JOURNAL_QUIET and nothing else.
# C448 (empty by default) adds the dead-code cut 2, block 1, on top of cut 1 and builds into priv448ac (raw-c): both
# builds then lose BC5_DIRECT_SKIP_PGM and nothing else, and the backend's unit tests run with that direct.cpp.
# With tag f (C448=esf, block 2) the archive also gets the cut indirect_check.cpp, and the test step runs the cut tests.
# L448 (empty by default) adds the lean bake's cut 1 on top of the dead-code cut and builds into priv448l instead: the
# normal build must then come out byte-identical in its text to the dead-code build's, and the lean one smaller.
# E448_REUSE=1: no rebuild when the private directory already holds a build of exactly the files prep makes now (the
# unit, switch_defaults.hpp and the backend's direct.cpp in the build's own source copy are compared, and both
# binaries must be there); BASE_PINS is then not needed.
# Each step's output in raw/dc-<step>.out; a failing prep, build or smoke ends the chain; a GPU kernel line ends it (R55).
# A smoke passes when every run of it ends with exit 0, no fault record is added and no GPU kernel line appears.
# Run: systemd-run --user --unit=x448dc --collect -p RuntimeMaxSec=14400 --working-directory=$HOME/bc5-work/exp0448 \
#        --setenv=BASE_PINS="..." bash $HOME/bc5-work/exp0448/chain0448a.sh
# Since the swap of bake 0448a (2026-11-29 06:28) the shared tree is that bake (unit 49237a33; cuts 1, T and P are in
# it): prep0448a.sh takes it as its base, T448 and P448 must be empty, and the private directory and the results
# directory get a "b" (d/priv448b<letters>, rawb-<letters>), so that a build on the new base never shares a name
# with one made before the swap.
# On that base every unit the bake changed is compiled by the private build (the standard units, audio.cpp,
# libNpCppWebApi.cpp and settingsOverlay.cpp, which prep puts in new/): the shared build directories were not rebuilt
# at the swap, so their objects of those units are older than the tree. After the build both word lines are read:
# nothing may be gained but EXTRA_GAINED, and the tree that was built must hold no quoted title id.
# Note for editing: no apostrophe inside a ${...} word (bash reads it as the start of a quoted string).
set -u
export LC_ALL=C LANGUAGE=C
NB=a; RB=""; [ "$(md5sum < "$HOME/src/KytyPlus/src/libs/bc5LleAgc.cpp" 2> /dev/null | cut -c1-8)" = 49237a33 ] && { NB=b; RB=b; }
X=$HOME/bc5-work/exp0448; D=$X/dc; E=$X/d/priv448$NB${T448:+t}${W448:+w}${P448:+p}${C448:+c}${L448:+l}${S448:+s}; R=$X/raw$RB${T448:+-t}${W448:+-w}${P448:+-p}${C448:+-c}${L448:+-l}${S448:+-s}; K=$HOME/bc5-work/exp0439/k439; B39=$HOME/bc5-work/exp0439/bake
L=$HOME/bc5-work/BOX-LOCK; W=$HOME/bc5-work; BT=$W/d19/export/backend; FAULTS=$HOME/bc5-data/captures/faults; TC=$HOME/bc5-toolchain
REUSE=${E448_REUSE:-0}
[ "$REUSE" = 1 ] || : "${BASE_PINS:?the shared state now (the shared() line of box439b3.sh)}"
say() { echo "chain0448a: $(date '+%F %T') $*"; }
stop() { say "STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
nf() { ls -1 "$FAULTS" 2> /dev/null | wc -l; }
mkdir -p "$R" || exit 1
cd "$X" || exit 1
exec 9> "$X/unit-dc.lock" || exit 1
flock -n 9 || stop "another copy holds $X/unit-dc.lock"
trap 'grep -qE "za114|zs114" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
# ---- refusals ----
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 ] && stop "the pinned module is loaded: this unit is for stock"
[ "$(gk)" = 0 ] || stop "GPU kernel lines on this boot already (R55)"
[ -s "$L" ] && stop "the box lock is held: $(head -c 160 "$L")"
for u in x439nb x448e; do systemctl --user is-active --quiet "$u" 2> /dev/null && stop "unit $u is still running"; done
FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
[ "${FREE:-0}" -ge 80 ] || stop "$FREE GB free, under 80"
T3DIR=$(cat "$HOME/bc5-work/exp0439/t3-game-dir.txt" 2> /dev/null); [ -d "$T3DIR" ] || stop "no third-title directory"
T3W=${E448_T3W-$(sed -n 's/^T3W="\(.*\)"$/\1/p' "$B39/cknb439.sh" 2> /dev/null)}
say "start: boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8), stock, groups ${G448:-abc}, title cut ${T448:-none}, bound tags ${W448:-none}, post rule ${P448:-none}, cut 2 tags ${C448:-none}, lean tags ${L448:-none}, seam tags ${S448:-none}, reuse $REUSE, $FREE GB free"
# ---- 1. the inputs ----
G448=${G448:-abc} T448=${T448:-} W448=${W448:-} P448=${P448:-} C448=${C448:-} L448=${L448:-} S448=${S448:-} bash "$X/prep0448a.sh" > "$R/dc-prep.out" 2>&1 || { tail -5 "$R/dc-prep.out"; stop "prep"; }
grep -a ' -> ' "$R/dc-prep.out"
NEW_PINS=$(sed -n 's/^NEW_PINS="\(.*\)"$/\1/p' "$R/dc-prep.out"); BE_PINS=$(sed -n 's/^BE_PINS="\(.*\)"$/\1/p' "$R/dc-prep.out")
EXPECT_LOST=$(sed -n 's/^EXPECT_LOST="\(.*\)"$/\1/p' "$R/dc-prep.out")
[ -n "$NEW_PINS" ] && [ -n "$BE_PINS" ] || stop "prep printed no pins"
EXTRA_HDR=$(sed -n 's/^EXTRA_HDR="\(.*\)"$/\1/p' "$R/dc-prep.out") # headers a cut adds to be/include/bc5: the build script's copy takes them into its private tree
[ -z "${P448:-}" ] || [ "$EXTRA_HDR" = post_rule.hpp ] || stop "P448 is set and prep names no post_rule.hpp among the extra headers ($EXTRA_HDR)"
PL=$E/lean/kyty_emulator; PN=$E/normal/kyty_emulator
# ---- 2. the build (CPU only; exp 0439's script refuses while the box is busy), or an existing build of the same files ----
same_build() { # the private directory's own source copy equals what prep made now, and both binaries are there
    [ -x "$PL" ] && [ -x "$PN" ] || return 1
    [ "$(m8 "$E/src/kyty/src/libs/bc5LleAgc.cpp")" = "$(m8 "$D/new/bc5LleAgc.cpp")" ] || return 1
    [ "$(m8 "$E/src/kyty/src/bc5/switch_defaults.hpp")" = "$(m8 "$D/new/switch_defaults.hpp")" ] || return 1
    [ "$(m8 "$E/src/backend/src/direct.cpp")" = "$(m8 "$D/be/src/direct.cpp")" ] || return 1
}
if [ "$REUSE" = 1 ] && same_build; then
    say "build: reused (the private directory holds a build of these files: lean $(m8 "$PL"), normal $(m8 "$PN"))"
else
    [ "$REUSE" = 1 ] && say "build: nothing to reuse in $E (files differ or a binary is missing): building"
    : "${BASE_PINS:?the shared state now (the shared() line of box439b3.sh)}"
    ( cd "$D" && BASE_PINS="$BASE_PINS" NEW_PINS="$NEW_PINS" BE_PINS="$BE_PINS" EXPECT_LOST="$EXPECT_LOST" B2_HOST=1 EXTRA_HDR="$EXTRA_HDR" EXTRA_GAINED="${P448:+BC5_0448_POST_AFTER_FLIGHT}" \
        UNITS_BE="src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp$([ -f "$D/be/src/indirect_check.cpp" ] && echo " src/indirect_check.cpp")" EXTRA_KY="src/libs/audio.cpp src/libs/libNpCppWebApi.cpp$([ -f "$D/new/settingsOverlay.cpp" ] && echo " src/graphics/presentation/settingsOverlay.cpp")" \
        E_DIR="$E" bash "$D/box0448.sh" ) > "$R/dc-build.out" 2>&1 || { grep -a 'STOP\|error:' "$R/dc-build.out" | head -12; stop "build: $R/dc-build.out"; }
    grep -a 'words \|^private\|shared after\|^reference\|build rc' "$R/dc-build.out" | cut -c1-400
    for v in normal lean; do # nothing gained beyond the words this build adds: a gained word means a stale object was linked
        GOT=$(grep -a "^$v [0-9a-f]*: words " "$R/dc-build.out" | tail -1 | sed -n 's/.*+\[\(.*\)\] -\[.*\]$/\1/p')
        for w in $GOT; do case " ${P448:+BC5_0448_POST_AFTER_FLIGHT} " in *" $w "*) ;; *) stop "the $v build gained $w: a stale object of the shared build directory was linked?" ;; esac; done
    done
    grep -aq 'shared after: .*unchanged' "$R/dc-build.out" || stop "the shared state changed during the build"
    [ -x "$PL" ] && [ -x "$PN" ] || stop "no private binaries in $E"
    for h in $EXTRA_HDR; do # each extra header: in both include places of the private tree, as prep made it
        for at in kyty/src/bc5 backend/include/bc5; do [ "$(m8 "$E/src/$at/$h")" = "$(m8 "$D/be/include/bc5/$h")" ] || stop "$h is not in the private tree's $at as prep made it"; done
    done
    if [ -n "${P448:-}" ]; then # cut P reads its word with a plain getenv in both builds: both binaries must hold it
        for b in "$PN" "$PL"; do [ "$(strings -a "$b" | grep -c 'BC5_0448_POST_AFTER_FLIGHT')" -ge 1 ] || stop "$b does not hold BC5_0448_POST_AFTER_FLIGHT"; done
        say "build: the post rule's word is in the normal and the lean binary"
    fi
fi
# ---- 3. sizes and texts: shared against private ----
# BC5's own texts in a binary: strings that carry an experiment or tag mark, a journal-style prefix, or a switch word
texts() { strings -n 8 "$1" | grep -cE 'exp(eriment)? 0[0-9]{3}|\(tag [a-z0-9]+\)|^\[bc5|bc5-direct:|(KYTY_)?BC5_[A-Z0-9_]{4,}'; }
{ echo "# exp 0448, groups ${G448:-abc}, cut 2 tags ${C448:-none}, lean tags ${L448:-none}, seam tags ${S448:-none}: build | file bytes | text bytes | strings of 8+ | BC5 texts | md5"
  for v in lean normal; do
      s=$W/kytyplus-build$([ $v = lean ] && echo -lean)/src/kyty_emulator; p=$E/$v/kyty_emulator
      echo "shared $v | $(stat -c %s "$s") | $(size "$s" 2> /dev/null | awk 'NR==2 {print $1}') | $(strings -n 8 "$s" | wc -l) | $(texts "$s") | $(m8 "$s")"
      echo "private $v | $(stat -c %s "$p") | $(size "$p" 2> /dev/null | awk 'NR==2 {print $1}') | $(strings -n 8 "$p" | wc -l) | $(texts "$p") | $(m8 "$p")"
  done; } | tee "$R/dc-sizes.txt"
# ---- 4. one smoke per title, lean and normal, on stock ----
# ---- cut T: no quoted title id in the code of the tree that was built ----
if [ -n "${T448:-}" ] || [ "$NB" = b ]; then
    IDS=$(grep -rnE '"[A-Z]{4}[0-9]{5}"' "$E/src/kyty/src" --include='*.cpp' --include='*.h' --include='*.hpp' \
        | awk '{ s = $0; sub(/^[^:]*:[0-9]*:/, "", s); i = index(s, "//"); c = i > 0 ? substr(s, 1, i - 1) : s; if (c ~ /"[A-Z][A-Z][A-Z][A-Z][0-9][0-9][0-9][0-9][0-9]"/) print $0 }' | cut -c1-160)
    if [ -n "$IDS" ]; then echo "$IDS"; stop "a quoted title id is still in the code of the built tree"; fi
    say "title ids in code of the built tree ($E/src/kyty/src): none"
fi
LASTMIN=""
own_minute() { while [ "$(date +%H%M)" = "$LASTMIN" ]; do sleep 2; done; LASTMIN=$(date +%H%M); } # the runners name a run by the minute
judge() { # <label> <output> <faults before> <gpu lines before>
    local why=""
    [ "$(gk)" = "$4" ] || why="$why a GPU kernel line;"
    [ "$(nf)" = "$3" ] || why="$why a fault record $(ls -1t "$FAULTS" | head -1);"
    grep -aq "^== " "$2" || why="$why no run line;"
    grep -a "^== " "$2" | grep -qv "exit 0" && why="$why a run that did not end with exit 0 ($(grep -a "^== " "$2" | grep -v "exit 0" | head -1 | cut -c1-80));"
    if [ -z "$why" ]; then echo "smoke $1: clean ($(grep -a 'flips/s' "$2" | grep -o 'flips/s [0-9.]*' | head -1))"; else echo "smoke $1: NOT clean:$why"; return 1; fi
}
smoke() { # <label> <command ...>: runs it with the S slots on the private binaries, then judges
    local lab=$1 f0 g0 line rc; shift
    own_minute; f0=$(nf); g0=$(gk)
    "$@" > "$R/dc-smoke-$lab.out" 2>&1
    line=$(judge "$lab" "$R/dc-smoke-$lab.out" "$f0" "$g0"); rc=$?
    echo "$line" | tee -a "$R/dc-smoke.txt"
    [ "$rc" = 0 ] || stop "smoke $lab: $R/dc-smoke-$lab.out"
    [ "$(gk)" = 0 ] || stop "a GPU kernel line after smoke $lab (R55)"
}
: > "$R/dc-smoke.txt"
echo "# private lean $(m8 "$PL"), normal $(m8 "$PN"); boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8); stock" >> "$R/dc-smoke.txt"
if [ "${E448_SKIP_SMOKES:-0}" = 1 ]; then echo "# the smokes were left out (E448_SKIP_SMOKES=1)" >> "$R/dc-smoke.txt"; else
# the first title: its route; no mode menu (its 60-fps cap; the timestamp scale as its configuration has it)
smoke first env ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="" bash "$K/za114.sh" dc448 "SW NW"
# the second title: its route from the package, RT on as its save copy has it, the 60-fps mode
smoke second env ZS_SL_SRC="$PL" ZS_SN_SRC="$PN" ZS_PL_SRC="$PL" ZS_PN_SRC="$PN" ZS_ON_WORDS="" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 \
    bash "$K/zs114.sh" dc448 SW NW
# the third title: Performance, a title start from the mode's save copy, with the kit's stock words
smoke third-performance env ZA_NOKEYS=1 ZA_SECS=180 ZA_GAME_DIR="$T3DIR" ZA_SAVE_SRC="$HOME/bc5-data/saves/fn439-mode-p/$(basename "$T3DIR")" \
    ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="$T3W" bash "$K/za114.sh" dc448 "SW NW"
fi
say "smokes: $(grep -c ': clean' "$R/dc-smoke.txt") of 3 clean; GPU lines $(gk)"
# ---- AB448=1: the second title, lean, the shared build (S) against the private one (P): a warming run, then S P P S ----
if [ "${AB448:-0}" = 1 ]; then
    own_minute; g0=$(gk)
    ZS_PL_SRC="$PL" ZS_PN_SRC="$PN" ZS_ON_WORDS="" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 \
        bash "$K/zs114.sh" ab448 SL SL PL PL SL > "$R/dc-ab-second.out" 2>&1
    { echo "# second title, lean A/B on boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8): shared $(m8 "$W/kytyplus-build-lean/src/kyty_emulator") (S) against private $(m8 "$PL") (P); the first S warms the cache"
      grep -a "^== \|flips/s" "$R/dc-ab-second.out" | sed 's#/[^ ]*/mh/#mh/#' | cut -c1-200; } | tee "$R/dc-ab.txt"
    [ "$(gk)" = "$g0" ] || stop "a GPU kernel line during the A/B (R55)"
fi
# ---- AB448=3: the lean A/B on all three titles (the third in its three modes): S P P S, one run each, the shared lean
# against the private lean. Each run is the smoke's own form with the lean binary of its side, so no word differs.
if [ "${AB448:-0}" = 3 ]; then
    SLEAN=$W/kytyplus-build-lean/src/kyty_emulator
    : > "$R/dc-ab3.txt"
    echo "# lean A/B, boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8): S = shared $(m8 "$SLEAN"), P = private $(m8 "$PL"); flips/s and frame times from each run's frame log" >> "$R/dc-ab3.txt"
    ab_run() { # <title label> <S|P> <command ...>
        local lab=$1 side=$2 g0 o fig; shift 2
        own_minute; g0=$(gk); o=$R/dc-ab3-$lab-$side-$(date +%H%M%S).out
        "$@" > "$o" 2>&1
        # this run's own file only: a run that ends before it has frame figures prints none (the first form read
        # every file of the same title and side and gave such a run the figures of the run before it)
        fig=$(grep -a 'flips/s' "$o" | tail -1 | grep -o 'flips/s [0-9.]*, frame time median [0-9.]* p95 [0-9.]* p99 [0-9.]* max [0-9.]* ms')
        echo "$lab | $side | ${fig:-no frame figures in this run} | $(grep -a '^== ' "$o" | tail -1 | grep -o 'exit [0-9]*') | $(basename "$o")" | tee -a "$R/dc-ab3.txt"
        [ "$(gk)" = "$g0" ] || stop "a GPU kernel line during the A/B of $lab (R55)"
    }
    for side in S P P S; do
        b=$SLEAN; [ "$side" = P ] && b=$PL
        ab_run first "$side" env ZA_SL_SRC="$b" ZA_SN_SRC="$PN" ZA_PL_SRC="$b" ZA_PN_SRC="$PN" ZA_ON_WORDS="" bash "$K/za114.sh" ab448 "SW"
    done
    ZS_SL_SRC="$SLEAN" ZS_SN_SRC="$PN" ZS_PL_SRC="$SLEAN" ZS_PN_SRC="$PN" ZS_ON_WORDS="" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 bash "$K/zs114.sh" ab448w SW > "$R/dc-ab3-second-warm.out" 2>&1
    for side in S P P S; do
        b=$SLEAN; [ "$side" = P ] && b=$PL
        ab_run second "$side" env ZS_SL_SRC="$b" ZS_SN_SRC="$PN" ZS_PL_SRC="$b" ZS_PN_SRC="$PN" ZS_ON_WORDS="" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 bash "$K/zs114.sh" ab448 SW
    done
    for m in p q r; do
        for side in S P P S; do
            b=$SLEAN; [ "$side" = P ] && b=$PL
            ab_run "third-$m" "$side" env ZA_NOKEYS=1 ZA_SECS=180 ZA_GAME_DIR="$T3DIR" ZA_SAVE_SRC="$HOME/bc5-data/saves/fn439-mode-$m/$(basename "$T3DIR")" \
                ZA_SL_SRC="$b" ZA_SN_SRC="$PN" ZA_PL_SRC="$b" ZA_PN_SRC="$PN" ZA_ON_WORDS="$T3W" bash "$K/za114.sh" ab448 "SW"
        done
    done
    say "the A/B table is $R/dc-ab3.txt"
fi
# ---- SOAK448=1: the private lean binary, longer and more often; a run that is ended by anything but the runner fails it ----
if [ "${SOAK448:-0}" = 1 ]; then
    : > "$R/dc-soak.txt"
    echo "# soak of the private lean $(m8 "$PL"); boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8); stock" >> "$R/dc-soak.txt"
    soak() { # <label> <command ...>
        local lab=$1 f0 g0 o why=""; shift
        own_minute; f0=$(nf); g0=$(gk); o=$R/dc-soak-$lab-$(date +%H%M).out
        "$@" > "$o" 2>&1
        [ "$(gk)" = "$g0" ] || why="$why a GPU kernel line;"
        [ "$(nf)" = "$f0" ] || why="$why a fault record $(ls -1t "$FAULTS" | head -1);"
        grep -a "^== " "$o" | grep -q "ended at [0-9]* s by SIGTERM" || why="$why not ended by the runner;"
        grep -a "^== " "$o" | grep -qv "exit 0" && why="$why not exit 0;"
        grep -aq "^== " "$o" || why="$why no run line;"
        echo "soak $lab: ${why:-clean} | $(grep -a 'flips/s' "$o" | tail -1 | grep -o 'flips/s [0-9.]*, frame time median [0-9.]* p95 [0-9.]* p99 [0-9.]* max [0-9.]* ms') | $(grep -a '^== ' "$o" | tail -1 | cut -c1-90)" | tee -a "$R/dc-soak.txt"
        [ -z "$why" ] || stop "soak $lab: $o"
    }
    for k in 1 2 3 4; do
        soak "second-$k" env ZS_SL_SRC="$PL" ZS_SN_SRC="$PN" ZS_PL_SRC="$PL" ZS_PN_SRC="$PN" ZS_ON_WORDS="" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 bash "$K/zs114.sh" soak448 SW
    done
    for m in p r; do
        soak "third-$m" env ZA_NOKEYS=1 ZA_SECS=600 ZA_GAME_DIR="$T3DIR" ZA_SAVE_SRC="$HOME/bc5-data/saves/fn439-mode-$m/$(basename "$T3DIR")" \
            ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="$T3W" bash "$K/za114.sh" soak448 "SW"
    done
    say "soak: $(grep -c ': clean' "$R/dc-soak.txt") of 6 clean; the table is $R/dc-soak.txt"
fi
# ---- 5. last: the backend's unit tests with the changed direct.cpp (its own CMake settings, warnings as errors) ----
# The host toolchain's env.sh puts cmake, ninja and the compiler on the path (tools/scripts/bc5-toolchain.sh); the
# verdict is a line of its own and does not undo the smokes.
T=$X/d/betest; TESTS="not run"
if [ ! -r "$TC/env.sh" ]; then
    TESTS="NOT RUN: no $TC/env.sh (the host toolchain)"
elif ! rm -rf "$T" || ! cp -a "$BT" "$T" || ! cp "$D/be/src/direct.cpp" "$T/src/direct.cpp" \
    || { [ -f "$D/be/src/indirect_check.cpp" ] && ! { cp "$D/be/src/indirect_check.cpp" "$T/src/" && cp "$D/be/include/bc5/indirect_check.hpp" "$T/include/bc5/" && cp "$D/betest/indirect_check_test.cpp" "$T/tests/"; }; }; then
    TESTS="NOT RUN: the copy of the backend export failed"
else
    rm -rf "$T/build"
    # exp 0448: headers and tests a cut adds to the backend (be/include/bc5, betest/) join the copy; a new test is named in the list
    cp "$D"/be/include/bc5/*.hpp "$T/include/bc5/" 2> /dev/null
    for tf in "$D"/betest/*_test.cpp; do
        [ -f "$tf" ] || continue
        b=$(basename "$tf"); cp "$tf" "$T/tests/$b"
        grep -q "tests/$b" "$T/CMakeLists.txt" || sed -i "s#tests/placeholder_test.cpp#tests/placeholder_test.cpp tests/$b#" "$T/CMakeLists.txt"
    done
    ( set +u; . "$TC/env.sh"
      command -v cmake > /dev/null || exit 4
      cmake -S "$T" -B "$T/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBC5_BUILD_TESTS=ON > "$T/configure.out" 2>&1 || exit 2
      nice -n 19 cmake --build "$T/build" --target bc5_backend_tests > "$T/build.out" 2>&1 || exit 3
      "$T/build/bc5_backend_tests" > "$T/tests.out" 2>&1 ) > "$R/dc-betest.out" 2>&1
    rc=$?
    case $rc in
        0) TESTS="PASSED: $(tail -1 "$T/tests.out" | cut -c1-120)" ;;
        2) TESTS="NOT RUN: configure failed ($(tail -1 "$T/configure.out" | cut -c1-120))" ;;
        3) TESTS="NOT RUN: the test build failed ($(grep -a 'error' "$T/build.out" | head -1 | cut -c1-160))" ;;
        4) TESTS="NOT RUN: no cmake after sourcing $TC/env.sh" ;;
        *) TESTS="FAILED (exit $rc): $(tail -2 "$T/tests.out" 2> /dev/null | tr '\n' ' ' | cut -c1-200)" ;;
    esac
fi
echo "backend unit tests: $TESTS" | tee "$R/dc-betest-verdict.txt"
say "end"
cat "$R/dc-smoke.txt"; cat "$R/dc-sizes.txt"
grep -a 'words ' "$R/dc-build.out" 2> /dev/null | cut -c1-400
case $TESTS in PASSED*) exit 0 ;; *) exit 2 ;; esac
