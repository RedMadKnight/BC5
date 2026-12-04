#!/usr/bin/env python3
# bake 0448f kitS9 (tags gp450, cw450, ex448h; exp 0450): kitS8 (chain 320d66e0, pins 6ddee4d3) with the unit
# 0f294bee -> fbed7a8f (mkr450i.py: the submit gate as a pinned memfd import, no userptr BO, BC5_0448_GATE_PINNED;
# a catcher of a thread long inside the kernel submit, BC5_0448_CS_WCHAN, normal only; the exit drain waits for
# bc5-ring's passes after the last live job, BC5_0448_EXIT_QUEUED_DRAIN). Every name frs8 becomes frs9 (the private
# build d/priv448frs9, the kit ~/bc5-work/exp0448/bake0448frs9-kit, the unit x448frs9, the keep directory
# bake0448frs9), so kitS8's build and swap stay as they are. pthread.cpp, memory.cpp and the backend are kitS8's.
#   mkfrs9.py <kitS8 dir> <kitS9 dir (new)>
import hashlib, os, shutil, sys

S, D = sys.argv[1], sys.argv[2]
assert not os.path.exists(D), D + ' exists'


def m8b(b):
    return hashlib.md5(b).hexdigest()[:8]


want = {'frs8chain.sh': '320d66e0', 'pins0448frs8.inc': '6ddee4d3'}
for n, w in want.items():
    assert m8b(open(S + '/' + n, 'rb').read()) == w, (n, 'not ' + w)
shutil.copytree(S + '/be-changed', D + '/be-changed')
shutil.copytree(S + '/be-new', D + '/be-new')


def conv(name, edits):
    s = open(S + '/' + name, 'rb').read().decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name, a[:70], s.count(a))
        s = s.replace(a, b)
    s = s.replace('frs8', 'frs9')
    out = s.encode('utf-8')
    dst = D + '/' + name.replace('frs8', 'frs9')
    open(dst, 'wb').write(out)
    if name.endswith('.sh'):
        os.chmod(dst, 0o755)
    print(dst, m8b(out))


conv('frs8chain.sh', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0450 (tags gp450, cw450, ex448h), kitS9: kitS8 with the unit 0f294bee -> fbed7a8f from the kit\'s\n'
     '# new/ (mkr450i.py: pinned gate page, CS wchan catcher, exit drain after bc5-ring\'s passes). Names frs9. What\n# follows is kitS8\'s header.\n', 1),
    ('ROW=frs8; UX=0f294bee;', 'ROW=frs8; UX=fbed7a8f;', 1),
    ('[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 0f294bee ]', '[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = fbed7a8f ]', 1),
    ('(new/bc5LleAgc.cpp 0f294bee ', '(new/bc5LleAgc.cpp fbed7a8f ', 1),
    # boxf4448.sh's word check: the three new words are gained on purpose (check/kitwords.py; the top's box fix of 12-04)
    ('EXTRA_GAINED="BC5_0450_WRITER_FIRST ', 'EXTRA_GAINED="BC5_0448_CS_WCHAN BC5_0448_GATE_PINNED BC5_0448_EXIT_QUEUED_DRAIN BC5_0450_WRITER_FIRST ', 1),
])
conv('pins0448frs8.inc', [
    ('# kitS8 (tag wf450c)', '# kitS9 (tags gp450, cw450, ex448h): kitS8 with the unit 0f294bee -> fbed7a8f (mkr450i.py: pinned gate page,\n'
     '# CS wchan catcher, exit drain after bc5-ring\'s passes). What follows is kitS8\'s header.\n# kitS8 (tag wf450c)', 1),
    ('+ wf450c"', '+ wf450c + gp450 + cw450 + ex448h"', 1),
    ('src/libs/bc5LleAgc.cpp=ef4ade1e=0f294bee ', 'src/libs/bc5LleAgc.cpp=ef4ade1e=fbed7a8f ', 1),
])
conv('swap0448frs8.sh', [])
conv('undo0448frs8.sh', [])
