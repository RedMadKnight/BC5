#!/usr/bin/env python3
# BC5 exp 0448 (tag wp448): reads the "[wp448]" lines of one run (the build of mkwp448.py, BC5_0448_WATCH=1).
# Usage: python3 -I wpsum448.py "<label>" < census file
# For every wait the watch wrote out (a wait of the submit path that was not served or took 5 ms or more): the
# stores to watched pages from 50 ms before it began to its end, by thread, with the releases (a store that left 0
# at the address) listed one by one, and whether the storing thread is the waiter. And the totals: pages armed,
# stores recorded, stores by thread name.
import re
import sys
from collections import Counter

label = sys.argv[1] if len(sys.argv) > 1 else '?'
armed, not_armed, stores, waits, names, dumps = [], [], [], [], {}, []
rx_store = re.compile(r'\[wp448\] store t=([0-9.]+) addr (0x[0-9a-f]+) now (0x[0-9a-f]+) tid (\d+)')
rx_wait = re.compile(r'\[wp448\] wait: label (0x[0-9a-f]+) tid (\d+) began t=([0-9.]+) ended t=([0-9.]+) \(([0-9.]+) ms\), (.*)$')
rx_name = re.compile(r'\[wp448\] thread (\d+) is "(.*)"')
n = 0
for raw in sys.stdin.buffer:
    line = raw.decode('utf-8', 'replace').rstrip('\r\n')
    k = line.find('[wp448]')
    if k < 0:
        continue
    line = line[k:]
    n += 1
    m = rx_store.match(line)
    if m:
        stores.append((float(m.group(1)), int(m.group(2), 16), int(m.group(3), 16), int(m.group(4))))
        continue
    m = rx_wait.match(line)
    if m:
        waits.append((int(m.group(1), 16), int(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)), m.group(6)))
        continue
    m = rx_name.match(line)
    if m:
        names[int(m.group(1))] = m.group(2)
        continue
    if ' page 0x' in line:
        (armed if line.endswith(': armed') else not_armed).append(line)
    elif ' dump (' in line:
        dumps.append(line)


def who(tid):
    return '%d "%s"' % (tid, names.get(tid, '?'))


print('== wp448 %s: %d lines; pages armed %d%s; stores written out %d in %d dumps; waits written out %d' %
      (label, n, len(armed), ', NOT ARMED %d' % len(not_armed) if not_armed else '', len(stores), len(dumps), len(waits)))
if n == 0:
    print('   no line (was BC5_0448_WATCH=1 set?)')
    sys.exit(0)
for l in not_armed[:5]:
    print('   ' + l[8:])
if dumps:
    print('   last dump line: ' + dumps[-1][8:])
by = Counter(who(t[3]) for t in stores)
print('   stores by thread: ' + (', '.join('%s x%d' % kv for kv in by.most_common(12)) or 'none'))
rel = Counter((who(t[3]), hex(t[1] & 0xfff)) for t in stores if t[2] == 0)
print('   releases (a store that left 0) by thread and offset in the page: ' + (', '.join('%s +%s x%d' % (k[0], k[1], c) for k, c in rel.most_common(16)) or 'none'))
for lab, tid, t0, t1, ms, how in waits:
    print('-- wait on 0x%x by thread %s: %.1f ms, %s' % (lab, who(tid), ms, how))
    win = [s for s in stores if t0 - 0.05 <= s[0] <= t1 + 0.0005]
    on_label = [s for s in win if (s[1] & ~7) == (lab & ~7)]
    print('   stores to watched pages from 50 ms before it began to its end: %d; to the waited label itself: %d' % (len(win), len(on_label)))
    for s in on_label[-6:]:
        print('     the label: %+.3f ms from the wait\'s start, now 0x%x, by %s%s' % ((s[0] - t0) * 1e3, s[2], who(s[3]), ' (THE WAITER)' if s[3] == tid else ''))
    rels = [s for s in win if s[2] == 0]
    for s in rels[-24:]:
        print('     release: %+.3f ms, 0x%x, by %s%s' % ((s[0] - t0) * 1e3, s[1], who(s[3]), ' (THE WAITER)' if s[3] == tid else ''))
    wt = [s for s in win if s[3] == tid and s[0] >= t0]
    print('   stores by the waiting thread while it waited: %d (a thread held in the wait stores nothing; any here are host code of that thread)' % len(wt))
