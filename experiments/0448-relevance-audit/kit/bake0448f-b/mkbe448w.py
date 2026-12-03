#!/usr/bin/env python3
# bake 0448f kitRw, the backend part (tag rl448w), on kitRm's policy.cpp 47882e86: rl448's TC_L2 is no longer the default;
# data-writing RELEASE_MEMs go to memory again, as (k)'s rm448 decided (kitK/README.md: t1bcn, a cross-queue label a GFX
# release wrote through TC_L2 that the waiting acb never saw; za-NW1-000527 the first clean first-title run with it).
# Why now: the second title's normal hangs on kitRu (records 20261203-204612, -210014, -220810, and arm K's early
# -212023) stand on cross-queue labels that a RELEASE_MEM with DST_SEL TC_L2 set to 0 while the waiter reads the value
# the title's CPU wrote before it (0x9076d6d8c and 0x907616589, the same constants at 11 s and at 223 s: CPU-written
# owner values, not stamps). That is rm448's case, which rl448 (kitRm, on unless "0") had undone.
# BC5_0448_REL_L2 (std::getenv: lean too) is now off unless "1"; "1" keeps the guest's TC_L2 (the A/B). The faithful fix
# stays F579 (the guest memory type on the GPU mapping), after which TC_L2 can come back.
#   mkbe448w.py <policy.cpp 47882e86> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '47882e86', 'not kitRm policy.cpp 47882e86'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''// exp 0448 (tag rl448): BC5_0448_REL_L2, on unless "0": RELEASE_MEM keeps the guest's DST_SEL (TC_L2) (mkbe448m.py)
static bool rl448_keep_l2() {
    static const bool v = [] {
        const char *e = std::getenv("BC5_0448_REL_L2");
        const bool b = !(e != nullptr && e[0] == '0' && e[1] == 0);''', '''// exp 0448 (tag rl448): BC5_0448_REL_L2: RELEASE_MEM keeps the guest's DST_SEL (TC_L2) (mkbe448m.py); tag rl448w
// (mkbe448w.py): off unless "1", so data-writing releases go to memory (rm448) by default again
static bool rl448_keep_l2() {
    static const bool v = [] {
        const char *e = std::getenv("BC5_0448_REL_L2");
        const bool b = e != nullptr && e[0] == '1' && e[1] == 0;''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
