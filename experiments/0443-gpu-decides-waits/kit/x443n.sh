#!/usr/bin/env bash
# BC5 exp 0443 section 33.21, the box slot x443n, as the user, CPU only, inside lockrun443.sh: vmrepl alone rebuilt
# (the plan line printed the pair text for every mode but cover; the VA operations are unchanged), its four dry runs.
#   bash kit/lockrun443.sh x443n "vmrepl rebuild (print fix)" bash kit/x443n.sh OUTDIR
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0443
O=${1:?OUTDIR}
mkdir -p "$O" || exit 1
if [ "${X443N_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit" && cp "$E/kit/x443n.sh" "$E/kit/vmrepl.c" "$O/kit/" || exit 1
    chmod -R a-w "$O/kit"
    md5sum "$O"/kit/* > "$O/kit.md5"
    X443N_FROZEN=1 exec bash "$O/kit/x443n.sh" "$O"
fi
set -o noclobber
I=$HOME/bc5-toolchain/sysroot-0097b8a0adb4/usr/include/libdrm
gcc -O2 -Wall -Wextra -std=gnu11 -isystem "$I" -o "$O/vmrepl" "$O/kit/vmrepl.c" /usr/lib64/libdrm_amdgpu.so.1 > "$O/vmrepl-build.txt" 2>&1
rc=$?
cat "$O/vmrepl-build.txt"; echo "gcc rc $rc"
[ "$rc" -eq 0 ] || exit 2
md5sum "$O/kit/vmrepl.c" "$O/vmrepl"
for m in cover pair hazard exit; do
    "$O/vmrepl" --mode "$m" > "$O/dry-$m.txt" 2>&1
    echo "dry $m rc $? : $(sed -n 2p "$O/dry-$m.txt" | sed 's/.*(2 MiB): //')"
done
