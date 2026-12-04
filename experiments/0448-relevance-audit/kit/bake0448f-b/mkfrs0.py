#!/usr/bin/env python3
# bake 0448f kitS0 (tag ex448g, with kitRz's ta448 and wt448), on the kitRy swap (2026-12-04 02:28:33: tree diff
# a9a71ee4, unit ef4ade1e, export direct.cpp e8fd65d8, normal ef4146f7, lean 550a061e, archive 4e8e671f). The unit
# changes by mkr448s0.py (ef4ade1e -> 15924f6a: the exit teardown's walk without the "above" skip, BC5_0448_WALK_RAW,
# on unless "0"); the four tree files of kitRz come along unchanged (the catchers, off by default). Made from kitRz's
# files; own names (frz -> frs0, b448rz -> b448s0).
#   mkfrs0.py <kitRz dir> <kitS0 dir>
import hashlib, os, re, shutil, sys

R, C = sys.argv[1], sys.argv[2]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])frz(?=chain|[^A-Za-z]|$)')


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('frs0', s).replace('b448rz', 'b448s0')
    out = s.encode('utf-8')
    name_out = TAG.sub('frs0', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frzchain.sh', '6dbaf6e2', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0448 (tag ex448g), kitS0: kitRz plus the unit 15924f6a (the walk without the "above" skip,\n'
     '# BC5_0448_WALK_RAW); on the kitRy swap (unit ef4ade1e). What follows is kitRz\'s header.\n', 1),
    ('UX=ef4ade1e; U0X=ef4ade1e;', 'UX=15924f6a; U0X=ef4ade1e;', 1),
    ('[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = ef4ade1e ]', '[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 15924f6a ]', 1),
    ('(new/bc5LleAgc.cpp ef4ade1e and', '(new/bc5LleAgc.cpp 15924f6a and', 1),
    ('EXTRA_GAINED="BC5_0448_TITLE_ASSERT ', 'EXTRA_GAINED="BC5_0448_WALK_RAW BC5_0448_TITLE_ASSERT ', 1),
])
conv('pins0448frz.inc', '5a1c1061', [
    ('# kitRz (tags ta448, wt448) on the kitRy swap', '# kitS0 (tag ex448g) on the kitRy swap: the unit ef4ade1e -> 15924f6a (mkr448s0.py) and kitRz\'s four tree files.\n'
     '# What follows is the earlier header.\n# kitRz (tags ta448, wt448) on the kitRy swap', 1),
    ('+ ta448 + wt448"', '+ ta448 + wt448 + ex448g"', 1),
    ('TREE_PINS="src/kernel/pthread.cpp=', 'TREE_PINS="src/libs/bc5LleAgc.cpp=ef4ade1e=15924f6a src/kernel/pthread.cpp=', 1),
])
conv('swap0448frz.sh', 'b0f3f4da', [])
conv('undo0448frz.sh', '2fbed749', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
