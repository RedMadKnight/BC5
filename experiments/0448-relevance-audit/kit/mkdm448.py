#!/usr/bin/env python3
# BC5 exp 0448 (tag dm448), 2026-12-01: the flip-mark change as the shared default. After mkfm448.py, two files:
#   videoOut.cpp          BC5_0448_FLIP_MARK is ON unless "0": the presenter uses the mark judged for each flip
#                         request (the third title presents with flips not deferred; the first title runs as before)
#   switch_defaults.hpp   the interim soft row BC5_DIRECT_FLIP_DEFER=1 of bake 0448c is removed: flips are not deferred
#                         for any title unless the environment says so for a run (the second title's picture no longer
#                         shakes)
# Kept for a later cut, on purpose: the deferred path of the flip entry, its 100 ms give-up, the word
# BC5_DIRECT_FLIP_DEFER itself (a run may still ask for it), and the switch BC5_0448_FLIP_MARK (one run may turn it off).
# Usage: python3 mkdm448.py <dir with videoOut.cpp and switch_defaults.hpp, mkfm448.py applied>
import os
import sys

assert len(sys.argv) == 2, 'usage: mkdm448.py <dir>'
D = sys.argv[1]


def load(name):
    raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
    return raw.replace('\r\n', '\n'), '\r\n' in raw


def save(name, s, crlf):
    open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))


def rep(s, a, b, what):
    assert s.count(a) == 1, '%s: found %d times, not once' % (what, s.count(a))
    return s.replace(a, b)


s, crlf = load('videoOut.cpp')
assert 'fm448' in s and 'dm448' not in s, 'videoOut.cpp: mkfm448.py not applied, or this one is'
s = rep(s, '''// than 64). BC5_0448_FLIP_MARK=1 (off unless exactly "1"): the presenter uses the request's mark, not the surface's
// latest state. See kit/mkfm448.py of experiment 0448.''', '''// than 64). BC5_0448_FLIP_MARK (on unless "0"; exp 0448 tag dm448, 2026-12-01): the presenter uses the request's mark,
// not the surface's latest state. See kit/mkfm448.py and kit/mkdm448.py of experiment 0448.''', 'the comment')
s = rep(s, '''		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
static void fm448_put(''', '''		return !(e != nullptr && e[0] == '0' && e[1] == 0); // exp 0448 (tag dm448): on unless "0"
	}();
	return v;
}
static void fm448_put(''', 'the reader')
save('videoOut.cpp', s, crlf)

s, crlf = load('switch_defaults.hpp')
a = s.index('    {"BC5_DIRECT_FLIP_DEFER", "1"},')
b = s.index('\n', a) + 1
assert s.count('"BC5_DIRECT_FLIP_DEFER"') == 1 and 'INTERIM' in s[a:b], 'switch_defaults.hpp: not the interim row of bake 0448c'
s = s[:a] + s[b:]
save('switch_defaults.hpp', s, crlf)
print('mkdm448: videoOut.cpp: BC5_0448_FLIP_MARK on unless 0; switch_defaults.hpp: the interim flip deferral row removed')
