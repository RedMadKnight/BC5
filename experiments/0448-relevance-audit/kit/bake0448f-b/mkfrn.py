#!/usr/bin/env python3
# bake 0448f kitRn: kitRm (backend ip448/pm448/rl448, be-changed/ as kitRm's) with the unit 48b05676 (mkr448n.py on
# b75b6256: lf448, ev448, od448, ki448), the words BC5_0448_FLIP_GPU, BC5_0448_ALL_EAGER, BC5_0448_NO_DROPS and
# BC5_0448_KEEP_INT_SEL gained, own names (frm -> frn, b448rm -> b448rn).
#   mkfrn.py <kitRm dir> <kitRn dir>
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
    s = re.sub(r'frm(?!hain)', 'frn', s).replace('b448rm', 'b448rn').replace('b75b6256', '48b05676')
    out = s.encode('utf-8')
    name_out = re.sub(r'frm(?!hain)', 'frn', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frmchain.sh', '92166fbb', [
    ('EXTRA_GAINED="BC5_0448_IB_INPLACE ', 'EXTRA_GAINED="BC5_0448_FLIP_GPU BC5_0448_ALL_EAGER BC5_0448_NO_DROPS BC5_0448_KEEP_INT_SEL BC5_0448_IB_INPLACE ', 1),
])
conv('pins0448frm.inc', 'f9dfcf95', [
    ('+ ip448 + pm448 + rl448"', '+ ip448 + pm448 + rl448 + lf448 + ev448 + od448 + ki448"', 1),
])
conv('swap0448frm.sh', 'f0b840a6', [])
conv('undo0448frm.sh', '2af529b7', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
