#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0443 sections 33.50-33.52 and 33.54: the direct-display slot of 2026-11-27/28, one script, as the user (no root
# needed beyond `sudo -n dmesg`, which the box's sudoers allows), on the STOCK module, at the top's call:
#   bash ~/bc5-work/exp0443/slot-dpy-20261127/kit/dpyslot443.sh [--dry]
# --dry: only the refusal checks and the case list, nothing taken, built or shown.
# 1. Refuses (exit 75) unless: BOX-LOCK is empty (taken atomically: check and write under flock, then read back), no
#    emulator runs, no GPU kernel line since boot (amdgpu ring timeout, reset, page fault, gpu-watch, BC5 0003/0008
#    errors), the running module is stock (no bc5_vm_nohole parameter), and a Wayland session socket exists.
# 2. Builds dpy443 (x443d.sh) and the presenter harness display-min (x443q.sh) from this slot's own frozen kit.
# 3. Runs the planned cases, each under a timeout, results under ~/bc5-work/exp0443/dpy-20261127/ with the prefix
#    slot4-: dpy443 show-4 (4K XB30 tile 27 VRAM, scaled), show-5 (the same as udmabuf), show-6 (subsurface), the
#    three timer runs (SCHED_OTHER, RR 20, RR 1, through systemd-run --user --scope), then display-min --show on 4K
#    XB30 tile 27 udmabuf: plain, --sync, --stall-every 30, each with its frame log. Dim near-identical greys only.
#    Before each case: a new GPU kernel line ends the series (R55/R60), and so does an emulator start.
# 4. The EXIT trap clears BOX-LOCK on every exit path (only while it holds this run's line) and appends to BOX-QUEUE.
# No command submission anywhere (CPU-filled buffers; --sync's points are signalled by the CPU): CLAUDE.md rule 5
# does not apply, and a Wayland client cannot hang the box.
set -u
export LC_ALL=C
DRY=0; [ "${1:-}" = --dry ] && DRY=1
SL=$(cd "$(dirname "$0")/.." && pwd)        # the slot directory, holding kit/
W=$HOME/bc5-work
E=$W/exp0443
R=$E/dpy-20261127
P=slot4
LOCK=$W/BOX-LOCK QUEUE=$W/BOX-QUEUE
TAG="dpyslot443 (exp 0443 display session): dpy443 + display-min build and show cases, stock"
MOD='0x0200000000801b02'
stamp() { date '+%F %T'; }
say() { echo "dpyslot443 $(stamp): $*"; }

gpu_lines() {
    { sudo -n dmesg 2> /dev/null || journalctl -k -b --no-pager -o cat 2> /dev/null; } |
        grep -iE "amdgpu.*(ring .* timeout|timeout.*ring|gpu reset|reset (failed|begin|succeeded)|page fault|protection fault|vm_l2_protection)|gpu-watch|BC5 000[0-9].*(error|refus)" |
        grep -v "lockup_timeout"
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
[ -e /sys/module/amdgpu/parameters/bc5_vm_nohole ] && refuse "a patched module is loaded (bc5_vm_nohole exists): this slot is stock only"
WS=$(wl_socket) || refuse "no Wayland socket under ${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
command -v flock > /dev/null || refuse "no flock"
command -v systemd-run > /dev/null || refuse "no systemd-run"
for f in kit/x443d.sh kit/dpy443.c kit/x443q.sh kit/display/src/display/wl_presenter.cpp kit/display/experiments/display-min/main.cpp; do
    [ -f "$SL/$f" ] || refuse "$SL/$f missing (deploy first)"
done
mkdir -p "$R" || refuse "cannot make $R"
ls "$R/$P"-* > /dev/null 2>&1 && refuse "$R already holds $P-* files: a new prefix is needed"
[ -s "$LOCK" ] && refuse "BOX-LOCK is held: [$(cat "$LOCK")]"
say "checks passed: lock empty, no emulator, 0 GPU lines, stock module, socket ${WS##*/}"
CASES=(
    "d-show4|120|$SL/out/x443d/dpy443 --show --size 3840x2160 --format xb30 --modifier $MOD"
    "d-show5|120|$SL/out/x443d/dpy443 --show --size 3840x2160 --format xb30 --modifier $MOD --domain udmabuf"
    "d-show6|120|$SL/out/x443d/dpy443 --show --subsurface"
    "d-timer|60|systemd-run --user --scope --quiet $SL/out/x443d/dpy443 --timer"
    "d-timer-rr20|60|systemd-run --user --scope --quiet $SL/out/x443d/dpy443 --timer --rr 20"
    "d-timer-rr1|60|systemd-run --user --scope --quiet $SL/out/x443d/dpy443 --timer --rr 1"
    "m-show|60|$SL/out/x443q/display-min --show --size 3840x2160 --format xb30 --modifier $MOD --domain udmabuf --log $R/$P-m-show.csv"
    "m-sync|60|$SL/out/x443q/display-min --show --size 3840x2160 --format xb30 --modifier $MOD --domain udmabuf --sync --log $R/$P-m-sync.csv"
    "m-stall|60|$SL/out/x443q/display-min --show --size 3840x2160 --format xb30 --modifier $MOD --domain udmabuf --stall-every 30 --log $R/$P-m-stall.csv"
)
if [ "$DRY" = 1 ]; then
    say "DRY: nothing taken; the cases would be:"
    for c in "${CASES[@]}"; do echo "  ${c%%|*}: timeout ${c#*|}" | sed 's/|/ s: /'; done
    exit 0
fi

# ---- the lock, atomically: check and write under flock, then read back
LINE="exp 0443 | $TAG, pid $$ | $(stamp)"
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
        echo "exp 0443 | dpyslot443 released by its trap, rc $RC | $(stamp)" >> "$QUEUE"
    else
        echo "exp 0443 | dpyslot443 ended rc $RC; BOX-LOCK no longer held its line, left as it is | $(stamp)" >> "$QUEUE"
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

# ---- 2. builds (frozen copies inside the slot; X443_E points them at it)
mkdir -p "$SL/out"
say "== build dpy443"
X443_E=$SL run 300 bash "$SL/kit/x443d.sh" "$SL/out/x443d"; say "x443d rc $RC_CASE"
[ -x "$SL/out/x443d/dpy443" ] || { RC=2; say "STOP: dpy443 not built"; exit 2; }
say "== build display-min"
X443_E=$SL run 300 bash "$SL/kit/x443q.sh" "$SL/out/x443q"; say "x443q rc $RC_CASE"
DM_OK=1; [ -x "$SL/out/x443q/display-min" ] || { DM_OK=0; say "display-min not built: its cases are skipped"; }
cp "$SL/out/x443d/list.txt" "$R/$P-d-list.txt" 2> /dev/null
cp "$SL/out/x443q/list.txt" "$R/$P-m-list.txt" 2> /dev/null

# ---- 3. the cases
for c in "${CASES[@]}"; do
    name=${c%%|*}; rest=${c#*|}; t=${rest%%|*}; cmd=${rest#*|}
    case $name in m-*) [ "$DM_OK" = 1 ] || { say "$name skipped (no display-min)"; continue; } ;; esac
    G=$(gpu_lines | wc -l)
    [ "$G" -eq "$G0" ] || { gpu_lines | tail -5; RC=3; say "STOP before $name: a new GPU kernel line"; exit 3; }
    emulator_runs && { RC=3; say "STOP before $name: an emulator started"; exit 3; }
    say "== $name (timeout ${t}s): $cmd"
    # shellcheck disable=SC2086
    run "$t" $cmd > "$R/$P-$name.txt" 2>&1
    say "$name rc $RC_CASE: $(grep -E 'RESULT|zero_copy|presented|p99|REFUSED' "$R/$P-$name.txt" | tail -3 | tr '\n' ' ')"
done
G=$(gpu_lines | wc -l)
say "== done: GPU kernel lines since boot $G (were $G0)"
md5sum "$SL/out/x443d/dpy443" "$SL/out/x443q/display-min" 2> /dev/null
ls -l "$R/$P"-*
RC=0
exit 0
