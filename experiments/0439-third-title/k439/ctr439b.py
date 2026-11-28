#!/usr/bin/env python3
# BC5 exp 0439 (tag ctr439b, 11-25, the top session's order: the GFX-waits-on-compute ordering, step a). For each
# cross-queue wait of the title's dcb in a dumped frame (sr439b capture: events.bin PIECE and EVENT records, ops.tsv,
# index.tsv): the acb ops that run before the RELEASE_MEM the wait waits for (same submit and ring, earlier in its
# stream) and the dcb ops after the wait. Surfaces bound by both ("v": a descriptor in the op's user data, read or write
# not told apart; "w": a colour target) are what the dcb's work after the wait may read before the acb has written it,
# when the wait is not honoured on the GPU (BC5's filter drops a wait on a label no packet of the same IB writes,
# be/src/policy.cpp self_waits_only, and the CPU replay after the job then gives up after 8 ms: ctr439).
# Plain buffers that nearly every op binds (constants) are counted apart: a surface bound by more than SHARED (50 %) of
# the frame's ops is reported as "common", not as a dependency.
#   ctr439b.py <capture dir> [lo hi]
import collections
import csv
import struct
import sys

d = sys.argv[1]
lo = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x20000080c0
hi = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x2000008300
SHARED = 0.5
data = open(d + '/events.bin', 'rb').read()
pos = {}   # op seq -> (submit, ring, piece, dword)
waits, rels = [], []   # (submit, ring, piece, dword, label, ref/value)
o = 0
while o + 12 <= len(data):
    mg, ty, nb = struct.unpack_from('<III', data, o)
    if mg != 0x39343345 or nb < 12:
        break
    if ty == 1:
        seq, sub, ring, piece, dword = struct.unpack_from('<IIiII', data, o + 12)
        pos[seq] = (sub, ring, piece, dword)
    elif ty == 5:
        sub, ring, piece, addr, nd = struct.unpack_from('<IiIQI', data, o + 12)
        dw = struct.unpack_from('<%dI' % nd, data, o + 36)
        i = 0
        while i < nd:
            h = dw[i]
            if h >> 30 == 3:
                cnt = ((h >> 16) & 0x3fff) + 1
                op = (h >> 8) & 0xff
                body = dw[i + 1:i + 1 + cnt]
                if op == 0x3c and len(body) >= 4:
                    a = (body[1] | (body[2] << 32)) & ~3
                    if lo <= a < hi:
                        waits.append((sub, ring, piece, i, a, body[3]))
                elif op == 0x49 and len(body) >= 6:
                    a = (body[2] | (body[3] << 32)) & ~3
                    if lo <= a < hi:
                        rels.append((sub, ring, piece, i, a, body[4]))
                i += 1 + cnt
            else:
                i += 1
    o += nb
ops = list(csv.DictReader(open(d + '/ops.tsv'), delimiter='\t'))
surf = {r['id']: r for r in csv.DictReader(open(d + '/index.tsv'), delimiter='\t')}
refs = {}
for r in ops:
    s = int(r['seq'])
    refs[s] = [x.split(':') for x in r['refs'].split(',') if ':' in x]
bound = collections.Counter()
for s, rr in refs.items():
    for sid, k in set((a, b) for a, b in rr):
        bound[sid] += 1
nops = len(refs)
common = {sid for sid, n in bound.items() if n > SHARED * nops}
print('frame: %d ops, %d surfaces bound by more than %d %% of them (common, left out)' % (nops, len(common), SHARED * 100))
tot = collections.Counter()
for (ws, wr, wp, wd, a, ref) in waits:
    if wr != -1:
        continue
    writers = [r for r in rels if r[4] == a and r[1] != -1]
    if not writers:
        print('dcb wait on 0x%x (piece %d): no acb release of it in the frame' % (a, wp))
        continue
    rs, rr, rp, rd, _, val = writers[0]
    before = [s for s, p in pos.items() if p[0] == rs and p[1] == rr and (p[2], p[3]) < (rp, rd)]
    after = [s for s, p in pos.items() if p[1] == -1 and p[0] == ws and (p[2], p[3]) > (wp, wd)]
    acb = collections.Counter(sid for s in before for sid, k in refs.get(s, []) if sid not in common)
    dcb = collections.Counter(sid for s in after for sid, k in refs.get(s, []) if sid not in common)
    both = sorted(set(acb) & set(dcb), key=lambda x: -dcb[x])
    first = {}
    for s in sorted(after):
        for sid, k in refs.get(s, []):
            if sid in acb and sid not in first:
                first[sid] = s
    print('dcb wait on 0x%x (piece %d dword %d, ref 0x%x) <- acb submit %d ring %d piece %d dword %d (value 0x%x): %d acb ops before the release, %d dcb ops after the wait; surfaces bound by both: %d'
          % (a, wp, wd, ref, rs, rr, rp, rd, val, len(before), len(after), len(both)))
    for sid in both[:12]:
        s = surf.get(sid, {})
        print('    #%s %s %s %sx%s fmt %s role %s: acb ops %d, dcb ops after %d, first dcb op %d (%d ops after the wait)'
              % (sid, s.get('base', '?'), s.get('kind', '?'), s.get('w', '?'), s.get('h', '?'), s.get('fmt', '?'), s.get('role', '?'),
                 acb[sid], dcb[sid], first.get(sid, -1), sum(1 for x in after if x < first.get(sid, -1))))
    tot['waits'] += 1
    tot['shared'] += len(both)
print('dcb waits on acb releases: %d; surfaces the dcb binds after the wait that the acb binds before its release: %d in all' % (tot['waits'], tot['shared']))
