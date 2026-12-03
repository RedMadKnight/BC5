#!/usr/bin/env python3
# bake 0448f (r)+...+fc448+fs448+fm448: kitRh's chain, pins, swap and undo, made from kitRg's with the unit 5b6d0514
# (mkr448h.py on b16c8a5a), the words BC5_0448_FLIP_STALE and BC5_0448_FLIP_CLAIM gained, and own names (frg -> frh,
# b448rg -> b448rh: directories frh, raw-frh, priv448frh, bake0448frh, unit x448frh). Base of its swap: the shared (k).
#   mkfrh.py <kitRg dir> <kitRh dir>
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
    s = re.sub(r'frg(?!hain)', 'frh', s).replace('b448rg', 'b448rh').replace('b16c8a5a', '5b6d0514')
    out = s.encode('utf-8')
    name_out = re.sub(r'frg(?!hain)', 'frh', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frgchain.sh', '37b82256', [
    ('EXTRA_GAINED="BC5_0448_FLIP_HEAD ', 'EXTRA_GAINED="BC5_0448_FLIP_STALE BC5_0448_FLIP_CLAIM BC5_0448_FLIP_HEAD ', 1),
])
conv('pins0448frg.inc', 'ec184fad', [
    ('+ fh448 + fc448"', '+ fh448 + fc448 + fs448 + fm448"', 1),
])
conv('swap0448frg.sh', 'd5c838f4', [])
conv('undo0448frg.sh', '7d231da0', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
