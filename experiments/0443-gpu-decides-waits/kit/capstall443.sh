#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0443 section 33.53: capture beside a reproduction of the scene-switch freeze (ten-ring module, nohole 3).
# Root, on the box, started over ssh by kit/capstall443-laptop.sh so that every line lands on the laptop at once.
#   sudo bash capstall443.sh preflight      read-only: what exists on this boot (files, symbols, kprobe support)
#   sudo bash capstall443.sh kprobes-on     defines the bc5/* kprobes and enables them in the trace instance bc5stall
#   sudo bash capstall443.sh kprobes-off    disables and removes them (run after the reproduction, also after a ^C)
#   sudo bash capstall443.sh kprobe-pipe    streams instances/bc5stall/trace_pipe (one ssh stream of its own)
#   sudo bash capstall443.sh sample         one S line per second; on a stall trigger, one dump (D lines)
#   sudo bash capstall443.sh dump           the dump now, by hand
# Environment: QUICK_CMD (the top's quick v5 command line, run first in a dump; empty = skipped), EMU_COMM (default
#   kyty_emulator), TRIG_S (default 1: gfx signalled unchanged with work outstanding for this many seconds),
#   DSTATE_S (default 3: an emulator or kwin_wayland thread in D for this many samples), COOLDOWN_S (default 60),
#   MAX_DUMPS (default 3).
# WRITES: only /proc/sysrq-trigger ('w', 'l') in a dump, and the tracefs kprobe/instance files in kprobes-on/off.
# Every read that could wait on a driver lock (amdgpu_vm_info, fdinfo) runs in the background under a timeout, so the
# loop never stops on it. The rest are counters, sysfs, /proc and debugfs files that take no sleeping driver lock
# (section 33.53 says which, and which of that is TODO(verify)). Per-second reads use bash builtins (no fork per thread).
set -u
export LC_ALL=C
EMU_COMM=${EMU_COMM:-kyty_emulator}
TRIG_S=${TRIG_S:-1}
DSTATE_S=${DSTATE_S:-3}
COOLDOWN_S=${COOLDOWN_S:-60}
MAX_DUMPS=${MAX_DUMPS:-3}
QUICK_CMD=${QUICK_CMD:-}
TFS=/sys/kernel/tracing
INST=$TFS/instances/bc5stall
PAR=/sys/module/amdgpu/parameters

dri_dir() {
    local d
    for d in /sys/kernel/debug/dri/*; do
        [ -r "$d/amdgpu_fence_info" ] && { echo "$d"; return 0; }
    done
    return 1
}
DRI=${CAP_DRI:-}     # CAP_DRI: a stand-in directory for a laptop dry run only
[ -n "$DRI" ] || DRI=$(dri_dir) || DRI=
DEV=
for c in /sys/class/drm/card*/device; do
    [ -r "$c/mem_info_gtt_used" ] && { DEV=$c; break; }
done

up() { local a=; read -r a _ < /proc/uptime; echo "$a"; }

rd() { local v=; read -r v 2> /dev/null < "$1"; echo "$v"; }

counters() {
    local f n out=
    for f in "$PAR"/bc5_vm_nohole "$PAR"/bc5_vm_nohole_* "$PAR"/bc5_dbg_*; do
        [ -r "$f" ] || continue
        n=${f##*/}; n=${n#bc5_vm_nohole_}; n=${n#bc5_}
        out="$out $n=$(rd "$f")"
    done
    echo "${out# }"
}

# "name=signalled/emitted" per ring: the first "Last emitted" after "Last signaled fence" (gfx prints a trailing pair)
fences() {
    [ -n "$DRI" ] || { echo "nofence "; return; }
    awk '/^--- ring/ { n = $0; sub(/.*\(/, "", n); sub(/\).*/, "", n) }
         /Last signaled fence/ { s = $NF; f = 1 }
         /Last emitted/ && f { printf "%s=%s/%s ", n, s, $NF; f = 0 }' "$DRI/amdgpu_fence_info" 2> /dev/null
}

# allocations per sub-allocator section (DELAYED / IMMEDIATE / DIRECT); format TODO(verify) (preflight shows it)
sapool() {
    { [ -n "$DRI" ] && [ -r "$DRI/amdgpu_sa_info" ]; } || { echo "nosa "; return; }
    awk '/^-+ *[A-Z]+ *-+/ { s = $0; gsub(/[- ]/, "", s) }
         /size/ { c[s]++ }
         END { for (k in c) printf "%s=%d ", k, c[k] }' "$DRI/amdgpu_sa_info" 2> /dev/null
}

mem() {
    local g=- v=- a=- k n
    if [ -n "$DEV" ]; then g=$(rd "$DEV/mem_info_gtt_used"); v=$(rd "$DEV/mem_info_vram_used"); fi
    while read -r k n _; do
        [ "$k" = "MemAvailable:" ] && { a=$n; break; }
    done < /proc/meminfo
    echo "gtt=$g vram=$v avail_kb=$a"
}

# the PIDs of a comm, from a cache refreshed every 10 s (walking /proc reads ~400 comm files)
PID_T=-100
declare -A PIDS=()
refresh_pids() {
    local p c who
    PIDS=()
    for p in /proc/[0-9]*; do
        c=; read -r c 2> /dev/null < "$p/comm" || continue
        for who in "$EMU_COMM" kwin_wayland Xwayland; do
            [ "$c" = "$who" ] && PIDS[$who]="${PIDS[$who]:-} ${p#/proc/}"
        done
    done
}
# callers in $( ) are subshells: the cache is refreshed only in the main shell (maybe_refresh)
maybe_refresh() {
    if [ $((SECONDS - PID_T)) -ge 10 ]; then refresh_pids; PID_T=$SECONDS; fi
}
pids_of() { echo ${PIDS[$1]:-}; }
# a thread's state letter, no fork: the first field after the ") " of /proc/.../stat
TST=
tstate() {
    local l=
    TST=-
    read -r l 2> /dev/null < "$1/stat" || return 0
    l=${l##*) }
    TST=${l%% *}
}

# threads of the emulator and of kwin_wayland: counts by state, and each D thread as comm@wchan
tasks() {
    local who p t nd ns dl out=
    for who in "$EMU_COMM" kwin_wayland; do
        nd=0; ns=0; dl=
        for p in $(pids_of "$who"); do
            for t in /proc/"$p"/task/[0-9]*; do
                tstate "$t"
                case $TST in
                    D) nd=$((nd + 1)); dl="$dl,$(rd "$t/comm")@$(rd "$t/wchan")" ;;
                    S) ns=$((ns + 1)) ;;
                esac
            done
        done
        out="$out $who:D=$nd,S=$ns${dl:+ [${dl#,}]}"
    done
    echo "${out# }"
}

# every D task in the system (kworkers in hold/flush works, scheduler submit workers), with its stack
dstacks() {
    local t
    for t in /proc/[0-9]*/task/[0-9]*; do
        tstate "$t"
        [ "$TST" = D ] || continue
        echo "task $t $(rd "$t/comm") wchan=$(rd "$t/wchan")"
        sed 's/^/    /' "$t/stack" 2> /dev/null
    done
}

# all threads of the named processes, any state (an interruptible ww-lock or fence wait is S, not D)
pstacks() {
    local who p t
    for who in "$EMU_COMM" kwin_wayland Xwayland; do
        for p in $(pids_of "$who"); do
            for t in /proc/"$p"/task/[0-9]*; do
                tstate "$t"
                echo "task $who $t $(rd "$t/comm") $TST wchan=$(rd "$t/wchan")"
                sed 's/^/    /' "$t/stack" 2> /dev/null
            done
        done
    done
}

dump() {
    local why=$1 p fd
    echo "D == dump at $(up): $why"
    # 1. the top's quick v5, first, in its own process
    if [ -n "$QUICK_CMD" ]; then
        (timeout -s KILL 20 bash -c "$QUICK_CMD" 2>&1 | sed -u 's/^/D quick /') &
    fi
    # 2. blocked tasks and every CPU's backtrace into the kernel log (the dmesg stream carries them)
    echo w > /proc/sysrq-trigger
    echo l > /proc/sysrq-trigger
    echo "D sysrq w,l written at $(up)"
    # 3. stacks: D tasks system-wide, then every thread of the emulator, KWin and Xwayland
    dstacks | sed 's/^/D dstack /'
    pstacks | sed 's/^/D pstack /'
    # 4. rings and the sub-allocator in full, the counters, memory
    [ -n "$DRI" ] && sed 's/^/D fence /' "$DRI/amdgpu_fence_info" 2> /dev/null
    [ -n "$DRI" ] && [ -r "$DRI/amdgpu_sa_info" ] && sed 's/^/D sa /' "$DRI/amdgpu_sa_info" 2> /dev/null
    echo "D counters $(counters)"
    echo "D mem $(mem)"
    # 5. last, and only in the background: amdgpu_vm_info reserves every client's root PD (interruptibly) while it
    #    holds the DRM file list mutex; fdinfo takes the context manager's mutex. Killed after 3 s / 2 s.
    if [ -n "$DRI" ] && [ -r "$DRI/amdgpu_vm_info" ]; then
        (timeout -s KILL 3 cat "$DRI/amdgpu_vm_info" 2>&1 | sed -u 's/^/D vminfo /'; echo "D vminfo rc ${PIPESTATUS[0]}") &
    fi
    for p in $(pids_of "$EMU_COMM"); do
        for fd in /proc/"$p"/fd/*; do
            case $(readlink "$fd" 2> /dev/null) in
                /dev/dri/*) (timeout -s KILL 2 cat "/proc/$p/fdinfo/${fd##*/}" 2>&1 | sed -u "s|^|D fdinfo $p/${fd##*/} |") & ;;
            esac
        done
    done
    echo "D == dump issued $(up)"
}

KP=(
    'p:bc5/sa_new drm_suballoc_helper:drm_suballoc_new size=$arg2:u64'
    'r128:bc5/sa_new_ret drm_suballoc_helper:drm_suballoc_new ret=$retval:x64'
    'p:bc5/vmid_grab amdgpu:amdgpu_vmid_grab'
    'r128:bc5/vmid_grab_ret amdgpu:amdgpu_vmid_grab ret=$retval:s32'
    'p:bc5/flushw amdgpu:amdgpu_vm_bc5_flush_work'
    'r16:bc5/flushw_ret amdgpu:amdgpu_vm_bc5_flush_work'
    'p:bc5/kiqrw amdgpu:amdgpu_gmc_fw_reg_write_reg_wait'
    'r16:bc5/kiqrw_ret amdgpu:amdgpu_gmc_fw_reg_write_reg_wait'
    'p:bc5/bo_upd amdgpu:amdgpu_vm_bo_update clear=$arg3:u8'
    'p:bc5/clear_freed amdgpu:amdgpu_vm_clear_freed'
    'r128:bc5/clear_freed_ret amdgpu:amdgpu_vm_clear_freed ret=$retval:s32'
    'p:bc5/hmm_inv amdgpu:amdgpu_hmm_invalidate_gfx'
    'r64:bc5/hmm_inv_ret amdgpu:amdgpu_hmm_invalidate_gfx'
    'p:bc5/ttm_wait ttm:ttm_bo_wait_ctx'
    'r128:bc5/ttm_wait_ret ttm:ttm_bo_wait_ctx ret=$retval:s32'
)

maybe_refresh
case ${1:-} in
preflight)
    echo "kernel $(uname -r); up $(up); amdgpu srcversion $(rd /sys/module/amdgpu/srcversion)"
    echo "params: $(counters)"
    echo "dri=$DRI dev=$DEV"
    for f in amdgpu_fence_info amdgpu_sa_info amdgpu_vm_info amdgpu_gem_info; do
        if [ -n "$DRI" ] && [ -r "$DRI/$f" ]; then echo "have $f"; else echo "MISSING $f"; fi
    done
    if [ -n "$DRI" ] && [ -r "$DRI/amdgpu_sa_info" ]; then
        echo "sa_info head:"; head -6 "$DRI/amdgpu_sa_info"; echo "sa now: $(sapool)"
    fi
    echo "fences: $(fences)"
    cfg=/boot/config-$(uname -r)
    [ -r "$cfg" ] || cfg=/usr/lib/modules/$(uname -r)/config
    for k in CONFIG_KPROBE_EVENTS CONFIG_OPTPROBES CONFIG_DETECT_HUNG_TASK CONFIG_PROVE_LOCKING CONFIG_LOCK_STAT \
             CONFIG_SOFTLOCKUP_DETECTOR CONFIG_FUNCTION_TRACER CONFIG_MAGIC_SYSRQ; do
        echo "$k: $(grep -E "^$k=|^# $k is not set" "$cfg" 2> /dev/null || echo unread)"
    done
    for s in drm_suballoc_new amdgpu_vmid_grab amdgpu_vm_bc5_flush_work amdgpu_gmc_fw_reg_write_reg_wait \
             amdgpu_vm_bo_update amdgpu_vm_clear_freed amdgpu_hmm_invalidate_gfx ttm_bo_wait_ctx; do
        echo "symbol $s: $(grep -cw "$s" /proc/kallsyms)"
    done
    echo "kernel lines with deprecat/hogged since boot:"
    dmesg | grep -iE "deprecat|hogged|consider switching" | head -10
    echo "tasks: $(tasks)"
    echo "mem: $(mem)"
    ;;
kprobes-on)
    [ -d "$TFS" ] || { echo "no tracefs"; exit 2; }
    mkdir -p "$INST" || exit 2
    for d in "${KP[@]}"; do
        echo "$d" >> "$TFS/kprobe_events" || echo "REFUSED: $d"
    done
    [ -d "$INST/events/bc5" ] || { echo "no bc5 events"; exit 2; }
    echo 'clear == 1' > "$INST/events/bc5/bo_upd/filter" || echo "bo_upd filter refused"
    echo 2048 > "$INST/buffer_size_kb"     # per CPU: 32 MiB in all on 16 threads
    echo 1 > "$INST/events/bc5/enable"
    echo 1 > "$INST/tracing_on"
    echo "kprobe_events lines: $(grep -c . "$TFS/kprobe_events")"
    grep bc5 "$TFS/kprobe_profile"
    ;;
kprobes-off)
    if [ -d "$INST" ]; then
        echo 0 > "$INST/tracing_on"
        echo 0 > "$INST/events/bc5/enable" 2> /dev/null
    fi
    grep bc5 "$TFS/kprobe_profile" 2> /dev/null
    for d in "${KP[@]}"; do
        n=${d%% *}; n=${n#*:}
        echo "-:$n" >> "$TFS/kprobe_events" 2> /dev/null
    done
    rmdir "$INST" 2> /dev/null
    echo "kprobes off; bc5 events left: $(grep -c bc5/ "$TFS/kprobe_events" 2> /dev/null)"
    ;;
kprobe-pipe)
    exec cat "$INST/trace_pipe"
    ;;
dump)
    dump "by hand"
    wait
    ;;
sample)
    echo "H capstall443 sample: up $(up) dri=$DRI dev=$DEV emu=$EMU_COMM trig=${TRIG_S}s dstate=${DSTATE_S} quick=${QUICK_CMD:+set}"
    last_sig=; same=0; dcount=0; dumps=0; last_dump=-100000
    while :; do
        maybe_refresh
        t=$(up)
        f=$(fences)
        tk=$(tasks)
        echo "S $t | $(counters) | $f| $(sapool)| $(mem) | $tk"
        sig=; emit=
        for tok in $f; do
            case $tok in gfx_0.0.0=*) v=${tok#*=}; sig=${v%/*}; emit=${v#*/} ;; esac
        done
        if [ -n "$sig" ] && [ "$sig" = "$last_sig" ] && [ "$sig" != "$emit" ]; then
            same=$((same + 1))
        else
            same=0
        fi
        last_sig=$sig
        case $tk in *D=[1-9]*) dcount=$((dcount + 1)) ;; *) dcount=0 ;; esac
        why=
        [ "$same" -ge "$TRIG_S" ] && why="gfx signalled $sig unchanged ${same}s, emitted $emit"
        [ "$dcount" -ge "$DSTATE_S" ] && why="${why:+$why; }D state ${dcount} samples"
        now=${t%.*}
        if [ -n "$why" ] && [ "$dumps" -lt "$MAX_DUMPS" ] && [ $((now - last_dump)) -ge "$COOLDOWN_S" ]; then
            dumps=$((dumps + 1)); last_dump=$now
            dump "$why" &
        fi
        sleep 1
    done
    ;;
*)
    sed -n '3,9p' "$0"
    exit 2
    ;;
esac
