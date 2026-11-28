#!/usr/bin/env python3
# BC5 exp 0439 (tag cq439, 11-26 evening): decode a kept command buffer (pq439's DCB_KEEP .bin, little-endian dwords)
# from dword 0 to <stop>: every type-3 packet with its opcode name; ACQUIRE_MEM (0x58) with CP_COHER_CNTL (dword 1) and
# GCR_CNTL (dword 7), RELEASE_MEM (0x49) with event type/index and the GCR bits of dword 1, EVENT_WRITE's event, and the
# WAIT_REG_MEM / WRITE_DATA operands. Field layouts: Mesa src/amd/registers/pkt3.json (GCR_CNTL at 0x587,
# RELEASE_MEM_OP at 0x491, gfx10) and gfx10.json (CP_COHER_CNTL).
# Usage: python3 acbdec439.py <file.bin> [stop dword]
import struct
import sys

NAMES = {0x10: 'NOP', 0x12: 'CLEAR_STATE', 0x15: 'DISPATCH_DIRECT', 0x16: 'DISPATCH_INDIRECT', 0x22: 'COND_EXEC',
         0x28: 'CONTEXT_CONTROL', 0x33: 'INDIRECT_BUFFER_CNST', 0x37: 'WRITE_DATA', 0x3c: 'WAIT_REG_MEM',
         0x3f: 'INDIRECT_BUFFER', 0x46: 'EVENT_WRITE', 0x49: 'RELEASE_MEM', 0x50: 'DMA_DATA', 0x58: 'ACQUIRE_MEM',
         0x68: 'SET_CONFIG_REG', 0x69: 'SET_CONTEXT_REG', 0x76: 'SET_SH_REG', 0x79: 'SET_UCONFIG_REG',
         0x8a: 'SET_SH_REG_INDEX', 0x90: 'FRAME_CONTROL', 0x99: 'DISPATCH_TASKMESH'}
GCR = [('GLI_INV', 0, 1), ('GL1_RANGE', 2, 3), ('GLM_WB', 4, 4), ('GLM_INV', 5, 5), ('GLK_WB', 6, 6), ('GLK_INV', 7, 7),
       ('GLV_INV', 8, 8), ('GL1_INV', 9, 9), ('GL2_US', 10, 10), ('GL2_RANGE', 11, 12), ('GL2_DISCARD', 13, 13),
       ('GL2_INV', 14, 14), ('GL2_WB', 15, 15), ('SEQ', 16, 17), ('RANGE_IS_PA', 18, 18)]
REL = [('GLM_WB', 12, 12), ('GLM_INV', 13, 13), ('GLV_INV', 14, 14), ('GL1_INV', 15, 15), ('GL2_US', 16, 16),
       ('GL2_RANGE', 17, 18), ('GL2_DISCARD', 19, 19), ('GL2_INV', 20, 20), ('GL2_WB', 21, 21), ('SEQ', 22, 23)]
COHER = [('TC_NC', 3), ('TC_WC', 4), ('TC_INV_METADATA', 5), ('TCL1_VOL', 15), ('TC_WB', 18), ('TCL1', 22), ('TC', 23),
         ('CB', 25), ('DB', 26), ('SH_KCACHE', 27), ('SH_KCACHE_VOL', 28), ('SH_ICACHE', 29), ('SH_KCACHE_WB', 30)]


def fields(v, spec):
    out = []
    for n, lo, hi in spec:
        x = (v >> lo) & ((1 << (hi - lo + 1)) - 1)
        if x:
            out.append(n if hi == lo else '%s=%d' % (n, x))
    return ' '.join(out) or '-'


d = open(sys.argv[1], 'rb').read()
w = struct.unpack('<%dI' % (len(d) // 4), d)
stop = int(sys.argv[2], 0) if len(sys.argv) > 2 else len(w)
i = 0
while i < len(w) and i <= stop:
    h = w[i]
    t = h >> 30
    if t != 3:
        n = 1 if t == 2 else ((h >> 16) & 0x3fff) + 2
        print('%5d type%d %08x' % (i, t, h))
        i += n
        continue
    op = (h >> 8) & 0xff
    n = 1 if ((h >> 16) & 0x3fff) == 0x3fff else ((h >> 16) & 0x3fff) + 2  # count 0x3fff: a one-dword NOP
    b = w[i + 1:i + n]
    s = '%5d %-20s %2ddw' % (i, NAMES.get(op, 'op%02x' % op), n)
    if op == 0x58 and len(b) >= 7:
        s += '  COHER_CNTL %08x [%s]  GCR_CNTL %08x [%s]  base %08x size %08x' % (
            b[0], ' '.join(nm for nm, bit in COHER if b[0] >> bit & 1) or '-', b[6], fields(b[6], GCR), b[3], b[1])
    elif op == 0x49 and len(b) >= 6:
        s += '  event 0x%02x index %d  [%s]  dw2 %08x addr %08x_%08x data %08x' % (
            b[0] & 0x3f, (b[0] >> 8) & 0xf, fields(b[0], REL), b[1], b[3], b[2], b[4])
    elif op == 0x46 and b:
        s += '  event 0x%02x index %d' % (b[0] & 0x3f, (b[0] >> 8) & 0xf)
    elif op == 0x3c and len(b) >= 6:
        s += '  fn %d mem %d engine %d addr %08x_%08x ref %08x mask %08x' % (
            b[0] & 7, (b[0] >> 4) & 1, (b[0] >> 8) & 1, b[2], b[1], b[3], b[4])
    elif op == 0x37 and len(b) >= 3:
        s += '  ctl %08x addr %08x_%08x data %s' % (b[0], b[2], b[1], ' '.join('%08x' % x for x in b[3:6]))
    elif op in (0x76, 0x79, 0x69) and b:
        s += '  reg +0x%x: %s' % (b[0] & 0xffff, ' '.join('%08x' % x for x in b[1:5]))
    else:
        s += '  ' + ' '.join('%08x' % x for x in b[:6])
    print(s)
    i += n
