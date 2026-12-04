#!/usr/bin/env bash
# BC5 exp 0443: the compute-pin trial, for the MAINTAINER ONLY (it needs his sudo). One boot, nothing
# written outside ~/bc5-work: the patched module is loaded from this directory with insmod, on a boot
# where the stock amdgpu was kept from loading by a ONE-TIME edit of the kernel line in the GRUB menu
# (experiments/0443-gpu-decides-waits/README.md, "The trial"). The next normal boot is stock again.
#
#   sudo bash ~/bc5-work/exp0443/pin/trial-pin.sh        (from the text login, or over ssh)
# (way B; way A, without the GRUB edit, is trial-pin-live.sh beside it)
#
# Refuses unless: amdgpu is NOT loaded, the kernel line carries the one-time blacklist, the module's
# md5 is the one build-pin.sh reported (PIN file), and the kernel accepts unsigned modules.
set -u
export LC_ALL=C
D=$(cd "$(dirname "$0")" && pwd)
KO=$D/amdgpu-pin.ko
# The first trial differs from today's boot in ONE thing, compute_pin=1 (the top session, 2026-11-22 15:42);
# lockup_timeout=10000 is today's kernel argument (insmod does not read the kernel line). A later boot may
# give others, e.g. TRIAL_PARAMS="compute_pin=1 sched_hw_submission=8 lockup_timeout=10000,60000".
PARAMS=${TRIAL_PARAMS:-compute_pin=1 lockup_timeout=10000}
say() { echo "trial-pin: $*"; }
[ "$(id -u)" = 0 ] || { say "run with sudo"; exit 1; }
grep -qw 'modprobe.blacklist=amdgpu' /proc/cmdline || { say "REFUSED: this boot was not started with the one-time edit (modprobe.blacklist=amdgpu); nothing done"; exit 1; }
[ -d /sys/module/amdgpu ] && { say "REFUSED: amdgpu is already loaded; nothing done"; exit 1; }
[ -f "$KO" ] || { say "REFUSED: no $KO"; exit 1; }
WANT=$(cat "$D/PIN" 2> /dev/null)
GOT=$(md5sum < "$KO" | cut -c1-32)
[ -n "$WANT" ] && [ "$GOT" = "$WANT" ] || { say "REFUSED: $KO md5 $GOT is not the checked build ($WANT)"; exit 1; }
LD=$(cat /sys/kernel/security/lockdown 2> /dev/null)
case "$LD" in *"[integrity]"* | *"[confidentiality]"*) say "REFUSED: kernel lockdown is on ($LD): an unsigned module is refused; nothing done"; exit 1 ;; esac
say "loading the stock dependencies: $(modinfo -F depends amdgpu)"
for m in $(modinfo -F depends amdgpu | tr ',' ' '); do modprobe "$m" || { say "modprobe $m failed; nothing else done; reboot for stock"; exit 2; }; done
say "insmod $KO $PARAMS"
if ! insmod "$KO" $PARAMS; then
    say "insmod FAILED. Kernel lines:"; dmesg | tail -15
    say "back to stock without a reboot: sudo modprobe amdgpu   (or just reboot)"
    exit 3
fi
sleep 2
say "loaded: compute_pin=$(cat /sys/module/amdgpu/parameters/compute_pin) sched_hw_submission=$(cat /sys/module/amdgpu/parameters/sched_hw_submission) lockup_timeout=$(cat /sys/module/amdgpu/parameters/lockup_timeout)"
dmesg | grep -E 'amdgpu' | tail -8
# enabled units that may expect amdgpu at boot (read by facts-pin.sh on 2026-11-22); which of them
# really need the restart is TODO(verify)
for u in ${TRIAL_RESTART_UNITS:-cyan-skillfish-governor-smu.service bc250-cu-live-manager.service bc5-gpu-watch.service bc5-gpu-stall-sampler.service bc5-display-redetect.service}; do
    systemctl cat "$u" > /dev/null 2>&1 && { say "restarting $u"; systemctl restart "$u"; }
done
say "starting the desktop: systemctl isolate graphical.target"
systemctl isolate graphical.target
say "done. Undo: reboot normally (nothing was installed; the one-time edit is gone at the next boot)."
