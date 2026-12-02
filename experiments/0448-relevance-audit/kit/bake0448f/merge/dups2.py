import re, sys, collections
# every top-level struct/class/function/variable name defined more than once, whatever the #if context; each with its contexts
p = sys.argv[1]
st = []
defs = collections.defaultdict(list)
rxf = re.compile(r'^(?:static |inline |extern "C" |\[\[maybe_unused\]\] )+[\w:<>,\*& ]+?\b([A-Za-z_]\w*)\s*\([^;]*\)\s*(?:const\s*)?\{')
rxv = re.compile(r'^(?:static |inline |\[\[maybe_unused\]\] )+(?:thread_local |const |constexpr )*[\w:<>,\* ]+?\b([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*(?:\{[^}]*\}|=[^;]*)?[,;]')
rxs = re.compile(r'^(?:struct|class|union|enum(?: class)?)\s+([A-Za-z_]\w*)\s*(?::[^{]*)?\{')
ns = []
for i, l in enumerate(open(p, encoding='utf-8', errors='replace'), 1):
    raw = l
    if raw.startswith('} // namespace') and ns:
        ns.pop()
        continue
    l = l.split(' //')[0].rstrip()
    m = re.match(r'\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)', l)
    if m:
        k = m.group(1)
        if k in ('if', 'ifdef', 'ifndef'): st.append('%s %s' % (k, m.group(2).strip()))
        elif k in ('elif', 'else'):
            if st: st[-1] = st[-1] + ' |else'
        else:
            if st: st.pop()
        continue
    mm = re.match(r'^namespace\s+([\w:]+)\s*\{', l)
    if mm: ns.append(mm.group(1)); continue
    if l.startswith('} // namespace') and ns: ns.pop(); continue
    for kind, rx in (('s', rxs), ('f', rxf), ('v', rxv)):
        m = rx.match(l)
        if m:
            if kind == 'v' and '(' in l.split('=')[0]: break
            defs[(m.group(1), '::'.join(ns), kind)].append((i, ' / '.join(st)))
            break
for (name, n, kind), v in sorted(defs.items(), key=lambda x: x[1][0][0]):
    if len(v) > 1:
        ctx = set(c for _, c in v)
        # same name in two branches of one #if/#else is fine: flag only when no context has an "|else" that the other lacks
        print(kind, name, n, [x[0] for x in v], ' || '.join(sorted(ctx))[:200])
