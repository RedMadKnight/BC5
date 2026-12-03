#!/usr/bin/env python3
# bake 0448f (r)+eo448 v2+fw448+nb448: kitRe's chain, pins, swap and undo, made from kitRd's with the unit 390eed7c
# (mkr448e.py on 9ba10f63), the word BC5_0448_NO_BOUNDS gained, and own names (frd -> fre, b448rd -> b448re: directories
# fre, raw-fre, priv448fre, bake0448fre, unit x448fre), so kitRd's private build and keep directory stay as they are.
# Base of its swap: the shared (k), as kitRd's. be-changed/ and be-new/ are kitRd's (copied as they are).
#   mkfre.py <kitRd dir> <kitRe dir>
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
    s = re.sub(r'frd(?!hain)', 'fre', s).replace('b448rd', 'b448re').replace('9ba10f63', '390eed7c')
    out = s.encode('utf-8')
    name_out = re.sub(r'frd(?!hain)', 'fre', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frdchain.sh', 'daea79c6', [
    ('EXTRA_GAINED="BC5_0448_FLIP_WAIT ', 'EXTRA_GAINED="BC5_0448_NO_BOUNDS BC5_0448_FLIP_WAIT ', 1),
])
conv('pins0448frd.inc', '7c31a7df', [
    ('+ eo448 + fw448"', '+ eo448 + fw448 + nb448"', 1),
])
conv('swap0448frd.sh', '47cacf5c', [])
conv('undo0448frd.sh', '3ce3e4cd', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
