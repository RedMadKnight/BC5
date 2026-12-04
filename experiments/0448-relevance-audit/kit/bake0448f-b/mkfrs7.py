#!/usr/bin/env python3
# bake 0448f kitS7 (tag wf450b; exp 0450): kitS6 (chain de208221, pins f07cabed) with the unit e254ab8a -> 1541d432
# (mkr450g.py: the writer-first hold no longer opens the submit gate, F951). No new word: BC5_0450_WRITER_FIRST as in
# kitS6. Every name frs6 becomes frs7 (the private build d/priv448frs7, the kit ~/bc5-work/exp0448/bake0448frs7-kit,
# the unit x448frs7, the keep directory bake0448frs7), so kitS6's build and swap stay as they are. pthread.cpp,
# memory.cpp and the backend are kitS6's.
#   mkfrs7.py <kitS6 dir> <kitS7 dir (new)>
import hashlib, os, shutil, sys

S, D = sys.argv[1], sys.argv[2]
assert not os.path.exists(D), D + ' exists'


def m8b(b):
    return hashlib.md5(b).hexdigest()[:8]


want = {'frs6chain.sh': 'de208221', 'pins0448frs6.inc': 'f07cabed'}
for n, w in want.items():
    assert m8b(open(S + '/' + n, 'rb').read()) == w, (n, 'not ' + w)
shutil.copytree(S + '/be-changed', D + '/be-changed')
shutil.copytree(S + '/be-new', D + '/be-new')


def conv(name, edits):
    s = open(S + '/' + name, 'rb').read().decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name, a[:70], s.count(a))
        s = s.replace(a, b)
    s = s.replace('frs6', 'frs7')
    out = s.encode('utf-8')
    dst = D + '/' + name.replace('frs6', 'frs7')
    open(dst, 'wb').write(out)
    if name.endswith('.sh'):
        os.chmod(dst, 0o755)
    print(dst, m8b(out))


conv('frs6chain.sh', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0450 (tag wf450b), kitS7: kitS6 with the unit e254ab8a -> 1541d432 from the kit\'s new/ (mkr450g.py: the\n'
     '# writer-first hold no longer opens the submit gate, F951). Names frs7. What follows is kitS6\'s header.\n', 1),
    ('ROW=frs6; UX=e254ab8a;', 'ROW=frs6; UX=1541d432;', 1),
    ('[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = e254ab8a ]', '[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 1541d432 ]', 1),
    ('(new/bc5LleAgc.cpp e254ab8a ', '(new/bc5LleAgc.cpp 1541d432 ', 1),
])
conv('pins0448frs6.inc', [
    ('# kitS6 (tag wf450)', '# kitS7 (tag wf450b): kitS6 with the unit e254ab8a -> 1541d432 (mkr450g.py: the hold keeps the submit gate closed).\n'
     '# What follows is kitS6\'s header.\n# kitS6 (tag wf450)', 1),
    ('+ pg450 + wf450"', '+ pg450 + wf450 + wf450b"', 1),
    ('src/libs/bc5LleAgc.cpp=ef4ade1e=e254ab8a ', 'src/libs/bc5LleAgc.cpp=ef4ade1e=1541d432 ', 1),
])
conv('swap0448frs6.sh', [])
conv('undo0448frs6.sh', [])
