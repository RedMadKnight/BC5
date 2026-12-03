#!/usr/bin/env python3
# bake 0448f kitRu (the swap candidate), the backend part, on kitRm's direct.cpp 344d2b50: rp448's backend part
# (mkbe448o.py, ROOT_INPLACE, kitRo's direct.cpp 73fa94dc and direct.hpp dcf5184f) leaves the line. Every change it
# made is behind BC5_0448_ROOT_INPLACE, so 344d2b50 is that file at "=0", which is what passed. Then the two kitRs/kitRt
# steps as they were made, with no change to their edits:
#   vc448 (mkbe448s.py): the catcher of VA ops sent while a job is in flight, BC5_0448_VA_CATCH=1 (off unless "1");
#   nr448 (mkbe448t.py): a MAP or REPLACE that would rewrite the kernel's own PTEs is not sent, BC5_0448_VA_SAME (on
#   unless "0", only with BC5_0439_VA_DEFER=4): the first title's hang fix.
# The two converters are run here from their own files, each with its input pin moved to this line's file (their
# anchors are in parts rp448 did not touch); their own md5 pins stay checked by them.
#   mkbe448u.py <direct.cpp 344d2b50> <out>
import hashlib, os, subprocess, sys, tempfile

src, dst = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '344d2b50', 'not kitRm direct.cpp 344d2b50'


def run(conv, conv_md5, pin_old, pin_new, inp, outp):
    """Runs a converter from its own file with its input pin moved from pin_old to pin_new (still checked)."""
    code = open(os.path.join(here, conv), 'rb').read()
    assert hashlib.md5(code).hexdigest()[:8] == conv_md5, (conv, 'not ' + conv_md5)
    t = code.decode('utf-8')
    assert t.count("'%s'" % pin_old) == 1, (conv, pin_old)
    t = t.replace("'%s'" % pin_old, "'%s'" % pin_new, 1)
    r = subprocess.run([sys.executable, '-I', '-c', t, inp, outp], capture_output=True, text=True)
    assert r.returncode == 0, (conv, r.stderr)
    return hashlib.md5(open(outp, 'rb').read()).hexdigest()[:8]


with tempfile.TemporaryDirectory() as d:
    a, b, c = os.path.join(d, 'a.cpp'), os.path.join(d, 'b.cpp'), os.path.join(d, 'c.cpp')
    open(a, 'wb').write(raw)
    mid = run('mkbe448s.py', '2f24d4d7', '73fa94dc', '344d2b50', a, b)  # vc448
    run('mkbe448t.py', '344856c0', 'cc82c9ba', mid, b, c)               # nr448
    out = open(c, 'rb').read()
open(dst, 'wb').write(out)
print('after vc448', mid)
print(dst, hashlib.md5(out).hexdigest()[:8])
