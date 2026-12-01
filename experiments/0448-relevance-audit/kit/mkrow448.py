#!/usr/bin/env python3
# BC5 exp 0448 (tag row448): the default rows of the bake for the third title, in switch_defaults.hpp's soft table (a
# value in the environment wins; NAME=0 turns the row off for a run with no build).
#   BC5_DIRECT_EAGER_GPU_WRITE=unnamed   a GPU-writable view the title gave no name is imported at its map
#                                        (kit/mkun448.py gives the word this value; kit/THIRD-TITLE-SHARED.md)
#   with --cc also BC5_0439_PASS_CONTEXT_CONTROL=1   the title's own CONTEXT_CONTROL passes (F926)
# Rows for every title: no title id, no name list.
# Usage: python3 mkrow448.py <dir with switch_defaults.hpp> [--cc]
import os
import sys

assert len(sys.argv) in (2, 3) and (len(sys.argv) == 2 or sys.argv[2] == '--cc'), 'usage: mkrow448.py <dir> [--cc]'
P = os.path.join(sys.argv[1], 'switch_defaults.hpp')
cc = len(sys.argv) == 3
raw = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
assert '"BC5_DIRECT_EAGER_GPU_WRITE"' not in raw and '"BC5_0439_PASS_CONTEXT_CONTROL"' not in raw, 'switch_defaults.hpp: a row is there already'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
i = s.index('inline constexpr Default kSoft[] = {')
a = s.index('    {"BC5_DIRECT_DCC_PRESENT", "2"},', i)
j = s.index('\n', a) + 1
assert s[j:].startswith('    {nullptr, nullptr}};\n'), 'the soft table does not end behind the DCC row'
rows = '    {"BC5_DIRECT_EAGER_GPU_WRITE", "unnamed"}, // exp 0448: a GPU-writable view the title gave no name is imported at its map (=0 off; =1 every GPU-writable view)\n'
if cc:
    rows += '    {"BC5_0439_PASS_CONTEXT_CONTROL", "1"}, // exp 0439 (pcc439, F926): the title\'s own CONTEXT_CONTROL passes (=0: the forced value)\n'
s = s[:j] + rows + s[j:]
open(P, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkrow448: switch_defaults.hpp: %d row%s' % (2 if cc else 1, 's' if cc else ''))
