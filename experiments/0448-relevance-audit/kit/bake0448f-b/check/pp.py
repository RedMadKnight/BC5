import re, sys
# pp.py <in> <out> NAME...: keep only the lines a build with the given macros defined sees (#if/#ifdef/#ifndef/#elif/#else
# with defined(), !, &&, ||, 0, 1). Other #if forms (a value test) are kept as "unknown" = taken, and counted.
src, out, defs = sys.argv[1], sys.argv[2], set(sys.argv[3:])
unknown = 0
def ev(expr):
    global unknown
    e = expr.split('//')[0].strip()
    e2 = re.sub(r'defined\s*\(\s*(\w+)\s*\)', lambda m: '1' if m.group(1) in defs else '0', e)
    e2 = re.sub(r'defined\s+(\w+)', lambda m: '1' if m.group(1) in defs else '0', e2)
    e2 = e2.replace('&&', ' and ').replace('||', ' or ').replace('!', ' not ')
    if re.fullmatch(r'[\s01()andornt]*', e2):
        try:
            return bool(eval(e2))
        except Exception:
            pass
    unknown += 1
    return True
st = []  # (taking, any_taken_so_far, parent_taking)
o = []
for l in open(src, encoding='utf-8', errors='surrogateescape'):
    m = re.match(r'\s*#\s*(ifdef|ifndef|if|elif|else|endif)\b(.*)', l)
    taking = all(t for t, _, _ in st)
    if m:
        k, rest = m.group(1), m.group(2).strip()
        if k in ('ifdef', 'ifndef', 'if'):
            if k == 'ifdef': c = rest.split()[0] in defs
            elif k == 'ifndef': c = rest.split()[0] not in defs
            else: c = ev(rest)
            st.append([c, c, taking])
        elif k == 'elif':
            t = st[-1]
            c = (not t[1]) and ev(rest)
            t[0] = c; t[1] = t[1] or c
        elif k == 'else':
            t = st[-1]
            t[0] = not t[1]; t[1] = True
        else:
            st.pop()
        o.append('\n')
        continue
    o.append(l if taking else '\n')
open(out, 'w', encoding='utf-8', errors='surrogateescape').write(''.join(o))
print('pp: unknown #if forms taken: %d' % unknown)
