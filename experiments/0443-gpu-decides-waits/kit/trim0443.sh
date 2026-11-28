#!/usr/bin/env bash
# BC5 exp 0443, on the box: trim the build trees of build-pin.sh to what a trial or a check needs.
# NO ROOT, no lock taken, writes only under ~/bc5-work/exp0443. Run as the user:
#   bash ~/bc5-work/exp0443/kit/trim0443.sh [--do] [DIR ...]     default DIRs: pin pin-ogc10 pinap-ogc10
# Without --do it only lists what it would remove and keep.
#
# Kept in each DIR: amdgpu-stock.ko, amdgpu-pin.ko, PIN, *.modversions, build-pin.log, *.make.log, the copied
# scripts; added: stock.Module.symvers and pin.Module.symvers (the M= build's own), kernel.config (the
# kernel-devel .config of the kernel the .ko was built for, when that tree is still installed), SOURCE (repo,
# tag, commit, patch md5s from build-pin.log), MANIFEST (md5 of every kept file).
# Removed: src/ (the sparse clone of the tag), stock/ and pin/ (the two copies of drivers/gpu/drm/amd with
# their objects), amdgpu-installed.ko (a decompressed copy of the installed module, read again from
# /usr/lib/modules at any rebuild).
# Rebuild: on a box booted into the same kernel, with its kernel-devel and network for the clone,
#   PATCH="<kit>/0001-... [<kit>/0002-...]" bash <kit>/build-pin.sh ~/bc5-work/exp0443/<new dir>
# (or box0443.sh with BUILDS=). A rebuild gives a new PIN unless the build is reproducible; the old PIN
# stays valid for the kept amdgpu-pin.ko only.
set -u
export LC_ALL=C
E=${E:-$HOME/bc5-work/exp0443}
DO=0
[ "${1:-}" = --do ] && { DO=1; shift; }
DIRS=${*:-pin pin-ogc10 pinap-ogc10}
pgrep '^kyty_emulator' > /dev/null 2>&1 && { echo "REFUSED: an emulator runs"; exit 1; }
echo "BOX-LOCK: [$(cat "$HOME/bc5-work/BOX-LOCK" 2> /dev/null)]"
echo "free before: $(df -P -k "$E" | awk 'NR==2 {printf "%.1f GB", $4 / 1048576}')"
TOT=0
for n in $DIRS; do
    W=$E/$n
    case "$n" in */* | .* | "") echo "REFUSED: $n is not a plain name"; exit 1 ;; esac
    [ -d "$W" ] && [ ! -L "$W" ] || { echo "== $n: no directory, skipped"; continue; }
    [ -f "$W/amdgpu-pin.ko" ] && [ -s "$W/PIN" ] || { echo "== $n: no amdgpu-pin.ko or PIN, skipped"; continue; }
    [ "$(md5sum < "$W/amdgpu-pin.ko" | cut -c1-32)" = "$(cat "$W/PIN")" ] || { echo "== $n: amdgpu-pin.ko is not PIN, skipped"; continue; }
    [ -e "$W/pin" ] && [ "$W/pin" -ef "$W/PIN" ] && { echo "REFUSED: $W/pin and PIN are one file (case-insensitive filesystem)"; exit 1; }
    B=$(du -sk "$W" | cut -f1)
    RM=()
    for r in src stock pin amdgpu-installed.ko; do [ -e "$W/$r" ] && RM+=("$W/$r"); done
    R=0; for r in "${RM[@]}"; do R=$((R + $(du -sk "$r" | cut -f1))); done
    KV=$(modinfo -F vermagic "$W/amdgpu-pin.ko" | cut -d' ' -f1)
    echo "== $n: $((B / 1024)) MB, kernel $KV, PIN $(cat "$W/PIN"); remove $((R / 1024)) MB:"
    for r in "${RM[@]}"; do echo "   rm $r ($(du -sh "$r" | cut -f1))"; done
    if [ $DO = 1 ]; then
        for m in stock pin; do
            s=$W/$m/drivers/gpu/drm/amd/amdgpu/Module.symvers
            [ -f "$s" ] && cp "$s" "$W/$m.Module.symvers"
        done
        [ -f "/usr/src/kernels/$KV/.config" ] && cp "/usr/src/kernels/$KV/.config" "$W/kernel.config"
        {
            echo "built for kernel $KV"
            grep -E '^(tag |source |patch )' "$W/build-pin.log" | tail -n 6
            [ -d "$W/src/.git" ] && echo "src HEAD $(git -C "$W/src" rev-parse HEAD), $(git -C "$W/src" remote get-url origin)"
            echo "trimmed $(date '+%F %T') by trim0443.sh; rebuild: see the header of trim0443.sh"
        } > "$W/SOURCE"
        for r in "${RM[@]}"; do rm -rf -- "$r"; done
        [ "$(md5sum < "$W/amdgpu-pin.ko" | cut -c1-32)" = "$(cat "$W/PIN")" ] || echo "   BAD: amdgpu-pin.ko changed"
        (cd "$W" && find . -type f ! -name MANIFEST -printf '%P\n' | sort | xargs -d '\n' md5sum > MANIFEST)
        A=$(du -sk "$W" | cut -f1)
        echo "   now $((A / 1024)) MB; kept: $(cd "$W" && find . -type f -printf '%P ' | tr -s ' ')"
        TOT=$((TOT + B - A))
    fi
done
[ $DO = 1 ] && echo "freed $((TOT / 1024)) MB; free after: $(df -P -k "$E" | awk 'NR==2 {printf "%.1f GB", $4 / 1048576}')"
exit 0
