#!/usr/bin/env python3
# bake 0448f kitS4 (tag mx450; exp 0450): kitS3 (chain a3f1a605, pins 1a107a3e) plus the FIFO mutex hand-off in the
# tree's pthread.cpp (mkpt450.py: kitRz's 0dd0a5c2 -> 6327b09f). Every name frs3 becomes frs4 (the private build
# d/priv448frs4, the kit ~/bc5-work/exp0448/bake0448frs4-kit, the unit x448frs4, the keep directory bake0448frs4), so
# kitS3's build and swap stay as they are. memory.cpp and the backend are kitS3's; the unit is kitS3's d6b70e5b with
# BC5_0450_RING_DEPS off unless set (mkr450d.py: d6b70e5b -> a732714d; the top session's decision of 12-04, ledger L06).
#   mkfrs4.py <kitS3 dir> <kitS4 dir (new)>
import hashlib, os, shutil, sys

S, D = sys.argv[1], sys.argv[2]
assert not os.path.exists(D), D + ' exists'


def m8b(b):
    return hashlib.md5(b).hexdigest()[:8]


want = {'frs3chain.sh': 'a3f1a605', 'pins0448frs3.inc': '1a107a3e'}
for n, w in want.items():
    assert m8b(open(S + '/' + n, 'rb').read()) == w, (n, 'not ' + w)
shutil.copytree(S + '/be-changed', D + '/be-changed')
shutil.copytree(S + '/be-new', D + '/be-new')


def conv(name, edits):
    s = open(S + '/' + name, 'rb').read().decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name, a[:70], s.count(a))
        s = s.replace(a, b)
    s = s.replace('frs3', 'frs4')
    out = s.encode('utf-8')
    dst = D + '/' + name.replace('frs3', 'frs4')
    open(dst, 'wb').write(out)
    if name.endswith('.sh'):
        os.chmod(dst, 0o755)
    print(dst, m8b(out))


conv('frs3chain.sh', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0450 (tag mx450), kitS4: kitS3 with pthread.cpp 0dd0a5c2 -> 6327b09f from the kit\'s new/ (mkpt450.py: the\n'
     '# guest mutex hands ownership to its oldest waiter, BC5_0450_MUTEX_FIFO) and the unit d6b70e5b -> a732714d (mkr450d.py:\n'
     '# BC5_0450_RING_DEPS off unless set). Names frs4. What follows is kitS3\'s header.\n', 1),
    ('for p in pthread.cpp=0dd0a5c2 ', 'for p in pthread.cpp=6327b09f ', 1),
    ('ROW=frs3; UX=d6b70e5b;', 'ROW=frs3; UX=a732714d;', 1),
    ('[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = d6b70e5b ]', '[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = a732714d ]', 1),
    ('(new/bc5LleAgc.cpp d6b70e5b ', '(new/bc5LleAgc.cpp a732714d ', 1),
    ('EXTRA_GAINED="BC5_0450_FLEX_KEEP ', 'EXTRA_GAINED="BC5_0450_MUTEX_FIFO BC5_0450_FLEX_KEEP ', 1),
])
conv('pins0448frs3.inc', [
    ('# kitS3, rd450\'s second rule', '# kitS4 (tag mx450): kitS3 with pthread.cpp f1ff5b6e -> 6327b09f (mkpt450.py on kitRz\'s 0dd0a5c2) and the unit\n'
     '# d6b70e5b -> a732714d (mkr450d.py: BC5_0450_RING_DEPS off unless set). What follows is kitS3\'s header.\n'
     '# kitS3, rd450\'s second rule', 1),
    ('src/libs/bc5LleAgc.cpp=ef4ade1e=d6b70e5b ', 'src/libs/bc5LleAgc.cpp=ef4ade1e=a732714d ', 1),
    ('+ fk450 + rd450b"', '+ fk450 + rd450b + mx450 + rd450off"', 1),
    ('src/kernel/pthread.cpp=f1ff5b6e=0dd0a5c2 ', 'src/kernel/pthread.cpp=f1ff5b6e=6327b09f ', 1),
])
conv('swap0448frs3.sh', [])
conv('undo0448frs3.sh', [])
