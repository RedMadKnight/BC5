#!/usr/bin/python3 -I
# exp 0454: step-backs of the title's 64-bit PushBuffer fence in an lp439 file (polls of <lo addr> and <lo addr>+4).
# usage: fence454.py <lp439 file> [lo addr hex, default 0x1200006890] [target hex]
# Poll lines closer than 0.2 ms are merged into one change (one write seen in two 4-byte reads); after each merged
# change the 64-bit value is compared with the previous one. Prints the count of steps back (to a lower sequence number
# / inside one), the first ones, counts per 30 s, and the last value.
import sys
f = sys.argv[1]
lo_a = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x1200006890
hi_a = lo_a + 4
tgt = int(sys.argv[3], 16) if len(sys.argv) > 3 else None
lo = hi = 0
prev = 0
last_t = -1.0
pend = False
backs = []
nchg = 0

def settle(t):
    global prev, pend, nchg
    v = (hi << 32) | lo
    if v != prev:
        nchg += 1
        if v < prev:
            backs.append((t, prev, v))
        prev = v
    pend = False

with open(f, 'rb') as fh:
    for raw in fh:
        p = raw.split()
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
seqb = sum(1 for _, o, v in backs if (v >> 32) < (o >> 32))
print(f"fence454: {f}: {nchg} changes, {len(backs)} steps back ({seqb} to a lower sequence number, {len(backs) - seqb} inside one)")
for t, o, v in backs[:5]:
    print(f"fence454:   first: {t:.3f} s 0x{o:x} -> 0x{v:x}")
bins = {}
for t, _, _ in backs:
    bins[int(t // 30) * 30] = bins.get(int(t // 30) * 30, 0) + 1
print("fence454: per 30 s: " + (", ".join(f"{k}-{k + 30}: {bins[k]}" for k in sorted(bins)) or "none"))
print(f"fence454: last value 0x{prev:x} at {last_t:.3f} s" + (f"; target 0x{tgt:x}: {'below' if prev < tgt else 'reached'}" if tgt is not None else ""))
