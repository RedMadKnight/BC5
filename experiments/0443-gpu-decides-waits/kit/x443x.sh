#!/usr/bin/env bash
# BC5 exp 0443 section 33.39, the box slot x443x, as the user, CPU only, inside lockrun443.sh:
#   bash kit/lockrun443.sh x443x "linewb2 v2 + linewb3 + mtcost build + dry runs" bash kit/x443x.sh OUTDIR
# linewb2 (late re-reads, --relgcr, all MTYPEs), linewb3 (the mixed-path hazard) and mtcost (CP cost per MTYPE) from frozen copies; their dry runs.
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0443
O=${1:?OUTDIR}
mkdir -p "$O" || exit 1
if [ "${X443X_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit" && cp "$E/kit/x443x.sh" "$E/kit/linewb2.c" "$E/kit/linewb3.c" "$E/kit/mtcost.c" "$O/kit/" || exit 1
    chmod -R a-w "$O/kit"
    md5sum "$O"/kit/* > "$O/kit.md5"
    X443X_FROZEN=1 exec bash "$O/kit/x443x.sh" "$O"
fi
set -o noclobber
K=$O/kit
I=$HOME/bc5-toolchain/sysroot-0097b8a0adb4/usr/include/libdrm
echo "== 1. build $(date +%T)"
for t in linewb2 linewb3 mtcost; do
    gcc -O2 -Wall -Wextra -std=gnu11 -isystem "$I" -o "$O/$t" "$K/$t.c" /usr/lib64/libdrm_amdgpu.so.1 > "$O/$t-build.txt" 2>&1
    rc=$?; cat "$O/$t-build.txt"; echo "$t gcc rc $rc"; [ "$rc" -eq 0 ] || exit 2
done
md5sum "$K/linewb2.c" "$O/linewb2" "$K/linewb3.c" "$O/linewb3" "$K/mtcost.c" "$O/mtcost"
echo "== 2. dry runs $(date +%T)"
i=0
while read -r t a; do
    i=$((i + 1))
    "$O/$t" $a > "$O/dry-$i.txt" 2>&1
    echo "dry $i rc $? [$t $a]"; grep -E "^$t: (arm|mode|mtype|buffer|first|[PWXQF] )" "$O/dry-$i.txt" | cut -c1-260
done <<'ARMS'
linewb2 --mtype default
linewb2 --mtype default --relgcr
linewb3 --mode rel
linewb3 --mode rel --order ab
linewb3 --mode wd
linewb3 --mode ring
linewb3 --mode cpu
linewb2 --mtype cc
linewb2 --mtype wc
linewb2 --mtype rw
linewb3 --mode rel --mtype cc
mtcost --mtype default --size 64
mtcost --mtype cc --size 1048576
mtcost --mtype uc --size 1048576
ARMS
echo "== done $(date +%T)"
