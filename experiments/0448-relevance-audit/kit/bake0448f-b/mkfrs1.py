#!/usr/bin/env python3
# bake 0448f kitS1 (tag va448h, with kitS0's ex448g and kitRz's ta448 and wt448), on the kitRy swap (2026-12-04 02:28:33:
# tree diff a9a71ee4, unit ef4ade1e, export direct.cpp e8fd65d8, normal ef4146f7, lean 550a061e, archive 4e8e671f).
# kitS0 plus one backend change: direct.cpp e8fd65d8 -> 4fbc910e by mkbe448s1.py (BC5_0448_VA_HOLD, on unless "0": the
# kept unmaps go to the kernel only at a submit with no job of the VM in flight). Made from kitS0's files; own names
# (frs0 -> frs1, b448s0 -> b448s1).
#   mkfrs1.py <kitS0 dir> <kitS1 dir> <direct.cpp 4fbc910e>
import hashlib, os, re, shutil, sys

R, C, DIRECT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])frs0(?=chain|[^A-Za-z0-9]|$)')


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('frs1', s).replace('b448s0', 'b448s1')
    out = s.encode('utf-8')
    name_out = TAG.sub('frs1', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frs0chain.sh', '9c6ff0eb', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0448 (tag va448h), kitS1: kitS0 plus the backend\'s direct.cpp 4fbc910e (kept unmaps go only at a\n'
     '# submit with no job of the VM in flight, BC5_0448_VA_HOLD); on the kitRy swap. What follows is kitS0\'s header.\n', 1),
    ('BC="src/direct.cpp=e8fd65d8=e8fd65d8 ', 'BC="src/direct.cpp=e8fd65d8=4fbc910e ', 1),
    ('EXTRA_GAINED="BC5_0448_WALK_RAW ', 'EXTRA_GAINED="BC5_0448_VA_HOLD BC5_0448_WALK_RAW ', 1),
])
conv('pins0448frs0.inc', '5e84092e', [
    ('# kitS0 (tag ex448g) on the kitRy swap', '# kitS1 (tag va448h) on the kitRy swap: kitS0 plus the export\'s direct.cpp e8fd65d8 -> 4fbc910e (mkbe448s1.py).\n'
     '# What follows is the earlier header.\n# kitS0 (tag ex448g) on the kitRy swap', 1),
    ('+ ex448g"', '+ ex448g + va448h"', 1),
    ('BE_CHANGED=""', 'BE_CHANGED="src/direct.cpp=e8fd65d8=4fbc910e"', 1),
])
conv('swap0448frs0.sh', '2887c05b', [])
conv('undo0448frs0.sh', 'b58188e5', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
raw = open(DIRECT, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '4fbc910e', 'not direct.cpp 4fbc910e'
open(C + '/be-changed/src/direct.cpp', 'wb').write(raw)
print(C + '/be-changed/src/direct.cpp 4fbc910e')
