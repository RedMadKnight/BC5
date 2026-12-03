#!/usr/bin/env bash
# BC5 exp 0447 (box side): the start gate of lessons R55/R60, read at the moment of the start: exit 0 only when this
# boot's kernel log could be read and holds no amdgpu timeout, reset, page-fault or wedged line; prints why otherwise.
# (2026-11-26: n447s1 started 14 s after a ring timeout of another session's run; the runner counted the lines and
# did not refuse.)
export LC_ALL=C
o=$(journalctl -k -b --no-pager 2> /dev/null) && [ -n "$o" ] || { echo "gate0447: the kernel log could not be read: refused"; exit 3; }
n=$(printf '%s\n' "$o" | grep -E 'amdgpu [0-9a-f]{4}:' | grep -v TMZ | grep -ciE 'timeout|reset|page fault|wedged')
[ "$n" = 0 ] || { echo "gate0447: this boot ($(cut -c1-8 /proc/sys/kernel/random/boot_id)) has $n GPU timeout/reset/fault lines: refused (R55)"; exit 4; }
exit 0
