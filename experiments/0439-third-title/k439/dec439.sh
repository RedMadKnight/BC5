#!/usr/bin/env bash
# BC5 exp 0439 (tag dec439, 11-27): read a fault record (or an exit-drain record) from a real play within minutes.
#   bash dec439.sh [<fault dir>]     (default: the newest under ~/bc5-data/captures/faults)
# Prints: the record's head (kind, address, soft-CP timeouts), the kernel's fault lines of this boot, heads.txt (jobs in
# flight, each ring's standing wait and its writer), quick.txt's fences (emitted vs signalled per ring), the last acbs per
# queue (any queue whose newest acb has no fence), cpuwrites.txt: the labels written most and any label written to a LOWER
# value than earlier in the ring (the roll-back signature of 143305), and the play's meta.txt (start, end, rc).
set -u
F=${1:-$(ls -td "$HOME"/bc5-data/captures/faults/*/ 2> /dev/null | head -1)}; F=${F%/}
[ -d "$F" ] || { echo "dec439: no record"; exit 1; }
echo "== record $F"; sed -n '1,14p' "$F/record.txt" 2> /dev/null | cut -c1-240
echo "== kernel (this boot)"; journalctl -k -b --no-pager 2> /dev/null | grep -aiE "amdgpu.*(page fault|UTCL2|client ID|PERMISSION|MAPPING|ring .* timeout|reset)" | head -12 | cut -c40-230
echo "== heads"; cut -c1-260 "$F/heads.txt" 2> /dev/null
echo "== fences (quick, first sample)"; awk '/^--- ring/{r=$0} /Last signaled/{s=$NF} /Last emitted/{if ($NF != s) print r, "signaled", s, "emitted", $NF}' "$F/quick.txt" 2> /dev/null | head -12
echo "== acbs: queues whose newest acb has no fence"; awk '/^queue /{q=$0} /^  #/{l=$0} /^queue /&&p{print p} {if (/^  #/) p=q " " l}' "$F/acbs.txt" 2> /dev/null | grep "fence -" | cut -c1-200 | head -8
echo "== cpuwrites: the most written words, and labels written lower than before"
python3 -I - "$F/cpuwrites.txt" << 'PYEOF'
import sys, re, collections
try: L = open(sys.argv[1], errors="replace").read().splitlines()[1:]
except OSError: sys.exit(0)
c = collections.Counter(); last = {}; back = []
for l in L:
    m = re.search(r"age ([0-9.]+) s\s+(\S+ ?\S*)\s+\S+\s+(0x[0-9a-f]+) <- (0x[0-9a-f]+)", l)
    if not m: continue
    age, op, a, v = float(m.group(1)), m.group(2), int(m.group(3), 16), int(m.group(4), 16)
    c[a] += 1
    if 0x2000008000 <= a < 0x2000010000:
        if a in last and v < last[a][1] and last[a][1] - v < 0x100: back.append("0x%x: 0x%x at %.6f s -> 0x%x at %.6f s" % (a, last[a][1], last[a][0], v, age))
        last[a] = (age, v)
print("  most written:", " ".join("0x%x:%d" % (a, n) for a, n in c.most_common(8)))
print("  labels written BACKWARDS (the 143305 signature): %d" % len(back)); [print("   ", b) for b in back[:10]]
PYEOF
M=$(ls -td "$HOME"/bc5-work/exp0439/runs/fix-* 2> /dev/null | head -1); [ -n "$M" ] && { echo "== his play $M"; cat "$M/meta.txt"; }
