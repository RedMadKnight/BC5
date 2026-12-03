#!/usr/bin/env python3
# bake 0448f kitRp: kitRo (backend as kitRo's be-changed/) with the unit e9817e4f (mkr448p.py on 5879c9fe: pr448, rule 2
# of DECL-RESULTS.md), the word BC5_0448_WRITE_PROMOTE gained, own names (fro -> frp, b448ro -> b448rp).
# The tag is replaced only where it stands as a tag (not inside a word such as "from": a letter neither before it nor
# after it, except the "chain" of the chain script's name).
#   mkfrp.py <kitRo dir> <kitRp dir>
import hashlib, os, re, shutil, sys

R, C = sys.argv[1], sys.argv[2]
os.makedirs(C, exist_ok=True)


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = re.sub(r'(?<![A-Za-z])fro(?=chain|[^A-Za-z]|$)', 'frp', s).replace('b448ro', 'b448rp').replace('5879c9fe', 'e9817e4f').replace('GB froe', 'GB free')  # earlier converters' damage to "free" (mkfrf to mkfro)
    out = s.encode('utf-8')
    name_out = re.sub(r'(?<![A-Za-z])fro(?=chain|[^A-Za-z]|$)', 'frp', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frochain.sh', '56b35a55', [
    ('EXTRA_GAINED="BC5_0448_ROOT_INPLACE ', 'EXTRA_GAINED="BC5_0448_WRITE_PROMOTE BC5_0448_ROOT_INPLACE ', 1),
])
conv('pins0448fro.inc', '7dc870cf', [
    ('+ ki448 + rp448"', '+ ki448 + rp448 + pr448"', 1),
])
conv('swap0448fro.sh', '2d223ef8', [])
conv('undo0448fro.sh', '810cf1a7', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
