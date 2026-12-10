#!/usr/bin/python3 -I
# exp 0454: the writers of the fence's step-backs. Reads one lp439 file of build d3 (poll lines plus lw454's "cpu" lines)
# usage: lwjoin454.py <lp439 file> [lo addr hex, default 0x1200006890]
# Step-backs as fence454.py finds them (polls under 0.2 ms apart merged, the 64-bit value lower than the one before).
# For each step-back: the CPU writes of the fence (lw454 "cpu" lines on lo or lo+4) in the 5 ms before it that wrote
# the stepped-to dword values. Totals: every CPU write of the fence by thread, kind and packet class, and per class how
# many wrote a value below the value the word held just before (a backwards write).
import sys
from collections import Counter
f = sys.argv[1]
lo_a = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x1200006890
hi_a = lo_a + 4
lo = hi = 0; prev = 0; last_t = -1.0; pend = False
backs = []; cpu = []
tot = Counter(); bwd = Counter()

def settle(t):
    global prev, pend
    v = (hi << 32) | lo
    if v != prev:
        if v < prev:
            backs.append((t, prev, v))
        prev = v
    pend = False

with open(f, 'rb') as fh:
    for raw in fh:
        p = raw.split()
        if len(p) >= 4 and p[1] == b'cpu':
            try:
                t = float(p[0]); a = int(p[2], 16); v = int(p[3], 16)
            except ValueError:
                continue
            rest = raw.decode('utf-8', 'replace').split(' site ', 1)[-1].strip()
            w = rest.split()
            # site N thread X replay SUB KIND N dwords at OFF packet CLASS
            thr = w[2] if len(w) > 2 else '?'; kind = w[6] if len(w) > 6 else '?'; cls = w[-1] if w else '?'
            cpu.append((t, a, v, rest))
            key = (thr, kind, cls)
            tot[key] += 1
            # backwards against the word as polled so far (a 64-bit write at lo: compare whole; a 32-bit at lo+4: the high half)
            if a == lo_a:
                if v < prev:
                    bwd[key] += 1
            elif a == hi_a:
                if (v & 0xffffffff) < hi:
                    bwd[key] += 1
            continue
        if len(p) != 5 or p[1] != b'poll':
            continue
        try:
            t = float(p[0]); a = int(p[2], 16); n = int(p[4], 16)
        except ValueError:
            continue
        if a not in (lo_a, hi_a):
            continue
        if pend and t - last_t > 0.0002:
            settle(last_t)
        if a == lo_a:
            lo = n
        else:
            hi = n
        pend = True
        last_t = t
if pend:
    settle(last_t)
print(f"lwjoin454: {f}: {len(backs)} steps back, {len(cpu)} CPU writes of the fence")
for k, n in tot.most_common():
    print(f"lwjoin454: cpu writes thread {k[0]} kind {k[1]} {k[2]}: {n} ({bwd[k]} backwards)")
named = Counter(); unnamed = 0
for t, o, v in backs:
    vlo, vhi = v & 0xffffffff, v >> 32
    hits = [c for c in cpu if t - 0.005 <= c[0] <= t + 0.0002 and ((c[1] == lo_a and (c[2] & 0xffffffff) == vlo) or (c[1] == hi_a and (c[2] & 0xffffffff) == vhi) or (c[1] == lo_a and c[2] == v))]
    if hits:
        h = hits[-1]
        named[' '.join(h[3].split()[2:3] + h[3].split()[6:7] + h[3].split()[-1:])] += 1
    else:
        unnamed += 1
for t, o, v in backs[:12]:
    vlo, vhi = v & 0xffffffff, v >> 32
    hits = [c for c in cpu if t - 0.005 <= c[0] <= t + 0.0002 and ((c[1] == lo_a and (c[2] & 0xffffffff) == vlo) or (c[1] == hi_a and (c[2] & 0xffffffff) == vhi))]
    print(f"lwjoin454: back {t:.6f} 0x{o:x} -> 0x{v:x}: " + (f"{hits[-1][0]:.6f} cpu 0x{hits[-1][1]:x} 0x{hits[-1][2]:x} {hits[-1][3]}" if hits else "no CPU write of that value in the 5 ms before (a GPU write)"))
print("lwjoin454: step-backs by the writer of the stepped-to value: " + ", ".join(f"{k}: {n}" for k, n in named.most_common()) + f"; no CPU write found (GPU): {unnamed}")
