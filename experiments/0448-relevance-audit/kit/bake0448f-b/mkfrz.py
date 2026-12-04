#!/usr/bin/env python3
# bake 0448f kitRz (tags ta448, wt448), on the kitRy swap (2026-12-04 02:28:33: tree diff a9a71ee4, unit ef4ade1e,
# libAmpr.cpp 23d160b2, export direct.cpp e8fd65d8 and policy.cpp 4090d4b6, normal ef4146f7, lean 550a061e, archive
# 4e8e671f): two catchers for the first title's assertion, normal only, off by default (mktree448z.py). Four tree files
# change: src/kernel/pthread.cpp f1ff5b6e -> 0dd0a5c2, src/kernel/semaphore.cpp be766529 -> 2c116089,
# src/kernel/eventQueue.cpp 3c0b776d -> 47645937, src/loader/runtimeLinker.cpp d3541aed -> 764ffcd8. The unit, libAmpr.cpp
# and the export are the swap's own. The chain also copies semaphore.cpp and eventQueue.cpp (29 tree files) and builds
# them (EXTRA_KY). Made from kitRy's files, base moved to the kitRy swap; own names (fry -> frz, b448ry -> b448rz).
#   mkfrz.py <kitRy dir> <kitRz dir>
import hashlib, os, re, shutil, sys

R, C = sys.argv[1], sys.argv[2]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])fry(?=chain|[^A-Za-z]|$)')
KX = 'pthread.cpp=0dd0a5c2 semaphore.cpp=2c116089 eventQueue.cpp=47645937 runtimeLinker.cpp=764ffcd8'


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('frz', s).replace('b448ry', 'b448rz')
    out = s.encode('utf-8')
    name_out = TAG.sub('frz', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frychain.sh', '866d6ab2', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0448 (tags ta448, wt448), kitRz: on the kitRy swap (tree diff a9a71ee4, unit ef4ade1e, export direct.cpp\n'
     '# e8fd65d8); four tree files from the kit\'s new/ (pthread, semaphore, eventQueue, runtimeLinker: the catchers).\n', 1),
    ('UX=ef4ade1e; U0X=ddff9b6c;', 'UX=ef4ade1e; U0X=ef4ade1e;', 1),
    ('(the shared tree after the kitRw swap)', '(the shared tree after the kitRy swap)', 3),
    ('not $VX (the kitRw swap)', 'not $VX (the kitRy swap)', 1),
    ('         src/kernel/memory.cpp src/loader/runtimeLinker.cpp src/common/hostException.cpp \\\n',
     '         src/kernel/memory.cpp src/loader/runtimeLinker.cpp src/common/hostException.cpp src/kernel/semaphore.cpp src/kernel/eventQueue.cpp \\\n', 1),
    ('cp "$K4/new/libAmpr.cpp" "$D/new/libAmpr.cpp" || stop "copy the kit\'s libAmpr.cpp" # (r): sr448\n',
     'cp "$K4/new/libAmpr.cpp" "$D/new/libAmpr.cpp" || stop "copy the kit\'s libAmpr.cpp" # (r): sr448\n'
     'for p in ' + KX + '; do f=${p%%=*}; [ "$(m8 "$K4/new/$f")" = "${p##*=}" ] && cp "$K4/new/$f" "$D/new/$f" || stop "the kit\'s new/$f is not ${p##*=}"; done # kitRz: ta448, wt448\n', 1),
    ('[ "$(ls -1 "$D/new" | wc -l)" = 27 ] || stop "the kit\'s tree files are not 27', '[ "$(ls -1 "$D/new" | wc -l)" = 29 ] || stop "the kit\'s tree files are not 29', 1),
    ('BC="src/direct.cpp=5d128188=e8fd65d8 ', 'BC="src/direct.cpp=e8fd65d8=e8fd65d8 ', 1),
    ('EXTRA_KY="src/kernel/memory.cpp src/loader/runtimeLinker.cpp src/common/hostException.cpp ', 'EXTRA_KY="src/kernel/memory.cpp src/loader/runtimeLinker.cpp src/common/hostException.cpp src/kernel/semaphore.cpp src/kernel/eventQueue.cpp ', 1),
    ('EXTRA_GAINED="BC5_0448_SUBMIT_GATE ', 'EXTRA_GAINED="BC5_0448_TITLE_ASSERT BC5_0448_WAIT_TRACE BC5_0448_SUBMIT_GATE ', 1),
])
conv('pins0448fry.inc', 'd2352a29', [
    ('# kitRx (tag ex448f) on the kitRw swap', '# kitRz (tags ta448, wt448) on the kitRy swap (2026-12-04 02:28:33): four tree files change (the catchers); the unit,\n'
     '# libAmpr.cpp and the export are the swap\'s own. What follows is the earlier header.\n# kitRx (tag ex448f) on the kitRw swap', 1),
    ('+ sg448 + st448"', '+ sg448 + st448 + ta448 + wt448"', 1),
    ('OLD_T=5964c74b;', 'OLD_T=a9a71ee4;', 1),
    ('OLD_D=5d128188', 'OLD_D=e8fd65d8', 1),
    ('TREE_PINS="src/libs/bc5LleAgc.cpp=ddff9b6c=ef4ade1e"', 'TREE_PINS="src/kernel/pthread.cpp=f1ff5b6e=0dd0a5c2 src/kernel/semaphore.cpp=be766529=2c116089 src/kernel/eventQueue.cpp=3c0b776d=47645937 src/loader/runtimeLinker.cpp=d3541aed=764ffcd8"', 1),
    ('BE_CHANGED="src/direct.cpp=5d128188=e8fd65d8"', 'BE_CHANGED=""', 1),
    ('OLD_N=4cb3efbb; OLD_L=8ce0a7d8; OLD_A=0476cf78', 'OLD_N=ef4146f7; OLD_L=550a061e; OLD_A=4e8e671f', 1),
])
conv('swap0448fry.sh', '7cf53dce', [
    ('(the kitRw swap)"\n', '(the kitRy swap)"\n', 2),
    ('(to the kitRw swap); kitRw\'s own undo only after it', '(to the kitRy swap); kitRy\'s own undo only after it', 1),
])
conv('undo0448fry.sh', '95ad4857', [('say "restored the kitRw swap: ', 'say "restored the kitRy swap: ', 1)])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
