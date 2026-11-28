#!/usr/bin/env bash
# BC5 exp 0443 section 33.24, the box slot x443p (from x443m), as the user (no root), CPU only, run inside lockrun443.sh:
#   bash kit/lockrun443.sh x443p "0008 module build + vmrepl" bash kit/x443p.sh OUTDIR
# Runs from a frozen copy in OUTDIR/kit (README 18.2), once per OUTDIR:
#   1. build-pin.sh with PATCH="0001 0006 0007 0008" into ~/bc5-work/exp0443/pin735-0008 (stock + patched amdgpu.ko, the checks)
#   2. trim0443.sh --do on it, and the v3.4 loader beside the module
#   3. vmrepl compiled on the host, then its dry runs (no --submit: buffers mapped, the plan printed, no GPU job); on the
#      stock boot unres, import and split must be REFUSED (no 0008 parameter)
#   4. pin-once.sh check of the new directory as the user, with TRIAL_PARAMS "compute_pin=1 bc5_vm_nohole=0" (the boot
#      sheet sets 1 at run time: the parameter is 0644)
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0443
O=${1:?OUTDIR}
mkdir -p "$O" || exit 1
if [ "${X443P_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O (started $(cat "$O/started")); nothing done"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit/patches" || exit 1
    cp "$E/kit/x443p.sh" "$E/kit/vmrepl.c" "$E/kit/build-pin.sh" "$E/kit/trim0443.sh" \
        "$E/kit/trial-pin.sh" "$E/kit/trial-pin-live.sh" \
        "$E/kit/pin-once-boot.sh" "$O/kit/" || exit 1
    cp "$E/kit/pin-once-v3.4.sh" "$O/kit/pin-once.sh" || exit 1
    cp "$E/kit/patches/0001-amdgpu-compute-pin.patch" "$E/kit/patches/0006-amdgpu-vm-nohole-replace.patch" "$E/kit/patches/0007-amdgpu-vm-nohole-flush.patch" "$E/kit/patches/0008-amdgpu-vm-nohole-defer.patch" "$O/kit/patches/" || exit 1
    chmod -R a-w "$O/kit"
    md5sum "$O"/kit/* "$O"/kit/patches/* 2> /dev/null > "$O/kit.md5"
    X443P_FROZEN=1 exec bash "$O/kit/x443p.sh" "$O"
fi
set -o noclobber
K=$O/kit
P=$E/pin735-0008
echo "== 1. module build $(date +%T)"
[ -e "$P" ] && { echo "STOP: $P exists"; exit 2; }
PATCH="$K/patches/0001-amdgpu-compute-pin.patch $K/patches/0006-amdgpu-vm-nohole-replace.patch $K/patches/0007-amdgpu-vm-nohole-flush.patch $K/patches/0008-amdgpu-vm-nohole-defer.patch" nice -n 5 bash "$K/build-pin.sh" "$P" > "$O/build-pin.out" 2>&1
rc=$?
tail -25 "$O/build-pin.out"
echo "build-pin rc $rc"
[ "$rc" -eq 0 ] || exit 2
grep -ciE "warning|error" "$P/pin.make.log"
grep -iE "warning|error" "$P/pin.make.log" | head -8
modinfo -F parm "$P/amdgpu-pin.ko" | grep -E "^(bc5_vm_nohole|bc5_vm_nohole_[a-z]*|compute_pin):"
echo "== 2. trim $(date +%T)"
cp -f "$K/pin-once.sh" "$K/pin-once-boot.sh" "$P/" && chmod u+w "$P/pin-once.sh" "$P/pin-once-boot.sh"
bash "$K/trim0443.sh" --do "$(basename "$P")" 2>&1 | tail -4
md5sum "$P/amdgpu-pin.ko" "$P/pin-once.sh" "$P/pin-once-boot.sh"; cat "$P/PIN"
echo "== 3. vmrepl $(date +%T)"
I=$HOME/bc5-toolchain/sysroot-0097b8a0adb4/usr/include/libdrm
gcc -O2 -Wall -Wextra -std=gnu11 -isystem "$I" -o "$O/vmrepl" "$K/vmrepl.c" /usr/lib64/libdrm_amdgpu.so.1 > "$O/vmrepl-build.txt" 2>&1
rc=$?
cat "$O/vmrepl-build.txt"
echo "gcc rc $rc"
[ "$rc" -eq 0 ] || exit 2
md5sum "$K/vmrepl.c" "$O/vmrepl"
for m in cover pair hazard exit unres import chain drop unmapdef cutdef split; do
    "$O/vmrepl" --mode "$m" > "$O/dry-$m.txt" 2>&1
    echo "dry $m rc $? : $(tail -1 "$O/dry-$m.txt")"
done
echo "== 4. check as the user $(date +%T)"
TRIAL_PARAMS="compute_pin=1 bc5_vm_nohole=0" bash "$P/pin-once.sh" check "$P" > "$O/check.txt" 2>&1
echo "check rc $?"
grep -E "REFUSED|UNREAD|module:|no refusal" "$O/check.txt"
echo "== done $(date +%T)"
