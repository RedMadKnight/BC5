#!/usr/bin/env bash
# BC5 exp 0443 section 19, the box slot x443e, as the user (no root), run inside lockrun443.sh:
#   bash kit/lockrun443.sh x443e "relwait2 label visibility, stock boot" bash kit/x443e.sh OUTDIR [FIRST LAST]
# FIRST..LAST: the arm numbers to run (default 1 6); the top's order of 07:00 is 1-4 first, 5-6 after exp 0446.
# Runs from a FROZEN, read-only copy in OUTDIR/kit (README 18.2), once per OUTDIR, compiles relwait2, prints every
# arm's IBs (dry runs), then the arms in order of risk, the ones most likely to need the last-resort release last:
#   1 cpuw uc   2 rel uc mc   3 rel uc l2   4 rel nc mc   5 cpuw nc (06:06's stuck shape)   6 rel nc l2 (the title's)
# Stop (R55): relwait2 exit 3 or 2, or any new amdgpu kernel line after an arm. Exit 1 (NOT SEEN, released by the
# GPU-side job) is a result and the series goes on. No arm file is ever overwritten.
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0443
O=${1:?OUTDIR}
FIRST=${2:-1}
LAST=${3:-6}
mkdir -p "$O" || exit 1
if [ "${X443E_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O (started $(cat "$O/started")); nothing done"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit" || exit 1
    cp "$E/kit/relwait2.c" "$E/kit/x443e.sh" "$O/kit/" || exit 1
    chmod a-w "$O/kit/"*
    md5sum "$O/kit/"* > "$O/kit.md5"
    X443E_FROZEN=1 exec bash "$O/kit/x443e.sh" "$O" "$FIRST" "$LAST"
fi
set -o noclobber
I=$HOME/bc5-toolchain/sysroot-0097b8a0adb4/usr/include/libdrm
gcc -O2 -Wall -Wextra -std=gnu11 -isystem "$I" -o "$O/relwait2" "$O/kit/relwait2.c" /usr/lib64/libdrm_amdgpu.so.1 > "$O/build.txt" 2>&1
rc=$?
echo "gcc rc $rc" >> "$O/build.txt"
md5sum "$O/kit/relwait2.c" "$O/relwait2" >> "$O/build.txt" 2>&1
cat "$O/build.txt"
[ "$rc" -eq 0 ] || exit 2
ARMS=("cpuw --mtype uc" "rel --mtype uc --dst mc" "rel --mtype uc --dst l2" "rel --mtype nc --dst mc" "cpuw --mtype nc" "rel --mtype nc --dst l2")
tagof() { echo "$1" | sed 's/--mtype //; s/--dst //; s/ /-/g'; }
for a in "${ARMS[@]}"; do
    # shellcheck disable=SC2086
    "$O/relwait2" --arm $a > "$O/dry-$(tagof "$a").txt" 2>&1 || { echo "dry run [$a] failed"; exit 2; }
done
echo "dry runs written"
klines() { journalctl -k -b --no-pager 2> /dev/null | grep -ciE 'amdgpu.*(timeout|reset|fault|hang)|ring .* timeout|gpu reset'; }
uname -r > "$O/uname.txt"
cat /proc/sys/kernel/random/boot_id >> "$O/uname.txt"
k0=$(klines)
echo "kernel lines before: $k0; arms $FIRST-$LAST" | tee "$O/summary.txt"
for n in $(seq "$FIRST" "$LAST"); do
    a=${ARMS[$((n - 1))]}
    f=$O/arm-$(tagof "$a").txt
    [ -e "$f" ] && { echo "STOP: $f exists" | tee -a "$O/summary.txt"; exit 3; }
    # shellcheck disable=SC2086
    "$O/relwait2" --submit --arm $a > "$f" 2>&1
    rc=$?
    k1=$(klines)
    echo "arm [$a] rc $rc kernel lines $k1: $(grep -E '^relwait2: (release submitted|CPU wrote|RESULT)' "$f" | tr '\n' ' ')" | tee -a "$O/summary.txt"
    if [ "$rc" -eq 3 ] || [ "$rc" -eq 2 ] || [ "$k1" -ne "$k0" ]; then
        echo "STOP after [$a]: rc $rc, kernel lines $k0 -> $k1 (R55: no further GPU run on this boot)" | tee -a "$O/summary.txt"
        journalctl -k -b --no-pager -o short-precise 2> /dev/null | tail -60 > "$O/kernel-tail.txt"
        exit 3
    fi
done
echo "all arms ran; kernel lines unchanged ($k0)" | tee -a "$O/summary.txt"
