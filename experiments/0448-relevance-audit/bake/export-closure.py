#!/usr/bin/env python3
# BC5 exp 0448, bake 0448a: what the backend archive is compiled from, for export0448a.sh.
#   python3 -I export-closure.py <backend dir>
# Prints, one path per line relative to <backend dir>: every file under src/ (the units, their own headers and
# included tables), every header under include/ that a src/ file includes, directly or through other headers, and the
# policy table the build turns into a generated header (policy/pm4-policy.tsv). A header nothing in src/ reaches
# (one that only the tests or the emulator's tree include) is not part of the archive and is not printed.
# An include that resolves nowhere in the backend (a system or library header) is ignored.
import os
import re
import sys

root = sys.argv[1]
inc = re.compile(r'^\s*#\s*include\s*"([^"]+)"', re.M)
seen = set()
todo = []
for r, _, fs in os.walk(os.path.join(root, 'src')):
    for f in fs:
        todo.append(os.path.relpath(os.path.join(r, f), root).replace(os.sep, '/'))
while todo:
    p = todo.pop()
    if p in seen:
        continue
    seen.add(p)
    if not p.endswith(('.cpp', '.hpp', '.h', '.inc', '.c', '.cc')):
        continue
    try:
        text = open(os.path.join(root, p), 'rb').read().decode('utf-8', 'replace')
    except OSError:
        continue
    here = os.path.dirname(p)
    for name in inc.findall(text):
        for base in (here, 'include', 'src'):
            q = os.path.normpath(os.path.join(base, name)).replace(os.sep, '/')
            if os.path.isfile(os.path.join(root, q)):
                todo.append(q)
                break
if os.path.isfile(os.path.join(root, 'policy', 'pm4-policy.tsv')):
    seen.add('policy/pm4-policy.tsv')
for p in sorted(seen):
    print(p)
