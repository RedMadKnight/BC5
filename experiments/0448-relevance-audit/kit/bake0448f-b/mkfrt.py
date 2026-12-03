#!/usr/bin/env python3
# bake 0448f kitRt: kitRs (unit 14321fd4 as kitRr's) with the backend's direct.cpp 449b8bc8 (mkbe448t.py on cc82c9ba:
# nr448, a MAP or REPLACE that rewrites the kernel's own PTEs is not sent, BC5_0448_VA_SAME; vc448's catcher kept), own
# names (frs -> frt, b448rs -> b448rt). The tag is replaced only where it stands as a tag.
#   mkfrt.py <kitRs dir> <kitRt dir> <direct.cpp 449b8bc8>
import hashlib, os, re, shutil, sys

R, C, BE = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])frs(?=chain|[^A-Za-z]|$)')


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('frt', s).replace('b448rs', 'b448rt')
    out = s.encode('utf-8')
    name_out = TAG.sub('frt', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frschain.sh', '33aa2614', [
    ('src/direct.cpp=9feb714c=cc82c9ba', 'src/direct.cpp=9feb714c=449b8bc8', 1),
    ('EXTRA_GAINED="BC5_0448_VA_CATCH ', 'EXTRA_GAINED="BC5_0448_VA_SAME BC5_0448_VA_CATCH ', 1),
])
conv('pins0448frs.inc', '4702506e', [
    ('src/direct.cpp=9feb714c=cc82c9ba', 'src/direct.cpp=9feb714c=449b8bc8', 1),
    ('+ fo448 + vc448"', '+ fo448 + vc448 + nr448"', 1),
])
conv('swap0448frs.sh', '57ce89a2', [])
conv('undo0448frs.sh', 'ded0329f', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
be = open(BE, 'rb').read()
assert hashlib.md5(be).hexdigest()[:8] == '449b8bc8', 'not direct.cpp 449b8bc8'
open(C + '/be-changed/src/direct.cpp', 'wb').write(be)
print(C + '/be-changed/src/direct.cpp', hashlib.md5(be).hexdigest()[:8])
