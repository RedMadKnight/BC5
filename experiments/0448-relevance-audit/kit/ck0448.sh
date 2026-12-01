#!/usr/bin/env bash
# BC5 exp 0448, group E of the relevance audit: one box-side unit, stock kernel, shared binaries, no build.
# It answers by counts and on/off runs which host-side bounds, guards and duplicates still do anything. It runs AFTER
# exp 0439's 0439n chain and does not repeat that chain's runs: the on/off of the three keyed words (AMM_PRT,
# GPU_CHECK_PRODUCT, SHADOW_LABELS), of EAGER_GPU_WRITE / PASS_CONTEXT_CONTROL and of PIECE_WAITS are cknb439.sh's.
# The runners are exp 0439's (k439/za114.sh for the first and third titles, k439/zs114.sh for the second): each run in
# its own working directory with read-only save copies, the box lock line per run, a GPU kernel line ends the series (R55).
#   bash ck0448.sh census   normal builds, counts only: the first title's route, the second title's route (RT on, as its
#                           save copy has it), the third title in Performance and in Ray Tracing. Per run: soft-CP
#                           timeouts by marks and by buffer kind; the replays in full after a failed submission, by
#                           kind; submissions FAILED, REFUSED or timed out; how often each host bound or retry left a
#                           line. (Bake 0439t is withdrawn: no run with the replay rule's word.)
#   bash ck0448.sh counts   the count modes of the two guards, only for a word the 0439n verdict did NOT turn off for
#                           every title (raw/nb-verdict.txt of exp 0439): the second title, normal, RT on, with
#                           BC5_DIRECT_SHADOW_LABELS=count and/or BC5_DIRECT_GPU_CHECK_PRODUCT=count.
#   bash ck0448.sh pack     BC5_DIRECT_CS_PREFIX=0 BC5_DIRECT_DMA_SYNC_LABEL=0 as ONE arm against a control, lean,
#                           order control / pack / pack / control, three titles (the third in Performance); then one
#                           normal run per title with the pack. Different -> bisect by hand: `ck0448.sh one <WORD>=0`.
#   bash ck0448.sh one <WORD>=<value>   the same four lean runs and the normal run for one word (the bisect step)
#   bash ck0448.sh all      census, counts, pack; the first failing step or GPU line ends the unit
#   bash ck0448.sh flip     a LATER arm, never part of `all` (the top session's word of 11-27): BC5_DIRECT_FLIP_DEFER
#                           the other way round on each title. The launchers decide that word themselves (the run
#                           environment sets it to 1, the package launcher unsets it), so the arm runs through derived
#                           copies made here, never the maintainer's files: for the first and third titles a copy of
#                           the run environment with that one line =0 (handed over as BC5_RUN_ENV); for the second
#                           title a copy of the package launcher with its one unset line made a no-op, read by a copy
#                           of zs114.sh that names that base. Each copy is refused unless exactly the expected lines
#                           differ and it parses. Lean control / arm / arm / control per title; flips/s only: whether
#                           the second title's menu glyphs survive a deferred flip (exps 0080, 0081, 0171) is for eyes.
# Output: ~/bc5-work/exp0448/raw/<step>-*.out and raw/e448-table.txt (every row names the title, its graphics mode,
# the build's md5 and the boot). Nothing is written outside ~/bc5-work/exp0448, the runners' own run directories and
# the lock file. E448_DRY=1: the runners build their run directories and start nothing.
# Run: systemd-run --user --unit=x448e --collect -p RuntimeMaxSec=18000 --working-directory=$HOME/bc5-work/exp0448 \
#        bash $HOME/bc5-work/exp0448/ck0448.sh all
set -u
X=$HOME/bc5-work/exp0448; K=$HOME/bc5-work/exp0439/k439; B=$HOME/bc5-work/exp0439/bake; L=$HOME/bc5-work/BOX-LOCK
R=$X/raw; T=$R/e448-table.txt
SL=${E448_LEAN:-$HOME/bc5-work/kytyplus-build-lean/src/kyty_emulator}
SN=${E448_NORMAL:-$HOME/bc5-work/kytyplus-build/src/kyty_emulator}
PACK="BC5_DIRECT_CS_PREFIX=0 BC5_DIRECT_DMA_SYNC_LABEL=0"
DRY=${E448_DRY:-0}
say() { echo "ck0448: $(date '+%F %T') $*"; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
boot() { journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8; }
m8() { md5sum < "$1" | cut -c1-8; }

mkdir -p "$R" || exit 1
cd "$K" || { echo "ck0448: no $K (exp 0439's kit with za114.sh and zs114.sh)"; exit 1; }
# one copy of this unit at a time: an flock on its own file, taken atomically and gone with the process
exec 9> "$X/unit.lock" || exit 1
flock -n 9 || { echo "ck0448: another copy holds $X/unit.lock"; exit 1; }
# the runners write and clear the box lock line per run; a line one of them leaves (a kill) is cleared on every way out
trap 'grep -qE "za114|zs114" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT

# ---- refusals, before anything starts ----
[ -x "$SL" ] && [ -x "$SN" ] || { echo "ck0448: no shared binaries ($SL, $SN)"; exit 1; }
[ -f "$K/za114.sh" ] && [ -f "$K/zs114.sh" ] || { echo "ck0448: the runners are missing in $K"; exit 1; }
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 ] && { echo "ck0448: the pinned module is loaded: this unit is for stock"; exit 1; }
[ "$DRY" = 1 ] || [ "$(gk)" = 0 ] || { echo "ck0448: GPU kernel lines on this boot already: refused (R55)"; exit 1; }
systemctl --user is-active --quiet x439nb 2> /dev/null && { echo "ck0448: exp 0439's chain (x439nb) is still running: after it"; exit 1; }
[ -s "$L" ] && { echo "ck0448: the box lock is held: $(head -c 160 "$L")"; exit 1; }
FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
[ "${FREE:-0}" -ge 80 ] || { echo "ck0448: $FREE GB free under \$HOME, under 80: refused (clean first)"; exit 1; }
T3DIR=$(cat "$HOME/bc5-work/exp0439/t3-game-dir.txt" 2> /dev/null)
[ -d "$T3DIR" ] || { echo "ck0448: no third-title directory (exp0439/t3-game-dir.txt)"; exit 1; }
# the third title's stock words on the shared builds: exp 0439's own list, read from its script (one source)
T3W=${E448_T3W-$(sed -n 's/^T3W="\(.*\)"$/\1/p' "$B/cknb439.sh" 2> /dev/null)}
HEAD="boot $(boot), stock, shared lean $(m8 "$SL") normal $(m8 "$SN")"
say "start: $HEAD; $FREE GB free; third-title words: ${T3W:-none (the plain path)}"
[ -s "$T" ] || echo "# exp 0448 group E. Columns: step | title | graphics mode | build | words | result" > "$T"
echo "# $(date '+%F %T') $HEAD" >> "$T"

# ---- the runners ----
# The runners name a run's directory by arm, index and the clock's minute (za-<arm><i>-<HHMM>, zs-<arm><i>-<HHMM>). Two
# invocations that start in the same minute with the same first arm would share one directory: the second run would
# start from the first one's save copy and mix its logs (seen in the dry run of 11-28: two third-title modes, one
# directory). So an invocation never starts in the minute the one before it started in.
LASTMIN=""
own_minute() { while [ "$(date +%H%M)" = "$LASTMIN" ]; do sleep 2; done; LASTMIN=$(date +%H%M); }
# first title: the route of za114.sh; mode: the title has no graphics-mode menu in our records (its 60-fps cap)
t1() { # <arms> <words> <out>
    own_minute
    ZA_DRY=$DRY ZA_SL_SRC=$SL ZA_SN_SRC=$SN ZA_PL_SRC=$SL ZA_PN_SRC=$SN ZA_ON_WORDS="$2" bash "$K/za114.sh" e448 "$1" > "$3" 2>&1
}
# third title: a title start from the mode's read-only save copy (p Performance, q Quality, r Ray Tracing), no keys
t3() { # <mode> <arms> <words> <out>
    own_minute
    ZA_DRY=$DRY ZA_NOKEYS=1 ZA_SECS=180 ZA_GAME_DIR=$T3DIR ZA_SAVE_SRC=$HOME/bc5-data/saves/fn439-mode-$1/$(basename "$T3DIR") \
        ZA_SL_SRC=$SL ZA_SN_SRC=$SN ZA_PL_SRC=$SL ZA_PN_SRC=$SN ZA_ON_WORDS="$3" bash "$K/za114.sh" e448 "$2" > "$4" 2>&1
}
# second title: the save-slot route of zs114.sh from its package, RT on as its save copy has it, the 60-fps mode
t2() { # <words> <out> <arm> [<arm> ...]
    local w=$1 o=$2; shift 2
    own_minute
    ZS_DRY=$DRY ZS_SL_SRC=$SL ZS_SN_SRC=$SN ZS_PL_SRC=$SL ZS_PN_SRC=$SN ZS_ON_WORDS="$w" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 \
        bash "$K/zs114.sh" e448 "$@" > "$o" 2>&1
}
stop_on_gpu() { [ "$DRY" = 1 ] || [ "$(gk)" = 0 ] || { say "a GPU kernel line: the unit ends here (R55)"; echo "# GPU line after: $1" >> "$T"; exit 1; }; }
MODE1="60-fps cap (no mode menu); timestamp scale as its input configuration has it (1.70 when read on 11-27)"; MODE2="60-fps mode, RT on"
mode3() { case $1 in p) echo Performance ;; q) echo Quality ;; r) echo "Ray Tracing" ;; esac; }

# ---- census: what the newest normal run's journal and log say ----
cap() { ls -td "$HOME"/bc5-data/captures/play-* 2> /dev/null | head -1; }
# the newest normal run's own log: the second title's runner keeps it in its run directory, the other keeps the launcher's
plog() { if [ "$1" = second ]; then ls -t "$HOME"/bc5-work/exp0439/zs114/runs/zs-*/play-pkg.log 2> /dev/null | head -1; else echo "$HOME/bc5-work/play-last.log"; fi; }
census() { # <title> <mode> <words> <runner output>: one table row from the newest capture and the run's log line
    local C J P n e s kinds
    C=$(cap); J=$C/gc/direct.log; P=$(plog "$1")
    [ -s "$J" ] || { echo "census | $1 | $2 | normal $(m8 "$SN") | ${3:-none} | NO JOURNAL ($(grep -a '^== ' "$4" | tail -1 | cut -c1-120))" >> "$T"; return 0; }
    n=$(grep -ac "soft-cp wait:.*TIMED OUT" "$J"); e=$(grep -a "soft-cp wait:.*TIMED OUT" "$J" | grep -c "marks empty"); s=$(grep -a "soft-cp wait:.*TIMED OUT" "$J" | grep -c "marks set")
    kinds=$(grep -a "soft-cp wait:.*TIMED OUT" "$J" | sed -n 's/.*; \([^ ;]*\) [0-9]* dwords at .*/\1/p' | sort | uniq -c | awk '{printf "%s:%s ", $2, $1}')
    c() { grep -ac -- "$1" "$2" 2> /dev/null; }
    local fk; fk=$(grep -a "^soft-cp: .* replayed in full after a failed submission" "$J" | awk '{print $2}' | sort | uniq -c | awk '{printf "%s:%s ", $2, $1}')
    echo "census | $1 | $2 | normal $(m8 "$SN") | ${3:-none} | soft-CP timeouts $n (marks empty $e, set $s; by kind ${kinds:-none}); replays in full after a failed submission $(c 'replayed in full after a failed submission' "$J") (by kind ${fk:-none}); submit lines FAILED $(c '^submit #.* FAILED rc' "$J"), of them TIMEOUT $(c '^submit #.* FAILED rc.* TIMEOUT' "$J"); REFUSED $(c 'was REFUSED by the device' "$J"); cpu-wait lines $(c '^cpu-wait ' "$J"); piece went ahead $(c ' went ahead of the wait at ' "$J"); cycle broken $(c '^cycle broken:' "$J"); two-ring lines $(c '^two rings (exp 0428' "$J"); F16 $(c '^ho430 F16:' "$J") F18 $(c '^ho430 F18:' "$J"); flip-label lines $(c '^flip label 0x' "$J") + pieces $(c '^vl439: flip label' "$J"); EFAULT resync $(c '^EFAULT, resync' "$J"); slow posts $(c '^slow post:' "$J"); 10-s proceeds $(c 'cross-queue wait unsatisfied for 10 s' "$P"); capture $(basename "$C"); $(grep -a '^== ' "$4" | tail -1 | cut -c1-90)" >> "$T"
}
step_census() {
    say "census"
    t1 SN "" "$R/census-first.out";                  census first "$MODE1" "" "$R/census-first.out";                  stop_on_gpu census-first
    t2 "" "$R/census-second.out" NW;                 census second "$MODE2" "" "$R/census-second.out";                stop_on_gpu census-second
    local m
    for m in p r; do
        t3 $m NW "$T3W" "$R/census-third-$m.out";    census third "$(mode3 $m)" "kit stock words" "$R/census-third-$m.out"; stop_on_gpu census-third-$m
    done
}

# ---- counts: the two guards' count modes, where the 0439n verdict keeps the word ----
step_counts() {
    local V=$K/raw/nb-verdict.txt w words="" P n
    # CK448_COUNT_ALL=1 (cut T's check): both guards counted whatever the 0439n verdict says; CK448_COUNT_RUNS runs (default 1)
    [ "${CK448_COUNT_ALL:-0}" = 1 ] || [ -s "$V" ] || { say "counts: no $V (the 0439n chain's verdict): skipped"; echo "counts | second | $MODE2 | - | - | SKIPPED: no 0439n verdict" >> "$T"; return 0; }
    for w in BC5_DIRECT_SHADOW_LABELS BC5_DIRECT_GPU_CHECK_PRODUCT; do
        { [ "${CK448_COUNT_ALL:-0}" != 1 ] && grep -q "^$w: off for every title" "$V"; } || words="$words $w=count"
    done
    [ -n "$words" ] || { say "counts: both words are off for every title by the 0439n verdict: nothing to count"; echo "counts | second | $MODE2 | - | - | NOT NEEDED: both off by the 0439n verdict" >> "$T"; return 0; }
    say "counts:$words"
    for n in $(seq 1 "${CK448_COUNT_RUNS:-1}"); do
    t2 "${words# }" "$R/counts-second.out" NW
    P=$(plog second)
    echo "counts | second | $MODE2 | normal $(m8 "$SN") |${words} | $(grep -a 'product staircase count\|shadow count' "$P" 2> /dev/null | tail -2 | sed 's/^bc5-direct: experiment 0442 //' | tr '\n' ';' | cut -c1-400) $(grep -a '^== ' "$R/counts-second.out" | tail -1 | cut -c1-90)" >> "$T"
    stop_on_gpu counts-second
    done
}

# ---- pack / one: a word set as one arm against a control ----
fps() { grep -a "flips/s" "$1" | grep -o "flips/s [0-9.]*, frame time median [0-9.]*" | tr '\n' ';'; } # per run in order: the runners' MangoHud line (mhstat439.py) without its file path
onoff() { # <label> <words>
    local lab=$1 w=$2 k
    say "$lab: $w"
    # first title: control / arm / arm / control (SL has no words, SW has them), then one normal with the words
    t1 "SL SW SW SL NW" "$w" "$R/$lab-first.out"
    echo "$lab | first | $MODE1 | lean $(m8 "$SL"), normal $(m8 "$SN") | $w | runs SL SW SW SL NW: $(fps "$R/$lab-first.out") exits: $(grep -a '^== ' "$R/$lab-first.out" | grep -o 'exit [0-9]*' | tr '\n' ' ')" >> "$T"
    stop_on_gpu "$lab-first"
    # second title: the first SL warms the cache and is not counted
    t2 "$w" "$R/$lab-second.out" SL SL SW SW SL NW
    echo "$lab | second | $MODE2 | lean $(m8 "$SL"), normal $(m8 "$SN") | $w | runs (SL warm-up) SL SW SW SL NW: $(fps "$R/$lab-second.out") exits: $(grep -a '^== ' "$R/$lab-second.out" | grep -o 'exit [0-9]*' | tr '\n' ' ')" >> "$T"
    stop_on_gpu "$lab-second"
    # third title, Performance: both arms carry the kit's stock words, so four invocations of one run each
    k=0
    for x in "" "$w" "$w" ""; do
        k=$((k + 1)); t3 p SW "$T3W $x" "$R/$lab-third-$k.out"; stop_on_gpu "$lab-third-$k"
    done
    t3 p NW "$T3W $w" "$R/$lab-third-5.out"
    echo "$lab | third | Performance | lean $(m8 "$SL"), normal $(m8 "$SN") | kit stock words; arm adds $w | runs control arm arm control, then normal with the arm: $(for k in 1 2 3 4 5; do fps "$R/$lab-third-$k.out"; done | tr '
' ' ') exits: $(for k in 1 2 3 4 5; do grep -a '^== ' "$R/$lab-third-$k.out" | grep -o 'exit [0-9]*' | tr '\n' ' '; done)" >> "$T"
    stop_on_gpu "$lab-third-5"
}

# ---- flip: BC5_DIRECT_FLIP_DEFER the other way round, through derived copies (never the maintainer's files) ----
one_line() { # <original> <copy> <expected changed lines>: the copy differs in exactly that many lines
    local n; n=$(diff "$1" "$2" | grep -c '^>')
    [ "$n" = "$3" ] || { echo "ck0448: $2 differs from $1 in $n lines, not $3: refused"; return 1; }
}
step_flip() {
    local F=$X/flip W=$HOME/bc5-work ENV0 BASE RUN n k
    mkdir -p "$F" || return 1
    ENV0=$F/bc5-run.env.defer0; BASE=$F/play-pkg.defer.sh; RUN=$F/zs448.sh
    # 1. the run environment with the word =0 (first and third titles)
    sed -e 's/^BC5_DIRECT_FLIP_DEFER=1$/BC5_DIRECT_FLIP_DEFER=0/' "$W/bc5-run.env" > "$ENV0" && one_line "$W/bc5-run.env" "$ENV0" 1 || return 1
    # 2. the package launcher with its unset made a no-op (second title), and the runner copy that reads it
    sed -e 's/^unset BC5_DIRECT_FLIP_DEFER$/: # exp 0448 flip arm: the word stays as the run environment set it/' "$W/play-pkg.sh" > "$BASE" \
        && one_line "$W/play-pkg.sh" "$BASE" 1 && bash -n "$BASE" || return 1
    n=$(grep -c 'W/play-pkg\.sh' "$K/zs114.sh")
    [ "$n" -ge 2 ] || { echo "ck0448: zs114.sh names the package launcher on $n lines: its form changed, refused"; return 1; }
    sed -e "s#\\\$W/play-pkg\\.sh#$BASE#g" "$K/zs114.sh" > "$RUN" && one_line "$K/zs114.sh" "$RUN" "$n" && bash -n "$RUN" || return 1
    say "flip: derived copies in $F (run environment 1 line, launcher base 1 line, runner $n lines)"
    # first title: control / arm / arm / control, lean
    t1 "SL SW SW SL" "BC5_RUN_ENV=$ENV0" "$R/flip-first.out"
    echo "flip | first | $MODE1 | lean $(m8 "$SL") | arm: the run environment with BC5_DIRECT_FLIP_DEFER=0 (control: 1) | runs SL SW SW SL: $(fps "$R/flip-first.out") exits: $(grep -a '^== ' "$R/flip-first.out" | grep -o 'exit [0-9]*' | tr '\n' ' ')" >> "$T"
    stop_on_gpu flip-first
    # third title, Performance: both arms carry the kit's stock words
    k=0
    for x in "" "BC5_RUN_ENV=$ENV0" "BC5_RUN_ENV=$ENV0" ""; do
        k=$((k + 1)); t3 p SW "$T3W $x" "$R/flip-third-$k.out"; stop_on_gpu "flip-third-$k"
    done
    echo "flip | third | Performance | lean $(m8 "$SL") | kit stock words; arm: BC5_DIRECT_FLIP_DEFER=0 (control: 1) | runs control arm arm control: $(for k in 1 2 3 4; do fps "$R/flip-third-$k.out"; done | tr '\n' ' ') exits: $(for k in 1 2 3 4; do grep -a '^== ' "$R/flip-third-$k.out" | grep -o 'exit [0-9]*' | tr '\n' ' '; done)" >> "$T"
    # second title: the control is the live launcher's form (the word unset), the arm keeps the run environment's 1
    t2 "" "$R/flip-second-1.out" SL SL
    stop_on_gpu flip-second-1
    own_minute
    ZS_DRY=$DRY ZS_SL_SRC=$SL ZS_SN_SRC=$SN ZS_PL_SRC=$SL ZS_PN_SRC=$SN ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 bash "$RUN" e448 SL SL > "$R/flip-second-2.out" 2>&1
    stop_on_gpu flip-second-2
    t2 "" "$R/flip-second-3.out" SL
    echo "flip | second | $MODE2 | lean $(m8 "$SL") | arm: the launcher copy without its unset (the word 1, as the run environment sets it); control: unset | runs (warm-up) control, arm, arm, control: $(for k in 1 2 3; do fps "$R/flip-second-$k.out"; done | tr '\n' ' ') exits: $(for k in 1 2 3; do grep -a '^== ' "$R/flip-second-$k.out" | grep -o 'exit [0-9]*' | tr '\n' ' '; done); the menu glyphs: not judged here" >> "$T"
    stop_on_gpu flip-second-3
}

case ${1:-} in
    census) step_census ;;
    counts) step_counts ;;
    pack) onoff pack "$PACK" ;;
    flip) step_flip || exit 1 ;;
    one) case ${2:-} in BC5_*=*|KYTY_BC5_*=*) onoff "one-$(echo "${2%%=*}" | tr 'A-Z' 'a-z' | tr -c 'a-z0-9\n' '-')" "$2" ;; *) echo "ck0448: one <WORD>=<value>"; exit 1 ;; esac ;;
    all) step_census; step_counts; onoff pack "$PACK" ;;
    *) echo "ck0448: census | counts | pack | one <WORD>=<value> | all | flip (a later arm, not in all)"; exit 1 ;;
esac
say "end; GPU lines $([ "$DRY" = 1 ] && echo "not read (dry)" || gk); table: $T"
tail -n 20 "$T"
