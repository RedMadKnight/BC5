#!/usr/bin/env python3
# BC5 exp 0439 (tag ctr439, 11-25 day, the top session's step 4, Q49): which packets of a dumped frame (sr439b
# events.bin, PIECE records: every piece of every submit of the frame) touch the counters the "TIMED OUT" waits wait on,
# 0x20000080c0-0x20000082ff. Walks the type-3 packets of each piece; a packet is listed when a 64-bit address formed by
# two consecutive body dwords (lo, hi), or a register-space address, falls in the range. Also lists the BLOCK records
# (user-data memory of the frame's draws and dispatches) holding a pointer into the range: a shader may write them.
#   ctr439.py <capture dir> [lo hi]
import struct
import sys
from collections import Counter

d = sys.argv[1]
lo = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x20000080c0
hi = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x2000008300
OPS = {0x10: 'NOP', 0x1e: 'ATOMIC_MEM', 0x22: 'COND_EXEC', 0x37: 'WRITE_DATA', 0x3c: 'WAIT_REG_MEM', 0x3f: 'INDIRECT_BUFFER',
       0x40: 'COPY_DATA', 0x46: 'EVENT_WRITE', 0x49: 'RELEASE_MEM', 0x50: 'DMA_DATA', 0x58: 'ACQUIRE_MEM', 0x2d: 'DRAW_INDEX_AUTO',
       0x15: 'DISPATCH_DIRECT', 0x16: 'DISPATCH_INDIRECT', 0x76: 'SET_SH_REG', 0x69: 'SET_CONTEXT_REG', 0x79: 'SET_UCONFIG_REG',
       0xa0: 'SET_CONTEXT_REG_INDEX?', 0x9f: 'LOAD_UCONFIG?', 0x47: 'EVENT_WRITE_EOS?', 0x2b: 'COND_WRITE?', 0x3d: 'MEM_SEMAPHORE?'}
data = open(d + '/events.bin', 'rb').read()
o = 0
hits = Counter()
lines = []
blocks = []
pieces = 0
while o + 12 <= len(data):
    mg, ty, nb = struct.unpack_from('<III', data, o)
    if mg != 0x39343345 or nb < 12:
        print('bad record at', o)
        break
    if ty == 5:
        submit, ring, piece, addr, nd = struct.unpack_from('<IiIQI', data, o + 12)
        dw = struct.unpack_from('<%dI' % nd, data, o + 12 + 24)
        pieces += 1
        i = 0
        while i < nd:
            h = dw[i]
            t = h >> 30
            if t == 3:
                cnt = ((h >> 16) & 0x3fff) + 1
                op = (h >> 8) & 0xff
                body = dw[i + 1:i + 1 + cnt]
                for k in range(len(body) - 1):
                    a = (body[k] | (body[k + 1] << 32)) & ~3
                    if lo <= a < hi:
                        name = OPS.get(op, '0x%02x' % op)
                        hits[(name, ring)] += 1
                        lines.append('submit %d ring %d piece %d dword %d %s body %s (addr 0x%x)' % (submit, ring, piece, i, name, ' '.join('%08x' % x for x in body[:8]), a))
                        break
                i += 1 + cnt
            elif t == 2:
                i += 1
            else:
                i += 1
    elif ty == 2:
        seq, lvl, addr, ln, hsh = struct.unpack_from('<IIQIQ', data, o + 12)
        b = data[o + 12 + 28:o + 12 + 28 + ln]
        for k in range(0, len(b) - 7, 4):
            a = struct.unpack_from('<Q', b, k)[0] & ~3
            if lo <= a < hi:
                blocks.append('op seq %d level %d block 0x%x +0x%x -> 0x%x' % (seq, lvl, addr, k, a))
    o += nb
print('pieces %d; packets touching 0x%x-0x%x:' % (pieces, lo, hi))
for (n, r), c in sorted(hits.items(), key=lambda x: -x[1]):
    print('  %-16s ring %3d: %d' % (n, r, c))
for l in lines[:60]:
    print(l)
print('user-data blocks holding a pointer into the range: %d' % len(blocks))
for l in blocks[:20]:
    print(l)
