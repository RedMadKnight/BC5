#!/usr/bin/env python3
# bake 0448f (k) as an increment on the swapped (j) (tag rm448): the chain fkchain.sh is made from (j)'s f4chainF.sh
# (aedc03fa). Its base is the shared state after the (j) swap: the tree's own unit (0af37a7e) and videoOut (64dbbe93), no
# tree patch; the export's backend files with policy.cpp 85aa4072 -> 06922dd8 from kitK/be-changed/. The build relinks
# normal and lean on a private archive (box439b3.sh, as before); its own directories (f4 -> fk), so (j)'s are untouched.
#   mkfk.py <kitF/f4chainF.sh> <kitK/fkchain.sh>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'aedc03fa', 'not (j) f4chainF.sh aedc03fa'
s = raw.decode('utf-8')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('#!/usr/bin/env bash\n', '''#!/usr/bin/env bash
# BC5 exp 0448 (tag rm448), 2026-12-03: BUILD (k), an increment on the shared builds of the (j) swap (23:23:08; tree
# 6b8f5a1c, unit 0af37a7e, export direct.cpp 9feb714c, policy.cpp 85aa4072). The only change is the backend's policy.cpp
# (06922dd8, from kitK/be-changed/: BC5_0439_REL_DST_MEM on unless "0", the total at exit). No tree patch: the unit is
# the tree's own. The private build goes to d/priv448fk (raw-fk, fk), so (j)'s private build and its undo stay as they
# are. The kit directory F4448_KIT defaults to ~/bc5-work/exp0448/bake0448fk-kit (this kit's files). Made by mkfk.py
# from (j)'s f4chainF.sh; everything below is that chain with these inputs.
''')
rep('ROW=f4b; UX=0af37a7e; U0X=b2d352b5; VX=8397ec88;', 'ROW=fk; UX=0af37a7e; U0X=0af37a7e; VX=64dbbe93;')
rep('D=$X/f4b; E=$X/d/priv448fb; R=$X/raw-f4b; K4=${F4448_KIT:-$X/bake0448fb-kit}',
    'D=$X/fk; E=$X/d/priv448fk; R=$X/raw-fk; K4=${F4448_KIT:-$X/bake0448fk-kit}')
rep('unit-f4b.lock', 'unit-fk.lock', 2)
rep('grep -v "^x448f4b\\."', 'grep -v "^x448fk\\."')
rep('''[ "$(m8 "$K4/0008-bc5-bake0448f-c.patch" 2> /dev/null)" = 368f4f44 ] || stop "no kit in $K4 (0008-bc5-bake0448f-c.patch 368f4f44; F4448_KIT)"''',
    '''[ "$(m8 "$K4/be-changed/src/policy.cpp" 2> /dev/null)" = 06922dd8 ] || stop "no kit in $K4 (be-changed/src/policy.cpp 06922dd8; F4448_KIT)"''')
rep('(the shared tree after the 0448f swap, a741afe3)', '(the shared tree after the (j) swap)', 3)
rep('stop "the tree videoOut.cpp is $V0, not $VX (the 0448f swap, a741afe3)"', 'stop "the tree videoOut.cpp is $V0, not $VX (the (j) swap)"')
rep('TP="src/libs/bc5LleAgc.cpp=b2d352b5=0af37a7e src/graphics/presentation/videoOut.cpp=8397ec88=64dbbe93"',
    'TP="" # (k): no tree change; the unit and videoOut are the tree\'s own since the (j) swap')
rep('''( cd "$D/mk" && git -c core.autocrlf=false apply --whitespace=nowarn "$K4/0008-bc5-bake0448f-c.patch" ) > "$R/f4-prep.out" 2>&1 || { cat "$R/f4-prep.out"; stop "patch 0008 does not apply to the tree's files"; }
''', ''': > "$R/f4-prep.out" # (k): no tree patch
''')
rep('BC="src/direct.cpp=2fb13fe4=9feb714c src/policy.cpp=85aa4072=85aa4072 src/state_stack.cpp=9a6010af=9a6010af include/bc5/direct.hpp=5dcd5164=296772c3"',
    'BC="src/direct.cpp=9feb714c=9feb714c src/policy.cpp=85aa4072=06922dd8 src/state_stack.cpp=9a6010af=9a6010af include/bc5/direct.hpp=296772c3=296772c3"')
rep('bake 0448f (priv113 merged, tr448f); every other file of the kit is the tree\'s or the export\'s own',
    'bake (k): the unit is the tree\'s own; the backend\'s policy.cpp 85aa4072 -> 06922dd8, every other file the export\'s own')
rep('the candidate of bake 0448f (', 'the candidate of bake (k) (')
rep('(pins0448f.inc: NEW_N, NEW_L, NEW_A)', '(pins0448fk.inc: NEW_N, NEW_L, NEW_A)')
out = s.encode('utf-8')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
