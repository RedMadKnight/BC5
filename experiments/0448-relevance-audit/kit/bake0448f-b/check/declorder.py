#!/usr/bin/env python3
# declorder.py <preprocessed> [<baseline preprocessed>]: a namespace-scope name (column-0 declaration, g_/t_/k-capital or
# tagged with 3 digits, or any name given with --all) used on a line BEFORE its first declaration. With a baseline, only
# the names that are not reported for the baseline too (the new ones). A net for the compiler's "undeclared identifier".
import re, sys

sys.path.insert(0, __import__('os').path.dirname(__file__))
from undecl import load, decls_lines  # noqa: E402


def report(p):
    t = load(p)
    lines = t.split('\n')
    first_decl = decls_lines(t)
    out = {}
    for name, dl in first_decl.items():
        if not re.search(r'^(g_|t_|k[A-Z])|\d{3}', name): continue
        rx = re.compile(r'\b%s\b' % re.escape(name))
        for i in range(dl - 1):
            if rx.search(lines[i]):
                out[name] = (i + 1, dl)
                break
    return out


r = report(sys.argv[1])
if len(sys.argv) > 2:
    b = report(sys.argv[2])
    r = {k: v for k, v in r.items() if k not in b}
for k in sorted(r): print('USED BEFORE DECLARED: %s used at %d, declared at %d' % (k, r[k][0], r[k][1]))
print('declorder: %d' % len(r))
sys.exit(1 if r else 0)
