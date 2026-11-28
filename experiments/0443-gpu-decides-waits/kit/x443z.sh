#!/usr/bin/env bash
# BC5 exp 0443 sections 33.42-33.43, the box slot x443z, as the user, CPU only, inside lockrun443.sh:
#   bash kit/lockrun443.sh x443z "linewb4 + linewb2 --nop build + dry runs" bash kit/x443z.sh OUTDIR
# linewb4 (same-word bypass under a cached line; remap) and linewb2 (--nop: W alone, the CPU samples) from frozen
# copies; their dry runs.
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0443
O=${1:?OUTDIR}
mkdir -p "$O" || exit 1
if [ "${X443Z_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit" && cp "$E/kit/x443z.sh" "$E/kit/linewb4.c" "$E/kit/linewb2.c" "$O/kit/" || exit 1
    chmod -R a-w "$O/kit"
    md5sum "$O"/kit/* > "$O/kit.md5"
    X443Z_FROZEN=1 exec bash "$O/kit/x443z.sh" "$O"
fi
set -o noclobber
K=$O/kit
I=$HOME/bc5-toolchain/sysroot-0097b8a0adb4/usr/include/libdrm
echo "== 1. build $(date +%T)"
for t in linewb4 linewb2; do
    gcc -O2 -Wall -Wextra -std=gnu11 -isystem "$I" -o "$O/$t" "$K/$t.c" /usr/lib64/libdrm_amdgpu.so.1 > "$O/$t-build.txt" 2>&1
    rc=$?; cat "$O/$t-build.txt"; echo "$t gcc rc $rc"; [ "$rc" -eq 0 ] || exit 2
done
md5sum "$K/linewb4.c" "$O/linewb4" "$K/linewb2.c" "$O/linewb2"
echo "== 2. dry runs $(date +%T)"
i=0
while read -r t a; do
    i=$((i + 1))
    "$O/$t" $a > "$O/dry-$i.txt" 2>&1
    echo "dry $i rc $? [$t $a]"; grep -E "^$t: (mode|arm|W|Q|P|rescue|then|F)" "$O/dry-$i.txt" | cut -c1-300
done <<'ARMS'
linewb4 --mode same --relpol 3
linewb4 --mode same --relpol 0
linewb4 --mode remap --remap-to uc
linewb4 --mode remap --remap-to cc
linewb2 --mtype default --nop --hold 20
linewb2 --mtype default --nop
ARMS
echo "== done $(date +%T)"
