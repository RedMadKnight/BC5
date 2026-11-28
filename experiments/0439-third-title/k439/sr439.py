#!/usr/bin/env python3
# BC5 exp 0439 (tag sr439, 11-27): the Ray Tracing fault's address in dumped buffers. Reads every file under the given
# directories (command-buffer dumps, frame dumps; the title's data, so this runs on the box and prints offsets and words
# only) and reports where a 32-bit word or a 64-bit pair names the faulting page or its two-bit twin:
#   base >> 8 (texture / BVH descriptor word 0):  0x537dd580, 0x507dd580 (low 4 bits free: the 4-KiB page)
#   the 40-bit address >> 12 in one word:          0x537dd58,  0x507dd58
#   a 64-bit byte address in the page:             0x53_7dd58xxx, 0x50_7dd58xxx (lo word + hi word 0x53 / 0x50)
# and, given a fault record directory, every guest view and GPU mapping above the eager anon view's end.
# Usage: python3 sr439.py [--record <fault dir>] [--page 0x537dd58000] [--twin 0x507dd58000] <dir> [<dir> ...]
import argparse
import os
import struct

ap = argparse.ArgumentParser()
ap.add_argument('--record')
ap.add_argument('--page', default='0x537dd58000')
ap.add_argument('--twin', default='0x507dd58000')
ap.add_argument('--above', default='0x50d5400000')
ap.add_argument('dirs', nargs='*')
a = ap.parse_args()
pages = {'fault': int(a.page, 16) >> 12, 'twin': int(a.twin, 16) >> 12}

hits = 0
for d in a.dirs:
    for root, _, files in os.walk(d):
        for f in sorted(files):
            p = os.path.join(root, f)
            try:
                b = open(p, 'rb').read()
            except OSError:
                continue
            n = len(b) // 4
            w = struct.unpack('<%dI' % n, b[:n * 4])
            for i, v in enumerate(w):
                for name, pg in pages.items():
                    kind = None
                    if (v & 0xfffffff0) == (pg << 4) & 0xffffffff:
                        kind = 'base>>8'
                    elif v == pg & 0xffffffff:
                        kind = 'addr>>12'
                    elif i + 1 < n and (v >> 12) == (pg & 0xfffff) and w[i + 1] & 0xffff == pg >> 20:
                        kind = '64-bit'
                    if kind:
                        hits += 1
                        ctx = ' '.join('%08x' % x for x in w[max(0, i - 4):i + 8])
                        print('%s %s %s +0x%x (dword %d): %08x  [%s]' % (name, kind, p, i * 4, i, v, ctx))
print('sr439: %d hit(s) in %d dir(s)' % (hits, len(a.dirs)))

if a.record:
    above = int(a.above, 16)
    for fn, cv, cs in (('layout-views.txt', 1, 2), ('layout-mappings.txt', 0, 1)):
        rows = []
        for l in open(os.path.join(a.record, fn), errors='replace'):
            if l.startswith('#'):
                continue
            p = l.split()
            try:
                va, sz = int(p[cv], 16), int(p[cs], 16)
            except (IndexError, ValueError):
                continue
            if va + sz > above and va < 0x8000000000:
                rows.append((va, sz, l.rstrip()))
        print('%s: %d range(s) between 0x%x and 0x8000000000' % (fn, len(rows), above))
        for va, sz, l in sorted(rows)[:40]:
            print('   0x%x..0x%x  %s' % (va, va + sz, l[:120]))
