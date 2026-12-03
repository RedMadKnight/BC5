#!/usr/bin/env python3
# bake 0448f (r)+eo448 v2+fw448+nb448+fh448: kitRf's chain, pins, swap and undo, made from kitRe's with the unit d012eea8
# (mkr448f.py on 390eed7c), the word BC5_0448_FLIP_HEAD gained, and own names (fre -> frf, b448re -> b448rf: directories
# frf, raw-frf, priv448frf, bake0448frf, unit x448frf), so kitRe's private build and keep directory stay as they are.
# Base of its swap: the shared (k), as kitRe's. be-changed/ and be-new/ are kitRe's (copied as they are).
#   mkfrf.py <kitRe dir> <kitRf dir>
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
    s = re.sub(r'fre(?!hain)', 'frf', s).replace('b448re', 'b448rf').replace('390eed7c', 'd012eea8')
    out = s.encode('utf-8')
    name_out = re.sub(r'fre(?!hain)', 'frf', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frechain.sh', '512f386c', [
    ('EXTRA_GAINED="BC5_0448_NO_BOUNDS ', 'EXTRA_GAINED="BC5_0448_FLIP_HEAD BC5_0448_NO_BOUNDS ', 1),
])
conv('pins0448fre.inc', 'ba4ebdaf', [
    ('+ fw448 + nb448"', '+ fw448 + nb448 + fh448"', 1),
])
conv('swap0448fre.sh', '9d1127ba', [])
conv('undo0448fre.sh', '0e3f0c3f', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
