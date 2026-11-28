#!/usr/bin/env python3
# BC5 exp 0439, bake 0439t: regenerate patch 0001 with a changed new-file section and an added new file, the way the
# patch carries BC5's own files (each a "new file mode 100644" section with one hunk). Checks first that the section
# rebuilt from the unchanged extracted file is byte-identical to the original (the extraction is right).
# Usage: python3 regen439.py <0001.patch> <base bc5LleAgc.cpp> <new bc5LleAgc.cpp> <replay_rule.hpp> <out.patch>
import hashlib
import sys

P, BASE, NEW, HDR, OUT = sys.argv[1:6]
L = open(P, 'rb').read().decode('utf-8', 'surrogateescape').split('\n')


def blob(data):
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()[:7]


def section(path, data):
    text = data.decode('utf-8', 'surrogateescape')
    nl = text.endswith('\n')
    lines = text[:-1].split('\n') if nl else text.split('\n')
    out = ['diff --git a/%s b/%s' % (path, path), 'new file mode 100644', 'index 0000000..%s' % blob(data), '--- /dev/null', '+++ b/%s' % path,
           '@@ -0,0 +1,%d @@' % len(lines)] + ['+' + x for x in lines]
    if not nl:
        out.append('\\ No newline at end of file')
    return out


def find(path):
    i = L.index('diff --git a/%s b/%s' % (path, path))
    j = i + 1
    while j < len(L) and not L[j].startswith('diff --git'):
        j += 1
    return i, j


i, j = find('src/libs/bc5LleAgc.cpp')
old = L[i:j]
while old and old[-1] == '' and j == len(L):  # the patch's trailing newline
    old = old[:-1]
base = open(BASE, 'rb').read()
rebuilt = section('src/libs/bc5LleAgc.cpp', base)
assert rebuilt[2:] == old[2:] or rebuilt[3:] == old[3:], 'the extracted base does not rebuild the original section'
new = section('src/libs/bc5LleAgc.cpp', open(NEW, 'rb').read())
new[2] = old[2].split('..')[0] + '..' + blob(open(NEW, 'rb').read())
L2 = L[:i] + new + L[i + len(old):]
# the header before the first src/bc5 file that sorts after it
hdr = section('src/bc5/replay_rule.hpp', open(HDR, 'rb').read())
k = next(n for n, x in enumerate(L2) if x.startswith('diff --git a/src/bc5/') and x.split()[2][2:] > 'src/bc5/replay_rule.hpp')
L2 = L2[:k] + hdr + L2[k:]
open(OUT, 'wb').write('\n'.join(L2).encode('utf-8', 'surrogateescape'))
print('regen439: %s -> %s (bc5LleAgc.cpp section %d -> %d lines; replay_rule.hpp %d lines)' % (P, OUT, len(old), len(new), len(hdr)))
