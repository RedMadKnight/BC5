#!/usr/bin/env python3
# BC5 exp 0439 (tag tl108): the frame timeline from BC5_0439_TL's file (see mktl108.py), offline.
#   tl439.py <tl.txt> [from_s=40] [to_s=170]
# Per presented frame (kind 6, the flip event to the title), going back: the present's start (5), the Ready flip (3,
# the GPU's EOP marker), BC5's hand-over to VideoOut (4), the title's flip call (10), the dcb's fence (2) and its kernel
# submit's return (1) that precede it; then the next dcb submit after the event (f). Prints the gaps' 10-s histograms
# (median, p10/p90, count by vblank multiple) and 60 consecutive frames raw; the vblank events' spacing; the flip rate.
import sys
from bisect import bisect_left, bisect_right

f = sys.argv[1]
t_from = float(sys.argv[2]) if len(sys.argv) > 2 else 40.0
t_to = float(sys.argv[3]) if len(sys.argv) > 3 else 170.0
ev = {}
t0 = None
for line in open(f):
    p = line.split()
    if len(p) != 3:
        continue
    t, k, a = int(p[0]), int(p[1]), int(p[2])
    if t0 is None:
        t0 = t
    ev.setdefault(k, []).append(((t - t0) / 1e6, a))  # ms from the first event
if 11 in ev:
    print('flip rate the title set (flip_rate): %d (flips due every %d vblank(s))' % (ev[11][0][1], ev[11][0][1] + 1))
T = {k: [x[0] for x in v] for k, v in ev.items()}


def before(k, t):
    L = T.get(k, [])
    i = bisect_right(L, t) - 1
    return L[i] if i >= 0 else None


def after(k, t):
    L = T.get(k, [])
    i = bisect_left(L, t)
    return L[i] if i < len(L) else None


rows = []
for t6 in T.get(6, []):
    if not (t_from * 1e3 <= t6 <= t_to * 1e3):
        continue
    t5 = before(5, t6)
    t3 = before(3, t5) if t5 is not None else None
    t4 = before(4, t3) if t3 is not None else None
    t10 = before(10, t4) if t4 is not None else None
    t2 = before(2, t3) if t3 is not None else None
    t1 = before(1, t2) if t2 is not None else None
    tf = after(1, t6)
    if None in (t5, t3, t2, t1):
        continue
    rows.append(dict(sub=t1, fence=t2, eop=t3, hand=t4, call=t10, pstart=t5, event=t6, next=tf))

GAPS = [('dcb submit -> fence', 'sub', 'fence'), ('fence -> EOP marker (Ready)', 'fence', 'eop'),
        ('EOP Ready -> present start', 'eop', 'pstart'), ('present start -> event', 'pstart', 'event'),
        ('event -> next dcb submit', 'event', 'next'), ('event -> event', None, None)]


def stats(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return 'none'
    q = lambda p: xs[min(len(xs) - 1, int(len(xs) * p))]
    v = {}
    for x in xs:
        v[min(int(round(x / 16.667)), 6)] = v.get(min(int(round(x / 16.667)), 6), 0) + 1
    return 'n %d median %.2f p10 %.2f p90 %.2f ms; by vblanks %s' % (len(xs), q(.5), q(.1), q(.9), ' '.join('%d:%d' % kv for kv in sorted(v.items())))


for b in range(int(t_from), int(t_to), 10):
    R = [r for r in rows if b * 1e3 <= r['event'] < (b + 10) * 1e3]
    print('== %d-%d s: %d frames' % (b, b + 10, len(R)))
    for name, a, c in GAPS:
        if a is None:
            xs = [R[i]['event'] - R[i - 1]['event'] for i in range(1, len(R))]
        else:
            xs = [(r[c] - r[a]) if r[c] is not None and r[a] is not None else None for r in R]
        print('   %-30s %s' % (name, stats(xs)))
vb = [x for x in T.get(8, []) if t_from * 1e3 <= x <= t_to * 1e3]
print('BC5 vblank (8) spacing: %s' % stats([vb[i] - vb[i - 1] for i in range(1, len(vb))]))
print('not due (9) in the window: %d' % sum(1 for x in T.get(9, []) if t_from * 1e3 <= x <= t_to * 1e3))
print('raw, 60 frames from the window start (ms from the first event): sub fence eop hand call pstart event next')
for r in rows[:60]:
    print('  ' + ' '.join('%.2f' % r[k] if r[k] is not None else '-' for k in ('sub', 'fence', 'eop', 'hand', 'call', 'pstart', 'event', 'next')))

# ---- priv109 (tag p109): the acbs (12 submit, 13 fence; arg queue << 40 | ring << 32 | seq), the doorbell (14; queue << 32 |
# write pointer) and the flip rate's changes (15)
if 15 in ev:
    print('flip rate changes (15): %s' % ' '.join('%.1fs:%d' % (t / 1e3, a) for t, a in ev[15][:20]))
if 12 in ev:
    sub = {}
    for t, a in ev[12]:
        sub.setdefault(a, t)
    per_q = {}
    for t, a in ev.get(13, []):
        q = a >> 40
        if a in sub and t_from * 1e3 <= t <= t_to * 1e3:
            per_q.setdefault(q, {'run': [], 'vs_dcbsub': [], 'vs_dcbfence': [], 'hand': []})
            d = per_q[q]
            d['run'].append(t - sub[a])
            ds = before(1, sub[a] + 50.0)  # the dcb submitted around this acb (within 50 ms after it)
            nxt_dcb = after(1, sub[a])
            if nxt_dcb is not None:
                d['vs_dcbsub'].append(t - nxt_dcb)
                fz = after(2, nxt_dcb)
                if fz is not None:
                    d['vs_dcbfence'].append(t - fz)
    db = {}
    for t, a in ev.get(14, []):
        db.setdefault(a >> 32, []).append(t)
    for t, a in ev[12]:
        q = a >> 40
        L = db.get(q, [])
        i = bisect_right(L, t) - 1
        if i >= 0 and t_from * 1e3 <= t <= t_to * 1e3 and q in per_q:
            per_q[q]['hand'].append(t - L[i])
    print('acbs by guest queue, %d-%d s (ms):' % (t_from, t_to))
    for q in sorted(per_q):
        d = per_q[q]
        print('  queue %d: doorbell -> kernel submit %s' % (q, stats(d['hand'])))
        print('           submit -> fence (its run)    %s' % stats(d['run']))
        print('           fence - the next dcb submit  %s' % stats(d['vs_dcbsub']))
        print('           fence - that dcb\'s fence     %s' % stats(d['vs_dcbfence']))

# ---- priv110 (tag eo110): the title's EOP events (16 fired: id | game-main 1<<62 | writes data 1<<61), 17 the release's data
# landed (the GPU reached the packet), 19 already in memory at the fire, 18 not seen within 500 ms
if 16 in ev:
    fire = {}
    for t, a in ev[16]:
        fire[a & ((1 << 61) - 1)] = (t, (a >> 62) & 1, (a >> 61) & 1)
    res = {}
    for k in (17, 18, 19):
        for t, a in ev.get(k, []):
            res[a] = (k, t)
    for g, name in ((1, 'fired on game-main (inline replay)'), (0, 'fired on bc5-cq / other (posted replay)')):
        ids = [i for i, (t, gg, d) in fire.items() if gg == g and t_from * 1e3 <= t <= t_to * 1e3]
        nodata = sum(1 for i in ids if fire[i][2] == 0)
        landed = [res[i][1] - fire[i][0] for i in ids if i in res and res[i][0] == 17]
        before = sum(1 for i in ids if i in res and res[i][0] == 19)
        late = sum(1 for i in ids if i in res and res[i][0] == 18)
        print('EOP events %s: %d (no data to time %d); the GPU reached the packet AFTER the event (fired early): %s; already in memory at the event (fired at or after the GPU): %d; not seen in 500 ms: %d'
              % (name, len(ids), nodata, stats(landed), before, late))
