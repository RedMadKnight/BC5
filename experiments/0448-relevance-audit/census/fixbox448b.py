#!/usr/bin/env python3
# BC5 exp 0448 (tag de448): one line of the chain's own COPY of exp 0439's build script (never the original), for the
# shared tree after bake 0448a. fixbox448.py's change (a mkdir -p of each extra unit's directory) plus the bake
# build's: the headers named in EXTRA_HDR are copied from be/include/bc5 to both include places of the private tree
# (the emulator unit's and the backend's). The unit includes bc5/post_rule.hpp since the bake; exp 0439's script
# copies a fixed list of headers and that one is not in it. The same line ran in the bake's own build
# (kit/prep0448a.sh). Exactly one line changes, or this stops.
# Usage: python3 fixbox448b.py <the copy>
import sys

p = sys.argv[1]
s = open(p, 'rb').read().decode('utf-8')
old = 'for u in ${EXTRA_KY:-}; do cp "$N/$(basename "$u")" "$S/kyty/$u" || exit 1; done'
new = ('for u in ${EXTRA_KY:-}; do mkdir -p "$(dirname "$S/kyty/$u")" && cp "$N/$(basename "$u")" "$S/kyty/$u" || exit 1; done'
       ' && for h in ${EXTRA_HDR:-}; do cp "$B/include/bc5/$h" "$S/kyty/src/bc5/" && cp "$B/include/bc5/$h" "$S/backend/include/bc5/" || exit 1; done')
assert s.count(old) == 1, 'the copy line of the extra units is found %d times, not once' % s.count(old)
t = s.replace(old, new)
a, b = s.split('\n'), t.split('\n')
assert len(a) == len(b) and sum(1 for x, y in zip(a, b) if x != y) == 1, 'not exactly one line changed'
open(p, 'wb').write(t.encode('utf-8'))
print('fixbox448b: 1 line changed')
