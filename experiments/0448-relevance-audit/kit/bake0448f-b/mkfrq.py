#!/usr/bin/env python3
# bake 0448f kitRq: kitRp (backend as kitRp's be-changed/) with the unit 4fd1acac (mkr448q.py on e9817e4f: pw448, every
# address the stream gives the GPU promotes its GPU-writable map), the word BC5_0448_WRITE_SEEN gained, own names
# (frp -> frq, b448rp -> b448rq). The tag is replaced only where it stands as a tag (no letter before it, none after
# it except the "chain" of the chain script's name), so words such as "from" and "free" stay as they are.
#   mkfrq.py <kitRp dir> <kitRq dir>
import hashlib, os, re, shutil, sys

R, C = sys.argv[1], sys.argv[2]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])frp(?=chain|[^A-Za-z]|$)')


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('frq', s).replace('b448rp', 'b448rq').replace('e9817e4f', '4fd1acac')
    out = s.encode('utf-8')
    name_out = TAG.sub('frq', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frpchain.sh', '903655b2', [
    ('EXTRA_GAINED="BC5_0448_WRITE_PROMOTE ', 'EXTRA_GAINED="BC5_0448_WRITE_SEEN BC5_0448_WRITE_PROMOTE ', 1),
])
conv('pins0448frp.inc', '7c00a899', [
    ('+ rp448 + pr448"', '+ rp448 + pr448 + pw448"', 1),
])
conv('swap0448frp.sh', '78cb6ea6', [])
conv('undo0448frp.sh', '4e68e6bb', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
