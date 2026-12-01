#!/usr/bin/env python3
# BC5 exp 0448 (tag aq448): what a stock normal run's own output says about the state its compute queues started
# from. A reader, no build: it reads lines the shared normal build already writes.
# Usage: python3 -I aq448.py "<label>" < the output of one normal run (stderr and journal, mixed or not)
# The question (kit/DEAD-CODE-BAKE.md, the last section, item 1): an acb part that dispatches gets its guest queue's
# TRACKED compute registers in front (exp 0424); a queue with nothing tracked yet gets nothing and runs on what the
# hardware queue holds, which no other process on the box replaces. How many parts ran so, when, on which queues?
# Lines read:
#   "[bc5] exp 0428 (tag w428c): t <s> s: jobs gfx .. comp0 .. comp3 ..; ... queue->ring: <q>-><ring>(<n>) .. moves <m>
#    not-idle-in-2s <l>; ...; aq424 ON|off, parts given state <a>, parts with no tracked queue <b>; ..."
#       the periodic summary (stderr; normal builds only)
#   "acb cs prefix (exp 0401): t <s> s queue <q> acb part <n> dwords dispatches at <k> before it sets a program; the
#    queue's program 0x.., <d> dwords in front (<c> such parts)"
#       the journal's line for the first 64 such parts and every 1024th after; <d> = 0 is a part whose queue had
#       nothing tracked. Missing when the run's journal is off.
# What the output holds and what it does not:
#   - the count of parts that ran with no tracked state and the time by which it stopped growing (to the summary's
#     period), the queue->ring map and how often it moved;
#   - per guest queue, from the journal lines: its first dispatching part, the first part that got state, and the
#     sizes of the state put in front (a growing size = registers the title wrote for the first time later on);
#   - NOT which registers: the stock build names none. A register that the title never writes is never in the
#     prefix, and this reader cannot see it. That list needs a census build (a plan, not made).
# The last line, "row:", is one run in one line, for a table over the runs of a series.
import re
import sys
from collections import OrderedDict

label = sys.argv[1] if len(sys.argv) > 1 else '?'
rx_w = re.compile(r'\(tag w428c\): t ([0-9.]+) s: jobs gfx (\d+) comp0 (\d+) comp1 (\d+) comp2 (\d+) comp3 (\d+); acbs kept on gfx:(.*?); queue->ring:(.*?); dcb waits'
                  r'.*aq424 (ON|off), parts given state (\d+), parts with no tracked queue (\d+)')
rx_q = re.compile(r'(-?\d+)->(-?\d+)\((\d+)\)')
rx_mv = re.compile(r'moves (\d+) not-idle-in-2s (\d+)')
rx_p = re.compile(r'acb cs prefix \(exp 0401\): t ([0-9.]+) s queue (-?\d+) acb part (\d+) dwords dispatches at (-?\d+) before it sets a program; '
                  r'the queue.s program (0x[0-9a-f]+), (\d+) dwords in front \((\d+) such parts\)')
ws, ps, n = [], [], 0
for raw in sys.stdin.buffer:
    line = raw.decode('utf-8', 'replace')
    n += 1
    m = rx_w.search(line)
    if m:
        mv = rx_mv.search(m.group(8))
        ws.append(dict(t=float(m.group(1)), jobs=[int(m.group(k)) for k in range(2, 7)], kept=m.group(7).strip(),
                       qr=OrderedDict((int(a), (int(b), int(c))) for a, b, c in rx_q.findall(m.group(8))),
                       moves=int(mv.group(1)) if mv else -1, late=int(mv.group(2)) if mv else -1,
                       on=m.group(9), given=int(m.group(10)), none=int(m.group(11))))
        continue
    m = rx_p.search(line)
    if m:
        ps.append(dict(t=float(m.group(1)), q=int(m.group(2)), n=int(m.group(3)), at=int(m.group(4)), pgm=m.group(5), d=int(m.group(6)), k=int(m.group(7))))
print('== aq448 %s: %d lines read; summary lines %d; journal lines of the acb prefix %d' % (label, n, len(ws), len(ps)))
row = OrderedDict(label=label, summaries=len(ws))
if not ws:
    print('   no summary line: a lean build, or the run wrote none (the summary is periodic; a run that ends before its first period has none)')
else:
    a, z = ws[0], ws[-1]
    print('-- 1. the summary, first line t=%.1f s and last t=%.1f s; the queue state switch (aq424): %s' % (a['t'], z['t'], z['on']))
    print('   jobs at the end: gfx %d, compute rings %s' % (z['jobs'][0], ' '.join(str(x) for x in z['jobs'][1:])))
    print('   acb parts that dispatch: given their queue\'s state %d; run with NO tracked state %d' % (z['given'], z['none']))
    grow = [(u['t'], v['t'], v['none'] - u['none']) for u, v in zip(ws, ws[1:]) if v['none'] > u['none']]
    print('   the no-state count: %d already at the first line; it grew in %d later periods%s' % (
        a['none'], len(grow), '' if not grow else ', the last one t=%.1f..%.1f s (+%d)' % grow[-1]))
    for g in grow[:8]:
        print('     t=%.1f..%.1f s: +%d' % g)
    maps = []
    for w in ws:
        s = ' '.join('%d->%d' % (q, r[0]) for q, r in w['qr'].items())
        if not maps or maps[-1][1] != s:
            maps.append((w['t'], s))
    print('   guest queue -> ring, as the summary gives it (busy queues only), %d different maps:' % len(maps))
    for t, s in maps[:12]:
        print('     from t=%.1f s: %s' % (t, s or '(none busy)'))
    print('   ring moves %d, of them not idle within 2 s %d; acbs kept on gfx: %s' % (z['moves'], z['late'], z['kept'][:200]))
    row.update(t_last=z['t'], aq424=z['on'], given=z['given'], none=z['none'], none_first=a['none'], none_grew_until=grow[-1][1] if grow else a['t'],
               maps=len(maps), moves=z['moves'], jobs_gfx=z['jobs'][0], jobs_comp='/'.join(str(x) for x in z['jobs'][1:]))
if not ps:
    print('-- 2. no journal line of the acb prefix: the journal was off in this run, or no part needed a prefix')
else:
    print('-- 2. the journal\'s acb prefix lines (the first 64 parts and every 1024th), per guest queue:')
    qs = OrderedDict()
    for p in ps:
        qs.setdefault(p['q'], []).append(p)
    bare = 0
    for q, l in sorted(qs.items()):
        first, sizes = l[0], OrderedDict()
        for p in l:
            sizes.setdefault(p['d'], p['t'])
        got = next((p for p in l if p['d'] > 0), None)
        nb = sum(1 for p in l if p['d'] == 0)
        bare += nb
        print('   queue %d: %d lines; first dispatching part t=%.3f s with %d dwords in front; first part with state: %s; lines with nothing in front: %d' % (
            q, len(l), first['t'], first['d'], 't=%.3f s' % got['t'] if got else 'NONE in the lines', nb))
        print('     sizes of the state in front, with the time each was first seen: %s' % ', '.join('%d dw @%.3f' % kv for kv in sizes.items()))
        print('     programs the queue held at those parts: %d different' % len(set(p['pgm'] for p in l)))
    row.update(queues=len(qs), journal_bare=bare, first_part_t=min(p['t'] for p in ps))
print('row: ' + ' | '.join('%s=%s' % kv for kv in row.items()))
