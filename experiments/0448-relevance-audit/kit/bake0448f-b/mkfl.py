#!/usr/bin/env python3
# bake 0448f (l) (tags fz448, mg448), an increment on the swapped (k): the chain flchain.sh is made from (k)'s fkchain.sh
# (202d4556). Its base is the shared state after the (k) swap (tree unit 0af37a7e, export policy.cpp 06922dd8); the one
# change is the unit, bc5LleAgc.cpp 0af37a7e -> 39fb0597, taken from kitL/new/ (made by mkl448.py). Own directories
# (fk -> fl), so (k)'s private build and its undo stay as they are.
#   mkfl.py <kitK/fkchain.sh> <kitL/flchain.sh>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '202d4556', 'not (k) fkchain.sh 202d4556'
s = raw.decode('utf-8')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('#!/usr/bin/env bash\n', '''#!/usr/bin/env bash
# BC5 exp 0448 (tags fz448, mg448), 2026-12-03: BUILD (l), an increment on the shared builds of the (k) swap (00:50:44;
# tree unit 0af37a7e, export policy.cpp 06922dd8, normal b6edb8c1, lean 0546b34d, archive 94c6b49c). The only change is
# the unit bc5LleAgc.cpp (0af37a7e -> 39fb0597, kitL/new/: no forced pass for mapped chunks, no BO merge while busy).
# The backend is the export's own. Private build in d/priv448fl (raw-fl, fl); kit ~/bc5-work/exp0448/bake0448fl-kit.
# Made by mkfl.py from (k)'s fkchain.sh, itself (j)'s f4chainF.sh with other inputs; everything below is that chain.
''')
rep('ROW=fk; UX=0af37a7e; U0X=0af37a7e;', 'ROW=fl; UX=39fb0597; U0X=0af37a7e;')
rep('D=$X/fk; E=$X/d/priv448fk; R=$X/raw-fk; K4=${F4448_KIT:-$X/bake0448fk-kit}',
    'D=$X/fl; E=$X/d/priv448fl; R=$X/raw-fl; K4=${F4448_KIT:-$X/bake0448fl-kit}')
rep('unit-fk.lock', 'unit-fl.lock', 2)
rep('grep -v "^x448fk\\."', 'grep -v "^x448fl\\."')
rep('''[ "$(m8 "$K4/be-changed/src/policy.cpp" 2> /dev/null)" = 06922dd8 ] || stop "no kit in $K4 (be-changed/src/policy.cpp 06922dd8; F4448_KIT)"''',
    '''[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 39fb0597 ] || stop "no kit in $K4 (new/bc5LleAgc.cpp 39fb0597; F4448_KIT)"''')
rep('(the shared tree after the (j) swap)', '(the shared tree after the (k) swap)', 3)
rep('stop "the tree videoOut.cpp is $V0, not $VX (the (j) swap)"', 'stop "the tree videoOut.cpp is $V0, not $VX (the (k) swap)"')
rep(''': > "$R/f4-prep.out" # (k): no tree patch
''', ''': > "$R/f4-prep.out" # no tree patch
cp "$K4/new/bc5LleAgc.cpp" "$D/new/bc5LleAgc.cpp" || stop "copy the kit's unit" # (l): the unit from the kit
''')
rep('src/policy.cpp=85aa4072=06922dd8', 'src/policy.cpp=06922dd8=06922dd8')
rep("bake (k): the unit is the tree's own; the backend's policy.cpp 85aa4072 -> 06922dd8, every other file the export's own",
    "bake (l): the unit from the kit (fz448, mg448); every other file the tree's or the export's own")
rep('EXTRA_GAINED="BC5_0448_CQ_ONE ', 'EXTRA_GAINED="BC5_0448_FORCE_COVERED BC5_0448_MERGE_BUSY BC5_0448_CQ_ONE ')  # (l)'s two words
rep('the candidate of bake (k) (', 'the candidate of bake (l) (')
rep('(pins0448fk.inc: NEW_N, NEW_L, NEW_A)', '(pins0448fl.inc: NEW_N, NEW_L, NEW_A)')
out = s.encode('utf-8')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
