#!/usr/bin/env bash
# Origin: BC5 exp 0448 notes, pinperm/standin-bc5-pin.sh (md5 f340be8f64d4ebcb65c2a566ebcfd263), copied unchanged except this line on 2026-12-02.
# Laptop stand-in test of bc5-pin v1: a fake root, stubbed system tools, and the box's GRUB simulated as in
# exp 0443 kit/standin-pin-once.sh (the greenboot block, then Fedora blscfg's file-name order via pin-once.sh order).
#   bash standin-bc5-pin.sh PINONCE_KIT_DIR [BC5PIN_DIR]
set -u
KIT=$1
HERE=${2:-$(cd "$(dirname "$0")" && pwd)}
T=$(mktemp -d)
export BC5PIN_ROOT=$T/root PIN_ONCE_ROOT=$T/root
R=$BC5PIN_ROOT
S=$T/stub; mkdir -p "$S"
export PATH=$S:$PATH
export STUB_KV=7.3.5-ogc3.1.fc45.x86_64
export BC5PIN_HEALTH_S=3 BC5PIN_SELFTEST_S=2 # the box: 180 and 30 (each loop step is ~10 process starts; slow on the laptop)
cat > "$S/grub2-editenv" << 'EOF'
#!/usr/bin/env bash
f=$1; shift; c=$1; shift
touch "$f"
case $c in
list) grep -v '^#' "$f" ;;
set) for kv in "$@"; do k=${kv%%=*}; grep -v "^$k=" "$f" > "$f.n"; echo "$kv" >> "$f.n"; mv "$f.n" "$f"; done ;;
unset) for k in "$@"; do grep -v "^$k=" "$f" > "$f.n"; mv "$f.n" "$f"; done ;;
esac
# keep the block 1024 bytes as the real tool does (pin-once check refuses any other size)
[ "$c" = list ] || { { echo "# GRUB Environment Block"; grep -v '^#' "$f"; } > "$f.n"; s=$(stat -c %s "$f.n"); head -c $((1024 - s)) /dev/zero | tr '\0' '#' >> "$f.n"; mv "$f.n" "$f"; }
EOF
cat > "$S/systemctl" << 'EOF'
#!/usr/bin/env bash
case "$1" in
is-enabled) shift; q=0; [ "$1" = -q ] && { q=1; shift; }; [ -e "$BC5PIN_ROOT/etc/systemd/system/$1" ] && { [ $q = 1 ] || echo enabled; exit 0; }; [ $q = 1 ] || echo disabled; exit 1 ;;
is-active) [ -e "$BC5PIN_ROOT/stub-dm-active" ] && { echo active; exit 0; }; echo inactive; exit 3 ;;
reboot) echo "[stub systemctl reboot]"; : > "$BC5PIN_ROOT/stub-rebooted" ;;
*) echo "[stub systemctl $*]" >&2 ;;
esac
exit 0
EOF
cat > "$S/findmnt" << 'EOF'
#!/usr/bin/env bash
case "$*" in *FSTYPE*) echo ext4 ;; *OPTIONS*) echo rw,relatime ;; esac
EOF
cat > "$S/modinfo" << 'EOF'
#!/usr/bin/env bash
case "$*" in
"-F vermagic "*) echo "${STUB_MODKV:-$STUB_KV} SMP preempt mod_unload" ;;
"-F depends "*) echo "drm_ttm_helper,gpu-sched" ;;
"-F parm "*) printf 'compute_pin:x (int)\nnum_kcq:x (int)\nbc5_vm_nohole:x (int)\nlockup_timeout:x\n' ;;
"-n amdgpu") echo "$BC5PIN_ROOT/lib/modules/amdgpu.ko.xz" ;;
*) echo "" ;;
esac
EOF
printf '#!/usr/bin/env bash\necho "$STUB_KV"\n' > "$S/uname"
printf '#!/usr/bin/env bash\necho "${STUB_THREADS:-16}"\n' > "$S/nproc"
cat > "$S/insmod" << 'EOF'
#!/usr/bin/env bash
echo "[stub insmod $*]"
[ "${STUB_INSMOD_FAIL:-0}" = 1 ] && { echo "insmod: ERROR: could not insert module: Invalid parameters"; exit 1; }
P=$BC5PIN_ROOT/sys/module/amdgpu/parameters; mkdir -p "$P"
case "$1" in *amdgpu-pin.ko)
    for p in compute_pin num_kcq bc5_vm_nohole; do echo 0 > "$P/$p"; done
    [ "${STUB_NOSELFTEST:-0}" = 1 ] || echo "amdgpu 0000:01:00.0: BC5 0003: doorbell self-test passed: 11 compute rings, each moved only itself" >> "$BC5PIN_ROOT/kmsg" ;;
esac
for a in "${@:2}"; do echo "${a#*=}" > "$P/${a%%=*}"; done
[ -n "${STUB_GPULINE:-}" ] && echo "$STUB_GPULINE" >> "$BC5PIN_ROOT/kmsg"
exit 0
EOF
cat > "$S/modprobe" << 'EOF'
#!/usr/bin/env bash
echo "[stub modprobe $*]"; [ "$1" = amdgpu ] && mkdir -p "$BC5PIN_ROOT/sys/module/amdgpu/parameters"; exit 0
EOF
cat > "$S/install" << 'EOF'
#!/usr/bin/env bash
d=0; a=()
while [ $# -gt 0 ]; do case $1 in -d) d=1 ;; -m) shift ;; *) a+=("$1") ;; esac; shift; done
if [ $d = 1 ]; then mkdir -p "${a[@]}"; else n=${#a[@]}; cp "${a[@]:0:n-1}" "${a[n-1]}"; fi
EOF
printf '#!/usr/bin/env bash\ncat "$BC5PIN_ROOT/kmsg" 2> /dev/null\n' > "$S/journalctl"
cat > "$S/loginctl" << 'EOF'
#!/usr/bin/env bash
[ -e "$BC5PIN_ROOT/stub-session" ] || exit 0
case "$1" in list-sessions) echo " 1 1000 u seat0 2987 user tty1 no -" ;; show-session) cat "$BC5PIN_ROOT/stub-session" ;; esac
EOF
for c in ostree pgrep dmesg; do printf '#!/usr/bin/env bash\nexit 1\n' > "$S/$c"; done
for c in logger sleep; do printf '#!/usr/bin/env bash\nexit 0\n' > "$S/$c"; done
cat > "$S/chcon" << 'EOF'
#!/usr/bin/env bash
for a in "$@"; do f=$a; done; echo "system_u:object_r:modules_object_t:s0" > "$f.selabel"
EOF
chmod +x "$S"/*
[ "$(python3 -c 'print(7)' 2> /dev/null)" = 7 ] || { printf '%s\n' '#!/usr/bin/env bash' 'exec python "$@"' > "$S/python3"; chmod +x "$S/python3"; }

# the fake box
mkdir -p "$R/boot/loader/entries" "$R/boot/grub2" "$R/run" "$R/proc" "$R/sys/kernel/security" "$R/sys/fs/selinux" "$R/lib/modules" "$R/etc/systemd/system" "$T/src"
: > "$R/run/ostree-booted"
echo "[none] integrity confidentiality" > "$R/sys/kernel/security/lockdown"
echo 1 > "$R/sys/fs/selinux/enforce"; echo "system_u:object_r:modules_object_t:s0" > "$R/lib/modules/amdgpu.ko.xz.selabel"
mkentries() { # $1 = deployment tag; ostree-3 is the newest (booted), ostree-1 the oldest
    rm -f "$R"/boot/loader/entries/ostree-*.conf
    for n in 1 2 3; do
        printf 'title Bazzite (ostree:%s)\nversion %s\noptions root=UUID=x rw ostree=/ostree/boot.1/default/%s%s/0 amdgpu.lockup_timeout=10000\nlinux /v%s\n' $((3 - n)) $n "$1" $n $n > "$R/boot/loader/entries/ostree-$n.conf"
    done
}
mkentries d
cat > "$R/boot/grub2/grub.cfg" << 'EOF'
insmod increment
if [ -n "${boot_counter}" -a "${boot_success}" = "0" ]; then
  if  [ "${boot_counter}" = "0" -o "${boot_counter}" = "-1" ]; then
    set default=1
    set boot_counter=-1
  else
    decrement boot_counter
  fi
  save_env boot_counter
fi
set boot_success=0
save_env boot_success
blscfg
EOF
GE() { grub2-editenv "$R/boot/grub2/grubenv" "$@"; }
pad() { local n; n=$(stat -c %s "$R/boot/grub2/grubenv"); head -c $((1024 - n)) /dev/zero | tr '\0' '#' >> "$R/boot/grub2/grubenv"; }
printf '# GRUB Environment Block\nboot_success=1\n' > "$R/boot/grub2/grubenv"; pad
printf 'fakeko BC5 0003: doorbell self-test passed: %%d compute rings\n' > "$T/src/amdgpu-pin.ko"
md5sum < "$T/src/amdgpu-pin.ko" | cut -c1-32 > "$T/src/PIN"
cp "$KIT/pin-once.sh" "$KIT/pin-once-boot.sh" "$T/src/"
BP=$R/var/lib/bc5-pin/bc5-pin
U() { INVOCATION_ID=standin bash "$BP" "$@" 2>&1 | grep -v '^\[stub' | sed 's/^/    /'; } # as a unit
C() { bash "$HERE/bc5-pin" "$@" 2>&1 | grep -v '^\[stub' | sed 's/^/  > /'; }             # as root by hand

grub() { # the box's block, then blscfg order; a new boot: /run and /sys/module and the kernel log are fresh
    local c s def=0 f
    c=$(GE list | sed -n 's/^boot_counter=//p'); s=$(GE list | sed -n 's/^boot_success=//p')
    if [ -n "$c" ] && [ "$s" = 0 ]; then
        if [ "$c" = 0 ] || [ "$c" = -1 ]; then def=1; c=-1; else c=$((c - 1)); fi
        GE set boot_counter=$c
    fi
    GE set boot_success=0
    f=$(PIN_ONCE_ROOT=$R bash "$KIT/pin-once.sh" order | grep -v '^DROPPED' | sed -n "$((def + 1))p")
    sed -n 's/^options //p' "$f" > "$R/proc/cmdline"
    rm -rf "$R/sys/module" "$R/run/bc5-pin" "$R/stub-rebooted" "$R/stub-dm-active" "$R/stub-session"; : > "$R/kmsg"
    echo "  GRUB: env $(GE list | tr '\n' ' ')-> default $def = $(basename "$f")"
}
units() { # bc5-pin.service, greenboot's healthcheck (clears the counter), the desktop, bc5-pin-health.service
    [ -f "$BP" ] || { echo "    (not installed)"; return; }
    U boot
    [ -e "$R/stub-rebooted" ] && return
    [ -d "$R/sys/module/amdgpu" ] || mkdir -p "$R/sys/module/amdgpu/parameters" # stock boot: udev loads it
    GE set boot_success=1; GE unset boot_counter # greenboot-healthcheck: GREEN
    [ "${NODESKTOP:-0}" = 1 ] || { : > "$R/stub-dm-active"; printf 'Seat=seat0\nType=wayland\nClass=user\nState=active\n' > "$R/stub-session"; }
    [ -n "${LATEGPU:-}" ] && echo "$LATEGPU" >> "$R/kmsg"
    grep -qw bc5.pin=1 "$R/proc/cmdline" && U health
}
shut() { [ -f "$BP" ] && U stop; :; }
state() { echo "  => entry: $([ -e "$R/boot/loader/entries/zzz-bc5-pin.conf" ] && echo PRESENT || echo gone); flag: $([ -e "$R/var/lib/bc5-pin/enabled" ] && echo on || echo off); env: $(GE list | tr '\n' ' '); module: $([ -e "$R/sys/module/amdgpu/parameters/compute_pin" ] && echo pin || { [ -d "$R/sys/module/amdgpu" ] && echo stock || echo none; }); nohole: $(cat "$R/sys/module/amdgpu/parameters/bc5_vm_nohole" 2> /dev/null || echo -); rebooted: $([ -e "$R/stub-rebooted" ] && echo yes || echo no)"; }
fresh() { # back to an installed, enabled box after a clean stock boot
    C disable > /dev/null; mkentries d; rm -f "$R/run/ostree/staged-deployment"
    printf '# GRUB Environment Block\nboot_success=1\n' > "$R/boot/grub2/grubenv"; pad
    sed -n 's/^options //p' "$R/boot/loader/entries/ostree-3.conf" > "$R/proc/cmdline"; rm -rf "$R/sys/module"; mkdir -p "$R/sys/module/amdgpu/parameters"
    C enable | grep -E 'REFUSED|enabled\.|grubenv:'
}
cycle() { grub; units; state; } # one boot (GRUB, units, health), then the state

sed -n 's/^options //p' "$R/boot/loader/entries/ostree-3.conf" > "$R/proc/cmdline"; mkdir -p "$R/sys/module/amdgpu/parameters"
echo "=== S0 install, enable refused while pin-once is armed, then enable"
C install "$T/src"
: > "$R/etc/systemd/system/bc5-pin-once.service"; C enable | grep REFUSED; rm -f "$R/etc/systemd/system/bc5-pin-once.service"
C enable; state
echo "=== S1 warm pinned boots: pinned, healthy, nohole 3, counter back to 1 each time"
cycle; shut; cycle; shut; state
echo "=== S2 power cut while healthy, cold boot with 12 threads ends before its verdict (8-core helper), then warm"
cycle; export STUB_THREADS=12; grub; U boot; shut; state; export STUB_THREADS=16; cycle; shut # cold: the helper reboots while health still waits
echo "=== S3 a pinned boot hangs before any unit (power button): stock, and stays stock"
fresh; grub; state; grub; units; state; shut; cycle; shut; cycle
echo "=== S4 hang after insmod (risky window, no verdict, power cut): stock, stays stock"
fresh; grub; U boot; state; cycle; shut; cycle
echo "=== S4b hang AFTER greenboot cleared the counter (no counter, boot_success 1, power cut): the marker stops the loop"
fresh; grub; U boot; GE set boot_success=1; GE unset boot_counter; state; cycle; shut; cycle
echo "=== S5 self-test line missing: off, one reboot, then stock"
fresh; STUB_NOSELFTEST=1 cycle; shut; cycle
echo "=== S6 a GPU kernel line during start (after the desktop came up)"
fresh; LATEGPU="amdgpu 0000:01:00.0: amdgpu: ring comp_1.0.0 timeout, signaled seq=1, emitted seq=2" cycle; shut; cycle
echo "=== S7 no desktop within the health window"
fresh; NODESKTOP=1 cycle; shut; cycle
echo "=== S8 insmod fails: off at once, stock amdgpu loaded in the same boot"
fresh; STUB_INSMOD_FAIL=1 cycle; shut; cycle
echo "=== S9 an update staged while pinned; finalize rewrites the entries with a new kernel"
fresh; cycle; mkdir -p "$R/run/ostree"; : > "$R/run/ostree/staged-deployment"; shut; rm -f "$R/run/ostree/staged-deployment"
rm -f "$R/boot/loader/entries/zzz-bc5-pin.conf"; mkentries n; export STUB_KV=7.4.0-new.fc45.x86_64; cycle; shut; cycle; export STUB_KV=7.3.5-ogc3.1.fc45.x86_64
echo "=== S10 /boot/loader swapped without a staged deployment (the entry vanishes, counter 1)"
fresh; cycle; shut; rm -f "$R/boot/loader/entries/zzz-bc5-pin.conf"; mkentries m; cycle; shut; cycle
echo "=== S11 disable by hand on a healthy pinned boot, then enable again from that same boot"
fresh; cycle; C disable; state; C enable | grep -E 'REFUSED|enabled\.'; shut; cycle; shut
echo "=== S12 power cut inside disable after the flag (counter 1, entry present): the entry boots without the flag"
fresh; cycle; shut; rm -f "$R/var/lib/bc5-pin/enabled"; cycle; cycle
echo "=== S13 greenboot clears the counter after our verdict + power cut: the next pinned boot re-arms 0 before insmod"
fresh; cycle; GE unset boot_counter; GE set boot_success=1; cycle
echo "=== S14 a warm pinned boot shut down by hand before its verdict"
fresh; grub; U boot; shut; cycle
echo "=== S15 enable refused: module for another kernel"
C disable > /dev/null; STUB_MODKV=7.2.0-old.fc45.x86_64 C enable | grep REFUSED
echo "=== S16 status, uninstall"
C status | head -6; C uninstall; ls "$R/var/lib" "$R/etc/systemd/system"; state
rm -rf "$T"
