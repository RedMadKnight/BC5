#!/usr/bin/env bash
# BC5 exp 0443 section 33.29, the box slot x443s, as the user, CPU only, inside lockrun443.sh: linewb built, dry runs.
#   bash kit/lockrun443.sh x443s "linewb build" bash kit/x443s.sh OUTDIR
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0443
O=${1:?OUTDIR}
mkdir -p "$O" || exit 1
if [ "${X443S_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit" && cp "$E/kit/x443s.sh" "$E/kit/linewb.c" "$O/kit/" || exit 1
    chmod -R a-w "$O/kit"
    md5sum "$O"/kit/* > "$O/kit.md5"
    X443S_FROZEN=1 exec bash "$O/kit/x443s.sh" "$O"
fi
set -o noclobber
I=$HOME/bc5-toolchain/sysroot-0097b8a0adb4/usr/include/libdrm
gcc -O2 -Wall -Wextra -std=gnu11 -isystem "$I" -o "$O/linewb" "$O/kit/linewb.c" /usr/lib64/libdrm_amdgpu.so.1 > "$O/build.txt" 2>&1
rc=$?
cat "$O/build.txt"; echo "gcc rc $rc"
[ "$rc" -eq 0 ] || exit 2
md5sum "$O/kit/linewb.c" "$O/linewb"
for m in default uc; do "$O/linewb" --mtype $m > "$O/dry-$m.txt" 2>&1; echo "dry $m rc $?"; cat "$O/dry-$m.txt"; done
"$O/linewb" --submit --mtype uc > "$O/dry-submit-stock.txt" 2>&1; echo "submit on stock rc $? : $(tail -1 "$O/dry-submit-stock.txt")"
