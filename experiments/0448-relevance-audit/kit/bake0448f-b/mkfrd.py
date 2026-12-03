#!/usr/bin/env python3
# bake 0448f (r)+eo448 v2+fw448: kitRd's chain, pins, swap and undo, made from kitRc's with the unit 9ba10f63 (mkr448d.py
# on c3aca222), the word BC5_0448_FLIP_WAIT gained, and own names (frc -> frd, b448rc -> b448rd: directories frd,
# raw-frd, priv448frd, bake0448frd, unit x448frd), so kitRc's private build and keep directory stay as they are.
# Base of its swap: the shared (k), as kitR's and kitRc's. be-changed/ and be-new/ are kitRc's (copied as they are).
#   mkfrd.py <kitRc dir> <kitRd dir>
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
    s = re.sub(r'frc(?!hain)', 'frd', s).replace('b448rc', 'b448rd').replace('c3aca222', '9ba10f63')
    out = s.encode('utf-8')
    name_out = re.sub(r'frc(?!hain)', 'frd', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frcchain.sh', 'e394f23e', [
    ('EXTRA_GAINED="BC5_0448_EOP_ORDER ', 'EXTRA_GAINED="BC5_0448_FLIP_WAIT BC5_0448_EOP_ORDER ', 1),
])
conv('pins0448frc.inc', 'c8774414', [
    ('+ ic448 + eo448"', '+ ic448 + eo448 + fw448"', 1),
])
conv('swap0448frc.sh', '91546aa0', [])
conv('undo0448frc.sh', '57105d7a', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
