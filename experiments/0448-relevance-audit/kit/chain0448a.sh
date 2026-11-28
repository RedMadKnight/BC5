#!/usr/bin/env bash
# BC5 exp 0448, the "no behaviour change" bake, cut 1, as one box-side unit: prep0448a.sh -> the build into
# ~/bc5-work/exp0448/d/priv448a (exp 0439's build script as a one-line copy; the shared state pinned by BASE_PINS and
# checked unchanged after) -> the backend's unit tests with the changed direct.cpp -> the switch-word counts and the
# binaries' sizes before and after -> one smoke per title in lean and in normal on stock, through exp 0439's runners.
# Nothing shared is written; everything is under ~/bc5-work/exp0448 (and the runners' own run directories).
#   BASE_PINS="<the shared state now, as box439b3.sh's shared() prints it>" [G448=abc] bash chain0448a.sh
# Each step's output in raw/dc-<step>.out; the first failing step ends the chain; a GPU kernel line ends it (R55).
# A smoke passes when every run of it ends with exit 0, no fault record is added and no GPU kernel line appears.
# Run: systemd-run --user --unit=x448dc --collect -p RuntimeMaxSec=14400 --working-directory=$HOME/bc5-work/exp0448 \
#        --setenv=BASE_PINS="..." bash $HOME/bc5-work/exp0448/chain0448a.sh
set -u
export LC_ALL=C LANGUAGE=C
X=$HOME/bc5-work/exp0448; D=$X/dc; E=$X/d/priv448a; R=$X/raw; K=$HOME/bc5-work/exp0439/k439; B39=$HOME/bc5-work/exp0439/bake
L=$HOME/bc5-work/BOX-LOCK; W=$HOME/bc5-work; BT=$W/d19/export/backend; FAULTS=$HOME/bc5-data/captures/faults
: "${BASE_PINS:?the shared state now (box439b3.sh's shared() line)}"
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
say "start: boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8), stock, groups ${G448:-abc}, $FREE GB free"
# ---- 1. the inputs ----
G448=${G448:-abc} bash "$X/prep0448a.sh" > "$R/dc-prep.out" 2>&1 || { tail -5 "$R/dc-prep.out"; stop "prep"; }
grep -a ' -> ' "$R/dc-prep.out"
NEW_PINS=$(sed -n 's/^NEW_PINS="\(.*\)"$/\1/p' "$R/dc-prep.out"); BE_PINS=$(sed -n 's/^BE_PINS="\(.*\)"$/\1/p' "$R/dc-prep.out")
EXPECT_LOST=$(sed -n 's/^EXPECT_LOST="\(.*\)"$/\1/p' "$R/dc-prep.out")
[ -n "$NEW_PINS" ] && [ -n "$BE_PINS" ] || stop "prep printed no pins"
# ---- 2. the build (CPU only; exp 0439's script refuses while the box is busy) ----
( cd "$D" && BASE_PINS="$BASE_PINS" NEW_PINS="$NEW_PINS" BE_PINS="$BE_PINS" EXPECT_LOST="$EXPECT_LOST" B2_HOST=1 \
    UNITS_BE="src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp" EXTRA_KY="src/libs/audio.cpp src/libs/libNpCppWebApi.cpp" \
    E_DIR="$E" bash "$D/box0448.sh" ) > "$R/dc-build.out" 2>&1 || { grep -a 'STOP\|error:' "$R/dc-build.out" | head -12; stop "build: $R/dc-build.out"; }
grep -a 'words \|^private\|shared after\|^reference\|build rc' "$R/dc-build.out" | cut -c1-400
grep -aq 'shared after: .*unchanged' "$R/dc-build.out" || stop "the shared state changed during the build"
PL=$E/lean/kyty_emulator; PN=$E/normal/kyty_emulator
[ -x "$PL" ] && [ -x "$PN" ] || stop "no private binaries in $E"
# ---- 3. sizes: the file and its text section, shared against private ----
{ echo "# exp 0448 dead-code bake, groups ${G448:-abc}: build | file bytes | text bytes | md5"
  for v in lean normal; do
      s=$W/kytyplus-build$([ $v = lean ] && echo -lean)/src/kyty_emulator; p=$E/$v/kyty_emulator
      echo "shared $v | $(stat -c %s "$s") | $(size "$s" 2> /dev/null | awk 'NR==2 {print $1}') | $(m8 "$s")"
      echo "private $v | $(stat -c %s "$p") | $(size "$p" 2> /dev/null | awk 'NR==2 {print $1}') | $(m8 "$p")"
  done; } | tee "$R/dc-sizes.txt"
# ---- 4. the backend's unit tests with the changed direct.cpp (its own CMake settings, warnings as errors) ----
T=$X/d/betest; rm -rf "$T"; cp -a "$BT" "$T" || stop "copy the backend export"
cp "$D/be/src/direct.cpp" "$T/src/direct.cpp" || stop "direct.cpp into the test copy"
( export PATH=$HOME/bc5-toolchain/bin:$PATH
  cmake -S "$T" -B "$T/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBC5_BUILD_TESTS=ON > "$T/configure.out" 2>&1 || exit 2
  nice -n 19 cmake --build "$T/build" --target bc5_backend_tests > "$T/build.out" 2>&1 || exit 3
  "$T/build/bc5_backend_tests" > "$T/tests.out" 2>&1; rc=$?; tail -3 "$T/tests.out"; echo "tests rc $rc"; exit $rc ) > "$R/dc-betest.out" 2>&1     || { tail -8 "$R/dc-betest.out"; grep -a 'error' "$T/build.out" 2> /dev/null | head -10; stop "the backend tests (configure 2, build 3, else the tests' own exit code)"; }
tail -4 "$R/dc-betest.out"
# ---- 5. one smoke per title, lean and normal, on stock ----
LASTMIN=""
own_minute() { while [ "$(date +%H%M)" = "$LASTMIN" ]; do sleep 2; done; LASTMIN=$(date +%H%M); } # the runners name a run by the minute
judge() { # <label> <output> <faults before> <gpu lines before>
    local why=""
    [ "$(gk)" = "$4" ] || why="$why a GPU kernel line;"
    [ "$(nf)" = "$3" ] || why="$why a fault record $(ls -1t "$FAULTS" | head -1);"
    grep -aq "^== " "$2" || why="$why no run line;"
    grep -a "^== " "$2" | grep -qv "exit 0" && why="$why a run that did not end with exit 0 ($(grep -a "^== " "$2" | grep -v "exit 0" | head -1 | cut -c1-80));"
    if [ -z "$why" ]; then echo "smoke $1: clean ($(grep -a 'flips/s' "$2" | head -1 | cut -c1-60))"; else echo "smoke $1: NOT clean:$why"; return 1; fi
}
smoke() { # <label> <command ...>: runs it with the S slots on the private binaries, then judges
    local lab=$1 f0 g0; shift
    own_minute; f0=$(nf); g0=$(gk)
    "$@" > "$R/dc-smoke-$lab.out" 2>&1
    local line rc
    line=$(judge "$lab" "$R/dc-smoke-$lab.out" "$f0" "$g0"); rc=$?
    echo "$line" | tee -a "$R/dc-smoke.txt"
    [ "$rc" = 0 ] || stop "smoke $lab: $R/dc-smoke-$lab.out"
    [ "$(gk)" = 0 ] || stop "a GPU kernel line after smoke $lab (R55)"
}
: > "$R/dc-smoke.txt"
echo "# private lean $(m8 "$PL"), normal $(m8 "$PN"); boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8); stock" >> "$R/dc-smoke.txt"
# the first title: its route; no mode menu (its 60-fps cap; the timestamp scale as its configuration has it)
smoke first env ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="" bash "$K/za114.sh" dc448 "SW NW"
# the second title: its route from the package, RT on as its save copy has it, the 60-fps mode
smoke second env ZS_SL_SRC="$PL" ZS_SN_SRC="$PN" ZS_PL_SRC="$PL" ZS_PN_SRC="$PN" ZS_ON_WORDS="" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 \
    bash "$K/zs114.sh" dc448 SW NW
# the third title: Performance, a title start from the mode's save copy, with the kit's stock words
smoke third-performance env ZA_NOKEYS=1 ZA_SECS=180 ZA_GAME_DIR="$T3DIR" ZA_SAVE_SRC="$HOME/bc5-data/saves/fn439-mode-p/$(basename "$T3DIR")" \
    ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="$T3W" bash "$K/za114.sh" dc448 "SW NW"
say "end: $(grep -c ': clean' "$R/dc-smoke.txt") of 3 smokes clean; GPU lines $(gk)"
cat "$R/dc-smoke.txt"; cat "$R/dc-sizes.txt"
grep -a 'words ' "$R/dc-build.out" | cut -c1-400
