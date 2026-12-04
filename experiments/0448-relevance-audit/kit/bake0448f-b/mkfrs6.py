#!/usr/bin/env python3
# bake 0448f kitS6 (tag wf450; exp 0450): kitS5 (chain c3641ec4, pins d7534555) with the unit 0980509b -> e254ab8a
# (mkr450f.py: a dcb whose kept wait has no writer on a ring yet is held on the host until one is submitted, with a
# normal-only catcher; BC5_0450_WRITER_FIRST). Every name frs5 becomes frs6 (the private build d/priv448frs6, the kit
# ~/bc5-work/exp0448/bake0448frs6-kit, the unit x448frs6, the keep directory bake0448frs6), so kitS5's build and swap
# stay as they are. pthread.cpp, memory.cpp and the backend are kitS5's.
#   mkfrs6.py <kitS5 dir> <kitS6 dir (new)>
import hashlib, os, shutil, sys

S, D = sys.argv[1], sys.argv[2]
assert not os.path.exists(D), D + ' exists'


def m8b(b):
    return hashlib.md5(b).hexdigest()[:8]


want = {'frs5chain.sh': 'c3641ec4', 'pins0448frs5.inc': 'd7534555'}
for n, w in want.items():
    assert m8b(open(S + '/' + n, 'rb').read()) == w, (n, 'not ' + w)
shutil.copytree(S + '/be-changed', D + '/be-changed')
shutil.copytree(S + '/be-new', D + '/be-new')


def conv(name, edits):
    s = open(S + '/' + name, 'rb').read().decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name, a[:70], s.count(a))
        s = s.replace(a, b)
    s = s.replace('frs5', 'frs6')
    out = s.encode('utf-8')
    dst = D + '/' + name.replace('frs5', 'frs6')
    open(dst, 'wb').write(out)
    if name.endswith('.sh'):
        os.chmod(dst, 0o755)
    print(dst, m8b(out))


conv('frs5chain.sh', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0450 (tag wf450), kitS6: kitS5 with the unit 0980509b -> e254ab8a from the kit\'s new/ (mkr450f.py: a dcb\n'
     '# whose kept wait has no writer on a ring yet is held on the host until one is submitted; BC5_0450_WRITER_FIRST).\n'
     '# Names frs6. What follows is kitS5\'s header.\n', 1),
    ('ROW=frs5; UX=0980509b;', 'ROW=frs5; UX=e254ab8a;', 1),
    ('[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 0980509b ]', '[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = e254ab8a ]', 1),
    ('(new/bc5LleAgc.cpp 0980509b ', '(new/bc5LleAgc.cpp e254ab8a ', 1),
    ('EXTRA_GAINED="BC5_0450_PART_GUARD ', 'EXTRA_GAINED="BC5_0450_WRITER_FIRST BC5_0450_PART_GUARD ', 1),
])
conv('pins0448frs5.inc', [
    ('# kitS5 (tag pg450)', '# kitS6 (tag wf450): kitS5 with the unit 0980509b -> e254ab8a (mkr450f.py: BC5_0450_WRITER_FIRST). What follows is\n'
     '# kitS5\'s header.\n# kitS5 (tag pg450)', 1),
    ('+ rd450off + pg450"', '+ rd450off + pg450 + wf450"', 1),
    ('src/libs/bc5LleAgc.cpp=ef4ade1e=0980509b ', 'src/libs/bc5LleAgc.cpp=ef4ade1e=e254ab8a ', 1),
])
conv('swap0448frs5.sh', [])
conv('undo0448frs5.sh', [])
