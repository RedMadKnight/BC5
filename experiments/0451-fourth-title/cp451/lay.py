# BC5 exp 0451 (tag cp451): slot offset (bytes, from CP_IB1_BASE) to piece, by direct.cpp's layout (root 344 dwords, each piece padded to 8). usage: python -I lay.py <probe .pieces.txt> <offset>
# Offline only; reads files on the laptop. Inputs are private (devcoredumps, the timeout probe's piece dumps): never commit them.
# Packet layouts: Mesa src/amd/common/sid.h (the box's sparse checkout ~/src/mesa at 0866ae7). TODO(verify): opcode names
# marked with "?" and the meaning of CP_IB1_BUFSZ (left to fetch) and CP_IB1_CMD_BUFSZ (IB size), read from these dumps only.
import sys,re
pt, target = sys.argv[1], int(sys.argv[2],0)//4
off = 344
rows=[]
for l in open(pt):
    m = re.match(r"piece (\d+) \(call depth (\d+), chained at dword (\d+) of (.*?)\): (0x[0-9a-f]+), (\d+) dwords", l)
    if m:
        n=int(m.group(6)); pad=(n+7)&~7
        rows.append((int(m.group(1)),off,n,m.group(5)))
        hit = "  <== IB1" if off==target else ("  (IB1 inside, +%d)"%(target-off) if off<target<off+pad else "")
        if hit or abs(off-target)<300: print("piece %s off %d n %d %s depth %s%s"%(m.group(1),off,n,m.group(5),m.group(2),hit))
        off+=pad
print("total pieces",len(rows),"end",off)
