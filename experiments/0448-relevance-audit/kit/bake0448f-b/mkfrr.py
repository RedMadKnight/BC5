#!/usr/bin/env python3
# bake 0448f kitRr: kitRo (backend as kitRo's be-changed/) with the unit 14321fd4 (mkr448r.py on 5879c9fe: fo448, a job's
# kept waits recorded before its label writes are published), the word BC5_0448_F4_ORDER gained, own names (fro -> frr,
# b448ro -> b448rr). Rule 2 (kitRp, kitRq) is parked and not in this kit. The tag is replaced only where it stands as a
# tag (no letter before it, none after it except the "chain" of the chain script's name); kitRo's "froe" (the earlier
# converters' damage to "free") is put right.
#   mkfrr.py <kitRo dir> <kitRr dir>
import hashlib, os, re, shutil, sys

R, C = sys.argv[1], sys.argv[2]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])fro(?=chain|[^A-Za-z]|$)')


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('frr', s).replace('b448ro', 'b448rr').replace('5879c9fe', '14321fd4').replace('GB froe', 'GB free')
    out = s.encode('utf-8')
    name_out = TAG.sub('frr', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frochain.sh', '56b35a55', [
    ('EXTRA_GAINED="BC5_0448_ROOT_INPLACE ', 'EXTRA_GAINED="BC5_0448_F4_ORDER BC5_0448_ROOT_INPLACE ', 1),
])
conv('pins0448fro.inc', '7dc870cf', [
    ('+ ki448 + rp448"', '+ ki448 + rp448 + fo448"', 1),
])
conv('swap0448fro.sh', '2d223ef8', [])
conv('undo0448fro.sh', '810cf1a7', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
