#!/usr/bin/env python3
# bake 0448f kitRu (the swap candidate), the unit part (tag cg448), on kitRm's unit b75b6256.
# kitRt passed the full acceptance (12-03 evening) with kitRo's five words =0 (FLIP_GPU, ALL_EAGER, NO_DROPS,
# KEEP_INT_SEL, ROOT_INPLACE). Their code leaves this line: kitRm's unit b75b6256 is kitRn's 48b05676 without lf448,
# ev448, od448, ki448, and every change mkr448n.py made is behind its word, so b75b6256 is that unit at "=0"; rp448's
# unit part (mkr448o.py) only handed the backend a segment list that "=0" ignores. fo448 (F4_ORDER, mkr448r.py) is not
# applied either. The fix that passed (nr448, VA_SAME) and vc448's catcher are in the backend (mkbe448u.py).
# This step gates the two catchers of the line that still printed in the normal build with no word, so that normal keeps
# its catchers behind words, off by default (pf448: BC5_0448_PF=1 and zw448: BC5_0448_ZW_RANGE already are; lean has
# none of them, all are under #ifndef BC5_LEAN):
# - fc448 (the flip bookkeeping dump at fw448's 1-s line): BC5_0448_FC_CATCH=1 (std::getenv; off unless "1");
# - lc448 (the lost-writes block at a slice's end): BC5_0448_LC_CATCH=1 (std::getenv; off unless "1").
# fw448's own 1-s line, the counters at powers of two and the fault record stay as they are (normal only).
#   mkr448u.py <bc5LleAgc.cpp b75b6256> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'b75b6256', 'not the kitRm unit b75b6256'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''#ifndef BC5_LEAN // exp 0448 (tag fc448): see mkr448g.py
static thread_local const uint32_t* t_fc448_ib = nullptr;
''', '''#ifndef BC5_LEAN // exp 0448 (tag fc448): see mkr448g.py
static bool cg448_word(const char* word) { // exp 0448 (tag cg448): a catcher's word, off unless "1"
	const char* e = std::getenv(word);
	return e != nullptr && e[0] == '1' && e[1] == 0;
}
static bool fc448_on() { // exp 0448 (tag cg448): BC5_0448_FC_CATCH=1
	static const bool v = cg448_word("BC5_0448_FC_CATCH");
	return v;
}
static bool lc448_on() { // exp 0448 (tag cg448): BC5_0448_LC_CATCH=1
	static const bool v = cg448_word("BC5_0448_LC_CATCH");
	return v;
}
static thread_local const uint32_t* t_fc448_ib = nullptr;
''')
rep('''			fc448_dump(label, idx); // exp 0448 (tag fc448)
''', '''			if (fc448_on()) fc448_dump(label, idx); // exp 0448 (tag fc448); tag cg448: behind its word
''')
rep('''	if (!lost.empty()) lc448_dump(lost); // exp 0448 (tag lc448)
''', '''	if (!lost.empty() && lc448_on()) lc448_dump(lost); // exp 0448 (tag lc448); tag cg448: behind its word
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
