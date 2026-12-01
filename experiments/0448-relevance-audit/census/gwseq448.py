#!/usr/bin/env python3
# BC5 exp 0448 (tag gw448): the cycles of each waited label, in time order. Step A of kit/GATE-OPENER.md.
# Usage: python3 -I gwseq448.py "<label>" [file with the "[wp448]" lines] < the "[gw448]" lines of one run
# Works on the lines of mkgw448.py alone (the v6 run: releases and waits as they are SUBMITTED) and uses, when they are
# there, the lines of mkgs448.py ("job ended": a release's job was signalled) and the write watch's stores (the second
# argument: a store that leaves a non-zero value at the label is an ARM, one that leaves 0 a release by the CPU).
# For each address some buffer waits on, the events are put in time order with one letter each:
#   R a registered, executed write to it is submitted      W a wait on it is submitted
#   E the job of a registered write to it ended             A a CPU store arms it      Z a CPU store leaves 0
# and cut into cycles at each R. Printed per address: how many cycles, the waits per cycle, the cycle's length, when
# the waits come against the releases, and the cycles' letter patterns by count; the patterns that are not the usual
# one are the ones to read, the first of each listed with its time and submit number.
# Counted per address: a cycle short of waits followed at once by a cycle with too many, which is a wait that came
# one cycle late. With E and A in the lines the patterns show whether the release had ended and the label had been
# armed again before that wait.
# Times: both censuses use the monotonic clock, in seconds. Only what the lines hold: the packet lines written
# directly (30000 in v6, 200000 with mkgs448.py) and the tails; the range is printed.
import re
import sys
from collections import Counter, defaultdict

label = sys.argv[1] if len(sys.argv) > 1 else '?'
rx_ev = re.compile(r'\[gw448\] ev t=([0-9.]+) submit #(\d+) seq (0x[0-9a-f]+) ring (-?\d+) cq (-?\d+) tid (\d+) (.)cb piece (\d+) of (\d+) dwords, dword (\d+): op (0x[0-9a-f]+) sel (\d+) '
                   r'addr (0x[0-9a-f]+) data (0x[0-9a-f]+); (executed|NOT EXECUTED), (wait|registered|not registered)')
rx_end = re.compile(r'\[gw448\] job ended: t=([0-9.]+) seq (0x[0-9a-f]+) ring (-?\d+) wrote (0x[0-9a-f]+) to (0x[0-9a-f]+)')
rx_store = re.compile(r'\[wp448\] store t=([0-9.]+) addr (0x[0-9a-f]+) now (0x[0-9a-f]+) tid (\d+)')
ev = defaultdict(list)  # address -> (t, order, letter, text)
waited, n, seen = set(), 0, set()
for raw in sys.stdin.buffer:
    line = raw.decode('utf-8', 'replace').rstrip('\r\n')
    k = line.find('[gw448]')
    if k < 0:
        continue
    line = line[k:]
    m = rx_ev.match(line)
    if m:
        key = (m.group(2), m.group(8), m.group(10), m.group(13), m.group(1))
        if key in seen:  # a tail can repeat nothing, but a line read twice must not count twice
            continue
        seen.add(key)
        n += 1
        a, t, how = int(m.group(13), 16), float(m.group(1)), m.group(16)
        what = '%scb ring %s submit #%s' % (m.group(7), m.group(4), m.group(2))
        if how == 'wait':
            waited.add(a)
            ev[a].append((t, n, 'W', what + ('' if m.group(15) == 'executed' else ' (served by the host)')))
        elif m.group(15) == 'executed' and how == 'registered':
            ev[a].append((t, n, 'R', what + ' wrote 0x%x' % int(m.group(14), 16)))
        continue
    m = rx_end.match(line)
    if m:
        n += 1
        ev[int(m.group(5), 16)].append((float(m.group(1)), n, 'E', 'seq %s ring %s' % (m.group(2), m.group(3))))
stores = 0
if len(sys.argv) > 2:
    for raw in open(sys.argv[2], 'rb'):
        m = rx_store.search(raw.decode('utf-8', 'replace'))
        if m:
            stores += 1
            n += 1
            a, v = int(m.group(2), 16) & ~7, int(m.group(3), 16)
            ev[a].append((float(m.group(1)), n, 'A' if v != 0 else 'Z', 'tid %s leaves 0x%x' % (m.group(4), v)))
ts = [e[0] for a in waited for e in ev[a]]
print('== gwseq448 %s: %d waited addresses, %d events on them from t=%.3f to t=%.3f (%.1f s); CPU stores read: %d%s' % (
    label, len(waited), len(ts), min(ts) if ts else 0, max(ts) if ts else 0, (max(ts) - min(ts)) if ts else 0, stores, '' if len(sys.argv) > 2 else ' (no file given: no arms)'))
have_e = any(e[2] == 'E' for a in waited for e in ev[a])
have_a = any(e[2] in 'AZ' for a in waited for e in ev[a])
print('   letters in the lines: R W%s%s' % (' E' if have_e else ' (no E: not the build of mkgs448.py)', ' A Z' if have_a else ' (no A: no store lines)'))


def med(x):
    x = sorted(x)
    return x[len(x) // 2] if x else 0.0


late_all = 0
for a in sorted(waited):
    es = sorted(ev[a])
    letters = ''.join(e[2] for e in es)
    nr, nw = letters.count('R'), letters.count('W')
    cycles, cur = [], []
    for e in es:
        if e[2] == 'R' and cur:
            cycles.append(cur)
            cur = []
        cur.append(e)
    if cur:
        cycles.append(cur)
    full = [c for c in cycles if c[0][2] == 'R']
    per = [b[0][0] - c[0][0] for c, b in zip(full, full[1:])]
    wpc = Counter(sum(1 for e in c if e[2] == 'W') for c in full[:-1])
    after_r = [(e[0] - c[0][0]) * 1e3 for c in full for e in c if e[2] == 'W']
    before_next = [(b[0][0] - e[0]) * 1e3 for c, b in zip(full, full[1:]) for e in c if e[2] == 'W']
    print('-- 0x%x: releases submitted %d, waits %d, cycles %d; a cycle lasts median %.1f ms (shortest %.1f, longest %.1f)' % (a, nr, nw, len(full), med(per) * 1e3, (min(per) if per else 0) * 1e3,
                                                                                                                       (max(per) if per else 0) * 1e3))
    print('   waits per cycle: %s' % ', '.join('%d x%d' % kv for kv in sorted(wpc.items())))
    if after_r:
        print('   a wait is submitted median %.1f ms after the release before it (least %.1f, most %.1f); the next release comes median %.1f ms after the wait (least %.1f, most %.1f)' % (
            med(after_r), min(after_r), max(after_r), med(before_next), min(before_next) if before_next else 0, max(before_next) if before_next else 0))
    pat = Counter(''.join(e[2] for e in c) for c in full[:-1])
    usual = pat.most_common(1)[0][0] if pat else ''
    print('   patterns: %s' % ', '.join('%s x%d' % kv for kv in pat.most_common(8)))
    shown = set()
    for c in full[:-1]:
        p = ''.join(e[2] for e in c)
        if p == usual or p in shown or len(shown) >= 6:
            continue
        shown.add(p)
        print('     first %s: t=%.6f %s; then %s' % (p, c[0][0], c[0][3], '; '.join('%s +%.1f ms %s' % (e[2], (e[0] - c[0][0]) * 1e3, e[3]) for e in c[1:8])))
    if cycles and cycles[0][0][2] != 'R':
        print('   before the first release in the lines: %s' % ''.join(e[2] for e in cycles[0])[:60])
    # a late wait: a cycle with fewer waits than usual, followed at once by one with more (the missing wait came after the next release)
    cnt = [sum(1 for e in c if e[2] == 'W') for c in full[:-1]]
    u = wpc.most_common(1)[0][0] if wpc else 0
    late = [k for k in range(len(cnt) - 1) if cnt[k] < u and cnt[k + 1] > u]
    late_all += len(late)
    print('   cycles short of waits followed by a cycle with too many (a wait that came a cycle late): %d' % len(late))
    for k in late[:5]:
        c, b = full[k], full[k + 1]
        print('     short: t=%.6f %s, %s; then: t=%.6f %s' % (c[0][0], c[0][3], ''.join(e[2] for e in c), b[0][0], ''.join(e[2] for e in b)))
print('== in all: %d waits that came a cycle late (on v6 lines: by the counts alone; with E and A lines the patterns above show where the release ended and the arm fell)' % late_all)
