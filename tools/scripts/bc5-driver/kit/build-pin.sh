#!/usr/bin/env bash
# BC5 exp 0443: build amdgpu.ko twice, as the stock source and with backend/kernel-patches/
# 0001-amdgpu-compute-pin.patch, out of tree against the running kernel, and check both against the
# installed stock module. NO ROOT, nothing installed or loaded; CPU only. Runs on the box only in
# the top session's slot (it is about 10-30 minutes of all cores).
#
#   build-pin.sh [WORKDIR]     default ~/bc5-work/exp0443/pin
#
# Where: wherever a GCC of the SAME major version as the one in /proc/version and make, bison,
# flex, bc, perl, git (and pahole when the kernel's .config has CONFIG_DEBUG_INFO_BTF_MODULES=y)
# exist. The script refuses otherwise (step 2). Which environment on the box has that toolchain is
# not verified yet (facts-pin.sh reports it): the Bazzite host usually has no gcc; the `ubuntu`
# distrobox's GCC is Ubuntu's, and its major version may differ from Fedora's.
#
# Exit: 0 both built and every check passed; 1 refused before building; 2 a build failed;
# 3 a check failed (the module must not be loaded).
set -u
export LC_ALL=C
KV=$(uname -r)
# Inside a distrobox the host's trees may only be visible under /run/host; KDIR and STOCK may be given.
KDIR=${KDIR:-/usr/src/kernels/$KV}
[ -f "$KDIR/Module.symvers" ] || [ ! -f "/run/host/usr/src/kernels/$KV/Module.symvers" ] || KDIR=/run/host/usr/src/kernels/$KV
STOCK=${STOCK:-$(modinfo -n amdgpu 2> /dev/null)} # the installed module file (.ko, .ko.xz or .ko.zst)
[ -n "$STOCK" ] && [ -f "$STOCK" ] || STOCK=$(ls /run/host/usr/lib/modules/$KV/kernel/drivers/gpu/drm/amd/amdgpu/amdgpu.ko* 2> /dev/null | head -1)
REPO=https://github.com/OpenGamingCollective/linux
HERE=$(cd "$(dirname "$0")" && pwd)
# PATCH: one patch file or a space-separated list, applied in order (default 0001 alone). The pin+apertures
# build of exp 0443 section 9 is PATCH="<..>/0001-amdgpu-compute-pin.patch <..>/0002-amdgpu-console-apertures.patch"
# into its own WORKDIR (e.g. ~/bc5-work/exp0443/pinap), so it gets its own amdgpu-pin.ko and PIN.
PATCH=${PATCH:-$HERE/../../../../backend/kernel-patches/0001-amdgpu-compute-pin.patch}
W=${1:-$HOME/bc5-work/exp0443/pin}
mkdir -p "$W" || exit 1
LOG=$W/build-pin.log
say() { echo "$*" | tee -a "$LOG"; }
fail() { say "REFUSED: $*"; exit "${2:-1}"; }
say "== build-pin $(date '+%F %T'), kernel $KV, host $(hostname), in $(cat /etc/os-release 2> /dev/null | sed -n 's/^PRETTY_NAME=//p')"

# 1. The kernel and its source tag. 7.3.4-ogc8.1.fc45 -> v7.3.4-ogc8 (inferred from the name;
#    checked against kernel-devel's headers in step 4).
case "$KV" in
*-ogc[0-9]*.fc*) ;;
*) fail "kernel $KV is not an OGC kernel" ;;
esac
BASE=${KV%%-*}                               # 7.3.4
N=$(echo "$KV" | sed -n 's/.*-ogc\([0-9]*\)\..*/\1/p') # 8
TAG=v$BASE-ogc$N
[ -d "$KDIR" ] && [ -f "$KDIR/Module.symvers" ] && [ -f "$KDIR/.config" ] || fail "no kernel-devel tree at $KDIR"
[ -n "$STOCK" ] && [ -f "$STOCK" ] || fail "no installed amdgpu module (modinfo -n amdgpu)"
case "$STOCK" in *.zst) command -v zstd > /dev/null || fail "no zstd here" ;; esac
NEWP= # the parameters the patches add (module_param_named and module_param_cb on their + lines)
ABS= # the patches as absolute paths (build() applies them from inside its copy)
for p in $PATCH; do
    [ -f "$p" ] || fail "no patch at $p"
    p=$(cd "$(dirname "$p")" && pwd)/$(basename "$p"); ABS="$ABS $p"
    say "patch $(basename "$p") md5 $(md5sum < "$p" | cut -c1-8)"
    NEWP="$NEWP $(sed -n -e 's/^+module_param_named(\([a-z_0-9]*\),.*/\1/p' -e 's/^+module_param_cb(\([a-z_0-9]*\),.*/\1/p' "$p")"
done
say "tag $TAG, kernel-devel $KDIR, stock $STOCK, new parameters:$NEWP"

# 2. The toolchain: the kernel's GCC major version must match.
KGCC=$(grep -o 'gcc[^,]*' /proc/version | grep -o '[0-9][0-9]*\.[0-9][0-9]*\.[0-9][0-9]*' | head -1 | cut -d. -f1) # "gcc (GCC) 16.2.1" or "gcc version 16.2.1"
command -v gcc > /dev/null || fail "no gcc here"
HGCC=$(gcc -dumpfullversion 2> /dev/null | cut -d. -f1)
say "gcc: kernel built with $KGCC, here $HGCC ($(gcc --version | head -1))"
[ -n "$KGCC" ] && [ "$KGCC" = "$HGCC" ] || fail "GCC major $HGCC here, $KGCC in the kernel"
for t in make perl git xz modinfo; do command -v $t > /dev/null || fail "no $t here"; done
# kbuild runs pahole for a module's BTF only when $KDIR/vmlinux exists; otherwise it prints "Skipping BTF
# generation" and the module has no .BTF section (BTF is optional for a module).
if grep -q '^CONFIG_DEBUG_INFO_BTF_MODULES=y' "$KDIR/.config" && [ -f "$KDIR/vmlinux" ]; then
    command -v pahole > /dev/null || fail "CONFIG_DEBUG_INFO_BTF_MODULES=y, $KDIR/vmlinux exists, and no pahole here"
fi
command -v modprobe > /dev/null || [ -x /usr/sbin/modprobe ] || fail "no modprobe (for --dump-modversions)"
MODPROBE=$(command -v modprobe || echo /usr/sbin/modprobe)

# 3. The source: only drivers/gpu/drm/amd of the tag (the amdgpu Makefile includes ../amdkfd,
#    ../display, ../pm, ../acp, ../ras and ../include by path; everything else comes from KDIR).
SRC=$W/src
if [ ! -d "$SRC/.git" ]; then
    git clone -q --depth 1 --filter=blob:none --sparse --branch "$TAG" "$REPO" "$SRC" || fail "clone of $TAG failed"
    git -C "$SRC" sparse-checkout set drivers/gpu/drm/amd || fail "sparse checkout failed"
fi
GOT=$(git -C "$SRC" rev-parse HEAD)
say "source $REPO $TAG = $GOT (expected 85d385cba6d63762c3b38a7138f3919183f779ae for v7.3.4-ogc8)"

# 4. Does kernel-devel come from this tag? Compare headers OGC changes (amd-iommu.h, drm_connector.h)
#    and two it does not, byte for byte, with the tag. A difference refuses.
hdr_bad=0
for h in include/linux/amd-iommu.h include/drm/drm_connector.h include/drm/gpu_scheduler.h include/uapi/drm/amdgpu_drm.h; do
    a=$(git -C "$SRC" show "HEAD:$h" 2> /dev/null | md5sum | cut -c1-8)
    b=$(md5sum < "$KDIR/$h" 2> /dev/null | cut -c1-8)
    say "header $h: tag $a, kernel-devel $b"
    [ "$a" = "$b" ] || hdr_bad=1
done
[ $hdr_bad = 0 ] || fail "kernel-devel's headers are not $TAG's"

# 5. Build: the stock source, then the patched copy. Each in its own copy of the amd tree.
build() { # build NAME [patch]
    local d=$W/$1
    rm -rf "$d"; mkdir -p "$d/drivers/gpu/drm"
    cp -a "$SRC/drivers/gpu/drm/amd" "$d/drivers/gpu/drm/" || return 1
    local p
    for p in ${2:-}; do (cd "$d" && git apply --verbose "$p") >> "$LOG" 2>&1 || { say "patch $p failed"; return 1; }; done
    say "build $1: $(date '+%T')"
    # amdgpu_trace.h (and others) name themselves as TRACE_INCLUDE_PATH ../../drivers/gpu/drm/amd/...,
    # resolved from <srctree>/include/trace in tree; out of tree an empty include/trace beside our
    # drivers/ copy, given with -I, resolves the same path to our copy.
    mkdir -p "$d/include/trace"
    make -C "$KDIR" M="$d/drivers/gpu/drm/amd/amdgpu" KCFLAGS="-I$d/include/trace" -j"$(nproc)" modules >> "$d.make.log" 2>&1 || { say "make failed, tail of $d.make.log:"; tail -20 "$d.make.log" | tee -a "$LOG"; return 1; }
    strip --strip-debug "$d/drivers/gpu/drm/amd/amdgpu/amdgpu.ko"
    cp "$d/drivers/gpu/drm/amd/amdgpu/amdgpu.ko" "$W/amdgpu-$1.ko"
    say "build $1: done $(date '+%T'), $(stat -c %s "$W/amdgpu-$1.ko") bytes, md5 $(md5sum < "$W/amdgpu-$1.ko" | cut -c1-32)"
}
build stock || exit 2
build pin "$ABS" || exit 2

# 6. Checks. The stock module, decompressed for the tools.
case "$STOCK" in
*.xz) xz -dc "$STOCK" ;;
*.zst) zstd -dcq "$STOCK" ;;
*) cat "$STOCK" ;;
esac > "$W/amdgpu-installed.ko" || fail "cannot read $STOCK" 3
bad=0
chk() { if [ "$2" = "$3" ]; then say "ok   $1"; else say "BAD  $1: [$2] vs [$3]"; bad=1; fi; }
mi() { modinfo -F "$1" "$2" 2> /dev/null | sort | tr '\n' ' '; }
I=$W/amdgpu-installed.ko
for m in stock pin; do
    K=$W/amdgpu-$m.ko
    chk "$m vermagic" "$(mi vermagic "$K")" "$(mi vermagic "$I")"
    chk "$m depends" "$(mi depends "$K")" "$(mi depends "$I")"
    chk "$m firmware list" "$(mi firmware "$K" | md5sum)" "$(mi firmware "$I" | md5sum)"
    # every imported symbol's CRC as the running kernel and its modules export it (Module.symvers)
    "$MODPROBE" --dump-modversions "$K" | awk '{print $2, $1}' | sort > "$W/$m.modversions"
    miss=$(awk 'NR==FNR{c[$2]=$1; next} ($1 in c) && c[$1] != $2 {print $1}' "$KDIR/Module.symvers" "$W/$m.modversions" | wc -l)
    chk "$m imported CRCs match Module.symvers (mismatches)" "$miss" "0"
done
"$MODPROBE" --dump-modversions "$I" | awk '{print $2, $1}' | sort > "$W/installed.modversions"
chk "stock imports = installed imports" "$(md5sum < "$W/stock.modversions")" "$(md5sum < "$W/installed.modversions")"
# srcversion: an MD5 of the module's sources, when the kernel records it
sv=$(modinfo -F srcversion "$I" 2> /dev/null)
if [ -n "$sv" ]; then chk "stock srcversion = installed srcversion" "$(modinfo -F srcversion "$W/amdgpu-stock.ko")" "$sv"
else say "note: the installed module has no srcversion; not compared"; fi
# parameters: stock = installed; pin = installed + what the patches add
p_i=$(modinfo -F parm "$I" | cut -d: -f1 | sort | tr '\n' ' ')
chk "stock parameters = installed" "$(modinfo -F parm "$W/amdgpu-stock.ko" | cut -d: -f1 | sort | tr '\n' ' ')" "$p_i"
chk "pin parameters = installed +$NEWP" "$(modinfo -F parm "$W/amdgpu-pin.ko" | cut -d: -f1 | sort | tr '\n' ' ')" "$(printf '%s\n' $p_i $NEWP | sort | tr '\n' ' ')"
# signature: the installed module is signed if the kernel signs modules; ours is not
say "installed signer: $(modinfo -F signer "$I" 2> /dev/null || true); ours: unsigned"
md5sum "$W"/amdgpu-*.ko | tee -a "$LOG"
if [ $bad = 0 ]; then
    md5sum < "$W/amdgpu-pin.ko" | cut -c1-32 > "$W/PIN"
    cp "$HERE/trial-pin.sh" "$HERE/trial-pin-live.sh" "$HERE/pin-once.sh" "$HERE/pin-once-boot.sh" "$W/"
    say "== build-pin: ALL CHECKS PASSED; PIN $(cat "$W/PIN"); $W/trial-pin.sh may be offered for the trial"
    exit 0
fi
rm -f "$W/PIN"
say "== build-pin: A CHECK FAILED; the module must not be loaded"; exit 3
