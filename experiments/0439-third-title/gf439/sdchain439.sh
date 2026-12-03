#!/usr/bin/env bash
# BC5 exp 0439 (tag sd439, 11-29; the top session's order): the A/B of the one-second frames after a promotion. The
# question: does gf439's process-wide soft-dirty clear make each frame cost about a second (each first CPU write to a
# write-protected page fires amdgpu's userptr notifier, and a promoted view is one multi-GiB userptr buffer)?
#   build: the arming form (mkgf439.py, with sd439's two words) into d2/privsd, the shared state pinned by BASE_PINS
#   runs (privsd NORMAL, the frame profile and the journal; stock module; every run its own black box and sampler):
#     the second title (NAS, slot 4, RT on, 300 s, the route's keys): A then B, the promotion asked at 200 s
#     the third title (Performance, the plain path, 120 s, no keys): A then B, the promotion asked at 20 s
#   A: BC5_0439_GF_PROMOTE_AT=<t> (soft-dirty cleared at the start, the detector on)
#   B: the same plus BC5_0439_GF_NOCLEAR=1 (no clear, no detector): the same promotion without the write protection
#   both with BC5_0439_REPLAY_HOST_ONLY=1, as x439gf's normal runs
# Per run: the frame time before and after the promotion (median ms since the last flip, mean sync, mean outside), the
# sampler's windows (sp439.sh: per-thread CPU, faults, wait channels), and the kernel counter's lines for the run's time if
# kinv439.sh (root, the top) writes raw/sd-kinv.txt. A GPU kernel line ends the unit (R55).
# Run: systemd-run --user --unit=x439sd --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 \
#        --setenv=BASE_PINS="..." bash -c "bash $HOME/bc5-work/exp0439/gf439/sdchain439.sh > $HOME/bc5-work/exp0439/k439/raw/sdchain.out 2>&1"
# The stack run (11-29, no build): SD_NOBUILD=1 SD_RUNS=second-A SP_STACKS=20 (eu-stack samples in each sampler window).
set -u
X=$HOME/bc5-work/exp0439; K=$X/k439; F=$X/gf439; D=$X/d2sd; P=$X/d2/privsd; L=$HOME/bc5-work/BOX-LOCK
OWN="BC5_0439_PIECE_WAITS BC5_0439_FIRST_WRITE BC5_0439_GF_WIDE BC5_0439_K1R_FORCED BC5_0439_GF_NOCLEAR BC5_0439_GF_PROMOTE_AT BC5_0439_GF_SORTED" # the words this build adds
: "${BASE_PINS:?the live shared state as the shared function of box439b3.sh prints it}"  # no apostrophe in this word (LESSONS R84)
cd "$K" || exit 1
trap 'grep -q "^exp0439 " "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
say() { echo "sdchain: $(date '+%F %T') $*"; }
r55() { [ "$(gk)" = 0 ] || { say "a GPU line: stop (R55)"; exit 1; }; }
fp() { # <direct.log> <promotion s>: the frame time before and after the promotion
    zstdcat -f "$1" | grep -a "^frame profile: t " | awk -v T="$2" '{
        t = $4 + 0; ms = $6 + 0; sy = $0; sub(/.*\(sync /, "", sy); sy += 0; o = $0; sub(/.*outside /, "", o); o += 0
        if (t > 5 && t < T) { b[++nb] = ms; bs += sy; bo += o } else if (t >= T + 5) { a[++na] = ms; as += sy; ao += o }
    } function med(x, n,   i, j, v) { for (i = 2; i <= n; i++) { v = x[i]; for (j = i - 1; j >= 1 && x[j] > v; j--) x[j + 1] = x[j]; x[j + 1] = v } return n ? x[int((n + 1) / 2)] : 0 }
    END { printf "before %d frames: median %.1f ms, sync %.1f, outside %.1f | after %d frames: median %.1f ms, sync %.1f, outside %.1f",
          nb, med(b, nb), nb ? bs / nb : 0, nb ? bo / nb : 0, na, med(a, na), na ? as / na : 0, na ? ao / na : 0 }'
}
run() { # <tag> <promotion s> <sampler times> <command...>
    local t=$1 T=$2 S=$3 c f k0 k1; shift 3
    mkdir -p "raw/sd-bb-$t"
    BB_PARENT=$$ setsid bash "$K/bb439.sh" "raw/sd-bb-$t" > /dev/null 2>&1 & local b=$!
    bash "$K/sp439.sh" "raw/sd-$t-sp.txt" $S & local s=$!
    k0=$(date +%T)
    "$@" > "raw/sd-$t.out" 2>&1
    k1=$(date +%T)
    kill "$b" 2> /dev/null; wait "$s" 2> /dev/null; sleep 1
    c=$(ls -td "$HOME"/bc5-data/captures/play-* | head -1); f=$(ls "$c"/gc/direct.log* 2> /dev/null | head -1)
    say "$t ($k0-$k1): $(grep -a 'flips/s' "raw/sd-$t.out" | sed 's/.*flips/flips/' | cut -c1-100)"
    [ -n "$f" ] && echo "   frames: $(fp "$f" "$T")"
    [ -n "$f" ] && zstdcat -f "$f" | grep -a "^gf439 (sd439)\|^gf439: PROMOTED\|^gf439: t .*GPU-FIRST" | head -4 | cut -c1-200 | sed 's/^/   /'
    grep -ah "tag gf439" "raw/sd-$t.out" | sort -u | head -4 | cut -c1-200 | sed 's/^/   /'
    sed 's/^/   /' "raw/sd-$t-sp.txt" | grep -a "== window\|all threads\|kyty\|bc5\|game\|main" | head -40 | cut -c1-220
    [ "${SP_STACKS:-0}" -gt 0 ] && grep -a "== window\|^   stacks\|^   -- \|^      *[0-9][0-9]* " "raw/sd-$t-sp.txt" | head -120 | cut -c1-600 | sed 's/^/   /'
    [ -s raw/sd-kinv.txt ] && awk -v a="$k0" -v z="$k1" '$1 >= a && $1 <= z' raw/sd-kinv.txt | sed -n '1p;$p' | cut -c1-260 | sed 's/^/   kernel: /'
}
want() { case " ${SD_RUNS:-second-A second-B third-A third-B} " in *" $1 "*) return 0 ;; esac; return 1; } # SD_RUNS: which runs (default all four)
declare -F gk say r55 fp run want > /dev/null || { echo "sdchain439.sh: its own functions are not defined (LESSONS R84): refused"; exit 1; }
say "start; boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8); compute_pin $(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null || echo absent)"
r55
[ -s raw/sd-kinv.txt ] && say "kernel counter: $(head -2 raw/sd-kinv.txt | tr '\n' ';' | cut -c1-300)" || say "no kernel counter (raw/sd-kinv.txt): the sampler alone"
if [ "${SD_NOBUILD:-0}" = 1 ]; then # 11-29: SD_NOBUILD=1 runs the privsd build already there (the stack run)
    [ -x "$P/normal/kyty_emulator" ] || { say "SD_NOBUILD=1 and no $P/normal/kyty_emulator"; exit 1; }
else
    GF_D=$D bash "$F/prepgf439.sh" > raw/sdchain-prep.out 2>&1 || { say "prep failed"; tail -4 raw/sdchain-prep.out; exit 1; }
    grep -aq "sd439" "$D/new/bc5LleAgc.cpp" || { say "the unit has no sd439 words: stop"; exit 1; }
    NEW_PINS=$(sed -n 's/^NEW_PINS="\(.*\)"$/\1/p' raw/sdchain-prep.out); BE_PINS=$(sed -n 's/^BE_PINS="\(.*\)"$/\1/p' raw/sdchain-prep.out)
    say "prep: $(grep -a ' -> ' raw/sdchain-prep.out | tr '\n' ';')"
    ( cd "$D" && BASE_PINS="$BASE_PINS" NEW_PINS="$NEW_PINS" BE_PINS="$BE_PINS" UNITS_BE="src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp" B2_HOST=1 \
        EXTRA_KY="src/graphics/presentation/settingsOverlay.cpp src/libs/audio.cpp src/libs/libNpCppWebApi.cpp" EXTRA_GAINED="$OWN" E_DIR=$P \
        bash "$D/boxgf439.sh" ) > raw/sdchain-build.out 2>&1 || { say "build failed"; grep -a "error\|STOP" raw/sdchain-build.out | head -12; exit 1; }
    grep -aq 'shared after: .*unchanged' raw/sdchain-build.out || { say "the shared state changed during the build: stop"; exit 1; }
    # sl439b (11-29, the top): the words each private binary gained over the shared one are exactly this build's own (a
    # stale shared object, or a tree unit not compiled, shows as a word gained or lost)
    for v in normal lean; do
        g=$(grep -a "^$v [0-9a-f]\{8\}: words" raw/sdchain-build.out | sed -n 's/.*+\[\(.*\)\] -\[.*/\1/p' | tr ' ' '\n' | grep . | LC_ALL=C sort | tr '\n' ' ')
        [ "$g" = "$(printf '%s\n' $OWN | LC_ALL=C sort | tr '\n' ' ')" ] || { say "$v gained [$g], not exactly [$OWN]: stop"; exit 1; }
    done
    say "gained words: exactly the build's own, normal and lean"
fi
PN=$P/normal/kyty_emulator
say "build: privsd normal $(md5sum < "$PN" | cut -c1-8), lean $(md5sum < "$P/lean/kyty_emulator" | cut -c1-8)"
H="BC5_0439_REPLAY_HOST_ONLY=1"
say "1. the second title (slot 4, RT on, 300 s, the promotion at 200 s)"
ZS="ZS_SECS=300 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=210"
want second-A && run second-A 200 "25 120 230" env $ZS ZS_SN_SRC="$PN" ZS_ON_WORDS="$H BC5_0439_GF_PROMOTE_AT=200" bash zs114.sh sd NW; r55
want second-B && run second-B 200 "120 230 285" env $ZS ZS_SN_SRC="$PN" ZS_ON_WORDS="$H BC5_0439_GF_PROMOTE_AT=200 BC5_0439_GF_NOCLEAR=1" bash zs114.sh sd NW; r55
# 11-29 (tag sl439): the sorted lookups on and off in one build, the same 300-s route, no promotion asked (a fast window at 25 s)
want second-S1 && run second-S1 0 "25 120 230" env $ZS ZS_SN_SRC="$PN" ZS_ON_WORDS="$H" bash zs114.sh sd NW; r55
want second-S0 && run second-S0 0 "25 120 230" env $ZS ZS_SN_SRC="$PN" ZS_ON_WORDS="$H BC5_0439_GF_SORTED=0" bash zs114.sh sd NW; r55
say "2. the third title (Performance, the plain path, 120 s, the promotion at 20 s)"
GD=$(cat "$X/t3-game-dir.txt"); SV=$HOME/bc5-data/saves/fn439-mode-p/$(basename "$GD")
want third-A && run third-A 20 "15 50 110" env ZA_PLAIN=1 ZA_NOKEYS=1 ZA_SECS=120 ZA_GAME_DIR="$GD" ZA_SAVE_SRC="$SV" ZA_SN_SRC="$PN" ZA_ON_WORDS="$H BC5_0439_GF_PROMOTE_AT=20" bash za114.sh sd NW; r55
want third-B && run third-B 20 "15 50 110" env ZA_PLAIN=1 ZA_NOKEYS=1 ZA_SECS=120 ZA_GAME_DIR="$GD" ZA_SAVE_SRC="$SV" ZA_SN_SRC="$PN" ZA_ON_WORDS="$H BC5_0439_GF_PROMOTE_AT=20 BC5_0439_GF_NOCLEAR=1" bash za114.sh sd NW; r55
say "end; GPU lines $(gk)"
