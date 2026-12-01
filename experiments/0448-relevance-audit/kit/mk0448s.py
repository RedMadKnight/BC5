#!/usr/bin/env python3
# BC5 exp 0448, the lean bake, cut 2: the CPU tests' seams out of the lean build.
# A seam is an `extern "C"` function of the unit that nothing in the emulator calls: it exists so that a CPU test,
# which compiles the unit into its own program, can reach an internal. `extern "C"` gives it external linkage, so the
# compiler must keep it and everything it reaches (helpers, state, format strings) in every build. The emulator never
# calls one; the lean build is never the build a CPU test compiles. So in lean they go, under `#ifndef BC5_LEAN`; the
# normal build is unchanged, line for line.
#   s  the seams. Found, not listed: every `extern "C"` definition in the unit whose name occurs nowhere else in the
#      source tree given (--tree, searched whole) and nowhere else in the unit outside the seams themselves. The four
#      `extern "C"` functions other units call stay as they are. Seams that follow one another are wrapped as one
#      block, together with the comments and the file-scope state between them when that state is used by nothing
#      outside the block.
#   q  BC5_DIRECT_JOURNAL_QUIET in lean: with the journal gone (mk0448l.py tag j) and the seam that also called its
#      gate gone (s), the gate's reader has no caller left in lean; the reader and the word's row of the defaults
#      table go under the lean guard. Needs s, and a unit that carries mk0448l.py's tag j.
# Usage: python3 mk0448s.py [--tags sq] --tree <KytyPlus src dir> <dir>
#   <dir> holds bc5LleAgc.cpp and, for q, switch_defaults.hpp (cut 1's or later). --tree: the directory whose other
#   files are searched for callers (the unit's own copy inside it is skipped). Prints the seams and the blocks.
import os
import re
import sys

args = sys.argv[1:]
tags = 'sq'
tree = None
while args and args[0].startswith('--'):
    if args[0] == '--tags':
        tags = args[1]
    elif args[0] == '--tree':
        tree = args[1]
    else:
        raise SystemExit('unknown option ' + args[0])
    args = args[2:]
assert len(args) == 1 and tree and tags and set(tags) <= set('sq') and 's' in tags, 'usage: mk0448s.py [--tags sq] --tree <src dir> <dir>'
D = args[0]
P = os.path.join(D, 'bc5LleAgc.cpp')
raw = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
crlf = '\r\n' in raw
L = raw.replace('\r\n', '\n').split('\n')
assert not any('(tag ln448s)' in l for l in L), 'already patched'
others = []
for r, _, fs in os.walk(tree):
    for f in fs:
        p = os.path.join(r, f)
        if f.endswith(('.cpp', '.h', '.hpp', '.inc', '.c', '.cc')) and f != 'bc5LleAgc.cpp':
            others.append(open(p, 'rb').read().decode('utf-8', 'replace'))
assert len(others) > 50, 'the tree holds %d source files: not a KytyPlus src directory' % len(others)
other_text = '\n'.join(others)


def code(l):
    return re.sub(r'"(?:[^"\\]|\\.)*"', '""', l).split('//')[0]


def end_of(i):
    """The last line of the function that starts at line i (a definition at file scope)."""
    if code(L[i]).rstrip().endswith('}') and code(L[i]).count('{') == code(L[i]).count('}'):
        return i
    for j in range(i + 1, len(L)):
        if L[j] == '}':
            return j
    raise AssertionError('no end of the function at line %d' % (i + 1))


name_re = re.compile(r'\b([A-Za-z_][A-Za-z0-9_]*)\s*\(')
defs = []  # (first line, last line, name)
for i, l in enumerate(L):
    if not l.startswith('extern "C"'):
        continue
    c = code(l)
    m = name_re.search(c.split('extern ""', 1)[1])
    assert m, 'no name in the extern "C" line %d' % (i + 1)
    j = i  # a signature may run over several lines before its brace
    while '{' not in code(L[j]) and not code(L[j]).rstrip().endswith(';') and j < i + 6:
        j += 1
    if '{' not in code(L[j]):  # a declaration
        continue
    defs.append((i, end_of(j), m.group(1)))
CODE = [code(l) for l in L]  # the unit's code, line by line, without literals and comments


def HITS(name):
    return [k for k, c in enumerate(CODE) if name in c]


seam_lines = set()
for a, b, _ in defs:
    seam_lines.update(range(a, b + 1))


def used_outside(name, inside):
    """True when the name occurs in the unit's code outside the given set of lines, or anywhere in the tree."""
    pat = re.compile(r'\b%s\b' % re.escape(name))
    if name in other_text and pat.search(other_text):
        return True
    return any(k not in inside and pat.search(CODE[k]) for k in HITS(name))


seams = [(a, b, n) for a, b, n in defs if not used_outside(n, seam_lines)]
kept = [(a, b, n) for a, b, n in defs if (a, b, n) not in seams]
assert len(seams) >= 40, 'only %d seams found: not the unit this script was written for' % len(seams)
for a, b, n in kept:
    print('kept (called from elsewhere): %s, line %d' % (n, a + 1))

# blocks: seams that follow one another; the lines between two seams join the block when they are blank, comments,
# or file-scope definitions whose names nothing outside the block uses
blocks = []
cur = [seams[0][0], seams[0][1]]
for a, b, n in seams[1:]:
    gap = range(cur[1] + 1, a)
    ok = True
    names = []
    for k in gap:
        c = code(L[k]).strip()
        if c == '' or L[k].lstrip().startswith('//'):
            continue
        if L[k].startswith('#'):
            ok = False
            break
        if L[k].startswith(('static ', 'constexpr ', 'struct ', 'using ')) or L[k].startswith(('\t', ' ', '}', '{')):
            m = re.match(r'(?:static|constexpr|struct|using)\s+(?:(?:thread_local|inline|constexpr|const)\s+)*(?:[A-Za-z_:<>0-9,\s\*&]+?\s+\**)?([A-Za-z_][A-Za-z0-9_]*)\s*(?:[=({;\[]|$)', L[k])
            if m and not L[k].startswith(('\t', ' ', '}', '{')):
                names.append(m.group(1))
            continue
        ok = False
        break
    if ok and len(gap) <= 60:
        inside = set(range(cur[0], b + 1))
        if any(used_outside(x, inside) for x in names):
            ok = False
    if ok and len(gap) <= 60:
        cur[1] = b
    else:
        blocks.append(tuple(cur))
        cur = [a, b]
blocks.append(tuple(cur))
# a block is wrapped whole: the conditionals inside it must open and close inside it
for a, b in blocks:
    depth = 0
    for l in L[a:b + 1]:
        s = l.strip()
        if s.startswith('#if'):
            depth += 1
        elif s.startswith('#endif'):
            depth -= 1
        elif s.startswith('#') and not s.startswith(('#else', '#elif')):
            raise AssertionError('a preprocessor line other than a conditional inside the block at line %d' % (a + 1))
        assert depth >= 0 and (depth > 0 or not s.startswith(('#else', '#elif'))), 'a conditional crosses the edge of the block at line %d' % (a + 1)
    assert depth == 0, 'a conditional crosses the edge of the block at line %d' % (a + 1)
n_if = sum(1 for l in L if l.lstrip().startswith('#if'))
n_end = sum(1 for l in L if l.lstrip().startswith('#endif'))
for a, b in reversed(blocks):
    L[b + 1:b + 1] = ['#endif']
    L[a:a] = ['#ifndef BC5_LEAN // exp 0448 (tag ln448s): a CPU test seam, never called by the emulator; not in the lean build']
print('mk0448s: %d seams in %d blocks, %d lines under the lean guard' % (len(seams), len(blocks), sum(b - a + 1 for a, b in blocks)))
for a, b in blocks:
    print('  block: lines %d-%d (%d lines)' % (a + 1, b + 1, b - a + 1))
edits = len(blocks)

if 'q' in tags:
    assert any('(tag ln448j)' in l for l in L), 'tag q needs the journal cut (mk0448l.py tag j) in the unit'
    i = [k for k, l in enumerate(L) if l.startswith('static bool journal_quiet_on() {')]
    assert len(i) == 1, 'journal_quiet_on() found %d times' % len(i)
    a = i[0]
    b = end_of(a)
    assert 'std::getenv("BC5_DIRECT_JOURNAL_QUIET")' in '\n'.join(L[a:b + 1]) and not any(l.startswith('#') for l in L[a:b + 1])
    # every caller left must be in normal-only code
    stack = []
    for k, l in enumerate(L):
        s = l.strip()
        if s.startswith('#if'):
            stack.append('out' if (re.match(r'#\s*ifndef\s+BC5_LEAN', s) or '!defined(BC5_LEAN)' in s) else 'in' if re.match(r'#\s*ifdef\s+BC5_LEAN', s) else 'n')
        elif s.startswith('#else') and stack:
            stack[-1] = {'out': 'in', 'in': 'out'}.get(stack[-1], 'n')
        elif s.startswith('#endif') and stack:
            stack.pop()
        elif 'journal_quiet_on()' in code(l) and not (a <= k <= b):
            assert 'out' in stack, 'journal_quiet_on() is still called in lean-compiled code at line %d' % (k + 1)
    L[b + 1:b + 1] = ['#endif']
    L[a:a] = ['#ifndef BC5_LEAN // exp 0448 (tag ln448q): its callers (the journal, a test seam) are not in the lean build']
    edits += 1
    PQ = os.path.join(D, 'switch_defaults.hpp')
    rq = open(PQ, 'rb').read().decode('utf-8', 'surrogateescape')
    cq = '\r\n' in rq
    Q = rq.replace('\r\n', '\n').split('\n')
    assert not any('(tag ln448q)' in l for l in Q), 'switch_defaults.hpp: already patched'
    hq = [k for k, l in enumerate(Q) if l.strip() == '{"BC5_DIRECT_JOURNAL_QUIET", "1"},']
    assert len(hq) == 1, 'the row of BC5_DIRECT_JOURNAL_QUIET found %d times' % len(hq)
    Q[hq[0] + 1:hq[0] + 1] = ['#endif']
    Q[hq[0]:hq[0]] = ['#ifndef BC5_LEAN // exp 0448 (tag ln448q): a diagnostic choice; the lean build has no journal for it to quiet']
    open(PQ, 'wb').write(('\r\n' if cq else '\n').join(Q).encode('utf-8', 'surrogateescape'))
    print('mk0448s: tag q: the reader and the defaults row of BC5_DIRECT_JOURNAL_QUIET under the lean guard')

n_if2 = sum(1 for l in L if l.lstrip().startswith('#if'))
n_end2 = sum(1 for l in L if l.lstrip().startswith('#endif'))
assert n_if2 - n_if == edits and n_end2 - n_end == edits, 'the #if / #endif balance is wrong after the edit'
out = '\n'.join(L)
if crlf:
    out = out.replace('\n', '\r\n')
open(P, 'wb').write(out.encode('utf-8', 'surrogateescape'))
