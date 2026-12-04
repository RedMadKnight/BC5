#!/usr/bin/env python3
# bake 0448f kitS0 (tag ex448g), on the kitRy swap's unit ef4ade1e: the second title's remaining exit fault (record
# 20261204-020228). The exit flag came mid-frame; the frame's last acb stood at its WAIT_REG_MEM64 (== 0) on a slot word
# holding the title's owner value 0x9076d6d8c (HQD IB_RPTR on that packet). The teardown (ex448c) released nothing: "no
# standing wait found (walk 0)". pl439_walk skips an unmet == / >= / > wait whose 32-bit difference to the reference is
# under 2^31 ("above": a counter taken to have passed); 0x9076d6d8c - 0 is such a value. The CP does no such thing: it
# compares the raw values and stands. pl439e removed the same skip from the d-walk (LUr1, 0xdeadbeef); pl439_walk kept it.
# Now a wait stands exactly when the CP's compare fails. Callers: the fault record's head lines, the exit teardown, r438's
# cycle proof in play. Word BC5_0448_WALK_RAW (std::getenv: lean too; on unless "0"; "0" brings the skip back).
#   mkr448s0.py <unit ef4ade1e> <out>
import hashlib, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'ef4ade1e', 'not the kitRy unit ef4ade1e'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''static bool ex448f_reap_on() {
	static const bool v = ex448f_word("BC5_0448_EXIT_REAP");
	return v;
}
''', '''static bool ex448f_reap_on() {
	static const bool v = ex448f_word("BC5_0448_EXIT_REAP");
	return v;
}
// exp 0448 (tag ex448g): BC5_0448_WALK_RAW (on unless "0"): pl439_walk counts a wait as standing exactly when the CP's
// compare fails, with no "above" skip (record 20261204-020228: an owner value read as a passed counter)
static bool ex448g_raw_on() {
	static const bool v = ex448f_word("BC5_0448_WALK_RAW");
	return v;
}
''')
rep('\t\t\t\tconst bool above = (fn == 3 || fn == 5 || fn == 6) && !met && static_cast<uint32_t>(cv - rv) < 0x80000000u;\n',
    '\t\t\t\tconst bool above = !ex448g_raw_on() && (fn == 3 || fn == 5 || fn == 6) && !met && static_cast<uint32_t>(cv - rv) < 0x80000000u; // exp 0448 (tag ex448g)\n')
out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print('mkr448s0: unit', hashlib.md5(out).hexdigest()[:8])
