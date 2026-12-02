import subprocess, sys
# mkpatch.py <old root> <new root> <out> <file>... ; a path prefixed "+" is a new file; bytes kept as they are (CRLF too)
old, new, out = sys.argv[1], sys.argv[2], sys.argv[3]
res = b''
for f in sys.argv[4:]:
    created = f.startswith('+')
    f = f.lstrip('+')
    a = 'NUL' if created else '%s/%s' % (old, f)
    cmd = ['git', '-c', 'core.autocrlf=false', '-c', 'core.safecrlf=false', 'diff', '--no-color', '--no-index', '--', '/dev/null' if created else '%s/%s' % (old, f), '%s/%s' % (new, f)]
    d = subprocess.run(cmd, capture_output=True).stdout
    assert d, f
    lines = d.split(b'\n')
    o = []
    for l in lines:
        if l.startswith(b'diff --git '):
            l = b'diff --git a/' + f.encode() + b' b/' + f.encode()
        elif l.startswith(b'--- a/'):
            l = b'--- a/' + f.encode()
        elif l.startswith(b'+++ b/'):
            l = b'+++ b/' + f.encode()
        o.append(l)
    res += b'\n'.join(o)
    if not res.endswith(b'\n'):
        res += b'\n'
open(out, 'wb').write(res)
print('ok', len(sys.argv) - 4, 'files')
