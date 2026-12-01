#!/usr/bin/env python3
# BC5 exp 0448 (tag de448): one line of the chain's own COPY of exp 0439's build script (never the original).
# The script copies each extra unit to its path in the private tree but makes only the directories of its standard
# units; an extra unit in another directory (src/loader/runtimeLinker.cpp) had nowhere to go (x448de v2, 2026-11-29).
# The line gains a mkdir -p of the target's directory. Exactly one line changes, or this stops.
# Usage: python3 fixbox448.py <the copy>
import sys

p = sys.argv[1]
s = open(p, 'rb').read().decode('utf-8')
old = 'for u in ${EXTRA_KY:-}; do cp "$N/$(basename "$u")" "$S/kyty/$u" || exit 1; done'
new = 'for u in ${EXTRA_KY:-}; do mkdir -p "$(dirname "$S/kyty/$u")" && cp "$N/$(basename "$u")" "$S/kyty/$u" || exit 1; done'
assert s.count(old) == 1, 'the copy line of the extra units is found %d times, not once' % s.count(old)
t = s.replace(old, new)
a, b = s.split('\n'), t.split('\n')
assert len(a) == len(b) and sum(1 for x, y in zip(a, b) if x != y) == 1, 'not exactly one line changed'
open(p, 'wb').write(t.encode('utf-8'))
print('fixbox448: 1 line changed')
