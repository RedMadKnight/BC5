#!/usr/bin/env python3
# bake 0448f kitRu, THE SWAP CANDIDATE after kitRt's acceptance: kitRm's kit (unit b75b6256, backend direct.cpp
# 344d2b50) with the unit 1dc205f8 (mkr448u.py: fc448 and lc448 behind their words) and the backend's direct.cpp
# 5d128188 (mkbe448u.py: vc448's catcher and nr448's fix on 344d2b50). kitRo's five words and fo448 are not in this line
# (their code is not in the files). The words gained: BC5_0448_VA_SAME, BC5_0448_VA_CATCH, BC5_0448_FC_CATCH,
# BC5_0448_LC_CATCH. Own names (frm -> fru, b448rm -> b448ru); the tag is replaced only where it stands as a tag, and
# the earlier converters' damage to "free" ("GB frme") is put right.
#   mkfru.py <kitRm dir> <kitRu dir> <direct.cpp 5d128188>
import hashlib, os, re, shutil, sys

R, C, BE = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])frm(?=chain|[^A-Za-z]|$)')


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('fru', s).replace('b448rm', 'b448ru').replace('b75b6256', '1dc205f8').replace('344d2b50', '5d128188').replace('GB frme', 'GB free')
    out = s.encode('utf-8')
    name_out = TAG.sub('fru', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frmchain.sh', '92166fbb', [
    ('EXTRA_GAINED="BC5_0448_IB_INPLACE ', 'EXTRA_GAINED="BC5_0448_VA_SAME BC5_0448_VA_CATCH BC5_0448_FC_CATCH BC5_0448_LC_CATCH BC5_0448_IB_INPLACE ', 1),
])
conv('pins0448frm.inc', 'f9dfcf95', [
    ('+ pm448 + rl448"', '+ pm448 + rl448 + vc448 + nr448 + cg448"', 1),
])
conv('swap0448frm.sh', 'f0b840a6', [])
conv('undo0448frm.sh', '2af529b7', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
be = open(BE, 'rb').read()
assert hashlib.md5(be).hexdigest()[:8] == '5d128188', 'not direct.cpp 5d128188'
open(C + '/be-changed/src/direct.cpp', 'wb').write(be)
print(C + '/be-changed/src/direct.cpp', hashlib.md5(be).hexdigest()[:8])
