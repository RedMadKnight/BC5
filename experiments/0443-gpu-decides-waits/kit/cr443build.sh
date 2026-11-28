#!/usr/bin/env bash
# BC5 exp 0443, section 29: build the cr443 backend patch against exp 0446's s3 sources and the title-free check
# that drives it. CPU only, as the user, inside lockrun443.sh; NOTHING shared is touched (a private tree and archive
# in OUTDIR; the shared backend, builds and kits are only read).
#   bash kit/lockrun443.sh x443j "cr443 backend + check build" bash kit/cr443build.sh OUTDIR
# Steps: a frozen kit copy (README 18.2); the tree = the export backend (~/bc5-work/d19/export/backend) with s3's
# overlay (~/bc5-work/exp0446/s3/be) on top, its direct.cpp checked against s3's d2c84495; git apply --check, then
# the patch; every backend source compiled with the shared build's own command (backend-ubuntu/compile_commands.json,
# paths rewritten to the tree: the same clang++ 21, -Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wsign-conversion
# -Werror); the archive; cr443check.cpp compiled like direct-selftest and linked like it; its dry run (no GPU job).
set -u
export LC_ALL=C
W=$HOME/bc5-work
E=$W/exp0443
O=${1:?OUTDIR}
mkdir -p "$O" || exit 1
if [ "${CR443_FROZEN:-}" != 1 ]; then
    [ -e "$O/started" ] && { echo "ALREADY RAN in $O"; exit 0; }
    date '+%F %T' > "$O/started"
    mkdir -p "$O/kit" || exit 1
    cp "$E/kit/cr443build.sh" "$E/kit/cr443-backend.patch" "$E/kit/cr443check.cpp" "$O/kit/" || exit 1
    chmod a-w "$O/kit/"*
    md5sum "$O/kit/"* > "$O/kit.md5"
    CR443_FROZEN=1 exec bash "$O/kit/cr443build.sh" "$O"
fi
set -o noclobber
K=$O/kit
T=$O/tree
SYS=$HOME/bc5-toolchain/sysroot-0097b8a0adb4
CXX=$HOME/bc5-toolchain/llvm-21.1.8/bin/clang++
CC_JSON=$W/backend-ubuntu/compile_commands.json
EXPORT=$W/d19/export/backend
S3BE=$W/exp0446/s3/be
echo "== 1. tree $(date +%T)"
[ -e "$T" ] && { echo "STOP: $T exists"; exit 2; }
cp -a "$EXPORT" "$T" && cp -a "$S3BE/." "$T/" || exit 2
GOT=$(md5sum < "$T/src/direct.cpp" | cut -c1-8)
[ "$GOT" = d2c84495 ] || { echo "STOP: the tree's direct.cpp is $GOT, not s3's d2c84495"; exit 2; }
echo "tree: export + s3 overlay, direct.cpp d2c84495"
echo "== 2. patch"
(cd "$T" && git apply --check "$K/cr443-backend.patch" && git apply "$K/cr443-backend.patch") || { echo "STOP: the patch does not apply"; exit 2; }
md5sum "$T/src/direct.cpp" "$T/include/bc5/direct.hpp"
echo "== 3. compile the backend with the shared build's commands $(date +%T)"
mkdir -p "$O/obj"
python3 - "$CC_JSON" "$EXPORT" "$T" "$O/obj" > "$O/compile.sh" << 'PY'
import json, re, shlex, sys
cc, export, tree, obj = sys.argv[1:5]
for e in json.load(open(cc)):
    f = e["file"]
    if not f.startswith(export + "/src/"):
        continue
    rel = f[len(export) + 5:]
    out = obj + "/" + rel.replace("/", "_") + ".o"
    cmd = e["command"].replace(export, tree)
    cmd = re.sub(r" -o \S+", " -o " + shlex.quote(out), cmd)
    print("cd " + shlex.quote(e["directory"]) + " && nice -n 10 " + cmd + " || echo FAILED " + shlex.quote(rel))
PY
N=$(wc -l < "$O/compile.sh")
echo "$N sources"
xargs -P 4 -I{} bash -c '{}' < "$O/compile.sh" > "$O/compile.log" 2>&1
FAILS=$(grep -c "^FAILED" "$O/compile.log")
grep -E "error|warning|^FAILED" "$O/compile.log" | head -20
echo "compile: $N sources, $FAILS failed $(date +%T)"
[ "$FAILS" = 0 ] || exit 2
ar rcs "$O/libbc5_cr443.a" "$O"/obj/*.o
echo "== 4. cr443check"
"$CXX" -DBC5_WITH_AMDGPU=1 -I"$T/include" -I"$W/backend-ubuntu/generated" -isystem "$SYS/usr/include" -isystem "$SYS/usr/include/libdrm" \
    -O3 -DNDEBUG -std=c++20 -Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wsign-conversion -Werror \
    -c "$K/cr443check.cpp" -o "$O/cr443check.o" && \
"$CXX" -O3 "$O/cr443check.o" "$O/libbc5_cr443.a" "$SYS/usr/lib64/libdrm_amdgpu.so" "$SYS/usr/lib64/libdrm.so" \
    -Wl,-rpath,"$SYS/usr/lib64" -o "$O/cr443check" || { echo "STOP: cr443check build failed"; exit 2; }
md5sum "$O/libbc5_cr443.a" "$O/cr443check"
echo "== 5. dry run (no GPU job)"
"$O/cr443check"; echo "dry rc $?"
echo "== done $(date +%T)"
