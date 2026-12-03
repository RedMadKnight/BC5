#!/usr/bin/env python3
# bake 0448f kitRs: kitRr (unit 14321fd4 as kitRr's) with the backend's direct.cpp cc82c9ba (mkbe448s.py on 73fa94dc:
# vc448, the catcher of VA ops sent while a job is in flight, BC5_0448_VA_CATCH=1), own names (frr -> frs,
# b448rr -> b448rs). The tag is replaced only where it stands as a tag.
#   mkfrs.py <kitRr dir> <kitRs dir> <direct.cpp cc82c9ba>
import hashlib, os, re, shutil, sys

R, C, BE = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])frr(?=chain|[^A-Za-z]|$)')


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('frs', s).replace('b448rr', 'b448rs')
    out = s.encode('utf-8')
    name_out = TAG.sub('frs', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frrchain.sh', 'dff3b514', [
    ('src/direct.cpp=9feb714c=73fa94dc', 'src/direct.cpp=9feb714c=cc82c9ba', 1),
    ('EXTRA_GAINED="BC5_0448_F4_ORDER ', 'EXTRA_GAINED="BC5_0448_VA_CATCH BC5_0448_F4_ORDER ', 1),
])
conv('pins0448frr.inc', '83af145a', [
    ('src/direct.cpp=9feb714c=73fa94dc', 'src/direct.cpp=9feb714c=cc82c9ba', 1),
    ('+ rp448 + fo448"', '+ rp448 + fo448 + vc448"', 1),
])
conv('swap0448frr.sh', 'e4edb2e4', [])
conv('undo0448frr.sh', '36b0c876', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
be = open(BE, 'rb').read()
assert hashlib.md5(be).hexdigest()[:8] == 'cc82c9ba', 'not direct.cpp cc82c9ba'
open(C + '/be-changed/src/direct.cpp', 'wb').write(be)
print(C + '/be-changed/src/direct.cpp', hashlib.md5(be).hexdigest()[:8])
