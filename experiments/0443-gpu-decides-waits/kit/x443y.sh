#!/usr/bin/env bash
# BC5 exp 0443 section 33.41, the box slot x443y, as the user, CPU only, inside lockrun443.sh:
#   bash kit/lockrun443.sh x443y "linewb2 --hold build + dry runs" bash kit/x443y.sh OUTDIR
# linewb2 with --hold (W stands MS after the release) from a frozen copy; its dry runs.
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0443
O=${1:?OUTDIR}
mkdir -p "$O" || exit 1
if [ "${X443Y_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit" && cp "$E/kit/x443y.sh" "$E/kit/linewb2.c" "$O/kit/" || exit 1
    chmod -R a-w "$O/kit"
    md5sum "$O"/kit/* > "$O/kit.md5"
    X443Y_FROZEN=1 exec bash "$O/kit/x443y.sh" "$O"
fi
set -o noclobber
K=$O/kit
I=$HOME/bc5-toolchain/sysroot-0097b8a0adb4/usr/include/libdrm
echo "== 1. build $(date +%T)"
gcc -O2 -Wall -Wextra -std=gnu11 -isystem "$I" -o "$O/linewb2" "$K/linewb2.c" /usr/lib64/libdrm_amdgpu.so.1 > "$O/linewb2-build.txt" 2>&1
rc=$?; cat "$O/linewb2-build.txt"; echo "linewb2 gcc rc $rc"; [ "$rc" -eq 0 ] || exit 2
md5sum "$K/linewb2.c" "$O/linewb2"
echo "== 2. dry runs $(date +%T)"
i=0
while read -r a; do
    i=$((i + 1))
    "$O/linewb2" $a > "$O/dry-$i.txt" 2>&1
    echo "dry $i rc $? [$a]"; grep -E "^linewb2: (arm|P|W)" "$O/dry-$i.txt" | cut -c1-300
done <<'ARMS'
--mtype default
--mtype default --hold 20
--mtype default --hold 20 --relpol 3
--mtype default --hold 600
ARMS
echo "== done $(date +%T)"
