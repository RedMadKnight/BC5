#!/usr/bin/env python3
# bake 0448f kitS5 (tag pg450; exp 0450): kitS4 (chain 794c1884, pins 73861640) with the unit a732714d -> 0980509b
# (mkr450e.py: an acb part starts at its first packet, no queue-state prefix of program 0, a part out of step is not
# tracked; BC5_0450_PART_GUARD). Every name frs4 becomes frs5 (the private build d/priv448frs5, the kit
# ~/bc5-work/exp0448/bake0448frs5-kit, the unit x448frs5, the keep directory bake0448frs5), so kitS4's build and swap
# stay as they are. pthread.cpp, memory.cpp and the backend are kitS4's.
#   mkfrs5.py <kitS4 dir> <kitS5 dir (new)>
import hashlib, os, shutil, sys

S, D = sys.argv[1], sys.argv[2]
assert not os.path.exists(D), D + ' exists'


def m8b(b):
    return hashlib.md5(b).hexdigest()[:8]


want = {'frs4chain.sh': '794c1884', 'pins0448frs4.inc': '73861640'}
for n, w in want.items():
    assert m8b(open(S + '/' + n, 'rb').read()) == w, (n, 'not ' + w)
shutil.copytree(S + '/be-changed', D + '/be-changed')
shutil.copytree(S + '/be-new', D + '/be-new')


def conv(name, edits):
    s = open(S + '/' + name, 'rb').read().decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name, a[:70], s.count(a))
        s = s.replace(a, b)
    s = s.replace('frs4', 'frs5')
    out = s.encode('utf-8')
    dst = D + '/' + name.replace('frs4', 'frs5')
    open(dst, 'wb').write(out)
    if name.endswith('.sh'):
        os.chmod(dst, 0o755)
    print(dst, m8b(out))


conv('frs4chain.sh', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0450 (tag pg450), kitS5: kitS4 with the unit a732714d -> 0980509b from the kit\'s new/ (mkr450e.py: an acb\n'
     '# part starts at its first packet, no queue-state prefix of program 0; BC5_0450_PART_GUARD). Names frs5. What follows\n'
     '# is kitS4\'s header.\n', 1),
    ('ROW=frs4; UX=a732714d;', 'ROW=frs4; UX=0980509b;', 1),
    ('[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = a732714d ]', '[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 0980509b ]', 1),
    ('(new/bc5LleAgc.cpp a732714d ', '(new/bc5LleAgc.cpp 0980509b ', 1),
    ('EXTRA_GAINED="BC5_0450_MUTEX_FIFO ', 'EXTRA_GAINED="BC5_0450_PART_GUARD BC5_0450_MUTEX_FIFO ', 1),
])
conv('pins0448frs4.inc', [
    ('# kitS4 (tag mx450)', '# kitS5 (tag pg450): kitS4 with the unit a732714d -> 0980509b (mkr450e.py: BC5_0450_PART_GUARD). What follows is\n'
     '# kitS4\'s header.\n# kitS4 (tag mx450)', 1),
    ('+ mx450 + rd450off"', '+ mx450 + rd450off + pg450"', 1),
    ('src/libs/bc5LleAgc.cpp=ef4ade1e=a732714d ', 'src/libs/bc5LleAgc.cpp=ef4ade1e=0980509b ', 1),
])
conv('swap0448frs4.sh', [])
conv('undo0448frs4.sh', [])
