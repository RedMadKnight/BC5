#!/usr/bin/env python3
# bake 0448f kitRy (tags sg448, st448), on the kitRw swap like kitRx: kitRx with the unit ef4ade1e (mkr448y.py: the
# submit gate and the slot-trace catcher) and the backend's direct.cpp e8fd65d8 (mkbe448y.py: a prologue's memory waits
# on a short BO list). The words gained: BC5_0448_SUBMIT_GATE, BC5_0448_SLOT_TRACE. Own names (frx -> fry,
# b448rx -> b448ry); the tag is replaced only where it stands as a tag.
#   mkfry.py <kitRx dir> <kitRy dir> <direct.cpp e8fd65d8>
import hashlib, os, re, shutil, sys

R, C, BE = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])frx(?=chain|[^A-Za-z]|$)')


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('fry', s).replace('b448rx', 'b448ry')
    out = s.encode('utf-8')
    name_out = TAG.sub('fry', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frxchain.sh', '7f73f4e2', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0448 (tags sg448, st448), kitRy: kitRx plus the submit gate and the slot trace (unit ef4ade1e, direct.cpp\n'
     '# e8fd65d8), on the kitRw swap.\n', 1),
    ('UX=789b13db;', 'UX=ef4ade1e;', 1),
    ('[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 789b13db ]', '[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = ef4ade1e ]', 1),
    ('(new/bc5LleAgc.cpp 789b13db and', '(new/bc5LleAgc.cpp ef4ade1e and', 1),
    ('BC="src/direct.cpp=5d128188=5d128188 ', 'BC="src/direct.cpp=5d128188=e8fd65d8 ', 1),
    ('EXTRA_GAINED="BC5_0448_EXIT_QUEUED ', 'EXTRA_GAINED="BC5_0448_SUBMIT_GATE BC5_0448_SLOT_TRACE BC5_0448_EXIT_QUEUED ', 1),
])
conv('pins0448frx.inc', '95ea7cb1', [
    ('+ rl448w + ex448f"', '+ rl448w + ex448f + sg448 + st448"', 1),
    ('TREE_PINS="src/libs/bc5LleAgc.cpp=ddff9b6c=789b13db"', 'TREE_PINS="src/libs/bc5LleAgc.cpp=ddff9b6c=ef4ade1e"', 1),
    ('BE_CHANGED=""', 'BE_CHANGED="src/direct.cpp=5d128188=e8fd65d8"', 1),
])
conv('swap0448frx.sh', '01a3ffb7', [])
conv('undo0448frx.sh', 'f9abf71c', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
be = open(BE, 'rb').read()
assert hashlib.md5(be).hexdigest()[:8] == 'e8fd65d8', 'not direct.cpp e8fd65d8'
open(C + '/be-changed/src/direct.cpp', 'wb').write(be)
print(C + '/be-changed/src/direct.cpp', hashlib.md5(be).hexdigest()[:8])
