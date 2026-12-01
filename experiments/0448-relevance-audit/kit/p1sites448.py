import os
import re
import sys

root = sys.argv[1]
rx = re.compile(r'BC5_P1\("([A-Z0-9_]+)"\)')
rows = []


def block_end(L, i, after=None):
    # the line index of the brace closing the block opened on line i (first '{' at or after the match)
    depth = 0
    seen = False
    for k in range(i, len(L)):
        text = L[k]
        if k == i and after is not None:
            text = text[text.index(after) + len(after):]  # the block opened after this word on the first line
        for ch in re.sub(r'"(\\.|[^"\\])*"|//.*', '', text):
            if ch == '{':
                depth += 1
                seen = True
            elif ch == '}':
                depth -= 1
                if seen and depth == 0:
                    return k
    return None


for dp, dn, fn in os.walk(root):
    for f in fn:
        if not f.endswith(('.cpp', '.h', '.hpp')) or f == 'ports_pack1.hpp':
            continue
        p = os.path.join(dp, f)
        L = open(p, encoding='utf-8', errors='replace').read().split('\n')
        for i, l in enumerate(L):
            m = rx.search(l)
            if not m:
                continue
            s = l.strip()
            rel = os.path.relpath(p, root).replace('\\', '/')
            word = m.group(1).replace('KYTY_BC5_P1_', '')
            if s.startswith('return BC5_P1('):
                # helper: find its name and its callers
                name = None
                for k in range(i, max(i - 8, 0), -1):
                    mm = re.search(r'(\w+)\s*\(\s*\)\s*\{', L[k])
                    if mm:
                        name = mm.group(1)
                        break
                uses = []
                if name:
                    for dp2, _, fn2 in os.walk(root):
                        for f2 in fn2:
                            if f2.endswith(('.cpp', '.h', '.hpp')):
                                t = open(os.path.join(dp2, f2), encoding='utf-8', errors='replace').read().split('\n')
                                for j, tl in enumerate(t):
                                    if re.search(r'\b%s\(\)' % name, tl) and 'static' not in tl and 'bool %s' % name not in tl:
                                        uses.append('%s:%d %s' % (f2, j + 1, tl.strip()[:70]))
                rows.append((rel, i + 1, word, 'helper %s(): %d uses' % (name, len(uses)), uses))
            elif re.match(r'if \(!BC5_P1\(', s):
                e = block_end(L, i)
                rows.append((rel, i + 1, word, 'old path: if (!P1) block of %d lines%s' % (e - i + 1, ', then else' if L[e].strip().startswith('} else') else ''), []))
            elif re.match(r'if \(BC5_P1\("[A-Z0-9_]+"\)\) \{', s):
                e = block_end(L, i)
                if L[e].strip().startswith('} else'):
                    e2 = block_end(L, e, 'else')
                    rows.append((rel, i + 1, word, 'new block %d lines, ELSE old path of %d lines' % (e - i + 1, e2 - e + 1), []))
                else:
                    after = L[e + 1].strip()[:60]
                    ret = any(re.match(r'\s*(return|continue|break)\b', L[k]) for k in range(max(e - 2, i), e))
                    rows.append((rel, i + 1, word, 'new block %d lines, no else; %s; next: %s' % (e - i + 1, 'ends in return: what follows is the old path' if ret else 'falls through', after), []))
            elif '&& BC5_P1(' in s:
                rows.append((rel, i + 1, word, 'guard: condition && P1 (the code after stays live for the other case)', []))
            else:
                rows.append((rel, i + 1, word, 'other: ' + s[:90], []))
for r in sorted(rows):
    print('%s:%d | %s | %s' % r[:4])
    for u in r[4]:
        print('      ' + u)
