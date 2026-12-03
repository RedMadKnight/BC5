#!/usr/bin/env python3
# BC5 kit mca2, part p2: checks that test_p2.cpp's "word for word" copy of the old probe and second walk IS the text
# of the unit (lines 14647-14666 of the unit with md5 49237a33...), so that the test holds the walk against the code
# that runs today and not against a retyped version of it.
# Usage: python3 oldtext_p2.py <test_p2.cpp> <ORIGINAL bc5LleAgc.cpp>
import sys

assert len(sys.argv) == 3, 'usage: oldtext_p2.py <test_p2.cpp> <bc5LleAgc.cpp>'
t = open(sys.argv[1], 'rb').read().decode('utf-8').replace('\r\n', '\n')
u = open(sys.argv[2], 'rb').read().decode('utf-8', 'surrogateescape').replace('\r\n', '\n')
a, b = '// ---- old code, unit 14647-14666, word for word: begin ----\n', '// ---- old code: end ----\n'
assert t.count(a) == 1 and t.count(b) == 1, 'the marks in test_p2.cpp'
old = t[t.index(a) + len(a):t.index(b)]
assert old.count('\n') == 20, 'the copy has %d lines, not 20' % old.count('\n')
assert u.count(old) == 1, 'the test\'s copy of the old probe is not the text of the unit (found %d times)' % u.count(old)
print('oldtext_p2: the test\'s copy of the old probe and second walk (20 lines) is the unit\'s text, found once, at line %d' % (u[:u.index(old)].count('\n') + 1))
