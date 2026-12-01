#!/usr/bin/env python3
# BC5 exp 0448 (tag tf448): the chain's check that nothing title-specific is left where a title is started or run.
#   python3 tfgrep448.py --names-from <file> [...] --code <file> [...] --plain <file> [...] [--allow name,name]
# The heap names to look for are NOT in this kit: they are read at run time from the files that carry them today
# (--names-from: the old environment file and the old launchers: every value of a ..._NAMES word, split at commas).
# Checked:
#   --code   C++ sources: no string literal that is exactly one of those names, and no string literal that holds a
#            title id (four capital letters and five digits); comments are not read
#   --plain  environment files and launchers: no line outside a comment that holds one of those names, a title id,
#            or one of the words that carried something title-specific (the two name lists, the library pack word,
#            the flip deferral)
# --allow names the host's own range names (its allocator's, its fill-in for a map without a name): they are the
# same for every title.
# Prints one line per hit and a count line; exit 1 on any hit, 2 on a usage error.
import re
import sys

args = sys.argv[1:]
groups = {'--names-from': [], '--code': [], '--plain': [], '--allow': []}
cur = None
for a in args:
    if a in groups:
        cur = a
    elif cur is None:
        print('tfgrep448: usage: see the header')
        sys.exit(2)
    else:
        groups[cur].append(a)
allow = set(x for a in groups['--allow'] for x in a.split(',') if x)
ID = re.compile(r'[A-Z]{4}[0-9]{5}')
WORDS = ('BC5_DIRECT_LAZY_NAMES', 'BC5_DIRECT_EAGER_NAMES', 'SHADPS4_SYSMODULES_PACK_DIR', 'BC5_SYSMODULES_PACK_DIR', 'BC5_DIRECT_FLIP_DEFER')

names = set()
for f in groups['--names-from']:
    for l in open(f, encoding='utf-8', errors='replace'):
        if l.lstrip().startswith('#'):
            continue
        m = re.search(r'[A-Z0-9_]*_NAMES="?([^"\n]*)"?', l)
        if not m:
            continue
        v = re.sub(r'\$\{[^}]*\}', '', m.group(1))  # the launcher's "${OLD:+$OLD,}" prefix
        for n in v.split(','):
            n = n.strip()
            if n and n not in allow:
                names.add(n)
hits = 0


def hit(f, i, what, line):
    global hits
    hits += 1
    print('tfgrep448: HIT %s:%d: %s: %s' % (f, i, what, line.strip()[:160]))


for f in groups['--code']:
    for i, l in enumerate(open(f, encoding='utf-8', errors='replace'), 1):
        code = l
        if code.lstrip().startswith('//') or code.lstrip().startswith('*') or code.lstrip().startswith('/*'):
            continue
        # cut a trailing comment that starts outside a string
        out, q, k = [], False, 0
        while k < len(code):
            c = code[k]
            if c == '\\' and q:
                out.append(code[k:k + 2])
                k += 2
                continue
            if c == '"':
                q = not q
            if not q and code[k:k + 2] == '//':
                break
            out.append(c)
            k += 1
        code = ''.join(out)
        for lit in re.findall(r'"((?:[^"\\]|\\.)*)"', code):
            if lit in names:
                hit(f, i, 'a heap name of a title as a literal', l)
            if ID.search(lit):
                hit(f, i, 'a title id in a literal', l)
for f in groups['--plain']:
    for i, l in enumerate(open(f, encoding='utf-8', errors='replace'), 1):
        if l.lstrip().startswith('#'):
            continue
        body = l.split(' # ')[0]
        for n in names:
            if re.search(r'(?<![A-Za-z0-9_])' + re.escape(n) + r'(?![A-Za-z0-9_])', body):
                hit(f, i, 'a heap name of a title', l)
        if ID.search(body):
            hit(f, i, 'a title id', l)
        for w in WORDS:
            if w in body:
                hit(f, i, 'the word ' + w, l)
print('tfgrep448: %d names read from %d file(s); %d code file(s), %d plain file(s); hits %d' % (len(names), len(groups['--names-from']), len(groups['--code']), len(groups['--plain']), hits))
sys.exit(1 if hits else 0)
