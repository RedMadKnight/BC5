#!/usr/bin/env python3
# BC5 exp 0439 (tag ac439 v7.1 report, 11-26): the real GPU-first set per title in three classes, from a v7.1 run:
#   b0   - its view promoted by a wide span by the time it was first seen (no uncov-b0 line);
#   late - named by the scan or tg439 (DT_SET / DT_TGT ranges, any width), but not covered by b0 in time;
#   none - named by nothing we parse in the whole run;
# and, for "none", the map call's facts from the run's own log (the block after "start = ..., offset = ..."):
# size, prot, type, name, mode, gpu_mode, flags, shared, reason.
# The GPU-first set: "zgpu" lines (a chunk all zero at its first watch that the GPU writes with no CPU soft-dirty at any
# VA of its backing pages); for an EAGER-off run also the v5 "gpu-first" lines (a chunk newly holding data, no CPU write).
# Usage: python3 an71439.py <gw> <set> <tgt> <emulator log>
import re
import sys
from collections import Counter

gw, setf, tgtf, log = sys.argv[1:5]
CH = 0x200000

rng = []
for fn in (setf, tgtf):
    try:
        for ln in open(fn, errors='replace'):
            if ln.startswith('#'):
                continue
            p = ln.split()
            try:
                rng.append((float(p[0]), int(p[-2], 16), int(p[-1], 16)))
            except (ValueError, IndexError):
                pass
    except FileNotFoundError:
        pass
rng.sort(key=lambda r: r[1])

maps = []  # (start, end, facts dict)
rx = re.compile(r'start = 0x([0-9a-f]+), offset = 0x([0-9a-f]+), length = 0x([0-9a-f]+), prot = 0x([0-9a-f]+), type = 0x([0-9a-f]+), op = (\d+)')
cur = None
try:
    for raw in open(log, 'rb'):
        ln = raw.decode('latin1')
        m = rx.search(ln)
        if m:
            st, off, le, pr, ty, op = m.groups()
            cur = {'start': int(st, 16), 'offset': int(off, 16), 'length': int(le, 16), 'prot': pr, 'type': ty, 'op': op}
            maps.append(cur)
            continue
        if cur is not None:
            mm = re.match(r'\s*(name|mode|gpu_mode|flags|shared|reason)\s*=\s*(.*)$', ln.strip('\x1b[0m').strip())
            if mm and mm.group(1) not in cur:
                cur[mm.group(1)] = mm.group(2).strip()
except FileNotFoundError:
    pass


def mapfacts(c):
    for mp in reversed(maps):
        if mp['op'] == '0' and mp['start'] <= c < mp['start'] + mp['length'] or (mp['op'] == '0' and c <= mp['start'] < c + CH):
            return mp
    return None


_tn = None


def named(c):
    global _tn
    if _tn is None:  # first named time per GPU-first chunk, one pass over the ranges
        want = set(first)
        _tn = {}
        for t, lo, hi in rng:
            for k in range(lo // CH, (hi - 1) // CH + 1 if hi - lo <= (1 << 31) else lo // CH):
                cc = k * CH
                if cc in want and (cc not in _tn or t < _tn[cc]):
                    _tn[cc] = t
    return _tn.get(c)


first = {}
unc_b0 = set()
for ln in open(gw):
    p = ln.split()
    if len(p) < 3 or p[0].startswith('#'):
        continue
    if p[1] in ('zgpu', 'gpu-first'):
        c = int(p[2], 16) & ~(CH - 1)
        first.setdefault(c, (float(p[0]), p[1]))
    elif p[1] == 'uncov-b0':
        unc_b0.add(int(p[2], 16) & ~(CH - 1))

cls = Counter()
none = []
for c, (t, kind) in sorted(first.items()):
    if kind == 'zgpu' and c not in unc_b0:
        cls[('b0', kind)] += 1
        continue
    tn = named(c)
    if tn is not None:
        cls[('late' if kind == 'zgpu' else 'named', kind)] += 1
    else:
        cls[('none', kind)] += 1
        none.append((t, c, kind))
print('GPU-first chunks:', len(first), dict(cls))
fc = Counter()
for t, c, kind in none:
    mp = mapfacts(c)
    key = 'no map line' if mp is None else 'len 0x%x prot 0x%s type 0x%s name %s mode %s gpu_mode %s flags %s shared %s reason %s' % (
        mp['length'], mp['prot'], mp['type'], mp.get('name', '?'), mp.get('mode', '?'), mp.get('gpu_mode', '?'), mp.get('flags', '?'),
        mp.get('shared', '?'), mp.get('reason', '?'))
    fc[key] += 1
print('named by nothing: %d chunks; map-call facts:' % len(none))
for k, n in fc.most_common(20):
    print('  %4d  %s' % (n, k))
for t, c, kind in none[:12]:
    print('  first seen %.3f s %s 0x%x' % (t, kind, c))
