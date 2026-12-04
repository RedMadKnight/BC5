#!/usr/bin/env bash
# BC5 exp 0443, pin-once v3.3 (module label checked for SELinux, README 14); v3.2 (entry renamed zzz-bc5-pin-once, README 13); v3.1 (2026-11-25: the arm file decides; drop order arm file, counter, entry): the boot-time half. Installed by `pin-once.sh arm` into /var/lib/bc5-pin-once/
# (root, 700) beside amdgpu-pin.ko, PIN and params, and run by two units:
#   bc5-pin-once.service          `boot`     only on the pin boot (ConditionKernelCommandLine=bc5.pin_once=1)
#   bc5-pin-once-cleanup.service  `cleanup`  at every boot; `stop` (its ExecStop) at every shutdown
# Log: /var/log/bc5-pin-once/.
#
# The box's GRUB (/boot/grub2/grub.cfg, bootupd's static config, read 2026-11-24 03:45) has no next_entry. Its
# greenboot block (lines 73-92) is the safety net instead, and the default is entry 0 (no saved_entry):
#   if boot_counter is set and boot_success = 0: counter 0 or -1 -> default=1, counter=-1; else decrement; save
#   then always boot_success=0, save
# arm puts the pin entry FIRST (version 999), so it is entry 0, the default, and sets boot_success=0 boot_counter=1.
#   pin boot: GRUB decrements 1 -> 0 and boots the pin entry; `boot` deletes the entry and unsets boot_counter
#     BEFORE anything risky, so every later boot is entry 0 = the newest ostree entry, stock;
#   the pin boot dies before `boot` ran: next boot counter 0 + boot_success 0 -> default=1 = the newest ostree
#     entry (the pin entry is still at 0), stock; `cleanup` there deletes the entry and the counter;
#   a cold pin boot with fewer than 16 threads (bc250-8core-autoreboot will reboot it warm): `boot` defers ONCE,
#     keeps the entry, loads the stock amdgpu and lets that warm reboot bring the pin boot back with 8 cores;
#   `stop` at every shutdown: while the entry still exists, boot_success=0 boot_counter=1 again (greenboot's
#     healthcheck may have unset the counter on success; TODO(verify) what greenboot-healthcheck does to it).
set -u
export LC_ALL=C
R=${PIN_ONCE_ROOT:-} # a stand-in root for the laptop test; empty on the box
D=$R/var/lib/bc5-pin-once
L=$R/var/log/bc5-pin-once
ENTRY=zzz-bc5-pin-once # v3.2: blscfg orders by file name, and this name sorts before ostree-N (README 0443 section 13)
EF=$R/boot/loader/entries/$ENTRY.conf
GENV=$R/boot/grub2/grubenv
KO=$D/amdgpu-pin.ko
CMDLINE=${PIN_ONCE_CMDLINE:-$R/proc/cmdline}
MODE=${1:-boot}
mkdir -p "$L"
LOG=$L/$MODE-$(date +%Y%m%d-%H%M%S).log
exec > >(tee -a "$LOG") 2>&1
say() { echo "pin-once-$MODE $(date +%T): $*"; sync "$LOG" 2> /dev/null || sync; return 0; } # never fails: callers use say in || lists
ge() { grub2-editenv "$GENV" "$@"; }
pinboot() { grep -qw 'bc5.pin_once=1' "$CMDLINE"; }

drop() { # v3.1 (2026-11-25): the arm file, then our counter, then the entry; each synced before the next.
    # A power cut between any two steps ends stock on the newest deployment (README 0443 section 11.1):
    #   after 1: counter 0 + boot_success 0 -> GRUB default=1 = the newest ostree entry (the pin entry is still 0)
    #   after 2: no counter -> GRUB default 0 = the pin entry again, but with no arm file `boot` loads the stock amdgpu
    # Removing the entry first (v3) left counter 0 with the entry gone: default=1 was then the OLDER deployment.
    rm -f "$D/armed"; sync
    [ -e "$D/armed" ] && { say "arm file $D/armed could NOT be removed"; return 1; }
    ge unset boot_counter || say "WARNING: boot_counter could not be unset"
    sync
    rm -f "$EF"; sync
    [ -e "$EF" ] && { say "entry $EF could NOT be removed"; return 1; }
    say "arm file and entry removed, boot_counter unset: every later boot is stock ($(ge list | tr '\n' ' '))"
}

stock() {
    say "loading the STOCK amdgpu instead: $1"
    modprobe amdgpu 2>&1
    if [ ! -d "$R/sys/module/amdgpu" ]; then
        # TODO(verify): whether modprobe.blacklist= on the kernel line also stops a load by name
        local s; s=$(modinfo -n amdgpu)
        say "modprobe did not load it; insmod $s with the kernel line's amdgpu.* values"
        for m in $(modinfo -F depends amdgpu | tr ',' ' '); do modprobe "$m"; done
        insmod "$s" $(tr ' ' '\n' < "$CMDLINE" | sed -n 's/^amdgpu\.//p') 2>&1
    fi
    [ -d "$R/sys/module/amdgpu" ] && say "stock amdgpu loaded" || say "NO amdgpu loaded; reboot for a stock boot"
    exit 0
}

case "$MODE" in
cleanup)
    say "cmdline: $(cat "$CMDLINE")"
    pinboot && { say "the pin boot: bc5-pin-once.service decides"; exit 0; }
    if [ -e "$EF" ] || [ -e "$D/armed" ]; then
        say "a stock boot with the pin entry or the arm file still present (the pin boot did not get to its unit, or arm was undone by hand)"
        drop
    else
        say "nothing to clean"
    fi
    exit 0
    ;;
stop)
    if [ -e "$EF" ] && [ -e "$D/armed" ]; then # only while still armed: a half-dropped entry must not get a counter back
        ge set boot_success=0 boot_counter=1 && sync
        say "entry still armed at shutdown: boot_success=0 boot_counter=1 again ($(ge list | tr '\n' ' '))"
    fi
    exit 0
    ;;
boot) ;;
*) say "usage: $0 boot|cleanup|stop"; exit 1 ;;
esac

say "cmdline: $(cat "$CMDLINE")"
pinboot || { say "not the pin boot; nothing done"; exit 0; }

# the 8-core helper reboots a cold boot that shows fewer than 8 cores; then this boot is not the trial
T=${PIN_ONCE_THREADS:-$(nproc --all)}
if [ "$T" -lt 16 ] && [ ! -e "$D/deferred" ] && [ -e "$D/armed" ]; then
    : > "$D/deferred"; sync
    ge set boot_success=0 boot_counter=1 && sync
    say "only $T threads: bc250-8core-autoreboot is expected to reboot this boot warm. Deferred ONCE: entry kept, boot_counter=1"
    stock "deferred to the next (warm) boot"
fi
[ "$T" -lt 16 ] && say "only $T threads again after one deferral; going ahead anyway"

# 1. every later boot stock, before anything risky; the patched module loads only if the arm file was there
ARMED=0; [ -e "$D/armed" ] && ARMED=1
drop || say "WARNING: the arm file or the entry is still there; the cleanup unit removes it on the next boot"
[ $ARMED = 1 ] || stock "no arm file $D/armed (a boot after a half-finished drop, or disarmed by hand)"
[ -e "$D/armed" ] && stock "the arm file could not be removed, so a hang now would not end stock"

# 2. checks
[ -d "$R/sys/module/amdgpu" ] && { say "amdgpu is already loaded (the blacklist did not hold); nothing done"; exit 0; }
[ -f "$KO" ] || stock "no $KO"
WANT=$(cat "$D/PIN" 2> /dev/null)
GOT=$(md5sum < "$KO" | cut -c1-32)
[ -n "$WANT" ] && [ "$GOT" = "$WANT" ] || stock "md5 $GOT is not PIN ($WANT)"
case "$(cat "$R/sys/kernel/security/lockdown" 2> /dev/null)" in *"[integrity]"* | *"[confidentiality]"*) stock "kernel lockdown is on" ;; esac
# v3.3: SELinux allows module_load only from modules_object_t (README 14); a wrong label means a sure denial
if [ "$(cat "$R/sys/fs/selinux/enforce" 2> /dev/null)" = 1 ]; then
    if [ -n "$R" ]; then LBL=$(cat "$KO.selabel" 2> /dev/null); else LBL=$(stat -c %C "$KO" 2> /dev/null); fi
    say "SELinux enforcing; module label: ${LBL:-unknown}"
    case "$LBL" in *":modules_object_t:"*) ;; *) stock "the module copy is labelled '${LBL:-unknown}', not modules_object_t: insmod would be denied" ;; esac
else
    say "SELinux not enforcing"
fi
[ "$(modinfo -F vermagic "$KO" | cut -d' ' -f1)" = "$(uname -r)" ] || stock "vermagic $(modinfo -F vermagic "$KO") is not $(uname -r)"

# 3. parameters: the kernel line's amdgpu.* (insmod does not read it), then params overriding by name
declare -A P
ORDER=()
add() { local k=${1%%=*}; [ -z "${P[$k]+x}" ] && ORDER+=("$k"); P[$k]=${1#*=}; }
for a in $(tr ' ' '\n' < "$CMDLINE" | sed -n 's/^amdgpu\.//p'); do add "$a"; done
for a in $(cat "$D/params" 2> /dev/null); do add "$a"; done
ARGS=()
for k in "${ORDER[@]}"; do ARGS+=("$k=${P[$k]}"); done

say "dependencies: $(modinfo -F depends "$KO")"
for m in $(modinfo -F depends "$KO" | tr ',' ' '); do modprobe "$m" || stock "modprobe $m failed"; done
say "insmod $KO ${ARGS[*]}"
sync
insmod "$KO" "${ARGS[@]}" &
IP=$!
LIM=${PIN_ONCE_INSMOD_S:-120}
for ((i = 0; i < LIM; i++)); do kill -0 $IP 2> /dev/null || break; sleep 1; done
if kill -0 $IP 2> /dev/null; then
    say "insmod did not return in $LIM s. Kernel lines:"; dmesg | tail -40
    say "rebooting with sysrq b: the next boot is stock (the entry is gone)"
    sync; sleep 1
    echo b > "$R/proc/sysrq-trigger"
    sleep 30
fi
wait $IP
RC=$?
if [ $RC != 0 ] || [ ! -d "$R/sys/module/amdgpu" ]; then
    say "insmod FAILED (rc $RC). Kernel lines:"; dmesg | tail -40
    stock "the pin build did not load"
fi
say "pin build loaded: $(for p in compute_pin console_apertures sched_hw_submission lockup_timeout; do [ -e "$R/sys/module/amdgpu/parameters/$p" ] && printf '%s=%s ' $p "$(cat "$R/sys/module/amdgpu/parameters/$p")"; done)"
dmesg | grep amdgpu | tail -12
say "done; the display manager and the GPU units start after this unit"
