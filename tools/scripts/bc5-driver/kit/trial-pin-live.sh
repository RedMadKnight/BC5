#!/usr/bin/env bash
# BC5 exp 0443: the compute-pin trial on a NORMAL boot, way A (no GRUB edit), for the MAINTAINER ONLY (his sudo).
# Version 2 (2026-11-22, after the 17:30 try: exit 2, the Plasma session, kmscon and logind kept the GPU open).
# One command over ssh:
#
#   sudo bash ~/bc5-work/exp0443/pin/trial-pin-live.sh
#
# It stops the display manager (multi-user.target), ends the seat's graphical login session (its user units
# and its logind session; never the ssh session it runs in), stops kmscon and the five GPU units, unbinds the
# framebuffer console, waits for logind to let go of the device, unloads the stock amdgpu with `modprobe -r`
# (no --force) and loads the checked pin build from this directory with insmod. If anything still holds amdgpu
# it names it, puts everything back and exits with the stock module still loaded. amdgpu's refcount is printed
# after every step. Nothing is installed or written outside this directory; undo is a normal reboot.
#
# NOT VERIFIED (experiments/0443-gpu-decides-waits/README.md, 8.4): amdgpu's unload on this APU (it may hang
# in the kernel: the script stops waiting after 60 s, exit 4, the way out is a reboot: `sudo -n
# /usr/local/bin/bc5-reboot` over ssh, or the power button); whether a reload without a reboot brings the GPU
# up; that stopping the user's graphical-session.target ends kwin, Xwayland and plasmashell (the script then
# stops, by name, any user unit still holding the device); that logind lets go once the session is gone;
# that autologin starts a new desktop in restore.
#
# Exit: 0 pin build loaded; 1 refused, nothing done; 2 still in use, everything restored, stock amdgpu stays;
# 3 insmod failed (stock reloaded if it would load); 4 the unload did not return (reboot).
set -u
echo "trial-live: REFUSED: closed on 2026-11-23. On the BC-250 the unload reset is a no-op and the reload killed the machine (README 8.7). Use pin-once.sh."; exit 1
export LC_ALL=C
D=$(cd "$(dirname "$0")" && pwd)
KO=$D/amdgpu-pin.ko
PARAMS=${TRIAL_PARAMS:-compute_pin=1 lockup_timeout=10000}
UNITS="cyan-skillfish-governor-smu.service bc250-cu-live-manager.service bc5-gpu-watch.service bc5-gpu-stall-sampler.service bc5-display-redetect.service"
NOBLOCK="bc5-display-redetect.service" # oneshots that wait: started with --no-block in restore (17:30: 25 s)
LOG=$D/live-$(date +%Y%m%d-%H%M%S).log
# Keep going if the ssh connection drops: no HUP, no PIPE, and tee keeps writing the log (-p).
trap '' HUP PIPE
exec > >(tee -p -a "$LOG") 2>&1
say() { echo "trial-live $(date +%T): $*"; }
rc() { cat /sys/module/amdgpu/refcnt 2> /dev/null || echo "-"; }
step() { say "== $* | amdgpu refcnt $(rc)"; }
[ "$(id -u)" = 0 ] || { say "run with sudo"; exit 1; }

# --- 0. Refusals: nothing done yet.
pgrep '^kyty_emulator' > /dev/null && { say "REFUSED: an emulator runs; nothing done"; exit 1; }
[ -f "$KO" ] || { say "REFUSED: no $KO"; exit 1; }
WANT=$(cat "$D/PIN" 2> /dev/null)
GOT=$(md5sum < "$KO" | cut -c1-32)
[ -n "$WANT" ] && [ "$GOT" = "$WANT" ] || { say "REFUSED: $KO md5 $GOT is not the checked build ($WANT)"; exit 1; }
LD=$(cat /sys/kernel/security/lockdown 2> /dev/null)
case "$LD" in *"[integrity]"* | *"[confidentiality]"*) say "REFUSED: kernel lockdown is on ($LD); nothing done"; exit 1 ;; esac
[ -d /sys/module/amdgpu ] || { say "REFUSED: amdgpu is not loaded (use trial-pin.sh on a boot with the GRUB edit)"; exit 1; }
[ -e /sys/module/amdgpu/parameters/compute_pin ] && { say "REFUSED: the loaded amdgpu already has compute_pin; nothing done"; exit 1; }

unit_of() { sed -n 's|^0::||p' "/proc/$1/cgroup" 2> /dev/null | awk -F/ '{print $NF}'; } # the pid's own unit or scope
# Processes with a DRM or KFD node open: one bounded pass over /proc/*/fd (find -lname), one line per pid and node.
holders() {
    timeout 10 find /proc/[0-9]*/fd -maxdepth 1 \( -lname '/dev/dri/*' -o -lname /dev/kfd \) -printf '%h %l\n' 2> /dev/null |
        awk '{split($1, a, "/"); print a[3], $2}' | sort -u -k1,1n -k2 |
        while read -r pid dev; do
            echo "  pid $pid uid $(stat -c %u "/proc/$pid" 2> /dev/null) $(cat "/proc/$pid/comm" 2> /dev/null) [$(unit_of "$pid")]: $dev"
        done
}
# The session this script runs in (the ssh login), read from its own cgroup: session-N.scope. Never touched.
ME_SID=$(unit_of $$ | sed -n 's/^session-\([0-9a-z]*\)\.scope$/\1/p')
# The seat's graphical login sessions: seat0, local, Type wayland/x11, Class user, not ours. The user manager's
# own session (Class manager) and the ssh sessions (Remote yes, Type tty, no seat) never match.
GSESS= GUSERS=
for s in $(loginctl list-sessions --no-legend 2> /dev/null | awk '{print $1}'); do
    [ "$s" = "$ME_SID" ] && continue
    S_Type= S_Class= S_Seat= S_Remote= S_Name=
    while IFS='=' read -r k v; do
        case "$k" in Type) S_Type=$v ;; Class) S_Class=$v ;; Seat) S_Seat=$v ;; Remote) S_Remote=$v ;; Name) S_Name=$v ;; esac
    done < <(loginctl show-session "$s" -p Type -p Class -p Seat -p Remote -p Name 2> /dev/null)
    if [ "${S_Seat:-}" = seat0 ] && [ "${S_Remote:-}" = no ] && [ "${S_Class:-}" = user ] && { [ "${S_Type:-}" = wayland ] || [ "${S_Type:-}" = x11 ]; }; then
        GSESS="$GSESS $s"; case " $GUSERS " in *" ${S_Name} "*) ;; *) GUSERS="$GUSERS ${S_Name}" ;; esac
    fi
done
say "log $LOG; module $KO md5 $GOT; parameters: $PARAMS"
say "boot $(cat /proc/sys/kernel/random/boot_id), kernel $(uname -r); this script's session ${ME_SID:-none} (left alone)"
say "graphical sessions on seat0:${GSESS:- none} (users:${GUSERS:- none})"
step "start; holders:"; holders

UNBOUND= KMS_STOPPED= USER_STOPPED=
restore() { # put back what this script stopped; the desktop comes back through the display manager's autologin
    local v u
    say "restore"
    for v in $UNBOUND; do say "rebinding $v"; echo 1 > "$v/bind" 2> /dev/null; done
    for u in $UNITS; do
        systemctl cat "$u" > /dev/null 2>&1 || continue
        case " $NOBLOCK " in *" $u "*) say "starting $u (--no-block)"; systemctl start --no-block "$u" ;;
        *) say "starting $u"; timeout 60 systemctl start "$u" || say "  $u did not start within 60 s" ;; esac
    done
    for u in $KMS_STOPPED; do say "starting $u (kmscon)"; systemctl start --no-block "$u"; done
    say "systemctl isolate graphical.target (the display manager; autologin starts a new desktop session)"
    systemctl isolate graphical.target
    step "restored"
}
refuse() { # $1 = what was found
    say "UNLOAD NOT TRIED: $1. Holders:"; holders
    say "loginctl sessions:"; loginctl list-sessions --no-legend 2> /dev/null | sed 's/^/  /'
    for c in /sys/kernel/debug/dri/*/clients; do [ -r "$c" ] && { echo "  $c:"; sed 's/^/    /' "$c"; }; done
    restore
    say "nothing changed (the stock amdgpu stays). exit 2"; exit 2
}

# --- 1. The display manager off.
say "step 1: systemctl isolate multi-user.target"
systemctl isolate multi-user.target
step "after step 1"
# --- 2. The seat's graphical login session off: its user units first, then its logind session.
for U in $GUSERS; do
    for t in plasma-workspace.target graphical-session.target; do
        say "step 2: user $U: systemctl --user stop $t (at most 30 s)"
        timeout 30 systemctl --user -M "$U@" stop "$t" 2>&1 | sed 's/^/  /'
    done
done
for s in $GSESS; do say "step 2: loginctl terminate-session $s"; loginctl terminate-session "$s"; done
for _ in $(seq 1 15); do
    left=; for s in $GSESS; do loginctl show-session "$s" > /dev/null 2>&1 && left="$left $s"; done
    [ -z "$left" ] && break; sleep 1
done
[ -n "${left:-}" ] && say "  sessions still present after 15 s:$left"
# Any user unit of those users still holding the device is stopped by name (it is shown first).
for U in $GUSERS; do
    UID_U=$(id -u "$U" 2> /dev/null) || continue
    for unit in $(holders | awk -v u="$UID_U" '$4 == u {print $0}' | sed -n 's/.*\[\(.*\.service\)\].*/\1/p' | sort -u); do
        case "$unit" in user@*.service | session-*.scope) continue ;; esac
        say "step 2: user $U: unit $unit still holds the device; systemctl --user stop $unit"
        timeout 20 systemctl --user -M "$U@" stop "$unit" && USER_STOPPED="$USER_STOPPED $unit"
    done
done
step "after step 2"
# --- 3. The five GPU units off.
for u in $UNITS; do systemctl cat "$u" > /dev/null 2>&1 && { say "step 3: stopping $u"; timeout 60 systemctl stop "$u"; }; done
step "after step 3"
# --- 4. kmscon off: the units of the running kmscon processes, read from their cgroups (kmscon 10.1.2's
#        kmsconvt@.service runs `kmscon --vt=%I --no-switchvt`, IgnoreOnIsolate=yes, so step 1 leaves it).
for pid in $(pgrep -x kmscon); do
    u=$(unit_of "$pid")
    case "$u" in *.service) ;; *) say "step 4: kmscon pid $pid is in $u, not a service; left alone"; continue ;; esac
    case " $KMS_STOPPED " in *" $u "*) continue ;; esac
    say "step 4: stopping $u (kmscon pid $pid)"; systemctl stop "$u" && KMS_STOPPED="$KMS_STOPPED $u"
done
step "after step 4"
# --- 5. The framebuffer console off amdgpu's fbdev.
for v in /sys/class/vtconsole/vtcon*; do
    [ -f "$v/bind" ] || continue
    if grep -qi 'frame buffer' "$v/name" 2> /dev/null && [ "$(cat "$v/bind")" = 1 ]; then
        say "step 5: unbinding $v ($(cat "$v/name"))"
        echo 0 > "$v/bind" && UNBOUND="$UNBOUND $v"
    fi
done
step "after step 5"
# --- 6. Wait (at most 20 s) for logind and anything else to let go: no holder and refcount 0.
for _ in $(seq 1 20); do [ -z "$(holders)" ] && [ "$(rc)" = 0 ] && break; sleep 1; done
step "after step 6 (module holders: $(ls /sys/module/amdgpu/holders 2> /dev/null | tr '\n' ' '))"
H=$(holders)
[ -n "$H" ] && refuse "processes still hold the GPU"
[ "$(rc)" = 0 ] || refuse "amdgpu refcount $(rc) with no process holding a node"
# --- 7. The unload, bounded: modprobe -r in the background, at most 60 s.
say "step 7: modprobe -r amdgpu (no --force; at most 60 s)"
modprobe -r amdgpu & MP=$!
for _ in $(seq 1 60); do kill -0 $MP 2> /dev/null || break; sleep 1; done
if kill -0 $MP 2> /dev/null; then
    say "THE UNLOAD DID NOT RETURN in 60 s (pid $MP, state $(cut -d' ' -f3 /proc/$MP/stat 2> /dev/null)). Kernel lines:"
    dmesg | tail -20
    say "do not wait. Way out: reboot (from the laptop: ssh bc250 sudo -n /usr/local/bin/bc5-reboot; or the power button). The next boot is stock. exit 4"
    exit 4
fi
wait $MP; MRC=$?
if [ -d /sys/module/amdgpu ]; then refuse "modprobe -r rc $MRC, amdgpu still loaded"; fi
say "amdgpu unloaded (rc $MRC). Kernel lines:"; dmesg | tail -8
# --- 8. The pin build.
say "step 8: loading the stock dependencies: $(modinfo -F depends amdgpu)"
for m in $(modinfo -F depends amdgpu | tr ',' ' '); do modprobe "$m" || say "modprobe $m failed"; done
say "insmod $KO $PARAMS"
if ! insmod "$KO" $PARAMS; then
    say "insmod FAILED. Kernel lines:"; dmesg | tail -15
    say "loading the stock amdgpu again: modprobe amdgpu"
    modprobe amdgpu || say "the stock amdgpu did not load either: no GPU until a reboot"
    restore
    say "exit 3 (reboot for a clean stock boot)"; exit 3
fi
sleep 3
say "loaded: compute_pin=$(cat /sys/module/amdgpu/parameters/compute_pin) sched_hw_submission=$(cat /sys/module/amdgpu/parameters/sched_hw_submission) lockup_timeout=$(cat /sys/module/amdgpu/parameters/lockup_timeout)"
dmesg | grep amdgpu | tail -8
# --- 9. Everything back on.
restore
say "done. The pin build runs until the next reboot. Undo: reboot normally."
exit 0
