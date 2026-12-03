#!/usr/bin/env python3
# bake 0448f kitRv, the next swap candidate: kitRu with the unit ddff9b6c (mkr448v.py: nb448's bounds back as the
# default; BC5_0448_NO_BOUNDS names the bounds to take away). Backend as kitRu's (direct.cpp 5d128188). Own names
# (fru -> frv, b448ru -> b448rv); the tag is replaced only where it stands as a tag.
#   mkfrv.py <kitRu dir> <kitRv dir>
import hashlib, os, re, shutil, sys

R, C = sys.argv[1], sys.argv[2]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])fru(?=chain|[^A-Za-z]|$)')


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('frv', s).replace('b448ru', 'b448rv').replace('1dc205f8', 'ddff9b6c')
    out = s.encode('utf-8')
    name_out = TAG.sub('frv', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('fruchain.sh', '6c559254', [])
conv('pins0448fru.inc', 'd6ff01f8', [
    ('+ nr448 + cg448"', '+ nr448 + cg448 + nb448v"', 1),
])
conv('swap0448fru.sh', '6f98c0af', [])
conv('undo0448fru.sh', '4ee2094a', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
