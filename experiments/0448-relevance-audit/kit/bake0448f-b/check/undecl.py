#!/usr/bin/env python3
# undecl.py <normal preprocessed> <lean preprocessed>: names DECLARED in the normal view and not in the lean view that the
# lean view still USES (a fence took the declaration and left a use: B1 round 1 of build F). Declarations are read off
# lines that start a declaration (static/extern/inline/thread_local/constexpr/const/struct/class/enum/using/template, a
# type at column 0: namespace scope only), so the check is a net, not a compiler; it catches the round-1 class.
# Only names that cannot be a local's are reported: the unit's global conventions (g_, t_, k + capital) or a name with an
# experiment tag (3 digits). decls_lines() is shared with declorder.py.
import re, sys

decl_rx = re.compile(r'^\s*(?:\[\[maybe_unused\]\]\s*)?(?:(?:static|extern|inline|thread_local|constexpr|const|volatile|mutable|alignas\([^)]*\))\s+)*'
                     r'(?:struct|class|enum(?:\s+class)?|union|namespace)?\s*'
                     r'(?:[A-Za-z_][\w:<>,\*&\s]*?[\s\*&>])?([A-Za-z_]\w*)\s*(?:\[[^\]]*\]\s*)*(?:=|;|\(|\{|:(?!:))')
kw = set('if for while switch return case else do sizeof delete new throw goto break continue default'.split())
global_rx = re.compile(r'^(g_|t_|k[A-Z])|\d{3}')


def load(p):
    t = open(p, encoding='utf-8', errors='replace').read()
    t = re.sub(r'//[^\n]*', '', t)
    t = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', t)
    t = re.sub(r"'(?:\\.|[^'\\\n])'", "''", t)
    return t


def decls_lines(t):
    """name -> the 1-based line of its first namespace-scope declaration"""
    out = {}
    for i, l in enumerate(t.split('\n'), 1):
        if l == '' or l[0].isspace(): continue  # namespace-scope declarations only (locals and members are indented)
        names = []
        m = decl_rx.match(l)
        if m and m.group(1) not in kw: names.append(m.group(1))
        for v in re.findall(r'(?:static|thread_local)[^;=(]*?\b([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*(?:\{[^}]*\}|=[^,;]*)?\s*,\s*([A-Za-z_]\w*)', l):
            names.extend(v)
        for v in re.findall(r',\s*([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*(?:\{[^}]*\}|=\s*[^,;]+)', l):
            names.append(v)
        for nm in names: out.setdefault(nm, i)
    return out


def decls(t):
    return set(decls_lines(t))


if __name__ == '__main__':
    n, lean = load(sys.argv[1]), load(sys.argv[2])
    gone = decls(n) - decls(lean)
    toks = {}
    for i, l in enumerate(lean.split('\n'), 1):
        for w in re.findall(r'\b[A-Za-z_]\w*\b', l):
            if w in gone: toks.setdefault(w, []).append(i)
    bad = {w: v for w, v in toks.items() if w not in kw and global_rx.search(w)}
    for w in sorted(bad): print('USED, NOT DECLARED in lean: %s at %s' % (w, ' '.join(map(str, bad[w][:8]))))
    print('undecl: %d names declared only in normal; %d of them used in lean' % (len(gone), len(bad)))
    sys.exit(1 if bad else 0)
