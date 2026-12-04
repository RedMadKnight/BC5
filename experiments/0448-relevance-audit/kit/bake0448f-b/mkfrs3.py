#!/usr/bin/env python3
# bake 0448f kitS3 (tags sm448, fr448; with kitS2's xp448, kitS0's ex448g, kitRz's ta448 and wt448), on the kitRy swap
# (2026-12-04 02:28:33: tree diff a9a71ee4, unit ef4ade1e, export direct.cpp e8fd65d8).
# kitS2 plus: the unit b23fb4cc -> de40ed83 by mkr448s3.py (fr448: a catcher for sceKernelReleaseFlexibleMemory,
# BC5_0448_FLEX_LOG=1, normal only) and kitRz's semaphore.cpp 2c116089 -> 032ead45 by mksm448.py (sm448: a signal stops at
# the first waiter that needs more than is left, BC5_0448_SEMA_HEAD, on unless "0") and the tree's eventFlag.cpp 422b0857 ->
# 3399e000 by mkef448.py (ef448: Set decides each waiter at set time, in queue order, BC5_0448_EVF_SETTIME, on unless "0";
# a sixth tree file: the chain copies 30). Made from kitS2's files; own names
# (frs2 -> frs3, b448s2 -> b448s3).
#   mkfrs3.py <kitS2 dir> <kitS3 dir>
import hashlib, os, re, shutil, sys

R, C = sys.argv[1], sys.argv[2]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])frs2(?=chain|[^A-Za-z0-9]|$)')


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('frs3', s).replace('b448s2', 'b448s3')
    out = s.encode('utf-8')
    name_out = TAG.sub('frs3', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frs2chain.sh', '036a879c', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0448 (tags sm448, fr448, ef448), kitS3: kitS2 with the unit b23fb4cc -> de40ed83 (fr448, the flexible\n'
     '# release catcher), semaphore.cpp 2c116089 -> 032ead45 (sm448, BC5_0448_SEMA_HEAD) and eventFlag.cpp 422b0857 ->\n'
     '# 3399e000 (ef448, BC5_0448_EVF_SETTIME); on the kitRy swap. What follows is kitS2\'s header.\n', 1),
    ('UX=b23fb4cc;', 'UX=de40ed83;', 1),
    ('[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = b23fb4cc ]', '[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = de40ed83 ]', 1),
    ('(new/bc5LleAgc.cpp b23fb4cc and', '(new/bc5LleAgc.cpp de40ed83 and', 1),
    ('semaphore.cpp=2c116089 ', 'semaphore.cpp=032ead45 eventFlag.cpp=3399e000 ', 1),
    ('src/kernel/semaphore.cpp src/kernel/eventQueue.cpp ', 'src/kernel/semaphore.cpp src/kernel/eventQueue.cpp src/kernel/eventFlag.cpp ', 2),
    ('[ "$(ls -1 "$D/new" | wc -l)" = 29 ] || stop "the kit\'s tree files are not 29 ', '[ "$(ls -1 "$D/new" | wc -l)" = 30 ] || stop "the kit\'s tree files are not 30 ', 1),
    ('EXTRA_GAINED="BC5_0448_XQ_PRESET ', 'EXTRA_GAINED="BC5_0448_EVF_SETTIME BC5_0448_SEMA_HEAD BC5_0448_FLEX_LOG BC5_0448_XQ_PRESET ', 1),
])
conv('pins0448frs2.inc', '508b959d', [
    ('# kitS2 (tag xp448) on the kitRy swap', '# kitS3 (tags sm448, fr448, ef448) on the kitRy swap: kitS2 with the unit b23fb4cc -> de40ed83 (mkr448s3.py),\n'
     '# semaphore.cpp 2c116089 -> 032ead45 (mksm448.py) and eventFlag.cpp 422b0857 -> 3399e000 (mkef448.py). What follows\n'
     '# is the earlier header.\n# kitS2 (tag xp448) on the kitRy swap', 1),
    ('+ xp448"', '+ xp448 + sm448 + fr448 + ef448"', 1),
    ('src/libs/bc5LleAgc.cpp=ef4ade1e=b23fb4cc ', 'src/libs/bc5LleAgc.cpp=ef4ade1e=de40ed83 ', 1),
    ('src/kernel/semaphore.cpp=be766529=2c116089 ', 'src/kernel/semaphore.cpp=be766529=032ead45 src/kernel/eventFlag.cpp=422b0857=3399e000 ', 1),
])
conv('swap0448frs2.sh', 'b036bf38', [])
conv('undo0448frs2.sh', '6fc3aabd', [])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
