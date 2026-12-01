#!/usr/bin/env python3
# BC5 exp 0448 (tag cb448): two lines of the chain's own COPY of exp 0439's build script (never the original).
# Line 1 is fixbox448b.py's (each extra unit's directory is made; the headers named in EXTRA_HDR go from
# be/include/bc5 to both include places of the private tree). Line 2 is new: every be/src/*.cpp goes into the private
# tree's backend/src, not only the three the script names, so that a backend unit this build changes or must
# recompile (src/indirect_check.cpp, and the units that include the changed bc5/policy.hpp) is compiled from be/.
# UNITS_BE, the chain's, names what is compiled. Exactly two lines change, or this stops.
# Usage: python3 fixbox448c.py <the copy>
import sys

p = sys.argv[1]
s = open(p, 'rb').read().decode('utf-8')
old = 'for u in ${EXTRA_KY:-}; do cp "$N/$(basename "$u")" "$S/kyty/$u" || exit 1; done'
new = ('for u in ${EXTRA_KY:-}; do mkdir -p "$(dirname "$S/kyty/$u")" && cp "$N/$(basename "$u")" "$S/kyty/$u" || exit 1; done'
       ' && for h in ${EXTRA_HDR:-}; do cp "$B/include/bc5/$h" "$S/kyty/src/bc5/" && cp "$B/include/bc5/$h" "$S/backend/include/bc5/" || exit 1; done')
old2 = 'cp "$B/src/direct.cpp" "$B/src/full_state.cpp" "$B/src/policy.cpp" "$S/backend/src/"'
new2 = 'cp "$B"/src/*.cpp "$S/backend/src/"'
assert s.count(old) == 1, 'the copy line of the extra units is found %d times, not once' % s.count(old)
assert s.count(old2) == 1, 'the copy line of the backend units is found %d times, not once' % s.count(old2)
t = s.replace(old, new).replace(old2, new2)
a, b = s.split('\n'), t.split('\n')
assert len(a) == len(b) and sum(1 for x, y in zip(a, b) if x != y) == 2, 'not exactly two lines changed'
open(p, 'wb').write(t.encode('utf-8'))
print('fixbox448c: 2 lines changed')
