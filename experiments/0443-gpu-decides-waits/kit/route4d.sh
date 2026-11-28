#!/usr/bin/env bash
# BC5 exp 0443, section 27: route 4d, the deciding run on a booted 0005 module (README 26). ONE call, as root:
#   sudo bash ~/bc5-work/exp0443/kit/route4d.sh ~/bc5-work/exp0443/route4d-YYYYMMDD
# It does NOT arm, boot, reboot or disarm: the top session boots the 0005 module first (RUNSHEET-0005d.txt) and
# reboots to stock after it. Every step that needs root is marked [root]; the GPU jobs run as the invoking user
# ($SUDO_USER) through runuser, like the user would run them.
#
# What it decides (README 26): after SVM has served the retry fault and the VMID's TLB was flushed, is the faulting
# store REPLAYED (and faults again), or never replayed?
#   1. [root] preconditions: the 0005 module's parameters 1 0 1 1 1, KFD added, no amdgpu timeout/reset/fault line
#   2. [root] GCVM_L2_PROTECTION_FAULT_CNTL / CNTL2 / STATUS read (byte 0xA120 / 0xA124 / 0xA130, debugfs amdgpu_regs);
#      CNTL2 |= bit 19 (ENABLE_RETRY_FAULT_INTERRUPT); read back
#   3. [root] dynamic debug on kfd_svm.c; fence_info before
#   4. pinwait --submit --arm same (user): must PASS, else stop before lazywr
#   5. lazywr --submit --arm one (user), in the background; it gives up after 5 s and the kernel times the ring out
#      ~10 s after the submit
#   6. at +1.0 s [root]: STATUS read (the first fault's latch); the "BC5 0005" line read for VMID and address;
#      umr --vm-decode VMID@ADDR 1 (read-only page-table walk: the PTE the walker sees); then CLEAR the status
#      (CNTL bit 0, CLEAR_PROTECTION_FAULT_STATUS_ADDR, a strobe) and read it back
#   7. [root] STATUS every 0.5 s, 8 times (to +5.0 s); the hang-dump helper once, in parallel, at +1.5 s
#   8. wait for lazywr's exit and the ring timeout (to +13 s); [root] save the kernel log, dmesg, fence_info,
#      the registers after, the newest devcoredump
#   9. the verdict, from the status reads after the clear:
#      REPLAYED     a read after the clear shows a fault again (STATUS != 0, VMID = the lazywr VMID, RW = write):
#                   the store is reissued and still faults -> the mapping is not visible to the walker (reading 2):
#                   a 0006 (heavyweight flush, PTE read-back) is next
#      NOT REPLAYED every read after the clear is 0: the store is not reissued once the PTE is valid (reading 1):
#                   route 4 as designed is dead on this chip
#      PASS         lazywr one passed (the clear released something): record it, then the full series is worth a boot
# Stop rules: exit 2 before any GPU job on a failed precondition; exit 3 if pinwait does not PASS (no lazywr).
# The boot is spent after lazywr's ring timeout (R55): no further GPU run; reboot to stock.
set -u
export LC_ALL=C
O=${1:?OUTDIR}
[ "$(id -u)" = 0 ] || { echo "route4d: REFUSED: run it with sudo (root reads the GPU registers)"; exit 2; }
U=${SUDO_USER:?route4d: SUDO_USER is not set, run it with sudo from the user shell}
UH=$(getent passwd "$U" | cut -d: -f6)
E=$UH/bc5-work/exp0443
PW=$E/pinwait
LW=$E/x443f-20261126/lazywr
DRI=/sys/kernel/debug/dri/0000:01:00.0
REGS=$DRI/amdgpu_regs
DF=$DRI/amdgpu_fence_info
mkdir -p "$O" || exit 2
chown "$U" "$O"
log() { echo "route4d: $(date +%T.%N | cut -c1-12) $*" | tee -a "$O/route4d.txt"; }
reg() { # reg read ADDR | reg write ADDR VALUE (hex)
    python3 -c "
import os,sys
f=os.open('$REGS', os.O_RDWR if sys.argv[1]=='write' else os.O_RDONLY)
a=int(sys.argv[2],16)
if sys.argv[1]=='write': os.pwrite(f,int(sys.argv[3],16).to_bytes(4,'little'),a)
print('0x%08x'%int.from_bytes(os.pread(f,4,a),'little'))" "$@"
}
decode() { # STATUS fields (gc_10_1_0_sh_mask.h:12143-12152)
    python3 -c "
v=int('$1',16)
print('more %d walker %d perm 0x%x maperr %d cid %d rw %d atomic %d vmid %d'%(v&1,(v>>1)&7,(v>>4)&15,(v>>8)&1,(v>>9)&0x1ff,(v>>18)&1,(v>>19)&1,(v>>20)&15))"
}

log "== 1. preconditions"
for p in compute_pin noretry bc5_gfx10_xnack bc5_svm_trace bc5_svm_vmid_flush; do
    printf '%s=%s ' "$p" "$(cat /sys/module/amdgpu/parameters/$p 2> /dev/null || echo absent)"
done | tee -a "$O/route4d.txt"; echo | tee -a "$O/route4d.txt"
P=$(for p in compute_pin noretry bc5_gfx10_xnack bc5_svm_trace bc5_svm_vmid_flush; do cat /sys/module/amdgpu/parameters/$p 2> /dev/null || echo x; done | tr -d '\n')
[ "$P" = 10111 ] || { log "REFUSED: parameters $P, expected 10111 (compute_pin noretry bc5_gfx10_xnack bc5_svm_trace bc5_svm_vmid_flush): not the 0005 boot"; exit 2; }
journalctl -k -b --no-pager > "$O/kernel-boot.txt"
grep -q "kfd kfd: added device" "$O/kernel-boot.txt" || { log "REFUSED: no 'kfd kfd: added device' line"; exit 2; }
# the top's gl() set (2026-11-26 route 4d): a bare "amdgpu.*(timeout|reset…)" also matched the kernel command line
# (amdgpu.lockup_timeout, twice) and bc5-gpu-watch's "watching the kernel log for amdgpu resets": three false hits
BAD=$(grep -cE "ring .* timeout|reset (failed|succeeded)|GPU reset|page fault|gfxhub|BC5 0005" "$O/kernel-boot.txt")
[ "$BAD" = 0 ] || { log "REFUSED: $BAD bad kernel line(s) already on this boot"; exit 2; }
[ -e "$REGS" ] && [ -e "$DF" ] && [ -x "$PW" ] && [ -x "$LW" ] || { log "REFUSED: missing $REGS, $DF, $PW or $LW"; exit 2; }
log "preconditions OK: parameters 1 0 1 1 1, KFD added, no bad kernel line"

log "== 2. registers [root]"
C0=$(reg read A120); C2=$(reg read A124); S0=$(reg read A130)
log "before: CNTL $C0 CNTL2 $C2 STATUS $S0"
C2N=$(printf '%x' $((C2 | (1 << 19))))
log "CNTL2 write ENABLE_RETRY_FAULT_INTERRUPT: $C2 -> $(reg write A124 "$C2N")"

log "== 3. dyndbg, fence before [root]"
echo 'file kfd_svm.c +p' > /proc/dynamic_debug/control && log "dyndbg kfd_svm.c +p set"
cat "$DF" > "$O/fence-before.txt"

log "== 4. pinwait (user)"
runuser -u "$U" -- "$PW" --submit --arm same > "$O/pinwait.txt" 2>&1
RC=$?
log "pinwait rc $RC: $(grep RESULT "$O/pinwait.txt")"
[ "$RC" = 0 ] || { log "STOP: pinwait did not PASS; no lazywr. Save and reboot."; exit 3; }

log "== 5. lazywr one (user, background)"
T0=$(date +%s.%N)
runuser -u "$U" -- "$LW" --submit --arm one > "$O/lw-one.txt" 2>&1 &
LP=$!
at() { # sleep until T0 + $1 seconds
    python3 -c "import time; t=$T0+$1-time.time(); time.sleep(t) if t>0 else None"
}

log "== 6. +1.0 s [root]: the first latch, the trace line, the PTE, the clear"
at 1.0
S1=$(reg read A130); log "STATUS at +1.0 s: $S1 ($(decode "$S1"))"
journalctl -k -b --no-pager --since "-30s" | grep -E "BC5 0005|svm|gfxhub" > "$O/trace-at-1s.txt"
LINE=$(grep -m1 "BC5 0005: retry fault" "$O/trace-at-1s.txt")
if [ -n "$LINE" ]; then log "trace: $LINE"; else log "trace: NO BC5 0005 LINE (the fault did not reach the handler: bit 19 not effective?)"; fi
VMID=$(echo "$LINE" | sed -n 's/.*vmid \([0-9]*\) addr.*/\1/p')
ADDR=$(echo "$LINE" | sed -n 's/.* addr \(0x[0-9a-f]*\) .*/\1/p')
if [ -n "$VMID" ] && [ -n "$ADDR" ] && command -v umr > /dev/null; then
    timeout 5 umr --vm-decode "$VMID@$ADDR" 1 > "$O/vm-decode.txt" 2>&1
    log "umr --vm-decode $VMID@$ADDR 1: rc $?, $(grep -ciE "pte|valid" "$O/vm-decode.txt") PTE/valid lines (vm-decode.txt)"
fi
reg write A120 "$(printf '%x' $(( $(reg read A120) | 1 )))" > /dev/null
S2=$(reg read A130); log "CLEAR (CNTL bit 0 strobe): STATUS now $S2 ($(decode "$S2")), CNTL $(reg read A120)"

log "== 7. STATUS every 0.5 s to +5.0 s [root]; the hang dump at +1.5 s"
REPL=0
for k in 1 2 3 4 5 6 7 8; do
    at "$(python3 -c "print(1.0 + 0.5 * $k)")"
    [ "$k" = 1 ] && { /usr/local/bin/bc5-gpu-hang-dump > "$O/hang-dump.txt" 2>&1 & }
    S=$(reg read A130)
    log "STATUS +$(python3 -c "print(1.0 + 0.5 * $k)") s: $S ($(decode "$S"))"
    [ "$S" != 0x00000000 ] && REPL=$((REPL + 1))
done

log "== 8. wait for lazywr and the ring timeout; save [root]"
wait "$LP"; LRC=$?
log "lazywr rc $LRC: $(grep RESULT "$O/lw-one.txt")"
at 13.0
wait
cat "$DF" > "$O/fence-after.txt"
log "after: CNTL $(reg read A120) CNTL2 $(reg read A124) STATUS $(reg read A130)"
journalctl -k -b -o short-precise --no-pager > "$O/kernel-run.txt"
dmesg > "$O/dmesg.txt"
D=$(ls -t "$UH"/bc5-data/captures/devcoredump/ 2> /dev/null | head -1)
[ -n "$D" ] && cp -a "$UH/bc5-data/captures/devcoredump/$D" "$O/" && log "newest devcoredump: $D"
grep -E "BC5 0005|ring .* timeout|reset" "$O/kernel-run.txt" | tail -8 | tee -a "$O/route4d.txt"
chown -R "$U" "$O"

log "== 9. verdict"
if [ "$LRC" = 0 ]; then
    log "VERDICT PASS: lazywr one passed on this boot (after the status clear): the series is worth a boot"
elif [ -z "$LINE" ]; then
    log "VERDICT NO DELIVERY: no 'BC5 0005' line: the retry fault did not reach the handler despite bit 19"
elif [ "$REPL" -gt 0 ]; then
    log "VERDICT REPLAYED ($REPL of 8 reads after the clear show a fault): the store is reissued and faults again: reading 2, a 0006 (heavyweight flush, PTE read-back) is next"
else
    log "VERDICT NOT REPLAYED (all 8 reads after the clear are 0): the store is not reissued once the PTE is valid: reading 1, route 4 as designed is dead on this chip"
fi
log "done. The boot is spent if the ring timed out (R55): reboot to stock, then disarm."
