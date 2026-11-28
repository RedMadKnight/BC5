#!/usr/bin/env python3
# BC5 exp 0439 (tag dp113, 11-27): the present of a DCC display surface waits for its flip's decompress (both builds).
# Pinned series of 11-27 (priv112 lean, Performance, HOST_ONLY=1): one run in nine ended with exit 65, KytyPlus
# textureCache.cpp:1239-1249 "compressed video-out read requires clean native GPU contents". On the pinned layout
# (dca439, p443_pinned) dc439_flip submits the surface's decompress on the GFX ring WITHOUT a drain and sets the surface's
# `plain` in a callback posted behind that job's fence; the flip itself completes at its EOP marker (ef439). A present
# between the marker and the decompress' callback finds bc5_dc439_plain() == 0 (dc439_flip cleared `plain` at the flip),
# keeps the compressed metadata, and the texture cache exits. On stock dc439 drains on the title's thread and sets `plain`
# before the flip returns: no such window.
# The fix: the read follows what the GPU did. dca439 marks the surface `pending` before its submit; the callback clears it
# (with `plain` = the job's outcome) and notifies; bc5_dc439_plain() waits while the newest flip of that buffer has its
# decompress pending (bounded at 2 s, the host's fence timeout; at the bound it answers 0 as before and says so once).
# BC5_0439_DCA_WAIT=0 turns the wait off (the old behaviour) for one round.
# Usage: python3 mkdp113.py <d2/new>
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag dp113)' not in s and '(tag dca439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:100], s.count(a))
    s = s.replace(a, b)


rep('''	bool              plain = false; // decompressed (or found plain) for the flip in flight''',
    '''	bool              plain = false; // decompressed (or found plain) for the flip in flight
	bool              pending = false; // exp 0439 (tag dp113): its decompress is on the GPU, the callback not yet run''')
rep('''static uint64_t                  g_flip_seq = 0;''', '''static uint64_t                  g_flip_seq = 0;
static std::condition_variable   g_cv; // exp 0439 (tag dp113): a decompress' callback ran
static bool dp113_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_DCA_WAIT");
		const bool  o = !(e != nullptr && e[0] == '0' && e[1] == 0);
		if (!o) std::fprintf(stderr, "[bc5] exp 0439 (tag dp113): BC5_0439_DCA_WAIT=0: the present does not wait for the flip's decompress (the old behaviour)\\n");
		return o;
	}();
	return v;
}''')
rep('''		it->plain    = false;''', '''		it->plain    = false;
		it->pending  = false; // exp 0439 (tag dp113)''')
rep('''			busy[slot].store(true);''', '''			busy[slot].store(true);
			{ // exp 0439 (tag dp113): the present waits for this job's callback
				std::lock_guard lk(dc439::g_mu);
				for (auto& x: dc439::g_surf)
					if (x.index == index) x.pending = true;
			}''')
rep('''						if (x.index == index) x.plain = ok;
				}''', '''						if (x.index == index) {
							x.plain   = ok;
							x.pending = false; // exp 0439 (tag dp113)
						}
				}
				dc439::g_cv.notify_all(); // exp 0439 (tag dp113)''')
rep('''	std::lock_guard lk(Libs::Bc5Gc::Direct::dc439::g_mu);
	// several indices share one buffer (0, 2, 4 and 1, 3, 5 for the third title): the one flipped last decides
	const Libs::Bc5Gc::Direct::dc439::Surface* last = nullptr;
	for (const auto& x: Libs::Bc5Gc::Direct::dc439::g_surf)
		if (x.data == data && x.flip_seq != 0 && (last == nullptr || x.flip_seq > last->flip_seq)) last = &x;
	return last != nullptr && last->plain ? 1 : 0;''', '''	namespace dc = Libs::Bc5Gc::Direct::dc439;
	std::unique_lock lk(dc::g_mu);
	// several indices share one buffer (0, 2, 4 and 1, 3, 5 for the third title): the one flipped last decides
	auto newest = [data]() -> const dc::Surface* {
		const dc::Surface* last = nullptr;
		for (const auto& x: dc::g_surf)
			if (x.data == data && x.flip_seq != 0 && (last == nullptr || x.flip_seq > last->flip_seq)) last = &x;
		return last;
	};
	if (dc::dp113_on()) { // exp 0439 (tag dp113): the decompress of the newest flip on the GPU: wait for its fence's callback
		const dc::Surface* l = newest();
		if (l != nullptr && l->pending) {
			static std::atomic<uint64_t> n_wait {0}, n_bound {0};
			n_wait++;
			if (!dc::g_cv.wait_for(lk, std::chrono::seconds(2), [&] { const dc::Surface* m = newest(); return m == nullptr || !m->pending; })) {
				if (n_bound++ == 0) std::fprintf(stderr, "[bc5] exp 0439 (tag dp113): FINDING: a flip's decompress not done 2 s after its present asked (%" PRIu64 " waits so far): read as compressed\\n", n_wait.load());
			}
		}
	}
	const dc::Surface* last = newest();
	return last != nullptr && last->plain ? 1 : 0;''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkdp113: patched', U)
