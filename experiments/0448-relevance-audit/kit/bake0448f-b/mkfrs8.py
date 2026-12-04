#!/usr/bin/env python3
# bake 0448f kitS8 (tag wf450c; exp 0450): kitS7 (chain 1112e7d2, pins fb1e6e2c) with the unit 1541d432 -> 0f294bee
# (mkr450h.py: a writer-first hold is refused, or ended, when a job on the GPU waits on a label the held dcb or its
# call's gated jobs write). No new word: BC5_0450_WRITER_FIRST as in kitS6. Every name frs7 becomes frs8 (the private
# build d/priv448frs8, the kit ~/bc5-work/exp0448/bake0448frs8-kit, the unit x448frs8, the keep directory
# bake0448frs8), so kitS7's build and swap stay as they are. pthread.cpp, memory.cpp and the backend are kitS7's.
#   mkfrs8.py <kitS7 dir> <kitS8 dir (new)>
import hashlib, os, shutil, sys

S, D = sys.argv[1], sys.argv[2]
assert not os.path.exists(D), D + ' exists'


def m8b(b):
    return hashlib.md5(b).hexdigest()[:8]


want = {'frs7chain.sh': '1112e7d2', 'pins0448frs7.inc': 'fb1e6e2c'}
for n, w in want.items():
    assert m8b(open(S + '/' + n, 'rb').read()) == w, (n, 'not ' + w)
shutil.copytree(S + '/be-changed', D + '/be-changed')
shutil.copytree(S + '/be-new', D + '/be-new')


def conv(name, edits):
    s = open(S + '/' + name, 'rb').read().decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name, a[:70], s.count(a))
        s = s.replace(a, b)
    s = s.replace('frs7', 'frs8')
    out = s.encode('utf-8')
    dst = D + '/' + name.replace('frs7', 'frs8')
    open(dst, 'wb').write(out)
    if name.endswith('.sh'):
        os.chmod(dst, 0o755)
    print(dst, m8b(out))


conv('frs7chain.sh', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0450 (tag wf450c), kitS8: kitS7 with the unit 1541d432 -> 0f294bee from the kit\'s new/ (mkr450h.py: no\n'
     '# hold that a job on the GPU waits on). Names frs8. What follows is kitS7\'s header.\n', 1),
    ('ROW=frs7; UX=1541d432;', 'ROW=frs7; UX=0f294bee;', 1),
    ('[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 1541d432 ]', '[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 0f294bee ]', 1),
    ('(new/bc5LleAgc.cpp 1541d432 ', '(new/bc5LleAgc.cpp 0f294bee ', 1),
])
conv('pins0448frs7.inc', [
    ('# kitS7 (tag wf450b)', '# kitS8 (tag wf450c): kitS7 with the unit 1541d432 -> 0f294bee (mkr450h.py: no hold that a job on the GPU waits on).\n'
     '# What follows is kitS7\'s header.\n# kitS7 (tag wf450b)', 1),
    ('+ wf450 + wf450b"', '+ wf450 + wf450b + wf450c"', 1),
    ('src/libs/bc5LleAgc.cpp=ef4ade1e=1541d432 ', 'src/libs/bc5LleAgc.cpp=ef4ade1e=0f294bee ', 1),
])
conv('swap0448frs7.sh', [])
conv('undo0448frs7.sh', [])
