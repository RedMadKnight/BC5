#!/usr/bin/env python3
# BC5 exp 0448 (tag tf448): one more line of the chain's own COPY of exp 0439's build script (never the original), after
# fixbox448c.py. The script stops when a build lost any word; this build removes words on purpose (the name lists).
# The line becomes: a lost word must be one of EXTRA_LOST, which the chain names; any other lost word still stops.
# Exactly one line changes, or this stops.
# Usage: python3 fixbox448t.py <the copy>
import sys

p = sys.argv[1]
s = open(p, 'rb').read().decode('utf-8')
old = '    [ -z "$lost" ] || stop "$v lost words: $lost"\n'
new = '    for w in $lost; do case " ${EXTRA_LOST:-} " in *" $w "*) ;; *) stop "$v lost the word $w, which this build does not remove" ;; esac; done\n'
assert s.count(old) == 1, 'the line that stops on a lost word is found %d times, not once' % s.count(old)
t = s.replace(old, new)
a, b = s.split('\n'), t.split('\n')
assert len(a) == len(b) and sum(1 for x, y in zip(a, b) if x != y) == 1, 'not exactly one line changed'
open(p, 'wb').write(t.encode('utf-8'))
print('fixbox448t: 1 line changed')
