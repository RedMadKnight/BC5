#!/usr/bin/env python3
# bake 0448f kitRk: kitRi plus the normal-only zw448 catcher (mkr448k.py: 8a7e394e -> a744b863), the word
# BC5_0448_ZW_RANGE gained, own names (fri -> frk, b448ri -> b448rk: directories frk, raw-frk, priv448frk, bake0448frk,
# unit x448frk). Base of its swap: the shared (k). kitRj is skipped.
#   mkfrk.py <kitRi dir> <kitRk dir>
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
    s = re.sub(r'fri(?!hain)', 'frk', s).replace('b448ri', 'b448rk').replace('8a7e394e', 'a744b863')
    out = s.encode('utf-8')
    name_out = re.sub(r'fri(?!hain)', 'frk', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frichain.sh', '74c40a80', [
    ('EXTRA_GAINED="BC5_0448_LOST_WRITES ', 'EXTRA_GAINED="BC5_0448_ZW_RANGE BC5_0448_LOST_WRITES ', 1),
])
conv('pins0448fri.inc', '72312c64', [
    ('+ lc448 + lw448"', '+ lc448 + lw448 + zw448"', 1),
])
conv('swap0448fri.sh', '6b0ee25b', [])
conv('undo0448fri.sh', 'b919b2f8', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
