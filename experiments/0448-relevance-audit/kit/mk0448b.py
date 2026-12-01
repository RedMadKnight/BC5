#!/usr/bin/env python3
# BC5 exp 0448, the backend lean archive, step (a), the unit side: the emulator refers to the archive symbol of its
# own kind (backend/include/bc5/backend_kind.hpp), so a lean emulator linked against the normal archive, or the
# reverse, is an undefined symbol at link time.
# NOT TO BE BAKED before every script that links an emulator knows the pair of archives: with this edit a lean
# emulator no longer links against the one shared archive. tools/scripts/bc5-build.sh on this branch builds the pair;
# the bake build scripts that take "the shared archive" for both emulators (and the private-archive path of a bake
# that changes backend units) must be given the lean one for the lean link first.
# Needs an archive built from a backend that has src/backend_kind.cpp; against an older archive both kinds fail to link.
# Usage: python3 mk0448b.py <dir>     <dir> holds bc5LleAgc.cpp (it may already carry mk0448a.py and mk0448l.py edits).
# The anchor must be found exactly once; the file is written only when the edit applied.
import os
import sys

args = sys.argv[1:]
assert len(args) == 1, 'usage: mk0448b.py <dir>'
P = os.path.join(args[0], 'bc5LleAgc.cpp')
raw = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
crlf = '\r\n' in raw
L = raw.replace('\r\n', '\n').split('\n')
assert not any('(tag bk448)' in l for l in L), 'already patched'
assert not any('backend_kind' in l for l in L), 'the unit already names the backend kind'
hits = [i for i in range(len(L) - 2)
        if L[i] == '#if defined(KYTY_BC5_DIRECT)' and L[i + 1] == '#include "bc5/direct.hpp"'
        and L[i + 2].startswith('#include "bc5/')]
assert len(hits) == 1, 'the include block of the direct path found %d times' % len(hits)
i = hits[0] + 1
j = i
while L[j + 1].startswith('#include "bc5/'):
    j += 1
assert L[j + 1].strip() == '' or L[j + 1].startswith(('#endif', '#include', '//')), 'unexpected line after the include block: %r' % L[j + 1][:60]
L[j + 1:j + 1] = [
    '#include "bc5/backend_kind.hpp" // exp 0448 (tag bk448)',
    '// exp 0448 (tag bk448): the archive this emulator links must be of its own kind (lean or normal). The archive',
    '// defines one symbol named after its kind; this reference makes the other kind an undefined symbol at link time.',
    '[[gnu::used]] static const int* const g_bc5_backend_kind = &BC5_BACKEND_KIND;',
]
out = '\n'.join(L)
if crlf:
    out = out.replace('\n', '\r\n')
open(P, 'wb').write(out.encode('utf-8', 'surrogateescape'))
print('mk0448b: 1 edit, +4 lines after line %d' % (j + 1))
