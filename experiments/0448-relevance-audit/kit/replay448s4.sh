#!/usr/bin/env bash
# BC5 exp 0448 (tag s4): stage 4 of chain0448a.sh replayed as it is, with no build, on a kept pair of private binaries.
# Question: does the chain's own smoke stage stall a binary that ran clean in every rebuilt form of it? (The order alone,
# the pressure alone, a compile just before and the queue registers are cleared, kit/DEAD-CODE-BAKE.md; the one thing
# the chain runs that no arm ran is its third smoke, the third title after the second.)
# The stage's lines are not copied into this file: they are READ from the box's chain0448a.sh at run time (its md5 is
# checked first), lines 131-149 (own_minute, judge, smoke) and the three smoke commands (154, 156-157, 159-160), and run
# by eval with the chain's own variable names. What is this file's own: the wait, the guard, the state file, the loop.
# One "chain" here = first title SW NW, second title SW NW, third title (Performance) SW NW, as the chain has them.
# S4_N chains in a row (default 6). Results: raw-s4/c<n>/dc-smoke.txt and dc-smoke-<label>.out per chain, one line per
# chain in raw-s4/s4.txt, the log raw/replay448s4.out.
# State file raw/s4.state: "s<n><f|s|t> <time>" when a smoke starts, "<n><f|s|t> <verdict>" when it ended. A smoke that
# started and never ended is a stall with a reboot: at the next start (a new unit name, the next clean boot) it is
# written down as such, its chain is closed, and the replay goes on with the next chain.
# Ends at the first GPU kernel line (R55) and at the first smoke that is not clean without one.
# Words: S4_WAIT (a unit to wait for before the first run, default xtopq31), S4_N (6), S4_FLOOR (50, GB free),
# S4_PL / S4_PN (the pair, full paths), S4_MD5 ("lean8 normal8" expected, default the kept es pair), S4_CHAIN_MD5.
# Run: systemd-run --user --unit=x448s4a --collect -p RuntimeMaxSec=36000 --working-directory=$HOME/bc5-work/exp0448 \
#        bash $HOME/bc5-work/exp0448/replay448s4.sh
# Note for editing: no apostrophe inside a ${...} word (bash reads it as the start of a quoted string).
set -u
export LC_ALL=C LANGUAGE=C
X=$HOME/bc5-work/exp0448; K=$HOME/bc5-work/exp0439/k439; B39=$HOME/bc5-work/exp0439/bake
L=$HOME/bc5-work/BOX-LOCK; FAULTS=$HOME/bc5-data/captures/faults
CH=$X/chain0448a.sh; ST=$X/raw/s4.state; RR=$X/raw-s4
PL=${S4_PL:-$X/d/priv448bc-es/lean/kyty_emulator}; PN=${S4_PN:-$X/d/priv448bc-es/normal/kyty_emulator}
WANT=${S4_MD5:-3d1b0792 fd6accfb}; N=${S4_N:-6}
mkdir -p "$X/raw" "$RR" || exit 1
cd "$X" || exit 1
exec >> "$X/raw/replay448s4.out" 2>&1
say() { echo "replay448s4: $(date '+%F %T') $*"; }
stop() { say "STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
nf() { ls -1 "$FAULTS" 2> /dev/null | wc -l; }
exec 9> "$X/unit-dc.lock" || exit 1
flock -n 9 || stop "another copy holds $X/unit-dc.lock"
trap 'grep -qE "za114|zs114" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
# ---- the inputs ----
[ -f "$CH" ] || stop "no $CH"
[ "$(m8 "$CH")" = "${S4_CHAIN_MD5:-b1d2b529}" ] || stop "chain0448a.sh is $(m8 "$CH"), not ${S4_CHAIN_MD5:-b1d2b529}: its line numbers are not known"
FN=$(sed -n '131,149p' "$CH")
C_F=$(sed -n '154p' "$CH"); C_S=$(sed -n '156,157p' "$CH"); C_T=$(sed -n '159,160p' "$CH")
case "$FN" in 'LASTMIN=""'*) ;; *) stop "line 131 of the chain is not the stage's first line" ;; esac
case "$C_F" in "smoke first env "*) ;; *) stop "line 154 of the chain is not the first title's smoke" ;; esac
case "$C_S" in "smoke second env "*) ;; *) stop "line 156 of the chain is not the second title's smoke" ;; esac
case "$C_T" in "smoke third-performance env "*) ;; *) stop "line 159 of the chain is not the third title's smoke" ;; esac
[ -x "$PL" ] && [ -x "$PN" ] || stop "no binary at $PL or $PN"
[ "$(m8 "$PL") $(m8 "$PN")" = "$WANT" ] || stop "the pair is $(m8 "$PL") $(m8 "$PN"), not $WANT"
T3DIR=$(cat "$HOME/bc5-work/exp0439/t3-game-dir.txt" 2> /dev/null); [ -d "$T3DIR" ] || stop "no third-title directory"
T3W=${E448_T3W-$(sed -n 's/^T3W="\(.*\)"$/\1/p' "$B39/cknb439.sh" 2> /dev/null)}
[ -f "$K/za114.sh" ] && [ -f "$K/zs114.sh" ] || stop "no runners in $K"
eval "$FN" || stop "the stage's functions do not parse"
declare -F say stop gk nf m8 own_minute judge smoke > /dev/null || stop "a function is not defined"
guard() { # <what comes next>: the box must be clean and free
    [ "$(gk)" = 0 ] || stop "a GPU kernel line on this boot: ends before $1 (R55)"
    [ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 ] && stop "the pinned module is loaded: ends before $1"
    pgrep '^kyty_emulator' > /dev/null && stop "an emulator is running: ends before $1"
    [ -s "$L" ] && stop "the box lock is held [$(head -c 120 "$L")]: ends before $1"
    mountpoint -q /var/mnt/nas-bc5 || stop "the NAS is not mounted: ends before $1"
    FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
    [ "${FREE:-0}" -ge "${S4_FLOOR:-50}" ] || stop "$FREE GB free, under ${S4_FLOOR:-50}: ends before $1"
    say "next: $1; free $FREE GB"
}
# ---- the wait: staged while another unit still runs ----
WU=${S4_WAIT-xtopq31}
if [ -n "$WU" ] && systemctl --user is-active --quiet "$WU" 2> /dev/null; then
    say "waits for unit $WU"
    while systemctl --user is-active --quiet "$WU" 2> /dev/null; do sleep 10; done
    say "unit $WU is over"; sleep 30
fi
touch "$ST"
say "start: boot since $(uptime -s), $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8); lean $(m8 "$PL") $PL, normal $(m8 "$PN") $PN; chain $(m8 "$CH"), za114 $(m8 "$K/za114.sh"), zs114 $(m8 "$K/zs114.sh"); $N chains; third-title words [$T3W]"
# ---- a smoke that started and never ended: a stall with a reboot ----
for s in $(grep -o '^s[0-9]*[fst]' "$ST" | cut -c2-); do
    grep -q "^$s " "$ST" && continue
    echo "$s STALL (no end in the state file: the box went down in it)" >> "$ST"
    c=${s%[fst]}; echo "$c closed" >> "$ST"
    case ${s#"$c"} in f) lab=first ;; s) lab=second ;; *) lab=third-performance ;; esac
    say "chain $c, smoke $lab: STALL, the unit did not live to its end (kernel lines in the previous boot); chain $c is closed"
    echo "chain $c | STALL in smoke $lab, started $(grep "^s$s " "$ST" | cut -d' ' -f2-) | read on $(date '+%F %T')" >> "$RR/s4.txt"
done
# ---- the chains ----
for c in $(seq 1 "$N"); do
    grep -q "^$c closed" "$ST" && continue
    R=$RR/c$c; mkdir -p "$R"
    if [ ! -s "$R/dc-smoke.txt" ]; then
        echo "# private lean $(m8 "$PL"), normal $(m8 "$PN"); boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8); stock" >> "$R/dc-smoke.txt"
    fi
    for t in f s t; do
        grep -q "^$c$t " "$ST" && continue
        case $t in f) cmd=$C_F; lab=first ;; s) cmd=$C_S; lab=second ;; *) cmd=$C_T; lab=third-performance ;; esac
        guard "chain $c, smoke $lab"
        echo "s$c$t $(date '+%F %T')" >> "$ST"; sync
        ( eval "$cmd" ); rc=$?
        g=$(gk)
        line=$(grep -a "^smoke $lab: " "$R/dc-smoke.txt" | tail -1)
        say "chain $c $lab rc $rc, GPU lines $g: ${line:-no verdict line}; $(grep -a '^== ' "$R/dc-smoke-$lab.out" 2> /dev/null | cut -c1-110 | tr '\n' ' ')"
        echo "$c$t rc $rc gpu $g $(date '+%F %T')" >> "$ST"; sync
        if [ "$g" != 0 ]; then
            echo "chain $c | GPU LINE in smoke $lab | $(date '+%F %T')" >> "$RR/s4.txt"; echo "$c closed" >> "$ST"
            stop "a GPU kernel line in chain $c, smoke $lab (R55): start again under a new unit name on the next clean boot"
        fi
        if [ "$rc" != 0 ]; then
            echo "chain $c | NOT clean in smoke $lab (no GPU line) | $(date '+%F %T')" >> "$RR/s4.txt"; echo "$c closed" >> "$ST"
            stop "chain $c, smoke $lab is not clean: $R/dc-smoke-$lab.out"
        fi
    done
    echo "chain $c | $(grep -c ': clean' "$R/dc-smoke.txt") of 3 clean | $(grep -a '^smoke ' "$R/dc-smoke.txt" | sed 's/^smoke //' | tr '\n' ';' | cut -c1-200) | $(date '+%F %T')" >> "$RR/s4.txt"
    echo "$c closed" >> "$ST"
    say "chain $c: $(grep -c ': clean' "$R/dc-smoke.txt") of 3 clean; GPU lines $(gk)"
done
say "end: $(grep -c ' of 3 clean ' "$RR/s4.txt") chains with a verdict, $(grep -c '3 of 3 clean' "$RR/s4.txt") all clean, $(grep -c 'STALL\|GPU LINE' "$RR/s4.txt") stalled; GPU lines $(gk)"
cat "$RR/s4.txt"
