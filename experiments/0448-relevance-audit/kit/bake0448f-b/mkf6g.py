#!/usr/bin/env python3
# bake 0448f (b): the exit code of a requested end (tag ex448d). B4 of 12-02 11:24: both third-title runs ended by the
# runner's SIGTERM reported exit 143 on F; on bake 0448d the same SIGTERM gave exit 0. On the stock path nothing of ours
# takes SIGTERM: the window library's own handler turns it into a quit, and the emulator ends as when the window is
# closed (0). With the ten-ring layout pl439's handler (priv113's, now in both builds) takes SIGTERM and SIGINT, runs the
# exit drain and ended with 128 + the signal. One behaviour for both paths: a SIGTERM or SIGINT is a requested end; after
# the drain (a fault in it still ends with its record and 86) the process ends with 0, as on the stock path.
#   mkf6g.py <unit after mkf6f.py (05b5fa91)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '05b5fa91', 'not the unit after mkf6f.py'
s = raw.decode('utf-8', 'surrogateescape')
a = '''				pl439_exit_drain();
				std::_Exit(128 + static_cast<int>(v > 64 ? 15 : v));'''
assert s.count(a) == 1
s = s.replace(a, '''				pl439_exit_drain();
				(void)v;
				std::fflush(nullptr);
				std::_Exit(0); // exp 0448 (tag ex448d): a requested end (SIGTERM, SIGINT), as the stock path's quit ends: 0''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf6g: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
