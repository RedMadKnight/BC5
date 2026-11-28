#!/usr/bin/env bash
# BC5 exp 0443 section 33.34, the box slot x443v, as the user, CPU only, inside lockrun443.sh:
#   bash kit/lockrun443.sh x443v "linewb + vmrepl build, pt443/cut443 k9d k9e, zstd" bash kit/x443v.sh OUTDIR
# 1. linewb and vmrepl built from a frozen copy, their dry runs; 2. pt443 and cut443 over trace-k9d and trace-k9e
# (vmrepl0008-20261127); 3. the two traces compressed in place (zstd -3, --rm).
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0443
O=${1:?OUTDIR}
mkdir -p "$O" || exit 1
if [ "${X443V_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit" && cp "$E/kit/x443v.sh" "$E/kit/linewb.c" "$E/kit/vmrepl.c" "$E/kit/pt443.py" "$E/kit/cut443.py" "$O/kit/" || exit 1
    chmod -R a-w "$O/kit"
    md5sum "$O"/kit/* > "$O/kit.md5"
    X443V_FROZEN=1 exec bash "$O/kit/x443v.sh" "$O"
fi
set -o noclobber
K=$O/kit
I=$HOME/bc5-toolchain/sysroot-0097b8a0adb4/usr/include/libdrm
echo "== 1. build $(date +%T)"
for t in linewb vmrepl; do
    gcc -O2 -Wall -Wextra -std=gnu11 -isystem "$I" -o "$O/$t" "$K/$t.c" /usr/lib64/libdrm_amdgpu.so.1 > "$O/$t-build.txt" 2>&1
    rc=$?; cat "$O/$t-build.txt"; echo "$t gcc rc $rc"; [ "$rc" -eq 0 ] || exit 2
done
md5sum "$K/linewb.c" "$O/linewb" "$K/vmrepl.c" "$O/vmrepl"
for m in default uc; do "$O/linewb" --mtype $m > "$O/dry-linewb-$m.txt" 2>&1; echo "linewb dry $m rc $? : $(tail -1 "$O/dry-linewb-$m.txt")"; done
for m in cover pair hazard exit unres import chain drop unmapdef cutdef split; do
    "$O/vmrepl" --mode $m > "$O/dry-vmrepl-$m.txt" 2>&1; echo "vmrepl dry $m rc $? : $(tail -1 "$O/dry-vmrepl-$m.txt")"
done
echo "== 2. pt443, cut443 $(date +%T)"
for d in trace-k9d trace-k9e; do
    f=$(ls "$E/vmrepl0008-20261127/$d/"trace-000.txt* | head -1)
    echo "=== $f"
    nice -n 10 python3 "$K/pt443.py" "$f" | grep -v "^     ("
    nice -n 10 python3 "$K/cut443.py" "$f"
done > "$O/pt443-k9.txt" 2>&1
cat "$O/pt443-k9.txt" | cut -c1-220
echo "== 3. zstd $(date +%T)"
for d in trace-k9d trace-k9e; do
    f=$E/vmrepl0008-20261127/$d/trace-000.txt
    [ -f "$f" ] && nice -n 10 zstd -q -3 -T4 --rm "$f" && echo "ok $f.zst $(stat -c %s "$f.zst")"
done
echo "== done $(date +%T)"
