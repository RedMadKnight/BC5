#!/usr/bin/env python3
# bake 0448f (r)+...+fs448+fm448+lc448+lw448: kitRi's chain, pins, swap and undo, made from kitRh's with the unit
# 8a7e394e (mkr448i.py on 5b6d0514), the word BC5_0448_LOST_WRITES gained, and own names (frh -> fri, b448rh -> b448ri:
# directories fri, raw-fri, priv448fri, bake0448fri, unit x448fri). Base of its swap: the shared (k).
#   mkfri.py <kitRh dir> <kitRi dir>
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
    s = re.sub(r'frh(?!hain)', 'fri', s).replace('b448rh', 'b448ri').replace('5b6d0514', '8a7e394e')
    out = s.encode('utf-8')
    name_out = re.sub(r'frh(?!hain)', 'fri', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frhchain.sh', '4ed25a31', [
    ('EXTRA_GAINED="BC5_0448_FLIP_STALE ', 'EXTRA_GAINED="BC5_0448_LOST_WRITES BC5_0448_FLIP_STALE ', 1),
])
conv('pins0448frh.inc', '739d777d', [
    ('+ fs448 + fm448"', '+ fs448 + fm448 + lc448 + lw448"', 1),
])
conv('swap0448frh.sh', 'cbffef6b', [])
conv('undo0448frh.sh', '9de77d4a', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
