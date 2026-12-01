#!/usr/bin/env python3
# BC5 exp 0448 (tag wt448): sums the "[wt448]" lines of one run (the build of mkwt448.py, BC5_0448_WAITS=1).
# Usage: python3 -I wtsum448.py "<label>" < play log
# Per kind of line (a wait of the submit path, a deferred queue's hold): how it ended, and where its writer came
# from: during the wait (the waiter's own thread or another), after it (the waiter itself or another thread, with
# the delays), or never in this log.
import re
import sys
from collections import Counter, defaultdict

label = sys.argv[1] if len(sys.argv) > 1 else '?'
n = 0
ended = Counter()
cls = Counter()
durs = defaultdict(list)
open_ = {}  # label -> (kind, ending) of the wait still without a writer
after = defaultdict(list)
rx_wait = re.compile(r'\[wt448\] wait: label (0x[0-9a-f]+) thread (\d+) \((.*?)\) ([0-9.]+) ms, (satisfied|GIVEN UP|CYCLE); (.*)$')
rx_q = re.compile(r'\[wt448\] queue held: label (0x[0-9a-f]+) thread (\d+), .*?; (.*)$')
rx_after = re.compile(r'\[wt448\] writer after: label (0x[0-9a-f]+) (.*?) by thread (\d+) \((.*?)\), ([0-9.]+) ms after the (wait|hold) began')


def writer_class(w):
    if w.startswith('writer '):
        return 'writer during it, by ' + ('the waiter itself' if 'the waiter itself' in w else 'another thread') + (' (cpu)' if w.startswith('writer cpu') else '')
    return 'no writer during it'


for raw in sys.stdin.buffer:
    line = raw.decode('utf-8', 'replace').rstrip('\r\n')
    k = line.find('[wt448]')
    if k < 0:
        continue
    line = line[k:]
    n += 1
    m = rx_wait.match(line)
    if m:
        kind = 'wait, ' + m.group(3)
        ended[(kind, m.group(5))] += 1
        c = writer_class(m.group(6))
        cls[(kind, m.group(5), c)] += 1
        durs[(kind, m.group(5))].append(float(m.group(4)))
        if c == 'no writer during it' and m.group(5) != 'satisfied':
            open_[m.group(1)] = (kind, m.group(5))
        continue
    m = rx_q.match(line)
    if m:
        kind = 'queue held 100 ms'
        c = writer_class(m.group(3))
        ended[(kind, '-')] += 1
        cls[(kind, '-', c)] += 1
        if c == 'no writer during it':
            open_[m.group(1)] = (kind, '-')
        continue
    m = rx_after.match(line)
    if m:
        o = open_.pop(m.group(1), ('?', '?'))
        after[(o[0], o[1], m.group(4), m.group(2))].append(float(m.group(5)))

print('== wt448 %s: %d census lines' % (label, n))
if n == 0:
    print('   no line: no wait of 1 ms or more and no queue held 100 ms (or the word was not set)')
    sys.exit(0)
for (kind, e), c in sorted(ended.items()):
    d = sorted(durs.get((kind, e), [0.0]))
    print('   %s, %s: %d (median %.1f ms, longest %.1f ms)' % (kind, e, c, d[len(d) // 2], d[-1]))
    for (k2, e2, w), c2 in sorted(cls.items()):
        if (k2, e2) == (kind, e):
            print('       %-52s %d' % (w, c2))
print('   writers that came after a wait or hold that saw none:')
for (kind, e, who, how), d in sorted(after.items()):
    d.sort()
    print('       %s, %s: %d by %s (%s); delay since the wait began: median %.1f ms, longest %.1f ms' % (kind, e, len(d), who, how, d[len(d) // 2], d[-1]))
never = Counter(open_.values())
for (kind, e), c in sorted(never.items()):
    print('       %s, %s: %d label(s) with NO writer to the end of the log' % (kind, e, c))
if not after and not never:
    print('       none')
