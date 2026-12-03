#!/usr/bin/env python3
# bake 0448f (c): the backend's pinned test made the host's (tag rd448). Since tr448f the host's p443_pinned() is on unless
# BC5_0443_PIN is "0" and the module decides (compute_pin 1); the backend's va439_reside_on() still asked for an explicit
# "1", so a run with no word had the host pinned and the backend's residency default (va439r2) off. Now both read the word
# the same way. A/B: BC5_0439_VA_RESIDE=0 turns the residency off per run, "1" turns it on anywhere (no new word).
#   mkrd448.py <direct.cpp after the xq448 change (debfefce)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'debfefce', 'not direct.cpp debfefce'
s = raw.decode('utf-8')
a = '''        // exp 0439 (tag rd439): the default is on in the pinned layout (BC5_0443_PIN=1 on a module with compute_pin 1,
        // the same test as the host's p443_pinned); "0" off, "1" on anywhere
        const char *pin = std::getenv("BC5_0443_PIN");
        bool        pinned = pin != nullptr && pin[0] == '1' && pin[1] == 0;
'''
b = '''        // exp 0439 (tag rd439): the default is on in the pinned layout (a module with compute_pin 1 and BC5_0443_PIN not
        // "0": exp 0448 (tag rd448), the same test as the host's p443_pinned since tr448f); "0" off, "1" on anywhere
        const char *pin = std::getenv("BC5_0443_PIN");
        bool        pinned = !(pin != nullptr && pin[0] == '0' && pin[1] == 0);
'''
assert s.count(a) == 1
s = s.replace(a, b)
open(p, 'wb').write(s.encode('utf-8'))
print('mkrd448: direct.cpp', hashlib.md5(s.encode('utf-8')).hexdigest()[:8])
