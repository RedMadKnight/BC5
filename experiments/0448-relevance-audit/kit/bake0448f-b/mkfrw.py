#!/usr/bin/env python3
# bake 0448f kitRw, the next swap candidate: kitRv (unit ddff9b6c, direct.cpp 5d128188) with the backend's policy.cpp
# 4090d4b6 (mkbe448w.py: rl448's TC_L2 off by default, data-writing releases to memory as (k)'s rm448). Own names
# (frv -> frw, b448rv -> b448rw); the tag is replaced only where it stands as a tag.
#   mkfrw.py <kitRv dir> <kitRw dir> <policy.cpp 4090d4b6>
import hashlib, os, re, shutil, sys

R, C, BE = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])frv(?=chain|[^A-Za-z]|$)')


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('frw', s).replace('b448rv', 'b448rw').replace('src/policy.cpp=06922dd8=47882e86', 'src/policy.cpp=06922dd8=4090d4b6')
    out = s.encode('utf-8')
    name_out = TAG.sub('frw', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frvchain.sh', '0182acb8', [])
conv('pins0448frv.inc', '88ab9396', [
    ('+ cg448 + nb448v"', '+ cg448 + nb448v + rl448w"', 1),
])
conv('swap0448frv.sh', 'b9499ff1', [])
conv('undo0448frv.sh', '0d384c25', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
be = open(BE, 'rb').read()
assert hashlib.md5(be).hexdigest()[:8] == '4090d4b6', 'not policy.cpp 4090d4b6'
open(C + '/be-changed/src/policy.cpp', 'wb').write(be)
print(C + '/be-changed/src/policy.cpp', hashlib.md5(be).hexdigest()[:8])
