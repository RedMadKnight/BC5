#!/usr/bin/env bash
# Laptop stand-in test of pin-once v3: a fake root, stubbed system tools, and a simulation of the box's GRUB
# (grub.cfg lines 73-92 + blscfg ordering by version, default index 0 unless the block sets 1).
set -u
KIT=$1
T=$(mktemp -d)
export PIN_ONCE_ROOT=$T/root
R=$PIN_ONCE_ROOT
S=$T/stub; mkdir -p "$S"
export PATH=$S:$PATH
export STUB_KV=7.3.4-ogc10.1.fc45.x86_64
cat > "$S/grub2-editenv" << 'EOF'
#!/usr/bin/env bash
f=$1; shift; c=$1; shift
touch "$f"
case $c in
list) grep -v '^#' "$f" ;;
set) for kv in "$@"; do k=${kv%%=*}; grep -v "^$k=" "$f" > "$f.n"; echo "$kv" >> "$f.n"; mv "$f.n" "$f"; done ;;
unset) for k in "$@"; do grep -v "^$k=" "$f" > "$f.n"; mv "$f.n" "$f"; done ;;
esac
EOF
cat > "$S/systemctl" << 'EOF'
#!/usr/bin/env bash
echo "[stub systemctl $*]" >&2; [ "$1" = is-enabled ] && exit 1; exit 0
EOF
cat > "$S/findmnt" << 'EOF'
#!/usr/bin/env bash
case "$*" in *FSTYPE*) echo ext4 ;; *OPTIONS*) echo rw,relatime ;; esac
EOF
cat > "$S/modinfo" << 'EOF'
#!/usr/bin/env bash
case "$*" in "-F vermagic "*) echo "${STUB_MODKV:-$STUB_KV} SMP preempt mod_unload" ;; "-F depends "*) echo "drm_ttm_helper,gpu-sched" ;; "-n amdgpu") echo "$PIN_ONCE_ROOT/lib/modules/amdgpu.ko.xz" ;; *) echo "" ;; esac
EOF
cat > "$S/uname" << 'EOF'
#!/usr/bin/env bash
echo "$STUB_KV"
EOF
cat > "$S/nproc" << 'EOF'
#!/usr/bin/env bash
echo "${STUB_THREADS:-16}"
EOF
cat > "$S/insmod" << 'EOF'
#!/usr/bin/env bash
echo "[stub insmod $*]"; mkdir -p "$PIN_ONCE_ROOT/sys/module/amdgpu/parameters"; for a in "${@:2}"; do echo "${a#*=}" > "$PIN_ONCE_ROOT/sys/module/amdgpu/parameters/${a%%=*}"; done
EOF
cat > "$S/modprobe" << 'EOF'
#!/usr/bin/env bash
echo "[stub modprobe $*]"; [ "$1" = amdgpu ] && mkdir -p "$PIN_ONCE_ROOT/sys/module/amdgpu/parameters"; exit 0
EOF
cat > "$S/install" << 'EOF'
#!/usr/bin/env bash
# the laptop's NTFS refuses chmod; modes are not what this test checks
d=0; a=()
while [ $# -gt 0 ]; do case $1 in -d) d=1 ;; -m) shift ;; *) a+=("$1") ;; esac; shift; done
if [ $d = 1 ]; then mkdir -p "${a[@]}"; else n=${#a[@]}; cp "${a[@]:0:n-1}" "${a[n-1]}"; fi
EOF
for c in ostree pgrep dmesg; do printf '#!/usr/bin/env bash\nexit 1\n' > "$S/$c"; done
cat > "$S/chcon" << 'EOF'
#!/usr/bin/env bash
# stand-in: --reference=<stock> FILE -> FILE.selabel gets the stock module's context; STUB_CHCON_FAIL=1 makes it fail
[ "${STUB_CHCON_FAIL:-0}" = 1 ] && { echo "chcon: failed" >&2; exit 1; }
for a in "$@"; do f=$a; done; echo "system_u:object_r:modules_object_t:s0" > "$f.selabel"
EOF
chmod +x "$S"/*

# the fake box
mkdir -p "$R/boot/loader/entries" "$R/boot/grub2" "$R/run" "$R/proc" "$R/sys/kernel/security" "$T/src"
: > "$R/run/ostree-booted"
echo "none [integrity] confidentiality" > /dev/null; echo "[none] integrity confidentiality" > "$R/sys/kernel/security/lockdown"
for n in 1 2 3; do
    printf 'title Bazzite (ostree:%s)\nversion %s\noptions root=UUID=x rw ostree=/ostree/boot.1/default/d%s/0 amdgpu.lockup_timeout=10000\nlinux /v%s\n' $((3 - n)) $n $n $n > "$R/boot/loader/entries/ostree-$n.conf"
done
cat > "$R/boot/grub2/grub.cfg" << 'EOF'
if [ -f ${config_directory}/grubenv ]; then
  load_env -f ${config_directory}/grubenv
elif [ -s $prefix/grubenv ]; then
  load_env
fi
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
printf '# GRUB Environment Block\nboot_success=1\n' > "$R/boot/grub2/grubenv"
pad() { local n; n=$(stat -c %s "$R/boot/grub2/grubenv"); head -c $((1024 - n)) /dev/zero | tr '\0' '#' >> "$R/boot/grub2/grubenv"; }
pad
echo fakeko > "$T/src/amdgpu-pin.ko"; md5sum < "$T/src/amdgpu-pin.ko" | cut -c1-32 > "$T/src/PIN"
cp "$KIT/pin-once-boot.sh" "$T/src/"
GE() { grub2-editenv "$R/boot/grub2/grubenv" "$@"; }

grub() { # the box's block, then blscfg order (version descending), default 0 unless set to 1
    local c s def=0 f
    c=$(GE list | sed -n 's/^boot_counter=//p'); s=$(GE list | sed -n 's/^boot_success=//p')
    if [ -n "$c" ] && [ "$s" = 0 ]; then
        if [ "$c" = 0 ] || [ "$c" = -1 ]; then def=1; c=-1; else c=$((c - 1)); fi
        GE set boot_counter=$c
    fi
    GE set boot_success=0
    f=$(bash "$KIT/pin-once.sh" order | grep -v '^DROPPED' | sed -n "$((def + 1))p") # v3.2: Fedora blscfg's file-name order
    sed -n 's/^options //p' "$f" > "$R/proc/cmdline"
    rm -rf "$R/sys/module"
    echo "GRUB: env before boot $(GE list | tr '\n' ' ') -> default $def = $(basename "$f")"
}
[ "$(python3 -c 'print(7)' 2> /dev/null)" = 7 ] || { printf '%s\n' '#!/usr/bin/env bash' 'exec python "$@"' > "$T/stub/python3"; chmod +x "$T/stub/python3"; } # the laptop's Python is "python" (its python3 is a store alias that exits 0)
bootunits() { # the cleanup unit, then the pin unit if the kernel line says so (as systemd would)
    [ -f "$R/var/lib/bc5-pin-once/pin-once-boot.sh" ] || { echo "units: no /var/lib copy, nothing runs"; return; }
    bash "$R/var/lib/bc5-pin-once/pin-once-boot.sh" cleanup | sed 's/^/  /'
    grep -qw bc5.pin_once=1 "$R/proc/cmdline" && bash "$R/var/lib/bc5-pin-once/pin-once-boot.sh" boot | sed 's/^/  /'
}
shut() { [ -f "$R/var/lib/bc5-pin-once/pin-once-boot.sh" ] && bash "$R/var/lib/bc5-pin-once/pin-once-boot.sh" stop | sed 's/^/  /'; :; }
login() { GE set boot_success=1; } # grub-boot-success after a login
# the stand-in copies pin-once-boot.sh to /var/lib; it reads PIN_ONCE_ROOT, so the same file works
state() { echo "  => entry: $([ -e "$R/boot/loader/entries/zzz-bc5-pin-once.conf" ] && echo PRESENT || echo gone); env: $(GE list | tr '\n' ' '); compute_pin: $(cat "$R/sys/module/amdgpu/parameters/compute_pin" 2> /dev/null || echo -)"; }
arm() { sed -n 's/^options //p' "$R/boot/loader/entries/ostree-3.conf" > "$R/proc/cmdline"; bash "$KIT/pin-once.sh" arm "$T/src" 2>&1 | grep -v '^\[stub' | sed 's/^/  /'; }
reset() { bash "$KIT/pin-once.sh" disarm 2>/dev/null > /dev/null; rm -rf "$R/var"; printf 'boot_success=1\n' > "$R/boot/grub2/grubenv"; pad; }

sed -n 's/^options //p' "$R/boot/loader/entries/ostree-3.conf" > "$R/proc/cmdline"
echo "=== S0 check as root stand-in";bash "$KIT/pin-once.sh" check "$T/src" 2>&1 | grep -v '^\[stub' | sed 's/^/  /'
echo "=== S1 arm, warm pin boot succeeds, then two normal boots"
arm; state; grub; bootunits; state; login; shut; grub; bootunits; state; grub; state
echo "=== S2 arm, the pin boot dies before its units (power button), then normal boots"
reset; arm; grub; state; grub; bootunits; state; login; shut; grub; state
echo "=== S3 arm, cold pin boot with 8 threads (deferral), the helper's warm reboot, then normal"
reset; arm; STUB_THREADS=8; export STUB_THREADS; grub; bootunits; state; login; shut; STUB_THREADS=16; grub; bootunits; state; shut; grub; state
echo "=== S4 arm, then disarm before any reboot"
reset; arm; bash "$KIT/pin-once.sh" disarm 2>&1 | grep -v '^\[stub' | sed 's/^/  /'; state; grub; state
echo "=== S5 refusals: a foreign boot_counter, a wrong vermagic"
reset; GE set boot_counter=3; sed -n 's/^options //p' "$R/boot/loader/entries/ostree-3.conf" > "$R/proc/cmdline"; STUB_MODKV=7.3.4-ogc8.1.fc45.x86_64 bash "$KIT/pin-once.sh" arm "$T/src" 2>&1 | grep REFUSED | sed 's/^/  /'; state
echo "=== S6 power cut inside drop: after step 1 (arm file gone; counter 0, boot_success 0, entry present)"
reset; arm; grub; rm -f "$R/var/lib/bc5-pin-once/armed"; state; grub; bootunits; state; login; shut; grub; state
echo "=== S7 power cut inside drop: after step 2 (arm file gone, counter unset, entry present)"
reset; arm; grub; rm -f "$R/var/lib/bc5-pin-once/armed"; GE unset boot_counter; state; grub; bootunits; state; login; shut; grub; state
echo "=== S8 refusal: an entry that blscfg would list before the pin entry"
reset; printf 'title x
version 1
options root=UUID=x
linux /vz
' > "$R/boot/loader/entries/zzzz-other.conf"; sed -n 's/^options //p' "$R/boot/loader/entries/ostree-3.conf" > "$R/proc/cmdline"; bash "$KIT/pin-once.sh" check "$T/src" 2>&1 | grep -E 'REFUSED|order' | sed 's/^/  /'; rm -f "$R/boot/loader/entries/zzzz-other.conf"
echo "=== S9 the order port's selftest"; bash "$KIT/pin-once.sh" order selftest | sed 's/^/  /'
echo "=== S10 SELinux enforcing: arm labels the copy, the pin boot checks it and loads"
reset; mkdir -p "$R/sys/fs/selinux" "$R/lib/modules"; echo 1 > "$R/sys/fs/selinux/enforce"; echo "system_u:object_r:modules_object_t:s0" > "$R/lib/modules/amdgpu.ko.xz.selabel"
arm; grub; bootunits; state
echo "=== S11 SELinux enforcing, the label lost before the boot (a relabel): the pin boot takes the stock path"
reset; arm; echo "system_u:object_r:var_lib_t:s0" > "$R/var/lib/bc5-pin-once/amdgpu-pin.ko.selabel"; grub; bootunits; state
echo "=== S12 SELinux enforcing, chcon fails at arm: arm undoes itself"
reset; STUB_CHCON_FAIL=1 arm; state; rm -rf "$R/sys/fs/selinux"
rm -rf "$T"
