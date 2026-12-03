#!/usr/bin/env python3
# bake 0448f (l): swap0448fl.sh and undo0448fl.sh made from (k)'s swap0448fk.sh / undo0448fk.sh, with the tree's unit
# (TREE_PINS, from new/) kept and replaced as the export's files are; own keep directory ~/bc5-work/bake0448fl.
#   mkswfl.py <kitK dir> <kitL dir>
import sys

K, L = sys.argv[1], sys.argv[2]


POST = {
    'swap0448fl.sh': [("# (k) swap's keep directory (~/bc5-work/bake0448fl) and undo0448fl.sh stay intact.",
                       "# (k) swap's keep directory (~/bc5-work/bake0448fk) and undo0448fk.sh stay intact."),
                      ("(k)'s own undo0448fl.sh only after it", "(k)'s own undo0448fk.sh only after it")],
    'undo0448fl.sh': [("(k)'s keep directory and undo0448fl.sh are not touched:", "(k)'s keep directory and undo0448fk.sh are not touched:"),
                      ("run this first, then undo0448fl.sh.", "run this first, then undo0448fk.sh.")],
}


def conv(src, dst, edits, tail):
    s = open(src, encoding='utf-8').read()
    for a, b in edits:
        assert s.count(a) == 1, (src, a[:70], s.count(a))
        s = s.replace(a, b)
    for a, b in tail:
        s = s.replace(a, b)
    for a, b in POST.get(dst.rsplit('/', 1)[-1], []):  # the references to (k)'s own files go back after the rename
        assert s.count(a) == 1, (dst, a)
        s = s.replace(a, b)
    open(dst, 'w', encoding='utf-8', newline='\n').write(s)


conv(K + '/swap0448fk.sh', L + '/swap0448fl.sh', [
    ('''# BC5 exp 0448, bake 0448fk (tag rm448): the swap of the shared builds from (j) to (k). Only on the top session's word.
# (k) changes one backend file, src/policy.cpp (85aa4072 -> 06922dd8: BC5_0439_REL_DST_MEM on unless "0"). The tree and
# the export's direct.cpp are checked, never written. Puts in the shared places:
#   the shared backend export   the files of BE_CHANGED replaced from be-changed/, the old ones kept
''', '''# BC5 exp 0448, bake 0448fl (tags fz448, mg448): the swap of the shared builds from (k) to (l). Only on the top session's
# word. (l) changes one tree file, the unit src/libs/bc5LleAgc.cpp (0af37a7e -> 39fb0597, from new/). The export's
# direct.cpp is checked, never written. Puts in the shared places:
#   the shared KytyPlus tree    the files of TREE_PINS replaced from new/ (by their base name), the old ones kept
#   the shared backend export   the files of BE_CHANGED replaced from be-changed/ (none in (l)), the old ones kept
'''),
    ("# (j) swap's keep directory (~/bc5-work/bake0448fc) and undo0448fc.sh stay intact. undo0448fk.sh puts (j) back.",
     "# (k) swap's keep directory (~/bc5-work/bake0448fk) and undo0448fk.sh stay intact. undo0448fl.sh puts (k) back."),
    ('for v in OLD_T OLD_D BE_CHANGED OLD_N', 'for v in OLD_T OLD_D TREE_PINS OLD_N'),
    ('''    [ "$(tree_hash)" = $OLD_T ] || die "the tree is not $OLD_T (the (j) swap)"
''', '''    [ "$(tree_hash)" = $OLD_T ] || die "the tree is not $OLD_T (the (k) swap)"
    for p in $TREE_PINS; do
        f=${p%%=*}; o=${p#*=}; o=${o%%=*}
        [ "$(m8 "$K/$f")" = "$o" ] || die "the tree's $f is $(m8 "$K/$f"), not $o"
        [ "$(m8 "$HERE/new/$(basename "$f")")" = "${p##*=}" ] || die "new/$(basename "$f") is not ${p##*=}"
    done
'''),
    ('die "the shared set is not $OLD_N / $OLD_L / $OLD_A (the (j) swap)"', 'die "the shared set is not $OLD_N / $OLD_L / $OLD_A (the (k) swap)"'),
    ('''    mkdir -p "$B/orig/export" || die mkdir
''', '''    mkdir -p "$B/orig/export" "$B/orig/tree" || die mkdir
    for p in $TREE_PINS; do f=${p%%=*}; mkdir -p "$B/orig/tree/$(dirname "$f")" && cp -p "$K/$f" "$B/orig/tree/$f" || die "keep $f"; done
'''),
    ('''    for p in $BE_CHANGED; do f=${p%%=*}; cp "$HERE/be-changed/$f" "$E/$f" && [ "$(m8 "$E/$f")" = "${p##*=}" ] || back "copy the export's new $f"; done
    [ "$(tree_hash)" = $OLD_T ] || back "the tree reads $(tree_hash), not $OLD_T"
''', '''    for p in $TREE_PINS; do f=${p%%=*}; cp "$HERE/new/$(basename "$f")" "$K/$f" && [ "$(m8 "$K/$f")" = "${p##*=}" ] || back "copy the tree's new $f"; done
    for p in $BE_CHANGED; do f=${p%%=*}; cp "$HERE/be-changed/$f" "$E/$f" && [ "$(m8 "$E/$f")" = "${p##*=}" ] || back "copy the export's new $f"; done
    [ "$NEW_T" = TO-FILL ] || [ "$(tree_hash)" = "$NEW_T" ] || back "the tree reads $(tree_hash), not $NEW_T"
'''),
    ('say "swap: tree diff $(tree_hash), export direct.cpp', 'say "swap: tree diff $(tree_hash) (NEW_T), unit $(m8 "$K/src/libs/bc5LleAgc.cpp"), export direct.cpp'),
    ("(to (j)); (j)'s own undo0448fc.sh only after it", "(to (k)); (k)'s own undo0448fk.sh only after it"),
], [('0448fk', '0448fl'), ('b448k', 'b448l')])

conv(K + '/undo0448fk.sh', L + '/undo0448fl.sh', [
    ('''# BC5 exp 0448, bake 0448fk: undo, back to the (j) swap. Puts back what swap0448fk.sh kept in ~/bc5-work/bake0448fk: the
# export's BE_CHANGED files from orig/''', '''# BC5 exp 0448, bake 0448fl: undo, back to the (k) swap. Puts back what swap0448fl.sh kept in ~/bc5-work/bake0448fl: the
# tree's TREE_PINS files and the export's BE_CHANGED files from orig/'''),
    ('Then reads every (j) pin back', 'Then reads every (k) pin back'),
    ("(j)'s keep directory and undo0448fc.sh are not touched:\n# to go back past (j), run this first, then undo0448fc.sh.",
     "(k)'s keep directory and undo0448fk.sh are not touched:\n# to go back past (k), run this first, then undo0448fk.sh."),
    ('# OLD_T, OLD_D, BE_CHANGED, OLD_N, OLD_L, OLD_A', '# OLD_T, OLD_D, TREE_PINS, BE_CHANGED, OLD_N, OLD_L, OLD_A'),
    ('''for p in $BE_CHANGED; do [ -f "$B/orig/export/${p%%=*}" ] || die "missing $B/orig/export/${p%%=*}"; done
''', '''for p in $BE_CHANGED; do [ -f "$B/orig/export/${p%%=*}" ] || die "missing $B/orig/export/${p%%=*}"; done
for p in $TREE_PINS; do [ -f "$B/orig/tree/${p%%=*}" ] || die "missing $B/orig/tree/${p%%=*}"; done
'''),
    ('''    for p in $BE_CHANGED; do echo "would: cp $B/orig/export/${p%%=*} $E/${p%%=*}"; done
''', '''    for p in $BE_CHANGED; do echo "would: cp $B/orig/export/${p%%=*} $E/${p%%=*}"; done
    for p in $TREE_PINS; do echo "would: cp $B/orig/tree/${p%%=*} $K/${p%%=*}"; done
'''),
    ('''for p in $BE_CHANGED; do f=${p%%=*}; cp "$B/orig/export/$f" "$E/$f" || die "restore $f"; done
''', '''for p in $BE_CHANGED; do f=${p%%=*}; cp "$B/orig/export/$f" "$E/$f" || die "restore $f"; done
for p in $TREE_PINS; do f=${p%%=*}; cp "$B/orig/tree/$f" "$K/$f" || die "restore $f"; done
'''),
    ('say "restored (j): tree diff $TH, direct.cpp $OLD_D,', 'say "restored (k): tree diff $TH, unit $(m8 "$K/src/libs/bc5LleAgc.cpp"), direct.cpp $OLD_D,'),
], [('0448fk', '0448fl')])
print('ok')
