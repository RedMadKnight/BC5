#!/usr/bin/env bash
# BC5 exp 0443 section 23, the box slot x443h, as the user (no root), CPU only, run inside lockrun443.sh:
#   bash kit/lockrun443.sh x443h "0005 module build" bash kit/x443h.sh OUTDIR
# Runs from a frozen copy in OUTDIR/kit (README 18.2), once per OUTDIR:
#   1. build-pin.sh with PATCH="0001 0004 0005" into ~/bc5-work/exp0443/pin735-0005 (stock + patched amdgpu.ko, the checks)
#   2. trim0443.sh --do on it, and the v3.4 loader beside the module
#   3. lazywr compiled on the host, then its dry runs: arm control (on this stock boot XNACK must be REFUSED) and
#      every other arm without --submit (KFD setup and the IB printed; no GPU job)
#   4. pin-once.sh check of the new directory as the user, with the route-4b TRIAL_PARAMS
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0443
O=${1:?OUTDIR}
mkdir -p "$O" || exit 1
if [ "${X443H_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O (started $(cat "$O/started")); nothing done"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit/patches" || exit 1
    cp "$E/kit/x443h.sh" "$E/kit/lazywr.c" "$E/kit/build-pin.sh" "$E/kit/trim0443.sh" \
        "$E/kit/trial-pin.sh" "$E/kit/trial-pin-live.sh" \
        "$E/kit/pin-once-boot.sh" "$O/kit/" || exit 1
    # loader v3.4 is staged beside v3.3 (kit/pin-once.sh stays v3.3 until the top installs v3.4)
    cp "$E/kit/pin-once-v3.4.sh" "$O/kit/pin-once.sh" || exit 1
    cp "$E/kit/patches/0001-amdgpu-compute-pin.patch" "$E/kit/patches/0004-amdkfd-gfx10-xnack-gate.patch" "$E/kit/patches/0005-amdgpu-svm-fault-trace-vmid-flush.patch" "$O/kit/patches/" || exit 1
    chmod -R a-w "$O/kit"
    md5sum "$O"/kit/* "$O"/kit/patches/* 2> /dev/null > "$O/kit.md5"
    X443H_FROZEN=1 exec bash "$O/kit/x443h.sh" "$O"
fi
set -o noclobber
K=$O/kit
P=$E/pin735-0005
echo "== 1. module build $(date +%T)"
[ -e "$P" ] && { echo "STOP: $P exists"; exit 2; }
PATCH="$K/patches/0001-amdgpu-compute-pin.patch $K/patches/0004-amdkfd-gfx10-xnack-gate.patch $K/patches/0005-amdgpu-svm-fault-trace-vmid-flush.patch" nice -n 5 bash "$K/build-pin.sh" "$P" > "$O/build-pin.out" 2>&1
rc=$?
tail -25 "$O/build-pin.out"
echo "build-pin rc $rc"
[ "$rc" -eq 0 ] || exit 2
grep -ciE "warning|error" "$P/pin.make.log"
grep -iE "warning|error" "$P/pin.make.log" | head -5
modinfo -F parm "$P/amdgpu-pin.ko" | grep -E "^(bc5_gfx10_xnack|bc5_svm_trace|bc5_svm_vmid_flush|noretry|compute_pin):"
echo "== 2. trim $(date +%T)"
cp -f "$K/pin-once.sh" "$K/pin-once-boot.sh" "$P/" && chmod u+w "$P/pin-once.sh" "$P/pin-once-boot.sh"
bash "$K/trim0443.sh" --do "$(basename "$P")" 2>&1 | tail -4
md5sum "$P/amdgpu-pin.ko" "$P/pin-once.sh" "$P/pin-once-boot.sh"; cat "$P/PIN"
echo "== 3. lazywr $(date +%T)"
I=$HOME/bc5-toolchain/sysroot-0097b8a0adb4/usr/include/libdrm
gcc -O2 -Wall -Wextra -std=gnu11 -isystem "$I" -o "$O/lazywr" "$K/lazywr.c" /usr/lib64/libdrm_amdgpu.so.1 > "$O/lazywr-build.txt" 2>&1
rc=$?
cat "$O/lazywr-build.txt"
echo "gcc rc $rc"
[ "$rc" -eq 0 ] || exit 2
md5sum "$K/lazywr.c" "$O/lazywr"
"$O/lazywr" --arm control > "$O/dry-control.txt" 2>&1
echo "control rc $? : $(grep RESULT "$O/dry-control.txt")"
for a in one readfirst many alias timing novma; do
    "$O/lazywr" --arm "$a" > "$O/dry-$a.txt" 2>&1
    echo "dry $a rc $? : $(tail -1 "$O/dry-$a.txt")"
done
echo "== 4. check as the user $(date +%T)"
TRIAL_PARAMS="compute_pin=1 noretry=0 bc5_gfx10_xnack=1 bc5_svm_trace=1 bc5_svm_vmid_flush=1" bash "$P/pin-once.sh" check "$P" > "$O/check.txt" 2>&1
echo "check rc $?"
grep -E "REFUSED|UNREAD|module:|no refusal" "$O/check.txt"
echo "== done $(date +%T)"
