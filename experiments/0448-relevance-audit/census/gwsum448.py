#!/usr/bin/env python3
# BC5 exp 0448 (tag gw448): reads the "[gw448]" lines of one run (the build of mkgw448.py, BC5_0448_WRITERS=1).
# Usage: python3 -I gwsum448.py "<label>" < census file
# 1. From the last "sum" table (the run's totals): every address a buffer waits on, with the packets that write it:
#    opcode, sel, dcb or acb, ring, executed or not, registered or not, how often. An address with a wait and no
#    write at all is marked: its release does not come from a packet this census reads.
# 2. From the "ev" lines (the first 30000 and the tails): for each wait on an address, where the write that precedes
#    it stands (the last write to that address since the wait before it): same buffer or how many submits earlier,
#    which ring, registered or not; or "none before it", with the next write after it.
# 3. The writes that are not registered or not executed, on any watched page, by opcode.
# 4. (the build of mkgs448.py) the gate: holds, their lengths and how they ended, and every "latch" line: a
#    registered release that ended during a hold whose wait the gate still found unready. The latch lines are of two
#    kinds, told apart by what the label reads at that look: it reads what the release wrote (the wait is satisfied
#    by its value and the gate holds it for another reason: acb_wait_unready also holds a satisfied wait while a
#    writer of its label is taken or in an open chain and not yet registered, exp 0438's two tests), or it reads
#    something else (the label was written again after the release: the case the candidate rule was made for).
#    The five longest holds are listed with their label and how they ended.
# Ring -1 on a buffer is the GFX ring: bc5::direct::kGfxRing = -1 (backend/include/bc5/direct.hpp:23), which the
# unit's job_ring gives every buffer that is not an acb. Read in the source, 2026-11-30.
# One release of a gate serves every wait until the next release (a gate can have several waiters): a wait is paired
# with the last release before it, which is not used up.
import re
import sys
from collections import Counter, defaultdict

label = sys.argv[1] if len(sys.argv) > 1 else '?'
OPS = {0x37: 'WRITE_DATA', 0x49: 'RELEASE_MEM', 0x47: 'EVENT_WRITE_EOP', 0x1e: 'ATOMIC_MEM', 0x46: 'EVENT_WRITE', 0x48: 'EVENT_WRITE_EOS', 0x40: 'COPY_DATA',
       0x50: 'DMA_DATA', 0x3c: 'WAIT_REG_MEM', 0x93: 'WAIT_REG_MEM64'}
rx_sum = re.compile(r'\[gw448\] sum addr (0x[0-9a-f]+) op (0x[0-9a-f]+) sel (\d+) (.)cb ring (-?\d+); (executed|NOT EXECUTED), (wait|registered|not registered): x(\d+) first t=([0-9.]+) last t=([0-9.]+)')
rx_ev = re.compile(r'\[gw448\] ev t=([0-9.]+) submit #(\d+) seq (0x[0-9a-f]+) ring (-?\d+) cq (-?\d+) tid (\d+) (.)cb piece (\d+) of (\d+) dwords, dword (\d+): op (0x[0-9a-f]+) sel (\d+) '
                   r'addr (0x[0-9a-f]+) data (0x[0-9a-f]+); (executed|NOT EXECUTED), (wait|registered|not registered)')
rx_table = re.compile(r'\[gw448\] table \((.*)\): t=([0-9.]+), (\d+) kinds, (\d+) packets beyond the \d+ kinds, (\d+) packets in all, (\d+) pages')
n, pages, tables, table, evs, tails, head = 0, 0, 0, [], [], 0, None
rx_hend = re.compile(r'\[gw448\] hold ends: t=([0-9.]+) acb (\d+) dwords wait at (\d+) ring (-?\d+) on (0x[0-9a-f]+) after ([0-9.]+) ms; it reads (0x[0-9a-f]+): (.*)$')
hbegin, hends, jended, latches, gate_line, held_lines = 0, [], 0, [], '', []
for raw in sys.stdin.buffer:
    line = raw.decode('utf-8', 'replace').rstrip('\r\n')
    k = line.find('[gw448]')
    if k < 0:
        continue
    line = line[k:]
    n += 1
    if line.startswith('[gw448] page:'):
        pages += 1
        continue
    if line.startswith('[gw448] tail'):
        tails += 1
        continue
    if line.startswith('[gw448] hold begins:'):
        hbegin += 1
        continue
    if line.startswith('[gw448] job ended:'):
        jended += 1
        continue
    if line.startswith('[gw448] latch:'):
        latches.append(line)
        continue
    if line.startswith('[gw448] gate:'):
        gate_line = line[len('[gw448] gate: '):]
        continue
    if line.startswith('[gw448] held'):
        held_lines.append(line)
        continue
    m = rx_hend.match(line)
    if m:
        hends.append((int(m.group(5), 16), float(m.group(6)), m.group(8), float(m.group(1)), int(m.group(2)), int(m.group(3))))
        continue
    m = rx_table.match(line)
    if m:
        tables += 1
        table, head = [], m
        continue
    m = rx_sum.match(line)
    if m:
        table.append((int(m.group(1), 16), int(m.group(2), 16), int(m.group(3)), m.group(4), int(m.group(5)), m.group(6), m.group(7), int(m.group(8))))
        continue
    m = rx_ev.match(line)
    if m:
        evs.append(dict(t=float(m.group(1)), submit=int(m.group(2)), seq=m.group(3), ring=int(m.group(4)), tid=int(m.group(6)), kind=m.group(7), piece=int(m.group(8)), n=int(m.group(9)),
                        q=int(m.group(10)), op=int(m.group(11), 16), sel=int(m.group(12)), addr=int(m.group(13), 16), data=int(m.group(14), 16), ran=m.group(15) == 'executed', how=m.group(16)))
print('== gw448 %s: %d lines; pages %d; packet lines %d; tables %d; tails %d; holds %d; latch cases %d (%d passed by the rule)' % (
    label, n, pages, len(evs), tables, tails, hbegin, len(set(l.split(': the job')[0] for l in latches)), sum(1 for l in latches if 'PASSED BY THE RULE' in l)))
print('   ring -1 is the GFX ring (kGfxRing = -1, read in the source); %s' % (gate_line or 'no gate line: not the build of mkgs448.py, or no gate was asked'))
if head is not None:
    print('   the last table (%s): %s kinds, %s packets in all, %s beyond the kinds kept' % (head.group(1), head.group(3), head.group(5), head.group(4)))
if not table and not evs:
    print('   nothing to read: no page was listed, or BC5_0448_WRITERS was not 1')
    sys.exit(0)


def name(op):
    return OPS.get(op, 'op 0x%02x' % op)


by_addr = defaultdict(list)
for row in table:
    by_addr[row[0]].append(row)
waited = sorted(a for a, rows in by_addr.items() if any(r[6] == 'wait' for r in rows))
print('-- 1. the addresses a buffer waits on (%d), each with the packets that write it (the last table):' % len(waited))
for a in waited:
    rows = by_addr[a]
    w = sum(r[7] for r in rows if r[6] == 'wait')
    wr = [r for r in rows if r[6] != 'wait']
    print('   0x%x: waits x%d (%s)%s' % (a, w, ', '.join(sorted(set('%scb ring %d%s' % (r[3], r[4], '' if r[5] == 'executed' else ' NOT EXECUTED') for r in rows if r[6] == 'wait'))),
                                       '' if wr else '   NO WRITE BY ANY PACKET THIS CENSUS READS'))
    for r in sorted(wr, key=lambda r: -r[7]):
        print('       %-16s sel %d  %scb ring %d  %s, %s  x%d' % (name(r[1]), r[2], r[3], r[4], r[5], r[6], r[7]))
print('-- 2. for each wait, the last write to its address before it (the packet lines written directly, and the tails):')
last_write, pending, before, after = {}, {}, Counter(), Counter()
for e in evs:
    a = e['addr']
    if e['how'] != 'wait':
        if a in pending:
            w = pending.pop(a)
            after['%s by a %scb on ring %d, %s, %s; %d submits and %.1f ms after the wait was submitted (the waiter: a %scb on ring %d)' % (
                name(e['op']), e['kind'], e['ring'], 'executed' if e['ran'] else 'NOT EXECUTED', e['how'], e['submit'] - w['submit'], (e['t'] - w['t']) * 1e3 if e['submit'] != w['submit'] else 0.0,
                w['kind'], w['ring'])] += 1
        last_write[a] = e
        continue
    w = last_write.get(a)
    if w is None:
        before['0x%x waited by a %scb on ring %d: NO write to it before this wait in the lines' % (a & 0xfff, e['kind'], e['ring'])] += 1
        pending.setdefault(a, e)
        continue
    d = e['submit'] - w['submit']
    where = 'the same buffer, %s' % ('before the wait' if w['q'] < e['q'] and w['piece'] == e['piece'] else 'after the wait or in another piece') if d == 0 else (
        '1 submit earlier' if d == 1 else ('2 to 8 submits earlier' if d <= 8 else 'more than 8 submits earlier'))
    before['0x%x waited by a %scb on ring %d: %s by a %scb on ring %d, %s, %s; %s' % (a & 0xfff, e['kind'], e['ring'], name(w['op']), w['kind'], w['ring'], 'executed' if w['ran'] else 'NOT EXECUTED', w['how'],
                                                                                         where)] += 1
for k, c in sorted(before.items(), key=lambda x: (-x[1], x[0]))[:60]:
    print('   x%-7d %s' % (c, k))
print('   the first write after a wait that had none at all before it:')
for k, c in sorted(after.items(), key=lambda x: (-x[1], x[0]))[:30]:
    print('   x%-7d %s' % (c, k))
print('   waits still without a write at the end of the lines: %d (%s)' % (len(pending), ', '.join('0x%x' % a for a in sorted(pending))[:300]))
print('-- 3. writes to watched pages that are not registered or not executed (the last table), by packet:')
c = Counter()
for r in table:
    if r[6] == 'not registered' or (r[5] != 'executed' and r[6] != 'wait'):
        c['%-16s sel %d  %scb ring %d  %s, %s%s' % (name(r[1]), r[2], r[3], r[4], r[5], r[6], '   ON A WAITED ADDRESS' if r[0] in waited else '')] += r[7]
for k, v in sorted(c.items(), key=lambda x: -x[1])[:40]:
    print('   x%-7d %s' % (v, k))
if not c:
    print('   none')
print('-- 4. the gate (acb_ready): holds begun %d, ended %d; registered writes to watched labels whose job ended: %d' % (hbegin, len(hends), jended))
if hends:
    d = sorted(x[1] for x in hends)
    print('   hold lengths: median %.2f ms, 90 %% %.2f ms, longest %.2f ms; ended by: %s' % (d[len(d) // 2], d[len(d) * 9 // 10], d[-1], ', '.join('%s x%d' % kv for kv in Counter(x[2] for x in hends).most_common())))
    lab = Counter(x[0] for x in hends)
    print('   by label: %s' % ', '.join('0x%x x%d' % kv for kv in sorted(lab.items())[:40]))
rx_l = re.compile(r'wrote (0x[0-9a-f]+) to it ended .* it reads (0x[0-9a-f]+) now')
same = other = 0
for l in latches:
    m = rx_l.search(l)
    if m and m.group(1) == m.group(2):
        same += 1
    else:
        other += 1
    if m and m.group(1) != m.group(2):
        print('   WRITTEN AGAIN: ' + l[len('[gw448] latch: '):][:400])
for x in sorted(hends, key=lambda x: -x[1])[:5]:
    print('   a long hold: %.2f ms on 0x%x, acb %d dwords wait at %d, ended t=%.6f by: %s' % (x[1], x[0], x[4], x[5], x[3], x[2]))
print('   latch lines (a release ended during the hold and the gate still found the wait unready): %d; the label then read what the release wrote (held for a writer not yet registered): %d; it read something else (written again): %d' % (
    len(latches), same, other))
for l in latches[:40]:
    print('   ' + l[len('[gw448] latch: '):][:400])
for l in held_lines[:40]:
    print('   ' + l[len('[gw448] '):][:300])
