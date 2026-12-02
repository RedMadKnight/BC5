import sys, difflib
# usage: cfl.py <merged file> <n|all> [full]: per conflict, the shared side against the priv side (unified diff), or the sides in full
L = open(sys.argv[1], encoding='utf-8', errors='surrogateescape').read().split('\n')
want = sys.argv[2]
full = len(sys.argv) > 3
cs = []
i = 0
while i < len(L):
    if L[i].startswith('<<<<<<< shared'):
        a = i
        b = next(j for j in range(i, len(L)) if L[j].startswith('||||||| base'))
        c = next(j for j in range(b, len(L)) if L[j] == '=======')
        d = next(j for j in range(c, len(L)) if L[j].startswith('>>>>>>> priv'))
        cs.append((a, b, c, d))
        i = d
    i += 1
for k, (a, b, c, d) in enumerate(cs, 1):
    if want != 'all' and str(k) != want:
        continue
    S, B, P = L[a + 1:b], L[b + 1:c], L[c + 1:d]
    print('==== #%d line %d (shared %d, base %d, priv %d)' % (k, a + 1, len(S), len(B), len(P)))
    if full:
        for t, seg in (('S', S), ('B', B), ('P', P)):
            for l in seg:
                print('%s| %s' % (t, l))
    else:
        for l in difflib.unified_diff(S, P, 'shared', 'priv', n=0, lineterm=''):
            print(l[:220])
