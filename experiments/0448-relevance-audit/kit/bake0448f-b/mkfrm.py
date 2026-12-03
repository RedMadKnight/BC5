#!/usr/bin/env python3
# bake 0448f kitRm: kitRl (unit b75b6256, unchanged) plus three backend fixes made by mkbe448m.py from the export's
# direct.cpp 9feb714c -> 344d2b50 (ip448) and policy.cpp 06922dd8 -> 47882e86 (pm448, rl448), the words
# BC5_0448_IB_INPLACE, BC5_0448_PM4_PASS and BC5_0448_REL_L2 gained, own names (frl -> frm, b448rl -> b448rm).
#   mkfrm.py <kitRl dir> <kitRm dir> <dir with mkbe448m.py's src/>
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
    s = re.sub(r'frl(?!hain)', 'frm', s).replace('b448rl', 'b448rm')
    out = s.encode('utf-8')
    name_out = re.sub(r'frl(?!hain)', 'frm', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frlchain.sh', '5f50617e', [
    ('EXTRA_GAINED="BC5_0448_PF ', 'EXTRA_GAINED="BC5_0448_IB_INPLACE BC5_0448_PM4_PASS BC5_0448_REL_L2 BC5_0448_PF ', 1),
    ('src/direct.cpp=9feb714c=9feb714c src/policy.cpp=06922dd8=06922dd8', 'src/direct.cpp=9feb714c=344d2b50 src/policy.cpp=06922dd8=47882e86', 1),
])
conv('pins0448frl.inc', '0e07fc80', [
    ('+ zw448 + pf448"', '+ zw448 + pf448 + ip448 + pm448 + rl448"', 1),
    ('BE_CHANGED=""', 'BE_CHANGED="src/direct.cpp=9feb714c=344d2b50 src/policy.cpp=06922dd8=47882e86"', 1),
])
conv('swap0448frl.sh', '05212ec1', [])
conv('undo0448frl.sh', '0afbd019', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
for f, w in (('src/direct.cpp', '344d2b50'), ('src/policy.cpp', '47882e86')):
    raw = open(BE + '/' + f, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == w, (f, 'not ' + w)
    open(C + '/be-changed/' + f, 'wb').write(raw)
    print(C + '/be-changed/' + f, w)
