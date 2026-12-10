#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0452 (tag wl452), slot A: ADR 0017 way 1's presenter built and shown on the box, on the
# module the box runs (the ten-ring module; standing order), at the top session's call:
#   bash ~/bc5-work/exp0452/slotA/kit/slotA_wl452.sh [--dry]
# Made from exp 0443's dpyslot443.sh (33.54): the same refusals (lock under flock with read-back, no
# emulator, no GPU kernel line since boot, a Wayland socket), without its stock-module refusal.
# 1. Builds libbc5_display_wl.a and display-min (build_wl452.sh) from the slot's frozen kit.
# 2. Cases, each under a timeout, output in ~/bc5-work/exp0452/slotA/out/A-<case>.txt:
#    list; --show 4K XB30 tile 27 in VRAM and as a udmabuf (the shrunk re-check of exp 0443's 11-28 slot on
#    today's kernel and module: VRAM zero_copy, udmabuf composited). Dim greys
#    only, CPU-filled buffers, no command submission (CLAUDE.md rule 5 does not apply).
# 3. Before each case: a new GPU kernel line or an emulator start ends the series (R55/R60).
set -u
export LC_ALL=C
DRY=0; [ "${1:-}" = --dry ] && { DRY=1; shift; }
# set A (default): the shrunk re-check. set C (--set C): option C (vc452), the SDMA copy into VRAM BOs
# (display-min --copy --submit: a GPU submission on the SDMA ring), between a VRAM and a udmabuf case.
SET=A; [ "${1:-}" = --set ] && SET=${2:-A}
SL=$(cd "$(dirname "$0")/.." && pwd)        # the slot directory, holding kit/
W=$HOME/bc5-work
E=$W/exp0452
R=$SL/out
P=$SET
LOCK=$W/BOX-LOCK QUEUE=$W/BOX-QUEUE
TAG="slotA_wl452 set $SET (exp 0452 direct display): presenter build + display-min show cases$([ "$SET" = C ] && echo ", SDMA copies (--submit)" || echo ", no submission")"
MOD='0x0200000000801b02'
stamp() { date '+%F %T'; }
say() { echo "slotA_wl452 $(stamp): $*"; }

gpu_lines() {
    { sudo -n dmesg 2> /dev/null || journalctl -k -b --no-pager -o cat 2> /dev/null; } |
        grep -iE "amdgpu.*(ring .* timeout|timeout.*ring|gpu reset|reset (failed|begin|succeeded)|page fault|protection fault|vm_l2_protection)|gpu-watch|BC5 000[0-9].*(error|refus)" |
        grep -v -e "lockup_timeout" -e "bc5-gpu-watch: watching the kernel log"   # the watcher's start banner is no fault
}
kernel_readable() { sudo -n dmesg > /dev/null 2>&1 || journalctl -k -b -n 1 --no-pager > /dev/null 2>&1; }
emulator_runs() { pgrep -x kyty_emulator > /dev/null 2>&1 || pgrep -f '[k]yty_emulator' > /dev/null 2>&1; }
wl_socket() {
    [ -n "${DPY_SOCK:-}" ] && { echo "$DPY_SOCK"; return 0; }   # a laptop stand-in run only
    local s; for s in "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"/wayland-[0-9]; do [ -S "$s" ] && { echo "$s"; return 0; }; done; return 1; }

# ---- 1. refusals
refuse() { say "REFUSED: $*"; exit 75; }
kernel_readable || refuse "the kernel log is not readable (sudo -n dmesg / journalctl -k)"
G0=$(gpu_lines | wc -l)
[ "$G0" -eq 0 ] || { gpu_lines | tail -5; refuse "$G0 GPU kernel line(s) since boot (R55/R60: no run on this boot)"; }
emulator_runs && refuse "an emulator runs"
WS=$(wl_socket) || refuse "no Wayland socket under ${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
command -v flock > /dev/null || refuse "no flock"
command -v systemd-run > /dev/null || refuse "no systemd-run"
for f in kit/build_wl452.sh kit/src/backend/src/display/wl_presenter.cpp kit/src/backend/experiments/display-min/main.cpp; do
    [ -f "$SL/$f" ] || refuse "$SL/$f missing (deploy first)"
done
mkdir -p "$R" || refuse "cannot make $R"
ls "$R/$P"-* > /dev/null 2>&1 && refuse "$R already holds $P-* files: this slot ran already"
[ -s "$LOCK" ] && refuse "BOX-LOCK is held: [$(cat "$LOCK")]"
say "checks passed: lock empty, no emulator, 0 GPU lines, socket ${WS##*/}, module $(cat /sys/module/amdgpu/srcversion 2>/dev/null)"
CASES=(
    "m-list|30|$SL/out/b/display-min --format xb30 --modifier $MOD"
    "m-vram|60|$SL/out/b/display-min --show --size 3840x2160 --format xb30 --modifier $MOD --domain vram --log $R/$P-m-vram.csv"
    "m-udmabuf|60|$SL/out/b/display-min --show --size 3840x2160 --format xb30 --modifier $MOD --domain udmabuf --log $R/$P-m-udmabuf.csv"
)
if [ "$SET" = C ]; then
    CASES=(
        "m-vram|60|$SL/out/b/display-min --show --size 3840x2160 --format xb30 --modifier $MOD --domain vram --log $R/$P-m-vram.csv"
        "m-copy|60|$SL/out/b/display-min --show --size 3840x2160 --format xb30 --modifier $MOD --domain udmabuf --copy --submit --log $R/$P-m-copy.csv"
        "m-udmabuf|60|$SL/out/b/display-min --show --size 3840x2160 --format xb30 --modifier $MOD --domain udmabuf --log $R/$P-m-udmabuf.csv"
        "m-copy2|60|$SL/out/b/display-min --show --size 3840x2160 --format xb30 --modifier $MOD --domain udmabuf --copy --submit --log $R/$P-m-copy2.csv"
    )
elif [ "$SET" != A ]; then
    refuse "no set $SET"
fi
if [ "$DRY" = 1 ]; then
    say "DRY: nothing taken; the cases would be:"
    for c in "${CASES[@]}"; do echo "  ${c%%|*}: timeout ${c#*|}" | sed 's/|/ s: /'; done
    exit 0
fi

# ---- the lock, atomically: check and write under flock, then read back
LINE="exp 0452 | $TAG, pid $$ | $(stamp)"
exec 8>> "$W/.BOX-LOCK.flock" || refuse "cannot open the flock file"
flock -n 8 || refuse "another taker holds the flock"
[ -s "$LOCK" ] && refuse "BOX-LOCK is held: [$(cat "$LOCK")]"
printf '%s\n' "$LINE" > "$LOCK"
flock -u 8
[ "$(cat "$LOCK")" = "$LINE" ] || refuse "BOX-LOCK changed under the take: [$(cat "$LOCK")]"
RC=99
release() {
    if [ "$(cat "$LOCK" 2> /dev/null)" = "$LINE" ]; then
        : > "$LOCK"
        echo "exp 0452 | slotA_wl452 released by its trap, rc $RC | $(stamp)" >> "$QUEUE"
    else
        echo "exp 0452 | slotA_wl452 ended rc $RC; BOX-LOCK no longer held its line, left as it is | $(stamp)" >> "$QUEUE"
    fi
    say "lock released (rc $RC)"
}
CHILD=
stop() { RC=$1; [ -n "$CHILD" ] && kill -TERM "$CHILD" 2> /dev/null && wait "$CHILD" 2> /dev/null; exit "$RC"; }
trap release EXIT
trap 'stop 130' INT
trap 'stop 143' TERM
trap 'stop 129' HUP
echo "$LINE" >> "$QUEUE"
say "lock taken: $LINE"
LOG=$R/$P-slot.txt
exec > >(tee -a "$LOG") 2>&1

# run one command in the background (so the traps fire at once), with a timeout; its rc in RC_CASE
run() {
    local t=$1; shift
    timeout -k 5 "$t" "$@" &
    CHILD=$!
    wait "$CHILD"; RC_CASE=$?
    CHILD=
}

# ---- 2. the build (the slot's frozen kit)
mkdir -p "$SL/out"
say "== build"
run 300 bash "$SL/kit/build_wl452.sh" "$SL/kit/src" "$SL/out/b"; say "build rc $RC_CASE"
[ -x "$SL/out/b/display-min" ] || { RC=2; say "STOP: display-min not built"; exit 2; }

# ---- 3. the cases
for c in "${CASES[@]}"; do
    name=${c%%|*}; rest=${c#*|}; t=${rest%%|*}; cmd=${rest#*|}
    G=$(gpu_lines | wc -l)
    [ "$G" -eq "$G0" ] || { gpu_lines | tail -5; RC=3; say "STOP before $name: a new GPU kernel line"; exit 3; }
    emulator_runs && { RC=3; say "STOP before $name: an emulator started"; exit 3; }
    say "== $name (timeout ${t}s): $cmd"
    # shellcheck disable=SC2086
    run "$t" $cmd > "$R/$P-$name.txt" 2>&1
    say "$name rc $RC_CASE: $(grep -E 'RESULT|COPY|FAILED|REFUSED' "$R/$P-$name.txt" | tail -3 | tr '\n' ' ')"
done
G=$(gpu_lines | wc -l)
say "== done: GPU kernel lines since boot $G (were $G0)"
md5sum "$SL/out/b/display-min" "$SL/out/b/libbc5_display_wl.a" 2> /dev/null
ls -l "$R/$P"-*
RC=0
exit 0
