#!/usr/bin/env python3
# bake 0448f (b), after B2's third and fourth F runs (12-02 08:41-08:50, the top's message of 09:45). Tag fm448b, ep448b.
#   mkf6d.py <unit after mkf6c.py (ce3a7805)> <videoOut.cpp of F (ba131858)>
# Reading: F normal ran 240 s clean with no fm448 line; F lean ended twice at a compressed present (exit 65). The flip,
# decompress and present paths differ between lean and normal only in diagnostics (preprocessed views compared): a race
# whose window the lean's speed opens, not a lean-only path. Lean prints nothing about it.
# 1. fm448b: a present that is about to give the texture cache a COMPRESSED display surface prints one line in lean too
#    (it precedes the exit 65 the texture cache then makes: an error report, not a diagnostic): the request's kept mark,
#    the surface's latest state, and bc5_dc439_describe (now with the newest flip's `pending`). Normal unchanged.
# 2. ep448b: 5a's unbounded wait needs part 6's split queues (cs448_on()). The fourth run (BC5_0448_CQ_ONE=1 with 5a
#    unbounded) deadlocked on the GPU as the first did: the one queue and an unbounded flip wait cannot go together. So
#    CQ_ONE=1 now brings back 5a's bound with it, and the A/B of part 6 is one word.
import hashlib, sys

p, v = sys.argv[1], sys.argv[2]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'ce3a7805', 'not the unit after mkf6c.py'
s = raw.decode('utf-8', 'surrogateescape')
rv = open(v, 'rb').read()
assert hashlib.md5(rv).hexdigest()[:8] == 'ba131858', 'not the videoOut.cpp of F'
crlf = b'\r\n' in rv
t = rv.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:100], s.count(a))
    s = s.replace(a, b)


def repv(a, b):
    global t
    assert t.count(a) == 1, (a[:100], t.count(a))
    t = t.replace(a, b)


rep('''	return !bound && ef_on();
}''', '''	return !bound && ef_on() && cs448_on(); // exp 0448 (tag ep448b): only with part 6's split queues (BC5_0448_CQ_ONE=1 brings the bound back)
}''')
rep('''static bool fl448_unbounded() {''', '''static bool cs448_on(); // exp 0448 (tag cs448), with the completion queues
static bool fl448_unbounded() {''')
rep('''		std::snprintf(out, n, "registered with this address: %u surface(s); last flipped index %d seq %llu, mark %d, left: %s", reg, last->index, static_cast<unsigned long long>(last->flip_seq),
		              last->plain ? 1 : 0, kHow[last->how >= 0 && last->how <= 5 ? last->how : 0]);''',
    '''		std::snprintf(out, n, "registered with this address: %u surface(s); last flipped index %d seq %llu, mark %d, pending %d, left: %s", reg, last->index,
		              static_cast<unsigned long long>(last->flip_seq), last->plain ? 1 : 0, last->pending ? 1 : 0, kHow[last->how >= 0 && last->how <= 5 ? last->how : 0]); // exp 0448 (tag fm448b): pending''')
repv('''			if (fm448_on() && fm448_kept >= 0 ? fm448_kept == 1 : fm448_now == 1) source_info.metadata = {};''',
     '''#ifdef BC5_LEAN
			if (!(fm448_on() && fm448_kept >= 0 ? fm448_kept == 1 : fm448_now == 1)) { // exp 0448 (tag fm448b): before the texture cache's exit 65
				char what[256];
				bc5_dc439_describe(source_info.data.address, what, sizeof(what));
				std::fprintf(stderr, "[bc5] exp 0448 (tag fm448b): flip of index %d (request %llu): the surface 0x%llx goes to the presenter compressed: the mark kept for this request %d (1 plain, 0 not, -1 none), the latest state %d; %s\\n",
				             index, static_cast<unsigned long long>(request_id), static_cast<unsigned long long>(source_info.data.address), fm448_kept, fm448_now, what);
				std::fflush(stderr);
			}
#endif
			if (fm448_on() && fm448_kept >= 0 ? fm448_kept == 1 : fm448_now == 1) source_info.metadata = {};''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
out = t.replace('\n', '\r\n') if crlf else t
open(v, 'wb').write(out.encode('utf-8', 'surrogateescape'))
print('mkf6d: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8], 'videoOut', hashlib.md5(out.encode('utf-8', 'surrogateescape')).hexdigest()[:8], 'crlf', crlf)
