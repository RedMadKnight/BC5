#!/usr/bin/env python3
# bake 0448f kitS3, second fold (tags rd450, gu450, ac450; exp 0450's restore plan items 2-4): kitS3's chain and pins
# (frs3chain.sh 23216e60, pins0448frs3.inc 085c33f2) edited in place for the unit de40ed83 -> 8cad4968 (mkr450.py) and
# the backend's direct.cpp e8fd65d8 -> 8b628407 and direct.hpp 296772c3 -> cac54b95 (mkbe450.py: kMaxNextDeps 16), which
# go into kitS3/be-changed/ and BE_CHANGED. Names stay kitS3's.
#   mkfrs3b.py <kitS3 dir> <new direct.cpp> <new direct.hpp>
import hashlib, shutil, sys

K = sys.argv[1]


def m8(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()[:8]


def edit(name, want, edits):
    p = K + '/' + name
    raw = open(p, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (name, 'not ' + want)
    s = raw.decode('utf-8')
    for a, b, n in edits:
        assert s.count(a) == n, (name, a[:70], s.count(a))
        s = s.replace(a, b)
    out = s.encode('utf-8')
    open(p, 'wb').write(out)
    print(p, hashlib.md5(out).hexdigest()[:8])


assert m8(sys.argv[2]) == '8b628407' and m8(sys.argv[3]) == 'cac54b95', 'not mkbe450.py output'
edit('frs3chain.sh', '23216e60', [
    ('#!/usr/bin/env bash\n', '#!/usr/bin/env bash\n# BC5 exp 0448/0450 (tags rd450, gu450, ac450): kitS3 with the unit de40ed83 -> 8cad4968 (mkr450.py: the ring\n'
     '# order BC5_0450_RING_DEPS, the bound counter BC5_0450_GIVEUP_COUNT, the grid copy BC5_0450_ARGS_COPY) and the export\'s\n'
     '# direct.cpp e8fd65d8 -> 8b628407, direct.hpp 296772c3 -> cac54b95 (mkbe450.py). What follows is the earlier header.\n', 1),
    ('UX=de40ed83;', 'UX=8cad4968;', 1),
    ('[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = de40ed83 ]', '[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = 8cad4968 ]', 1),
    ('(new/bc5LleAgc.cpp de40ed83 and', '(new/bc5LleAgc.cpp 8cad4968 and', 1),
    ('src/direct.cpp=e8fd65d8=e8fd65d8 ', 'src/direct.cpp=e8fd65d8=8b628407 ', 1),
    ('include/bc5/direct.hpp=296772c3=296772c3"', 'include/bc5/direct.hpp=296772c3=cac54b95"', 1),
    ('EXTRA_GAINED="BC5_0448_EVF_SETTIME ', 'EXTRA_GAINED="BC5_0450_RING_DEPS BC5_0450_GIVEUP_COUNT BC5_0450_ARGS_COPY BC5_0448_EVF_SETTIME ', 1),
])
edit('pins0448frs3.inc', '085c33f2', [
    ('# kitS3 (tags sm448, fr448, ef448) on the kitRy swap', '# kitS3 with exp 0450\'s items (tags rd450, gu450, ac450): the unit de40ed83 -> 8cad4968 (mkr450.py) and the\n'
     '# export\'s direct.cpp e8fd65d8 -> 8b628407, direct.hpp 296772c3 -> cac54b95 (mkbe450.py). What follows is the earlier header.\n'
     '# kitS3 (tags sm448, fr448, ef448) on the kitRy swap', 1),
    ('+ ef448"', '+ ef448 + rd450 + gu450 + ac450"', 1),
    ('src/libs/bc5LleAgc.cpp=ef4ade1e=de40ed83 ', 'src/libs/bc5LleAgc.cpp=ef4ade1e=8cad4968 ', 1),
    ('BE_CHANGED=""', 'BE_CHANGED="src/direct.cpp=e8fd65d8=8b628407 include/bc5/direct.hpp=296772c3=cac54b95"', 1),
])
shutil.copyfile(sys.argv[2], K + '/be-changed/src/direct.cpp')
shutil.copyfile(sys.argv[3], K + '/be-changed/include/bc5/direct.hpp')
print('be-changed:', m8(K + '/be-changed/src/direct.cpp'), m8(K + '/be-changed/include/bc5/direct.hpp'))
