#!/usr/bin/env python3
# BC5 exp 0448 (tag hl448): the sum of mkhl448.py's lines for one run.
# Usage: python3 -I hlsum448.py "<label>" < the "[hl448]" lines of one run
# Prints: the last "sum" line's counts per site (host label writes, and how many came while a write of the same
# label was pending), the "ahead" lines by site, by the pending write's ring and by label (the ten most frequent),
# and a last line "row: ...". Addresses, values and counts only.
import collections
import re
import sys

rx_sum = re.compile(r'\[hl448\] sum: t=([0-9.]+) host label writes \(all/ahead\) wd (\d+)/(\d+) eop (\d+)/(\d+) rel (\d+)/(\d+) flip (\d+)/(\d+) flip-piece (\d+)/(\d+)')
rx_ahead = re.compile(r'\[hl448\] ahead: t=([0-9.]+) site (\d) \(([^)]*)\) label (0x[0-9a-f]+) host value (0x[0-9a-f]+); pending writes (\d+), the last on ring (-?\d+) seq (\d+)( \(early entry\))? value (0x[0-9a-f]+); tid (\d+)')
label = sys.argv[1] if len(sys.argv) > 1 else '?'
last, n, ahead = None, 0, []
for raw in sys.stdin.buffer:
    line = raw.decode('utf-8', 'replace')
    k = line.find('[hl448]')
    if k < 0:
        continue
    n += 1
    m = rx_sum.match(line[k:])
    if m:
        last = m
        continue
    m = rx_ahead.match(line[k:])
    if m:
        ahead.append(m)
print('== hl448 %s: %d lines' % (label, n))
names = ('soft-cp WRITE_DATA', 'soft-cp EVENT_WRITE_EOP', 'soft-cp RELEASE_MEM', 'flip label at a wait', 'flip label in a piece')
tot = tot_a = 0
if last is None:
    print('   no sum line: BC5_0448_HOSTLABELS was not 1, the build is not mkhl448.py\'s, or the host wrote no label')
else:
    v = [int(x) for x in last.groups()[1:]]
    for i, nm in enumerate(names):
        print('   %-26s host writes %8d, of them with a write of the same label pending %8d' % (nm, v[2 * i], v[2 * i + 1]))
        tot += v[2 * i]
        tot_a += v[2 * i + 1]
print('-- "ahead" lines written: %d (the first 200, then every 256th)' % len(ahead))
if ahead:
    by_site = collections.Counter(m.group(3) for m in ahead)
    by_ring = collections.Counter(('ring %s%s' % (m.group(7), ', early entry' if m.group(9) else '')) for m in ahead)
    by_label = collections.Counter(m.group(4) for m in ahead)
    same = sum(1 for m in ahead if m.group(5) == m.group(10))
    print('   by site: ' + '; '.join('%s %d' % kv for kv in by_site.most_common()))
    print('   by the last pending write: ' + '; '.join('%s %d' % kv for kv in by_ring.most_common()))
    print('   the host value equals the pending write\'s value in %d of %d lines' % (same, len(ahead)))
    print('   labels: %d distinct; the most frequent: %s' % (len(by_label), ' '.join('%s:%d' % kv for kv in by_label.most_common(10))))
    t = [float(m.group(1)) for m in ahead]
    print('   from t=%.3f to t=%.3f' % (min(t), max(t)))
print('row: label=%s | lines=%d | host_writes=%d | ahead=%d | ahead_lines=%d' % (label, n, tot, tot_a, len(ahead)))
