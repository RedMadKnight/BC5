import sys
# resolve.py <merged file> <out> <spec>; spec: comma list n=S|P|SP|PS|C (C: custom from resolve_custom)
src, out, spec = sys.argv[1], sys.argv[2], sys.argv[3]
L = open(src, encoding='utf-8', errors='surrogateescape').read().split('\n')
choice = dict(x.split('=') for x in spec.split(','))
custom = {}
if len(sys.argv) > 4:
    ns = {}
    exec(open(sys.argv[4], encoding='utf-8').read(), ns)
    custom = ns['CUSTOM']
o = []
i = 0
k = 0
while i < len(L):
    if L[i].startswith('<<<<<<< shared'):
        a = i
        b = next(j for j in range(i, len(L)) if L[j].startswith('||||||| base'))
        c = next(j for j in range(b, len(L)) if L[j] == '=======')
        d = next(j for j in range(c, len(L)) if L[j].startswith('>>>>>>> priv'))
        k += 1
        S, B, P = L[a + 1:b], L[b + 1:c], L[c + 1:d]
        ch = choice.get(str(k))
        assert ch is not None, 'no choice for conflict %d' % k
        if ch == 'S': o += S
        elif ch == 'P': o += P
        elif ch == 'SP': o += S + P
        elif ch == 'PS': o += P + S
        elif ch == 'C': o += custom[k](S, B, P)
        else: raise SystemExit('bad choice %s' % ch)
        i = d + 1
        continue
    o.append(L[i])
    i += 1
assert k == len(choice), 'conflicts %d, choices %d' % (k, len(choice))
open(out, 'w', encoding='utf-8', errors='surrogateescape', newline='').write('\n'.join(o))
print('resolved', k)
