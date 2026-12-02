import re, sys, collections
p = sys.argv[1]
st = []
defs = collections.defaultdict(list)
rx = re.compile(r'^(?:static |inline |extern "C" |\[\[maybe_unused\]\] )+[\w:<>,\*& ]+?\b([A-Za-z_]\w*)\s*\([^;]*\)\s*(?:const\s*)?\{')
rxv = re.compile(r'^(?:static |inline |\[\[maybe_unused\]\] )+(?:thread_local |const |constexpr )*[\w:<>,\* ]+?\b([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*(?:\{[^}]*\}|=[^;]*)?;')
ns = []
for i, l in enumerate(open(p, encoding='utf-8', errors='replace'), 1):
    m = re.match(r'\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)', l)
    if m:
        k = m.group(1)
        if k in ('if', 'ifdef', 'ifndef'):
            st.append('%s%s' % (k, m.group(2).strip()))
        elif k in ('elif', 'else'):
            if st: st[-1] = st[-1] + '|else'
        else:
            if st: st.pop()
        continue
    mm = re.match(r'^namespace\s+([\w:]+)\s*\{', l)
    if mm: ns.append(mm.group(1)); continue
    if l.startswith('} // namespace') and ns: ns.pop(); continue
    m = rx.match(l)
    if m:
        defs[(m.group(1), tuple(st), tuple(ns), 'f')].append(i)
        continue
    m = rxv.match(l)
    if m and '(' not in l.split('=')[0]:
        defs[(m.group(1), tuple(st), tuple(ns), 'v')].append(i)
for k, v in sorted(defs.items(), key=lambda x: x[1][0]):
    if len(v) > 1:
        print(k[3], k[0], v, ' / '.join(k[1])[:80], '::'.join(k[2]))
