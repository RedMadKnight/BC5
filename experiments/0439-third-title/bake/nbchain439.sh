#!/usr/bin/env bash
# BC5 exp 0439, the next bake 0439n in one box-side unit (the top session's GO; on the live tree, bake 0439t withdrawn 11-28;
# no swap needed first): cknb439.sh onoff (shared binaries) -> the verdict (a STOP ends here) -> prepnb439.sh -> the build into
# d2/priv439n (box439b3.sh, the shared state pinned by BASE_PINS) -> cknb439.sh accept. Each step's output in
# k439/raw/nbchain-<step>.out; the first failing step ends the chain; a GPU line ends it (R55, inside the runners).
#   BASE_PINS="<the live shared state, as box439b3.sh's shared() prints it>" bash nbchain439.sh
# Run: systemd-run --user --unit=x439nb --collect -p RuntimeMaxSec=21600 --working-directory=$HOME/bc5-work/exp0439/k439 \
#        --setenv=BASE_PINS="..." bash $HOME/bc5-work/exp0439/bake/nbchain439.sh
set -u
X=$HOME/bc5-work/exp0439; K=$X/k439; B=$X/bake; D=$X/d2nb; L=$HOME/bc5-work/BOX-LOCK
: "${BASE_PINS:?the live shared state, as box439b3.sh's shared() prints it}"
cd "$K" || exit 1
# the runners clear their own lock lines; this unit clears an exp0439 line it may leave on any way out
trap 'grep -q "^exp0439 " "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
say() { echo "nbchain: $(date '+%F %T') $*"; }
say "start; boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8); BASE_PINS $BASE_PINS"
bash "$B/cknb439.sh" onoff > raw/nbchain-onoff.out 2>&1; r=$?
say "onoff rc $r"; tail -6 raw/nbchain-onoff.out
grep -aq '^STOP' raw/nb-verdict.txt 2> /dev/null && { say "the verdict says STOP: no build"; exit 1; }
[ "$r" = 0 ] || { say "onoff did not finish: no build"; exit 1; }
bash "$B/prepnb439.sh" > raw/nbchain-prep.out 2>&1 || { say "prep failed"; tail -4 raw/nbchain-prep.out; exit 1; }
NEW_PINS=$(sed -n 's/^NEW_PINS="\(.*\)"$/\1/p' raw/nbchain-prep.out); BE_PINS=$(sed -n 's/^BE_PINS="\(.*\)"$/\1/p' raw/nbchain-prep.out)
[ -n "$NEW_PINS" ] && [ -n "$BE_PINS" ] || { say "prep printed no pins"; exit 1; }
say "prep: $(grep -a ' -> ' raw/nbchain-prep.out | tr '\n' ';')"
( cd "$D" && BASE_PINS="$BASE_PINS" NEW_PINS="$NEW_PINS" BE_PINS="$BE_PINS" UNITS_BE="src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp" B2_HOST=1 \
    EXTRA_KY=src/graphics/presentation/settingsOverlay.cpp EXTRA_GAINED=BC5_0439_PIECE_WAITS E_DIR=$X/d2/priv439n \
    bash "$X/d2/box439b3.sh" ) > raw/nbchain-build.out 2>&1 || { say "build failed"; tail -6 raw/nbchain-build.out; exit 1; }
say "build: $(grep -a 'words \|^private\|shared after' raw/nbchain-build.out | tr '\n' ';' | cut -c1-400)"
grep -aq 'shared after: .*unchanged' raw/nbchain-build.out || { say "the shared state changed during the build: stop"; exit 1; }
bash "$B/cknb439.sh" accept > raw/nbchain-accept.out 2>&1; r=$?
say "accept rc $r"; grep -a "^third\|^first\|^second\|^== \|flips/s\|idgrep\|shots:" raw/nbchain-accept.out | cut -c1-220
say "end"
