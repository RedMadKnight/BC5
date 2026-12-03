#!/usr/bin/env python3
# bake 0448f (r)+eo448: kitRc's chain, pins, swap and undo, made from kitR's (the swap form 530aaee6) with the unit
# c3aca222 (mkr448c.py on 530aaee6), the word BC5_0448_EOP_ORDER gained, and own directories (frc, raw-frc, priv448frc,
# bake0448frc) so (r)'s private build and keep directory stay as they are. Base of its swap: the shared (k), as kitR.
#   mkfrc.py <kitR dir> <kitRc dir>
import hashlib, sys

R, C = sys.argv[1], sys.argv[2]


def conv(name_in, name_out, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    out = s.encode('utf-8')
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frchain.sh', 'frcchain.sh', '08ec805b', [
    ('530aaee6', 'c3aca222', 4),
    ('EXTRA_GAINED="BC5_0448_INFLIGHT_CAP ', 'EXTRA_GAINED="BC5_0448_EOP_ORDER BC5_0448_INFLIGHT_CAP ', 1),
    ('D=$X/fr; E=$X/d/priv448fr; R=$X/raw-fr; K4=${F4448_KIT:-$X/bake0448fr-kit}', 'D=$X/frc; E=$X/d/priv448frc; R=$X/raw-frc; K4=${F4448_KIT:-$X/bake0448frc-kit}', 1),
    ('ROW=fr;', 'ROW=frc;', 1),
    ('unit-fr.lock', 'unit-frc.lock', 2),
    ('"^x448fr\\."', '"^x448frc\\."', 1),
    ('(pins0448fr.inc: NEW_N, NEW_L, NEW_A)', '(pins0448frc.inc: NEW_N, NEW_L, NEW_A)', 1),
])
conv('pins0448fr.inc', 'pins0448frc.inc', 'fc3cb500', [
    ('530aaee6', 'c3aca222', 2),
    ('CAND_DIR=priv448fr  #', 'CAND_DIR=priv448frc  #', 1),
    ('PARTS="(k) + fz448 + mg448 + pl448r1 + sr448 + th448 + rs448"', 'PARTS="(k) + fz448 + mg448 + pl448r1 + sr448 + th448 + rs448 + ic448 + eo448"', 1),
])
for f, w in (('swap0448fr.sh', 'a5530d05'), ('undo0448fr.sh', '6790fd53')):
    raw = open(R + '/' + f, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == w, (f, 'not ' + w)
    s = raw.decode('utf-8').replace('0448fr', '0448frc').replace('b448r', 'b448rc').replace('530aaee6', 'c3aca222')
    out = s.encode('utf-8')
    g = f.replace('0448fr', '0448frc')
    open(C + '/' + g, 'wb').write(out)
    print(C + '/' + g, hashlib.md5(out).hexdigest()[:8])
