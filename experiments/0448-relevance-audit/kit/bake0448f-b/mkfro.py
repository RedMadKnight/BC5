#!/usr/bin/env python3
# bake 0448f kitRo: kitRn plus D1 stage 1 (rp448): the unit 48b05676 -> 5879c9fe (mkr448o.py) and the backend's
# direct.cpp 344d2b50 -> 73fa94dc and direct.hpp 296772c3 -> dcf5184f (mkbe448o.py), the word BC5_0448_ROOT_INPLACE
# gained, own names (frn -> fro, b448rn -> b448ro).
#   mkfro.py <kitRn dir> <kitRo dir> <dir with mkbe448o.py's src/ and include/>
import hashlib, os, re, shutil, sys

R, C, BE = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(C, exist_ok=True)


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = re.sub(r'frn(?!hain)', 'fro', s).replace('b448rn', 'b448ro').replace('48b05676', '5879c9fe')
    out = s.encode('utf-8')
    name_out = re.sub(r'frn(?!hain)', 'fro', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frnchain.sh', 'e08f6807', [
    ('EXTRA_GAINED="BC5_0448_FLIP_GPU ', 'EXTRA_GAINED="BC5_0448_ROOT_INPLACE BC5_0448_FLIP_GPU ', 1),
    ('src/direct.cpp=9feb714c=344d2b50', 'src/direct.cpp=9feb714c=73fa94dc', 1),
    ('include/bc5/direct.hpp=296772c3=296772c3', 'include/bc5/direct.hpp=296772c3=dcf5184f', 1),
])
conv('pins0448frn.inc', '8b70555b', [
    ('+ od448 + ki448"', '+ od448 + ki448 + rp448"', 1),
    ('BE_CHANGED="src/direct.cpp=9feb714c=344d2b50 src/policy.cpp=06922dd8=47882e86"', 'BE_CHANGED="src/direct.cpp=9feb714c=73fa94dc src/policy.cpp=06922dd8=47882e86 include/bc5/direct.hpp=296772c3=dcf5184f"', 1),
])
conv('swap0448frn.sh', '10427d07', [])
conv('undo0448frn.sh', 'b48c2919', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
for f, w in (('src/direct.cpp', '73fa94dc'), ('include/bc5/direct.hpp', 'dcf5184f')):
    raw = open(BE + '/' + f, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == w, (f, 'not ' + w)
    open(C + '/be-changed/' + f, 'wb').write(raw)
    print(C + '/be-changed/' + f, w)
