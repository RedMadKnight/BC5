#!/usr/bin/env python3
# bake 0448f (m) = (l) + dm448 (backend direct.cpp 9feb714c -> 22ad1138, mkm448.py), on the shared (k) (2026-12-03 00:50:44;
# (l) was built and run, not swapped). Makes kitM's fmchain.sh from kitL's flchain.sh (f6432fd7) and swap0448fm.sh /
# undo0448fm.sh from kitL's pair (bbb5625a / e403903f): own directories (fm, raw-fm, priv448fm, bake0448fm), the backend's
# direct.cpp in BE_CHANGED, the unit as in (l).
#   mkfm.py <kitL dir> <kitM dir>
import hashlib, sys

L, M = sys.argv[1], sys.argv[2]


def conv(src, dst, want, edits, renames):
    raw = open(src, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (src, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b in edits:
        assert s.count(a) == 1, (src, a[:70], s.count(a))
        s = s.replace(a, b)
    for a, b in renames:
        s = s.replace(a, b)
    out = s.encode('utf-8')
    open(dst, 'wb').write(out)
    print(dst, hashlib.md5(out).hexdigest()[:8])


conv(L + '/flchain.sh', M + '/fmchain.sh', 'f6432fd7', [
    ('#!/usr/bin/env bash\n', '''#!/usr/bin/env bash
# BC5 exp 0448 (tags fz448, mg448, dm448), 2026-12-03: BUILD (m) = (l) + dm448 (the backend's direct.cpp 9feb714c ->
# 22ad1138 from kitM/be-changed/: in mode 4 kept unmaps are issued when no job is in flight, within 64 MiB and 2 s).
# Same base as (l): the shared (k). Private build in d/priv448fm (raw-fm, fm); kit ~/bc5-work/exp0448/bake0448fm-kit,
# its new/bc5LleAgc.cpp made on the box by mkl448.py as for (l). Made by mkfm.py from (l)'s flchain.sh.
'''),
    ('ROW=fl;', 'ROW=fm;'),
    ('D=$X/fl; E=$X/d/priv448fl; R=$X/raw-fl; K4=${F4448_KIT:-$X/bake0448fl-kit}', 'D=$X/fm; E=$X/d/priv448fm; R=$X/raw-fm; K4=${F4448_KIT:-$X/bake0448fm-kit}'),
    ('''[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 39fb0597 ] || stop "no kit in $K4 (new/bc5LleAgc.cpp 39fb0597; F4448_KIT)"''',
     '''[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 39fb0597 ] && [ "$(m8 "$K4/be-changed/src/direct.cpp" 2> /dev/null)" = 22ad1138 ] || stop "no kit in $K4 (new/bc5LleAgc.cpp 39fb0597, be-changed/src/direct.cpp 22ad1138; F4448_KIT)"'''),
    ('src/direct.cpp=9feb714c=9feb714c', 'src/direct.cpp=9feb714c=22ad1138'),
    ('EXTRA_GAINED="BC5_0448_FORCE_COVERED ', 'EXTRA_GAINED="BC5_0448_DROP_BUSY BC5_0448_FORCE_COVERED '),
    ("bake (l): the unit from the kit (fz448, mg448); every other file the tree's or the export's own",
     "bake (m): the unit from the kit (fz448, mg448), the backend's direct.cpp (dm448); every other file the tree's or the export's own"),
    ('the candidate of bake (l) (', 'the candidate of bake (m) ('),
    ('(pins0448fl.inc: NEW_N, NEW_L, NEW_A)', '(pins0448fm.inc: NEW_N, NEW_L, NEW_A)'),
], [('unit-fl.lock', 'unit-fm.lock'), ('"^x448fl\\."', '"^x448fm\\."')])

conv(L + '/swap0448fl.sh', M + '/swap0448fm.sh', 'bbb5625a', [
    ('''# BC5 exp 0448, bake 0448fl (tags fz448, mg448): the swap of the shared builds from (k) to (l). Only on the top session's
# word. (l) changes one tree file, the unit src/libs/bc5LleAgc.cpp (0af37a7e -> 39fb0597, from new/). The export's
# direct.cpp is checked, never written. Puts in the shared places:''', '''# BC5 exp 0448, bake 0448fm (tags fz448, mg448, dm448): the swap of the shared builds from (k) to (m). Only on the top
# session's word. (m) changes the unit src/libs/bc5LleAgc.cpp (0af37a7e -> 39fb0597, from new/) and the export's
# src/direct.cpp (9feb714c -> 22ad1138, BE_CHANGED). Puts in the shared places:'''),
    ('''#   the shared backend export   the files of BE_CHANGED replaced from be-changed/ (none in (l)), the old ones kept''',
     '''#   the shared backend export   the files of BE_CHANGED replaced from be-changed/ (direct.cpp in (m)), the old ones kept'''),
    ('''    [ "$(m8 "$E/src/direct.cpp")" = $OLD_D ] || back "the export's direct.cpp is not $OLD_D"
''', ''),
], [('0448fl', '0448fm'), ('b448l', 'b448m')])

conv(L + '/undo0448fl.sh', M + '/undo0448fm.sh', 'e403903f', [
    ('# BC5 exp 0448, bake 0448fl: undo, back to the (k) swap.', '# BC5 exp 0448, bake 0448fm: undo, back to the (k) swap.'),
], [('0448fl', '0448fm')])
