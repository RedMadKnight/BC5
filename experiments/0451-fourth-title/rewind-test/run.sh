#!/bin/bash
# BC5 exp 0451 (tag rw451): the native-REWIND test, rerunnable after an image or module update.
# usage: bash run.sh <outdir> [nc] [never]
#   default: gfx ring 0 and compute ring 0, cases base,hold,late, with the buffer mapped MTYPE_UC and then MTYPE_CC
#            (both passed on 2026-12-07: the CP waits on VALID and fetches the words after it fresh).
#   nc:      also the default mapping (MTYPE_NC) on the COMPUTE ring only. It holds for good (the CP re-reads a stale
#            GL2 line) and ends in the kernel's ring timeout and reset after lockup_timeout. Never run nc on the gfx
#            ring: on 2026-12-07 its ring reset failed and gpu-watch rebooted the box.
#   never:   also VALID never set, compute ring only, MTYPE_UC: the kernel's timeout and a ring reset.
# Needs BOX-LOCK and a clean boot; writes <outdir>/rw451.txt and <outdir>/kernel.txt (amdgpu lines only).
set -uo pipefail
cd "$(dirname "$0")"
out="${1:?outdir}"; shift; mkdir -p "$out"
nc=0; never=0
for a in "$@"; do [ "$a" = nc ] && nc=1; [ "$a" = never ] && never=1; done
{ uname -r; rpm -q libdrm mesa-vulkan-drivers 2>/dev/null; cat /sys/module/amdgpu/parameters/bc5_vm_nohole 2>/dev/null; md5sum rw451.c rw451; } > "$out/env.txt"
go() { ./rw451 --submit "$@" >> "$out/rw451.txt" 2>&1; echo "exit $? ($*)" >> "$out/rw451.txt"; sleep 1; }
for m in uc cc; do
  for ip in gfx compute; do go --mtype $m --ip $ip --ring 0 --cases base,hold,late; done
done
[ $nc = 1 ] && go --mtype nc --ip compute --ring 0 --cases base,hold
[ $never = 1 ] && go --mtype uc --ip compute --ring 0 --cases never --never-s 15
sleep 2
sudo -n dmesg | grep -E "amdgpu|gpu-watch" | grep -v lockup_timeout | grep -iE "timeout|reset|fault|gpu-watch" > "$out/kernel.txt" || true
grep -v "IB 24" "$out/rw451.txt"; echo; tail -20 "$out/kernel.txt"
