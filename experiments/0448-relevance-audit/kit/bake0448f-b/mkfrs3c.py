#!/usr/bin/env python3
# bake 0448f kitS3, third fold (tag fk450; exp 0450, the early kernel-hold class L09): kitS3's chain and pins
# (frs3chain.sh 2571709c, pins0448frs3.inc f84cfbbe) edited in place for the unit 8cad4968 -> dace7578 (mkr450b.py:
# ReleaseFlexibleMemory keeps the range mapped, BC5_0450_FLEX_KEEP) and the tree's memory.cpp f1f0a72e -> fa5f2a1a
# (mkmem450.py: the released list, the budget, the reclaim). memory.cpp was already among the 30 tree files the chain
# copies (the tree's own); now new/memory.cpp is the kit's and the swap replaces it (TREE_PINS). Names stay kitS3's.
#   mkfrs3c.py <kitS3 dir>
import hashlib, sys

K = sys.argv[1]


def edit(name, want, edits):
    p = K + '/' + name
    raw = open(p, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name, a[:70], s.count(a))
        s = s.replace(a, b)
    out = s.encode('utf-8')
    open(p, 'wb').write(out)
    print(p, hashlib.md5(out).hexdigest()[:8])


edit('frs3chain.sh', '2571709c', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0450 (tag fk450): kitS3 with the unit 8cad4968 -> dace7578 (mkr450b.py: ReleaseFlexibleMemory keeps the\n'
     '# range mapped, BC5_0450_FLEX_KEEP) and memory.cpp f1f0a72e -> fa5f2a1a from the kit\'s new/ (mkmem450.py). What\n'
     '# follows is the earlier header.\n', 1),
    ('UX=8cad4968;', 'UX=dace7578;', 1),
    ('[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 8cad4968 ]', '[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = dace7578 ]', 1),
    ('(new/bc5LleAgc.cpp 8cad4968 and', '(new/bc5LleAgc.cpp dace7578 and', 1),
    ('for p in pthread.cpp=0dd0a5c2 semaphore.cpp=032ead45 ', 'for p in pthread.cpp=0dd0a5c2 memory.cpp=fa5f2a1a semaphore.cpp=032ead45 ', 1),
    ('EXTRA_GAINED="BC5_0450_RING_DEPS ', 'EXTRA_GAINED="BC5_0450_FLEX_KEEP BC5_0450_RING_DEPS ', 1),
])
edit('pins0448frs3.inc', 'f84cfbbe', [
    ('# kitS3 with exp 0450\'s items (tags rd450, gu450, ac450)', '# kitS3 with fk450 (exp 0450): the unit 8cad4968 -> dace7578 (mkr450b.py) and memory.cpp f1f0a72e -> fa5f2a1a\n'
     '# (mkmem450.py). What follows is the earlier header.\n'
     '# kitS3 with exp 0450\'s items (tags rd450, gu450, ac450)', 1),
    ('+ rd450 + gu450 + ac450"', '+ rd450 + gu450 + ac450 + fk450"', 1),
    ('src/libs/bc5LleAgc.cpp=ef4ade1e=8cad4968 ', 'src/libs/bc5LleAgc.cpp=ef4ade1e=dace7578 src/kernel/memory.cpp=f1f0a72e=fa5f2a1a ', 1),
])
