#!/usr/bin/env python3
# bake 0448f kitS4 (tag rd450, default off; exp 0450), on the kitS3 unit d6b70e5b (mkr450c.py). The fixed kitS3 (the
# guard with its second rule, the submit gate) still hung every title within seconds with BC5_0450_RING_DEPS on (12-04:
# second title normal 14.3 s, first title lean 44.9 s, third title 3.3 s); the arm with it off had no early hang. The
# top session's decision: the ring order is not restored, its guard is incomplete; F3' and the submit gate cover the F946
# class. The code stays behind its word so it is neither removed nor restored blindly (ledger row L06).
# - Unset or empty: off (was dcb). "dcb" or any other value but "0" and "all": dcb; "all": all; "0": off.
#   mkr450d.py <unit d6b70e5b> <out>
import hashlib, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'd6b70e5b', 'not the kitS3 unit d6b70e5b (mkr450c.py)'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:90], s.count(a))
    s = s.replace(a, b)


rep('''		const int   m = e == nullptr || e[0] == 0 ? 1 : (std::strcmp(e, "0") == 0 ? 0 : (std::strcmp(e, "all") == 0 ? 2 : 1));''',
    '''		const int   m = e == nullptr || e[0] == 0 ? 0 : (std::strcmp(e, "0") == 0 ? 0 : (std::strcmp(e, "all") == 0 ? 2 : 1)); // off unless set (kitS4)''')
rep('''m == 0 ? "off: the rings run side by side"''',
    '''m == 0 ? "off (the default since kitS4: its guard is incomplete, ledger L06): the rings run side by side"''')
rep('''static int mode() { // 0 off, 1 dcb (the jobs that dispatch), 2 all''',
    '''static int mode() { // 0 off (the default since kitS4, mkr450d.py), 1 dcb (the jobs that dispatch), 2 all''')

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print('mkr450d:', sys.argv[2], hashlib.md5(out).hexdigest()[:8])
