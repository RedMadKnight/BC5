#!/usr/bin/env bash
# BC5 exp 0439 (tag xh439): rides one after another through the slot, each in its own log, stopping at the first GPU kernel
# line (R55) or a refused slot. Args: <slot script> <bound s> <arm> [arm ...]. The slot itself checks for an emulator and the
# box lock before each arm. CS_* words (CS_PRIV, CS_HADD, ...) pass through the environment.
S=$1; B=$2; shift 2
gl() { journalctl -k -b --no-pager 2> /dev/null | grep -c -E 'amdgpu.*(timeout|reset|fault|hang)|ring .* timeout|GPU reset'; }
g0=$(gl)
for a in "$@"; do
    log=raw/slot439-$a-$(date +%H%M).txt
    echo "chain: $(date +%T) $a -> $log"
    CS_ARMS=$a CS_BOUND=$B bash "$S" > "$log" 2>&1
    grep -a "STOP" "$log" | head -2
    [ "$(gl)" = "$g0" ] || { echo "chain: a GPU kernel line after $a ($g0 -> $(gl)): stop (R55)"; exit 1; }
    grep -qa "STOP" "$log" && { echo "chain: the slot stopped in $a: stop"; exit 1; }
done
echo "chain: $(date +%T) done"
