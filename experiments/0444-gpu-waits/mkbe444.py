#!/usr/bin/env python3
# BC5 exp 0444: the backend side of BC5_DIRECT_GPU_WAITS over another branch's direct.cpp (exp 0439's bake 2,
# 662db3bf, which carries exp 0442's env_on shadow line). The edits are the ones this branch makes to
# exp 0439's 5ab8a128 (git diff 5ab8a128 HEAD -- backend/src/direct.cpp), placed by `patch`. The two
# hunks whose context the base changed are placed here: the includes, and the shadow-labels line
# (exp 0442's env_on kept, "off under GPU_WAITS" added, the journal line under the switch).
# Usage: python mkbe444.py BASE_direct.cpp PATCHED.cpp OUT_direct.cpp
#   PATCHED: the output of `patch -o PATCHED BASE < diff` (its .rej holds exactly the two hunks below)
# Every anchor must appear exactly once, or nothing is written.
import hashlib, sys

base, patched, dst = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(patched, 'rb').read().decode('utf-8', 'surrogateescape')
assert '#include "bc5/gpu_waits.hpp"' not in s, 'already has the includes'
assert s.count('exp 0444') == 9, 'the ten placed hunks carry 9 exp 0444 lines, found %d' % s.count('exp 0444')


def rep(tag, old, new):
    global s
    n = s.count(old)
    assert n == 1, '%s: anchor found %d times' % (tag, n)
    s = s.replace(old, new)


rep('includes', '#include "bc5/env_flag.hpp"\n',
    '#include "bc5/env_flag.hpp"\n#include "bc5/compute_pin.hpp" // exp 0444\n#include "bc5/gpu_waits.hpp" // exp 0444\n')
rep('shadow',
    '    if (const char *e = std::getenv("BC5_DIRECT_SHADOW_LABELS"); env_on(e)) { // exp 0442: "=0" is off (was presence only); "count" adds the compare\n'
    '        d->impl_->env_shadow = true;\n'
    '        d->impl_->shadow_count = std::strcmp(e, "count") == 0;\n'
    '    }\n',
    '    // exp 0444: under BC5_DIRECT_GPU_WAITS shadow labels are off: they rewrite a wait\'s address, and every wait goes\n'
    '    // to the GPU unchanged.\n'
    '    const char *shadow_e = std::getenv("BC5_DIRECT_SHADOW_LABELS");\n'
    '    const bool shadow_asked = env_on(shadow_e);\n'
    '    if (shadow_asked && !gpu_waits_on()) { // exp 0442: "=0" is off (was presence only); "count" adds the compare\n'
    '        d->impl_->env_shadow = true;\n'
    '        d->impl_->shadow_count = std::strcmp(shadow_e, "count") == 0;\n'
    '    }\n'
    '    if (gpu_waits_on())\n'
    '        std::fprintf(stderr, "bc5-direct: exp 0444 BC5_DIRECT_GPU_WAITS on: every WAIT_REG_MEM reaches the GPU unchanged (root and pieces), no keep list%s\\n",\n'
    '                     shadow_asked ? "; BC5_DIRECT_SHADOW_LABELS asked for and left off" : "");\n')

b = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(b)
print('mkbe444: wrote', dst, hashlib.md5(b).hexdigest()[:8], 'from base', hashlib.md5(open(base, 'rb').read()).hexdigest()[:8])
