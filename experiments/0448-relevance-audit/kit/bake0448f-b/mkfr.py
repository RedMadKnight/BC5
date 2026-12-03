#!/usr/bin/env python3
# bake 0448f (r) = (l) + pl448r1 + sr448 + the catcher (th448, rs448), on the shared (k) (2026-12-03 00:50:44; (l) built and
# run, not swapped). Makes kitR's frchain.sh from kitL's flchain.sh (f6432fd7) and swap0448fr.sh / undo0448fr.sh from
# kitL's pair (bbb5625a / e403903f): own directories (fr, raw-fr, priv448fr, bake0448fr); two tree files from new/ (the
# unit, made by mkl448.py then mkr448.py unit; libAmpr.cpp, made by mkr448.py ampr from the tree's own), the export as (k).
#   mkfr.py <kitL dir> <kitR dir>
import hashlib, sys

L, R = sys.argv[1], sys.argv[2]


def conv(src, dst, want, edits, renames, post=()):
    raw = open(src, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (src, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b in edits:
        assert s.count(a) == 1, (src, a[:70], s.count(a))
        s = s.replace(a, b)
    for a, b in renames:
        s = s.replace(a, b)
    for a, b in post:
        assert s.count(a) == 1, (dst, a[:70], s.count(a))
        s = s.replace(a, b)
    out = s.encode('utf-8')
    open(dst, 'wb').write(out)
    print(dst, hashlib.md5(out).hexdigest()[:8])


conv(L + '/flchain.sh', R + '/frchain.sh', 'f6432fd7', [
    ('#!/usr/bin/env bash\n', '''#!/usr/bin/env bash
# BC5 exp 0448 (tags fz448, mg448, pl448r1, sr448, th448, rs448), 2026-12-03: BUILD (r) = (l) + r1 (pl439's done marks from
# the kernel's fences) + r3 (a short APR read is an error unless at the end of the file) + the catcher (thread stacks in
# quick.txt, reservation ages in heads.txt). Base: the shared (k). Two tree files from the kit's new/: the unit 530aaee6 and
# libAmpr.cpp (made on the box from the tree's own by mkr448.py ampr). Private build in d/priv448fr (raw-fr, fr); kit
# ~/bc5-work/exp0448/bake0448fr-kit. Made by mkfr.py from (l)'s flchain.sh.
'''),
    ('ROW=fl; UX=39fb0597;', 'ROW=fr; UX=530aaee6;'),
    ('D=$X/fl; E=$X/d/priv448fl; R=$X/raw-fl; K4=${F4448_KIT:-$X/bake0448fl-kit}', 'D=$X/fr; E=$X/d/priv448fr; R=$X/raw-fr; K4=${F4448_KIT:-$X/bake0448fr-kit}'),
    ('''[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 39fb0597 ] || stop "no kit in $K4 (new/bc5LleAgc.cpp 39fb0597; F4448_KIT)"''',
     '''[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 530aaee6 ] && grep -q 'tag sr448' "$K4/new/libAmpr.cpp" 2> /dev/null || stop "no kit in $K4 (new/bc5LleAgc.cpp 530aaee6 and new/libAmpr.cpp with sr448; F4448_KIT)"'''),
    ('''cp "$K4/new/bc5LleAgc.cpp" "$D/new/bc5LleAgc.cpp" || stop "copy the kit's unit" # (l): the unit from the kit
''', '''cp "$K4/new/bc5LleAgc.cpp" "$D/new/bc5LleAgc.cpp" || stop "copy the kit's unit" # (l), (r): the unit from the kit
cp "$K4/new/libAmpr.cpp" "$D/new/libAmpr.cpp" || stop "copy the kit's libAmpr.cpp" # (r): sr448
'''),
    ('EXTRA_GAINED="BC5_0448_FORCE_COVERED ', 'EXTRA_GAINED="BC5_0448_INFLIGHT_CAP BC5_0448_PL_REAP BC5_0448_SHORT_READ BC5_0448_FORCE_COVERED '),
    ("bake (l): the unit from the kit (fz448, mg448); every other file the tree's or the export's own",
     "bake (r): the unit and libAmpr.cpp from the kit (fz448, mg448, pl448r1, sr448, th448, rs448); every other file the tree's or the export's own"),
    ('the candidate of bake (l) (', 'the candidate of bake (r) ('),
    ('(pins0448fl.inc: NEW_N, NEW_L, NEW_A)', '(pins0448fr.inc: NEW_N, NEW_L, NEW_A)'),
], [('unit-fl.lock', 'unit-fr.lock'), ('"^x448fl\\."', '"^x448fr\\."')])

conv(L + '/swap0448fl.sh', R + '/swap0448fr.sh', 'bbb5625a', [
    ('''# BC5 exp 0448, bake 0448fl (tags fz448, mg448): the swap of the shared builds from (k) to (l). Only on the top session's
# word. (l) changes one tree file, the unit src/libs/bc5LleAgc.cpp (0af37a7e -> 39fb0597, from new/). The export's
# direct.cpp is checked, never written. Puts in the shared places:''', '''# BC5 exp 0448, bake 0448fr (tags fz448, mg448, pl448r1, sr448, th448, rs448): the swap of the shared builds from (k) to
# (r). Only on the top session's word. (r) changes two tree files, the unit src/libs/bc5LleAgc.cpp (0af37a7e -> 530aaee6)
# and src/libs/libAmpr.cpp (sr448), both from new/. The export's direct.cpp is checked, never written. Puts in the shared
# places:'''),
], [('0448fl', '0448fr'), ('b448l', 'b448r')])  # kitL's pair already names (k)'s own files (0448fk)

conv(L + '/undo0448fl.sh', R + '/undo0448fr.sh', 'e403903f', [
    ('# BC5 exp 0448, bake 0448fl: undo, back to the (k) swap.', '# BC5 exp 0448, bake 0448fr: undo, back to the (k) swap.'),
], [('0448fl', '0448fr')])
