#!/usr/bin/env python3
# BC5 exp 0448 cut 2, block 5, step 1 (tag dc448e): the two simplest old paths of port pack 1 (kit/CUT2-BLOCK5.md).
# BC5_P1(...) is constant true, so both removed branches are unreachable in both builds. A source-only cut: the lean
# binary's text must come out byte-equal (the macro is nothing in lean), the normal one's too apart from nothing
# (the use counter is still evaluated at the same place, once per call as before).
#   eventQueue.cpp     Bc5P1Wake: the else branch (the old wake-one) goes; the wake-all stays behind the counter
#   hostException.cpp  InitializeThreadSignalStack: the old early return goes; the counter stays
# Not for bake 0448a: its own source-only bake after the swap.
# Usage: python3 mk0448e.py <dir>      (<dir>/eventQueue.cpp and <dir>/hostException.cpp, flat)
import os
import sys

assert len(sys.argv) == 2, 'usage: mk0448e.py <dir>'
D = sys.argv[1]


def edit(name, old, new):
    p = os.path.join(D, name)
    raw = open(p, 'rb').read().decode('utf-8', 'surrogateescape')
    crlf = '\r\n' in raw
    s = raw.replace('\r\n', '\n')
    assert 'dc448e' not in s, name + ': already applied'
    assert s.count(old) == 1, '%s: the old path is found %d times, not once' % (name, s.count(old))
    n0 = (s.count('{'), s.count('}'), s.count('BC5_P1('))
    s = s.replace(old, new)
    n1 = (s.count('{'), s.count('}'), s.count('BC5_P1('))
    assert n0[0] - n1[0] == n0[1] - n1[1], name + ': unbalanced braces removed'
    assert n0[2] == n1[2], name + ': a use counter went with the cut'
    open(p, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
    print('mk0448e: %s: -%d lines' % (name, old.count('\n') - new.count('\n')))


edit('eventQueue.cpp',
     '\tif (BC5_P1("KYTY_BC5_P1_EQ_WAKE_ALL")) {\n\t\tcv->SignalAll();\n\t} else {\n\t\tcv->Signal();\n\t}\n',
     '\t(void)BC5_P1("KYTY_BC5_P1_EQ_WAKE_ALL"); // exp 0448 (tag dc448e): the pack\'s use counter; the old wake-one branch is gone\n\tcv->SignalAll();\n')
edit('hostException.cpp',
     '\tif (!BC5_P1("KYTY_BC5_P1_ALTSTACK")) {\n\t\treturn true;\n\t}\n',
     '\t(void)BC5_P1("KYTY_BC5_P1_ALTSTACK"); // exp 0448 (tag dc448e): the pack\'s use counter; the old early return is gone\n')
