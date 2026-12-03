#!/usr/bin/env bash
# BC5 exp 0439 (tag sf439): the shared-tree marks fixes as one box-side unit, after the top session has read the kit:
# prepsf439.sh -> the build into d2/privsf (boxsf439.sh, the shared state pinned by BASE_PINS) -> the bake checks again,
# on stock: the first title (lean S C C S, one normal), the second (a warming run, lean S C C S, one normal; RT on as
# its save copy has it, the 60-fps mode), the third in Performance, Quality and Ray Tracing (lean S C C S each with the
# kit's stock words as ck0439t3 ran them, one normal each). From each normal run: the sf439 census lines (empty-mark
# replays by cause; "chain posts of GPU-run buffers" should be 0) and the main pass size. A GPU line ends it (R55).
#   BASE_PINS="<the live shared state, as box439b3.sh's shared() prints it>" bash sfchain439.sh
# Run: systemd-run --user --unit=x439sf --collect -p RuntimeMaxSec=14400 --working-directory=$HOME/bc5-work/exp0439/k439 \
#        --setenv=BASE_PINS="..." bash -c "bash $HOME/bc5-work/exp0439/sf439/sfchain439.sh > $HOME/bc5-work/exp0439/k439/raw/sfchain.out 2>&1"
set -u
X=$HOME/bc5-work/exp0439; K=$X/k439; F=$X/sf439; D=$X/d2sf; P=$X/d2/privsf; L=$HOME/bc5-work/BOX-LOCK
: "${BASE_PINS:?the live shared state, as the shared function of box439b3.sh prints it}"  # 11-28: no apostrophe here (inside "${X:?...}" a ' opens a quote that swallowed the next lines)
cd "$K" || exit 1
trap 'grep -q "^exp0439 " "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
say() { echo "sfchain: $(date '+%F %T') $*"; }
r55() { [ "$(gk)" = 0 ] || { say "a GPU line: stop (R55)"; exit 1; }; }
census() { # <capture dir>: the census lines of a normal run
    local f; f=$(ls "$1"/gc/direct.log* 2> /dev/null | head -1); [ -n "$f" ] || { echo "   no journal in $1"; return; }
    zstdcat -f "$f" | grep -a "^sf439" | tail -4 | cut -c1-300 | sed 's/^/   /'
    echo "   failed-submission replays $(zstdcat -f "$f" | grep -ac 'replayed in full after a failed submission'); sf439 fence ends $(zstdcat -f "$f" | grep -ac 'tag sf439): submit')"
}
declare -F say gk r55 census > /dev/null || { echo "sfchain439.sh: its own functions are not defined (LESSONS R84): refused"; exit 1; }
say "start; boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8)"
r55
bash "$F/prepsf439.sh" > raw/sfchain-prep.out 2>&1 || { say "prep failed"; tail -4 raw/sfchain-prep.out; exit 1; }
NEW_PINS=$(sed -n 's/^NEW_PINS="\(.*\)"$/\1/p' raw/sfchain-prep.out); BE_PINS=$(sed -n 's/^BE_PINS="\(.*\)"$/\1/p' raw/sfchain-prep.out)
say "prep: $(grep -a '^unit ' raw/sfchain-prep.out)"
( cd "$D" && BASE_PINS="$BASE_PINS" NEW_PINS="$NEW_PINS" BE_PINS="$BE_PINS" UNITS_BE="src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp" B2_HOST=1 \
    EXTRA_GAINED="BC5_0439_SF_GUARD BC5_0439_SF_FENCE" E_DIR=$P bash "$D/boxsf439.sh" ) > raw/sfchain-build.out 2>&1 || { say "build failed"; tail -8 raw/sfchain-build.out; exit 1; }
grep -aq 'shared after: .*unchanged' raw/sfchain-build.out || { say "the shared state changed during the build: stop"; exit 1; }
cp raw/sfchain-build.out cs-buildsf.txt # slot439cs.sh's "build already made" check reads cs-build<priv>.txt
say "build: $(grep -a 'words \|^private' raw/sfchain-build.out | tr '\n' ';' | cut -c1-400)"
# the first title
ZA_PL_SRC=$P/lean/kyty_emulator ZA_PN_SRC=$P/normal/kyty_emulator bash za114.sh sf "SL PL PL SL PN" > raw/sf-first.out 2>&1
say "first title (S shared, P privsf):"; grep -a "^== \|flips/s" raw/sf-first.out | cut -c1-220
census "$(ls -td "$HOME"/bc5-data/captures/play-* | head -1)" # PN5 is the series' last run: its capture is the newest
r55
# the second title: a warming run (the cache copy is kept; zs114 makes it only when it is absent), then S C C S, then the normal
ZS_PL_SRC=$P/lean/kyty_emulator ZS_PN_SRC=$P/normal/kyty_emulator ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 \
    bash zs114.sh sf SL SL PL PL SL PN1 > raw/sf-second.out 2>&1
say "second title (the first SL warms the cache):"; grep -a "^== \|flips/s" raw/sf-second.out | cut -c1-220
for r in $(ls -td "$X"/zs114/runs/zs-* | head -6); do echo "   $(basename "$r"): dropped $(grep -a dropped "$r/play-pkg-mount.log" 2> /dev/null | grep -o "dropped [0-9]*" | awk '{s+=$2} END{printf "%.1f GB", s/1e9}')"; done
census "$(ls -td "$HOME"/bc5-data/captures/play-* | head -1)"
r55
# the contrast the census is for: the same normal run with claim 4's fix off (expected: "chain posts of GPU-run
# buffers" near the 23-31 per 10 s of the priv113 census; with the fix on, 0)
ZS_EXTRA="BC5_0439_SF_GUARD=0" ZS_PN_SRC=$P/normal/kyty_emulator ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 bash zs114.sh sf PN1 > raw/sf-second-guard0.out 2>&1
say "second title, privsf normal with BC5_0439_SF_GUARD=0:"; grep -a "^== \|flips/s" raw/sf-second-guard0.out | cut -c1-220
census "$(ls -td "$HOME"/bc5-data/captures/play-* | head -1)"
r55
# the third title, three modes
for m in p q r; do
    for a in s c c s; do
        if [ "$a" = s ]; then ZLB_MODE=$m ZLB_LB=$HOME/bc5-work/kytyplus-build-lean/src/kyty_emulator bash zlb439.sh stock sf "s$m" 1; else ZLB_MODE=$m ZLB_LB=$P/lean/kyty_emulator bash zlb439.sh stock sf "c$m" 1; fi
    done > "raw/sf-third-$m.out" 2>&1
    say "third, mode $m (graphics save fn439-mode-$m):"; grep -a "^raw/mh\|GPU lines [1-9]" "raw/sf-third-$m.out" | cut -c1-220
    r55
    LS_MODE=$m LS_TL=0 LS_ADD="" SESS_ARMS=U:24 LS_PRIV=sf LS_STOCK=1 SESS_TAG=sf$m bash zsess439.sh > "raw/sf-third-n$m.out" 2>&1
    R=$(ls -td "$X"/runs/*-csQTsf | head -1); C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}')
    say "   privsf normal, mode $m: $(tail -2 "raw/sf-third-n$m.out" | tr '\n' ' ' | cut -c1-160); faults $(grep -ac 'GPU FAULT' "$R/play-last.log" 2> /dev/null)"
    census "$C"
    r55
done
say "end; GPU lines $(gk)"
