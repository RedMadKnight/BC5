#!/usr/bin/env bash
# BC5 exp 0443, section 18: run relwait's arms in order on the stock driver, one at a time, as the user (no root).
# Run it through lockrun443.sh (it takes and releases BOX-LOCK):
#   bash kit/lockrun443.sh x443d "relwait arms, stock boot, one compute ring" bash kit/relwait-run.sh OUTDIR
# Stop rules (R55): relwait exit 3, or any new amdgpu kernel line (timeout, reset, fault) after an arm, ends the
# series: no further GPU run on this boot. The dispatch arms run last.
set -u
export LC_ALL=C
O=${1:?OUTDIR}
B=${RELWAIT_BIN:-$HOME/bc5-work/exp0443/relwait}
set -o noclobber # an arm file is never overwritten (README 18.2: the STUCK arm of 06:06 was)
mkdir -p "$O" || exit 1
klines() { journalctl -k -b --no-pager 2> /dev/null | grep -ciE 'amdgpu.*(timeout|reset|fault|hang)|ring .* timeout|gpu reset'; }
uname -r > "$O/uname.txt"
[ -r /sys/module/amdgpu/parameters/compute_pin ] && echo "compute_pin $(cat /sys/module/amdgpu/parameters/compute_pin)" >> "$O/uname.txt"
k0=$(klines)
echo "kernel lines before: $k0" | tee "$O/summary.txt"
for a in "kernel" "bop" "title-mc" "title" "csdone" "csdone-int2" "kernel --dispatch" "title-mc --dispatch" "title --dispatch" "csdone --dispatch" "csdone-int2 --dispatch" ${RELWAIT_CUSTOM:+"custom --rel $RELWAIT_CUSTOM"} ${RELWAIT_CUSTOM:+"custom --rel $RELWAIT_CUSTOM --dispatch"}; do
    tag=$(echo "$a" | tr ' ,' '__' | tr -d -)
    # shellcheck disable=SC2086
    [ -e "$O/arm-$tag.txt" ] && { echo "STOP: $O/arm-$tag.txt exists: this OUTDIR already ran" | tee -a "$O/summary.txt"; exit 3; }
    "$B" --submit --arm $a > "$O/arm-$tag.txt" 2>&1
    rc=$?
    k1=$(klines)
    echo "arm [$a] rc $rc kernel lines $k1: $(grep '^relwait: RESULT' "$O/arm-$tag.txt")" | tee -a "$O/summary.txt"
    if [ "$rc" -eq 3 ] || [ "$rc" -eq 2 ] || [ "$k1" -ne "$k0" ]; then
        echo "STOP after [$a]: rc $rc, kernel lines $k0 -> $k1 (R55: no further GPU run on this boot)" | tee -a "$O/summary.txt"
        journalctl -k -b --no-pager -o short-precise 2> /dev/null | tail -60 > "$O/kernel-tail.txt"
        exit 3
    fi
done
echo "all arms ran; kernel lines unchanged ($k0)" | tee -a "$O/summary.txt"
