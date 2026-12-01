#!/usr/bin/env python3
# BC5 exp 0448 (tag de448): sums the "[de448]" lines of one run's play log (the build of mkde448.py, BC5_0448_DECL=1).
# Usage: python3 -I desum448.py "<label>" < play log      (text out; nothing is written elsewhere)
# What it prints:
#   1. the memory calls: how many of each, how many failed
#   2. direct memory by memory type: MiB allocated (the allocate calls), MiB mapped by (type, protection) from the map
#      calls joined to the allocations by physical offset; the typed map, the pool commit and the type-protect call
#      say their type themselves. Releases and unmaps are subtracted, so the figures are what is live at the log's end
#      (as far as the full lines reach: see the cap line if there is one)
#   3. the emulator's own summary at 120 s: per class (kind | protection | name) MiB mapped, holding data, imported by
#      the direct path, named by a hint, force or operand, named by the colour/depth hint; and the same summed by
#      (GPU read, GPU write, CPU bits)
#   3b. the guest pages the direct path knows the GPU writes (labels, colour/depth bases), joined to the direct maps by
#      address: pages per kind and per (type, protection) of the map that holds them; a page in no direct map is
#      counted apart (flexible or pooled memory, or mapped before the census could see it)
#   3c. (fourth form) the GPU-writable direct maps by what is known of them: a known GPU write (label or target
#      page), buffers a compute stage names and no known write (the open point of DECL-RESULTS.md section 6), buffers
#      only a graphics stage names, nothing
#   The emulator's summary is written every 100 s between a "begins" and an "ends" line; the last complete one is
#   used, and one that began and did not end is said.
#   4. the imported function names per module file, bound and not bound (names only)
#   5. the video-out lines and the process parameter block
import re
import sys
from collections import Counter, defaultdict

label = sys.argv[1] if len(sys.argv) > 1 else '?'
MiB = 1048576.0
calls = Counter()
failed = Counter()
allocs = {}  # physical start -> (len, type)
maps = {}  # virtual start -> (len, type or None, prot, name)
unknown_type = 0
cap = None
classes = []
summary_head = None
imports = defaultdict(lambda: [[], []])
video = []
proc = None
late_counts = None
refs = defaultdict(set)
caps = []
cur = None
begun = ended = 0
gpuw = defaultdict(set)
n_lines = 0
rx_call = re.compile(r'^\[de448\] t=([0-9.]+) (\S+) rc=(-?\d+) args:(.*)$')
rx_class = re.compile(r'^\[de448\] class (.*): ranges (\d+), mapped ([0-9.]+) MiB, holds data ([0-9.]+), imported ([0-9.]+), '
                      r'named by a hint, force or operand ([0-9.]+), named by the colour/depth hint ([0-9.]+)$')
rx_imp = re.compile(r'^\[de448\] import (\S+): (.*) \((.*)\) (bound|not bound)$')


def args_of(s):
    out = []
    for m in re.finditer(r' (?:"([^"]*)"|(0x[0-9a-f]+))', s):
        out.append(m.group(1) if m.group(2) is None else int(m.group(2), 16))
    return out


def type_at(phys, ln):
    for a, (l, t) in allocs.items():
        if a <= phys < a + l:
            return t
    return None


def unmap(va, ln):
    for a in [a for a, (l, _, _, _) in maps.items() if va <= a < va + ln]:
        del maps[a]


def prot_name(p):
    s = ''.join(c for bit, c in ((1, 'r'), (2, 'w'), (4, 'x')) if p & bit) or '-'
    g = ''.join(c for bit, c in ((0x10, 'R'), (0x20, 'W')) if p & bit)
    return 'cpu %s gpu %s' % (s, g or '-')


for raw in sys.stdin.buffer:
    line = raw.decode('utf-8', 'replace').rstrip('\r\n')
    k = line.find('[de448]')
    if k < 0:
        continue
    line = line[k:]
    n_lines += 1
    m = rx_call.match(line)
    if m:
        fn, rc, a = m.group(2), int(m.group(3)), args_of(m.group(4))
        calls[fn] += 1
        if rc not in (0, -1):
            failed[fn] += 1
            continue
        try:
            if fn == 'KernelAllocateDirectMemory':
                allocs[a[5]] = (a[2], a[4])
            elif fn == 'KernelAllocateMainDirectMemory':
                allocs[a[3]] = (a[0], a[2])
            elif fn in ('KernelReleaseDirectMemory', 'KernelCheckedReleaseDirectMemory'):
                for s0 in [s0 for s0, (l, _) in allocs.items() if a[0] <= s0 < a[0] + a[1]]:
                    del allocs[s0]
            elif fn == 'KernelMapDirectMemory':
                maps[a[0]] = (a[1], type_at(a[4], a[1]), a[2], '')
            elif fn == 'KernelMapDirectMemory2':
                maps[a[0]] = (a[1], a[2], a[3], '')
            elif fn == 'KernelMapNamedDirectMemory':
                maps[a[0]] = (a[1], type_at(a[4], a[1]), a[2], a[6] if len(a) > 6 else '')
            elif fn == 'KernelMemoryPoolCommit':
                maps[a[0]] = (a[1], a[2], a[3], '(pool)')
            elif fn == 'KernelMtypeprotect':
                if a[0] in maps:
                    maps[a[0]] = (maps[a[0]][0], a[2], a[3], maps[a[0]][3])
            elif fn == 'KernelMprotect':
                if a[0] in maps and maps[a[0]][0] == a[1]:
                    maps[a[0]] = (a[1], maps[a[0]][1], a[2], maps[a[0]][3])
            elif fn in ('KernelMunmap', 'KernelMemoryPoolDecommit'):
                unmap(a[0], a[1])
        except IndexError:
            failed[fn + ' (line not read)'] += 1
        continue
    m = rx_class.match(line)
    if m:
        (cur if cur is not None else classes).append((m.group(1), int(m.group(2))) + tuple(float(m.group(i)) for i in range(3, 8)))
        continue
    m = rx_imp.match(line)
    if m:
        imports[m.group(1)][0 if m.group(4) == 'bound' else 1].append(m.group(3) or m.group(2))
        continue
    if line.startswith('[de448] gpu-ref '):
        w = line.split()
        refs[w[2]].add(int(w[3], 16))
        continue
    if 'THE CAP' in line:
        caps.append(line)
        continue
    m = re.match(r'\[de448\] summary (\d+) (begins|ends)', line)
    if m:
        if m.group(2) == 'begins':
            begun = int(m.group(1))
            cur = []
        else:
            ended = int(m.group(1))
            if cur is not None:
                classes = cur
            cur = None
        continue
    if line.startswith('[de448] gpu-write '):
        w = line.split()
        gpuw[w[2]].add(int(w[3], 16))
        continue
    if ' summary at t=' in line:
        summary_head = line
        if cur is None and begun == 0:
            pass  # the third form: one summary, no begins / ends lines
    elif 'process parameter block' in line:
        proc = line
    elif 'VideoOut' in line:
        video.append(line)
    elif 'counts since 120 s' in line:
        late_counts = line
    elif 'the cap of' in line:
        cap = line

print('== de448 %s: %d census lines' % (label, n_lines))
if n_lines == 0:
    print('   NO CENSUS LINES (was BC5_0448_DECL=1 set, and is this the build of mkde448.py?)')
    sys.exit(0)
print('-- 1. memory calls with a full line (failed = a result other than 0):')
for fn, n in sorted(calls.items()):
    print('   %-38s %7d%s' % (fn, n, '  failed %d' % failed[fn] if failed[fn] else ''))
for fn, n in sorted(failed.items()):
    if fn.endswith('(line not read)'):
        print('   %s: %d' % (fn, n))
if late_counts:
    print('   last ' + late_counts[8:])
if cap:
    print('   ' + cap[8:])
for c in caps:
    print('   ' + c[8:])
print('-- 2. direct memory by memory type, live at the end of the full lines:')
by_t = Counter()
for a, (l, t) in allocs.items():
    by_t[t] += l
for t, l in sorted(by_t.items()):
    print('   allocated, type %-3s %10.1f MiB' % (t, l / MiB))
by_tp = Counter()
n_tp = Counter()
for va, (l, t, p, nm) in maps.items():
    by_tp[('?' if t is None else t, prot_name(p))] += l
    n_tp[('?' if t is None else t, prot_name(p))] += 1
for (t, p), l in sorted(by_tp.items(), key=lambda kv: -kv[1]):
    print('   mapped, type %-3s %-18s %10.1f MiB in %d maps' % (t, p, l / MiB, n_tp[(t, p)]))
by_n = Counter()
for va, (l, t, p, nm) in maps.items():
    by_n[(nm, '?' if t is None else t, prot_name(p))] += l
print('   the 25 largest by name:')
for (nm, t, p), l in sorted(by_n.items(), key=lambda kv: -kv[1])[:25]:
    print('     %10.1f MiB  type %-3s %-18s "%s"' % (l / MiB, t, p, nm))
print('-- 3. the emulator summary (the last complete one): ' + (summary_head[8:] if summary_head and classes else 'ABSENT'))
if begun or ended:
    print('   summaries begun %d, ended %d%s' % (begun, ended, '; THE LAST ONE BEGAN AND DID NOT END (its walk was cut by the run end, or it hangs)' if begun > ended else ''))
if classes:
    tot = [0.0] * 5
    bits = defaultdict(lambda: [0.0] * 5)
    print('   %9s %9s %9s %9s %9s %6s  class' % ('mapped', 'data', 'imported', 'named', 'col/dep', 'ranges'))
    for c in sorted(classes, key=lambda c: -c[2]):
        print('   %9.1f %9.1f %9.1f %9.1f %9.1f %6d  %s' % (c[2], c[3], c[4], c[5], c[6], c[1], c[0]))
        parts = [x.strip() for x in c[0].split('|')]
        key = parts[1] if len(parts) > 1 else '?'
        for i in range(5):
            tot[i] += c[2 + i]
            bits[key][i] += c[2 + i]
    print('   %9.1f %9.1f %9.1f %9.1f %9.1f         total' % tuple(tot))
    print('   by protection alone (MiB mapped, data, imported, named, colour/depth):')
    for key, v in sorted(bits.items(), key=lambda kv: -kv[1][0]):
        print('   %9.1f %9.1f %9.1f %9.1f %9.1f         %s' % (v[0], v[1], v[2], v[3], v[4], key))
    gw = [v for key, v in bits.items() if 'GPUw' in key or 'GPUrw' in key]
    if gw:
        m_ = sum(v[0] for v in gw)
        print('   declared GPU-writable: %.1f MiB mapped; of it named by the colour/depth hint %.1f, named at all %.1f, imported %.1f, holding data %.1f'
              % (m_, sum(v[4] for v in gw), sum(v[3] for v in gw), sum(v[2] for v in gw), sum(v[1] for v in gw)))
print('-- 3b. pages (64 KiB) the direct path knows the GPU writes, by the direct map live at the end that holds them:')
ivs = sorted((va, va + l, '?' if t is None else t, prot_name(p), nm) for va, (l, t, p, nm) in maps.items())
for kind in sorted(gpuw):
    hit = Counter()
    for pg in gpuw[kind]:
        key = 'in no direct map'
        for a, b, t, p, nm in ivs:
            if a <= pg < b:
                key = 'type %s %s "%s"' % (t, p, nm)
                break
        hit[key] += 1
    print('   %s: %d pages' % (kind, len(gpuw[kind])))
    for key, n in sorted(hit.items(), key=lambda kv: -kv[1])[:20]:
        print('     %7d  %s' % (n, key))
print('-- 3c. the GPU-writable direct maps (live at the end) by what is known of them:')
wr = sorted((va, va + l, nm, '?' if t is None else t) for va, (l, t, p, nm) in maps.items() if p & 0x20)
known = sorted(set().union(*gpuw.values())) if gpuw else []
import bisect
def pages_in(pages, a, b):
    return bisect.bisect_left(pages, b) - bisect.bisect_left(pages, a & ~0xffff)
comp, gfx = sorted(refs.get('compute', ())), sorted(refs.get('gfx', ()))
groups = Counter()
rows = []
for a, b, nm, t in wr:
    k, c, g = pages_in(known, a, b), pages_in(comp, a, b), pages_in(gfx, a, b)
    grp = 'a known GPU write' if k else ('compute-named, no known write' if c else ('graphics-named only' if g else 'nothing known'))
    groups[grp] += b - a
    if grp == 'compute-named, no known write':
        rows.append((b - a, c, g, nm, t))
print('   %d maps, %.1f MiB; gpu-ref pages seen: compute %d, graphics %d%s' % (len(wr), sum(b - a for a, b, _, _ in wr) / MiB, len(comp), len(gfx), '' if refs else ' (no gpu-ref line: was BC5_0448_REFS=1 set?)'))
for grp in ('a known GPU write', 'compute-named, no known write', 'graphics-named only', 'nothing known'):
    print('   %10.1f MiB  %s' % (groups[grp] / MiB, grp))
byname = Counter()
cpages = Counter()
for l, c, g, nm, t in rows:
    byname[(nm, t)] += l
    cpages[(nm, t)] += c
for (nm, t), l in byname.most_common(15):
    print('       compute-named, no known write: %10.1f MiB  type %s "%s" (%d compute-named pages)' % (l / MiB, t, nm, cpages[(nm, t)]))
print('-- 4. imported functions per module file (names only): bound / not bound')
for f in sorted(imports):
    b, nb = imports[f]
    print('   %s: %d bound, %d not bound' % (f, len(b), len(nb)))
    by_lib = defaultdict(list)
    for nm in b:
        by_lib['bound'].append(nm)
    for nm in nb:
        by_lib['NOT BOUND'].append(nm)
    for kind in ('NOT BOUND', 'bound'):
        if by_lib[kind]:
            print('     %s: %s' % (kind, ' '.join(sorted(set(by_lib[kind])))))
print('-- 5. video out and the process parameter block:')
seen = Counter(re.sub(r't=[0-9.]+ ', '', v[8:]) for v in video)
for v, n in seen.items():
    print('   %s%s' % (v, '  (x%d)' % n if n > 1 else ''))
print('   ' + (proc[8:] if proc else 'no process parameter block line'))
