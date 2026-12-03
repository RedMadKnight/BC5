#!/usr/bin/env python3
# bake 0448f kitRx, on the kitRw swap (2026-12-04 00:07:24: tree diff 5964c74b, unit ddff9b6c, libAmpr.cpp 23d160b2,
# export direct.cpp 5d128188 and policy.cpp 4090d4b6, normal 4cb3efbb, lean 8ce0a7d8, archive 0476cf78): an increment of
# one tree file, the unit ddff9b6c -> 789b13db (mkr448x.py: ex448f, the exit fix). The export is not changed: its files
# are already kitRw's, so BE_CHANGED is empty and the chain's BC checks them as they are. libAmpr.cpp is the tree's own
# (sr448 since the swap). The base pins of the chain, the pins, the swap and the undo move from (k) to the kitRw swap.
# Made from kitRw's files, with kitRw's swap script after its read-back fix (0ee54660). Own names (frw -> frx,
# b448rw -> b448rx); the tag is replaced only where it stands as a tag.
#   mkfrx.py <kitRw dir> <kitRx dir>
import hashlib, os, re, shutil, sys

R, C = sys.argv[1], sys.argv[2]
os.makedirs(C, exist_ok=True)
TAG = re.compile(r'(?<![A-Za-z])frw(?=chain|[^A-Za-z]|$)')
AFTER = 'the kitRw swap'


def conv(name_in, want, edits):
    raw = open(R + '/' + name_in, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name_in, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name_in, a[:60], s.count(a))
        s = s.replace(a, b)
    s = TAG.sub('frx', s).replace('b448rw', 'b448rx')
    out = s.encode('utf-8')
    name_out = TAG.sub('frx', name_in)
    open(C + '/' + name_out, 'wb').write(out)
    print(C + '/' + name_out, hashlib.md5(out).hexdigest()[:8])


conv('frwchain.sh', '503f0b6c', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0448 (tag ex448f), kitRx: on ' + AFTER + ' (tree diff 5964c74b, unit ddff9b6c, export direct.cpp 5d128188,\n'
     '# policy.cpp 4090d4b6); the unit ddff9b6c -> 789b13db from the kit\'s new/, libAmpr.cpp the tree\'s own, the export as it is.\n'
     '# What follows is the earlier header.\n', 1),
    ('ROW=frw; UX=ddff9b6c; U0X=0af37a7e;', 'ROW=frw; UX=789b13db; U0X=ddff9b6c;', 1),
    ('(the shared tree after the (k) swap)', '(the shared tree after ' + AFTER + ')', 3),
    ('not $VX (the (k) swap)', 'not $VX (' + AFTER + ')', 1),
    ('[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = ddff9b6c ]', '[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 789b13db ]', 1),
    ('(new/bc5LleAgc.cpp ddff9b6c and', '(new/bc5LleAgc.cpp 789b13db and', 1),
    ('BC="src/direct.cpp=9feb714c=5d128188 src/policy.cpp=06922dd8=4090d4b6 ', 'BC="src/direct.cpp=5d128188=5d128188 src/policy.cpp=4090d4b6=4090d4b6 ', 1),
    ('EXTRA_GAINED="BC5_0448_VA_SAME ', 'EXTRA_GAINED="BC5_0448_EXIT_QUEUED BC5_0448_EXIT_REAP BC5_0448_VA_SAME ', 1),
])
conv('pins0448frw.inc', 'c8bcdeec', [
    ('# bake 0448f (r) (tags', '# kitRx (tag ex448f) on ' + AFTER + ' (2026-12-04 00:07:24): the unit ddff9b6c -> 789b13db; libAmpr.cpp and the export\n'
     '# unchanged (the swap\'s own). What follows is the earlier header.\n# bake 0448f (r) (tags', 1),
    ('+ nb448v + rl448w"', '+ nb448v + rl448w + ex448f"', 1),
    ('OLD_T=6b8f5a1c;', 'OLD_T=5964c74b;', 1),
    ('OLD_D=9feb714c', 'OLD_D=5d128188', 1),
    ('TREE_PINS="src/libs/bc5LleAgc.cpp=0af37a7e=ddff9b6c src/libs/libAmpr.cpp=81b28ae4=23d160b2"', 'TREE_PINS="src/libs/bc5LleAgc.cpp=ddff9b6c=789b13db"', 1),
    ('BE_CHANGED="src/direct.cpp=9feb714c=5d128188 src/policy.cpp=06922dd8=4090d4b6"', 'BE_CHANGED=""', 1),
    ('OLD_N=b6edb8c1; OLD_L=0546b34d; OLD_A=94c6b49c', 'OLD_N=4cb3efbb; OLD_L=8ce0a7d8; OLD_A=0476cf78', 1),
])
conv('swap0448frw.sh', '0ee54660', [
    ('die "the tree is not $OLD_T (the (k) swap)"', 'die "the tree is not $OLD_T (' + AFTER + ')"', 1),
    ('(the (k) swap)"\n', '(' + AFTER + ')"\n', 1),
    ('say "undo: bash $HERE/undo0448frw.sh (to (k)); (k)\'s own undo0448fk.sh only after it"',
     'say "undo: bash $HERE/undo0448frw.sh (to ' + AFTER + '); kitRw\'s own undo only after it"', 1),
])
conv('undo0448frw.sh', 'd6cc8662', [
    ('say "restored (k): ', 'say "restored ' + AFTER + ': ', 1),
])
for d in ('be-changed', 'be-new'):
    if os.path.isdir(C + '/' + d):
        shutil.rmtree(C + '/' + d)
    shutil.copytree(R + '/' + d, C + '/' + d)
