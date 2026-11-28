#!/usr/bin/env bash
# BC5 exp 0443 section 33.13, the box slot x443l, as the user (no root), CPU only, run inside lockrun443.sh:
#   bash kit/lockrun443.sh x443l "eopwait4 + fatom build, dry runs" bash kit/x443l.sh OUTDIR
# Frozen copy in OUTDIR/kit (README 18.2), once per OUTDIR:
#   1. fatom.s assembled with the toolchain's clang (integrated assembler) for gfx1013 (the assembler is the source that the
#      instruction exists on this chip), its .text extracted, disassembled for the record
#   2. eopwait4 compiled as eopwait3 was
#   3. dry runs (no --submit): the plain form and the fatom form (shader dwords and F printed, nothing submitted)
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0443
O=${1:?OUTDIR}
mkdir -p "$O" || exit 1
if [ "${X443L_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O (started $(cat "$O/started")); nothing done"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit" || exit 1
    cp "$E/kit/x443l.sh" "$E/kit/eopwait4.c" "$E/kit/fatom.s" "$O/kit/" || exit 1
    chmod -R a-w "$O/kit"
    md5sum "$O"/kit/* > "$O/kit.md5"
    X443L_FROZEN=1 exec bash "$O/kit/x443l.sh" "$O"
fi
set -o noclobber
K=$O/kit
L=$HOME/bc5-toolchain/llvm-21.1.8/bin
echo "== 1. fatom $(date +%T)"
# the toolchain has no llvm-mc / llvm-objdump: clang's integrated assembler for amdgcn (if the AMDGPU target is built in)
for t in clang llvm-objcopy; do [ -x "$L/$t" ] || { echo "STOP: no $L/$t"; exit 2; }; done
"$L/clang" --print-targets 2>&1 | grep -i amdgcn || { echo "STOP: this clang has no amdgcn target"; exit 2; }
"$L/clang" --target=amdgcn-amd-amdhsa -mcpu=gfx1013 -x assembler -c "$K/fatom.s" -o "$O/fatom.o" 2>&1 || { echo "STOP: clang refused fatom.s for gfx1013"; exit 2; }
"$L/llvm-objcopy" -O binary --only-section=.text "$O/fatom.o" "$O/fatom.bin" || exit 2
od -An -tx4 -v "$O/fatom.bin"
md5sum "$O/fatom.bin"
echo "== 2. eopwait4 $(date +%T)"
I=$HOME/bc5-toolchain/sysroot-0097b8a0adb4/usr/include/libdrm
gcc -O2 -Wall -Wextra -std=gnu11 -isystem "$I" -o "$O/eopwait4" "$K/eopwait4.c" /usr/lib64/libdrm_amdgpu.so.1 > "$O/eopwait4-build.txt" 2>&1
rc=$?
cat "$O/eopwait4-build.txt"
echo "gcc rc $rc"
[ "$rc" -eq 0 ] || exit 2
md5sum "$K/eopwait4.c" "$O/eopwait4"
echo "== 3. dry runs $(date +%T)"
"$O/eopwait4" --ks 5 --gwait --dispatch > "$O/dry-plain.txt" 2>&1; echo "dry plain rc $? : $(tail -1 "$O/dry-plain.txt")"
"$O/eopwait4" --ks 5 --gwait --dispatch --shader "$O/fatom.bin" --fmtype uc > "$O/dry-fatom.txt" 2>&1
echo "dry fatom rc $? : $(tail -1 "$O/dry-fatom.txt")"
grep -E "^eopwait4:" "$O/dry-fatom.txt"
echo "== done $(date +%T)"
