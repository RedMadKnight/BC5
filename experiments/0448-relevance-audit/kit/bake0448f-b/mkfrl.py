#!/usr/bin/env python3
# bake 0448f kitRl: kitRk plus the normal-only pf448 catcher (mkr448l.py: a744b863 -> b75b6256), the word BC5_0448_PF
# gained, own names (frk -> frl, b448rk -> b448rl: directories frl, raw-frl, priv448frl, bake0448frl, unit x448frl).
# Base of its swap: the shared (k).
#   mkfrl.py <kitRk dir> <kitRl dir>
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
    s = re.sub(r'frk(?!hain)', 'frl', s).replace('b448rk', 'b448rl').replace('a744b863', 'b75b6256')
    out = s.encode('utf-8')
    name_out = re.sub(r'frk(?!hain)', 'frl', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frkchain.sh', '8f7bcbf1', [
    ('EXTRA_GAINED="BC5_0448_ZW_RANGE ', 'EXTRA_GAINED="BC5_0448_PF BC5_0448_ZW_RANGE ', 1),
])
conv('pins0448frk.inc', '4d511b3f', [
    ('+ lw448 + zw448"', '+ lw448 + zw448 + pf448"', 1),
])
conv('swap0448frk.sh', '840fe076', [])
conv('undo0448frk.sh', '0953897c', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
