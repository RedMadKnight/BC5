#!/usr/bin/env python3
# bake 0448f (r)+...+fh448+fc448: kitRg's chain, pins, swap and undo, made from kitRf's with the unit b16c8a5a
# (mkr448g.py on d012eea8: kitRf plus the normal-only catcher fc448, no new word) and own names (frf -> frg,
# b448rf -> b448rg: directories frg, raw-frg, priv448frg, bake0448frg, unit x448frg). Base of its swap: the shared (k).
#   mkfrg.py <kitRf dir> <kitRg dir>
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
    s = re.sub(r'frf(?!hain)', 'frg', s).replace('b448rf', 'b448rg').replace('d012eea8', 'b16c8a5a')
    out = s.encode('utf-8')
    name_out = re.sub(r'frf(?!hain)', 'frg', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frfchain.sh', '0f1cbb9d', [])
conv('pins0448frf.inc', '4081a1ab', [
    ('+ nb448 + fh448"', '+ nb448 + fh448 + fc448"', 1),
])
conv('swap0448frf.sh', 'fcaf98ff', [])
conv('undo0448frf.sh', 'f109d916', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
