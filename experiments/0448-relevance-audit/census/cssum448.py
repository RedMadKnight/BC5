#!/usr/bin/env python3
# BC5 exp 0448 (tag cs448): sums the census lines of one run's journal (text on stdin) into a short block.
#   zstdcat -f <journal> | python3 -I cssum448.py <label>
# Lines read: "cs448 replays", "cs448 ts3", "cs448 size" (mkcs448.py). Every count is the run's total and, in
# brackets, its rate per 10 s over the lines seen.
import collections
import re
import sys

label = sys.argv[1] if len(sys.argv) > 1 else 'run'
cell = re.compile(r'\[([^\]]+)\]=(\d+)')
size = re.compile(r' (\d+x\d+) \((\d+)\)')
rep, ts, all_sz, col0, dep = (collections.Counter() for _ in range(5))
n_rep = n_ts = n_size = 0
dcb = early = dcbs_scanned = with_colour = 0
arms = collections.Counter()
draws = {}  # 'c<w>x<h>/d<w>x<h>' -> [draws, indirect, vertices]
for raw in sys.stdin.buffer:
    l = raw.decode('utf-8', 'replace')
    i = l.find('cs448 ')
    if i < 0:
        continue
    l = l[i:]
    m = re.search(r'slot-field fix (\w+)(?:, post-after-flight (\w+))?', l)
    if l.startswith('cs448 replays'):
        n_rep += 1
        if m:
            arms['slot-field fix %s, post-after-flight %s' % (m.group(1), m.group(2) or 'n/a')] += 1
        m2 = re.search(r'dcb replays (\d+), submit early returns (\d+)', l)
        if m2:
            dcb += int(m2.group(1))
            early += int(m2.group(2))
        for k, c in cell.findall(l):
            rep[k] += int(c)
    elif l.startswith('cs448 ts3'):
        n_ts += 1
        for k, c in cell.findall(l):
            ts[k] += int(c)
    elif l.startswith('cs448 draws'):
        for m3 in re.finditer(r' (c\d+x\d+/d\d+x\d+) draws=(\d+) indirect=(\d+) verts=(\d+);', l):
            d = draws.setdefault(m3.group(1), [0, 0, 0])
            for k3 in range(3):
                d[k3] += int(m3.group(2 + k3))
    elif l.startswith('cs448 size'):
        n_size += 1
        m2 = re.search(r'(\d+) dcbs \((\d+) set a colour target\)', l)
        if m2:
            dcbs_scanned += int(m2.group(1))
            with_colour += int(m2.group(2))
        parts = re.split(r'colour target sizes by the dcbs that set them:|; the largest colour target 0 per dcb:|; the largest depth per dcb:', l)
        if len(parts) == 4:
            for tgt, p in ((all_sz, parts[1]), (col0, parts[2]), (dep, parts[3])):
                for k, c in size.findall(p):
                    tgt[k] += int(c)


def draws_lines():
    tot = sum(d[0] for d in draws.values()) or 1
    out = []
    for k, d in sorted(draws.items(), key=lambda kv: -kv[1][0])[:12]:
        out.append('     %-28s draws %8d (%4.1f %%), of them indirect %8d; vertices or indices of the direct ones %d' % (k, d[0], 100.0 * d[0] / tot, d[1], d[2]))
    return out


def rate(c, n):
    return '%d (%.1f per 10 s)' % (c, c / n) if n else '%d' % c


def top(c, lim):
    return ', '.join('%s x%d' % kv for kv in c.most_common(lim)) or 'none'


print('== %s: %d census lines (%d s); arm: %s' % (label, n_rep, n_rep * 10, ', '.join('%s x%d' % kv for kv in arms.items()) or 'no line'))
print('   dcb replays %s; submit early returns %d' % (rate(dcb, n_rep), early))
not_cov = sum(c for k, c in rep.items() if 'marks-cover' not in k)
fly = sum(c for k, c in rep.items() if 'submit-in-flight' in k)
fly_not = sum(c for k, c in rep.items() if 'submit-in-flight' in k and 'marks-cover' not in k)
print('   replays whose marks do not cover their buffer: %s' % rate(not_cov, n_rep))
print('   replays posted while a submit of their chain was in flight: %s; of the uncovered ones, %d of %d were' % (rate(fly, n_rep), fly_not, not_cov))
for k, c in rep.most_common():
    print('     %-90s %s' % (k, rate(c, n_rep)))
print('   CPU writes of DATA_SEL 3 timestamps: %s' % rate(sum(ts.values()), n_ts))
for k, c in ts.most_common():
    print('     %-90s %s' % (k, rate(c, n_ts)))
print('   size: %d lines, %d dcbs scanned, %d set a colour target' % (n_size, dcbs_scanned, with_colour))
print('     colour targets by the dcbs that set them: %s' % top(all_sz, 8))
print('     the largest colour target 0 per dcb:      %s' % top(col0, 5))
print('     the largest depth per dcb:                %s' % top(dep, 5))
if draws:
    print('   draws by the colour target 0 / depth target bound at the draw (c0x0, d0x0: none set yet in the dcb; the 12 pairs with the most draws per 10 s line, summed):')
    for dl in draws_lines():
        print(dl)
