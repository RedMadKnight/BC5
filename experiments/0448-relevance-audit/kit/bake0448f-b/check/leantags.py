import re, sys, collections
# leantags.py <lean-preprocessed new> <lean-preprocessed shared> <out>: exp 0439 tags (and their counts) that the NEW lean
# build compiles and the shared lean build does not, with the first line of each
new, old, out = sys.argv[1:4]
rx = re.compile(r'tag ([a-z]+[0-9]+[a-z0-9]*)')
def tags(p):
    c = collections.Counter(); first = {}
    for i, l in enumerate(open(p, encoding='utf-8', errors='replace'), 1):
        for t in rx.findall(l):
            c[t] += 1
            first.setdefault(t, i)
    return c, first
cn, fn = tags(new)
co, _ = tags(old)
rows = sorted((t for t in cn if cn[t] > co.get(t, 0)), key=lambda t: fn[t])
with open(out, 'w', encoding='utf-8') as f:
    for t in rows:
        f.write('%-10s %3d (shared %d) first line %d\n' % (t, cn[t], co.get(t, 0), fn[t]))
print(len(rows), 'tags more in the new lean:', ' '.join(rows))
