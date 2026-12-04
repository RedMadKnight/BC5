#!/usr/bin/env python3
# bake 0448f kitS3 (tag rd450): the backend keeps up to 16 extra CS dependencies for a thread's next submit (8 before).
# rd450 adds one per compute ring (8 indices on the pinned layout) on top of exp 0430's F4 dependencies, which were
# capped at 8 together; the deps array is kComputeRings + kMaxNextDeps, so it grows with it. On kitRy's export files
# (direct.cpp e8fd65d8, direct.hpp 296772c3).
#   mkbe450.py <direct.cpp e8fd65d8> <direct.hpp 296772c3> <out direct.cpp> <out direct.hpp>
import hashlib, sys


def conv(src, want, dst, a, b):
    raw = open(src, 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (src, 'not ' + want)
    s = raw.decode('utf-8')
    assert s.count(a) == 1, (src, a)
    out = s.replace(a, b).encode('utf-8')
    open(dst, 'wb').write(out)
    print('mkbe450:', dst, hashlib.md5(out).hexdigest()[:8])


conv(sys.argv[1], 'e8fd65d8', sys.argv[3], 'constexpr std::uint32_t kMaxNextDeps = 8;',
     'constexpr std::uint32_t kMaxNextDeps = 16; // exp 0450 (tag rd450): F4 and the ring order together (8 before)')
conv(sys.argv[2], '296772c3', sys.argv[4], '// per thread and is consumed (cleared) by that submit(); at most 8 are kept.',
     '// per thread and is consumed (cleared) by that submit(); at most 16 are kept (exp 0450, tag rd450: 8 before).')
