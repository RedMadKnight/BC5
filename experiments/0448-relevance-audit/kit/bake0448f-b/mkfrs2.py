#!/usr/bin/env python3
# bake 0448f kitS2 (tag xp448, with kitS0's ex448g and kitRz's ta448 and wt448), on the kitRy swap (2026-12-04 02:28:33:
# tree diff a9a71ee4, unit ef4ade1e, export direct.cpp e8fd65d8, normal ef4146f7, lean 550a061e, archive 4e8e671f).
# kitS0 plus one unit change: 15924f6a -> b23fb4cc by mkr448s2.py (BC5_0448_XQ_PRESET, on unless "0": F3 restored, keyed
# on the writer's own releases of 0). No backend change (kitS1's VA_HOLD is not in it). Made from kitS0's files; own
# names (frs0 -> frs2, b448s0 -> b448s2).
#   mkfrs2.py <kitS0 dir> <kitS2 dir>
import hashlib, os, re, shutil, sys

R, C = sys.argv[1], sys.argv[2]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])frs0(?=chain|[^A-Za-z0-9]|$)')


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('frs2', s).replace('b448s0', 'b448s2')
    out = s.encode('utf-8')
    name_out = TAG.sub('frs2', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frs0chain.sh', '9c6ff0eb', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0448 (tag xp448), kitS2: kitS0 with the unit 15924f6a -> b23fb4cc (F3 restored, keyed on the\n'
     '# writer\'s own releases of 0, BC5_0448_XQ_PRESET); on the kitRy swap. What follows is kitS0\'s header.\n', 1),
    ('UX=15924f6a;', 'UX=b23fb4cc;', 1),
    ('[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 15924f6a ]', '[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = b23fb4cc ]', 1),
    ('(new/bc5LleAgc.cpp 15924f6a and', '(new/bc5LleAgc.cpp b23fb4cc and', 1),
    ('EXTRA_GAINED="BC5_0448_WALK_RAW ', 'EXTRA_GAINED="BC5_0448_XQ_PRESET BC5_0448_WALK_RAW ', 1),
])
conv('pins0448frs0.inc', '5e84092e', [
    ('# kitS0 (tag ex448g) on the kitRy swap', '# kitS2 (tag xp448) on the kitRy swap: kitS0 with the unit 15924f6a -> b23fb4cc (mkr448s2.py).\n'
     '# What follows is the earlier header.\n# kitS0 (tag ex448g) on the kitRy swap', 1),
    ('+ ex448g"', '+ ex448g + xp448"', 1),
    ('src/libs/bc5LleAgc.cpp=ef4ade1e=15924f6a ', 'src/libs/bc5LleAgc.cpp=ef4ade1e=b23fb4cc ', 1),
])
conv('swap0448frs0.sh', '2887c05b', [])
conv('undo0448frs0.sh', 'b58188e5', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
