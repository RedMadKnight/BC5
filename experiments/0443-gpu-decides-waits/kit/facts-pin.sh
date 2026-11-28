#!/usr/bin/env bash
# BC5 exp 0443: the read-only facts the compute-pin trial depends on. NO ROOT, no sudo;
# changes nothing. Run on the box on the top's word.
#   facts-pin.sh > ~/bc5-work/exp0443/facts-$(date +%Y%m%d-%H%M).txt 2>&1
set -u
export LC_ALL=C
KV=$(uname -r)
sec() { printf '\n== %s\n' "$*"; }
sec "kernel and image"
uname -a; cat /proc/version; rpm-ostree status 2> /dev/null | sed -n '1,40p'
cat /proc/cmdline
sec "kernel package (source tag check: release ogcN)"
rpm -q kernel kernel-core kernel-devel 2> /dev/null
rpm -q --changelog kernel-core 2> /dev/null | head -15
sec "Secure Boot and lockdown"
mokutil --sb-state 2> /dev/null || echo "mokutil: not available or failed"
cat /sys/kernel/security/lockdown 2> /dev/null || echo "lockdown: not readable"
grep -E '^CONFIG_MODULE_SIG(_FORCE|_ALL)?=' "/usr/src/kernels/$KV/.config" 2> /dev/null
sec "amdgpu in the initramfs"
INITRD=/usr/lib/modules/$KV/initramfs.img
ls -l "$INITRD" 2> /dev/null
if command -v lsinitrd > /dev/null; then lsinitrd "$INITRD" 2> /dev/null | grep -E 'amdgpu|drm' | head -20
else echo "no lsinitrd"; fi
sec "when amdgpu loaded this boot (first kernel lines, root mount)"
dmesg 2> /dev/null | grep -m 12 -E '\[drm\] amdgpu|amdgpu [0-9a-f:.]+: amdgpu: |Initialized amdgpu|EXT4-fs|btrfs|composefs|initrd|Switching root|Run /init' || echo "dmesg not readable"
journalctl -b -o short-monotonic --no-pager 2> /dev/null | grep -m 8 -E 'Switching root|amdgpu.*Initialized|initrd-switch-root' || true
sec "the module: file, params, deps, softdeps, signer"
modinfo -n amdgpu; modinfo -F depends amdgpu; modinfo -F softdep amdgpu; modinfo -F signer amdgpu
modinfo -F vermagic amdgpu; modinfo -F srcversion amdgpu
for p in compute_pin sched_hw_submission lockup_timeout num_kcq; do printf '%s=' $p; cat /sys/module/amdgpu/parameters/$p 2> /dev/null || echo "(absent)"; done
sec "depmod search order"
cat /usr/lib/depmod.d/*.conf /etc/depmod.d/*.conf 2> /dev/null || echo "no depmod.d files"
ls -d "/usr/lib/modules/$KV/updates" "/usr/lib/modules/$KV/extra" 2> /dev/null
sec "modprobe blacklists and options for amdgpu"
grep -rs amdgpu /usr/lib/modprobe.d /etc/modprobe.d /run/modprobe.d 2> /dev/null
sec "rpm-ostree usroverlay (help only; not run)"
rpm-ostree usroverlay --help 2> /dev/null | head -20
findmnt /usr; findmnt -n -o OPTIONS /usr
sec "boot loader (the one-time edit needs the GRUB menu)"
ls /boot/loader/entries 2> /dev/null
cat /boot/grub2/grubenv 2> /dev/null | grep -v '^#' || echo "grubenv not readable"
sec "units that need amdgpu (restart after a late load)"
systemctl list-unit-files --no-pager 2> /dev/null | grep -iE 'bc250|bc5|gpu|governor|amdgpu|plasmalogin|display-manager'
systemctl get-default
sec "toolchains (for build-pin.sh)"
for e in host ubuntu fedora; do
    if [ $e = host ]; then c="bash -c"; else c="distrobox enter $e -- bash -c"; fi
    printf '%s: ' $e; $c 'command -v gcc > /dev/null && gcc -dumpfullversion || echo "no gcc"; for t in make bison flex bc perl git xz pahole zstd patch modinfo; do command -v $t > /dev/null || printf "missing %s " $t; done; for d in /usr/src/kernels/$(uname -r) /run/host/usr/src/kernels/$(uname -r); do [ -f $d/Module.symvers ] && printf "kdir %s " $d; done; echo' < /dev/null 2> /dev/null
done
grep -E '^CONFIG_DEBUG_INFO_BTF_MODULES=' "/usr/src/kernels/$KV/.config" 2> /dev/null
