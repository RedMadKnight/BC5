#!/usr/bin/env python3
# BC5 exp 0448 (tag cq448): the sum of mkcq448.py's lines for one run, and the comparison of two runs.
# Usage: python3 -I cqsum448.py "<label>" [file with the "[cq448]" lines of ANOTHER run, "<its label>"] < the lines of one run
# Per guest queue of the run on stdin:
#   - its first dispatching part: when, on which ring, how much state it got, and the three sets that matter there:
#       tracked   the SH compute registers (0x204-0x3ff) the queue's tracker held, i.e. what the host put in front
#       own       the registers the part itself set before its first dispatch
#       end       every register the queue's tracker held at any time of the run (first + every "grew" line)
#     and from them  LEFT = end - tracked - own : registers this queue writes at some time of the run, which at its
#     first dispatch were neither replayed by the host nor set by the part. For those the first dispatch ran on what the
#     hardware queue held. (If an INDIRECT_BUFFER came before the dispatch, "own" may be short and LEFT too long.)
#   - the rings it was submitted on, in order.
# Per ring: the union of "end" over the queues submitted on it.
# With a second run (the other title): the registers the OTHER run's queues wrote that THIS run's queues never write,
# in all and per ring. Those are the registers this run can only ever have from the hardware queue's own content: if
# the other title ran before in another process and the hardware queue kept them, they are the candidates of item 1
# (kit/DEAD-CODE-BAKE.md). The reverse direction is printed too.
# Limits: register numbers as offsets in the SH space, no names and no values; a ring is the libdrm index, a
# hardware queue only on a boot with pinned rings; a register the title sets only inside a called buffer is in the
# tracker's sets (bc5::full_state follows calls) but not in "own".
import re
import sys
from collections import OrderedDict

LO, HI = 0x204, 0x400
rx_first = re.compile(r'\[cq448\] first: t=([0-9.]+) queue (-?\d+) ring (-?\d+) tid (\d+) part (\d+) dwords, (\d+) dwords of state in front; tracker (present|ABSENT), tracked (\d+):(.*?); '
                      r'set by the part before its first dispatch (\d+):(.*?); first dispatch at dword (-?\d+); an INDIRECT_BUFFER before it: (yes|no)')
rx_ring = re.compile(r'\[cq448\] ring: t=([0-9.]+) queue (-?\d+) from ring (-?\d+) to ring (-?\d+) tid (\d+); dispatching parts so far (\d+); tracked (\d+)')
rx_grew = re.compile(r'\[cq448\] grew: t=([0-9.]+) queue (-?\d+) ring (-?\d+) tid (\d+): \+(\d+) SH compute registers:(.*?); lost (\d+):(.*?); now (\d+)')


def regs(text):
    s = set()
    for w in text.split():
        if w == 'none':
            continue
        a, _, b = w.partition('-')
        a = int(a, 16)
        b = int(b, 16) if b else a
        assert LO <= a <= b < HI, w
        s.update(range(a, b + 1))
    return s


def show(s):
    out, l = [], sorted(s)
    k = 0
    while k < len(l):
        e = k
        while e + 1 < len(l) and l[e + 1] == l[e] + 1:
            e += 1
        out.append('0x%x' % l[k] if e == k else '0x%x-0x%x' % (l[k], l[e]))
        k = e + 1
    return ' '.join(out) if out else 'none'


def read(lines):
    qs, n, t0 = OrderedDict(), 0, None
    for raw in lines:
        line = raw.decode('utf-8', 'replace') if isinstance(raw, bytes) else raw
        k = line.find('[cq448]')
        if k < 0:
            continue
        line = line[k:]
        n += 1
        m = rx_first.match(line)
        if m:
            q = qs.setdefault(int(m.group(2)), dict(end=set(), lost=set(), rings=[], grew=[]))
            q.update(t=float(m.group(1)), ring=int(m.group(3)), n=int(m.group(5)), front=int(m.group(6)), tracker=m.group(7), tracked=regs(m.group(9)), own=regs(m.group(11)),
                     at=int(m.group(12)), ib2=m.group(13))
            q['end'] |= q['tracked']
            q['rings'].append((float(m.group(1)), int(m.group(3))))
            t0 = float(m.group(1)) if t0 is None else min(t0, float(m.group(1)))
            continue
        m = rx_ring.match(line)
        if m:
            q = qs.setdefault(int(m.group(2)), dict(end=set(), lost=set(), rings=[], grew=[]))
            q['rings'].append((float(m.group(1)), int(m.group(4))))
            continue
        m = rx_grew.match(line)
        if m:
            q = qs.setdefault(int(m.group(2)), dict(end=set(), lost=set(), rings=[], grew=[]))
            add = regs(m.group(6))
            q['end'] |= add
            q['lost'] |= regs(m.group(8))
            q['grew'].append((float(m.group(1)), int(m.group(3)), add))
            t0 = float(m.group(1)) if t0 is None else min(t0, float(m.group(1)))
    return qs, n, t0


def by_ring(qs):
    r = {}
    for q in qs.values():
        for ring in set(x[1] for x in q['rings']) | set(g[1] for g in q['grew']):
            r.setdefault(ring, set()).update(q['end'])
    return r


label = sys.argv[1] if len(sys.argv) > 1 else '?'
qs, n, t0 = read(sys.stdin.buffer)
print('== cq448 %s: %d lines; guest queues %d; times below are seconds after the first line (t=%.3f)' % (label, n, len(qs), t0 or 0))
if n == 0:
    print('   no line: BC5_0448_CQREGS was not 1, the build is not mkcq448.py\'s, or no acb part was tracked')
left_all, end_all = set(), set()
for k, q in sorted(qs.items()):
    end_all |= q['end']
    if 't' not in q:
        print('-- queue %d: no dispatching part in the lines; registers its parts set: %d: %s' % (k, len(q['end']), show(q['end'])))
        continue
    left = q['end'] - q['tracked'] - q['own']
    left_all |= left
    late = [(t - t0, add) for t, _, add in q['grew'] if t > q['t']]
    print('-- queue %d: first dispatching part at +%.3f s on ring %d, %d dwords, %d dwords of state in front (tracker %s); first dispatch at dword %d; an INDIRECT_BUFFER before it: %s' % (
        k, q['t'] - t0, q['ring'], q['n'], q['front'], q['tracker'], q['at'], q['ib2']))
    print('   tracked then %d: %s' % (len(q['tracked']), show(q['tracked'])))
    print('   set by the part itself before the dispatch %d: %s' % (len(q['own']), show(q['own'])))
    print('   held at any time of the run %d: %s' % (len(q['end']), show(q['end'])))
    print('   LEFT to the hardware queue at the first dispatch %d: %s' % (len(left), show(left)))
    if late:
        print('   registers first written after the first dispatch, in %d steps, the last at +%.3f s; the first steps: %s' % (
            len(late), late[-1][0], '; '.join('+%.3f s: %s' % (t, show(a)) for t, a in late[:6])))
    if q['lost']:
        print('   registers the tracker lost at some time %d: %s' % (len(q['lost']), show(q['lost'])))
    print('   rings, in order: %s' % ', '.join('%d (+%.3f s)' % (r, t - t0) for t, r in q['rings'][:12]))
rings = by_ring(qs)
print('-- per ring, the registers written by the queues submitted on it:')
for r, s in sorted(rings.items()):
    print('   ring %d: %d: %s' % (r, len(s), show(s)))
print('-- in all: registers written by any queue %d: %s' % (len(end_all), show(end_all)))
print('   LEFT at some queue\'s first dispatch %d: %s' % (len(left_all), show(left_all)))
if len(sys.argv) > 2:
    olabel = sys.argv[3] if len(sys.argv) > 3 else 'the other run'
    oq, on, _ = read(open(sys.argv[2], 'rb'))
    oend = set().union(*[q['end'] for q in oq.values()]) if oq else set()
    print('== against %s (%d lines, %d queues, %d registers written)' % (olabel, on, len(oq), len(oend)))
    a = oend - end_all
    print('   written by %s and NEVER by %s: %d: %s' % (olabel, label, len(a), show(a)))
    b = end_all - oend
    print('   written by %s and never by %s: %d: %s' % (label, olabel, len(b), show(b)))
    orings = by_ring(oq)
    for r in sorted(set(rings) | set(orings)):
        d = orings.get(r, set()) - end_all
        print('   ring %d: left there by %s and never written by %s: %d: %s' % (r, olabel, label, len(d), show(d)))
    print('   (a ring is the libdrm index: the same hardware queue in both runs only on a boot with pinned rings)')
print('row: label=%s | lines=%d | queues=%d | written=%d | left_at_first=%d' % (label, n, len(qs), len(end_all), len(left_all)))
